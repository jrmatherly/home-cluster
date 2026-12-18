"""Runs test-auto-merge.sh under pytest, so CI and the Stop hook cover auto-merge.sh too."""

import subprocess
from pathlib import Path


def test_auto_merge_cases_pass():
    script = Path(__file__).with_name("test-auto-merge.sh")
    r = subprocess.run(
        ["bash", str(script)], capture_output=True, text=True, timeout=300, check=False
    )
    assert r.returncode == 0, r.stdout + r.stderr
