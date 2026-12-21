# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

<!-- AUTO-MANAGED: project-description -->

## Overview

A home Kubernetes cluster on Talos Linux, managed with Flux. The repo is a fork of `onedr0p/cluster-template`. You fill in one config file, `cluster.toml`, and makejinja renders it into the Talos, Kubernetes, Flux and bootstrap config. `cluster.toml` holds no secret: External Secrets Operator reads each one from a 1Password vault (`.claude/rules/apps/external-secrets.md`). The Talos secrets bundle is the vault document `talos`, fetched only while a `topf` command runs (`.claude/rules/talos.md`). sops and the age key are gone from the repo.

- The repo is still at the template stage, so the template tooling is present. `just configure` has rendered `bootstrap/`, `kubernetes/` and `talos/`, and the cluster is bootstrapped and live. Flux reconciles `kubernetes/` from Git, so a config change reaches the cluster by re-rendering with `just configure`, then merging the pull request that holds the render.
- `just template tidy` ends the template stage. It moves all template tooling to `.private/<timestamp>/`, and you cannot undo it.

<!-- END AUTO-MANAGED -->

<!-- AUTO-MANAGED: build-commands -->

## Build & Development Commands

`mise install` installs every pinned tool (`.mise/config.toml`, `.mise/conf.d/template.toml`). mise also sets `KUBECONFIG` and `TALOSCONFIG` to paths inside the repo. Run commands from the repo root: after a `cd` elsewhere (`$TMPDIR` included) kubectl dials `localhost:8080`, so write scratch files to `"$TMPDIR/<file>"` paths instead.

- `just --list --list-submodules` shows every public recipe with its doc line (private ones such as `just talos topf` are hidden): `just template ...` from `template/mod.just`, and `just bootstrap|talos|kube ...` from the rendered `mod.just` files (plain `just --list` shows only the module names).
- `just configure` needs neither 1Password nor the real Talos bundle. `just template secrets-check` calls `op`, so the owner runs it.
- A Git worktree has none of the ignored files: no `cluster.toml`, `kubeconfig` or `talos/talosconfig`. There, `just configure`, `just template scaffold`, `secrets-check` and the cluster CLIs fail, and `just template render-fixture <fixture>` is the render check. To enable a section on a branch, check that no other session uses the worktree or the main checkout, remove the worktree, then `git switch` to the branch in the main checkout.
- `uv run --locked pytest template/scripts -q` runs the tests, and `uv run --locked --no-dev template/scripts/validate.py <file.toml>` validates one config.
- `just talos drain <node>` takes a one-instance CloudNativePG cluster such as `ai-kb-db` down: it has no replica, so it stays down until `resume` (or `just talos end-maintenance <node>`).

<!-- END AUTO-MANAGED -->

<!-- AUTO-MANAGED: architecture -->

## Architecture

`template/config/` holds the `*.j2` sources, mirrored into the repo root on render. `template/overrides/` is extra makejinja input, and its `*.partial.yaml.j2` files are not rendered.

The data flows in one direction. `cluster.toml` goes through `validate.load()`, then `Plugin.data()`, then the makejinja render. The output lands in `bootstrap/`, `kubernetes/` and `talos/`, and Flux reconciles `kubernetes/` from Git.

<!-- END AUTO-MANAGED -->

<!-- AUTO-MANAGED: conventions -->

## Code Conventions

- Edit the `.j2` source under `template/config/`, never the rendered copy. makejinja uses `#{ var }#` and `#% block %#`, and plain `{{ }}` passes through to the output.
- Area rules in `.claude/rules/` load by their `paths` when you open matching files.
- Renovate updates chart and image versions in `.yaml.j2` files on its own. `# renovate:` comments are only for the pins its managers cannot find: the Talos and Kubernetes versions in `template/config/talos/topf.yaml.j2`, the `prometheus-operator-crds` chart in `template/config/bootstrap/helmfile/crds.yaml.j2`, the cloudflared tag, whose template does not parse as YAML, and the Template workflow's `CLAUDE_CODE_VERSION`. A deferred upgrade gets an `allowedVersions` rule in `.renovaterc.json5`: closing its PR ignores only that one version.
- oxfmt formats YAML, JSON, Markdown and TOML at width 100, rendered output included, so TOML has no aligned `=` columns.
- Python: `validate.py` subclasses `Model` (`extra="forbid"`), uses `Annotated` validators, and reports errors through `ConfigError` and `format_errors`, one per line. `validate.py` uses double quotes, `plugin.py` mixes single and double quotes, and new code uses double quotes.

<!-- END AUTO-MANAGED -->

<!-- AUTO-MANAGED: patterns -->

## Detected Patterns

- A `cluster.toml` schema change touches four places, and `cluster.sample.toml` is the layout of record: `.claude/rules/validator.md` has the steps.
- Facts about one app or platform area live in `.claude/rules/apps/<name>.md`, which load when you touch its templates: `localai`, `model-images`, `restart-reset`, `flux-alerts`, `cert-manager`, `network`, `github-runner`, `bootstrap-charts`, `storage`, `postgres`, `etcd-snapshot`, `observability`, `unifi-dns`, `pocket-id`, `radar`, `matherlynet`, `hubble`, `reactive-resume`, `redis`, `kener`, `network-optimizer`, `pegaprox`, `actual-budget`, `media`, `ai-workspace`, `ai-kb`, `rustfs`, `volume-backup`, `langfuse`, `itsaplan`, `cliproxyapi`, `docs-site`, `career-ops`, `external-secrets`, `firecrawl`, `hindsight`, `assay`, `trommel`, `gvisor`, `agent-sandbox`, `workspaces`, `open-cowork`, `toolhive`, `toolhive-registry`. Read the file by hand before changing its section in `validate.py` or `cluster.sample.toml`, or when another app depends on it.
- Every Secret under `kubernetes/` comes from an ExternalSecret (`externalsecret.yaml.j2` in the app folder) that reads a 1Password item. A flag or a non-secret field turns a section on, never a secret. `.claude/rules/apps/external-secrets.md` has the conventions.
- Never run bare `topf` in `talos/`: it writes a new secrets bundle when the file is missing, and a new bundle applied to the running cluster replaces its PKI. `just talos topf <args>` fetches the real one first. Git history still holds the old sops ciphertext, so the age key's 1Password copy stays until every credential in that history is rotated.

<!-- END AUTO-MANAGED -->

<!-- AUTO-MANAGED: git-insights -->

## Git Insights

- `.github/workflows/template-checks.yaml` (workflow `Template`) runs the Stop hook's checks, plus zizmor and cluster-guard's `plugin test`, for every pull request and push to `main`. `Template - Success` is its roll-up check.

<!-- END AUTO-MANAGED -->

<!-- AUTO-MANAGED: best-practices -->

## Best Practices

- Every change goes through a branch and a pull request, small ones included: never push to `main`. A merge to `main` deploys through Flux, so merge with a rebase, only on the owner's go and once every check on the pull request has passed. Only automation writes to `main` directly: Renovate's docs and career-ops image digests, and the weekly update job reverting its own failed merge.
- Never commit secrets or machine config. A secret value goes in the vault, never in `cluster.toml` or a template.
- The Stop hook (`.claude/hooks/stop.py`) blocks the end of a turn while template changes fail. A second Stop with the same unchanged failure is let through. It does not lint workflows: after a workflow change, run `zizmor --offline .github/workflows/*.yaml` yourself.
- `.claude/settings.json` blocks reading the key files and asks before destructive commands. rtk's Claude Code hook rewrites commands before those rules and the sandbox exclusions read them, so `exclude_commands` in `~/Library/Application Support/rtk/config.toml` must list `just`, `sops`, `gh`, `kubectl` and `helm`. Don't work around a prompt, for example with `yes |` or `--yes`.
- The `cluster-guard` mod (`.claude/skills/cluster-guard/`, see its README and `.claude/rules/cluster-guard.md`) refuses writes into the rendered trees, Bash commands that name the secret files, Secret data reads, `op` reads, and node maintenance from 02:45 to 03:30 local. The gitignored `.claude/settings.local.json` re-allows `./cluster.toml`, `./kubeconfig` and `./talos/talosconfig` for the sandbox so the parser path and the cluster CLIs work. Serena's write tools are denied and `run_in_terminal` asks, because the guard sees only Edit, Write and Bash.
- lefthook (`.lefthook.toml`) formats and lints staged files on pre-commit, and fails a `CLAUDE.md` over 20,000 characters.
- On macOS, use `sd` for regex replacements instead of `sed -i`.

<!-- END AUTO-MANAGED -->

<!-- MANUAL -->

## Custom Notes

A fact about one app goes in `.claude/rules/apps/<name>.md`, never in this file or its auto-managed sections, because this file loads in every session. A new `cluster.toml` section gets its own rule file, with `paths` on its namespace, and a name in the index line under Detected Patterns.

<!-- END MANUAL -->
