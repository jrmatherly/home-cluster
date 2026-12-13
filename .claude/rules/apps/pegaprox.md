---
paths:
    - "template/config/kubernetes/apps/pegaprox/**"
    - "kubernetes/apps/pegaprox/**"
---

# PegaProx (`[pegaprox]`)

- PegaProx stores the Proxmox credentials and an API token with privilege separation off in its SQLite database, and the volume is the only copy in the cluster, with a nightly copy off it once `[volume_backup]` is set (`.claude/rules/apps/volume-backup.md`, whose job needs this claim name, which `forceRename` pins).
- Never change `DB_KEY`: it encrypts the database, which becomes unreadable.
- The first visitor to a new instance creates the admin account, so the route stays internal.
- The syslog receiver on 1514, on by default, is not exposed and should be turned off in its settings.
- Single sign-on with Pocket ID is set up in its UI and stored in its database, not in this repo; the gitignored `private/pegaprox-setup.md` lists those steps. Its OIDC redirect URI is `/oidc/callback`, and a local admin must not share a Pocket ID username, because an OIDC login never adopts a local account of the same name.
- `metrics = true`: the vault field `METRICS_TOKEN` is an API token with the admin role, and the endpoint rejects any other role. The scrape follows the metrics conventions in `.claude/rules/flux-apps.md`.
