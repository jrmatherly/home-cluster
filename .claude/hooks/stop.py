# /// script
# requires-python = ">=3.12"
# ///
"""Stop hook: block the turn while template changes fail the template checks.

Renders every valid fixture in a scratch copy of the working tree, so it never
needs the real cluster.toml or secrets, then runs the checks CI runs. Prints a
block decision with the failure so Claude fixes it before finishing; prints
nothing when nothing relevant changed, the last passing state is unchanged, or
the checks pass.
"""

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path.cwd()))
WATCHED = [
    "template",
    "cluster.sample.toml",
    "cluster.schema.json",
    "makejinja.toml",
    "pyproject.toml",
    "uv.lock",
    ".github/template-tests",
    ".oxfmtrc.json",
    ".mise",
    ".claude/skills",
]
FIXTURES = ROOT / ".github/template-tests/valid"
# Full validation on the fixture that enables the most features; the rest only
# render and format-check, which is where undefined variables in conditional
# branches show up.
FULL_FIXTURE = "public"
STAMP_DIR = (
    Path(tempfile.gettempdir())
    / f"home-cluster-stop-{hashlib.sha256(str(ROOT).encode()).hexdigest()[:12]}"
)
PASS_STAMP = STAMP_DIR / "pass"
FAIL_STAMP = STAMP_DIR / "fail"
RENDERED = ["bootstrap", "kubernetes", "talos"]
NETWORK_ERROR = re.compile(
    r"no such host|dial tcp|connection refused|i/o timeout|could not (fetch|download)|TLS handshake"
    r"|failed downloading schema|failed to download|tunnel error",
    re.IGNORECASE,
)


def run(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=False)


# oxfmt's timing line differs per fixture and would split one failure into one per fixture.
NOISE = re.compile(r"^(Finished in |Checking formatting)")


def tail(result: subprocess.CompletedProcess, lines: int = 20) -> str:
    kept = [x for x in (result.stdout + result.stderr).strip().splitlines() if not NOISE.match(x)]
    return "\n".join(kept[-lines:])


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def state_hash() -> str | None:
    # Diff against origin/main, so committing a broken change (on main too, where
    # merge-base with local main is HEAD) does not hide it from the check.
    base = subprocess.run(
        ["git", "merge-base", "HEAD", "origin/main"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    diff = git("diff", base.stdout.strip() if base.returncode == 0 else "HEAD", "--", *WATCHED)
    untracked = git("ls-files", "--others", "--exclude-standard", "--", *WATCHED).splitlines()
    if not diff and not untracked:
        return None
    digest = hashlib.sha256(diff.encode())
    for path in untracked:
        digest.update(path.encode() + (ROOT / path).read_bytes())
    return digest.hexdigest()


def tool_env(scratch: Path) -> dict[str, str]:
    mise = json.loads(
        subprocess.run(
            ["mise", "env", "-C", str(ROOT), "--json"], capture_output=True, text=True, check=True
        ).stdout
    )
    return {
        **os.environ,
        **mise,
        "PYTHONDONTWRITEBYTECODE": "1",
        # Reuse the repo's venv instead of building one per scratch copy.
        "UV_PROJECT_ENVIRONMENT": str(ROOT / ".venv"),
        "KUBECONFIG": str(scratch / "kubeconfig"),
        "TALOSCONFIG": str(scratch / "talos/talosconfig"),
    }


def make_scratch() -> Path:
    scratch = Path(tempfile.mkdtemp(prefix="home-cluster-check-"))
    for path in git("ls-files", "--cached", "--others", "--exclude-standard").splitlines():
        src = ROOT / path
        if src.is_file():
            (scratch / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, scratch / path)
    return scratch


def check(scratch: Path, env: dict[str, str]) -> tuple[list[str], bool]:
    """Return the failures, and whether every check ran (kubeconform is skipped offline)."""
    if not (FIXTURES / f"{FULL_FIXTURE}.toml").is_file():
        raise FileNotFoundError(f"full-validation fixture {FULL_FIXTURE}.toml is missing")
    complete = True
    # (check, output) -> fixtures, so one broken template reports once, not per fixture.
    failures: dict[tuple[str, str], list[str]] = {}
    skills = sorted(str(p.relative_to(scratch)) for p in scratch.glob(".claude/skills/*/scripts"))
    r = run(
        ["uv", "run", "--quiet", "--locked", "pytest", "template/scripts", *skills, "-q"],
        scratch,
        env,
    )
    # Only when pytest never ran: a test's own output may mention a network error.
    if r.returncode and NETWORK_ERROR.search(r.stdout + r.stderr) and " passed" not in r.stdout:
        complete = False
    elif r.returncode:
        failures[("pytest template/scripts .claude/skills/*/scripts", tail(r))] = []
    # The whole repo, not only the rendered trees: TOML fixtures and other tracked
    # files drifted for months while only rendered output was checked.
    r = run(["oxfmt", "--check", "."], ROOT, env)
    if r.returncode:
        failures[("oxfmt --check on the repo", tail(r))] = []

    for fixture in sorted(FIXTURES.glob("*.toml"), key=lambda f: f.stem != FULL_FIXTURE):
        for rendered in RENDERED:
            shutil.rmtree(scratch / rendered, ignore_errors=True)
        shutil.copy2(fixture, scratch / "cluster.toml")

        r = run(["uv", "run", "--quiet", "--locked", "--no-dev", "makejinja"], scratch, env)
        if r.returncode and NETWORK_ERROR.search(r.stdout + r.stderr):
            complete = False
            break
        if r.returncode:
            failures.setdefault(("render", tail(r, 5)), []).append(fixture.name)
            continue
        r = run(
            ["oxfmt", "--check", "./bootstrap", "./kubernetes", "./talos"],
            scratch,
            env,
        )
        if r.returncode:
            failures.setdefault(("oxfmt --check on rendered output", tail(r)), []).append(
                fixture.name
            )
        if fixture.stem != FULL_FIXTURE:
            continue

        r = run(["bash", "template/resources/kubeconform.sh", "kubernetes"], scratch, env)
        if r.returncode and NETWORK_ERROR.search(r.stdout + r.stderr):
            complete = False
        elif r.returncode:
            failures.setdefault(("kubeconform", tail(r)), []).append(fixture.name)
        r = run(
            ["topf", "render", "--confirm=false", "--output", str(scratch / ".topf-out")],
            scratch / "talos",
            env,
        )
        if r.returncode:
            failures.setdefault(("topf render", tail(r, 5)), []).append(fixture.name)
    return [
        f"{name}{f' ({", ".join(fixtures)})' if fixtures else ''}\n{output}"
        for (name, output), fixtures in failures.items()
    ], complete


def timed_out(*_: object) -> None:
    raise TimeoutError("the checks took over 170 s")


def main() -> int:
    # A hook timeout sends SIGTERM; as SystemExit it still runs the finally that removes the scratch copy.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    # Claude Code discards a timed-out hook's output, so stop before its 180 s limit.
    signal.signal(signal.SIGALRM, timed_out)
    signal.alarm(170)
    payload = json.load(sys.stdin)
    if not (ROOT / "template").is_dir():
        return 0
    current = state_hash()
    if current is None or (PASS_STAMP.is_file() and PASS_STAMP.read_text() == current):
        return 0
    # Already blocked once and nothing changed since: let the turn end rather
    # than loop on a failure Claude has not touched.
    if (
        payload.get("stop_hook_active")
        and FAIL_STAMP.is_file()
        and FAIL_STAMP.read_text() == current
    ):
        return 0
    STAMP_DIR.mkdir(exist_ok=True)

    scratch = make_scratch()
    try:
        env = tool_env(scratch)
        failures, complete = check(scratch, env)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    if failures:
        # JSON, not exit 2: Claude Code lets the turn end when stderr says "No such file".
        reason = "Template checks failed (fixtures in .github/template-tests/valid). Fix these before finishing:\n\n"
        FAIL_STAMP.write_text(current)
        print(json.dumps({"decision": "block", "reason": reason + "\n\n".join(failures)}))
        return 0
    if complete:
        PASS_STAMP.write_text(current)
    else:
        print(
            json.dumps(
                {"systemMessage": "Template checks incomplete: a network error skipped some"}
            )
        )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        # Fail open: a broken hook must not trap the session, but tell the user.
        print(json.dumps({"systemMessage": f"Template check hook skipped: {error!r}"}))
        sys.exit(0)
