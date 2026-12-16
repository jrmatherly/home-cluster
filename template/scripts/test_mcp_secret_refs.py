"""Every Secret key an object in mcp names is one an ExternalSecret there makes.

kubeconform checks each object alone, so a gate that drops a key from the
ExternalSecret, or drops the ExternalSecret from its kustomization, still renders
while vMCP's auth config points at nothing. The live config runs remote sessions
with no upstream providers, a path no valid fixture takes, so this also renders the
public fixture without its providers.
"""

import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / ".github/template-tests/valid/public.toml"
SECRET_REFS = ("clientSecretRef", "valueSecretRef", "secretKeyRef")
REMOTE_SESSION = (
    "MCPExternalAuthConfig/remote-session-exchange",
    ("mcp-introspection", "exchange-client-secret"),
)


def render(config: Path, out: Path) -> Path:
    env = os.environ | {"HOME_CLUSTER_CONFIG": str(config), "PYTHONDONTWRITEBYTECODE": "1"}
    run = subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(out)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    return out / "kubernetes/apps/mcp"


@pytest.fixture(scope="module", params=["all-providers", "no-providers"])
def variant(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory):
    tmp = tmp_path_factory.mktemp(request.param)
    config = FIXTURE
    if request.param == "no-providers":
        lines = FIXTURE.read_text().splitlines(keepends=True)
        kept = [line for line in lines if not line.startswith("upstream_providers = ")]
        assert len(kept) == len(lines) - 1, "public.toml must set upstream_providers"
        config = tmp / "config.toml"
        config.write_text("".join(kept))
    return request.param, render(config, tmp / "out")


def applied_files(root: Path) -> Iterator[Path]:
    """The files a kustomization.yaml lists: Flux applies nothing else."""
    for kustomization in sorted(root.rglob("kustomization.yaml")):
        for entry in (yaml.safe_load(kustomization.read_text()) or {}).get("resources") or []:
            path = (kustomization.parent / entry).resolve()
            if path.is_file():
                yield path


def documents(root: Path) -> Iterator[dict]:
    for path in applied_files(root):
        for doc in yaml.safe_load_all(path.read_text()):
            if isinstance(doc, dict):
                yield doc


def secret_refs(node: object) -> Iterator[tuple[str, str]]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key in SECRET_REFS and isinstance(value, dict):
                yield value["name"], value["key"]
            else:
                yield from secret_refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from secret_refs(item)


def produced_keys(spec: dict) -> set[tuple[str, str]]:
    target = spec["target"]["name"]
    template = (spec["target"].get("template") or {}).get("data")
    # With a template, ESO's default merge policy writes only the template's keys.
    keys = set(template) if template else {e["secretKey"] for e in spec.get("data") or []}
    return {(target, key) for key in keys}


def test_every_secret_ref_is_produced(variant):
    name, mcp = variant
    produced: set[tuple[str, str]] = set()
    wanted: list[tuple[str, tuple[str, str]]] = []
    for doc in documents(mcp):
        if doc.get("kind") == "ExternalSecret":
            produced |= produced_keys(doc["spec"])
        else:
            owner = f"{doc.get('kind')}/{doc.get('metadata', {}).get('name')}"
            wanted += [(owner, ref) for ref in secret_refs(doc.get("spec"))]
    assert wanted, "no object names a Secret; the render changed shape"
    if name == "no-providers":
        assert REMOTE_SESSION in wanted, "public.toml must keep remote_sessions on"
    missing = [(owner, ref) for owner, ref in wanted if ref not in produced]
    assert not missing, f"refs no ExternalSecret in mcp produces: {missing}"
