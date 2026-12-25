---
name: talos-upgrade
description: Walks the owner through a Talos or Kubernetes version upgrade of this cluster, one node at a time, after a pre-flight that stops on any problem. The owner runs every node operation and the etcd snapshot in his Terminal panel; the skill checks health between nodes and names the next one. Run only by hand.
argument-hint: "talos <version> | k8s <version>"
disable-model-invocation: true
---

# Talos upgrade

The pins live in `template/config/talos/topf.yaml.j2` (`talosVersion` and `kubernetesVersion`, each behind a `# renovate:` comment). Renovate or the owner bumps the pin and it is merged first; this skill rolls the merged pin onto the nodes. It never runs a node operation, a drain or an etcd snapshot itself: those run in the owner's Terminal panel (`.claude/rules/talos.md`), as does `just talos diff`, which reads 1Password. It reads and checks.

## Pre-flight

In order. A failure at any step stops the run with the reason.

1. **The window.** Read the local time. Between 02:45 and 03:30 the cluster-guard refuses node maintenance, because the UniFi gear auto-updates at 03:00 and a switch reboot mid-drain loses etcd quorum. Refuse inside it, and say when it ends.
2. **Something to upgrade.** The argument's version must differ from what runs (`kubectl get nodes -o wide` for the kubelet and OS image) and equal the pin in `template/config/talos/topf.yaml.j2` on `origin/main`. Compare only the nodes without a `talosVersion` of their own in `talos/topf.yaml`; the others are held back. If the running version already equals the argument, reply "nothing to upgrade", name the held nodes and any final apply still to do, and stop. To move a held node, for example to a 1.14 patch release, the owner raises its `talos_version` in `cluster.toml`, the render is merged, and he runs `just talos upgrade-node <node>` for that node alone. If the pin does not equal it, the bump is not merged: stop and say so. The recipes read the local render, not `origin/main`, so also check that local `HEAD` equals `origin/main` and that `yq '.talosVersion, .kubernetesVersion' talos/topf.yaml` shows the argument; if not, the owner pulls and runs `just configure` first.
3. **Health.** Run `just talos health`. It checks Talos, nodes, pods, Flux and CloudNativePG, and fails when a node or Flux object is not Ready.
4. **Config drift.** Ask the owner to run `just talos diff` in his Terminal panel: it fetches the Talos secrets bundle from 1Password (`just talos topf`), so it raises his 1Password prompt. From its output, name every committed but unapplied change to the owner (for example a logging patch). The upgrade does not apply it: `topf upgrade` installs the new image and reboots, and sends no config (read in topf v0.7.0), and the `just talos apply` under Finish does. A setting the new version needs from its first boot goes on before that node's upgrade, with `just talos apply-node <node>`. The owner decides whether to go on.
5. **Extensions** (a `talos` bump only, and best before the bump is merged). An installer image that exists proves nothing: for some dropped extensions the factory substitutes another without an error (1.15 swaps `nonfree-kmod-nvidia-lts` for the open modules), and one that keeps its name can move to a driver branch without your hardware. For each distinct `schematicId` of the nodes to upgrade in `talos/topf.yaml`, read its extensions (`curl -s https://factory.talos.dev/schematics/<id>`) and compare their versions in `https://factory.talos.dev/version/<version>/extensions/official` for the running and the new version, then read the `siderolabs/extensions` release notes. Check a driver that changes branch against the node's hardware. A node that must stay behind gets a `talos_version` in `cluster.toml` first.
6. **Kubernetes readiness** (a `k8s` bump only). Use the `k8s-upgrade-readiness` skill for what applies to Talos. Its managed-cluster steps (AKS, EKS, GKE node pools) and its cgroup v1 and containerd 1.x checks do not apply, because Talos ships its own runtime and cgroup v2. What applies:
    - PodDisruptionBudgets with no allowed disruptions, which hang a drain (a one-instance CloudNativePG cluster is handled by `just talos drain`'s maintenance window, see `CLAUDE.md`);
    - admission webhooks with `failurePolicy: Fail` whose Service has no endpoints;
    - deprecated APIs still requested (`kubectl get --raw /metrics`, `apiserver_requested_deprecated_apis`) and CRD `storedVersions` on a deprecated version;
    - kubelet and API server version skew.
7. **Snapshot.** Ask the owner to run `just talos etcd-snapshot <absolute directory outside the repo>` in his Terminal panel and confirm it wrote a file. The snapshot holds every object in the cluster, Secrets included, so the skill never runs it and never reads the file.

## Rolling the nodes

- **Talos:** one node at a time, control planes first, then workers. Skip a node with a `talosVersion` of its own in `talos/topf.yaml`: it is held back on purpose. For each, the owner runs `just talos upgrade-node <node>` in his Terminal panel. The recipe drains the node (its preflight and CloudNativePG switchover included), upgrades it with topf, and resumes it. Between nodes the skill checks that `kubectl get nodes -o wide` shows the new version under OS-IMAGE for that node (a node that fails its first boot goes back to the old Talos and still looks healthy), runs `just talos health` and `just kube primaries`, reports the result, and only then names the next node. Any failure stops the roll; the owner decides the next step.
- **Talos 1.14 to 1.15, what is left:** the roll is done (2026-12-24: seven nodes on 1.15.0, `k8s-gpu-1` held on 1.14.9). Only the final `just talos apply` remains. It ends `talosctl rollback` on the nodes that run 1.15, because 1.14 cannot read a stored 1.15 config, so the owner runs it once satisfied with 1.15, and nothing is applied to those nodes before. It does not show the line Finish names. On the nodes that run 1.15 it shows `DiskSMARTConfig`, `WorkloadResourceConfig` and `readinessCheck`, plus `trustdCheckExtKeyUsage` on workers and the move from `cluster.etcd` to `EtcdCAConfig` and `EtcdMemberConfig` on control planes (rendered 2026-12-24). `k8s-gpu-1` shows only `sync_fs = false`, because topf generates its config for the 1.14 it runs. Check `just talos health` after each control plane's prompt. After it, drop the `cluster.etcd` branch in `control-plane/00-etcd.yaml.tpl.j2` and delete this bullet. The two `<1.38` holds in `.renovaterc.json5` stay until no node runs 1.14.
- **Kubernetes:** after Talos is current on every node that is not held back, and only to a version the oldest Talos in the cluster supports (1.14: up to 1.37), the owner runs `just talos upgrade-k8s` in his Terminal panel. Then the skill runs `just talos health`.

## Finish

`upgrade-node` installs the new Talos but leaves each node's stored `UnattendedInstallConfig` installer image on the old version, so `just talos diff` still shows that one line on every node it upgraded (2026-12-17). The owner runs `just talos apply` in his Terminal panel (one `[y/n]` per node, mode `NO_REBOOT`), then `just talos diff`, which must exit 0 with "no changes to apply" on every node.

Report the versions now running (`kubectl get nodes -o wide`), the health result, the drift from step 4 that was applied, and any node or step skipped. Point the owner at `docs/src/content/docs/operations/node-maintenance.mdx` for host-side steps.
