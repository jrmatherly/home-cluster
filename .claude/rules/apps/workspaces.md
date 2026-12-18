---
paths:
    - "template/config/kubernetes/apps/workspaces/**"
    - "kubernetes/apps/workspaces/**"
    - "template/config/talos/all/32-workspaces.yaml.tpl.j2"
---

# workspaces (`open_cowork_workspaces_enabled`)

- `workspaces/workspaces` holds open-cowork's per-user browser workspaces (P7). The open-cowork server creates every per-member object (Sandbox, Service, route, SecurityPolicy, Secret, claim). Flux ships only the frame. open-cowork's own folder gains the `workspaces-routes` ReferenceGrant and egress to workspace pods on 8787. Each file's header comment says why it is shaped as it is.
- **Admission guard, the repo's first `ValidatingAdmissionPolicy`.** The policies pin the shapes open-cowork's `render.ts` emits, so a shape change there needs the policy changed in the same release window. When editing:
    - Guard every optional field with `has()`. Absent fields are normal, and an error under `failurePolicy: Fail` refuses the write.
    - kustomize leaves the cluster-scoped objects unnamespaced, so they live in the app folder.
    - `workspaces-guard-routes` refuses every route filter except one: the `content-security-policy` header open-cowork adds with `WORKSPACE_CONNECT_FENCE` (`ResponseHeaderModifier`, `add` only, one header, value `connect-src 'self' blob: data:` plus at most one lowercase `https://host[:port]`). A new fence value shape needs the regex changed first, or every workspace start is refused. Flux substitution runs over the file, so the regex ends in `\z`, never `$`.
- Workspace nodes: the `workspaces` volume at `/var/mnt/workspaces` is not encrypted even when the node sets `encrypt_disk` (`60-encryption` covers STATE and EPHEMERAL only); no node does today. Add a luks2 block with `allowDiscards` before turning both on. Its StorageClass, `local-path-workspaces`, is in `.claude/rules/apps/open-cowork.md` (Personal agents).
- open-cowork env (its HelmRelease, gated on `open_cowork_workspaces_enabled`): from 0.3.0 the `WORKSPACES_ENABLED` flag without the image and client id fails config validation and the pod never starts, so they move together. A new `WORKSPACE_IMAGE` is Jason's deploy, never an automerge. `0.2.0` (2026-12-13, OpenCode v2, rev `544e0b8`) migrates each member's history one way at its first v2 start, after writing a backup on the workspace's own PVC, and reaches a pod only at that workspace's next start or cycle. No `PROMETHEUS_URL`: open-cowork never queries Prometheus. `WORKSPACE_SKILLS_REPO`, `_COMMIT` and `_PATH` (since 2026-12-14, `jrmatherly/org-skills`) make each workspace's `org-skills` init container fetch that commit into a read-only `/opt/org-skills` at its next start, failing open on a fetch error. REPO and COMMIT go together or config refuses to start. To change the skill set, merge in `org-skills`, set `_COMMIT` to the new merge commit on main, then suspend and resume each workspace. A workspace env change needs `flux reconcile hr open-cowork -n open-cowork`, because the Kustomization alone did not roll the pod.
- Owner's guide: `private/workspaces-setup.md` (runtime ownership, wake path and DNS, volume policy, what to tell members, the workspace disk, break-glass), scrubbed as `docs/src/content/docs/apps/workspaces.mdx`.
