# Home cluster

A home Kubernetes cluster: Talos Linux nodes as VMs on three Proxmox hosts, Flux reconciling the
`kubernetes/` tree of this repository, and the apps that run there. The repository started from
[onedr0p/cluster-template](https://github.com/onedr0p/cluster-template) and keeps its shape: one
configuration file, `cluster.toml`, is rendered by [makejinja](https://github.com/mirkolenz/makejinja)
into the Talos, Kubernetes, Flux and bootstrap configuration, after
[pydantic](https://docs.pydantic.dev/) has validated and defaulted it.

The documentation lives in [`docs/`](./docs) and is served from the cluster itself. It describes the
hosts, the architecture, the decisions behind it and the runbooks, in placeholders rather than real
addresses, because this repository is public.

<p align="center">
  <img src="docs/public/diagrams/architecture.svg" alt="Architecture: the request path from a browser through Cloudflare, the Envoy gateway and Pocket ID to an app, the GitOps path from the operator's Mac through GitHub and Flux, and the backups to R2" width="100%">
</p>

## What runs here

- **Platform:** Talos Linux, Cilium with BGP to the gateway, Flux, cert-manager, Envoy Gateway,
  external-dns for Cloudflare and for the UniFi console, a Cloudflare tunnel, spegel, reloader,
  External Secrets Operator reading a 1Password vault, and an in-cluster GitHub Actions runner.
- **Storage:** `local-path` volumes pinned to a node, an NFS share from the media host through
  csi-driver-nfs, CloudNativePG for every Postgres with backups to object storage (except Radar's
  seven-day history), a daily etcd snapshot to its own bucket, one Redis per app that needs it,
  and RustFS as an in-cluster S3 store for app files.
- **Identity:** Pocket ID issues passkey logins, and apps without a login sit behind an Envoy
  Gateway security policy that signs users in with it.
- **Observability:** kube-prometheus-stack with Grafana and Alertmanager, InfluxDB for the
  Proxmox and network time series, VictoriaLogs for logs, Hubble.
- **Apps:** a media stack (Sonarr, Radarr, Prowlarr, SABnzbd, Recyclarr, Bazarr, Tautulli, Seerr,
  Maintainerr), Actual Budget, Kener, Network Optimizer, PegaProx, Radar, Reactive Resume, AI
  Workspace (with a browserless pod), AI KB (with SearXNG for web search), Langfuse for AI KB's
  traces, LocalAI on the GPU node (a chat and an embedding model), CLIProxyAPI, Firecrawl,
  Hindsight, It's a Plan, Assay with Trommel, career-ops, Open CoWork with its member workspaces and a
  ToolHive MCP gateway and registry, the public site, and this documentation.

Each app lives under `kubernetes/apps/<namespace>/<app>/`, rendered from its `.j2` source under
`template/config/`. `cluster.sample.toml` documents every setting, and a section in `cluster.toml`
turns the matching namespace on.

## How a change lands

1. Edit the `.j2` source under `template/config/`, never the rendered copy.
2. `just configure` renders everything, runs kubeconform on `kubernetes/` and checks that topf can
   render `talos/`.
3. Commit on a branch, push it, open a pull request and rebase-merge it once its checks pass. Flux
   reconciles `kubernetes/` from `main`, so the merge is the deploy.

Node operations go through `just talos` (`status`, `drain`, `stop-node`, `reboot-node`, `resume`,
`health`, `upgrade-node`, `upgrade-k8s`, `etcd-snapshot`), and `just kube` lists the Postgres
primaries and switches one over before a node is drained.

## Tooling

- [mise](https://mise.jdx.dev/) installs every pinned tool and points `KUBECONFIG` and `TALOSCONFIG`
  at files inside the repository. Run `mise trust` and `mise install` once.
- [lefthook](https://github.com/evilmartians/lefthook) runs the pre-commit checks: oxfmt on
  JSON, YAML, Markdown and TOML, `just --fmt`, `mise fmt`, `mise lock`, zizmor, Ruff, shellcheck,
  markdownlint, a scrub of the documentation pages for private values, a size limit on
  `CLAUDE.md`, and the cluster-guard and restart-reset tests when their files are staged.
- [Renovate](https://www.mend.io/renovate) keeps charts, images, tools and actions current, and
  pins the documentation image to its digest after every build.
- GitHub Actions build the documentation image and the model images for LocalAI, run Flate on
  pull requests that touch `kubernetes/`, and research the open Renovate PRs every Monday, with
  merges behind a repository switch. The template's fixture tests run in the Template workflow
  on every pull request and push to `main`, and locally through a Stop hook.

## Layout

```text
cluster.sample.toml   every setting, documented; cluster.toml is the gitignored real one
template/config/      the .j2 sources for bootstrap/, kubernetes/ and talos/
template/scripts/     the pydantic model of cluster.toml and its tests
kubernetes/           rendered Flux tree, reconciled from main
talos/                rendered Talos machine configuration (topf)
bootstrap/            rendered helmfile for the first install
docs/                 the documentation site (Nimbus on Astro) and its Dockerfile
images/               recipes for the model images LocalAI mounts
.github/              workflows, label config, and the template's test fixtures
```

## Private files

`cluster.toml`, `age.key`, `deploy.key`, `cloudflare-tunnel.json`, `flux-webhook-token.txt`,
`kubeconfig`, `talos/talosconfig` and the `private/` directory are gitignored and never committed.
Every secret lives in a 1Password vault, the Talos secrets bundle included, so a rebuild needs that
vault and `cluster.toml`.
[Disaster recovery](./docs/src/content/docs/operations/disaster-recovery.mdx) lists what needs a
copy off these hosts.

## License

MIT, inherited from the upstream template. See [LICENSE](./LICENSE).
