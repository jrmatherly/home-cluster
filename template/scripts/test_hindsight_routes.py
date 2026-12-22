"""Hindsight's two model routes render apart: neither may carry the other's endpoint, key or egress.

The routes must never fall back to each other: a failing proxy must not start spending on the
API key (.claude/rules/apps/hindsight.md).
"""

import os
import re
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


def test_only_public_attaches_the_external_gateway(route):
    name, apps = route
    text = (apps / "hindsight/hindsight/app/httproute.yaml").read_text()
    assert ("name: envoy-external" in text) == (name == "proxy")
    # /metrics, /docs and /openapi.json answer without a key, so no other path may be routed.
    assert re.findall(r"value: (\S+)", text) == ["/v1", "/health"]


def test_the_tunnel_checks_access_before_it_serves_a_public_hindsight(route):
    name, apps = route
    release = yaml.safe_load((apps / "network/cloudflare-tunnel/app/helmrelease.yaml").read_text())
    config = release["spec"]["values"]["configMaps"]["config"]["data"]["config.yaml"]
    rules = yaml.safe_load(config)["ingress"]
    hosts = [rule.get("hostname") for rule in rules]
    if name == "api":
        assert "hindsight.${SECRET_DOMAIN}" not in hosts
        return
    # The first matching rule wins, and the wildcard checks nothing.
    rule = rules[hosts.index("hindsight.${SECRET_DOMAIN}")]
    wildcard = rules[hosts.index("*.${SECRET_DOMAIN}")]
    assert rules.index(rule) < rules.index(wildcard)
    access = rule["originRequest"].pop("access")
    assert access == {"required": True, "teamName": "example", "audTag": ["0123456789abcdef" * 4]}
    assert rule | {"hostname": wildcard["hostname"]} == wildcard
