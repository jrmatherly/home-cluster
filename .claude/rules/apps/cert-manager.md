---
paths:
    - "template/config/kubernetes/apps/cert-manager/**"
    - "kubernetes/apps/cert-manager/**"
    - "template/config/kubernetes/apps/network/envoy-gateway/app/certificate.yaml.j2"
---

# cert-manager alerts

- The `CertificateNotReady` and `CertificateRenewalLate` alerts carry the labels `exported_namespace` and `name`. Whether `CertificateRenewalLate` stays quiet across a real renewal is unconfirmed.
- The gateway certificate (`network/envoy-gateway/app/certificate.yaml.j2`, `<domain>-production`) is short-lived by design, so a `notAfter` about 6 days out is normal. It is not an expiry finding unless `CertificateRenewalLate` or `CertificateNotReady` fires, or `renewalTime` is already past.
