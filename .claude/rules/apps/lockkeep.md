---
paths:
    - "template/config/kubernetes/apps/lockkeep/**"
    - "kubernetes/apps/lockkeep/**"
---

# Lockkeep (`[lockkeep]`)

- `[lockkeep]` in `cluster.toml` (`console_oidc_client_id`, giving `lockkeep_enabled`) deploys `lockkeep/lockkeep`: the console (`lockkeep.${SECRET_DOMAIN}`, one replica, `Recreate`) and two replicas of the Claude apps gateway (`claude-gateway.${SECRET_DOMAIN}`), both on the internal gateway only. It is a trial of a release candidate for the owner alone: the proxy's Claude logins are personal, so a second person needs a paid API route first. The owner's steps are in the gitignored `private/lockkeep-setup.md`; the scrubbed page is `docs/src/content/docs/apps/lockkeep.mdx`.
- Plain manifests, not a chart. They keep Lockkeep's own Service names, can't time out while the gateway waits for its setup, and have no automatic rollback that could start an old console on a migrated database. For a new release, compare them with `kubernetes/` at its tag.
- Fill the vault item `lockkeep` before setting the client ID: CLIProxyAPI's ExternalSecret reads `PROVIDER_PROXY_KEY` from it and stops syncing when it is missing. That key reaches a running proxy only when it is also added in Oh-My-CPA, because the seed is read once.
- All keys must exist before the first start. Both gateway pods stay `0/1` until the setup has published a version, and a rolling restart can't finish while no gateway pod is ready. `KubePodNotReady` and `KubeDeploymentReplicasMismatch` fire after 15 minutes of that. To give waiting pods new values, scale the Deployment to 0 and back.
- Reloader restarts the gateway only for `lockkeep-db-ca`, which CloudNativePG replaces about every 90 days and the gateway reads at start. A changed key needs `kubectl -n lockkeep rollout restart deploy/gateway`. A restart cuts an answer that is still running about 30 s after its pod was told to stop.
- Lockkeep names the key variable after the provider's name in its setup, `PROVIDER_<NAME>_KEY`. The name must be `proxy`. Its base URL is `https://llms.${SECRET_DOMAIN}` with no `/v1`: Lockkeep refuses `http://`, so the in-cluster address can't be used. Opus 5.6 and Sonnet 5.6 are refused until the setup's model list names them.
- CoreDNS answers `llms.${SECRET_DOMAIN}` with the internal gateway while `[lockkeep]` is on. The name has another address on the internet, and pods fall back to public resolvers when the UniFi console doesn't answer, so without that line the key could be sent there.
- `BackendTrafficPolicy/claude-gateway` keeps Envoy from repeating a sent request, as on the proxy's own route (`test_route_retries.py`).
- The console's `/internal` paths answer 404 at the gateway: only the gateway pods call them, inside the cluster. `SecurityPolicy/lockkeep-console` adds a Pocket ID login in front of the console. It must never target `claude-gateway`, because Claude Code can't pass a browser login.
- One Pocket ID group, `lockkeep_admins`, opens the console, administers the gateway and may sign in. Never use `cluster_admins` there: Lockkeep adds its admin groups to the allowed ones. There are two OIDC clients: the console's ID is in `cluster.toml`, and the gateway's is entered in Lockkeep's setup.
- Claude Code remembers the gateway's exact certificate, so each renewal means one new `/login`. The wildcard certificate lasts 160 h and renews every 4 to 5 days. Give this host a longer one before anybody relies on it.
- Never put the gateway into the everyday `~/.claude/settings.json`: its starter policy allows only managed MCP servers, and sessions exit when it is unreachable. Use a profile of its own with `CLAUDE_CONFIG_DIR`.
- `ghcr.io/jrmatherly/lockkeep-gateway` is a private package and must stay one. It is built by hand with `--platform linux/amd64 --label org.opencontainers.image.source=`; without the empty label, the package can take over a public repository's access. `lockkeep-registry` holds the token that pulls it, which expires. Image Platforms skips exactly this repository, and Renovate ignores both images.
- Update: take a Backup of `lockkeep-db`, then move both images to the same release in one commit. The way back is to restore that Backup and pin both older images. Never start an older console on a migrated database.
