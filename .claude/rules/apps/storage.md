---
paths:
    - "template/config/kubernetes/apps/storage/**"
    - "kubernetes/apps/storage/**"
---

# Storage

- `storage/local-path-provisioner` provides the default StorageClass `local-path`. Its volumes are directories under `/var/mnt/local-path`, declared as a Talos `UserVolumeConfig` in `talos/all/72-volumes.yaml`, so each volume is pinned to one node and has no size limit. The HelmRelease lists `local-path` under `storageClassConfigs` (chart 0.0.38): once that map is set, the chart renders and the provisioner serves only the classes in it (`templates/storageclass.yaml`, `pickConfig`), so every class, `local-path` included, must be an entry, or existing `local-path` volumes stop provisioning. The top-level `nodePathMap` and `storageClass` stay as the fallback if the map empties. `helm template` on 2026-12-12 showed the `local-path` StorageClass and the Deployment unchanged and only `config.json` different. With `open_cowork_workspaces_enabled`, `local-path-workspaces` is the second entry: path `/var/mnt/workspaces` on each `workspace_node`, looped over those nodes, with no `DEFAULT_PATH_FOR_NON_LISTED_NODES` entry, so the provisioner refuses a claim on any other node instead of putting it on nodefs (`.claude/rules/apps/workspaces.md`).
