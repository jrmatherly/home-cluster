---
paths:
    - "template/config/kubernetes/apps/kube-system/gvisor/**"
    - "kubernetes/apps/kube-system/gvisor/**"
    - "template/config/talos/all/31-gvisor.yaml.tpl.j2"
    - "template/config/kubernetes/apps/kube-system/cilium/**"
---

# gVisor (`[[nodes]].gvisor`)

- `gvisor = true` on a `[[nodes]]` entry promises that the node's schematic includes `siderolabs/gvisor`. Decision record: `docs/src/content/docs/decisions/gvisor.mdx`.
- The selector uses our own label, not the extension's `extensions.talos.dev/gvisor`, whose value is the extension version and changes on every Talos upgrade.
- Trust limit: NodeRestriction lets any node's own credentials set `home-cluster.io/gvisor` on itself. That fails closed: a node without the `runsc` handler cannot start a sandbox, so its gVisor pods stay in `ContainerCreating`.
- The extension also writes `10-gvisor-kvm.part` and `runsc-kvm.toml`, unused.
- `socketLB.hostNamespaceOnly: true` renders only when `gvisor_enabled`: gVisor's netstack never makes the host `connect()` that the socket load balancer hooks, so Services would break in its pods. It applies to every pod on every node: pod traffic is translated per packet at the veth, still before policy, so policies on pod ports (Envoy's 10443) are unchanged.
- cilium/cilium#49762 (open on 2026-12-24): with `hostNamespaceOnly`, a new connection can reach a backend that has left a Service while another Service still selects it. After a CloudNativePG switchover a client can keep hitting the demoted primary (`cannot set transaction read-write mode during recovery`). After every switchover or failover while gVisor is on (a drain, a node upgrade, `just kube switchover`, or CloudNativePG failing over after a node dies), watch VictoriaLogs for `read-only transaction` or `read-write mode during recovery` for 60 minutes. The remedy is to restart the client. Recheck the issue before a Cilium upgrade.
- Host-namespace users are unaffected: Talos log shipping to `127.0.0.1:30170`/`30171` (`observability.md`, `talos/all/80-logging.yaml.tpl`) still goes through the socket load balancer.
- Overhead (`overhead.podFixed`, 32Mi and 10m): only pods admitted after the change carry it. Gate G9 passed: `npm ci` 1.72× runc, `git clone` 0.99×, +68 MiB peak (about 44 MiB anon and shmem).
- Order: the extension before the label. Upgrade a worker to the gVisor schematic (`just talos upgrade-node`), check `talosctl get extensions`, and only then set `gvisor = true` and `just talos apply-node`. Rollback is the reverse: stop the gVisor workloads, set `gvisor = false`, merge the render and `apply-node` (Talos drops its labels via `talos.dev/owned-labels`), then restore the old `schematic_id` and upgrade.
