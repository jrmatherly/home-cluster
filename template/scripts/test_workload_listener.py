"""The internal gateway's workload listener and the routes allowed on it.

Workspace and automation pods reach models and org tools only through the
`workload` listener on envoy-internal (:10444). A route in an admitted namespace
that names envoy-internal without a sectionName or hostnames would inherit the
listener's hostname and attach to it, so this renders the public fixture and
checks every route in those namespaces.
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
WORKLOAD_NAMESPACES = ("llms", "mcp")
WORKLOAD_ROUTES = {"cliproxyapi-cowork", "cowork-mcp-tools"}


@pytest.fixture(scope="module")
def rendered(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("render")
    env = os.environ | {"HOME_CLUSTER_CONFIG": str(FIXTURE), "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(out)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    return out


def documents(path: Path) -> Iterator[dict]:
    for doc in yaml.safe_load_all(path.read_text()):
        if isinstance(doc, dict):
            yield doc


def route_specs(node: object, name: str) -> Iterator[tuple[str, dict]]:
    """Yield every mapping that has parentRefs: HTTPRoute specs and chart route values."""
    if isinstance(node, dict):
        if "parentRefs" in node:
            yield name, node
        for value in node.values():
            yield from route_specs(value, name)
    elif isinstance(node, list):
        for item in node:
            yield from route_specs(item, name)


def workload_namespace_routes(rendered: Path) -> list[tuple[str, dict]]:
    routes = []
    for namespace in WORKLOAD_NAMESPACES:
        for path in sorted((rendered / "kubernetes/apps" / namespace).rglob("*.yaml")):
            for doc in documents(path):
                name = doc.get("metadata", {}).get("name", path.name)
                routes.extend(route_specs(doc.get("spec", {}), name))
    return routes


def test_workload_listener_exists(rendered: Path):
    envoy = rendered / "kubernetes/apps/network/envoy-gateway/app/envoy.yaml"
    gateway = next(
        doc
        for doc in documents(envoy)
        if doc.get("kind") == "Gateway" and doc["metadata"]["name"] == "envoy-internal"
    )
    listeners = {listener["name"]: listener for listener in gateway["spec"]["listeners"]}
    workload = listeners.get("workload")
    assert workload is not None, "envoy-internal has no workload listener"
    assert workload["port"] == 10444
    assert workload["hostname"] == "cowork.${SECRET_DOMAIN}"
    (expression,) = workload["allowedRoutes"]["namespaces"]["selector"]["matchExpressions"]
    assert sorted(expression["values"]) == sorted(WORKLOAD_NAMESPACES)


def test_workload_listener_routes_name_their_listener(rendered: Path):
    unscoped = [
        name
        for name, spec in workload_namespace_routes(rendered)
        if not spec.get("hostnames")
        and any(
            ref.get("name") == "envoy-internal" and not ref.get("sectionName")
            for ref in spec["parentRefs"]
        )
    ]
    assert unscoped == [], f"would attach to the workload listener: {unscoped}"


def test_only_known_routes_use_the_workload_listener(rendered: Path):
    on_workload = {
        name
        for name, spec in workload_namespace_routes(rendered)
        if any(ref.get("sectionName") == "workload" for ref in spec["parentRefs"])
    }
    unexpected = sorted(on_workload - WORKLOAD_ROUTES)
    assert unexpected == [], f"only {sorted(WORKLOAD_ROUTES)} may use the workload listener"
