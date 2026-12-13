---
paths:
    - "template/config/kubernetes/apps/network/**"
    - "kubernetes/apps/network/**"
    - "template/config/kubernetes/apps/kube-system/coredns/**"
    - "kubernetes/apps/kube-system/coredns/**"
---

# Gateway path (`network`, CoreDNS)

- The `network` namespace cannot enforce `restricted`: `k8s-gateway` and `unifi-dns` fail it (capabilities and privilege escalation, plus `runAsNonRoot` and seccomp on `k8s-gateway`; server dry runs, 2026-10-31).
- `cloudflare-tunnel` has no PodDisruptionBudget. Both `cloudflared` pods export `cloudflared_tunnel_ha_connections` (read 2026-11-01).
