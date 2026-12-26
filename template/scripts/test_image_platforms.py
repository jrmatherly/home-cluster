"""check.sh skips the one private image it cannot read, and nothing that only looks like it."""

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = "ghcr.io/jrmatherly/lockkeep-gateway:0.1.0rc2@sha256:" + "a" * 64


@pytest.mark.parametrize(
    ("image", "code"),
    [
        (PRIVATE, 0),
        ("ghcr.io/jrmatherly/lockkeep-gateway-x:1", 1),
        ("ghcr.io/jrmatherly/lockkeep:0.1.0rc2", 1),
        ("example.com/ghcr.io/jrmatherly/lockkeep-gateway:1", 1),
    ],
)
def test_only_the_private_gateway_image_is_skipped(tmp_path: Path, image: str, code: int):
    stubs = {
        "flate": f"echo '{json.dumps([image])}'",
        "docker": "echo denied; exit 1",
        # supply.sh lists the base ref's namespaces; the Stop hook's copy of the repo has no .git.
        "git": "exit 0",
        # macOS's mktemp ignores TMPDIR, and the sandbox refuses its default folder.
        "mktemp": f"echo '{tmp_path}/supply'",
    }
    for name, body in stubs.items():
        stub = tmp_path / name
        stub.write_text(f"#!/bin/sh\n{body}\n")
        stub.chmod(0o755)
    run = subprocess.run(
        [".github/image-platforms/check.sh", "HEAD"],
        cwd=ROOT,
        env=os.environ | {"PATH": f"{tmp_path}:{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == code, run.stdout + run.stderr
    assert (f"skipped {image}" in run.stdout) == (code == 0)
    assert (
        f"::error::no linux/amd64 build, or the registry read failed (see above): {image}"
        in run.stdout
    ) == (code == 1)
