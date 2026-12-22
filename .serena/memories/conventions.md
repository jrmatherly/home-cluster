# Conventions

Source of truth is outside Serena, to avoid drift:

- `CLAUDE.md` (always loaded): global conventions, formatting, and the index of per-app rules.
- `.claude/rules/*.md` (path-scoped): `templates.md` (makejinja), `talos.md` (topf/Talos patches), `flux-apps.md` (Flux app layout), `validator.md` (cluster.toml schema changes), `docs.md` (docs site pages and placeholders), `apps/<name>.md` (one app or platform area).
  Read the matching rule file before editing in that area.
