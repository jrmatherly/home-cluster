# add-app design

Status: approved by the owner and built (2026-12-13), with the convention checker the owner asked for as well.

## What it is for

Adding an app to this repo is about 15 decisions in a fixed order (the layout in `.claude/rules/flux-apps.md`, the schema steps in `.claude/rules/validator.md`, and the conventions below). 52 apps were added since October, and the misses recur: a fixture branch nobody renders, a rule file missing from the CLAUDE.md index, a claim renamed by app-template. The skill makes the first draft mechanical and prints the rest as a checklist. It is not for version bumps (`update-apps`).

## Data shape

`AppSpec`, read from a small TOML file the agent writes from the owner's request, validated by pydantic (`extra="forbid"`, as `template/scripts/validate.py` does):

| Field       | Type                                    | Meaning                                                                                                                          |
| ----------- | --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `namespace` | DNS-1123 label, at most 63 chars        | an existing or new namespace under `template/config/kubernetes/apps/`                                                            |
| `name`      | DNS-1123 label, at most 63 chars        | the app folder, Flux Kustomization, HelmRelease and OCIRepository name                                                           |
| `chart`     | `"app-template"` or `"oci:<ref>:<tag>"` | app-template pins `oci://ghcr.io/bjw-s-labs/helm/app-template` at the tag the repo already uses; any other chart its own OCI ref |
| `gate`      | computed-field name or `null`           | the `#% if <gate> %#` that wraps the namespace kustomization line, for example `kener_enabled`; `null` renders unconditionally   |
| `secret`    | `null` or vault item name               | adds an ExternalSecret stub reading that item                                                                                    |
| `route`     | `null`, `"internal"` or `"external"`    | adds an HTTPRoute stub on that gateway and an ingress NetworkPolicy admitting the `network` namespace                            |
| `postgres`  | bool                                    | prints the CNPG component steps (hand step, see below)                                                                           |
| `state`     | `null`, `"cache"` or `"sole-copy"`      | `sole-copy` adds `forceRename` and `retain: true` to the persistence block and prints the `Retain` PV patch                      |

Refused (exit 2, reason on stderr): a name or namespace that is not a DNS-1123 label; an app folder that already exists (the reason names the path); a `gate` that is not a computed field in `template/scripts/validate.py`.

## What the script writes, and what it prints

Generator scope is the skeleton, copied from `apps/default/echo/` and the richer apps:

| Writes                                                                                      | When                                                                                                                                       |
| ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `<ns>/<name>/ks.yaml.j2`                                                                    | always (echo's shape, `targetNamespace`, `cluster-secrets` substitution)                                                                   |
| `<ns>/<name>/app/kustomization.yaml.j2`, `helmrelease.yaml.j2`, `ocirepository.yaml.j2`     | always                                                                                                                                     |
| `<ns>/<name>/app/externalsecret.yaml.j2`                                                    | `secret` set                                                                                                                               |
| `<ns>/<name>/app/httproute.yaml.j2`, `networkpolicy.yaml.j2`                                | `route` set                                                                                                                                |
| `<ns>/namespace.yaml.j2` (`restricted` pod-security label) and `<ns>/kustomization.yaml.j2` | new namespace                                                                                                                              |
| one line in `<ns>/kustomization.yaml.j2`                                                    | existing namespace; inserted inside the namespace's existing `#% if %#` block and under `gate` when given, never moving or dropping a gate |

Every written file passes `oxfmt --check` (2-space YAML) and contains no `${` except the Flux substitutions the shapes already use.

Printed as the owner's or agent's hand steps, never written by the script:

1. `cluster.toml` section: the four schema places (`validate.py` model and computed field, `cluster.sample.toml` block, `cluster.schema.json` via `just template schema`, fixtures) and the `just template scaffold <section>` command for the owner. The script never opens `cluster.toml`.
2. Fixtures: the `public` valid fixture takes every gated branch; one invalid fixture per cross-field check with its `# expect:` line.
3. `template/scripts/secret_map.py` row for the vault item, and a placeholder in `.github/flate/supply.yaml` (which `supply.sh` prints) when a `valuesFrom` reads that Secret.
4. Rule file `.claude/rules/apps/<name>.md` with `paths:` on the namespace, and the name added to CLAUDE.md's Detected Patterns index line.
5. Backup decision per `volume-backup.md`, printed for every app; with `state = "sole-copy"`, the `Retain` PV patch after the first start.
6. `postgres`: the CNPG component (`components/postgres`), its backup ObjectStore and the database NetworkPolicy, copied from an existing app.
7. Docs: a scrubbed page under `docs/src/content/docs/apps/` and the private guide `private/<name>-setup.md` (owner).

## Choices made while building

- `gate` wraps every file the script writes, not only the namespace kustomization line, because every gated app in the tree gates all its files (kener, actual-budget). A line in an existing namespace goes last in `resources:`, inside the file's outer `#% if %#` when its first line opens one, under its own gate unless that equals the outer one.
- `postgres = true` also writes the `cnpg-system` `dependsOn` into `ks.yaml.j2` (`flux-apps.md`). The component, cluster and backup files stay a hand step.
- The stubs use port 8080 and a `REPLACE-ME` image, and the first hand step says to fill both. `state` adds a persistence block for app-template only; an OCI chart's own keep options are a hand step.
- The script finds the repo root from its own path, so it runs from any directory.
- `SKILL.md` was written by hand in the house style, without skill-creator, because the owner ruled out eval loops.

## Convention checker

The owner asked for it alongside the generator. `template/scripts/test_app_conventions.py` runs in `uv run --locked pytest template/scripts -q`, so CI and the Stop hook run it. Each rule was measured against every app on 2026-12-13 before it was kept:

| Rule                                                                                                                          | Exceptions                   | Measured                                                                 |
| ----------------------------------------------------------------------------------------------------------------------------- | ---------------------------- | ------------------------------------------------------------------------ |
| Every app folder has `ks.yaml.j2` and `app/kustomization.yaml.j2`                                                             | none                         | every app folder                                                         |
| Every `resources:` and `components:` entry of every `kustomization.yaml.j2` exists as a `.j2` file or a folder                | none                         | gated lines included                                                     |
| Every app folder is listed in its namespace kustomization                                                                     | none                         | gated lines included                                                     |
| Every `ks.yaml.j2` has `interval: 1h` and `prune: true`, a `path:` under its own folder, and `targetNamespace:` its namespace | none                         | every `ks.yaml.j2`                                                       |
| An app with `app/httproute.yaml.j2` has `app/networkpolicy.yaml.j2`, or its namespace has `shared/app/networkpolicy.yaml.j2`  | `flux-system/flux-instance`  | 9 apps lacked their own; `media/shared`'s policy covers the 8 media apps |
| Every `namespace.yaml.j2` sets `pod-security.kubernetes.io/enforce`                                                           | `flux-system`, `kube-system` | as `flux-apps.md` (pod security) records                                 |

Dropped: `postBuild.substituteFrom` on `cluster-secrets` has three exceptions (`external-secrets`, `onepassword-connect`, `etcd-snapshot`) whose reasons were not checked. A test fails when the route exception stops being needed. Mutating a scratch copy (a deleted NetworkPolicy, a listed file removed, an unlisted app) failed the matching rule each time.

## Tests (Step 2 of the plan)

The twelve tests the plan lists, unchanged, plus `test_gate_must_be_computed_field`. They run in CI through `.github/workflows/template-checks.yaml` and in the Stop hook's pytest call, both extended to `.claude/skills/*/scripts` (update-apps has no pytest tests, so only add-app's run). The Stop hook watches `.claude/skills` too, so an edit to a skill script alone runs them. The live probe (`default/addapp-probe`) is cleaned up with `git restore` and `git clean` on the paths `plan` listed plus the rendered `kubernetes/apps/default/addapp-probe/`, because makejinja never deletes output.

## Not decided here

- Whether app-template's tag comes from the newest pin in the tree (measured at run time) or a constant: the script reads the most common app-template tag under `template/config`, so Renovate keeps it current.
- Eval loops (plan Step 8) are not run, by the owner's decision.
