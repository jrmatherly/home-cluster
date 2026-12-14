---
paths:
    - "template/config/kubernetes/apps/network/**"
    - "kubernetes/apps/network/**"
    - "template/config/kubernetes/apps/kube-system/coredns/**"
    - "kubernetes/apps/kube-system/coredns/**"
---

# Gateway path (`network`, CoreDNS)

- The `network` namespace enforces `restricted` (2026-12-14), once `k8s-gateway` ran non-root under `RuntimeDefault` seccomp. A chart bump that drops a security field leaves the ReplicaSet failing `FailedCreate` while the HelmRelease can still read Ready, so after any network rollout check `kubectl get events -n network --field-selector reason=FailedCreate`. The Envoy Gateway certgen hook Job meets `restricted` by chart default.
- `cloudflare-tunnel` has no PodDisruptionBudget. Both `cloudflared` pods export `cloudflared_tunnel_ha_connections` (read 2026-11-01).
