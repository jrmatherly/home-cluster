---
paths:
    - "images/**"
    - ".github/workflows/model-images.yaml"
---

# Model images

- When a model pin changes, put the digest from the Model Images run summary in the HelmRelease, and make the new GHCR package public after its first push, because the kubelet pulls it with no pull secret.
