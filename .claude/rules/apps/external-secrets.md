---
paths:
    - "template/config/kubernetes/apps/external-secrets/**"
    - "kubernetes/apps/external-secrets/**"
    - "template/config/**/*externalsecret.yaml.j2"
    - "template/config/bootstrap/onepassword.yaml.j2"
    - "template/scripts/secret_map.py"
    - "template/scripts/secrets_check.py"
---

# External Secrets and 1Password (`[onepassword]`)

Every deployment secret lives in one 1Password vault, and External Secrets Operator (ESO) reads it through a 1Password Connect server in the cluster. `cluster.toml` holds no secret, and no `*.sops.*` file is left under `kubernetes/`. The plan is `docs/superpowers/plans/completed/2026-11-22-eso-1password-secrets.md` (gitignored), closed 2026-12-13; its Task 12 step 4 rehearsals (Secret deleted, Connect down, webhook down, and Connect serving from cache with egress blocked) were never run. The `sops-age` and `deploy-key` Secrets were deleted on 2026-12-21: nothing used them, and Flux reads the public repo without a key. Git history still holds ciphertext for every old secret, so the age key's 1Password copy stays until those credentials are rotated. The migration's status notes and cutover results are in the gitignored `private/rule-history/external-secrets.md`.

## The store

- The `external-secrets` namespace always renders: ESO and 1Password Connect, plus `ClusterSecretStore/onepassword-connect`, reading `[onepassword].vault`. The validator refuses a config without the vault (the invalid fixture `app-without-vault`), because the domain and every token are read from it.
- Removing these apps would delete every Secret an ExternalSecret owns. Two guards stand against that: the validator requires the vault, and the ESO CRDs carry `helm.sh/resource-policy: keep`.
- The namespace is the one exception to the layout in `flux-apps.md`: no `postBuild.substituteFrom`, because the store has to come up before anything that needs a secret. No ESO kind may be applied by `cluster-apps`, which applies all-or-nothing. ExternalSecrets live in app folders and the two components only.
- Connect starts from two Secrets that `just bootstrap apps` creates with `op inject` over `bootstrap/onepassword.yaml` (references only). Two ExternalSecrets with `creationPolicy: Orphan` refresh them from item `1password` without owning them (measured 2026-11-22: synced, `ownerReferences` empty). So a wrong field in that item takes Connect down on the next refresh, and only the bootstrap recipe restores it.
- `NetworkPolicy/onepassword-connect` admits only the ESO controller (`app.kubernetes.io/name: external-secrets`, same namespace) on 8080. Nothing else in the cluster calls Connect; the bootstrap recipe's `op inject` talks to 1Password.com from the Mac. A new in-cluster caller needs a rule there. Egress is not fenced.
- Connect runs one replica on an `emptyDir`, so a recreated pod needs 1Password.com reachable before any Secret can be created or refreshed. Whether it answers from its cache while 1Password.com is unreachable is not measured (the plan's Task 12 step 4).
- ESO's docs open the Connect provider page with a deprecation notice that points to the SDK provider, and the owner chose Connect knowing this (stated in the plan, not re-read). `deletionPolicy` never fires for this provider (ESO issue 6569, stated in the plan), so do not rely on it.

## Items and fields

- `template/scripts/secret_map.py` is the list of record. An item is titled after its `cluster.toml` section, not the app. Read `secret_map.ENTRIES` for the item and field before writing an ExternalSecret.
- Items are made by hand in 1Password.
- `just template secrets-check` (`secrets_check.py`) reads the vault with `op` and prints item and field names only. It also reports a label with a space and a duplicate label, because either fails ESO's read of the whole item. The validator checks none of the vault's contents, so a render passes with a bad vault.
- A new secret is a row in `secret_map.py`, covered by `test_secret_map.py`. `validate.py` gets only the flag or non-secret field that turns it on.

## Writing an ExternalSecret

- An ExternalSecret extracts its own item only.
- A value owned by another item is a `data` entry (`secretKey: LOCALAI_API_KEY`, `remoteRef: {key: localai, property: API_KEY}`) beside the `dataFrom` extract, as `grafana-secret` and `ai-workspace-secret` read LocalAI's key.
- A multi-line value is a block scalar with `{{ .FIELD | trim }}`, which ends in one newline (the Grafana GitHub App key matched the sops Secret byte for byte).
- A whole document can be one `target.template` key: three Helm values documents and the CLIProxyAPI config are built that way. The config adds career-ops', Assay's and Hindsight's client keys under a Go `if ne`, so it stays out when it equals the shared key.
- The tunnel token is built with `printf` in the key order `a`, `t`, `s`, the order the old encoder wrote, because `toJson` sorts keys and would change the bytes. cloudflared did not restart at its cutover.
- An ExternalSecret with no data is invalid, so one built from an optional list sits in a guard: `ai-workspace-env` and its `envFrom` entry render only when `ai_workspace.env_keys` names a variable.
- The two shared components each hold one ExternalSecret: `postgres-backup` in `components/postgres` and `redis-auth` in `components/redis`, one per namespace that includes the component.
- `cluster-secrets`, which provides `${SECRET_DOMAIN}`, comes from one `ClusterExternalSecret` in `external-secrets/onepassword-connect` (`creationPolicy: Orphan`, so deleting it never deletes a copy). It writes a copy into every namespace except `cilium-secrets`, `external-secrets`, `kube-node-lease` and `kube-public`. `bootstrap/onepassword.yaml` seeds the `flux-system` copy for a cold start.
- `media-shared` has `wait: true`, so it reports Ready only once all of its ExternalSecrets are, and the media apps' Kustomizations wait on it while the vault is unreachable.

## Changing a secret

- Change the field in the vault item. Nothing is rendered or pushed. The Secret follows within the hourly refresh, and Reloader restarts a pod when the bytes of a Secret it reads change.
- Two changes need more, because a Job has to run again. After a media key or the Plex token changes, raise `media.keys_revision`: the media HelmReleases are upgraded and their configure hooks push the new keys into the apps. After a RustFS consumer's pair changes, raise `rustfs.keys_revision`: the provisioning Job is recreated. Both then need `just configure` and a merged pull request.
- Some values are read once by the app and need a step inside it: the app rule files say which (`cliproxyapi`, `langfuse`, `ai-kb`'s Neo4j, `pocket-id`).
- After a merge, a Kustomization with `dependsOn` reports `dependency ... is not ready` until its dependency reconciles the new revision. It clears by itself within about two minutes.

## What Claude does not run

A `just` recipe that calls `op`, `just template secrets-check` included, is the owner's to run.
