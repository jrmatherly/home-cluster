---
paths:
    - "template/config/talos/**"
    - "talos/**"
    - "template/config/bootstrap/mod.just"
    - "bootstrap/mod.just"
---

# Editing Talos config

- topf (github.com/postfinance/topf) builds each node's machine config from `topf.yaml` plus the strategic merge patches beside it. Patches merge alphabetically within each directory, in this order: `all/`, `control-plane/`, `worker/`, `node/<hostname>/`. Later patches win. The two-digit prefix on each file sets its order.
- Don't use `talosctl gen config` or `talosctl patch mc` here. Render with `just talos render`, preview with `just talos diff`, and apply with `just talos apply` or `just talos apply-node <node>`. The apply asks `[y/n]` after its diff, and with no terminal topf declines and changes nothing ("stdin is not a terminal"), so Claude starts it in Jason's Terminal panel (`run_in_terminal`) and Jason answers; never pass `--confirm=false` (2026-12-12).
- A `*.yaml.tpl` file is a per-node Go template. It can read `.Node.Host`, `.Node.IP`, `.Node.Role`, and `.Node.Data.*`. `.Node.RuntimeData.TalosVersion` is the version the node runs, empty in an offline render, so a setting that moves between versions can check it (none does today), with the pins as the fallback: `coalesce .Node.RuntimeData.TalosVersion .Node.TalosVersion .TalosVersion`. The `data:` block in `topf.yaml.j2` defines the keys under `.Node.Data`. To add a per-node value, add it there and in `validate.py`'s `Node` model.
- A node's `talos_version` in `cluster.toml` holds it on its own Talos release: `just talos upgrade` and `upgrade-node` then leave it there (`upgrade-node` still drains it first), and Renovate does not raise it. Rebuild such a node from an ISO of its own version: topf takes the config format from the version the node runs, maintenance mode included, and the installer from the pin, so a newer ISO leaves it with a config its Talos cannot read. `k8s-gpu-1` is held on v1.14.9 (2026-12-24), because Talos 1.15 ships no driver for its GTX 1080 (`.claude/rules/apps/localai.md`). Only a worker can be held on 1.14: `control-plane/00-etcd.yaml.j2` needs 1.15, and an offline render does not catch it. Kubernetes stays below 1.38 while a node runs Talos 1.14.
- Patches use multi-document config (`apiVersion: v1alpha1` plus a `kind`, such as `HostnameConfig` or `TimeSyncConfig`). They follow the Talos v1.15 strategic merge rules from <https://docs.siderolabs.com/talos/v1.15/configure-your-talos-cluster/system-configuration/patching>:
    - A list value is appended. `KubeNetworkConfig.podSubnets` and `serviceSubnets` are replaced. `network.interfaces` merges on `interface:` or `deviceSelector:`.
    - A document matches on `kind`, `apiVersion`, and `name`. A document with no match is appended.
    - One patch file cannot modify the same document twice.
    - `$patch: delete` removes a field or a whole document, but not the main `v1alpha1` document.
    - Use strategic merge patches, not RFC 6902 `op`/`path` patches.
- topf rejects unknown keys (`unknown keys found during decoding`). Check field names against the v1.15 reference with the `siderolabs-docs` MCP. Don't use the v1.12 links in the generic `siderolabs` skill.
- `resume <node> no-wait` and `uncordon <node> no-wait` have not run for real; without them a chained resume stalled until its 10-minute timeout (measured 2026-11-01). A drain that fails after opening a one-instance CloudNativePG cluster's maintenance window leaves it open until `resume` or `just talos end-maintenance <node>` runs.
- Every topf call goes through `just talos topf <args>`, which fetches the secrets bundle. topf writes a new bundle when the file is missing, so never run bare `topf` in `talos/` against the running cluster. `just talos diff` exits 2 when it finds changes.
