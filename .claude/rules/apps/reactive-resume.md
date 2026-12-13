---
paths:
    - "template/config/kubernetes/apps/reactive-resume/**"
    - "kubernetes/apps/reactive-resume/**"
---

# Reactive Resume (`[reactive_resume]`)

- `[reactive_resume]` in `cluster.toml` (`oidc_client_id` is the ID of an OIDC client created by hand in Pocket ID; it needs `[pocket_id]` and an ingress mode other than `none`) gates the `reactive-resume` namespace, which enforces the `restricted` pod security level. `reactive-resume/reactive-resume` is Reactive Resume v6, a resume builder, on the app-template chart at `resume.${SECRET_DOMAIN}` on the external gateway. Pocket ID is its only login (`FLAG_DISABLE_EMAIL_AUTH`), and a first Pocket ID sign-in creates the account. Uploads go to the S3 bucket, which must exist first; the endpoint is in the Secret an ExternalSecret builds from the `reactive-resume` item because it holds the Cloudflare account ID. Its data is in the CloudNativePG cluster `reactive-resume-db`. `TRUSTED_PROXIES` is the pod CIDR, so the app reads the client address from `X-Forwarded-For`, and a NetworkPolicy admits only the `network` namespace for that reason. Never change `AUTH_SECRET` (signs everyone out, breaks two-factor secrets) or `ENCRYPTION_SECRET` (saved AI keys become unreadable).
