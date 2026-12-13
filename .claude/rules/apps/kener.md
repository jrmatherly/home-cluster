---
paths:
    - "template/config/kubernetes/apps/kener/**"
    - "kubernetes/apps/kener/**"
---

# Kener (`[kener]`)

- `[kener]` in `cluster.toml` (`enabled`, needing `[postgres.backup]`, `[redis]` and an ingress mode other than `none`; the secret key, at least 32 characters, is `SECRET_KEY` in the vault item `kener`) gates the `kener` namespace, which enforces the `restricted` pod security level. `kener/kener` is Kener, a status page with uptime monitoring, on the app-template chart at `status.${SECRET_DOMAIN}`. The internal gateway serves all of it, and the external gateway serves the status page only. Its job queue is the namespace's Redis from `components/redis`. Single sign-on is set up in Kener's admin UI and stored in its database, not in this repo. The optional `smtp = true` (`kener_smtp`) adds the mail settings Kener reads, the vault fields `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURE`, `SMTP_USER`, `SMTP_PASS` and `MAIL_FROM`, to the Secret an ExternalSecret builds from the `kener` item.
