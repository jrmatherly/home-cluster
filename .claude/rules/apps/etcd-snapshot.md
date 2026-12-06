---
paths:
    - "template/config/kubernetes/apps/kube-system/etcd-snapshot/**"
    - "kubernetes/apps/kube-system/etcd-snapshot/**"
    - "template/config/talos/control-plane/10-talos-api-access.yaml.j2"
---

# etcd snapshots (`[etcd_backup]`)

- `[etcd_backup]` in `cluster.toml` (`enabled`, needing `[postgres.backup]`, whose endpoint it uses; the vault item `etcd-backup` holds `BUCKET`, `ACCESS_KEY` and `SECRET_KEY`) gates `kube-system/etcd-snapshot`, a CronJob at 02:00 UTC. An init container runs `talosctl etcd snapshot` against its own node's apid, a control plane by `nodeSelector`, and the main container uploads the file to `etcd/etcd-<date>.snapshot` with `rc` and prunes objects older than 7 days, because at about 227 MB a night 30 days would hold 6.8 GB of R2's free 10 GB (2026-11-02). A snapshot holds every object in the cluster, so `just template secrets-check` reports a bucket or access key shared with `postgres.backup`, whose pair every database namespace can read, and the R2 token is scoped to this bucket alone. The keys are limited to letters, digits, `-` and `_` (`URL_CREDENTIAL` in `secret_map.py`), because the job builds them into an `https://key:secret@host` URL in `RC_HOST_s3`.
- The Talos document `talos/control-plane/10-talos-api-access.yaml` grants `os:etcd:backup` to `kube-system`. It renders unconditionally, and `just talos apply` must come before the section is turned on, because that apply is what creates the `serviceaccounts.talos.dev` CRD and the `talos` Service the job's `ServiceAccount` and talosconfig need (measured 2026-11-01, no reboot). Talos writes the Secret `etcd-snapshot` holding that config under the key `config`.
- The prune uses `rc object find --json` with `jq`, from files and not pipes, so a failed step or a changed output shape fails the run. `--print` is a table that `xargs` would feed to `rm` word by word, and `rc find`, `rm` and `cp` are deprecated names (measured on `rc:v0.1.36` against a scratch RustFS; the job pins v0.1.38). A 230 MiB upload fits the 256 MiB limit. The `talosctl` image tag should match `talosVersion` in `talos/topf.yaml.j2`. Renovate's `talos` group in `.renovaterc.json5` names both, but with `minimumGroupSize: 2` a talosctl update can still land alone (on 2026-12-06 the CronJob pinned v1.14.7 against Talos v1.14.5), so compare the two pins whenever either moves.
- `just talos etcd-snapshot <absolute dir>` takes one by hand and refuses a relative path, because the module runs inside the repo; `.gitignore` covers `*.snapshot`. Restore steps are in `private/disaster-recovery.md`.
