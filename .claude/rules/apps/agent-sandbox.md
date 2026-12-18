---
paths:
    - "template/config/kubernetes/apps/agent-sandbox-system/**"
    - "kubernetes/apps/agent-sandbox-system/**"
---

# agent-sandbox (`open_cowork_workspaces_enabled`)

- `agent-sandbox-system/agent-sandbox` runs the kubernetes-sigs agent-sandbox controller, which owns the `sandboxes.agents.x-k8s.io` CRD (v1beta1) that open-cowork's workspaces use (P7). It is gated on `open_cowork_workspaces_enabled` (`[open_cowork]` `workspaces = true`), and its namespace is `restricted`, with prune disabled.
- The chart is 0.1.9 at v1.0.15 (0.1.6 at v1.0.14, 0.1.4 at v1.0.10, 0.1.5 at v1.0.12 and v1.0.13). It is the repo's first `GitRepository` chart source (`.claude/rules/flux-apps.md`). Flux applies the chart's `crds/` with `CreateReplace` on install and upgrade through the cluster patch, so the HelmRelease sets nothing for CRDs. The chart also installs the extension CRDs; their controllers stay off (`controller.extensions` defaults to false).
- The image is pinned by tag only. The chart copies `image.tag` into the `app.kubernetes.io/version` label on every object, and a label value cannot hold `@` or `:` or exceed 63 characters. So a `tag@digest` value renders fine but the API server refuses the Deployment, Service and ServiceMonitor (rendered with `helm template` on 2026-12-12). A digest set through a HelmRelease `postRenderers` images entry would keep the label valid, but Renovate's flux manager never reads `postRenderers`, so that digest would go stale at the next tag bump. Renovate's `agent-sandbox` group moves the chart tag and the image tag together, never automerged.
- With observability on, the chart's `ServiceMonitor` and starter `PrometheusRule` (`AgentSandboxControllerMetricsTargetsDown`) render; an outage also fires the generic `TargetDown`.
- A CRD version bump follows upstream `docs/api-migration-guide.md` "Helm Upgrade Ordering". If a rollback (the cluster patch's `RemediateOnFailure`) could strand stored Sandboxes in the new version, label the release `home-cluster.io/remediation: manual` first.
- From v1.0.14, controller-managed Services select by `agents.x-k8s.io/sandbox-uid`, and upstream asks Cilium users who exclude identity labels to exclude it before upgrading. P7 sets `spec.service: false` and selects its own Service by `cowork/user`, so routing is unaffected; the label adds one identity label per Sandbox pod.
- P7 uses no `volumeClaimTemplates`. The controller garbage-collects a template PVC with its Sandbox, and the field is immutable (`sandbox_types.go:313-320`, `:356`, v1.0.14), so open-cowork owns each claim `data-ws-<slug>`.
- Live check on v1.0.14 (P7 Task 3 Step 8, 2026-12-12):
    - Suspend sets `Suspended=True` with reason `PodTerminated`, deletes the pod and leaves the claim `Bound`. Resume brings the pod back with `/data` intact.
    - Deleting a Sandbox leaves its separately created claim and volume, with no owner reference, and a new Sandbox reads the same data. `kubectl delete sandbox --wait` returns before the pod is gone, so wait for the pod's deletion before reusing the name.
    - A plain create under `open-cowork-mode` followed by a server-side apply under `open-cowork` keeps `operatingMode` owned by `open-cowork-mode`.
    - A claim with no class lands on `local-path` and is refused by the quota.
    - An unlabelled gVisor node gets no workspace volume: the provisioner reports that its config does not contain that node.
    - A pod with no labels is still fenced from the LAN and CPA.
