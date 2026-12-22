# Report shape

A suggested shape for the report in step 4, which comes before anything is edited or rendered. Keep what helps
the user decide, and drop a section that has nothing to say. Lead with the decision being asked for.

```markdown
## Updates ready for approval

| App   | From  | To    | Bump                  | Verdict                                |
| ----- | ----- | ----- | --------------------- | -------------------------------------- |
| <app> | <old> | <new> | patch / minor / major | safe / needs template change / blocked |

## <app> <old> to <new>

- **What changes for the cluster.** One or two sentences in plain language.
- **Breaking changes found.** Each one with its source: a release-note link, or the diff file and line. Write
  "none found" only after reading the notes for every version crossed.
- **Template changes planned.** File and what will change, beyond the version itself. "Version only" when that
  is all.
- **Checks run.** The comparison script's summary line and any other research check, with results.
- **Not checked.** Anything the research could not confirm, and what would confirm it.

## What approval does

Each approved app gets its own pull request in turn, merged once its checks pass, and a merge deploys. Name the
order, say which app is the riskiest and why, and name any open Renovate pull request the update replaces.

## Rollback

Flux rolls back a failed Helm upgrade by itself. A pull request with `git revert <commit>` makes Git match, and
approval covers merging it. An app labelled `home-cluster.io/remediation: manual` is not rolled back or reverted:
say what its way back is.
```

## Auto run

An `--auto` run writes this table instead, one row per open Renovate PR, to `$GITHUB_STEP_SUMMARY` when set
and otherwise to `private/findings/<date>-auto-updates/README.md`. The research fills App to PR. The apply
script's output fills Action and Check, and the "Stopped on" line names the first app that failed or could not be
checked, or says "nothing".

```markdown
## Automated update run <date>

| App   | From  | To    | Bump                  | Verdict                                           | PR  | Action                       | Check                               |
| ----- | ----- | ----- | --------------------- | ------------------------------------------------- | --- | ---------------------------- | ----------------------------------- |
| <app> | <old> | <new> | patch / minor / major | safe / needs template change / blocked / not ours | #n  | merged / commented / skipped | passed / failed, reverted / not run |

Stopped on: nothing

## <app> <old> to <new>

The evidence behind the verdict, in the shape of the per-app section above.
```
