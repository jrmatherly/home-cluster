# Tech stack

- Tool versions pinned in `.mise/config.toml` (+ `.mise/conf.d/template.toml` for template-only tools uv/sd/taplo); lockfile `.mise/mise.lock` (multi-platform). mise env sets KUBECONFIG and TALOSCONFIG to repo-local paths.
- Python >=3.14 via uv (`pyproject.toml`, `package = false`, `uv.lock`): makejinja + pydantic v2 pinned exactly; pytest and ruff in the dev group. Python only exists for templating/validation, the Stop hook and the skills' scripts (`add-app`, `update-apps`).
- Task runner: just (modules via `mod`), logging via `gum log`.
- Cluster: Talos (talosctl, topf for config render/apply), Kubernetes, Flux (flux2 + flux-operator/flux-instance), helm/helmfile for bootstrap. The platform and the apps are in `README.md`, "What runs here".
- Validation: kubeconform (`template/resources/kubeconform.sh`), taplo (TOML vs schema), flate (Flux test in CI), zizmor (GH Actions audit), ruff, shellcheck, markdownlint-cli2, `docs/scrub-check.sh`.
- Formatting: oxfmt (YAML, JSON, Markdown, TOML, printWidth 100, minus `.oxfmtrc.json` ignorePatterns: `*.mdx`, the Nimbus starter files, `.mise/**`), `just --fmt`, `mise fmt`. Git hooks via lefthook (`.lefthook.toml`, installed by mise postinstall).
- Renovate (`.renovaterc.json5`, extends `home-operations/renovate-presets`, whose default scans `.yaml.j2` with the flux/kubernetes/helm-values managers); `# renovate:` comments only where the managers cannot find a pin. Its rules also point the mise manager at `.mise/conf.d/*.toml` and add `customManagers` regexes for image pins in shapes no manager reads.
- Docs site: Nimbus on Astro under `docs/`, built by Docker (`docs/Dockerfile`).
