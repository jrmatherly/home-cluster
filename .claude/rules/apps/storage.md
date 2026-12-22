---
paths:
    - "template/config/kubernetes/apps/storage/**"
    - "kubernetes/apps/storage/**"
    - "template/config/talos/all/72-volumes.yaml.j2"
---

# Storage

- `storage/local-path-provisioner` provides the default StorageClass `local-path`. Its volumes are directories under `/var/mnt/local-path`, declared as a Talos `UserVolumeConfig` in `talos/all/72-volumes.yaml`, so each volume is pinned to one node and has no size limit. Every class, `local-path` included, must be an entry under `storageClassConfigs`, or existing `local-path` volumes stop provisioning. `local-path-workspaces` is described in `.claude/rules/apps/open-cowork.md` (Personal agents).
