#!/usr/bin/env bash

set -euo pipefail

KUBERNETES_DIR=$1

[[ -z "${KUBERNETES_DIR}" ]] && echo "Kubernetes location not specified" && exit 1

# kubeconform caches a schema it found, never a "not found". Asking both sources for every kind
# therefore repeated a doomed GitHub lookup for each custom kind, and one timeout failed the run.
# So each kind goes only to the source that has it. The built-in kinds stay on GitHub's set,
# because the other one accepts an unknown top-level field on them. apiextensions.k8s.io is left
# out: GitHub's set has no CustomResourceDefinition. A kind with no schema fails the run, because
# skipping it would hide a group missing here; one that has none anywhere goes in -skip below.
builtin_groups='"v1" "admissionregistration.k8s.io" "apiregistration.k8s.io" "apps" "authentication.k8s.io" "authorization.k8s.io" "autoscaling" "batch" "certificates.k8s.io" "coordination.k8s.io" "discovery.k8s.io" "events.k8s.io" "flowcontrol.apiserver.k8s.io" "lifecycle.k8s.io" "networking.k8s.io" "node.k8s.io" "policy" "rbac.authorization.k8s.io" "resource.k8s.io" "scheduling.k8s.io" "storage.k8s.io" "storagemigration.k8s.io"'

# CI sets KUBECONFORM_CACHE to keep the schemas between runs. Elsewhere they last for one run.
schema_cache="${KUBECONFORM_CACHE:-}"
if [[ -z "${schema_cache}" ]]; then
    # macOS mktemp ignores TMPDIR, the one temporary folder the Bash sandbox allows.
    schema_cache="$(mktemp -d "${TMPDIR:-/tmp}/kubeconform.XXXXXX")"
    trap 'rm -rf "${schema_cache}"' EXIT
fi
mkdir -p "${schema_cache}"

kustomize_args=("--load-restrictor=LoadRestrictionsNone")
kustomize_config="kustomization.yaml"
kubeconform_args=(
    "-strict"
    "-skip"
    # DNSEndpoint joins Gateway and HTTPRoute: its hostnames hold Flux placeholders
    # such as the external gateway name, which the hostname pattern the schema gained
    # on 2026-10-24 rejects. Flux substitutes them before the API server validates.
    "DNSEndpoint,Gateway,HTTPRoute,Secret"
    "-cache"
    "${schema_cache}"
    "-schema-location"
    "https://{{if eq .Group ${builtin_groups}}}raw.githubusercontent.com/yannh/kubernetes-json-schema/master/master-standalone-strict/{{.ResourceKind}}{{.KindSuffix}}{{else}}k8s-schemas.home-operations.com/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}{{end}}.json"
    "-verbose"
)

echo "=== Validating standalone manifests in ${KUBERNETES_DIR}/flux ==="
find "${KUBERNETES_DIR}/flux" -maxdepth 1 -type f -name '*.yaml' -print0 | while IFS= read -r -d $'\0' file;
do
    kubeconform "${kubeconform_args[@]}" "${file}"
    if [[ ${PIPESTATUS[0]} != 0 ]]; then
        exit 1
    fi
done

echo "=== Validating kustomizations in ${KUBERNETES_DIR}/flux ==="
find "${KUBERNETES_DIR}/flux" -type f -name $kustomize_config -print0 | while IFS= read -r -d $'\0' file;
do
    echo "=== Validating kustomizations in ${file/%$kustomize_config} ==="
    kustomize build "${file/%$kustomize_config}" "${kustomize_args[@]}" | kubeconform "${kubeconform_args[@]}"
    if [[ ${PIPESTATUS[0]} != 0 ]]; then
        exit 1
    fi
done

echo "=== Validating kustomizations in ${KUBERNETES_DIR}/apps ==="
find "${KUBERNETES_DIR}/apps" -type f -name $kustomize_config -print0 | while IFS= read -r -d $'\0' file;
do
    echo "=== Validating kustomizations in ${file/%$kustomize_config} ==="
    kustomize build "${file/%$kustomize_config}" "${kustomize_args[@]}" | kubeconform "${kubeconform_args[@]}"
    if [[ ${PIPESTATUS[0]} != 0 ]]; then
        exit 1
    fi
done
