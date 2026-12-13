---
paths:
    - "template/**"
    - "makejinja.toml"
---

# Editing makejinja templates

- Jinja leaves plain `{{ }}` alone, so topf Go templates (`{{ .Node.Host }}` in `*.tpl.j2`), Helm templates in chart values (`{{ .Release.Name }}`), and Flux substitutions (`${SECRET_DOMAIN}`) pass through to the output.
- The template data is the validated `cluster.toml` from `validate.load()`, after defaults are applied. Use the computed fields (`@computed_field` in `validate.py`) instead of recomputing them.
- `cluster.toml` holds no secret, so no template can render one: a gate reads a flag (`<section>.enabled`, `observability.discord`, `ai_workspace.browsing`), and the value is a field of the section's 1Password item, read by an ExternalSecret (`.claude/rules/apps/external-secrets.md`).
- `plugin.py` exposes no function to templates, only the validated config as data, so no template can read a file.
- makejinja never deletes output: when you remove a template, `git rm` its rendered copy too.
- `makejinja.toml` excludes `.claude` and `.cc-writes` paths: the sandbox leaves an empty `.claude/.cc-writes` in each shell's working directory. Mirrored into the repo root, it broke the render, because makejinja's cleanup tried to remove the root `.claude/.cc-writes`, which the sandbox denies.
- Write templates so they render already formatted with 2-space indent. makejinja's `trim_blocks` and `lstrip_blocks` default to true, so a `#% %#` tag on its own line leaves no blank line in the output.
- When you add a branch that depends on config, make sure some fixture in `.github/template-tests/valid/` takes that branch, or add one to that directory, where CI's `render` matrix finds it too.
