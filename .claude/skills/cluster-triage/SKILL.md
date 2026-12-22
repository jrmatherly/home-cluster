---
name: cluster-triage
description: Read-only diagnosis of a broken app or Flux object in this cluster. Use when something is not Ready, a HelmRelease fails, a pod crash-loops, a route returns errors, or the user asks "why is X down" or "what's wrong with the cluster". It walks Flux source, Kustomization, HelmRelease, workload, pod and Cilium drops, reads the app's rule file, and ends with a proposed change to a .j2 template. It changes nothing in the cluster. It runs in a subagent that does not see the conversation, so pass the app or the symptom as the argument. Not for version bumps (update-apps) or node upgrades (talos-upgrade).
argument-hint: "[<namespace>/<app> | <symptom>]"
context: fork
background: false
allowed-tools: Bash(kubectl get *), Bash(kubectl describe *), Bash(kubectl logs *), Bash(kubectl events *), Bash(kubectl top *), Bash(kubectl * get *), Bash(kubectl * describe *), Bash(kubectl * logs *), Bash(kubectl * events *), Bash(flux get *), Bash(flux events *), Bash(flux * get *), Bash(just talos health), Read, Grep, Glob, mcp__radar__issues, mcp__radar__diagnose, mcp__radar__get_changes, mcp__radar__get_events, mcp__radar__get_resource, mcp__radar__list_resources, mcp__radar__search, mcp__radar__get_workload_logs, mcp__radar__get_pod_logs, mcp__radar__query_prometheus
---

# Cluster triage

Find the first layer that is wrong, name the root cause, and propose the Git change that fixes it. Triage reads. It never applies, patches, edits, scales, annotates, labels, restarts, drains, cordons, execs into a pod, or reconciles, suspends or resumes Flux. A live patch is at most a test the owner runs, and the fix is always a change to a `.j2` source under `template/config/`.

## How it reads

- When the `mcp__radar__*` tools are present, start with `issues`, then `diagnose` on the suspect and `get_changes`. An issues row is a hypothesis: confirm it with one read at the layer it names below. Radar redacts Secret data in its resource and log tools; never use `exec_pod`. Radar is a local MCP entry on the owner's machine, so when it is absent or a call fails, use kubectl and flux.
- `kubectl` and `flux` run outside the sandbox through `sandbox.excludedCommands` in `.claude/settings.local.json`, so they reach the cluster. Never curl a LAN address.
- Prometheus and VictoriaLogs are read through the API server proxy: `kubectl get --raw "/api/v1/namespaces/observability/services/<service>:<port>/proxy/<path>"`, for example a PromQL `api/v1/query?query=...` or a LogsQL `select/logsql/query?query=...`.
- Secret data is never read: the cluster-guard refuses it ("reading Secret data is refused"). Read a Secret's key names with `kubectl describe secret`, and its ExternalSecret's status instead.
- Start with `just talos health` when there is no argument or the symptom is cluster-wide (many apps, restart bursts); `docs/src/content/docs/operations/restart-burst-triage.mdx` covers bursts.

## The walk

Stop at the first layer that is not healthy, explain it, and only then look further down if the cause is below it.

1. **Flux source.** `flux get sources all -A` for the app's OCIRepository or HelmRepository: a failed fetch or a missing tag. Use the `k8s-flux-troubleshooting` skill.
2. **Kustomization.** `flux get ks -A`, then `kubectl -n <ns> describe kustomization <app>`: a `dependsOn` not ready, a substitution failure, a manifest the API refuses. An app's Flux Kustomization lives in the app's namespace.
3. **HelmRelease.** `flux get hr -A`, `kubectl -n <ns> describe helmrelease <app>`, `flux events --for HelmRelease/<app> -n <ns>`: an upgrade failure, an immutable field, a remediation loop, a values error. Use `k8s-helm-troubleshooting`.
4. **Workload.** `kubectl -n <ns> get deploy,sts,ds,job,cronjob`, `describe` the one that is not ready: replicas, rollout, PVC binding (`k8s-storage-troubleshooting`), scheduling.
5. **Pod.** `kubectl -n <ns> get pods`, `describe pod`, `logs --previous`: crash loop, probe failure, image pull, OOM, a missing Secret key (`k8s-external-secrets-troubleshooting`, then the ExternalSecret's status and `template/scripts/secret_map.py` for the field it expects).
6. **Drops.** When a pod runs but its calls fail or time out, read what Cilium dropped for that workload, through the proxy (no `hubble observe`, no collector). Prometheus: `sum by (source_workload, reason, destination_namespace, destination_workload) (increase(hubble_drop_total{source_namespace="<ns>"}[1h]))`, and the same on `hubble_policy_verdicts_total` by `action` and `match`; swap source and destination for traffic the app should receive. Filter on the namespace and group by workload: the workload label is empty for some pods (CloudNativePG instances among them), so a workload filter can hide them. Then VictoriaLogs (`victoria-logs:9428`): `kubernetes.container_name:cilium-agent flow.source.namespace:<ns> flow.verdict:DROPPED _time:1h | stats by (flow.source.workloads, flow.destination.namespace, flow.destination.workloads, flow.IP.destination, flow.l4.TCP.destination_port, flow.drop_reason_desc, flow.egress_denied_by) count() lines`. Two things mislead here: most drop lines are `VLAN_FILTERED` ingress with no source namespace, host LAN noise and not the app's drops; and if the metrics look frozen, a rejected `contextOptions` edit holds every metric edit until the agents restart. `.claude/rules/apps/hubble.md` has the rest.
7. **Network.** For errors on a route or a dial that times out: the HTTPRoute and Gateway (`k8s-gateway-api-troubleshooting`, `k8s-envoy-gateway-troubleshooting`), the app's `networkpolicy.yaml` and the receiver's, DNS (`k8s-coredns-troubleshooting`), Cilium (`k8s-cilium-troubleshooting`).

At each layer, read the app's rule file `.claude/rules/apps/<app>.md` first: it records the app's known quirks, its dependencies and the decisions behind its settings. The matching upstream skill (`k8s-cert-manager-troubleshooting`, `k8s-cloudnative-pg-troubleshooting`, `k8s-prometheus-troubleshooting`, `k8s-grafana-troubleshooting`, `k8s-fluent-bit-troubleshooting` and the ones above) gives the generic checks; the rule file wins where they differ.

## The reply

End with, in this order:

1. The root cause in one sentence, and the evidence (the command and the line of its output).
2. The proposed change: the `.j2` file under `template/config/` and the edit, then "run `just configure`, commit on a branch, open a pull request, and merge and reconcile with the owner's go".
3. What was not checked.

If the cause is outside Git (a node, the host, an upstream outage, a vault value), say so and hand the step to the owner.
