"""Layout rules every app under template/config/kubernetes/apps follows (.claude/rules/flux-apps.md).

Each rule held on every app when it was written (2026-12-13); the exceptions are listed with why.
"""

import re
from pathlib import Path

import pytest
import yaml
from conftest import render

APPS = Path(__file__).resolve().parents[1] / "config/kubernetes/apps"
# Dot-folders are the sandbox's empty .claude/.cc-writes, never an app (templates.md).
NAMESPACES = sorted(p for p in APPS.iterdir() if p.is_dir() and not p.name.startswith("."))
APP_DIRS = sorted(
    a for ns in NAMESPACES for a in ns.iterdir() if a.is_dir() and not a.name.startswith(".")
)
KUBERNETES = APPS.parent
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
    return str(path.relative_to(APPS if APPS in path.parents else KUBERNETES))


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


@pytest.mark.parametrize("kustomization", KUSTOMIZATIONS, ids=rel)
def test_every_manifest_is_listed(kustomization: Path):
    # Flux skips an unlisted file without an error, and a policy in it protects nothing.
    files = {p.name.removesuffix(".j2") for p in kustomization.parent.glob("*.yaml.j2")}
    assert files - {"kustomization.yaml"} <= {e.removeprefix("./") for e in listed(kustomization)}


# The two fixtures take different branches of the gates that a manifest and its kustomization share.
@pytest.mark.parametrize("fixture", ["public", "media-without-plex"])
def test_every_rendered_manifest_is_listed(fixture: str, tmp_path: Path):
    unlisted = []
    for path in render(fixture, tmp_path).rglob("kustomization.yaml"):
        doc = yaml.safe_load(path.read_text())
        entries = doc.get("resources", []) + doc.get("components", [])
        names = {e.removeprefix("./") for e in entries} | {path.name}
        unlisted += [
            str(f.relative_to(tmp_path))
            for f in path.parent.glob("*.yaml")
            if f.name not in names and f.read_text().strip()
        ]
    assert not unlisted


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


TEMPLATES = sorted(KUBERNETES.rglob("*.j2"))
TOPF = KUBERNETES.parent / "talos/topf.yaml.j2"
# Kustomizations that cannot substitute from cluster-secrets.
NO_SUBSTITUTE_FROM = {
    # ESO and Connect build cluster-secrets, so they cannot wait for it.
    "external-secrets/external-secrets",
    "external-secrets/onepassword-connect",
    # Holds no ${...} placeholder.
    "kube-system/etcd-snapshot",
}
# The one `# renovate:` pin Renovate's managers cannot find: the template does not parse as YAML.
RENOVATE_COMMENT_ALLOWED = {"network/cloudflare-tunnel/app/helmrelease.yaml.j2"}


def documents(path: Path) -> list[str]:
    return re.split(r"^---$", path.read_text(), flags=re.MULTILINE)


def find(pattern: str, text: str, where: str) -> str:
    """Group 1 of a multiline search, failing with the file instead of an AttributeError."""
    match = re.search(pattern, text, re.MULTILINE)
    assert match, f"{where}: expected a line matching {pattern!r}; update this test if it moved"
    return match.group(1)


def of_kind(kind: str) -> list[tuple[Path, str]]:
    return [
        (path, doc)
        for path in TEMPLATES
        for doc in documents(path)
        if re.search(rf"^kind: {kind}$", doc, re.MULTILINE)
    ]


def siblings(lines: list[str], i: int) -> set[str]:
    """The lines beside line i in its YAML mapping (same indent, no shallower line between)."""
    indent = len(lines[i]) - len(lines[i].lstrip())
    found = set()
    for step in (-1, 1):
        j = i
        while 0 <= j < len(lines) and (
            not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) >= indent
        ):
            if len(lines[j]) - len(lines[j].lstrip()) == indent:
                found.add(lines[j].strip())
            j += step
    return found


@pytest.mark.parametrize("app", APP_DIRS, ids=rel)
def test_ks_uses_flux_system_and_cluster_secrets(app: Path):
    docs = [d for d in documents(app / "ks.yaml.j2") if "kind: Kustomization" in d]
    assert docs, f"{rel(app)}/ks.yaml.j2: no Flux Kustomization found"
    for text in docs:
        assert re.search(r"sourceRef:\n\s+kind: GitRepository\n\s+name: flux-system\n", text), (
            f"{rel(app)}/ks.yaml.j2: set sourceRef to GitRepository flux-system"
        )
        if rel(app) not in NO_SUBSTITUTE_FROM:
            assert re.search(r"substituteFrom:\n\s+- name: cluster-secrets\n", text), (
                f"{rel(app)}/ks.yaml.j2: add postBuild.substituteFrom Secret cluster-secrets"
            )


@pytest.mark.parametrize(
    "app", [a for a in APP_DIRS if (a / "app/cluster.yaml.j2").is_file()], ids=rel
)
def test_postgres_app_depends_on_cnpg(app: Path):
    text = (app / "ks.yaml.j2").read_text()
    for dep in ("cloudnative-pg", "plugin-barman-cloud"):
        assert re.search(rf"- name: {dep}\n\s+namespace: cnpg-system", text), (
            f"{rel(app)}/ks.yaml.j2: a CloudNativePG Cluster needs dependsOn {dep} in cnpg-system"
        )


def test_no_renovate_comments():
    found = {rel(p) for p in TEMPLATES if "# renovate:" in p.read_text()}
    assert found <= RENOVATE_COMMENT_ALLOWED, (
        f"{sorted(found - RENOVATE_COMMENT_ALLOWED)}: drop the `# renovate:` comment; "
        "Renovate's flux and helm-values managers read .yaml.j2 without it"
    )


@pytest.mark.parametrize("app", [a for a in APP_DIRS if (a / "app/dashboards").is_dir()], ids=rel)
def test_dashboards_have_sidecar_label(app: Path):
    text = (app / "app/kustomization.yaml.j2").read_text()
    for needle in ("disableNameSuffixHash: true", 'grafana_dashboard: "1"'):
        assert needle in text, (
            f"{rel(app)}/app/kustomization.yaml.j2: dashboard ConfigMap needs {needle}"
        )


@pytest.mark.parametrize(
    "release",
    [p for p in TEMPLATES if p.name == "helmrelease.yaml.j2"],
    ids=rel,
)
def test_retain_comes_with_force_rename(release: Path):
    lines = release.read_text().splitlines()
    for i, line in enumerate(lines):
        if line.strip() != "type: persistentVolumeClaim":
            continue
        keys = {s.split(":")[0] for s in siblings(lines, i)}
        assert ("retain" in keys) == ("forceRename" in keys), (
            f"{rel(release)}:{i + 1}: set forceRename: <claim name> and retain: true together"
        )


def cluster_secret_keys() -> set[str]:
    source = APPS / "external-secrets/onepassword-connect/app/clusterexternalsecret.yaml.j2"
    data = source.read_text().split("template:\n", 1)[1].split("dataFrom:", 1)[0]
    return set(re.findall(r"^\s+([A-Z][A-Z0-9_]*):", data, re.MULTILINE))


def test_placeholders_are_cluster_secrets():
    keys = cluster_secret_keys()
    assert "SECRET_DOMAIN" in keys
    bad = [
        f"{rel(p)}: ${{{name}}}"
        for p in TEMPLATES
        # The name before any envsubst operator (${SECRET_DOMAIN/./-}). Flux leaves a resource with this annotation alone (ai-kb's own ${NAME}, Grafana's).
        if "kustomize.toolkit.fluxcd.io/substitute: disabled" not in p.read_text()
        for name in re.findall(r"(?<!\$)\$\{(\w*)", p.read_text())
        if name not in keys
    ]
    assert not bad, (
        f"{bad}: Flux substitutes every ${{...}} from cluster-secrets ({sorted(keys)}); "
        "use $VAR or $(...) in scripts, or annotate the resource substitute: disabled"
    )


def test_scheduled_backups_target_primary():
    for path, doc in of_kind("ScheduledBackup"):
        # On a quiet database a replica's backup ended in a WAL segment left unarchived for days.
        assert re.search(r"^  target: primary$", doc, re.MULTILINE), (
            f"{rel(path)}: set spec.target: primary on the ScheduledBackup"
        )


def test_talosctl_matches_talos_version():
    cronjob = APPS / "kube-system/etcd-snapshot/app/cronjob.yaml.j2"
    tag = find(r"talosctl:(v[\d.]+)", cronjob.read_text(), rel(cronjob))
    version = find(r"^talosVersion: (\S+)$", TOPF.read_text(), "talos/topf.yaml.j2")

    def parts(v: str) -> tuple[int, ...]:
        return tuple(int(n) for n in v.lstrip("v").split("."))

    # Renovate bumps the talosctl image alone (7a14ee44, 16bc2a0e), so a newer patch is fine;
    # a client on another minor, or older than the nodes, is not.
    assert parts(tag)[:2] == parts(version)[:2] and parts(tag) >= parts(version), (
        f"{rel(cronjob)}: talosctl {tag} must be on talosVersion {version}'s minor "
        "(talos/topf.yaml.j2) and not older; move them together across a minor"
    )


EXTERNAL_SECRETS = of_kind("ExternalSecret")


@pytest.mark.parametrize(
    ("path", "doc"), EXTERNAL_SECRETS, ids=[rel(p) for p, _ in EXTERNAL_SECRETS]
)
def test_external_secret_conventions(path: Path, doc: str):
    where = rel(path)
    assert path.name.endswith("externalsecret.yaml.j2"), (
        f"{where}: name the file externalsecret.yaml.j2 or <purpose>-externalsecret.yaml.j2"
    )
    name = find(r"^metadata:\n(?:  .*\n)*?  name: (\S+)$", doc, where)
    assert len(name) <= 27, f"{where}: ExternalSecret {name} is over 27 characters (ESO issue 7264)"
    assert re.search(r"^  target:\n(    .*\n)*    template:$", doc, re.MULTILINE), (
        f"{where}: list the Secret's keys in spec.target.template; an extract returns every field"
    )
    assert re.search(r"^  refreshInterval: 1h$", doc, re.MULTILINE), (
        f"{where}: set spec.refreshInterval: 1h"
    )


# OpenRouter bypasses the proxy, Gmail inbox OAuth stays off, a social credential adds a sign-in
# anyone there can use, Sentry/PostHog/Stripe are unused, and one replica rate-limits in memory.
ASSAY_UNSET_ENV = re.compile(
    r"\b(OPENROUTER_API_KEY|LINKEDIN_\w+|GMAIL_INBOX_CLIENT_(ID|SECRET)|GITHUB_\w+"
    r"|GOOGLE_(?!MAPS_)\w+|FACEBOOK_\w+|TWITTER_\w+|NEXT_PUBLIC_SENTRY_DSN"
    r"|NEXT_PUBLIC_POSTHOG_\w+|STRIPE_\w+|UPSTASH_\w+|REDIS_\w+)\b"
)


@pytest.mark.parametrize("name", ["helmrelease.yaml.j2", "externalsecret.yaml.j2"])
def test_assay_env_stays_unset(name: str):
    path = APPS / "assay/assay/app" / name
    # YAML comments may name a key to say why it stays unset; makejinja tags start #{ #% #|.
    text = re.sub(r"(?m)^\s*#(?![{%|]).*$", "", path.read_text())
    found = sorted({m.group(0) for m in ASSAY_UNSET_ENV.finditer(text)})
    assert not found, f"{rel(path)}: remove {found}; the comment above ASSAY_UNSET_ENV says why"


def test_workspaces_cel_has_no_dollar():
    path = APPS / "workspaces/workspaces/app/admissionpolicy.yaml.j2"
    rest = path.read_text().replace("${SECRET_DOMAIN}", "")
    assert "$" not in rest, (
        f"{rel(path)}: remove the `$` from the CEL; Flux substitution rewrites it "
        "(only ${SECRET_DOMAIN} may appear)"
    )


def test_mcp_policy_seed_is_single_and_create_once():
    seeds = [
        (p, d)
        for p, d in of_kind("MCPAuthzConfig")
        if re.search(r"^  name: mcp-policy$", d, re.MULTILINE)
    ]
    assert len(seeds) == 1, (
        f"{[rel(p) for p, _ in seeds]}: declare MCPAuthzConfig mcp-policy once, in mcp/tools; "
        "open-cowork owns the live spec"
    )
    assert "kustomize.toolkit.fluxcd.io/ssa: IfNotPresent" in seeds[0][1], (
        f"{rel(seeds[0][0])}: keep the ssa: IfNotPresent annotation on mcp-policy"
    )


def test_open_cowork_vmcp_name_matches_role():
    env = (APPS / "open-cowork/open-cowork/app/helmrelease.yaml.j2").read_text()
    vmcp = find(r"MCP_VMCP_NAME: (\S+)", env, "open-cowork/open-cowork/app/helmrelease.yaml.j2")
    rbac = APPS / "mcp/tools/app/rbac.yaml.j2"
    deployments = find(
        r'resources: \["deployments"\]\n\s+resourceNames: \[([^\]]*)\]', rbac.read_text(), rel(rbac)
    )
    assert f'"{vmcp}"' in deployments, (
        f"{rel(rbac)}: Role open-cowork's deployments resourceNames must name MCP_VMCP_NAME {vmcp}"
    )


def test_no_route_to_internal_port():
    for path, doc in of_kind("HTTPRoute"):
        # mcp/tools serves on 8081 too, so the port only counts on a route to open-cowork.
        to_open_cowork = "open-cowork" in doc and re.search(r"port: 8081\b", doc)
        assert "open-cowork-internal" not in doc and not to_open_cowork, (
            f"{rel(path)}: never route open-cowork-internal or :8081; the token exchange returns "
            "a live provider token"
        )


def test_listed_reads_entries_with_comments(tmp_path: Path):
    kustomization = tmp_path / "kustomization.yaml.j2"
    kustomization.write_text("resources:\n  - ./a.yaml # why\n  - ./b.yaml\nlabels: []\n")
    assert listed(kustomization) == ["./a.yaml", "./b.yaml"]
