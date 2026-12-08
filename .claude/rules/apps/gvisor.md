---
paths:
    - "template/config/kubernetes/apps/kube-system/gvisor/**"
    - "kubernetes/apps/kube-system/gvisor/**"
    - "template/config/talos/all/31-gvisor.yaml.tpl.j2"
    - "template/config/kubernetes/apps/kube-system/cilium/**"
---

# gVisor (`[[nodes]].gvisor`)

- `gvisor = true` on a `[[nodes]]` entry promises that the node's schematic includes `siderolabs/gvisor`. It sets `.Node.Data.gvisor` in topf, and `talos/all/31-gvisor.yaml.tpl` labels the node `home-cluster.io/gvisor: "true"` through `KubeNodeConfig`, with no reboot. The computed `gvisor_enabled` (any node) gates the RuntimeClass and Cilium's `hostNamespaceOnly`. Decision record: `docs/src/content/docs/decisions/gvisor.mdx`.
- Since 2026-12-08, `k8s-worker-1` to `-4` set `gvisor = true` and their own `schematic_id` `8e8827b5b91420728f8415f3dc200fbf23b425ec07bf27cdc92a676367ee9edf` (gvisor plus qemu-guest-agent). The control planes keep `[talos].schematic_id`, and `k8s-gpu-1` keeps its nvidia schematic.
- The selector uses our own label, not the extension's `extensions.talos.dev/gvisor`, whose value is the extension version and changes on every Talos upgrade.
- Trust limit: NodeRestriction lets any node's own credentials set `home-cluster.io/gvisor` on itself. That fails closed: a node without the `runsc` handler cannot start a sandbox, so its gVisor pods stay in `ContainerCreating`.
- `validate.py` refuses `gvisor` on a controller (`gVisor runs on workers only`) and on a node whose `kernel_modules` include `nvidia` (`sandboxes stay off the GPU node`). The invalid fixtures are `gvisor-on-controller` and `gvisor-with-nvidia`. The `public` fixture's worker `k8s-2` sets it.
- The RuntimeClass `gvisor` uses handler `runsc` (systrap), not `runsc-kvm`. The workers have nested virtualization, so KVM would run, but systrap is gVisor's recommended platform inside a VM. The extension also writes `10-gvisor-kvm.part` and `runsc-kvm.toml`, unused.
- `socketLB.hostNamespaceOnly: true` renders only when `gvisor_enabled`: gVisor's netstack never makes the host `connect()` that the socket load balancer hooks, so Services would break in its pods. It applies to every pod on every node: pod traffic is translated per packet at the veth, still before policy, so policies on pod ports (Envoy's 10443) are unchanged. Evidence from 2026-12-08: all 8 agents report `Socket LB Coverage: Hostns-only`, the ai-kb OIDC fetch returned 200, and Hubble showed no new namespace drops.
- cilium/cilium#49762 (open on 2026-12-08): with `hostNamespaceOnly`, a new connection can reach a backend that has left a Service while another Service still selects it. After a CloudNativePG switchover a client can keep hitting the demoted primary (`cannot set transaction read-write mode during recovery`). After every switchover while gVisor is on (a drain, a node upgrade, `just kube switchover`), watch VictoriaLogs for `read-only transaction` or `read-write mode during recovery` for 60 minutes. The remedy is to restart the client. Recheck the issue before a Cilium upgrade.
- Host-namespace users are unaffected: Talos log shipping to `127.0.0.1:30170`/`30171` (`observability.md`, `talos/all/80-logging.yaml.tpl`) still goes through the socket load balancer.
- Overhead `overhead.podFixed`: 32Mi and 10m. It comes from the idle sandbox measured on 2026-12-08 (24.4 MiB and 0.7m over runc, rounded up to 16Mi steps with a 10m floor). It counts toward scheduling, ResourceQuota and the pod cgroup limit, and only pods admitted after the change carry it. Gate G9 passed: `npm ci` 1.72× runc, `git clone` 0.99×, +68 MiB peak (about 44 MiB anon and shmem).
- `just template render-fixture <fixture>` renders a fixture (`public` turns gVisor on) in a scratch copy with makejinja, oxfmt, kubeconform and topf, without naming `cluster.toml`. Use it to check a branch the real config leaves off; `plugin.py` reads `HOME_CLUSTER_CONFIG`.
- Order: the extension before the label. Upgrade a worker to the gVisor schematic (`just talos upgrade-node`), check `talosctl get extensions`, and only then set `gvisor = true` and `just talos apply-node`. Rollback is the reverse: stop the gVisor workloads, set `gvisor = false`, push and `apply-node` (Talos drops its labels via `talos.dev/owned-labels`), then restore the old `schematic_id` and upgrade.
