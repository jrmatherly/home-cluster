"""Layout rules every app under template/config/kubernetes/apps follows (.claude/rules/flux-apps.md).

Each rule held on every app when it was written (2026-12-13); the exceptions are listed with why.
"""

import re
from pathlib import Path

import pytest

APPS = Path(__file__).resolve().parents[1] / "config/kubernetes/apps"
# Dot-folders are the sandbox's empty .claude/.cc-writes, never an app (templates.md).
NAMESPACES = sorted(p for p in APPS.iterdir() if p.is_dir() and not p.name.startswith("."))
APP_DIRS = sorted(
    a for ns in NAMESPACES for a in ns.iterdir() if a.is_dir() and not a.name.startswith(".")
)
KUSTOMIZATIONS = sorted(APPS.rglob("kustomization.yaml.j2"))

# An HTTPRoute with no NetworkPolicy of its own: these rely on another one, or have none by design.
ROUTE_WITHOUT_POLICY = {
    # The Flux webhook route to the operator's webhook-receiver; no policy selects it here.
    "flux-system/flux-instance",
}
# A namespace whose namespace.yaml sets no pod-security label (flux-apps.md, pod security).
NO_POD_SECURITY_LABEL = {
    # The operator marks the namespace ssa: Ignore; flux-instance's HelmRelease sets the label.
    "flux-system",
    # Carries no level, as read live on 2026-10-31.
    "kube-system",
}


def rel(path: Path) -> str:
    return str(path.relative_to(APPS))


def listed(kustomization: Path) -> list[str]:
    """The entries of `resources:` and `components:`, gated lines included."""
    entries, in_list = [], False
    for line in kustomization.read_text().splitlines():
        if re.match(r"^[A-Za-z]", line):
            in_list = line in ("resources:", "components:")
        elif in_list and (m := re.match(r"^\s*- (\S+)(?:\s+#.*)?$", line)):
            entries.append(m.group(1))
    return entries


@pytest.mark.parametrize("app", APP_DIRS, ids=rel)
def test_app_has_ks_and_app_kustomization(app: Path):
    assert (app / "ks.yaml.j2").is_file()
    assert (app / "app/kustomization.yaml.j2").is_file()


@pytest.mark.parametrize("kustomization", KUSTOMIZATIONS, ids=rel)
def test_listed_paths_exist(kustomization: Path):
    for entry in listed(kustomization):
        target = kustomization.parent / entry
        assert target.is_dir() or target.with_name(target.name + ".j2").is_file(), entry


@pytest.mark.parametrize("app", APP_DIRS, ids=rel)
def test_app_listed_in_namespace_kustomization(app: Path):
    assert f"./{app.name}/ks.yaml" in listed(app.parent / "kustomization.yaml.j2")


@pytest.mark.parametrize("app", APP_DIRS, ids=rel)
def test_ks_points_at_its_own_folder(app: Path):
    text = (app / "ks.yaml.j2").read_text()
    assert "interval: 1h" in text and "prune: true" in text
    for path in re.findall(r"^\s+path: (\S+)$", text, re.MULTILINE):
        assert path.startswith(f"./kubernetes/apps/{app.parent.name}/{app.name}/"), path
    for namespace in re.findall(r"^\s+targetNamespace: (\S+)$", text, re.MULTILINE):
        assert namespace == app.parent.name


@pytest.mark.parametrize(
    "app", [a for a in APP_DIRS if (a / "app/httproute.yaml.j2").is_file()], ids=rel
)
def test_route_has_network_policy(app: Path):
    # A namespace's shared folder may hold one policy for all its apps (media/shared).
    own = app / "app/networkpolicy.yaml.j2"
    shared = app.parent / "shared/app/networkpolicy.yaml.j2"
    assert own.is_file() or shared.is_file() or rel(app) in ROUTE_WITHOUT_POLICY


@pytest.mark.parametrize("namespace", NAMESPACES, ids=rel)
def test_namespace_sets_pod_security(namespace: Path):
    text = (namespace / "namespace.yaml.j2").read_text()
    has_label = "pod-security.kubernetes.io/enforce:" in text
    assert has_label != (namespace.name in NO_POD_SECURITY_LABEL)


def test_exceptions_are_still_needed():
    for app in ROUTE_WITHOUT_POLICY:
        assert (APPS / app / "app/httproute.yaml.j2").is_file(), app
        assert not (APPS / app / "app/networkpolicy.yaml.j2").is_file(), app


def test_listed_reads_entries_with_comments(tmp_path: Path):
    kustomization = tmp_path / "kustomization.yaml.j2"
    kustomization.write_text("resources:\n  - ./a.yaml # why\n  - ./b.yaml\nlabels: []\n")
    assert listed(kustomization) == ["./a.yaml", "./b.yaml"]
