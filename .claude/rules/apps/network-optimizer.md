---
paths:
    - "template/config/kubernetes/apps/network-optimizer/**"
    - "kubernetes/apps/network-optimizer/**"
---

# Network Optimizer (`[network_optimizer]`)

- `network-optimizer/network-optimizer` is Network Optimizer, which audits and monitors the UniFi network and writes time series to the InfluxDB in `observability`, on the app-template chart at `optimizer.${SECRET_DOMAIN}` on the internal gateway only. UDP traces reach the internet; ICMP-mode traces still stop at the node, because Cilium's eBPF masquerade does not translate errors that wrap an ICMP echo, so pick UDP in Network Tools. The app's .NET `Ping` class shells out to `/bin/ping4` when it has no raw socket, so the copied binaries cover that path too. Its SQLite database and keys are on a 5Gi `local-path` volume at `/app/data`, with a nightly copy off it once `[volume_backup]` is set (`.claude/rules/apps/volume-backup.md`, whose job needs this claim name, and `sqlite3` and GNU `tar` in this image). The optional `oidc_client_id` is an OIDC client created by hand in Pocket ID with the callback `/signin-oidc/pocket-id`. The UniFi API key, the InfluxDB connection and the Pocket ID role mapping are entered in the app's Settings and live in its SQLite database, not in this repo; `cluster.sample.toml` lists those steps.
- Change Control (since 2.11.0) keeps config snapshots in the SQLite database (full for 30 days, daily for 365) and takes an hourly UniFi `.unf` backup (keeps 7), so watch the 5Gi `/app/data` claim and the nightly R2 tarball (76 MB before 2.11.0). A migration beyond CreateTable, AddColumn and CreateIndex means a backup first, because Flux's rollback cannot undo the schema.
