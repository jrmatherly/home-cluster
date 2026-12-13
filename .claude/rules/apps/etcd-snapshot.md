---
paths:
    - "template/config/kubernetes/apps/kube-system/etcd-snapshot/**"
    - "kubernetes/apps/kube-system/etcd-snapshot/**"
    - "template/config/talos/control-plane/10-talos-api-access.yaml.j2"
---

# etcd snapshots (`[etcd_backup]`)

- `[etcd_backup]` in `cluster.toml` (`enabled`, needing `[postgres.backup]`, whose endpoint it uses; the vault item `etcd-backup` holds `BUCKET`, `ACCESS_KEY` and `SECRET_KEY`) gates `kube-system/etcd-snapshot`, a nightly CronJob. An init container runs `talosctl etcd snapshot` against its own node's apid, a control plane by `nodeSelector`, and the main container uploads the file with `rc` and prunes the old ones. A snapshot holds every object in the cluster, so `just template secrets-check` reports a bucket or access key shared with `postgres.backup`, whose pair every database namespace can read, and the R2 token is scoped to this bucket alone.
- The Talos document `talos/control-plane/10-talos-api-access.yaml` grants `os:etcd:backup` to `kube-system`. It renders unconditionally, and `just talos apply` must come before the section is turned on, because that apply is what creates the `serviceaccounts.talos.dev` CRD and the `talos` Service the job's `ServiceAccount` and talosconfig need (measured 2026-11-01, no reboot). Talos writes the Secret `etcd-snapshot` holding that config under the key `config`.
- The prune uses `rc object find --json` with `jq`: `--print` is a table that `xargs` would feed to `rm` word by word, and `rc find`, `rm` and `cp` are deprecated names (measured on `rc:v0.1.36` against a scratch RustFS). A 230 MiB upload fits the 256 MiB limit. Renovate's `talos` group (`.renovaterc.json5`) can still land a talosctl update without the Talos one (`minimumGroupSize: 2`).
- `just talos etcd-snapshot <absolute dir>` takes one by hand. Restore steps are in `private/disaster-recovery.md`.
