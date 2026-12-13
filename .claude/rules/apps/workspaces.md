---
paths:
    - "template/config/kubernetes/apps/workspaces/**"
    - "kubernetes/apps/workspaces/**"
    - "template/config/talos/all/32-workspaces.yaml.tpl.j2"
---

# workspaces (`open_cowork_workspaces_enabled`)

- `workspaces/workspaces` holds open-cowork's per-user browser workspaces (P7). The open-cowork server creates every per-member object (Sandbox, Service, route, SecurityPolicy, Secret, claim). Flux ships only the frame: the namespace, the `open-cowork` Role and RoleBinding, the `ws-oidc` ExternalSecret, the quota, the fence and the admission guard. open-cowork's own folder gains the `workspaces-routes` ReferenceGrant and egress to workspace pods on 8787. Each file's header comment says why it is shaped as it is.
- The Role's verbs mirror what open-cowork's `kube.ts` calls, so change them only together with it.
- **Admission guard, the repo's first `ValidatingAdmissionPolicy`.** There are three policy-and-binding pairs, `workspaces-guard-{routes,services,sandboxes}`, one resource each. They pin the shapes open-cowork's `render.ts` emits, so a shape change there needs the policy changed in the same release window. When editing:
    - Guard every optional field with `has()`. Absent fields are normal, and an error under `failurePolicy: Fail` refuses the write.
    - The domain reaches the CEL only through Flux substitution (the Kustomization's `substituteFrom: cluster-secrets`). Keep `$` out of every expression, so write no anchored regex.
    - kustomize leaves the cluster-scoped objects unnamespaced, so they live in the app folder.
- Workspace nodes: `[[nodes]]` `workspace_node = true` needs `gvisor`, and `open_cowork.workspaces` needs one such node. It renders `talos/all/32-workspaces.yaml`, which adds the label `open-cowork.dev/workspace-node: "true"` (open-cowork's pods select it) and a `UserVolumeConfig` `workspaces` at `/var/mnt/workspaces` on the Proxmox `scsi1` disk. The global `FilesystemTrimConfig` trims that volume, so it has no `trim` section. It is not encrypted even when the node sets `encrypt_disk` (`60-encryption` covers STATE and EPHEMERAL only); no node does today. Add a luks2 block with `allowDiscards` before turning both on. Its StorageClass is in `.claude/rules/apps/storage.md`.
- open-cowork env (its HelmRelease, gated on `open_cowork_workspaces_enabled`): `WORKSPACES_ENABLED`, `WORKSPACE_NAMESPACE`, `WORKSPACE_IMAGE`, `WORKSPACE_OIDC_CLIENT_ID`, `WORKSPACE_IDLE_MINUTES` 30, `WORKSPACE_MAX_RUNNING` 3 and `WORKSPACE_STORAGE` 10Gi. From 0.3.0 the flag without the image and client id fails config validation and the pod never starts, so they move together. `WORKSPACE_IMAGE` (`ghcr.io/jrmatherly/open-cowork-workspace`, tag plus digest) is read by a Renovate custom manager and left out of the Tier 1 digest automerge: a new image is Jason's deploy. `0.2.0` (2026-12-13, OpenCode v2, rev `544e0b8`) migrates each member's history one way at its first v2 start, after writing a backup on the workspace's own PVC, and reaches a pod only at that workspace's next start or cycle. No `PROMETHEUS_URL`: open-cowork never queries Prometheus.
- `prometheusrule.yaml.j2` (with `observability_enabled`) adds `WorkspaceDiskLow`: `/var/mnt/workspaces` under 20% free for 15 minutes. local-path volumes emit no `kubelet_volume_stats_*`, and the chart's `NodeFilesystem*` rules fire statically only below 5%. A workspace node's `/var` is covered by `NodeVarFilesystemLow` (`observability.md`).
- Owner's guide: `private/workspaces-setup.md` (runtime ownership, wake path and DNS, volume policy, what to tell members, the workspace disk, break-glass), scrubbed as `docs/src/content/docs/apps/workspaces.mdx`.
