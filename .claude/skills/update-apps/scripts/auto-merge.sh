#!/usr/bin/env bash
# Merge the Renovate PRs that `/update-apps --auto` found safe, one at a time, and check each one
# against the live cluster. The research is text anyone upstream can write, so every verdict is
# re-checked here: the PR head must be the one researched, the diff must change version strings only,
# the app must be in references/auto-checks.yaml, and a head behind main is rendered with Flate first.
# A failed check reverts that merge and stops; a check that cannot run stops with no revert; every
# later app stays unmerged. Every other verdict gets one marked comment. Safe to rerun: a PR merged,
# reverted or commented earlier is reported and left alone.
#
# usage: auto-merge.sh verdicts.json [--dry-run]
# env:   CLUSTER_DOMAIN (the checks curl https://<host>.$CLUSTER_DOMAIN), GH_TOKEN for gh
# exit:  0 every merged app passed its checks, 1 a check failed or the run stopped, 2 bad input
set -Eeuo pipefail

marker='<!-- update-apps verdict -->'
here=$(cd "$(dirname "$0")" && pwd)
checks_file=$here/../references/auto-checks.yaml
apps_file=$here/../references/apps.md
timeout=20m
settle_polls=20 # 15 s apart: five minutes for the other Flux objects to settle after a merge
pr_fields=state,headRefOid,mergeCommit,statusCheckRollup,comments,author,isCrossRepository,headRefName

# Boundary: the arguments, the verdicts file and the tools, before anything touches gh.
verdicts=${1:-}
dry_run=false
[[ "${2:-}" == --dry-run ]] && dry_run=true
if [[ -z "$verdicts" || ! -f "$verdicts" || $# -gt 2 || ($# -eq 2 && $dry_run == false) ]]; then
    echo "usage: auto-merge.sh verdicts.json [--dry-run]" >&2
    exit 2
fi
if ! jq -e 'type == "array" and all(.[];
        (.pr | type == "number") and (.app | type == "string") and
        (.headRefOid | type == "string" and test("^[0-9a-f]{40}$")) and
        (.verdict | IN("safe", "needs template change", "blocked", "not ours")))' "$verdicts" >/dev/null; then
    echo "$verdicts: expected an array of {pr, app, headRefOid, verdict, ...} with a known verdict" >&2
    exit 2
fi
if [[ -z "${CLUSTER_DOMAIN:-}" ]]; then
    echo "CLUSTER_DOMAIN is unset, so no check can run" >&2
    exit 2
fi
for tool in gh git jq yq kubectl flux curl; do
    command -v "$tool" >/dev/null || { echo "$tool is not on PATH" >&2; exit 2; }
done
checks=$(yq -o=json "$checks_file")

tmp=$(mktemp -d "${TMPDIR:-/tmp}/auto-merge.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
stopped=""
outcome=""

# report <verdict json> <text>: one line per PR, the run's summary.
report() {
    echo "#$(jq -r '"\(.pr) \(.app) \(.from) -> \(.to)"' <<<"$1"): $2"
}

# comment <pr> <text>: one marked comment per PR, never a second. Needs pr-<n>.json fetched.
comment() {
    if jq -e --arg m "$marker" '.comments[].body | startswith($m)' "$tmp/pr-$1.json" >/dev/null 2>&1; then
        echo "commented earlier"
        return
    fi
    if $dry_run; then
        echo "would comment: $2"
        return
    fi
    gh pr comment "$1" --body "$marker"$'\n'"$2" >/dev/null
    echo "commented: $2"
}

# never_automerged <app>: apps.md marks the app's bullet `Tier 1: never`.
never_automerged() {
    awk -v app="$1" '/^- \*\*/ { p = ($0 ~ "^- \\*\\*" app "[ ,*(]") } p' "$apps_file" | grep 'Tier 1: never' >/dev/null
}

# renovate_pr <pr json>: a same-repository branch opened by the Renovate app. The repo is public,
# so anyone can open a PR, and a verdict alone must never be enough to merge one.
renovate_pr() {
    jq -e '.author.login == "app/renovate" and .isCrossRepository == false
        and (.headRefName | startswith("renovate/"))' "$1" >/dev/null
}

# checks_passed <pr json>: every check finished without failing, and Flate and Image Platforms ran and
# passed. Both have cancel-in-progress, so a cancelled run is a missing check, not a passed one;
# "Flate - Success" passes when Flate is skipped, so only the job named Flate counts; and a PR last
# checked before Image Platforms existed has no amd64 check at all.
checks_passed() {
    jq -e '.statusCheckRollup as $checks
        | all($checks[]; (.conclusion // .state // "PENDING") | ascii_upcase | IN("SUCCESS", "SKIPPED", "NEUTRAL"))
        and all("Flate", "Image Platforms"; . as $name | any($checks[]; .name == $name and .conclusion == "SUCCESS"))' "$1" >/dev/null
}

# version_only <diff> <namespace> <app>: every changed file is under the app's own directory in
# kubernetes/apps or template/config/kubernetes/apps, every changed line is a tag, version, image
# or reference value, and each pair differs in the version alone. A rename, mode change, new file or
# binary carries no +/- lines to check, so its header alone refuses the diff.
version_only() {
    local diff=$1 dir="apps/$2/$3/"
    grep -qE '^(rename from|copy from|Binary files|old mode|new file mode|deleted file mode)' "$diff" && return 1
    grep -E '^(\+\+\+|---) ' "$diff" | grep -vE "^(\+\+\+ b|--- a)/(kubernetes|template/config/kubernetes)/$dir" >/dev/null && return 1
    grep -E '^[-+]' "$diff" | grep -vE '^(\+\+\+|---) ' | grep -vE '^[-+] *(- )?(tag|version|image|reference): \S+$' >/dev/null && return 1
    local key='s/^[-+]//; s/@sha256:[0-9a-f]{64}//; s/:[^:]*$//' removed added
    removed=$(grep -E '^-' "$diff" | grep -vE '^--- ' | sed -E "$key")
    added=$(grep -E '^\+' "$diff" | grep -vE '^\+\+\+ ' | sed -E "$key")
    [[ "$removed" == "$added" ]]
}

# flate_passes <pr> <namespace> <name>: render main with the PR applied and read the app's own line.
flate_passes() {
    local tree=$tmp/tree-$1 out
    git worktree add --detach "$tree" origin/main >/dev/null 2>&1
    # supply.sh adds the per-namespace cluster-secrets that supply.yaml lacks, as the Flate workflow
    # does. It runs before the PR diff lands, so no PR can change the script that runs here.
    local supply_ok=true
    bash "$tree/.github/flate/supply.sh" >"$tmp/supply-$1.yaml" 2>/dev/null || supply_ok=false
    # Called under `!`, so set -e is off here: a diff that does not apply must fail on its own.
    git -C "$tree" apply "$tmp/pr-$1.diff" || {
        git worktree remove --force "$tree" >/dev/null 2>&1 || true
        return 1
    }
    out=$($supply_ok && flate test all -p "$tree/kubernetes/flux/cluster" -n "$2" --no-progress \
        --cache-dir "${FLATE_CACHE_DIR:-$tmp/flate-cache}" --supply "$tmp/supply-$1.yaml" 2>&1 || true)
    git worktree remove --force "$tree" >/dev/null 2>&1 || true
    grep -qE "✓ +(HelmRelease|Kustomization) +$2/$3\$" <<<"$out" && ! grep -qE "✗ .* $2/$3( |\$)" <<<"$out"
}

# unready <hr|ks>: the sorted namespace/name of each Flux object not Ready. Keys only, because the
# message and age columns change on every reconcile.
unready() {
    flux get "$1" -A --status-selector ready=false | awk 'NR > 1 { print $1 "/" $2 }' | sort
}

# app_checks <app json>: the Flux object, what the merge made unready, then the app's own commands.
# Called from an `if`, so set -e is off inside; every check returns on its own.
app_checks() {
    local ns kind name check flux_kind new
    ns=$(jq -r .namespace <<<"$1")
    kind=$(jq -r .kind <<<"$1")
    name=$(jq -r .name <<<"$1")
    sleep "$(jq -r .wait <<<"$1")"
    case "$kind" in
        HelmRelease) kubectl -n "$ns" wait "helmrelease/$name" --for=condition=Ready --timeout=$timeout ;;
        Deployment) kubectl -n "$ns" rollout status "deploy/$name" --timeout=$timeout ;;
        StatefulSet) kubectl -n "$ns" rollout status "sts/$name" --timeout=$timeout ;;
        *) echo "unknown kind $kind in auto-checks.yaml" >&2; return 1 ;;
    esac || return 1
    for flux_kind in hr ks; do
        # Every Kustomization reconciles the merge commit, and one waiting on a dependency reads
        # not Ready meanwhile; one snapshot reverted a good merge on 2026-12-07. Fail only on what
        # stays not Ready for the whole settle window.
        for ((poll = 0; poll < settle_polls; poll++)); do
            unready "$flux_kind" >"$tmp/unready-$flux_kind-after" || return 1
            new=$(comm -13 "$tmp/unready-$flux_kind-before" "$tmp/unready-$flux_kind-after")
            [[ -z "$new" || $poll -eq $((settle_polls - 1)) ]] && break
            sleep 15
        done
        if [[ -n "$new" ]]; then
            echo "  not Ready since the merge ($flux_kind): $new"
            return 1
        fi
    done
    while IFS= read -r check; do
        [[ -n "$check" ]] || continue
        echo "  check: $check"
        bash -c "$check" || return 1
    done < <(jq -r '.checks[]' <<<"$1")
}

# wait_applied <commit>: until Flux has applied the commit or a later one that holds it, because
# Renovate merges at any time and Flux can go straight to its merge. Fails after ten minutes.
wait_applied() {
    local rev
    for ((poll = 0; poll < 40; poll++)); do
        rev=$(kubectl -n flux-system get kustomization/flux-system -o 'jsonpath={.status.lastAppliedRevision}')
        git fetch -q origin main
        git merge-base --is-ancestor "$1" "${rev##*:}" && return
        sleep 15
    done
    return 1
}

# merge_app <verdict json> <app json>: the whole path for one safe, listed PR. Sets outcome, and
# stopped when a check failed. Any other failing command stops the run through the ERR trap.
merge_app() {
    local v=$1 app=$2 pr head ns name merge_commit
    pr=$(jq -r .pr <<<"$v")
    head=$(jq -r .headRefOid <<<"$v")
    ns=$(jq -r .namespace <<<"$app")
    name=$(jq -r .name <<<"$app")
    gh pr view "$pr" --json "$pr_fields" >"$tmp/pr-$pr.json"
    merge_commit=$(jq -r '.mergeCommit.oid // ""' "$tmp/pr-$pr.json")
    case "$(jq -r .state "$tmp/pr-$pr.json")" in
        MERGED)
            if git log origin/main --grep="This reverts commit $merge_commit" | grep . >/dev/null; then
                outcome="reverted earlier"
            else
                outcome="merged earlier, not re-checked"
            fi
            return
            ;;
        OPEN) ;;
        *) outcome="skipped, PR is $(jq -r .state "$tmp/pr-$pr.json")"; return ;;
    esac
    if [[ "$(jq -r .headRefOid "$tmp/pr-$pr.json")" != "$head" ]]; then
        outcome="skipped, head moved since the research"
        return
    fi
    if ! renovate_pr "$tmp/pr-$pr.json"; then
        outcome=$(comment "$pr" "safe by research, but not a same-repository Renovate PR, so not merged")
        return
    fi
    if ! checks_passed "$tmp/pr-$pr.json"; then
        outcome=$(comment "$pr" "safe by research, but a PR check is not finished or did not succeed, so not merged")
        return
    fi
    gh pr diff "$pr" >"$tmp/pr-$pr.diff"
    if ! version_only "$tmp/pr-$pr.diff" "$ns" "$(jq -r --arg a "$(jq -r .app <<<"$v")" '.dir // $a' <<<"$app")" >/dev/null; then
        outcome=$(comment "$pr" "safe by research, but the diff changes more than version strings under the app's own directory, so not merged")
        return
    fi
    git fetch origin "refs/pull/$pr/head" >/dev/null 2>&1
    if ! git merge-base --is-ancestor origin/main "$head" && ! flate_passes "$pr" "$ns" "$name"; then
        outcome=$(comment "$pr" "safe by research, but Flate fails on main with this PR applied, so not merged")
        return
    fi
    if $dry_run; then
        outcome="would merge"
        return
    fi
    if [[ "$(git rev-parse origin/main)" != "$(git rev-parse HEAD)" ]]; then
        stopped="origin/main moved under the run"
        outcome="not merged, $stopped"
        return
    fi
    unready hr >"$tmp/unready-hr-before"
    unready ks >"$tmp/unready-ks-before"
    gh pr merge "$pr" --rebase --delete-branch --match-head-commit "$head"
    git pull --ff-only
    gh pr view "$pr" --json "$pr_fields" >"$tmp/pr-$pr.json"
    merge_commit=$(jq -r '.mergeCommit.oid' "$tmp/pr-$pr.json")
    # The push reaches Flux through the flux-webhook Receiver, or its one-minute poll; the runner
    # has no write on Flux objects, so nothing nudges it.
    wait_applied "$merge_commit"
    if app_checks "$app" >&2; then
        outcome="merged, checks passed"
        return
    fi
    stopped="a check failed, merge $merge_commit reverted"
    # Renovate may have merged during the checks, and a push from behind main is refused.
    git pull --ff-only
    git -c user.name=update-apps -c user.email=update-apps@users.noreply.github.com revert --no-edit "$merge_commit"
    git push origin HEAD:main
    comment "$pr" "merged as $merge_commit, a post-deploy check failed, reverted. Run the checks in references/auto-checks.yaml by hand before merging again." >/dev/null
    outcome="merged, a check failed, reverted"
}

current="the setup"
trap 'echo "Stopped on: $current, a command failed, nothing reverted"; exit 1' ERR
git fetch -q origin main
$dry_run || git pull -q --ff-only

# Safe verdicts for listed apps go first, in the registry's order; everything else gets a comment.
handled=()
while IFS= read -r app_name; do
    v=$(jq -c --arg a "$app_name" '.[] | select(.app == $a and .verdict == "safe")' "$verdicts" | head -n 1)
    [[ -n "$v" ]] || continue
    pr=$(jq -r .pr <<<"$v")
    handled+=("$pr")
    current=$(jq -r '"#\(.pr) \(.app)"' <<<"$v")
    if never_automerged "$app_name"; then
        gh pr view "$pr" --json "$pr_fields" >"$tmp/pr-$pr.json"
        report "$v" "$(comment "$pr" "safe by research, but apps.md marks $app_name never automerged, so merged by hand only")"
        continue
    fi
    if [[ -n "$stopped" ]]; then
        report "$v" "not merged, the run stopped earlier"
        continue
    fi
    merge_app "$v" "$(jq -c --arg a "$app_name" '.apps[$a]' <<<"$checks")"
    report "$v" "$outcome"
    [[ -z "$stopped" ]] || stop_on=$current
done < <(jq -r '.apps | keys_unsorted[]' <<<"$checks")

while IFS= read -r v; do
    pr=$(jq -r .pr <<<"$v")
    current=$(jq -r '"#\(.pr) \(.app)"' <<<"$v")
    printf '%s\n' "${handled[@]:-}" | grep -x "$pr" >/dev/null && continue
    verdict=$(jq -r .verdict <<<"$v")
    if [[ "$verdict" == safe ]] && never_automerged "$(jq -r .app <<<"$v")"; then
        text="safe by research, but apps.md marks $(jq -r .app <<<"$v") never automerged, so merged by hand only"
    elif [[ "$verdict" == safe ]] && jq -e --arg a "$(jq -r .app <<<"$v")" '.apps[$a]' <<<"$checks" >/dev/null; then
        text="safe by research; a run merges one PR per app, so the next run takes this one"
    elif [[ "$verdict" == safe ]]; then
        text="safe by research, but $(jq -r .app <<<"$v") has no scripted check in references/auto-checks.yaml, so merged by hand only"
    else
        text="$verdict by research; see the run's research artifact for the evidence"
    fi
    gh pr view "$pr" --json "$pr_fields" >"$tmp/pr-$pr.json"
    if [[ "$(jq -r .state "$tmp/pr-$pr.json")" != OPEN ]]; then
        report "$v" "skipped, PR is $(jq -r .state "$tmp/pr-$pr.json")"
        continue
    fi
    report "$v" "$(comment "$pr" "$text")"
done < <(jq -c '.[]' "$verdicts")

if [[ -n "$stopped" ]]; then
    echo "Stopped on: ${stop_on:-$current}, $stopped"
    exit 1
fi
