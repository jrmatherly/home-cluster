#!/usr/bin/env bash
# check.sh <base ref>: every image ref that the changes since <base ref> add under kubernetes/ has a
# linux/amd64 build. Flate renders but never pulls, so a tag published without amd64 passes it and
# then fails its rollout (Redis 8.12.1, 2026-12-04).
set -euo pipefail

base=$1

# Image refs in one YAML file on stdin: `image:` and `reference:` strings, `repository:` + `tag:` pairs.
refs() {
    yq -N '.. | select(tag == "!!map") |
        (((.image, .reference) | select(tag == "!!str")),
         (select(has("repository") and has("tag")) | .repository + ":" + (.tag | tostring)))' 2>/dev/null
}

# has_amd64 <ref>: fails on a registry error too, printing docker's message (a 429 is not a bad image).
has_amd64() {
    local out
    out=$(docker buildx imagetools inspect --format '{{json .Image}}' "$1" 2>&1) || {
        echo "$out" >&2
        return 1
    }
    jq -e '. != null and (if has("architecture") then .os == "linux" and .architecture == "amd64" else has("linux/amd64") end)' <<<"$out" >/dev/null
}

added=$(
    git diff --name-only --no-renames --diff-filter=AM "$base"...HEAD -- 'kubernetes/*.yaml' | while read -r f; do
        comm -13 <(git show "$base:$f" 2>/dev/null | refs | sort) <(refs <"$f" | sort)
    done | sort -u
)

failed=0
for ref in $added; do
    if has_amd64 "$ref"; then
        echo "ok      $ref"
    else
        echo "::error::no linux/amd64 build, or the registry read failed (see above): $ref"
        failed=1
    fi
done
[[ -n "$added" ]] || echo "no image refs added"
exit "$failed"
