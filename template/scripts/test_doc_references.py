"""Paths, `just` recipes and rule globs named in the rules, skills and docs exist.

A path that .gitignore covers passes, because only the owner's checkout has it.
"""

import re
import subprocess
from pathlib import Path, PurePath

import pytest

ROOT = Path(__file__).resolve().parents[2]
if not (ROOT / ".git").exists():
    pytest.skip("the Stop hook's scratch copy has no Git index", allow_module_level=True)
# Not apps/, scripts/ or src/: this repo has none at its root, and the notes use them for other
# repos' files or as shorthand (kubernetes/apps/, a skill's scripts/).
REPO_PATH = re.compile(
    r"(\.claude|\.github|\.mise|bootstrap|docs|images|kubernetes|talos|template)/"
)
SKILL_PATH = re.compile(r"(hooks|references|scripts|templates)/")
# docs/**.md is mostly another repo's guide (our pages are .mdx), so docs/AGENT.md goes unchecked.
# The sandbox creates .cc-writes, which .gitignore doesn't list, and zz-probe.txt is an example.
FOREIGN = re.compile(r"docs/.*\.md$|\.claude/\.cc-writes$|kubernetes/zz-probe\.txt$")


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
    for word in " ".join(re.findall(r"`([^`\n]+)`", text)).split():
        path = re.split(r"[:#]", word.removeprefix("./"))[0].rstrip("/.,")
        if REPO_PATH.match(path) and not FOREIGN.match(path):
            found.add(path)
        elif skill and SKILL_PATH.match(path):
            found.add(skill.group() + path)
    return found


def exists(path: str) -> bool:
    if path in KNOWN:
        return True
    # <name>, ${name}, {a,b} and * stand for text within one folder; ** and … for any depth.
    parts = re.split(r"(<[^>]*>|\$?\{[^}]*\}|\*+|…|\.\.\.)", path)
    if len(parts) == 1:
        return False
    parts[1::2] = [".*" if p in ("**", "…", "...") else "[^/]*" for p in parts[1::2]]
    parts[::2] = map(re.escape, parts[::2])
    regex = re.compile("".join(parts))
    return any(regex.fullmatch(known) for known in KNOWN)


def dead_paths(doc: str, text: str) -> list[str]:
    missing = {p for p in named_paths(doc, text) if not exists(p)}
    if not missing:
        return []
    # A folder pattern in .gitignore matches only a path with a trailing slash.
    asked = "".join(f"{p}\n{p}/\n" for p in missing)
    ignored = {p.rstrip("/") for p in git("check-ignore", "--no-index", "--stdin", stdin=asked)}
    return sorted(missing - ignored)


def globs(rule: str) -> list[str]:
    front = re.match(r"---\n(.*?)\n---", rule, re.DOTALL)
    return re.findall(r"^\s*- [\"']?(.+?)[\"']?$", front.group(1), re.MULTILINE) if front else []


def recipes(justfile: str) -> set[str]:
    text = (ROOT / justfile).read_text()
    return set(re.findall(r"^@?([a-z][\w-]*)\b[^:\n]*:(?!=)", text, re.MULTILINE))


def modules() -> dict[str, str]:
    text = (ROOT / "justfile").read_text()
    return dict(re.findall(r"^mod\?? (\w+) '(\w+)'$", text, re.MULTILINE))


def missing_recipes(text: str) -> list[str]:
    """`just` calls that name no recipe: in inline code, at a line's start or after `&&`."""
    mods, root = modules(), recipes("justfile")
    bad = []
    for first, second in re.findall(
        r"(?:`|&& |^[ \t]*)just ([a-z][\w-]*)(?: ([a-z][\w-]*))?", text, re.MULTILINE
    ):
        if first in mods:
            if second and second not in recipes(f"{mods[first]}/mod.just"):
                bad.append(f"just {first} {second}")
        elif first not in root:
            bad.append(f"just {first}")
    return bad


@pytest.mark.parametrize("doc", DOCS)
def test_named_paths_exist(doc: str):
    bad = dead_paths(doc, (ROOT / doc).read_text())
    assert not bad, f"{doc}: {bad} not in the repo; fix the path, or name its repo by URL"


@pytest.mark.parametrize("doc", DOCS)
def test_named_recipes_exist(doc: str):
    bad = missing_recipes((ROOT / doc).read_text())
    assert not bad, f"{doc}: {bad} not a recipe in the justfile or its mod.just files"


@pytest.mark.parametrize("rule", RULES)
def test_rule_globs_match(rule: str):
    for glob in globs((ROOT / rule).read_text()):
        assert any(PurePath(t).full_match(glob) for t in TRACKED), f"{rule}: {glob} matches no file"


def test_the_checks_cover_every_kind_of_doc():
    assert {"CLAUDE.md", "README.md"} <= set(DOCS)
    for folder in (".claude/rules/", ".claude/skills/", "docs/src/content/"):
        assert any(d.startswith(folder) for d in DOCS), folder


def test_the_checks_find_what_is_missing():
    text = (
        "`template/gone.py:3` `uv run template/lost.py` `kubernetes/apps/<app>/ks.yaml` "
        "`talos/talosconfig` `talos/rendered` `docs/setup.md` `apps/api/x.ts` "
        "`kubernetes/apps/<ns>/<app>/ks.yaml` `kubernetes/**/ks.yaml`"
    )
    assert dead_paths("CLAUDE.md", text) == [
        "kubernetes/apps/<app>/ks.yaml",
        "template/gone.py",
        "template/lost.py",
    ]
    assert named_paths(".claude/skills/x/SKILL.md", "`scripts/a.py`") == {
        ".claude/skills/x/scripts/a.py"
    }
    text = "`just talos gone`\njust nope\n`just talos drain <node> && just lost` just because"
    assert missing_recipes(text) == ["just talos gone", "just nope", "just lost"]
    assert globs("---\npaths:\n  - \"a/**\"\n  - 'b'\n  - c\n---\n") == ["a/**", "b", "c"]
