"""Hindsight's two model routes render apart: neither may carry the other's endpoint, key or egress.

The routes must never fall back to each other: a failing proxy must not start spending on the
API key (.claude/rules/apps/hindsight.md).
"""

import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / ".github/template-tests/valid"


class Route(NamedTuple):
    fixture: str
    present: dict[str, str]
    absent: dict[str, str]


PROXY = {
    "helmrelease": "HINDSIGHT_API_LLM_BASE_URL: http://cliproxyapi.llms.svc.cluster.local:8317",
    "externalsecret": 'LLM_API_KEY: "{{ .PROXY_API_KEY }}"',
    "networkpolicy": "app.kubernetes.io/name: cliproxyapi",
}
API = {
    "externalsecret": 'LLM_API_KEY: "{{ .ANTHROPIC_API_KEY }}"',
    "networkpolicy": "cidr: 0.0.0.0/0",
}
ROUTES = {
    # public.toml also sets hindsight.public.
    "proxy": Route("public.toml", PROXY, API),
    "api": Route("hindsight-api-route.toml", API, PROXY | {"helmrelease": "LLM_BASE_URL"}),
}


@pytest.fixture(scope="module", params=ROUTES)
def route(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory):
    out = tmp_path_factory.mktemp(request.param)
    config = FIXTURES / ROUTES[request.param].fixture
    env = os.environ | {"HOME_CLUSTER_CONFIG": str(config), "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(out)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    return request.param, out / "kubernetes/apps"


def test_route_renders_only_its_own_endpoint_key_and_egress(route):
    name, apps = route
    app = apps / "hindsight/hindsight/app"
    for file, text in ROUTES[name].present.items():
        assert text in (app / f"{file}.yaml").read_text(), f"{name}: {file} lacks {text}"
    for file, text in ROUTES[name].absent.items():
        assert text not in (app / f"{file}.yaml").read_text(), f"{name}: {file} has {text}"


def test_only_the_proxy_route_reaches_the_proxy(route):
    name, apps = route
    proxy = apps / "llms/cliproxyapi/app"
    if name == "api":
        assert not proxy.exists()
        return
    assert "key: hindsight\n" in (proxy / "externalsecret.yaml").read_text()
    policy = (proxy / "networkpolicy.yaml").read_text()
    assert "kubernetes.io/metadata.name: hindsight\n" in policy


def test_only_public_is_served_outside_and_only_with_an_access_token(route):
    name, apps = route
    docs = yaml.safe_load_all((apps / "hindsight/hindsight/app/httproute.yaml").read_text())
    objects = {(doc["kind"], doc["metadata"]["name"]): doc["spec"] for doc in docs}
    gateways = {
        route_name: [parent["name"] for parent in spec["parentRefs"]]
        for (kind, route_name), spec in objects.items()
        if kind == "HTTPRoute"
    }
    # The api fixture sets the Access fields but not public, so they alone must open nothing.
    public = {"hindsight-public": ["envoy-external"]} if name == "proxy" else {}
    assert gateways == {"hindsight": ["envoy-internal"]} | public
    # /metrics, /docs and /openapi.json answer without a key, so no other path may be routed.
    # A rule without matches, or a match without a path, would route every path.
    for route_name in gateways:
        assert [rule.get("matches") for rule in objects["HTTPRoute", route_name]["rules"]] == [
            [
                {"path": {"type": "PathPrefix", "value": "/v1"}},
                {"path": {"type": "Exact", "value": "/health"}},
            ]
        ]
    policies = {key[1]: spec for key, spec in objects.items() if key[0] == "SecurityPolicy"}
    assert set(policies) == set(public)
    if public:
        policy = policies["hindsight-public"]
        assert [ref["name"] for ref in policy["targetRefs"]] == ["hindsight-public"]
        team = "https://example.cloudflareaccess.com"
        assert policy["jwt"] == {
            "providers": [
                {
                    "name": "cloudflare-access",
                    "issuer": team,
                    "audiences": ["0123456789abcdef" * 4],
                    "remoteJWKS": {"uri": f"{team}/cdn-cgi/access/certs"},
                    "extractFrom": {"headers": [{"name": "Cf-Access-Jwt-Assertion"}]},
                }
            ]
        }
