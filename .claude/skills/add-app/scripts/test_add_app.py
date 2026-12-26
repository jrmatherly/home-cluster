import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve().parent / "add_app.py"
APPS = "template/config/kubernetes/apps"
# default: ungated; kener: gated namespace with an existing app; media: nested gates.
COPIED = [
    f"{APPS}/default",
    f"{APPS}/kener",
    f"{APPS}/media/kustomization.yaml.j2",
    "template/scripts/validate.py",
    "cluster.sample.toml",
]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for rel in COPIED:
        src, dst = ROOT / rel, tmp_path / rel
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    script = tmp_path / ".claude/skills/add-app/scripts/add_app.py"
    script.parent.mkdir(parents=True)
    shutil.copy2(SCRIPT, script)
    (tmp_path / "cluster.toml").write_bytes(b"# fixture, not a real config\n[x]\ny = 1\n")
    return tmp_path


def run(repo: Path, command: str, spec: str) -> subprocess.CompletedProcess[str]:
    spec_file = repo.parent / "spec.toml"
    spec_file.write_text(spec)
    return subprocess.run(
        [
            sys.executable,
            str(repo / ".claude/skills/add-app/scripts/add_app.py"),
            command,
            spec_file,
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def snapshot(repo: Path) -> dict[str, bytes]:
    return {str(p.relative_to(repo)): p.read_bytes() for p in repo.rglob("*") if p.is_file()}


MINIMAL = 'namespace = "default"\nname = "probe"\nchart = "app-template"\n'


def test_plan_lists_every_file(repo: Path):
    r = run(repo, "plan", MINIMAL)
    assert r.returncode == 0, r.stderr
    created = {line.split()[1] for line in r.stdout.splitlines() if line.startswith("create ")}
    edited = {line.split()[1] for line in r.stdout.splitlines() if line.startswith("edit ")}
    base = f"{APPS}/default/probe"
    assert created == {
        f"{base}/ks.yaml.j2",
        f"{base}/app/kustomization.yaml.j2",
        f"{base}/app/helmrelease.yaml.j2",
        f"{base}/app/ocirepository.yaml.j2",
    }
    assert edited == {f"{APPS}/default/kustomization.yaml.j2"}


def test_secret_adds_externalsecret_and_map_row(repo: Path):
    r = run(repo, "plan", MINIMAL + 'secret = "probe"\n')
    assert r.returncode == 0, r.stderr
    assert f"create {APPS}/default/probe/app/externalsecret.yaml.j2" in r.stdout
    assert "template/scripts/secret_map.py" in r.stdout


def test_externalsecret_stub_passes_the_convention_test(repo: Path):
    r = run(repo, "apply", MINIMAL + 'secret = "probe"\n')
    assert r.returncode == 0, r.stderr
    stub = (repo / APPS / "default/probe/app/externalsecret.yaml.j2").read_text()
    # template/scripts/test_app_conventions.py wants the keys under spec.target.template.
    assert '    template:\n      data:\n        REPLACE_ME: "{{ .REPLACE_ME }}"\n' in stub


def test_long_name_with_a_secret_refused(repo: Path):
    spec = f'namespace = "default"\nname = "{"a" * 28}"\nchart = "app-template"\n'
    assert run(repo, "plan", spec).returncode == 0
    r = run(repo, "plan", spec + 'secret = "probe"\n')
    assert r.returncode == 2
    assert "27 characters" in r.stderr


def test_route_adds_httproute_and_networkpolicy(repo: Path):
    r = run(repo, "apply", MINIMAL + 'route = "internal"\n')
    assert r.returncode == 0, r.stderr
    app = repo / APPS / "default/probe/app"
    assert "envoy-internal" in (app / "httproute.yaml.j2").read_text()
    assert "kubernetes.io/metadata.name: network" in (app / "networkpolicy.yaml.j2").read_text()
    listed = (app / "kustomization.yaml.j2").read_text()
    assert "./httproute.yaml" in listed and "./networkpolicy.yaml" in listed


def test_existing_app_refused(repo: Path):
    before = snapshot(repo)
    r = run(repo, "apply", 'namespace = "kener"\nname = "kener"\nchart = "app-template"\n')
    assert r.returncode == 2
    assert f"{APPS}/kener/kener" in r.stderr
    assert snapshot(repo) == before


@pytest.mark.parametrize("name", ["Bad", "bad_name", "a" * 64, "true", "no", "on", "null", "123"])
def test_bad_name_refused(repo: Path, name: str):
    before = snapshot(repo)
    r = run(repo, "apply", f'namespace = "default"\nname = "{name}"\nchart = "app-template"\n')
    assert r.returncode == 2
    assert "name" in r.stderr
    assert snapshot(repo) == before


def test_gate_must_be_computed_field(repo: Path):
    r = run(repo, "plan", MINIMAL + 'gate = "not_a_field_enabled"\n')
    assert r.returncode == 2
    assert "not_a_field_enabled" in r.stderr
    assert run(repo, "plan", MINIMAL + 'gate = "kener_enabled"\n').returncode == 0


def test_plan_writes_nothing(repo: Path):
    before = snapshot(repo)
    spec = 'namespace = "fresh"\nname = "probe"\nchart = "app-template"\nroute = "external"\n'
    r = run(repo, "plan", spec + 'secret = "probe"\nstate = "sole-copy"\npostgres = true\n')
    assert r.returncode == 0, r.stderr
    assert snapshot(repo) == before


def test_apply_leaves_cluster_toml_unchanged(repo: Path):
    before = (repo / "cluster.toml").read_bytes()
    r = run(repo, "apply", MINIMAL + 'route = "internal"\nsecret = "probe"\n')
    assert r.returncode == 0, r.stderr
    assert (repo / "cluster.toml").read_bytes() == before


def test_new_namespace_adds_namespace_and_kustomization(repo: Path):
    r = run(repo, "apply", 'namespace = "fresh"\nname = "probe"\nchart = "app-template"\n')
    assert r.returncode == 0, r.stderr
    ns = repo / APPS / "fresh"
    assert (
        "pod-security.kubernetes.io/enforce: restricted" in (ns / "namespace.yaml.j2").read_text()
    )
    kustomization = (ns / "kustomization.yaml.j2").read_text()
    assert "namespace: fresh" in kustomization
    assert "- ./namespace.yaml" in kustomization and "- ./probe/ks.yaml" in kustomization


def test_gated_kustomization_edit_keeps_gates(repo: Path):
    path = repo / APPS / "media/kustomization.yaml.j2"
    before = path.read_text()
    spec = (
        'namespace = "media"\nname = "probe"\nchart = "app-template"\ngate = "media_plex_enabled"\n'
    )
    r = run(repo, "apply", spec)
    assert r.returncode == 0, r.stderr
    after = path.read_text().splitlines()
    gates = [line for line in before.splitlines() if line.lstrip().startswith("#%")]
    kept = [line for line in after if line.lstrip().startswith("#%")]
    assert kept[: len(gates) - 1] == gates[:-1]
    # The new line sits inside the namespace's outer gate, under its own gate.
    assert after[-4:] == [
        "  #% if media_plex_enabled %#",
        "  - ./probe/ks.yaml",
        "  #% endif %#",
        "#% endif %#",
    ]
    assert len(after) == len(before.splitlines()) + 3


def test_valuesfrom_secret_adds_supply_placeholder(repo: Path):
    oci = 'namespace = "default"\nname = "probe"\nchart = "oci:ghcr.io/x/charts/probe:1.2.3"\n'
    r = run(repo, "plan", oci + 'secret = "probe"\n')
    assert r.returncode == 0, r.stderr
    assert ".github/flate/supply.yaml" in r.stdout


def test_sole_copy_claim_adds_retain_patch(repo: Path):
    r = run(repo, "apply", MINIMAL + 'state = "sole-copy"\n')
    assert r.returncode == 0, r.stderr
    release = (repo / APPS / "default/probe/app/helmrelease.yaml.j2").read_text()
    assert "forceRename: probe" in release and "retain: true" in release
    assert "persistentVolumeReclaimPolicy" in r.stdout


def test_plan_prints_hand_steps(repo: Path):
    r = run(repo, "plan", MINIMAL)
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert ".github/template-tests/valid/public.toml" in out
    assert "volume-backup.md" in out
    assert "private/probe-setup.md" in out
    assert "architecture/index.mdx" in out


@pytest.mark.parametrize("namespace", ["yes", "off", "42"])
def test_yaml_scalar_namespace_refused(repo: Path, namespace: str):
    r = run(repo, "plan", f'namespace = "{namespace}"\nname = "probe"\nchart = "app-template"\n')
    assert r.returncode == 2
    assert "namespace" in r.stderr


def test_oci_chart_with_slashes_refused(repo: Path):
    spec = 'namespace = "default"\nname = "probe"\nchart = "oci://ghcr.io/x/probe:1"\n'
    r = run(repo, "plan", spec)
    assert r.returncode == 2
    assert "chart" in r.stderr


def test_scaffold_names_a_real_section(repo: Path):
    r = run(repo, "plan", MINIMAL + 'gate = "kener_enabled"\n')
    assert r.returncode == 0, r.stderr
    assert "`just template scaffold kener`" in r.stdout


def test_scaffold_placeholder_when_gate_is_no_section(repo: Path):
    r = run(repo, "plan", MINIMAL + 'gate = "media_plex_enabled"\n')
    assert r.returncode == 0, r.stderr
    assert "`just template scaffold <section>`" in r.stdout
    assert "scaffold media_plex" not in r.stdout


def test_no_gate_needs_no_section(repo: Path):
    r = run(repo, "plan", MINIMAL)
    assert r.returncode == 0, r.stderr
    assert "no section is needed" in r.stdout
    assert "scaffold probe" not in r.stdout
