---
paths:
    - "template/config/kubernetes/apps/network/**"
    - "kubernetes/apps/network/**"
    - "template/config/kubernetes/apps/kube-system/coredns/**"
    - "kubernetes/apps/kube-system/coredns/**"
---

# Gateway path (`network`, CoreDNS)

- The `network` namespace cannot enforce `restricted` yet: only `k8s-gateway` fails it, on `runAsNonRoot` and seccomp (server dry run, 2026-12-14). Its container already drops every capability, blocks privilege escalation and runs read-only; `unifi-dns` no longer fails. Earlier dry runs (2026-10-31) also failed both on capabilities and privilege escalation.
- `cloudflare-tunnel` has no PodDisruptionBudget. Both `cloudflared` pods export `cloudflared_tunnel_ha_connections` (read 2026-11-01).
