#!/usr/bin/env bash
# check.sh <base ref>: every image the changes since <base ref> add to the rendered cluster has a
# linux/amd64 build. Flate renders but never pulls, so a tag published without amd64 passes it and
# then fails its rollout (Redis 8.12.1, 2026-12-04). `flate diff images` renders both trees, so an
# image a chart bump brings in through the chart's own defaults counts, and Flux substitutions are
# resolved.
set -euo pipefail

base=$1
supply=$(mktemp)
trap 'rm -f "$supply"' EXIT
.github/flate/supply.sh "$base" >"$supply"
added=$(flate diff images --no-progress --supply "$supply" --base "$base" -p ./kubernetes/flux/cluster -o json | jq -r '.[]')

# has_amd64 <ref>: reads the index alone; only a single-platform manifest needs its config. A
# registry error fails too, printing docker's message (a 429 is not a bad image).
has_amd64() {
    local index config
    index=$(inspect --raw "$1") || return 1
    if jq -e 'has("manifests")' <<<"$index" >/dev/null; then
        jq -e 'any(.manifests[]; .platform.os == "linux" and .platform.architecture == "amd64")' <<<"$index" >/dev/null
    else
        config=$(inspect --format '{{json .Image}}' "$1") || return 1
        jq -e '.os == "linux" and .architecture == "amd64"' <<<"$config" >/dev/null
    fi
}

inspect() {
    local out
    out=$(docker buildx imagetools inspect "$@" 2>&1) || {
        echo "$out" >&2
        return 1
    }
    echo "$out"
}

failed=0
for ref in $added; do
    case "$ref" in
    # Private, so this workflow cannot read it; it is always built with --platform linux/amd64.
    ghcr.io/jrmatherly/lockkeep-gateway:*)
        echo "skipped $ref (private; built with --platform linux/amd64)"
        continue
        ;;
    esac
    if has_amd64 "$ref"; then
        echo "ok      $ref"
    else
        echo "::error::no linux/amd64 build, or the registry read failed (see above): $ref"
        failed=1
    fi
done
[[ -n "$added" ]] || echo "no image refs added"
exit "$failed"
