---
paths:
    - "template/config/kubernetes/apps/radar/**"
    - "kubernetes/apps/radar/**"
---

# Radar (`[radar]`)

- `[radar]` in `cluster.toml` (`oidc_client_id`, the ID of an OIDC client created by hand in Pocket ID, needing `[pocket_id]`; the client secret is `OIDC_CLIENT_SECRET` in the vault item `radar`) gates the `radar` namespace, which enforces the `restricted` pod security level. `radar/radar` is Radar, a Kubernetes UI, from its own chart at `radar.${SECRET_DOMAIN}` on the internal gateway. It signs users in with Pocket ID itself (`auth.mode: oidc`) and acts as the signed-in user through impersonation, so its ServiceAccount can read every Secret and impersonate anyone: treat the pod as cluster-admin, which is why a NetworkPolicy admits only the `network` namespace on 9280 (`radar-db` is covered by the Postgres component's policy). What a user may do comes from `clusterrolebinding.yaml`, which binds the Pocket ID group `cluster_admins` (as `oidc:cluster_admins`) to `cluster-admin`. Its timeline is in the CloudNativePG cluster `radar-db`, which has no backup on purpose, so a missing ScheduledBackup or empty `lastSuccessfulBackup` on `radar-db` is not an audit finding.
- `mcp.oauth.enabled` lets Claude Code sign in through Pocket ID, and `--mcp-read-only` (in `extraArgs`) serves MCP only at `https://radar.${SECRET_DOMAIN}/mcp-readonly`, the one resource the sign-in accepts. A client pointed at `/mcp` registers but its authorize call fails with `invalid_request`, because it sends no valid `resource` (Radar `internal/auth/mcp_oauth.go`, v1.23.1). Without the OAuth flag every `/.well-known/oauth-*` path answers a plain-text 404, which Claude Code reports as "JSON Parse error: Unrecognized token ' '" (2026-12-14). Radar holds client registrations in memory and the chart switches to Recreate rollouts, so after any Radar restart each MCP client reconnects.
