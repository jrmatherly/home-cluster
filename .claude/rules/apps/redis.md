---
paths:
    - "template/config/kubernetes/components/redis/**"
    - "kubernetes/components/redis/**"
---

# Redis (`[redis]`)

- `[redis]` in `cluster.toml` (`enabled`; the password, at least 24 letters and digits, is `PASSWORD` in the vault item `redis`) gates `components/redis`, the Redis counterpart of `components/postgres`. An app that needs Redis includes the component from its `app/kustomization.yaml` and gets an instance of its own in its namespace, at `redis:6379`. Instances are never shared between apps, because eviction policy, key names and blast radius differ per consumer.
