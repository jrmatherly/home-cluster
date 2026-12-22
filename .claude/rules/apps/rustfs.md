---
paths:
    - "template/config/kubernetes/apps/rustfs/**"
    - "kubernetes/apps/rustfs/**"
---

# RustFS (`[rustfs]`)

- `[rustfs]` in `cluster.toml` (`enabled` and `node`, a worker from `[[nodes]]` that is not a controller, set together; the root pair is `ACCESS_KEY` and `SECRET_KEY` in the vault item `rustfs`) gates the `rustfs` namespace. `rustfs/rustfs` is RustFS, an S3-compatible object store for the cluster's own apps, from a classic `HelmRepository`, because upstream publishes no OCI chart.
- It runs standalone, so every object lives on that node's disk only, with no parity: the server logs `storage_class_zero_redundancy`, a single node must stay on RustFS's default `strict` durability, and replication to R2 is impossible because R2 has no bucket versioning, so `ai-kb-files` gets a nightly tar instead once `[volume_backup]` is set (`.claude/rules/apps/volume-backup.md`). The chart passes `podSecurityContext` through, so seccomp goes in values. There is no Prometheus endpoint (metrics are OTLP push only), so nothing scrapes it.
- Clients use `http://rustfs-svc.rustfs.svc.cluster.local:9000`, path style, region `us-east-1`, from a namespace labelled `rustfs.storage/client: "true"`. Each consumer is an entry in the computed `rustfs_consumers` (a `name` and a `bucket`; the key pair is `RUSTFS_ACCESS_KEY` and `RUSTFS_SECRET_KEY` in the app's own vault item).
- The `rustfs-provision` Job gives each consumer its bucket and a service account scoped to it, and a rerun converges (measured against the pinned images in Docker on 2026-10-18: first run creates, second converges, a rotated secret replaces the old one, and the key gets AccessDenied on any other bucket). A consumer pair changed in the vault reaches `rustfs-provision-secret` within ESO's hourly refresh, but the Job has already run, so raise `rustfs.keys_revision`, run `just configure` and merge the pull request; a failed run shows its Kustomization as not ready.
- `just template secrets-check` reports a consumer access key that equals the root key or another consumer's, because each pair is a separate account.
