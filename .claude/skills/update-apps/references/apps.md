# Per-app notes

Where each pin comes from. An `(image)` or `(images)` row with no chart row is a plain workload, an app on
`ghcr.io/bjw-s-labs/helm/app-template`, or an image set through the chart its row names. Add a row when an app is added, and add a note when an update teaches
something. Step 5 of the skill keeps this file current.

Contents: Upstream sources, Apps that move together, Order when several are pending, App-specific
cautions, Wait for the release, Post-deploy checks.

## Upstream sources

The chart column is what the template pins. The releases column is where the notes are.

| App                          | Namespace            | Chart pinned                                                                                                                     | Release notes                                                     |
| ---------------------------- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| cilium                       | kube-system          | `quay.io/cilium/charts/cilium`                                                                                                   | <https://github.com/cilium/cilium/releases>                       |
| coredns                      | kube-system          | `ghcr.io/coredns/charts/coredns`                                                                                                 | <https://github.com/coredns/helm/releases>                        |
| metrics-server               | kube-system          | `ghcr.io/home-operations/charts-mirror/metrics-server`                                                                           | <https://github.com/kubernetes-sigs/metrics-server/releases>      |
| nvidia-device-plugin         | kube-system          | `ghcr.io/home-operations/charts-mirror/nvidia-device-plugin`                                                                     | <https://github.com/NVIDIA/k8s-device-plugin/releases>            |
| reloader                     | kube-system          | `ghcr.io/stakater/charts/reloader`                                                                                               | <https://github.com/stakater/Reloader/releases>                   |
| spegel                       | kube-system          | `ghcr.io/spegel-org/helm-charts/spegel`                                                                                          | <https://github.com/spegel-org/spegel/releases>                   |
| cert-manager                 | cert-manager         | `quay.io/jetstack/charts/cert-manager`                                                                                           | <https://github.com/cert-manager/cert-manager/releases>           |
| flux-operator                | flux-system          | `ghcr.io/controlplaneio-fluxcd/charts/flux-operator`                                                                             | <https://github.com/controlplaneio-fluxcd/flux-operator/releases> |
| flux-instance                | flux-system          | `ghcr.io/controlplaneio-fluxcd/charts/flux-instance`                                                                             | same repository as flux-operator                                  |
| cloudflare-dns               | network              | `ghcr.io/home-operations/charts-mirror/external-dns`                                                                             | <https://github.com/kubernetes-sigs/external-dns/releases>        |
| unifi-dns                    | network              | `ghcr.io/home-operations/charts-mirror/external-dns`                                                                             | <https://github.com/kubernetes-sigs/external-dns/releases>        |
| unifi-dns (image)            | network              | `ghcr.io/home-operations/external-dns-unifi-webhook`                                                                             | <https://github.com/home-operations/external-dns-unifi-webhook>   |
| cloudflare-tunnel            | network              | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| cloudflare-tunnel (image)    | network              | `docker.io/cloudflare/cloudflared`                                                                                               | <https://github.com/cloudflare/cloudflared/releases>              |
| envoy-gateway                | network              | `mirror.gcr.io/envoyproxy/gateway-helm`                                                                                          | <https://github.com/envoyproxy/gateway/releases>                  |
| k8s-gateway                  | network              | `codeberg.org/k8s-gateway/charts/k8s-gateway`                                                                                    | <https://codeberg.org/k8s-gateway/k8s_gateway>                    |
| local-path-provisioner       | storage              | `ghcr.io/rancher/local-path-provisioner/charts/local-path-provisioner`                                                           | <https://github.com/rancher/local-path-provisioner/releases>      |
| cloudnative-pg               | cnpg-system          | `ghcr.io/cloudnative-pg/charts/cloudnative-pg`                                                                                   | <https://github.com/cloudnative-pg/cloudnative-pg/releases>       |
| plugin-barman-cloud          | cnpg-system          | `ghcr.io/cloudnative-pg/charts/plugin-barman-cloud`                                                                              | <https://github.com/cloudnative-pg/plugin-barman-cloud/releases>  |
| kube-prometheus-stack        | observability        | `ghcr.io/prometheus-community/charts/kube-prometheus-stack`                                                                      | <https://github.com/prometheus-community/helm-charts/releases>    |
| influxdb                     | observability        | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| influxdb (image)             | observability        | `docker.io/library/influxdb`                                                                                                     | <https://github.com/influxdata/influxdb/releases>                 |
| victoria-logs                | observability        | `ghcr.io/victoriametrics/helm-charts/victoria-logs-single`                                                                       | <https://github.com/VictoriaMetrics/helm-charts/releases>         |
| victoria-logs-collector      | observability        | `ghcr.io/victoriametrics/helm-charts/victoria-logs-collector`                                                                    | <https://github.com/VictoriaMetrics/helm-charts/releases>         |
| fluent-bit                   | observability        | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| fluent-bit (image)           | observability        | `ghcr.io/fluent/fluent-bit`                                                                                                      | <https://github.com/fluent/fluent-bit/releases>                   |
| pocket-id                    | security             | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| pocket-id (image)            | security             | `ghcr.io/pocket-id/pocket-id`                                                                                                    | <https://github.com/pocket-id/pocket-id/releases>                 |
| radar                        | radar                | `ghcr.io/skyhook-io/charts/radar`                                                                                                | <https://github.com/skyhook-io/radar/releases>                    |
| localai                      | ai                   | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| localai (images)             | ai                   | `quay.io/go-skynet/local-ai` and `quay.io/go-skynet/local-ai-backends`                                                           | <https://github.com/mudler/LocalAI/releases>                      |
| pegaprox                     | pegaprox             | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| pegaprox (image)             | pegaprox             | `ghcr.io/pegaprox/pegaprox`                                                                                                      | <https://github.com/PegaProx/project-pegaprox/releases>           |
| matherlynet                  | matherlynet          | `ghcr.io/jrmatherly/matherlynet/charts/matherlynet`                                                                              | <https://github.com/jrmatherly/matherlynet/commits/main>          |
| network-optimizer            | network-optimizer    | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| network-optimizer (image)    | network-optimizer    | `ghcr.io/ozark-connect/network-optimizer`                                                                                        | <https://github.com/Ozark-Connect/NetworkOptimizer/releases>      |
| actual-budget                | actual-budget        | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| actual-budget (image)        | actual-budget        | `ghcr.io/actualbudget/actual`                                                                                                    | <https://github.com/actualbudget/actual/releases>                 |
| ai-workspace                 | ai-workspace         | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| ai-workspace (image)         | ai-workspace         | `ghcr.io/jrmatherly/ai-workspace`                                                                                                | <https://github.com/jrmatherly/ai-workspace/releases>             |
| browserless (image)          | ai-workspace         | `ghcr.io/browserless/chromium` (plain Deployment, pinned by digest)                                                              | <https://github.com/browserless/browserless/releases>             |
| ai-kb                        | ai-kb                | `ghcr.io/jrmatherly/ai-kb/charts/ai-kb` (own chart, `OCIRepository` tag)                                                         | <https://github.com/jrmatherly/ai-kb/releases>                    |
| ai-kb (images)               | ai-kb                | `ghcr.io/jrmatherly/ai-kb-{app,ui,website,docreader}` (one CalVer tag, pinned by digest)                                         | <https://github.com/jrmatherly/ai-kb/releases>                    |
| ai-kb extension (image)      | ai-kb                | `docker.io/paradedb/paradedb-extension` (a `customManagers` rule reads this `image.reference`)                                   | <https://github.com/paradedb/paradedb/releases>                   |
| neo4j (image)                | ai-kb                | `neo4j` (the ai-kb chart's default tag, `2026.09.0`; not pinned here, moves with the chart)                                      | <https://github.com/neo4j/neo4j/releases>                         |
| searxng                      | ai-kb                | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| searxng (image)              | ai-kb                | `ghcr.io/searxng/searxng` (`<y>.<m>.<d>-<commit>` tags, a regex-versioning rule; by digest)                                      | <https://github.com/searxng/searxng/commits/master>               |
| firecrawl                    | firecrawl            | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| firecrawl (images)           | firecrawl            | `ghcr.io/firecrawl/firecrawl` and two `latest`-only images, by digest                                                            | <https://github.com/firecrawl/firecrawl/tags>                     |
| hindsight                    | hindsight            | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| hindsight (image)            | hindsight            | `ghcr.io/vectorize-io/hindsight-api`, by digest                                                                                  | <https://github.com/hindsightai/hindsight/releases>               |
| kener                        | kener                | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| kener (image)                | kener                | `ghcr.io/rajnandan1/kener`                                                                                                       | <https://github.com/rajnandan1/kener/releases>                    |
| reactive-resume              | reactive-resume      | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| reactive-resume (image)      | reactive-resume      | `ghcr.io/reactive-resume/reactive-resume`                                                                                        | <https://github.com/reactive-resume/reactive-resume/releases>     |
| media apps (9 charts)        | media                | `ghcr.io/bjw-s-labs/helm/app-template`                                                                                           | <https://github.com/bjw-s-labs/helm-charts/releases>              |
| sonarr (image)               | media                | `ghcr.io/home-operations/sonarr`                                                                                                 | <https://github.com/Sonarr/Sonarr/releases>                       |
| radarr (image)               | media                | `ghcr.io/home-operations/radarr`                                                                                                 | <https://github.com/Radarr/Radarr/releases>                       |
| prowlarr (image)             | media                | `ghcr.io/home-operations/prowlarr`                                                                                               | <https://github.com/Prowlarr/Prowlarr/releases>                   |
| sabnzbd (image)              | media                | `ghcr.io/home-operations/sabnzbd`                                                                                                | <https://github.com/sabnzbd/sabnzbd/releases>                     |
| recyclarr (image)            | media                | `ghcr.io/recyclarr/recyclarr`                                                                                                    | <https://github.com/recyclarr/recyclarr/releases>                 |
| bazarr (image)               | media                | `ghcr.io/home-operations/bazarr`                                                                                                 | <https://github.com/morpheus65535/bazarr/releases>                |
| tautulli (image)             | media                | `ghcr.io/home-operations/tautulli`                                                                                               | <https://github.com/Tautulli/Tautulli/releases>                   |
| seerr (image)                | media                | `ghcr.io/seerr-team/seerr`                                                                                                       | <https://github.com/seerr-team/seerr/releases>                    |
| maintainerr (image)          | media                | `ghcr.io/maintainerr/maintainerr`                                                                                                | <https://github.com/Maintainerr/Maintainerr/releases>             |
| hook jobs (image)            | media, kube-system   | `docker.io/alpine/k8s` (media configure Jobs, `restart-reset`)                                                                   | <https://github.com/alpine-docker/k8s>                            |
| wait init (image)            | eight apps           | `docker.io/library/busybox` (ai-workspace, assay, hindsight, kener, open-cowork, radar, reactive-resume, local-path-provisioner) | <https://hub.docker.com/_/busybox>                                |
| csi-driver-nfs               | storage              | classic `HelmRepository`, one of two; a `helmrepo` inventory row                                                                 | <https://github.com/kubernetes-csi/csi-driver-nfs/releases>       |
| rustfs                       | rustfs               | classic `HelmRepository` `https://charts.rustfs.com`, one of two; a `helmrepo` inventory row                                     | <https://github.com/rustfs/rustfs/releases>                       |
| rustfs (images)              | rustfs               | `ghcr.io/rustfs/rustfs`, and `docker.io/library/busybox` for the chart's init container                                          | <https://github.com/rustfs/rustfs/releases>                       |
| rustfs provision (image)     | rustfs               | `docker.io/rustfs/rc`                                                                                                            | <https://github.com/rustfs/cli/releases>                          |
| langfuse                     | langfuse             | `ghcr.io/langfuse/langfuse-k8s/charts/langfuse` (the chart lags the app; images pinned apart)                                    | <https://github.com/langfuse/langfuse-k8s/releases>               |
| langfuse (images)            | langfuse             | `ghcr.io/langfuse/langfuse` and `ghcr.io/langfuse/langfuse-worker` (one version, by digest)                                      | <https://github.com/langfuse/langfuse/releases>                   |
| clickhouse (image)           | langfuse             | `docker.io/clickhouse/clickhouse-server` (plain StatefulSet, pinned by digest; 26.3 or later)                                    | <https://github.com/ClickHouse/ClickHouse/releases>               |
| arc-controller               | actions-runner       | `ghcr.io/actions/actions-runner-controller-charts/gha-runner-scale-set-controller`                                               | <https://github.com/actions/actions-runner-controller/releases>   |
| home-cluster-runners         | actions-runner       | `ghcr.io/actions/actions-runner-controller-charts/gha-runner-scale-set` (one version)                                            | <https://github.com/actions/actions-runner-controller/releases>   |
| runner (image)               | actions-runner       | `ghcr.io/actions/actions-runner` (by digest, in the scale set `template`)                                                        | <https://github.com/actions/runner/releases>                      |
| docs (image)                 | docs                 | `ghcr.io/jrmatherly/home-cluster/docs` (`:latest`, Renovate pins it)                                                             | this repo's Docs Image workflow                                   |
| redis (component image)      | per consumer         | `docker.io/library/redis`                                                                                                        | <https://github.com/redis/redis/releases>                         |
| postgres (ImageCatalog)      | per consumer         | `ghcr.io/cloudnative-pg/postgresql`                                                                                              | <https://github.com/cloudnative-pg/postgres-containers/releases>  |
| echo                         | default              | `ghcr.io/home-operations/charts/echo`                                                                                            | <https://github.com/home-operations/echo/releases>                |
| external-secrets             | external-secrets     | `ghcr.io/external-secrets/charts/external-secrets` (a bootstrap chart)                                                           | <https://github.com/external-secrets/external-secrets/releases>   |
| onepassword-connect          | external-secrets     | `ghcr.io/1password/connect` (a bootstrap chart)                                                                                  | <https://github.com/1Password/connect-helm-charts/releases>       |
| itsaplan                     | itsaplan             | `ghcr.io/jrmatherly/charts/itsaplan` (own chart; api, web and worker images share its version, by digest)                        | <https://github.com/jrmatherly/itsaplan/releases>                 |
| career-ops, publish (images) | career-ops           | `ghcr.io/jrmatherly/career-ops-server` and `-publish` (`latest` by digest; `quay.io/curl/curl` in the scan job)                  | <https://github.com/jrmatherly/career-ops>                        |
| assay (images)               | assay                | `ghcr.io/jrmatherly/assay-web`, `-migrate` and `-docs` (one version, each by digest)                                             | <https://github.com/jrmatherly/assay/releases>                    |
| trommel (images)             | trommel              | `ghcr.io/jrmatherly/trommel-api` and `-mcp` (one version, each by digest)                                                        | <https://github.com/jrmatherly/trommel/releases>                  |
| cliproxyapi (image)          | llms                 | `eceasy/cli-proxy-api` (by digest)                                                                                               | <https://github.com/router-for-me/CLIProxyAPI/releases>           |
| oh-my-cpa (image)            | llms                 | `ghcr.io/jrmatherly/oh-my-cpa` (Jason's fork)                                                                                    | <https://github.com/jrmatherly/oh-my-cpa/releases>                |
| etcd-snapshot (image)        | kube-system          | `ghcr.io/siderolabs/talosctl` (tracks `talosVersion`, moves with a Talos upgrade)                                                | <https://github.com/siderolabs/talos/releases>                    |
| prometheus-operator-crds     | bootstrap only       | `ghcr.io/prometheus-community/charts/prometheus-operator-crds`                                                                   | <https://github.com/prometheus-community/helm-charts/releases>    |
| toolhive-operator(-crds)     | toolhive-system      | `ghcr.io/stacklok/toolhive/toolhive-operator` and `-crds` (the chart sets the vMCP image)                                        | <https://github.com/stacklok/toolhive/releases>                   |
| toolhive-registry            | toolhive-registry    | `ghcr.io/stacklok/toolhive-registry-server` (chart)                                                                              | <https://github.com/stacklok/toolhive-registry-server/releases>   |
| ms365 (image)                | mcp                  | `ghcr.io/softeria/ms-365-mcp-server` (by digest)                                                                                 | <https://github.com/softeria/ms-365-mcp-server/releases>          |
| agent-sandbox                | agent-sandbox-system | `kubernetes-sigs/agent-sandbox` Git tag and the `agent-sandbox-controller` image (one version)                                   | <https://github.com/kubernetes-sigs/agent-sandbox/releases>       |
| open-cowork (images)         | open-cowork          | `ghcr.io/jrmatherly/open-cowork` and `-workspace` (Jason's own releases, by digest)                                              | <https://github.com/jrmatherly/open-cowork/releases>              |
| opencode (image)             | open-cowork          | `ghcr.io/anomalyco/opencode` (`OCW_AUTOMATION_IMAGE`; a bump needs Dependency Dashboard approval)                                | <https://github.com/anomalyco/opencode/releases>                  |
| firecrawl-mcp (image)        | mcp                  | `ghcr.io/firecrawl/firecrawl-mcp-server` (by digest; the check after an upgrade is in `.claude/rules/apps/toolhive.md`)          | <https://github.com/firecrawl/firecrawl-mcp-server/releases>      |
| toolhive-registry (image)    | toolhive-registry    | `ghcr.io/stacklok/thv-registry-api`                                                                                              | <https://github.com/stacklok/toolhive-registry-server/releases>   |
| rabbitmq (image)             | firecrawl            | `docker.io/library/rabbitmq` (Renovate holds it below 4)                                                                         | <https://github.com/rabbitmq/rabbitmq-server/releases>            |
| backup jobs (image)          | per consumer         | `docker.io/library/python`                                                                                                       | <https://hub.docker.com/_/python>                                 |

The charts under `charts-mirror` are copies of the upstream chart, so the upstream project's notes apply.

## Apps that move together

- **flux-operator and flux-instance** share a version. Update both in one commit.
- **toolhive-operator and toolhive-operator-crds** share a version, and the operator chart's `vmcpImage`
  default deploys vMCP at that version too. Move both tags in one commit, and only after open-cowork's
  `toolhive-smoke` workflow passed with `toolhive_version` set to the new version (`toolhive.md`). Read the
  release's security advisories (`gh api repos/stacklok/toolhive/security-advisories`): the release notes
  list PR titles only.
- **assay web, migrate and docs** share a version: move all three in one commit, docs never after web
  (`.claude/rules/apps/assay.md`). **trommel api and mcp** likewise move together (`.claude/rules/apps/trommel.md`).
  Both are Jason's own releases, announced by their repo sessions with digests; verify each digest with `crane`.
- **cloudflare-tunnel** has two pins: the `app-template` chart and the `cloudflared` image. They are independent.
  Update them in separate commits so a failure points at one of them. Tier 1: patch, for the `cloudflared`
  image.
- **langfuse web and worker** share a version and a schema, which the web pod migrates on start. Update both
  images in one commit; the chart is independent and pins neither. Its HelmRelease carries
  `home-cluster.io/remediation: manual`, because an older image should refuse a ClickHouse migration it does
  not ship (4.102.0 added 0063, which 4.101 lacks; read in source, not run). Tier 1: never, for these two
  images, because `auto-merge.sh` takes no backup and reverts on a failed check. Before the merge, back up
  Postgres (`kubectl cnpg backup langfuse-db -n langfuse --method plugin --plugin-name
  barman-cloud.cloudnative-pg.io`) and ClickHouse (below), and never roll back with `flux`. The ai-kb HelmRelease names the chart's web
  Service (`langfuse-web`) in `LANGFUSE_HOST`, and the HelmRelease's `postRenderers` patches find the
  `langfuse-web` and `langfuse-worker` Deployments by name (the web startup probe, and
  `enableServiceLinks: false` on both, without which the kubelet's `REDIS_PORT=tcp://...` stops Langfuse
  starting), so check those names on a chart bump. A first install waits for Ready, so a fix pushed while it
  hangs waits out the 15-minute timeout unless the Deployments are patched by hand with the same change.
  On a chart bump, also check that the top-level `langfuse.additionalEnv` still reaches both web and worker,
  because `LANGFUSE_LLM_CONNECTION_WHITELISTED_HOST` must be on the worker for evaluators to reach LocalAI.
  The ClickHouse image in `clickhouse.yaml.j2` moves on its own, last. Langfuse states only a floor
  (26.3 LTS is the oldest line its CI runs at 4.75.0, up from `>= 25.12` at 4.72.0); its compose files pin 26.3 and its untagged build
  test runs `latest`, so a line Langfuse's CI exercises is admitted (26.10 on 2026-10-30, as 26.9 before
  it). Read every "Backward Incompatible Change" entry in ClickHouse's CHANGELOG.md for the lines crossed
  against the `config.d` file (the logger, the `query_log` TTL and the removed system log tables) and the
  `users.d` entrypoint, and measure in Docker that the pinned line reopens a volume the new line has
  written and merged, because the volume has no other copy. Before the merge, take a backup to the bucket
  Langfuse already owns: `BACKUP DATABASE default TO S3('http://rustfs-svc.rustfs.svc.cluster.local:9000/langfuse-events/clickhouse-backup/<date>', '<key>', '<secret>') SETTINGS compression_method='zstd'`
  through `clickhouse-client` on `clickhouse-0`, with the pair read from `rustfs-provision-secret` into
  shell variables (3.6 MiB and one second on 2026-10-30; `system.backups` shows `BACKUP_CREATED`), and
  `RESTORE DATABASE default FROM S3(...)` is the rollback when a `git revert` cannot reopen the volume.
  Langfuse caches the ClickHouse version at start, so `kubectl -n langfuse rollout restart deploy/langfuse-web
  deploy/langfuse-worker` after the StatefulSet rolls, and check the "Resolved ClickHouse compatibility"
  log line on both. Wait a minute after `clickhouse-0` is Ready first: the `clickhouse` Service is
  headless, and a web pod restarted right after the roll dialed the old pod address, exited once, and on
  its next start logged "Failed to detect ClickHouse version" and ran without the compatibility settings
  until a further restart (measured 2026-10-30). After a line change, list `system.tables` and add a
  `<remove>` for any new log table that grows. 26.11 makes `toStartOfInterval` return its argument's
  type (ClickHouse PR 122129), which re-types the partition key of `observations_batch_staging`
  (a 48-hour staging buffer; empty in `events_only` write mode, Langfuse 4.86's default): 26.11 detached
  every 26.10 part of it, and a return to 26.10 detached every part 26.11 wrote (measured in Docker,
  2026-11-24; ClickHouse issue 130265, open, no fix). The way through is `<compatibility>26.10</compatibility>`
  in the `users.d` default profile, landed first while still on 26.10, then the image bump alone: 0 parts
  detached both ways and Langfuse's reads matched 26.10 (measured). The narrower
  `to_start_of_interval_preserves_argument_type=0` also works, but 26.10 refuses to start with it
  (`UNKNOWN_SETTING`), so a rollback would have to remove the file with the image. Check
  `system.detached_parts` is empty after the roll. Hold 26.11 until Langfuse's CI runs it; Jason deferred it on 2026-12-05 (PR #193), and a Renovate rule holds the image below 26.11.

## Order when several are pending

1. flux-operator with flux-instance, so the tool doing the deploying is current first.
2. cert-manager.
3. The network apps: envoy-gateway, cloudflare-dns with unifi-dns (same chart), k8s-gateway, cloudflare-tunnel.
4. Everything else in kube-system except cilium.
5. cilium last, on its own, when nothing else is in flight.

## App-specific cautions

- **cilium** is the cluster network. A failed upgrade can cut every node off. Cross one minor version at a time
  and read the upgrade guide for the target minor at <https://docs.cilium.io/en/stable/operations/upgrade/>. This
  cluster uses kube-proxy replacement, L2 announcements and BGP, so check the notes for those three features. The
  inventory shows only the newest tag. When that is more than one minor ahead, pick the newest patch of the next
  minor from `gh release list -R cilium/cilium` and update to that first. Chart 1.20.4 stopped rendering
  `envoy-xds-mode: ads` into `cilium-config`, so the agent runs Envoy in `split` mode from then on (upstream
  removed the ADS default because it saturated agent CPU under identity churn, cilium/cilium#48548). Envoy is
  embedded here (`envoy.enabled: false`) with no L7 policy, so nothing depends on the mode; do not pin
  `envoy.xdsMode: ads` back. The live `cilium-config` kept the key after the 1.20.4 upgrade anyway, because
  the bootstrap's `helm` field manager owned it and helm-controller's server-side apply cannot prune a field
  another manager owns (measured 2026-10-24: `kubectl diff --server-side --field-manager=helm-controller`
  showed nothing, `--field-manager=helm` showed the removal). Every chart from `just bootstrap apps`
  (cilium, coredns, spegel, cert-manager, flux-operator, flux-instance, external-secrets,
  onepassword-connect) carries that manager, so after any
  of them drops a key run `scripts/bootstrap-drift.sh` (read-only dry diff) and, when it lists stale
  fields, `scripts/bootstrap-drift.sh --apply`, then restart the workload that reads the ConfigMap
  (`kubectl -n kube-system rollout restart ds/cilium`; Cilium reads its config at start). The agents log
  the mode as `--envoy-xds-mode='split'`.
- **coredns** overrides the image repository to `mirror.gcr.io/coredns/coredns` and sets no tag, so the chart's
  `appVersion` decides the image. Confirm that tag exists on the mirror before updating the chart.
- **envoy-gateway** ships the Gateway API and Envoy CRDs. Follow the CRD section of `breaking-changes.md`. It
  also pulls its images through a mirror, set in two places: `global.imageRegistry` in its `helmrelease.yaml.j2`
  and `imageRepository` in `envoy.yaml.j2`. When the chart moves or renames an image, both need checking.
- **cloudflare-dns** ships the `DNSEndpoint` CRD, which the cloudflare-tunnel app uses.
- **k8s-gateway** moved to a `servers[]` layout in chart 4.0.0: the zone, port, Service port and every
  CoreDNS plugin are listed per server, and `domain`, `ttl`, `watchedResources`, `service.type` and
  `service.port` do nothing. The chart defaults to `example.com`, root, `dnsPolicy: Default` and a
  readiness probe that fails on one miss, so the HelmRelease pins `securityContext.runAsUser: 1000`,
  `deployment.dnsPolicy: ClusterFirst` and the old probe thresholds. The Corefile is the ConfigMap
  `k8s-gateway` in `network`; compare it before and after any chart bump. From image 1.9.2 (chart 4.0.1)
  it also reads `external-dns.kubernetes.io/hostname` on Services, so it answers `external.` and
  `internal.<domain>` with the Envoy gateway addresses (both were empty before, measured 2026-10-15).
- **spegel** dropped the host port in chart 0.8.0: `service.registry.hostPort` is gone, containerd's mirror
  points only at the registry NodePort (30020 since 0.8.0, 30021 before) with `trafficDistribution:
  PreferSameNode`, and the registry refuses containerd older than 2.2 at startup and, on 2.4 or later,
  `discard_unpacked_layers = true` (`talos/all/50-files.yaml` sets it false). The chart has no values
  schema, so a removed key renders without error and does nothing; diff the defaults.
- **unifi-dns** is a second ExternalDNS, with a webhook sidecar that writes local DNS records to the UniFi
  console for routes on the internal gateway. It has two pins: the `external-dns` chart, shared with
  cloudflare-dns, and the webhook image. The webhook's README lists the minimum ExternalDNS and UniFi Network
  versions: check both before updating either pin. A broken update leaves the existing records in place, so
  names keep resolving, but new routes get no record. It cannot be dry-run: ExternalDNS leaves `--dry-run` to
  each provider, and the webhook provider ignores it. Before a chart update, run the old and the new ExternalDNS
  image once each with this app's sources and `--provider=inmemory --inmemory-zone=<domain> --dry-run --once`,
  and compare the `CREATE` lines. The same record set from both means the update changes nothing on the console.
  cloudflare-dns can use a real `--dry-run --once`, which the Cloudflare provider honors. Tier 1: patch, for
  the webhook image.
- **nvidia-device-plugin** renders only when a node lists the `nvidia` kernel module. The driver itself comes
  from the Talos extension, not from this chart.
- **local-path-provisioner** backs every PersistentVolume in the cluster. A volume is a directory under
  `/var/mnt/local-path` on one node (the Talos user volume in `talos/all/72-volumes.yaml`), so a pod using it is
  pinned to that node and the volume has no size limit. Before updating, read the notes for a change to the path
  layout or the helper pod: either could orphan existing volumes.
- **cloudnative-pg** is the Postgres operator, and its chart ships the CNPG CRDs. An operator update restarts the
  pods of every Postgres cluster it manages, one cluster at a time with a switchover, so update it when a short
  database interruption is acceptable. Read the upgrade notes for the target version first.
- **plugin-barman-cloud** takes the Postgres backups and archives WAL. It must run in the operator's namespace,
  and it talks to the operator over mutual TLS with certificates from cert-manager. It needs operator 1.30 or
  newer, and its notes name any higher minimum: check that before updating either one. The chart also sets the
  sidecar image that runs in every backed-up Postgres pod, so a new plugin version rolls every backed-up
  Cluster at once (cloudnative-pg/plugin-barman-cloud#1151), and the one-instance `ai-kb-db` goes down while
  it restarts. Put it in one pull request with a Postgres catalog image change when both are pending, so the
  clusters roll once.
- **kube-prometheus-stack** ships the Prometheus Operator CRDs and replaces them on every install and upgrade,
  so it, not the bootstrap `prometheus-operator-crds` pin, decides the CRD version on a running cluster. Follow
  the CRD section of `breaking-changes.md`, and read the chart's upgrade notes for each major version crossed:
  <https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack#upgrading-chart>.
  Grafana, kube-state-metrics and node-exporter are subcharts and move with it. Freelens draws its charts from
  the `prometheus-operated` Service, so check them after an update. Grafana's bundled datasource plugins live on
  the volume (`shadowBundledPlugins`) and update themselves at start (`preinstall_auto_update`) and every ten
  minutes (`pluginsAutoUpdate`); never list them in `preinstall`, which kills them on the distroless image.
  The GitHub dashboard in `app/dashboards/github.json` is the "GitHub Default" dashboard the
  `grafana-github-datasource` plugin bundles (`/public/plugins/grafana-github-datasource/dashboards/dashboard.json`
  on the running Grafana), with six edits: `__inputs`, `__requires` and `id` removed, `uid` set to
  `github-default`, the `${DS_GITHUB}` input replaced by the dashboard's own `${datasource}` variable, the
  `organization` and `repository` defaults set to `jrmatherly` and `home-cluster`, the Packages panel's
  `packageType` set to `DOCKER`, because the GitHub App's account publishes container images and the API rejects
  `NPM` for it, and an "Actions and Dependabot" row (a `workflow` variable, a Workflow runs table and two
  Dependabot alert panels) appended by `private/grafana-dashboards/add-actions-row.py`. The row's queries name the
  workflow as `options.workflow`, the key the plugin's backend reads; `options.workflowID`, which its frontend
  types name, makes it ask GitHub for an empty workflow and report "workflow not found". Code scanning panels are
  left out because the App's repositories have no code scanning analyses and that query errors instead of
  returning an empty frame. Refresh it from the installed plugin when a plugin release changes that file,
  reapplying those edits. The Sentry dashboard in `app/dashboards/sentry.json` is hand-written, because the Sentry plugin bundles
  none; its query shapes follow `src/types.ts` of `grafana/sentry-datasource` at the installed version.
- **postgres (ImageCatalog)** stays on 18: Postgres 19 needs CloudNativePG 1.31, a major-version upgrade per cluster
  and a ParadeDB build for ai-kb-db, and a Renovate rule holds the image below 19. Report a 19.x as held, never as an update.
- **fluent-bit (image)** 5.2.2 made stream inputs close a connection idle for `net.io_timeout` (default `600s`).
  Each Talos node keeps one connection open to the `tcp` inputs (5170, 5171) and can stay quiet longer than that, so
  both inputs pin `net.io_timeout: 0s`. Keep it on any new stream input, and check the log for timeout closes after
  an update.
- **influxdb** stays on 2.x: InfluxDB 3 is a different database with no Flux, and a Renovate rule holds the image
  below 3. The admin password and token are read on the first start only, so changing them in `cluster.toml`
  later changes nothing in the database. The Proxmox hosts write to it over the internal gateway.
- **pocket-id** is the identity provider, so a broken update locks every login that goes through it. Use the plain
  tag: from v3 it is the distroless image (user 65532), and v3 publishes no `-distroless` tags. A major
  upgrade runs `github.com/pocket-id/upgrade` on the first start (upgrade guide:
  <https://pocket-id.org/docs/setup/upgrade-to-v3>), and open-cowork's Pocket ID API client must follow
  any API path change (v3 moved admin endpoints under `/api/admin/`). It migrates its database on start, and
  no rollback undoes that by itself: any downgrade means restoring `pocket-id-db` from its backup. Up to
  3.0.0 an older v3 started with `ALLOW_DOWNGRADE=true`, but 3.1.0 raises a feature floor that 3.0.0
  refuses (`FEATURE_LEVEL_BELOW_FLOOR`, measured in Docker 2026-12-13). Read the notes for a migration before updating, and take an
  on-demand backup first (`kubectl cnpg backup pocket-id-db -n security --method plugin --plugin-name
  barman-cloud.cloudnative-pg.io`, then `kubectl -n security get backup`). Its
  HelmRelease carries `home-cluster.io/remediation: manual`, so Flux never rolls a failed upgrade back, image-pull
  failures included: read the pod log, then fix forward or restore, and never roll back with `flux`. Its hostname
  must never change, because passkeys are bound to it. Recovery after losing every passkey is
  `kubectl -n security exec deploy/pocket-id -- /app/pocket-id one-time-access-token <user>`. Since v2.19
  an outbound SSRF policy blocks private targets for SCIM, backchannel logout, federated JWKS and LDAP
  pictures unless `OUTBOUND_ALLOWED_HOSTS_<PURPOSE>` allows them (`outbound/clients.go`); those are set per
  client in the UI, so a client pointing one of them at a LAN or in-cluster address needs the matching env var.
  The image's `env_config.go` lists every env var it reads; diff it between tags.
- **radar** releases about once a week, and its chart and image share a version. It runs with its own OIDC login,
  so its ServiceAccount can read every Secret and impersonate any user: read the notes for changes to `auth`, to
  the chart's ClusterRole, and to the timeline's database migrations before updating. It does not start without
  its database (`radar-db`) and does not recover by itself after losing it, so if the UI serves errors after an
  update, check the database first and then restart the Deployment. Upstream tests Postgres 17 and this repo
  runs 18.
- **matherlynet** is the public site, built and released from `~/dev/matherlynet`. There are no GitHub releases:
  the chart's `appVersion` is the site commit it was built from, and the chart carries the web image digest, so a
  chart bump moves the image too. The expected rendered diff is two lines, the `web_image` digest and
  `SENTRY_RELEASE`; anything more is a chart change to read. Its database (`matherlynet-db`) is outside the chart.
- **localai** renders only on a cluster with an NVIDIA node, and holds the whole GPU. Its main image and backend
  image move together (Renovate group "LocalAI"); the backend tag must keep the `-gpu-nvidia-cuda-12-llama-cpp`
  suffix, because the GPU is a GTX 1080 (Pascal). The model images are hand-bumped: edit the pins in
  `images/<model>/Dockerfile` and merge that pull request, because the Model Images workflow builds the new tag
  only on `main` and prints its digest in the run summary. A second pull request then updates the image volume
  reference and `parameters.model` in the `localai-models` ConfigMap. The `ai` namespace enforces the `restricted` pod security level, so a test pod there needs a full
  security context. After an update, `/readyz` answers 200 only once the models are preloaded. The embedding
  model (`images/nomic-embed-text-v1.5`) produces the 768-dimension vectors AI KB stores, so a replacement
  must keep that dimension or every knowledge base is re-embedded. Tier 1: never, for both images, and
  `auto-merge.sh` never merges them either.
- **ai-kb** is Jason's own product (`jrmatherly/ai-kb`): the chart and its four images are released together
  under one CalVer tag, so bump the `OCIRepository` tag and the four digests in one change (a Renovate rule groups
  the five as "AI KB"; the digest to pin is the image index digest, not the linux/amd64 child, which is what
  `crane digest --platform` returns), and read the
  release's chart notes, because the HelmRelease passes `OIDC_AUTH_*`, `BUILTIN_MODELS_CONFIG`,
  `SSRF_WHITELIST_EXTRA`, `DISABLE_REGISTRATION`, `AIKB_IM_PLATFORMS`, `AIKB_AUDIT_RETENTION_DAYS`,
  `STORAGE_ALLOW_LIST`, `AIKB_GITHUB_LINK_ENABLED`, `AIKB_BOOTSTRAP_SYSTEM_ADMIN_EMAIL`, `OIDC_AUTH_EXTENSION_RETURN_URLS`,
  `LOCALAI_API_KEY`, the `LANGFUSE_*` tracing settings and the `S3_*` storage settings through
  `app.extraEnv`, sets `app.env.STORAGE_TYPE`, `app.docsUrl` and `neo4j.enabled`, mounts the `ai-kb-models`
  ConfigMap through `app.extraVolumes` and `app.extraVolumeMounts`, and sets `externalDatabase.host` and
  `externalRedis.addr`, which the chart requires (checked at 0.5.4) when its own Postgres and Redis are off; check
  each key against the new chart's `values.yaml`. Both NetworkPolicies select the chart's pods by
  `app.kubernetes.io/component` (`app`, `docreader`, and `graph` for Neo4j), so check those labels too. Its database runs one CNPG instance (the community pg_search refuses to start
  on a standby) and loads `pg_search` from `paradedb/paradedb-extension`, whose Postgres major and Debian
  release must match the catalog image in `components/postgres`; Renovate offers it through a
  `customManagers` rule, and Docker versioning keeps it on `-18-trixie` tags. The app's migrations run
  `ALTER EXTENSION pg_search UPDATE`, so the extensions must stay owned by the `app` role (the Cluster's
  initdb SQL does that on a fresh install). After an update, the app log's migration block must end with
  `Database migrated from version N to M`, not `Continuing with application startup`. A bump of the
  `paradedb-extension` image alone restarts the one Postgres pod (CNPG does that for any extension image
  change; 11 seconds down on 2026-10-24 but about 3.5 minutes on 2026-12-10, when the 180 s smart
  shutdown waited on open connections, so plan for minutes; AI KB reconnects on its own), and the app's migrations only target the pg_search versions they pin (0.25.11 at
  v2026.10.23), so when the new image is past that, run the catalog step by hand:
  `kubectl -n ai-kb exec ai-kb-db-1 -c postgres -- psql -U postgres -d app -c "ALTER EXTENSION pg_search UPDATE TO '<version>'"`
  as `postgres`, not `SET ROLE app`: the extension's owner is `app` but its 553 functions are owned by
  `postgres`, so the 0.26.8 to 0.27.0 script's `DROP FUNCTION vector_info` failed as `app` and rolled back
  (measured 2026-11-26; the update left the owner `app`). Peer auth refuses `-U app` on the socket. Then check `SELECT extversion FROM pg_extension WHERE extname='pg_search'`
  equals `SELECT * FROM paradedb.version_info()`. ParadeDB's upgrade page calls the step required even when
  the `pg_search--<old>--<new>.sql` script is empty. An extension build can need a newer Postgres minor than
  the catalog runs: pg_search 0.26.8 refuses to load on 18.6 (`undefined symbol: heap_datum_check`, measured
  2026-11-21), and `ai-kb-db` preloads it, so the one instance would not start. Ship the catalog image
  first, and the extension in its own push once every cluster runs the new minor (0.26.8 went out that way
  on 2026-11-21, after 18.7). Roll back in the reverse order.
- **rustfs** released 1.0.0 to 1.0.3 in a month, and its chart and image share a version. The chart's `main`
  runs ahead of the published tarball, so read `values.yaml` from the tarball of the new version, not from Git.
  It runs standalone on one `local-path` volume, which an upgrade keeps (the chart marks the claim
  `helm.sh/resource-policy: keep`). Check the notes for scanner and single-disk memory changes
  (rustfs/rustfs#8121, #8015), which is why `scanner.cycle_secs` is set. `rc` is pre-1.0; after bumping it, run
  the provisioning Job's script against the new image, because it depends on `bucket create --ignore-existing`
  and `admin service-account info`, `create` and `update`, and check its log for a secret key: `rc` prints
  one on success, so the script sends that output to `/dev/null`. The `volume-backup` and `etcd-snapshot` jobs
  also depend on `object copy`, `object find --older --json`, `object remove --force` and `mirror`, so run those
  too. `rc` is left out of Renovate's digest automerge, and
  `auto-merge.sh` never merges it either (it has no entry in `auto-checks.yaml`); the chart itself is mergeable.
- **pegaprox** releases about once a week and holds the Proxmox credentials. Read each release's list of
  behaviour changes before bumping. Two critical authorization advisories were fixed in 1.1.1, so never go below
  1.2.0. GitHub tags carry a `v` and image tags do not. Never automerge its updates. Tier 1: never, and
  `auto-merge.sh` refuses it by this marker even with a `safe` verdict. The Grafana dashboard in
  `app/dashboards/pegaprox-overview.json` is upstream's `misc/grafana/` JSON with only `refresh` changed from 10s to 1m to match the scrape interval, so refresh it
  when a release changes that file. Since 1.4.0 plugins live under `/app/config/plugins` on the config volume:
  the image sets `PEGAPROX_PLUGINS_DIR` and `PEGAPROX_PLUGINS_SEED`, and the app runs `sync_plugins.py` on
  every start, which copies the bundled plugins in and refreshes their files while keeping each plugin's
  `config.json`. The seed init container and the second volume were dropped on 2026-10-24 for that reason
  (the sync would have copied the stale 1.3.0 files from the old volume over the new code); do not bring
  them back. The 2026-10-24 scrape 401 was data loss: leaving one volume renamed app-template's claim
  `pegaprox-config` to `pegaprox`, so Helm deleted the old claim and local-path deleted the database (restored
  2026-10-31 from `private/backups/`), so never add or remove a persistence entry here without a backup and a
  claim-name check. OIDC refuses 100.64.0.0/10 unless "Allow private IPs" is on, which the setup guide already sets.
  The `volume-backup` CronJob pins the same image and calls `pegaprox.core.dbcrypto.connect`, so bump both files
  together and confirm that function still exists.
- **network-optimizer** The `volume-backup` CronJob runs the same image and needs `sqlite3` and GNU `tar` in it, so
  bump both files together and confirm they are still there. It ran pre-release tags until 2026-10-10, while the stable release's Performance Tweaks page
  refused the UDM-SE's UniFi OS; 2.9.2 carries the same cap as the last preview, so it is on the stable tag. That page caps the gateway firmware at `MaxSupportedFirmware` in
  `src/NetworkOptimizer.Web/Services/PerfTweaksDeploymentService.cs` and shows the firmware red above it, so after
  a UniFi OS update on the gateway, compare the version on that page with the constant in the pinned tag. If a
  preview pin is ever needed again (`v<semver>-preview<n>`, about daily): the inventory reads `-preview<n>` as a
  variant and then shows neither the next preview nor the stable release, so list them with
  `gh release list -R Ozark-Connect/NetworkOptimizer`; the `.renovaterc.json5` rule offers the stable release once
  it exists. Before a bump, run
  `git diff v<old>..v<new> -- docker/Dockerfile src/NetworkOptimizer.Storage/Migrations/` in a clone. The init
  container copies the image's `ping` and `traceroute.db`, and the migrations run at startup on the only copy of
  the SQLite database, so anything other than CreateTable, AddColumn and CreateIndex means Flux's rollback needs
  a backup first.
- **searxng (image)** tags are `<year>.<month>.<day>-<commit>`, with no releases, and up to four builds can
  share a day (four on 2026-10-17, only one of them `latest`). The `.renovaterc.json5` rule for
  `ghcr.io/searxng/searxng` reads the date as the version with regex versioning, because docker versioning
  takes the commit as a variant and never offers a newer day. Same-day builds compare equal under that rule, so
  check that the offered digest is the one `latest` carried that day. Read the commits since the pin for
  `searx/settings.yml` changes, because the ConfigMap merges over upstream's defaults (engines included). After
  the deploy, from the ai-kb app pod,
  `curl -s 'http://searxng.ai-kb.svc.cluster.local:8080/search?q=test&format=json'` returns `results`; some
  engines under `unresponsive_engines` is normal from one home address. Renovate picked the earlier of two
  same-day builds on 2026-10-24; `crane digest ghcr.io/searxng/searxng:latest`
  names the right one, and the PR is closed in favour of a hand commit when they differ.
- **firecrawl (images)** move in one grouped PR that is never automerged. The API image
  (`ghcr.io/firecrawl/firecrawl`) is tagged several times a day, so one PR spans about a hundred releases:
  read the diff of `docker-compose.yaml` between the two tags for a new required variable or service, not
  each release. The Playwright and queue Postgres images publish `latest` only, so their digest is a new
  build. The Playwright command is overridden to `node dist/api.js`; check `package.json`'s `start` script
  still names that file. The API probes use `/health/readiness`: 2.11.900 removed the `/v0/health/*`
  aliases (a 404 failed the startup probe and Flux rolled back, 2026-12-04), so check `apps/api/src/index.ts`
  and `routes/v0.ts` for health-route changes. The Postgres image runs `nuq.sql` at initdb only, and the pod's `emptyDir` is new on
  every restart, so a schema change needs nothing by hand. Post-deploy: the scrape below returns
  `"success":true`.
- **hindsight (image)** is never automerged: its migrations only go forward, so an older image must not start on
  a database a newer one has opened. Before the merge, run the dump by hand
  (`kubectl -n hindsight create job --from=cronjob/hindsight-db-dump hindsight-db-dump-manual`) and read the release
  notes for a changed default embedding model, which would need every memory re-embedded. A failed upgrade does not
  roll back; the fix is forward or a restore of that dump. The nightly job deletes it after 60 hours, so copy it out
  of `volumes/hindsight/` if the release needs a longer trial.
- **reactive-resume (image)** v6.0.5 and later refuse to start in production when `AUTH_SECRET` is under 32
  characters or either secret still starts with `change-me-to-a-secure-` (`packages/env/src/server.ts`), so
  `auth_secret` is a `LongSecret` in the validator since 2026-10-24. Upstream asks for a database backup
  before each upgrade; the daily one runs at 04:00, and `kubectl -n reactive-resume get backup` shows it.
  Startup runs the migrations before the app listens; the log says "Database migrations completed".
- **actual-budget (image)** tags are `<yy>.<m>.<n>` with no `v`. `-alpine` is a variant, and `edge` and `latest`
  are moving tags. Renovate's docker versioning reads the plain tag, so it needs no rule.
- **sonarr, radarr, prowlarr (images)** are home-operations builds whose tags carry the upstream build number
  (`4.0.20.3012`) and include builds upstream marks pre-release; the tag cannot show which. Before moving one,
  check `gh release view v<tag> -R Sonarr/Sonarr --json isPrerelease` (or the Radarr or Prowlarr repository).
  A pre-release build can be the same source as the stable one: upstream tags a build, then promotes a later
  build of the same commit, so compare the two before switching images
  (`gh api repos/Sonarr/Sonarr/compare/v<pin>...v<stable> --jq .status`; `identical` means nothing to gain).
  Since 2026-11-04 all three run the develop channel by Jason's choice (Sonarr 5, Radarr 7, Prowlarr 3, all
  pre-release upstream), and the Renovate rule that held Sonarr below 5 is gone. A major move needs the
  Docker probe first: run the four configure hooks, `recyclarr sync` and the prune against the old pins, swap
  the images on the same volumes, rerun them and diff the API state. Sonarr 4 cannot read a database Sonarr
  5 migrated (`no such column: MinSize`, measured), so Sonarr carries `home-cluster.io/remediation: manual`
  and Flux never rolls it back; before a Sonarr bump that migrates, run its `Backup` command
  (`POST /api/v3/command`) and `kubectl cp` the zip from `/config/Backups/manual` to `private/backups/sonarr/`.
  A failed upgrade stays on the new image: fix forward, or go back to the old tag only together with a restore of
  that zip (not rehearsed). No nightly job copies Sonarr's `/config`, so without the zip there is no way back.
  Radarr 6 and Prowlarr 2 started clean on databases their new majors migrated (measured). Sonarr 5 keeps
  quality sizes per profile, which Recyclarr 8.8.0 or later writes. The stable-tagged alternatives cost more:
  `hotio/sonarr` writes to `/etc` and fails on a read-only root, and `linuxserver/sonarr` starts under the
  pod's securityContext with a `/run` emptyDir but calls read-only plus non-root unsupported (both measured in
  Docker). Tier 1: never, and `auto-merge.sh` never merges them either.
- **recyclarr** runs as the v9 server (Deployment, schedule in `settings.yml`, the hook Job's remote CLI). A
  major move needs the Docker probe: sync with the old pin on a volume, start the new server on it, sync, diff
  the arr API state, then rerun the old pin on that volume to prove a rollback (8 to 9 passed on 2026-12-05).
  Read the release notes for CLI args and settings keys, because v9 refused v8's `sync --log` and exited 1.
  Check that the `recyclarr_sync_job_duration_seconds` labels the PrometheusRule uses still exist.
  Tier 1: never (not on Renovate's patch allowlist, and left out of its digest automerge).
- **kener, seerr, maintainerr, browserless and echo** needed nothing beyond the version bump in their merged
  history (PRs 33 to 92). Tier 1: patch.
- **prometheus-operator-crds** is applied once by `just bootstrap apps` and is not a Flux app. Changing its
  version in the template changes nothing on a running cluster, where kube-prometheus-stack replaces the CRDs.
  The pin only decides what a rebuild installs first, so keep it on the chart whose `appVersion` is the operator
  version kube-prometheus-stack ships. Compare the two with `helm show chart <url> --version <version>`. When
  the newest CRD chart is ahead of that operator version, leave the pin and move it with the
  kube-prometheus-stack update that catches up. An update is the edit, the render and
  `just template test-helmfile`. There is nothing to wait for or check on the cluster.
  Renovate tracks the pin through the `# renovate:` comment above it, which must stay on the line directly above
  `version:`.
- **claude-code-action** runs the research job in `.github/workflows/update-apps.yaml`. It is a GitHub Action,
  so it is reviewed by hand from its Renovate PR. A bump of its SHA also moves the Claude Code version that job
  runs, because the action pins that version in `src/entrypoints/run.ts` (measured, 2.1.322 at v1.0.271). Read
  the Claude Code changelog for permission and headless changes before merging it.

## Wait for the release

`just kube reconcile` only makes Flux fetch Git. The Helm upgrade runs afterwards, so wait for it before checking
anything.

For a chart update, wait for the new version and then for readiness:

```sh
kubectl -n <namespace> wait hr/<app> --for=jsonpath='{.status.history[0].chartVersion}'=<new-version> --timeout=10m
kubectl -n <namespace> wait hr/<app> --for=condition=Ready --timeout=10m
```

For an image-only update the chart version does not change, so wait for the rollout instead:

```sh
kubectl -n <namespace> rollout status deploy/<app> --timeout=10m
```

A timeout is a failure. Go to the rollback step.

## Post-deploy checks

Run the common checks for every app, then the app's own check. The subset that `scripts/auto-merge.sh` runs
on its own is `auto-checks.yaml`, an opt-in list drawn from the apps whose checks are `kubectl get`, `wait`, `rollout status`, `logs`,
`flux get` or a `curl` through the internal gateway. An app whose check is a sign-in, an exec, a dig or a UI
step is not in it and is only ever merged by hand, as are the eight bootstrap charts, whose drift check reads
Helm release Secrets, and cloudnative-pg, which restarts every database.

Common:

```sh
flux get hr -n <namespace> <app>          # Ready is True and the revision is the new version
kubectl -n <namespace> get pods           # all Running, no climbing restart count
flux get ks -A | grep -v True             # nothing else went unready
```

Addresses and the domain come from `cluster.toml`. Read them without printing the token:

```sh
uv run --locked --no-dev template/scripts/validate.py cluster.toml 2>/dev/null \
    | jq '{domain: .domain.name, gateways, api: .kubernetes.api.addr}'
```

| App                                   | Check                                                                                                                                                                                                                                                                                                                                              | Healthy result                                                                                           |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| cilium                                | `kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status --brief`                                                                                                                                                                                                                                                               | `OK`                                                                                                     |
| cilium                                | `kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg bgp peers`                                                                                                                                                                                                                                                                    | session `established`                                                                                    |
| cilium                                | `kubectl get nodes`                                                                                                                                                                                                                                                                                                                                | every node `Ready`                                                                                       |
| coredns                               | `kubectl -n network-optimizer exec deploy/network-optimizer -c app -- getent hosts kubernetes.default.svc.cluster.local` (a bare `kubectl run` pod is refused by `default`'s restricted level)                                                                                                                                                     | an address is returned                                                                                   |
| metrics-server                        | `kubectl top nodes`                                                                                                                                                                                                                                                                                                                                | a row per node                                                                                           |
| nvidia-device-plugin                  | `kubectl get nodes -o jsonpath='{.items[*].status.allocatable.nvidia\.com/gpu}'`                                                                                                                                                                                                                                                                   | at least `1`                                                                                             |
| cert-manager                          | `kubectl get certificates -A`                                                                                                                                                                                                                                                                                                                      | every certificate `True`                                                                                 |
| flux-operator, flux-instance          | `flux check`                                                                                                                                                                                                                                                                                                                                       | all checks passed                                                                                        |
| cloudflare-dns                        | `kubectl -n network logs deploy/cloudflare-dns --since=5m`                                                                                                                                                                                                                                                                                         | no errors, records in sync                                                                               |
| unifi-dns                             | `kubectl -n network logs deploy/unifi-dns -c external-dns --since=5m` and `dig +short grafana.<domain>`                                                                                                                                                                                                                                            | no errors, and the internal gateway address                                                              |
| cloudflare-tunnel                     | `curl -s -o /dev/null -w '%{http_code}' https://echo.<domain>/`                                                                                                                                                                                                                                                                                    | `200`                                                                                                    |
| envoy-gateway                         | `kubectl get gateway -A`                                                                                                                                                                                                                                                                                                                           | both gateways programmed, with addresses                                                                 |
| envoy-gateway                         | `nc -z <gateways.internal> 443` and `nc -z <gateways.external> 443`                                                                                                                                                                                                                                                                                | both open                                                                                                |
| k8s-gateway                           | `dig +short echo.<domain> @<gateways.dns>`                                                                                                                                                                                                                                                                                                         | the external gateway address                                                                             |
| local-path-provisioner                | `kubectl get storageclass local-path` and `kubectl get pvc -A`                                                                                                                                                                                                                                                                                     | class exists, every claim `Bound`                                                                        |
| cloudnative-pg                        | `kubectl get clusters.postgresql.cnpg.io -A`                                                                                                                                                                                                                                                                                                       | every cluster in a healthy state                                                                         |
| plugin-barman-cloud                   | `kubectl -n cnpg-system get certificates`                                                                                                                                                                                                                                                                                                          | both certificates `True`                                                                                 |
| kube-prometheus-stack                 | `kubectl -n observability get prometheus,alertmanager` and `curl -s https://grafana.<domain>/api/health`                                                                                                                                                                                                                                           | both `Available`, and `"database": "ok"`                                                                 |
| kube-prometheus-stack                 | `kubectl get --raw '/api/v1/namespaces/observability/services/http:kube-prometheus-stack-prometheus:9090/proxy/api/v1/query?query=up%3D%3D0'` (the image has no shell tools and a NetworkPolicy refuses other pods)                                                                                                                                | an empty `result`                                                                                        |
| influxdb                              | `curl -s https://influxdb.<domain>/health`                                                                                                                                                                                                                                                                                                         | `"status":"pass"`                                                                                        |
| pocket-id                             | `curl -s -o /dev/null -w '%{http_code}' https://auth.<domain>/healthz`, then sign in once                                                                                                                                                                                                                                                          | `204`, and the passkey sign-in works                                                                     |
| radar                                 | `curl -s -o /dev/null -w '%{http_code}' https://radar.<domain>/api/health`, then sign in once                                                                                                                                                                                                                                                      | `200`, and the page shows cluster data                                                                   |
| pegaprox                              | `curl -s https://pegaprox.<domain>/api/health`, then sign in and open a VM console and a node shell                                                                                                                                                                                                                                                | `{"status":"ok",...}`, and both consoles connect                                                         |
| matherlynet                           | `kubectl -n matherlynet rollout status deploy/matherlynet-web-deployment`, then `curl -s https://<domain>/`                                                                                                                                                                                                                                        | rollout complete, and the page has `pageswap`                                                            |
| network-optimizer                     | `kubectl -n network-optimizer exec deploy/network-optimizer -- curl -s localhost:8042/api/health`, then open Performance Tweaks                                                                                                                                                                                                                    | `{"status":"healthy",...}`, and the gateway firmware shows green                                         |
| actual-budget                         | `curl -s https://budget.<domain>/health` and `kubectl -n actual-budget get pods`                                                                                                                                                                                                                                                                   | `{"status":"UP"}`, and the pod Running                                                                   |
| localai                               | `kubectl -n ai exec deploy/localai -- curl -fsS localhost:8080/readyz` (curl is in the image, measured 2026-10-12)                                                                                                                                                                                                                                 | `200` once both models are loaded                                                                        |
| ai-workspace                          | `kubectl -n ai-workspace get pods`, then `curl -s https://ai.<domain>/api/trpc/backend.listCapabilities`                                                                                                                                                                                                                                           | migrate Job Completed, app Running, a JSON body                                                          |
| ai-kb                                 | `kubectl -n ai-kb get pods`, then `curl -s https://ai-kb.<domain>/api/v1/auth/oidc/config` and the app log's migration block                                                                                                                                                                                                                       | every pod Running (eight), `enabled: true`, a migration line                                             |
| rustfs                                | `kubectl -n rustfs get pods,jobs` and `kubectl -n rustfs logs job/rustfs-provision`                                                                                                                                                                                                                                                                | pod Running, Job Completed, a `provisioned` line per consumer                                            |
| langfuse                              | `kubectl -n langfuse get pods` and `kubectl -n rustfs logs job/rustfs-provision`                                                                                                                                                                                                                                                                   | every pod Ready, `provisioned langfuse in langfuse-events`                                               |
| kener                                 | `curl -s https://status.<domain>/healthcheck`                                                                                                                                                                                                                                                                                                      | ok                                                                                                       |
| reactive-resume                       | `curl -s -o /dev/null -w '%{http_code}' https://resume.<domain>/`                                                                                                                                                                                                                                                                                  | `200`                                                                                                    |
| media stack                           | `kubectl -n media get pods,jobs`, then open each UI once                                                                                                                                                                                                                                                                                           | every pod Running, every configure Job Completed                                                         |
| docs                                  | `kubectl -n docs exec deploy/docs -- wget -qO- 127.0.0.1:8080/healthz` (`localhost` is `::1` and nginx listens on IPv4 only)                                                                                                                                                                                                                       | `ok`                                                                                                     |
| echo                                  | `curl -s -o /dev/null -w '%{http_code}' https://echo.<domain>/`                                                                                                                                                                                                                                                                                    | `200`                                                                                                    |
| reloader, spegel                      | the common checks                                                                                                                                                                                                                                                                                                                                  | pods Running                                                                                             |
| victoria-logs                         | `kubectl -n observability rollout status sts/victoria-logs`                                                                                                                                                                                                                                                                                        | rollout complete                                                                                         |
| victoria-logs-collector               | `kubectl -n observability rollout status ds/victoria-logs-collector`                                                                                                                                                                                                                                                                               | rollout complete, a pod on every node                                                                    |
| fluent-bit                            | `kubectl -n observability rollout status deploy/fluent-bit`                                                                                                                                                                                                                                                                                        | rollout complete                                                                                         |
| csi-driver-nfs                        | `kubectl -n storage get pods` and `kubectl -n media get pvc media`                                                                                                                                                                                                                                                                                 | controller and node pods Running, claim `Bound`                                                          |
| searxng                               | the curl from the cautions above, run from the ai-kb app pod                                                                                                                                                                                                                                                                                       | `results` present                                                                                        |
| firecrawl                             | `kubectl -n firecrawl port-forward svc/firecrawl-api 13002:3002`, then `curl -s -m 75 -X POST localhost:13002/v2/scrape -H 'Content-Type: application/json' -d '{"url":"https://example.com","formats":["markdown"]}'` and the same with `"formats":[{"type":"json","prompt":"..."}]` (the gateway route answers 401 without the `apiKeyAuth` key) | `"success":true` with Markdown, and a `json` object                                                      |
| hindsight                             | `kubectl -n hindsight logs deploy/hindsight` and `curl -s -o /dev/null -w '%{http_code}' https://hindsight.<domain>/health`                                                                                                                                                                                                                        | `Database migrations completed successfully`, and `200`                                                  |
| browserless                           | `kubectl -n ai-workspace rollout status deploy/browserless`                                                                                                                                                                                                                                                                                        | rollout complete                                                                                         |
| redis (component image)               | `kubectl get pods -A -l app.kubernetes.io/name=redis`                                                                                                                                                                                                                                                                                              | a `redis-0` Running in every consumer namespace                                                          |
| itsaplan                              | `kubectl -n itsaplan get pods`, then `curl -s -o /dev/null -w '%{http_code}' https://plan.<domain>/`                                                                                                                                                                                                                                               | api, web, worker and every `itsaplan-db` pod Running, and `307` (the app's sign-in redirect)             |
| career-ops, publish                   | `kubectl -n career-ops get deploy`, then `curl -s -o /dev/null -w '%{http_code}' https://career.<domain>/api/healthz`                                                                                                                                                                                                                              | both `1/1`, and `302` (the gateway's Pocket ID redirect)                                                 |
| assay                                 | `kubectl -n assay logs job/assay-migrate`, then `kubectl -n assay exec deploy/assay -- node -e 'fetch("http://localhost:3000/api/health").then(r=>r.text()).then(console.log)'`                                                                                                                                                                    | `No changes detected` unless the release adds a migration, and `healthy` with the tag's commit           |
| trommel                               | `kubectl -n trommel get pods` and `kubectl -n trommel logs deploy/trommel-api --since=20m`                                                                                                                                                                                                                                                         | api, mcp and `redis-0` Ready, and the next keyword sync's searches finish                                |
| cliproxyapi                           | `curl -s -o /dev/null -w '%{http_code}' https://llms.<domain>/healthz`                                                                                                                                                                                                                                                                             | `200`                                                                                                    |
| toolhive-operator                     | `kubectl -n mcp get virtualmcpserver tools -o jsonpath='{.status.phase} {.status.runtime.message}'` and `kubectl -n mcp logs deploy/tools --since=10m`                                                                                                                                                                                             | `Ready All N backends healthy`, and no `ambiguous_params` or dropped-backend warnings                    |
| oh-my-cpa                             | `curl -s -o /dev/null -w '%{http_code}' https://llms-mgmt.<domain>/api/healthz`                                                                                                                                                                                                                                                                    | `200`                                                                                                    |
| open-cowork                           | `kubectl -n open-cowork get pods`, then `curl -s -o /dev/null -w '%{http_code}' https://cowork.<domain>/readyz` (the host gate admits the probe paths on any host)                                                                                                                                                                                 | the app and both `open-cowork-db` pods Running, and `200`                                                |
| open-cowork workspace image           | suspend and resume one workspace in the app, then `kubectl -n workspaces get sandboxes,pods -o wide` (a running workspace keeps its old pod until it is resumed)                                                                                                                                                                                   | that Sandbox Ready, and its pod on the new digest                                                        |
| opencode (automations)                | run one automation from the admin portal, then `kubectl -n automations get jobs`                                                                                                                                                                                                                                                                   | the newest Job `Complete`                                                                                |
| agent-sandbox                         | `kubectl -n agent-sandbox-system rollout status deploy/agent-sandbox-controller` and `kubectl -n workspaces get sandboxes`                                                                                                                                                                                                                         | rollout complete, and every Sandbox Ready or `SandboxSuspended`                                          |
| toolhive-registry                     | `kubectl -n toolhive-registry get pods` and `kubectl -n toolhive-registry logs deploy/toolhive-registry --since=35m` (the API needs a token, and `/health` on 8081 is reachable only by the kubelet)                                                                                                                                               | the app and both `toolhive-registry-db` pods Running, a `Starting sync operation` line, no `Sync failed` |
| external-secrets, onepassword-connect | `kubectl get clustersecretstore onepassword-connect` and `kubectl get externalsecrets -A`                                                                                                                                                                                                                                                          | store `Valid` and `True`, every ExternalSecret `SecretSynced`                                            |
| arc-controller, home-cluster-runners  | `kubectl -n actions-runner get deploy/arc-controller autoscalingrunnerset/home-cluster`                                                                                                                                                                                                                                                            | controller `1/1`, scale set `Running`                                                                    |
| etcd-snapshot                         | `kubectl -n kube-system get jobs` after the next 02:00 UTC run                                                                                                                                                                                                                                                                                     | the newest `etcd-snapshot-*` Job `Complete`                                                              |
| prometheus-operator-crds              | `kubectl get crd prometheuses.monitoring.coreos.com -o jsonpath='{.metadata.annotations}'`                                                                                                                                                                                                                                                         | the operator version kube-prometheus-stack ships (the pin changes nothing on a running cluster)          |
