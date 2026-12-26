"""Fixtures shared by the tests that read rendered manifests."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def public_docs(tmp_path_factory: pytest.TempPathFactory) -> list[dict]:
    """Every manifest under kubernetes/apps that the public.toml fixture renders."""
    out = tmp_path_factory.mktemp("public")
    env = os.environ | {
        "HOME_CLUSTER_CONFIG": str(ROOT / ".github/template-tests/valid/public.toml"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(out)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    return [
        doc
        for path in sorted((out / "kubernetes/apps").rglob("*.yaml"))
        for doc in yaml.safe_load_all(path.read_text())
        if isinstance(doc, dict) and "kind" in doc
    ]
