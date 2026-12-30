"""Paths, `just` recipes and rule globs named in the rules, skills and docs exist."""

import re
import subprocess
from pathlib import Path, PurePath

import pytest

ROOT = Path(__file__).resolve().parents[2]
# Not apps/, scripts/ or src/: the notes use those for other repos' files too.
REPO_PATH = re.compile(
    r"(\.claude|\.github|\.mise|bootstrap|docs|images|kubernetes|talos|template)/"
)
SKILL_PATH = re.compile(r"(hooks|references|scripts|templates)/")
# Our pages are .mdx, so docs/**.md is another repo's guide; the sandbox creates .cc-writes.
FOREIGN = re.compile(r"docs/.*\.md$|\.claude/\.cc-writes$")


def git(*args: str, stdin: str | None = None) -> list[str]:
    done = subprocess.run(
        # Not the user's global ignore file, which CI doesn't have.
        ["git", "-c", "core.excludesFile=/dev/null", *args],
        check=False,
        cwd=ROOT,
        input=stdin,
        capture_output=True,
        text=True,
    )
    # check-ignore exits 1 when nothing is ignored.
    assert done.returncode in (0, 1), done.stderr
    return done.stdout.splitlines()


TRACKED = git("ls-files")
KNOWN = {str(p) for t in TRACKED for p in (Path(t), *Path(t).parents)}
DOCS = [
    t
    for t in TRACKED
    if t in ("CLAUDE.md", "README.md")
    or (t.startswith(".claude/") and t.endswith(".md"))
    or (t.startswith("docs/src/content/") and t.endswith((".md", ".mdx")))
]
RULES = [t for t in DOCS if t.startswith(".claude/rules/")]


def named_paths(doc: str, text: str) -> set[str]:
    """The repo paths in inline code, relative to the root, without a :line or #anchor."""
    skill = re.match(r"\.claude/skills/[^/]+/", doc)
    found = set()
    for span in re.findall(r"`([^`\s]+)`", text):
        path = re.split(r"[:#]", span.removeprefix("./"))[0].rstrip("/.,")
        if REPO_PATH.match(path) and not FOREIGN.match(path):
            found.add(path)
        elif skill and SKILL_PATH.match(path):
            found.add(skill.group() + path)
    return found


def exists(path: str) -> bool:
    if path in KNOWN:
        return True
    # <name>, ${name}, {a,b}, * and … each stand for any text.
    pattern = re.split(r"<[^>]*>|\$?\{[^}]*\}|\*+|…|\.\.\.", path)
    if len(pattern) == 1:
        return False
    regex = re.compile(".*".join(map(re.escape, pattern)))
    return any(regex.fullmatch(known) for known in KNOWN)


def recipes(justfile: str) -> set[str]:
    text = (ROOT / justfile).read_text()
    return set(re.findall(r"^@?([a-z][\w-]*)\b[^:\n]*:(?!=)", text, re.MULTILINE))


def modules() -> dict[str, str]:
    text = (ROOT / "justfile").read_text()
    return dict(re.findall(r"^mod\?? (\w+) '(\w+)'$", text, re.MULTILINE))


def missing_recipes(text: str) -> list[str]:
    """`just` calls in inline code or at the start of a line that name no recipe."""
    mods, root = modules(), recipes("justfile")
    bad = []
    for first, second in re.findall(
        r"(?:`|^[ \t]*)just ([a-z][\w-]*)(?: ([a-z][\w-]*))?", text, re.MULTILINE
    ):
        if first in mods:
            if second and second not in recipes(f"{mods[first]}/mod.just"):
                bad.append(f"just {first} {second}")
        elif first not in root:
            bad.append(f"just {first}")
    return bad


@pytest.mark.parametrize("doc", DOCS)
def test_named_paths_exist(doc: str):
    missing = [p for p in named_paths(doc, (ROOT / doc).read_text()) if not exists(p)]
    if not missing:
        return
    # A folder pattern in .gitignore matches only a path with a trailing slash.
    asked = "".join(f"{p}\n{p}/\n" for p in missing)
    ignored = {p.rstrip("/") for p in git("check-ignore", "--no-index", "--stdin", stdin=asked)}
    bad = sorted(set(missing) - ignored)
    assert not bad, f"{doc}: {bad} not in the repo; fix the path, or name its repo by URL"


@pytest.mark.parametrize("doc", DOCS)
def test_named_recipes_exist(doc: str):
    bad = missing_recipes((ROOT / doc).read_text())
    assert not bad, f"{doc}: {bad} not in `just --list --list-submodules`"


@pytest.mark.parametrize("rule", RULES)
def test_rule_globs_match(rule: str):
    front = re.match(r"---\n(.*?)\n---", (ROOT / rule).read_text(), re.DOTALL)
    for glob in re.findall(r'^\s*- "(.+)"$', front.group(1), re.MULTILINE) if front else []:
        assert any(PurePath(t).full_match(glob) for t in TRACKED), f"{rule}: {glob} matches no file"


def test_the_checks_find_what_is_missing():
    text = "`template/gone.py:3` `kubernetes/apps/<ns>/nope.yaml` `docs/setup.md` `apps/api/x.ts`"
    assert {p for p in named_paths("CLAUDE.md", text) if not exists(p)} == {
        "template/gone.py",
        "kubernetes/apps/<ns>/nope.yaml",
    }
    assert named_paths(".claude/skills/x/SKILL.md", "`scripts/a.py`") == {
        ".claude/skills/x/scripts/a.py"
    }
    assert exists("kubernetes/apps/<namespace>/kustomization.yaml")
    assert missing_recipes(
        "`just talos gone`\njust nope\n`just talos drain <node>` just because"
    ) == [
        "just talos gone",
        "just nope",
    ]
