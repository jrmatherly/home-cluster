---
paths:
    - "template/config/kubernetes/apps/flux-system/**"
    - "kubernetes/apps/flux-system/**"
---

# Flux alerts

- `flux-system`'s pod security label comes from a Namespace patch in `flux-instance`'s HelmRelease, not from `namespace.yaml`; `flux-apps.md` says why.
