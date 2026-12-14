---
paths:
    - "template/config/kubernetes/apps/cnpg-system/**"
    - "kubernetes/apps/cnpg-system/**"
    - "template/config/kubernetes/components/postgres/**"
    - "kubernetes/components/postgres/**"
    - "template/config/kubernetes/apps/*/*/app/cluster.yaml.j2"
    - "template/config/kubernetes/apps/*/*/app/scheduledbackup.yaml.j2"
---

# Postgres (`cnpg-system`, `[postgres.backup]`)

- `cnpg-system` holds the CloudNativePG operator (`cloudnative-pg`) and its backup plugin (`plugin-barman-cloud`). The plugin must run in the operator's namespace, and its TLS certificates come from cert-manager. The namespace enforces the `restricted` pod security level.
- `[postgres.backup]` in `cluster.toml` (`endpoint` and `bucket`, set together or not at all; the key pair is `ACCESS_KEY_ID` and `SECRET_ACCESS_KEY` in the vault item `postgres-backup`) is the object store for Postgres backups. `components/postgres` renders only when it is set. An app with a database includes that component from its `app/kustomization.yaml`, which adds the `postgres-backup` ObjectStore and ExternalSecret and the `postgresql` ImageCatalog to the app's namespace. Backups land under the Cluster's name in the bucket, so Cluster names must be unique across namespaces. The component also adds a `postgres` PodMonitor that scrapes every instance in the namespace, and `cnpg-system/cloudnative-pg` holds the `postgres-backup` PrometheusRule. Its backup rules use the plugin's `barman_cloud_cloudnative_pg_io_*` metrics, because the `cnpg_collector_*` backup metrics stay at 0 with the plugin. The component's `postgres` CiliumNetworkPolicy admits only the database's own namespace on 5432, so a client in another namespace needs a new rule. The `public` fixture sets the section.
- Each Cluster sets its own resources from its measured working set. CloudNativePG refuses a memory request below `shared_buffers`, and a change to the resources rolls that one cluster.
- Every two-instance cluster sets `primaryUpdateMethod: switchover`. The `kener-db` restart in place took 2 min 44 s; with the switchover, `matherlynet-db` and `reactive-resume-db` took about 34 s from the replica's roll to the old primary back up (both measured 2026-11-01). `ai-kb-db` has one instance, so it restarts in place. `PostgresClusterDegraded` excludes it by name; a new one-instance cluster joins that list. A one-instance cluster blocks a plain `kubectl drain` through CloudNativePG's disruption budget; `just talos drain` lifts it with `nodeMaintenanceWindow` (`reusePVC: true`), so its app is down until the node returns. `public.toml` has one worker, so no fixture renders `podAntiAffinityType: required`.
- A one-instance cluster sets `managed.services.disabledDefaultServices: ["ro"]`, because `-ro` selects only replicas. Its primary PodDisruptionBudget stays (`enablePDB` default): CloudNativePG recommends it, and `just talos drain` lifts it. Radar's "Voluntary evictions blocked" issue for it is accurate and cannot be muted, because `radarhq.io/ignore-checks` covers posture Checks only.
- The shared image in `components/postgres/imagecatalog.yaml.j2` is pinned by digest, and that pin rolls every cluster at once, so its digest PR waits for a hand merge in a window. A plugin-barman-cloud version change also rolls every backed-up cluster, because the chart sets the sidecar image. A full roll took two to four minutes (2026-11-02, 2026-11-11), with a one-instance cluster down for under a minute.
