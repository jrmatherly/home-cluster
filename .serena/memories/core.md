# home-cluster — core

Started from onedr0p/cluster-template (origin jrmatherly/home-cluster, not a GitHub fork). Talos + Kubernetes + Flux home cluster rendered from a single `cluster.toml` via makejinja. The cluster is bootstrapped and live: Flux reconciles `kubernetes/` from Git, so a change is `.j2` edit → `just configure` → commit on a branch → pull request → merge on the owner's go.

## Source map

- `template/config/**` — Jinja sources (`*.j2`), rendered to the repo root (makejinja `output = "./"`). The rendered `bootstrap/`, `kubernetes/` and `talos/` are committed; edit the `.j2` source, never the rendered copy (the `cluster-guard` mod refuses such writes).
    - `kubernetes/apps/<namespace>/<app>/`, `kubernetes/components/{postgres,redis}`, `kubernetes/flux/cluster`.
    - `talos/all/*.yaml[.tpl].j2` (numbered patches for all nodes), `talos/control-plane/`, `talos/topf.yaml.j2` (topf node inventory).
    - `bootstrap/helmfile/*.yaml.j2`. Every Secret comes from an ExternalSecret reading 1Password (`.claude/rules/apps/external-secrets.md`); no secret is in the tree (Git history still holds old sops ciphertext).
    - `*/mod.just` — become `just bootstrap|kube|talos` modules after render (optional `mod?` in root justfile).
- `template/overrides/` — second makejinja input; `*.partial.yaml.j2` excluded from output.
- `template/scripts/validate.py` — pydantic schema for `cluster.toml` (defaults, cross-field checks); `plugin.py` — makejinja `Plugin` (data = validated config); `check_layout.py` — section order vs the sample; `secret_map.py` — every vault item and field; `test_*.py` — pytest.
- `template/mod.just` — `just template …` recipes (`just --list --list-submodules` names them).
- `cluster.sample.toml` (documented config, layout of record) → `just init` copies to the gitignored config; `cluster.schema.json` generated from validate.py.
- `.github/template-tests/{valid,invalid,e2e}` — fixtures; `.github/workflows/` — template-checks (pytest, oxfmt, zizmor, a render of every valid fixture), plus flate, image-platforms, update-apps, model-images, docs-image, label-sync.
- `images/<model>/Dockerfile` — model image recipes (GGUF in a scratch image) that `ai/localai` mounts as image volumes.
- `docs/` — public Nimbus (Astro) docs site; pages are scrubbed copies of the gitignored `private/` guides.
- Apps: `ls .claude/rules/apps/`; sections: `cluster.sample.toml`. Do not copy a list here.

## Invariants

- makejinja delimiters are custom: `#{ var }#`, `#% block %#`, `#| comment #|`. Plain `{{ }}` passes through untouched — used for topf Go templates in `*.tpl.j2` (e.g. `{{ .Node.Host }}`) and Helm/Flux syntax.
- `undefined = "strict"`: any missing var fails render.
- A schema change touches validate.py, the sample, `cluster.schema.json` (`just template schema`; tests fail on drift) and the fixtures; CI finds new fixtures by directory (`.claude/rules/validator.md`).
- The key files, kubeconfig, talosconfig and the config are gitignored (`.gitignore`); never print the config, read it through the validator. `cluster.toml` holds no secret value, only flags and non-secret fields.
- `just template tidy` is one-way: archives all template tooling to `.private/<ts>/`.

Claude Code setup: `.claude/settings.json` (secret-file Read denies, ask rules for destructive commands, Stop hook `.claude/hooks/stop.py`), `.claude/rules/` (path-scoped conventions), `.claude/skills/cluster-guard/` (hooks mod: refuses writes into rendered trees and prints of secret files, blocks node maintenance in the UniFi auto-update window), `.claude/skills/update-apps/` (chart and image bumps), `add-app` (skeleton for a new app), `cluster-triage` (read-only diagnosis), `talos-upgrade` (run by hand).

See `mem:tech_stack` (tools, operators, formatters), `mem:suggested_commands` (where the commands are listed), `mem:conventions` (where the conventions are), `mem:task_completion` (what runs before a turn or commit may end).
