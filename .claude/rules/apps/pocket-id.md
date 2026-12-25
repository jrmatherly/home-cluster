---
paths:
    - "template/config/kubernetes/apps/security/**"
    - "kubernetes/apps/security/**"
    - "template/config/kubernetes/apps/kube-system/coredns/**"
    - "kubernetes/apps/kube-system/coredns/**"
---

# Pocket ID (`[pocket_id]`)

- `security/pocket-id` is Pocket ID, a passkey OpenID Connect provider, on the app-template chart at `auth.${SECRET_DOMAIN}` on the internal gateway. Passkeys are bound to that hostname, so it must not change. The HelmRelease switches off every outbound call the app would make on its own (with the passkey metadata off, passkeys get generic names), so keep the pod free of outbound calls when adding settings. Two exceptions remain: the first start of a new major version on an older database downloads `github.com/pocket-id/upgrade` and runs it from `/tmp`, or from `/app/cache` when that cannot run it (since 3.3.0; the NetworkPolicy fences only ingress, so that works), and the built-in MCP server fetches pocket-id.org when an MCP client searches the docs, which no variable turns off. With `FIDO_MDS_URL` disabled, setting **Authenticator verification** above **Not required** in the UI breaks passkey registration unless `fido/mds.jwt` is placed by hand, so leave it at `none`. The label `home-cluster.io/remediation: manual` keeps Flux's default remediation patch off the HelmRelease, because a rollback never undoes a migration by itself: v3 to v2 needs a restore from `pocket-id-db`'s backup, and so does going back from 3.1.0: it raises a feature floor that 3.0.0 refuses (`FEATURE_LEVEL_BELOW_FLOOR`) even with `ALLOW_DOWNGRADE=true`, measured in Docker 2026-12-13 (older v3 releases ran on a newer database with an admin banner, or with `ALLOW_DOWNGRADE=true` for one start). In-cluster callers reach it through the gateway via the CoreDNS hosts entry, and kubelet probes are always admitted (measured in a 2-hour Hubble capture, 2026-10-31). The optional `public = true` (needing an ingress mode other than `none`) also attaches the route to `envoy-external`, so `cloudflare-dns` publishes it and the internet reaches the sign-in page and API through the tunnel, while LAN clients and pods keep the internal path.
