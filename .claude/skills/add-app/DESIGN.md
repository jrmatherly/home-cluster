# add-app design

## What it is for

Adding an app to this repo is about 15 decisions in a fixed order (the layout in `.claude/rules/flux-apps.md`, the schema steps in `.claude/rules/validator.md`, and the conventions below), and the misses recur: a fixture branch nobody renders, a missing rule file, a claim renamed by app-template. The skill makes the first draft mechanical and prints the rest as a checklist.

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

Refused (exit 2, reason on stderr): a name or namespace that is not a DNS-1123 label, or that YAML reads as a bool, null or number; a name over 27 characters with a `secret`; an app folder that already exists (the reason names the path); a `gate` that is not a computed field in `template/scripts/validate.py`.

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
4. Rule file `.claude/rules/apps/<name>.md` with `paths:` on the namespace.
5. Backup decision per `volume-backup.md`, printed for every app; with `state = "sole-copy"`, the `Retain` PV patch after the first start.
6. `postgres`: the CNPG component (`components/postgres`), its backup ObjectStore and the database NetworkPolicy, copied from an existing app.
7. Docs: a scrubbed page under `docs/src/content/docs/apps/` and the private guide `private/<name>-setup.md` (owner).
8. The README, the pages and the `update-apps` notes that list several apps, printed for every app.

## Choices made while building

- `gate` wraps every file the script writes, not only the namespace kustomization line, because every gated app in the tree gates all its files (kener, actual-budget). A line in an existing namespace goes last in `resources:`, inside the file's outer `#% if %#` when its first line opens one, under its own gate unless that equals the outer one.
- `postgres = true` also writes the `cnpg-system` `dependsOn` into `ks.yaml.j2` (`flux-apps.md`). The component, cluster and backup files stay a hand step.
- The stubs use port 8080 and a `REPLACE-ME` image, and the first hand step says to fill both. `state` adds a persistence block for app-template only; an OCI chart's own keep options are a hand step.
- The script finds the repo root from its own path, so it runs from any directory.
- The app-template tag is the most common one under `template/config`, so Renovate keeps it current.
- `SKILL.md` has no eval loops, by the owner's decision.

## Checks

- `template/scripts/test_app_conventions.py` checks every app's layout. The rules, their exceptions and the reasons are in that file.
- `scripts/test_add_app.py` covers the script. CI and the Stop hook run both, and the Stop hook watches `.claude/skills`, so an edit to a skill script alone runs them.
- After a trial `apply`, clean up with `git restore` and `git clean` on the paths `plan` listed plus the rendered `kubernetes/apps/<namespace>/<name>/`, because makejinja never deletes output.
