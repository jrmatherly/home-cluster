"""Routes whose requests cost money or act once: Envoy may retry only what never reached the app."""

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
def policies(tmp_path_factory: pytest.TempPathFactory):
    """Every BackendTrafficPolicy that targets an HTTPRoute, by the route's name."""
    out = tmp_path_factory.mktemp("render")
    env = os.environ | {"HOME_CLUSTER_CONFIG": str(CONFIG), "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(out)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    return {
        ref["name"]: doc
        for path in (out / "kubernetes/apps").rglob("httproute.yaml")
        for doc in yaml.safe_load_all(path.read_text())
        if doc and doc["kind"] == "BackendTrafficPolicy"
        for ref in doc["spec"]["targetRefs"]
        if ref["kind"] == "HTTPRoute"
    }


@pytest.mark.parametrize("route", sorted(SENT_ONCE))
def test_a_sent_request_is_never_retried(policies, route):
    spec = policies[route]["spec"]
    assert spec["mergeType"] == "JSONMerge"
    assert spec["retry"]["retryOn"]["triggers"] == [
        "connect-failure",
        "refused-stream",
        "reset-before-request",
    ]
