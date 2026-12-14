---
paths:
    - "template/config/kubernetes/apps/network/**"
    - "kubernetes/apps/network/**"
    - "template/config/kubernetes/apps/kube-system/coredns/**"
    - "kubernetes/apps/kube-system/coredns/**"
---

# Gateway path (`network`, CoreDNS)

- The `network` namespace enforces `restricted` (2026-12-14), once `k8s-gateway` ran non-root under `RuntimeDefault` seccomp. A chart bump that drops a security field leaves the new ReplicaSet unable to create pods: the old pods keep serving and the upgrade should time out and roll back (inferred from Flux's wait and remediation defaults, not measured). Within the hour, before the events expire, `kubectl get events -n network --field-selector reason=FailedCreate` names the field. The Envoy Gateway certgen hook Job meets `restricted` by chart default.
- `cloudflare-tunnel` has no PodDisruptionBudget. Both `cloudflared` pods export `cloudflared_tunnel_ha_connections` (read 2026-11-01).
