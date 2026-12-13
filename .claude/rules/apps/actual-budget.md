---
paths:
    - "template/config/kubernetes/apps/actual-budget/**"
    - "kubernetes/apps/actual-budget/**"
---

# Actual Budget (`[actual_budget]`)

- The first sign-in becomes the owner and admin, so the Pocket ID client should be restricted to a group. Every other user is added in Actual's User Directory by Pocket ID username.
- The gitignored `private/actual-budget-setup.md` lists the setup steps.
