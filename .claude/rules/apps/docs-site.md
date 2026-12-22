---
paths:
    - "docs/*"
    - "docs/src/**"
    - "docs/public/**"
    - ".github/workflows/docs-image.yaml"
    - "template/config/kubernetes/apps/docs/**"
    - "kubernetes/apps/docs/**"
---

# Docs site

- Build and check locally with the command in the `docs/Dockerfile` header (it needs `--build-context gitdir=.git` and the `scrub_denylist` secret).

- `docs/` is the public documentation site, so pages hold placeholders, never real values: hosts by role, `${SECRET_DOMAIN}`, angle-bracket placeholders. Pages under `docs/src/content/docs` are converted from the gitignored `private/` guides, in `docs/src/content/docs/{architecture,hosts,apps,operations,decisions}/` (every `cluster.toml` section with hand steps except `[career_ops]` has a page under `apps/`): the directory tree is the sidebar, each section's `index.mdx` is its landing, and the `decisions/` records condense the private plan documents. `.claude/rules/docs.md` (loads on `docs/src/content/**` edits) holds the page shape and placeholder conventions.
- `.oxfmtrc.json` ignores `*.mdx`, because oxfmt collapses MDX component children onto one line. It also ignores the starter files (`docs/src/`, `docs/astro.config.ts`, `docs/AGENT.md`), and markdownlint ignores `docs/AGENT.md`, because they are byte-identical to the upstream Nimbus starter, which ships no formatter config, and formatting them would turn each into a local edit that `nimbus-docs diff --apply` can no longer overwrite.
- A push to `main` changes nothing in the cluster until Renovate moves the pinned digest, so an ImagePullBackOff is a real fault. The digest Renovate pins is the `linux/amd64` manifest inside the `latest` index, not the index digest, so comparing it with the index reports a move that is not there (measured 2026-11-11).
- `docs/nimbus.json` records `lastReviewedNimbusVersion`, and nimbus-docs refuses to build when a non-optional review lies between it and the installed package, so a Nimbus upgrade bumps the dependency, runs `nimbus-docs migrate --yes` to record consent, applies the clean starter additions with `nimbus-docs diff <file> --apply`, and commits them together.
- The architecture diagram is `docs/public/diagrams/architecture.svg` (an Archify export), shown on the architecture page and in the README. The scrub covers `docs/public` too, so an export's embedded base64 font subsets trip the long-token rule and are removed; the SVG renders with the monospace fallback stack and animates with its own CSS. Redraw it from the templates when the request path or the GitOps path changes.
- npm `overrides` in `docs/package.json` force transitive versions, and each has a drop condition:
    - `css-what` `^8.1.0` (GHSA-2xp8-p559-r942, GHSA-9j36-46c5-8qff, GHSA-4x64-245j-54h4), because `svgo` 4.1.0, which Astro pulls in, still pins `^7`. Drop it once the `svgo` in the lockfile asks for `css-what` 8.1 or later.
    - `domutils` `^4.1.0` (GHSA-67qx-9g9r-35qr, GHSA-42h4-gpjh-8xhf and four medium ones), because `svgo` 4.1.0 pins `css-select` `^6`, which pins `domutils` `^3`. It is safe only because `svgo` passes `css-select` its own adapter: `domutils` 4 dropped `isTag`, so `css-select` 6's default adapter throws for any other caller. Drop it once the `svgo` in the lockfile asks for `css-select` 7 or later.
    - `cross-spawn` 7.x: `.renovaterc.json5` holds it there until nimbus-docs moves.
    - `@emnapi/core` and `@emnapi/runtime` `2.0.0-beta.3` under `@napi-rs/wasm-runtime`: `@astrojs/astro2tsx` 0.1.6 needs the 2.0 beta runtime, but npm satisfies its runtime peer with the top-level `@emnapi/runtime` 1.x that sharp's and Tailwind's wasm builds want, and `astro check` then fails with `convertToTsx is not a function`. Drop it once astro2tsx stops needing a beta runtime or `require('@astrojs/astro2tsx').convertToTsx` is a function without it.
