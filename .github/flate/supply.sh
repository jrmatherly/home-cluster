#!/usr/bin/env bash
# supply.sh [<git ref>...]: prints flate's --supply document: supply.yaml plus a placeholder
# cluster-secrets for every namespace under kubernetes/apps, here and in each ref (a baseline that
# flate renders with --base may hold a namespace this tree removed). The ClusterExternalSecret
# writes those copies only in the cluster, so without them every Kustomization is blocked.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
cat "$root/.github/flate/supply.yaml"
{
  for dir in "$root"/kubernetes/apps/*/; do basename "$dir"; done
  for ref in "$@"; do git -C "$root" ls-tree --name-only "$ref:kubernetes/apps"; done
} | sort -u | while read -r ns; do
  printf -- '---\napiVersion: v1\nkind: Secret\nmetadata:\n  name: cluster-secrets\n  namespace: %s\nstringData:\n  SECRET_DOMAIN: example.com\n' "$ns"
done
