---
paths:
    - "template/config/kubernetes/apps/matherlynet/**"
    - "kubernetes/apps/matherlynet/**"
---

# matherlynet (`[matherlynet]`)

- `[matherlynet]` in `cluster.toml` (`enabled`, needing `[postgres.backup]` and the Cloudflare tunnel; the vault item `matherlynet` holds the session secret `BETTER_AUTH_SECRET` and `ADMIN_EMAIL`) gates the `matherlynet` namespace, which enforces the `restricted` pod security level. The optional `smtp = true` reads the vault field `SMTP_URL`, which must be a `smtp://` or `smtps://` URL, because the site's mail library throws on a bare host name; `mail = true` reads `MAIL_FROM`, and `github` and `google` (each set together with its `<name>_client_id`) read `GITHUB_CLIENT_SECRET` and `GOOGLE_CLIENT_SECRET`. Every optional field needs `enabled`. `matherlynet/matherlynet` is the public site at the domain's apex, from its own chart (`ghcr.io/jrmatherly/matherlynet/charts/matherlynet`, built from the `~/dev/matherlynet` repo), with `www` redirecting to it, both on the external gateway. The chart cannot emit a securityContext, resources or annotations, so the HelmRelease adds them with a `postRenderers` patch. Its data is in the CloudNativePG cluster `matherlynet-db` (two instances, WAL archiving and a daily backup), whose generated connection string reaches the chart through `valuesFrom`. The connection is TLS-verified (measured 2026-10-30: `pg_stat_ssl` shows `app|t|TLSv1.3` from the web pod). The tunnel gets an apex rule, since its wildcard does not match the apex. ExternalDNS creates the apex record but cannot own it (see the comment in `httproute.yaml.j2`). `playground = true` labels the namespace as a LocalAI client and puts the key in `matherlynet-secret` as `playground_model_key` and sets the model URL.
