"""A node's talos_version has to reach topf.yaml.

Without it the node follows the cluster's version on the next upgrade, and
nothing else fails: the field validates and topf renders either way.
"""

import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / ".github/template-tests/valid/public.toml"


def test_only_the_held_node_has_its_own_talos_version(tmp_path: Path):
    env = os.environ | {"HOME_CLUSTER_CONFIG": str(FIXTURE), "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(
        [sys.executable, "-m", "makejinja", "--output", str(tmp_path)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    nodes = yaml.safe_load((tmp_path / "talos/topf.yaml").read_text())["nodes"]
    pins = {node["host"]: node.get("talosVersion") for node in nodes}
    assert pins == {"k8s-0": None, "k8s-1": "v1.14.9", "k8s-2": None}
