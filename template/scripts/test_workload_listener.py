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
WORKLOAD_HOST = "cowork.${SECRET_DOMAIN}"
COWORK_MODEL_ROUTE = {
    "group": "gateway.networking.k8s.io",
    "kind": "HTTPRoute",
    "name": "cliproxyapi-cowork",
}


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


def attaches_to_workload(spec: dict) -> bool:
    """Whether a route attaches to the workload listener under Gateway API rules.

    A parentRef naming the listener attaches. One naming envoy-internal without a
    sectionName attaches to every listener whose hostname intersects the route's:
    no hostnames, the listener's own host, or a wildcard covering it.
    """
    hostnames = spec.get("hostnames") or []
    host_matches = not hostnames or any(
        host == WORKLOAD_HOST or (host.startswith("*.") and WORKLOAD_HOST.endswith(host[1:]))
        for host in hostnames
    )
    for ref in spec["parentRefs"]:
        if ref.get("name") != "envoy-internal":
            continue
        section = ref.get("sectionName")
        if section == "workload" or (not section and host_matches):
            return True
    return False


def names_workload(spec: dict) -> bool:
    return any(ref.get("sectionName") == "workload" for ref in spec["parentRefs"])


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


def internal_ref(section: str | None = None) -> dict:
    ref = {"name": "envoy-internal", "namespace": "network"}
    return ref | {"sectionName": section} if section else ref


@pytest.mark.parametrize(
    ("hostnames", "section", "attaches"),
    [
        (None, None, True),
        (["cowork.${SECRET_DOMAIN}"], None, True),
        (["*.${SECRET_DOMAIN}"], None, True),
        (["llms.${SECRET_DOMAIN}"], None, False),
        (["cowork.${SECRET_DOMAIN}"], "https", False),
        (None, "workload", True),
    ],
)
def test_attaches_to_workload_follows_gateway_api_matching(hostnames, section, attaches):
    spec = {"parentRefs": [internal_ref(section)]} | ({"hostnames": hostnames} if hostnames else {})
    assert attaches_to_workload(spec) is attaches


def test_no_route_attaches_to_the_workload_listener_by_default(rendered: Path):
    implicit = [
        name
        for name, spec in workload_namespace_routes(rendered)
        if attaches_to_workload(spec) and not names_workload(spec)
    ]
    assert implicit == [], f"attach to the workload listener without naming it: {implicit}"


def test_only_known_routes_use_the_workload_listener(rendered: Path):
    on_workload = {
        name for name, spec in workload_namespace_routes(rendered) if attaches_to_workload(spec)
    }
    unexpected = sorted(on_workload - WORKLOAD_ROUTES)
    assert unexpected == [], f"only {sorted(WORKLOAD_ROUTES)} may use the workload listener"


def test_mcp_tools_route_reaches_workload_pods(rendered: Path):
    routes = dict(workload_namespace_routes(rendered))
    assert "cowork-mcp-tools" in routes
    assert names_workload(routes["cowork-mcp-tools"])


def test_cowork_model_route_refuses_any_query_string(rendered: Path):
    # Envoy matches query names undecoded and CPA decodes them, so only refusing every query
    # string stops a client key in ?k%65y=.
    policies = [
        doc
        for path in (rendered / "kubernetes/apps/llms").rglob("*.yaml")
        for doc in documents(path)
        if doc.get("kind") == "SecurityPolicy"
        and doc["spec"].get("targetRefs") == [COWORK_MODEL_ROUTE]
    ]
    assert len(policies) == 1, "cliproxyapi-cowork needs exactly one SecurityPolicy"
    authorization = policies[0]["spec"]["authorization"]
    assert authorization["defaultAction"] == "Deny"
    assert authorization["rules"] == [
        {"name": "no-query-string", "action": "Allow", "cel": "!request.path.contains('?')"}
    ]
