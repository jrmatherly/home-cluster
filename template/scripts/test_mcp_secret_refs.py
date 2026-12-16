"""Every Secret key a ToolHive object in mcp names is one an ExternalSecret there makes.

kubeconform checks each object alone, so a gate that drops a key from the
ExternalSecret still renders while vMCP's auth config points at nothing. The live
config runs remote sessions with no upstream providers, a path no valid fixture
takes, so this also renders the public fixture without its providers.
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
SECRET_REFS = ("clientSecretRef", "valueSecretRef")


def render(config: Path, out: Path) -> Path:
    env = os.environ | {"HOME_CLUSTER_CONFIG": str(config), "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(out)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    return out / "kubernetes/apps/mcp"


@pytest.fixture(scope="module", params=["all-providers", "no-providers"])
def mcp(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    tmp = tmp_path_factory.mktemp(request.param)
    config = FIXTURE
    if request.param == "no-providers":
        lines = FIXTURE.read_text().splitlines(keepends=True)
        kept = [line for line in lines if not line.startswith("upstream_providers = ")]
        assert len(kept) == len(lines) - 1, "public.toml must set upstream_providers"
        config = tmp / "config.toml"
        config.write_text("".join(kept))
    return render(config, tmp / "out")


def documents(root: Path) -> Iterator[dict]:
    for path in sorted(root.rglob("*.yaml")):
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
    keys = set((spec["target"].get("template") or {}).get("data") or {})
    keys |= {entry["secretKey"] for entry in spec.get("data") or []}
    return {(target, key) for key in keys}


def test_every_toolhive_secret_ref_is_produced(mcp: Path):
    produced: set[tuple[str, str]] = set()
    wanted: dict[tuple[str, str], str] = {}
    for doc in documents(mcp):
        if doc["kind"] == "ExternalSecret":
            produced |= produced_keys(doc["spec"])
        elif doc["kind"].startswith("MCP"):
            for ref in secret_refs(doc.get("spec")):
                wanted[ref] = f"{doc['kind']}/{doc['metadata']['name']}"
    assert wanted, "no ToolHive object names a Secret; the render changed shape"
    missing = {owner: ref for ref, owner in wanted.items() if ref not in produced}
    assert not missing
