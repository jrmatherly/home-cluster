"""Routes with a policy that lets Envoy retry only what never reached the app.

The route cliproxyapi-cowork also carries model calls, but has no such policy: it follows the
gateway's `reset`, which replays a sent request.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / ".github/template-tests/valid/public.toml"
SENT_ONCE = {"cliproxyapi", "cowork-mcp-tools"}


@pytest.fixture(scope="module")
def routing(tmp_path_factory: pytest.TempPathFactory) -> list[dict]:
    """Every document in the rendered httproute.yaml files."""
    out = tmp_path_factory.mktemp("render")
    env = os.environ | {"HOME_CLUSTER_CONFIG": str(CONFIG), "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(out)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    return [
        doc
        for path in (out / "kubernetes/apps").rglob("httproute.yaml")
        for doc in yaml.safe_load_all(path.read_text())
        if doc
    ]


@pytest.mark.parametrize("route", sorted(SENT_ONCE))
def test_a_sent_request_is_never_retried(routing, route):
    [spec] = [
        doc["spec"]
        for doc in routing
        if doc["kind"] == "BackendTrafficPolicy"
        for ref in doc["spec"]["targetRefs"]
        if (ref["kind"], ref["name"]) == ("HTTPRoute", route)
    ]
    assert spec["mergeType"] == "JSONMerge"
    assert spec["retry"]["retryOn"]["triggers"] == [
        "connect-failure",
        "refused-stream",
        "reset-before-request",
    ]


def test_no_other_route_serves_the_model_proxy(routing):
    # A renamed or second route on this host would follow the gateway's `reset` again.
    names = [
        doc["metadata"]["name"]
        for doc in routing
        if doc["kind"] == "HTTPRoute" and "llms.${SECRET_DOMAIN}" in doc["spec"]["hostnames"]
    ]
    assert names == ["cliproxyapi"]
