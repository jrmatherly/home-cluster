---
paths:
    - "template/scripts/**"
    - "cluster.sample.toml"
    - "cluster.schema.json"
    - ".github/template-tests/**"
---

# Changing the cluster.toml schema

`template/scripts/validate.py` is the only definition of `cluster.toml`. A schema change touches four places in one change:

1. Update the pydantic model in `validate.py`. Put cross-field checks in a `@model_validator(mode="after")` that raises `ValueError` with a message naming the field path, as in `nodes[0].address`.
2. Document the field in `cluster.sample.toml`, with the same comment style as the fields around it: what the field is, then REQUIRED or the default, then an example.
3. Run `just template schema` to regenerate `cluster.schema.json`.
4. Add fixtures. A config that must be accepted goes in `.github/template-tests/valid/`. A config that must be rejected goes in `.github/template-tests/invalid/`, and its leading comment block ends with `# expect: <the first line of the error>` (get the line from `uv run --locked --no-dev template/scripts/validate.py <fixture>`).

Models subclass `Model` (`extra="forbid"`), errors go through `ConfigError` and `format_errors`, one per line, and new code uses double quotes.

The schema holds no secret. A section that needs one gets a flag or a non-secret field here, and the secret is a row in `template/scripts/secret_map.py`, whose format and must-differ rules `just template secrets-check` applies to the vault (`.claude/rules/apps/external-secrets.md`).

Then run `uv run --locked pytest template/scripts -q`. The Stop hook also runs it whenever anything under `template/`, the sample, the schema or the fixtures changed, and it renders every valid fixture.

## Keeping cluster.toml and cluster.sample.toml in step

`cluster.sample.toml` is the layout of record (section order, banner comments, comment style); `cluster.toml` and every fixture mirror it, and `just template check-layout` and pytest fail a config whose sections are out of that order.

When a new section lands, add it to `cluster.toml` as well, in the sample's position, with the values left for the user to fill:

- Run `just template scaffold <section>`. It prints line numbers only, never the file's lines.
- Then `taplo check --schema "file://$PWD/cluster.schema.json" ./cluster.toml`, outside the sandbox, where taplo's proxy lookup panics.

Templates read the validated config, so a renamed or removed field also breaks every template that uses it. Search for it with `grep -rn '<field>' template/config`.
