---
name: add-app
description: Use when adding a new app to this cluster, in a new or an existing namespace. It drafts the Flux skeleton under template/config/kubernetes/apps (ks.yaml, the app kustomization, HelmRelease, OCIRepository, and optional ExternalSecret, HTTPRoute and NetworkPolicy stubs), adds the app to its namespace kustomization without moving a gate, and prints the hand steps that remain (cluster.toml section, fixtures, secret map, rule file, backup, docs). Not for version bumps of an existing app (that is update-apps).
argument-hint: "<namespace>/<app>"
---

# Add an app

`scripts/add_app.py` writes the skeleton from a small spec, and prints the rest as a checklist. Read `.claude/rules/flux-apps.md` first; it is the layout the script copies. `DESIGN.md` explains the choices.

## The spec

Write it to the session scratchpad, never into the repo:

```toml
namespace = "default" # existing or new; DNS-1123 label
name = "my-app" # app folder, Kustomization, HelmRelease and OCIRepository name
chart = "app-template" # or "oci:<registry>/<path>:<tag>" for the app's own OCI chart
gate = "my_app_enabled" # optional: a computed field in template/scripts/validate.py
secret = "my-app" # optional: the 1Password item an ExternalSecret reads
route = "internal" # optional: "internal" or "external" gateway
postgres = false # true adds the cnpg-system dependsOn and prints the CNPG steps
state = "sole-copy" # optional: "cache", or "sole-copy" for forceRename + retain
```

A `gate` must already be a computed field, so a gated app's schema change comes first (`.claude/rules/validator.md`). The script refuses (exit 2, reason on stderr) a bad name, an app folder that exists, a name over 27 characters with a `secret`, and an unknown gate, before it writes anything.

## Steps

1. Run `uv run --locked .claude/skills/add-app/scripts/add_app.py plan <spec.toml>` and show the owner the files and hand steps it prints. `plan` writes nothing.
2. After the owner's yes, run the same command with `apply`. It writes the `.j2` files and the namespace kustomization edit only, and never opens `cluster.toml`.
3. Hand the owner the printed `just template scaffold <section>` command. It names the section only when the gate is `<section>_enabled` for a top-level section of `cluster.sample.toml`; otherwise the section name is the owner's. The owner runs it; `cluster.toml` is theirs.
4. Fill the stub values the checklist names (the `REPLACE-ME` image, the port, and the ExternalSecret's `REPLACE_ME` key), then run `just configure` bare, with no pipe, and `uv run --locked pytest template/scripts -q`. `test_app_conventions.py` checks the new app's layout.
5. Write `.claude/rules/apps/<app>.md` with `paths:` frontmatter on the app's namespace, shaped like the existing rule files, and work through the rest of the printed checklist.
