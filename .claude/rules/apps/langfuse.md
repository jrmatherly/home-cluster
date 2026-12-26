---
paths:
    - "template/config/kubernetes/apps/langfuse/**"
    - "kubernetes/apps/langfuse/**"
---

# Langfuse (`[langfuse]`)

- `[langfuse]` in `cluster.toml` (`enabled` and `oidc_client_id`, the ID of an OIDC client created by hand in Pocket ID with the callback `/api/auth/callback/custom` and restricted to `cluster_admins`, set together, needing `[postgres.backup]`, `[redis]`, `[pocket_id]` and `[rustfs]`) gates the `langfuse` namespace. `langfuse/langfuse` is Langfuse, LLM tracing for AI KB and Assay, from its chart with every bundled store off, on the internal gateway, with no gateway `SecurityPolicy`, because it signs users in with Pocket ID itself. Every user the Pocket ID client admits joins the Home organization as admin, and a membership that exists keeps its role.
- The web pod migrates Postgres and ClickHouse on start, and an older image should refuse a ClickHouse migration it does not ship (4.102.0 added 0063, which 4.101 lacks; read in source, not run). So the release is labelled `home-cluster.io/remediation: manual`, a failed upgrade stays on the new image, and the weekly job may not merge it (`Tier 1: never`), because that job reverts on a failed check. Back up both stores before an update, then fix forward or restore both.
- Never change `SALT` (every API key stops working) or `ENCRYPTION_KEY` (stored keys become unreadable). `just template secrets-check` reports a malformed `ENCRYPTION_KEY`.
- The `LANGFUSE_INIT_*` env creates the Home organization, the AI KB project and its key pair only when absent, so a later change to the pair must also be made in the project settings. With `nvidia_enabled` the LocalAI Service is whitelisted for LLM connections; the project connection itself is made in the UI.
- Its stores: the CloudNativePG cluster `langfuse-db` (the chart reads only the password key of the generated `langfuse-db-app` Secret, with user and database `app` as values; no migration creates an extension, measured on the image), the namespace's Redis from `components/redis` (the chart builds `redis://default:$(REDIS_PASSWORD)@redis:6379/0`, which `requirepass` accepts, measured), a hand-written single-replica ClickHouse StatefulSet `clickhouse` (no operator and no Keeper, `CLICKHOUSE_CLUSTER_ENABLED=false`, uid 101, 20Gi `local-path`, no backup) and the RustFS bucket `langfuse-events` (the `rustfs_consumers` entry `langfuse`; the namespace carries `rustfs.storage/client`, and its Kustomization depends on `rustfs-provision`, because every ingested event is written to the bucket before the worker processes it).
- ClickHouse's password is in its own `clickhouse-auth` Secret, which the chart reads too, so rotating a Langfuse key does not restart the only replica.
- The events bucket has no expiry, because Langfuse reads the objects back for trace detail, and trace retention in ClickHouse is an Enterprise feature, so the bucket and the 20Gi volume grow with tracing. Media lands under `media/` in the same bucket.
