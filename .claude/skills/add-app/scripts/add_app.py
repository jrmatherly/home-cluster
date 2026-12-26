"""Draft a new Flux app's templates from a small TOML spec.

Usage (from anywhere): uv run --locked .claude/skills/add-app/scripts/add_app.py plan|apply <spec.toml>

`plan` prints the files it would create and edit, then the hand steps, and writes nothing.
`apply` writes those .j2 files and the namespace kustomization edit, then prints the same.
Neither ever opens cluster.toml. Exit 2 means refused, with the reason on stderr.
"""

import ast
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError

ROOT = Path(__file__).resolve().parents[4]
APPS = Path("template/config/kubernetes/apps")
APP_TEMPLATE_URL = "oci://ghcr.io/bjw-s-labs/helm/app-template"
# The stub's port, until the owner sets the app's real one.
PORT = 8080


def not_yaml_scalar(value: str) -> str:
    # The templates write the name unquoted, where YAML would read these as a bool, null or number.
    if re.fullmatch(r"true|false|yes|no|y|n|on|off|null|~|[0-9]+|0x[0-9a-f]+|0o[0-7]+", value):
        raise ValueError(f"{value!r} reads as a YAML bool, null or number")
    return value


Label = Annotated[
    str,
    Field(pattern=r"^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$"),
    AfterValidator(not_yaml_scalar),
]


class AppSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: Label
    name: Label
    # The OCI form is oci:<ref>:<tag> with no `//`; the script adds oci:// itself.
    chart: str = Field(pattern=r"^(app-template|oci:[^\s:/][^\s:]*:[^\s:]+)$")
    gate: str | None = None
    secret: Label | None = None
    route: Literal["internal", "external"] | None = None
    postgres: bool = False
    state: Literal["cache", "sole-copy"] | None = None


class Refused(Exception):
    pass


def computed_fields(root: Path) -> set[str]:
    tree = ast.parse((root / "template/scripts/validate.py").read_text())
    return {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and any(isinstance(d, ast.Name) and d.id == "computed_field" for d in node.decorator_list)
    }


def app_template_tag(root: Path) -> str:
    """The most common app-template pin in the tree, so Renovate keeps the stub current."""
    tags = Counter()
    for path in (root / "template/config").rglob("ocirepository.yaml.j2"):
        text = path.read_text()
        if APP_TEMPLATE_URL in text:
            tags.update(re.findall(r"^\s+tag: (\S+)$", text, re.MULTILINE))
    if not tags:
        raise Refused(f"no {APP_TEMPLATE_URL} pin found under template/config")
    return tags.most_common(1)[0][0]


def gated(text: str, gate: str | None) -> str:
    return f"#% if {gate} %#\n{text}#% endif %#\n" if gate else text


def ks(spec: AppSpec) -> str:
    depends = ""
    if spec.postgres:
        depends = (
            "  dependsOn:\n"
            "    - name: cloudnative-pg\n      namespace: cnpg-system\n"
            "    - name: plugin-barman-cloud\n      namespace: cnpg-system\n"
        )
    return f"""---
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: {spec.name}
spec:
{depends}  interval: 1h
  path: ./kubernetes/apps/{spec.namespace}/{spec.name}/app
  postBuild:
    substituteFrom:
      - name: cluster-secrets
        kind: Secret
  prune: true
  sourceRef:
    kind: GitRepository
    name: flux-system
    namespace: flux-system
  targetNamespace: {spec.namespace}
  wait: false
"""


def helmrelease(spec: AppSpec) -> str:
    head = f"""---
apiVersion: helm.toolkit.fluxcd.io/v2
kind: HelmRelease
metadata:
  name: {spec.name}
spec:
  chartRef:
    kind: OCIRepository
    name: {spec.name}
  interval: 1h
"""
    if spec.chart != "app-template":
        return head + "  values: {}\n"
    env_from = ""
    if spec.secret:
        env_from = (
            "            envFrom:\n"
            "              - secretRef:\n"
            f"                  name: {spec.name}-secret\n"
        )
    persistence = ""
    if spec.state:
        keep = f"        forceRename: {spec.name}\n        retain: true\n"
        persistence = (
            "    persistence:\n"
            "      data:\n"
            f"{keep if spec.state == 'sole-copy' else ''}"
            "        type: persistentVolumeClaim\n"
            "        storageClass: local-path\n"
            "        accessMode: ReadWriteOnce\n"
            "        size: 1Gi\n"
            "        globalMounts:\n"
            "          - path: /data\n"
        )
    return (
        head
        + f"""  values:
    controllers:
      {spec.name}:
        containers:
          app:
            image:
              repository: REPLACE-ME
              tag: REPLACE-ME
{env_from}            securityContext:
              allowPrivilegeEscalation: false
              readOnlyRootFilesystem: true
              capabilities: {{ drop: ["ALL"] }}
    defaultPodOptions:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        runAsGroup: 1000
        fsGroup: 1000
        seccompProfile: {{ type: RuntimeDefault }}
    service:
      app:
        ports:
          http:
            port: {PORT}
"""
        + persistence
    )


def ocirepository(spec: AppSpec, root: Path) -> str:
    if spec.chart == "app-template":
        url, tag = APP_TEMPLATE_URL, app_template_tag(root)
    else:
        ref, tag = spec.chart.removeprefix("oci:").rsplit(":", 1)
        url = f"oci://{ref}"
    return f"""---
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: {spec.name}
spec:
  interval: 15m
  layerSelector:
    mediaType: application/vnd.cncf.helm.chart.content.v1.tar+gzip
    operation: copy
  ref:
    tag: {tag}
  url: {url}
"""


def externalsecret(spec: AppSpec) -> str:
    return f"""---
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: {spec.name}
spec:
  refreshInterval: 1h
  secretStoreRef:
    kind: ClusterSecretStore
    name: onepassword-connect
  target:
    name: {spec.name}-secret
    creationPolicy: Owner
    template:
      data:
        REPLACE_ME: "{{{{ .REPLACE_ME }}}}"
  dataFrom:
    - extract:
        key: {spec.secret}
"""


def httproute(spec: AppSpec) -> str:
    return f"""---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: {spec.name}
spec:
  hostnames: ["{spec.name}.${{SECRET_DOMAIN}}"]
  parentRefs:
    - name: envoy-{spec.route}
      namespace: network
      sectionName: https
  rules:
    - backendRefs:
        - name: {spec.name}
          port: {PORT}
"""


def networkpolicy(spec: AppSpec) -> str:
    return f"""---
# Only the gateways may reach {spec.name}.
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: {spec.name}
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/name: {spec.name}
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: network
      ports:
        - protocol: TCP
          port: {PORT}
"""


def namespace_yaml(spec: AppSpec) -> str:
    return f"""---
apiVersion: v1
kind: Namespace
metadata:
  name: {spec.namespace}
  labels:
    pod-security.kubernetes.io/enforce: restricted
  annotations:
    kustomize.toolkit.fluxcd.io/prune: disabled
"""


def namespace_kustomization(spec: AppSpec) -> str:
    return f"""---
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: {spec.namespace}

resources:
  - ./namespace.yaml
  - ./{spec.name}/ks.yaml
"""


def insert_app_line(text: str, spec: AppSpec) -> str:
    """Add the app's ks.yaml line as the last resource, inside the file's outer gate if it has one."""
    lines = text.rstrip("\n").split("\n")
    outer = lines[0] if lines[0].startswith("#% if ") else None
    if outer and lines[-1] != "#% endif %#":
        raise Refused(
            "namespace kustomization opens a gate on its first line but does not close it last"
        )
    new = [f"  - ./{spec.name}/ks.yaml"]
    if spec.gate and outer != f"#% if {spec.gate} %#":
        new = [f"  #% if {spec.gate} %#", *new, "  #% endif %#"]
    at = len(lines) - 1 if outer else len(lines)
    return "\n".join(lines[:at] + new + lines[at:]) + "\n"


def changes(spec: AppSpec, root: Path) -> tuple[dict[Path, str], dict[Path, str]]:
    """Return (files to create, files to edit), each path relative to the repo root."""
    if spec.gate and spec.gate not in computed_fields(root):
        raise Refused(f"gate {spec.gate!r} is not a computed field in template/scripts/validate.py")
    if spec.secret and len(spec.name) > 27:
        raise Refused(f"name {spec.name!r} is over 27 characters, too long for an ExternalSecret")
    ns_dir = APPS / spec.namespace
    app_dir = ns_dir / spec.name
    if (root / app_dir).exists():
        raise Refused(f"{app_dir} already exists")

    app_files = {
        "helmrelease.yaml": helmrelease(spec),
        "ocirepository.yaml": ocirepository(spec, root),
    }
    if spec.secret:
        app_files["externalsecret.yaml"] = externalsecret(spec)
    if spec.route:
        app_files["httproute.yaml"] = httproute(spec)
        app_files["networkpolicy.yaml"] = networkpolicy(spec)
    listed = "".join(f"  - ./{name}\n" for name in sorted(app_files))
    app_files["kustomization.yaml"] = (
        "---\napiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nresources:\n"
        + listed
    )

    create = {app_dir / "ks.yaml.j2": gated(ks(spec), spec.gate)}
    create |= {app_dir / "app" / f"{n}.j2": gated(t, spec.gate) for n, t in app_files.items()}
    edit = {}
    ns_kustomization = ns_dir / "kustomization.yaml.j2"
    if (root / ns_dir).exists():
        if not (root / ns_kustomization).is_file():
            raise Refused(f"{ns_kustomization} is missing")
        edit[ns_kustomization] = insert_app_line((root / ns_kustomization).read_text(), spec)
    else:
        create[ns_dir / "namespace.yaml.j2"] = gated(namespace_yaml(spec), spec.gate)
        create[ns_kustomization] = gated(namespace_kustomization(spec), spec.gate)
    return create, edit


def section_step(spec: AppSpec, root: Path) -> str:
    schema = (
        "cluster.toml section, in four places (.claude/rules/validator.md): the validate.py model and "
        "computed field, the cluster.sample.toml block, cluster.schema.json via `just template schema`, "
        "and fixtures."
    )
    if not spec.gate:
        return "No gate, so no section is needed unless the app needs config. If it does: " + schema
    section = spec.gate.removesuffix("_enabled")
    sample = tomllib.loads((root / "cluster.sample.toml").read_text())
    if isinstance(sample.get(section), dict):
        return f"{schema} Then the owner runs `just template scaffold {section}`."
    return (
        f"{schema} Then the owner runs `just template scaffold <section>`: {spec.gate} is not "
        "`<section>_enabled` for a top-level section of cluster.sample.toml, so the section name "
        "is the owner's."
    )


def hand_steps(spec: AppSpec, root: Path) -> list[str]:
    stubs = "helmrelease.yaml.j2"
    if spec.route:
        stubs += ", httproute.yaml.j2 and networkpolicy.yaml.j2"
    steps = [
        (
            f"Fill the REPLACE-ME image and the stub port {PORT} in {stubs}; "
            "add probes and resources as the existing apps do."
        ),
        section_step(spec, root),
        (
            "Fixtures: .github/template-tests/valid/public.toml takes every gated branch; one invalid "
            "fixture per cross-field check, with its `# expect:` line."
        ),
    ]
    if spec.secret:
        steps.append(
            f"Secret: a row per field of the vault item {spec.secret!r} in template/scripts/secret_map.py, "
            "the REPLACE_ME key in the ExternalSecret's target.template replaced by those keys (.claude/rules/apps/external-secrets.md), "
            f"and, if a valuesFrom reads {spec.name}-secret, a placeholder for it in .github/flate/supply.yaml."
        )
    steps.append(
        f"Rule file .claude/rules/apps/{spec.name}.md with `paths:` on "
        f"template/config/kubernetes/apps/{spec.namespace}/**."
    )
    backup = "Backup: record the decision per .claude/rules/apps/volume-backup.md."
    if spec.state == "sole-copy":
        backup += (
            " After the first start, patch the claim's PV to Retain: kubectl patch pv <pv> -p "
            "'{\"spec\":{\"persistentVolumeReclaimPolicy\":\"Retain\"}}'."
        )
        if spec.chart != "app-template":
            backup += " Set the chart's own keep-the-claim options: the stub only does that for app-template."
    steps.append(backup)
    if spec.postgres:
        steps.append(
            "Postgres: the components/postgres component, its cluster.yaml, scheduledbackup.yaml and "
            "database NetworkPolicy, copied from an existing app such as kener (ks.yaml already "
            "depends on cnpg-system)."
        )
    steps.append(
        f"Docs: a scrubbed page under docs/src/content/docs/apps/ (.claude/rules/docs.md) and the "
        f"private guide private/{spec.name}-setup.md (owner)."
    )
    steps.append(
        "Lists that name several apps: README.md, .claude/skills/update-apps/references/apps.md (release "
        "notes and post-deploy check) and, under docs/src/content/docs/, apps/index.mdx and "
        "architecture/index.mdx. Also operations/disaster-recovery.mdx and operations/node-maintenance.mdx "
        "for a volume or a database, apps/volume-backup.mdx for a nightly volume copy, apps/pocket-id.mdx "
        "for a sign-in, apps/external-secrets.mdx for a vault item no section names, and "
        "apps/unifi-dns.mdx for a CoreDNS hosts entry."
    )
    return steps


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in ("plan", "apply"):
        print("usage: add_app.py plan|apply <spec.toml>", file=sys.stderr)
        return 2
    try:
        spec = AppSpec.model_validate(tomllib.loads(Path(argv[2]).read_text()))
        create, edit = changes(spec, ROOT)
    except ValidationError as error:
        for e in error.errors():
            print(f"refused: {'.'.join(map(str, e['loc']))}: {e['msg']}", file=sys.stderr)
        return 2
    except (Refused, OSError, tomllib.TOMLDecodeError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2

    for path in sorted(create):
        print(f"create {path}")
    for path in sorted(edit):
        print(f"edit {path}")
    if argv[1] == "apply":
        for path, text in (create | edit).items():
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / path).write_text(text)
    print("\nHand steps (not done by this script):")
    for i, step in enumerate(hand_steps(spec, ROOT), 1):
        print(f"{i}. {step}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
