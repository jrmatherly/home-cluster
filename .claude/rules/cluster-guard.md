---
paths:
    - ".claude/skills/cluster-guard/**"
---

# cluster-guard internals

The summary of what the mod refuses is in `CLAUDE.md` under Best Practices. How it decides is `hooks/register.ts` and its comments, with the cases in `tests/guard.test.ts`. This file holds what the code does not say.

- `storesText()` is an allowlist of sinks a quoted heredoc may feed, never a list of interpreters: a list misses one (a review found php, lua and npx).
- `export KUBECONFIG` and `printenv KUBECONFIG` are refused; use `echo $KUBECONFIG`. Only a `git commit` message and a `grep` or `rg` pattern count as text, so `echo "<name>"` of a secret file is refused too (measured live 2026-11-02).
- In the maintenance window any command whose text names a node operation is refused, unless the whole line is one plain `git commit` with a quoted `-m` message; the `"$(cat <<'EOF' ...)"` form is refused then, because `parse()` misses nested `$(...)` and early delimiters. Keep it that strict: the allowlist this replaced drew six bypass findings in one night (2026-12-04). A CloudNativePG switchover counts as a node operation because a switch reboot mid-promotion can leave a cluster with no healthy primary, while `drain` already refuses the same step inside it.
- Secret data reads (`printsSecretData`, 2026-12-13): a `kubectl` command with a Secret word and any output but `name` is refused whatever the verb, jsonpath on `.metadata` included (the simpler rule, chosen over parsing the path). Its limits: a shell that echoes an env var (`sh -c 'echo $DB_PASSWORD'`), a Secret name from a variable or `$(...)`, `xargs`, `talosctl get machineconfig`, a Secret mount read by another path, a script or `jq` over a saved API response, and `kubectl get all -o yaml` (which lists no Secrets). A namespace named `secrets` with `-o yaml` is a false refusal.
- Known limits: paths reaching `xargs` on stdin, a shell run by `find -exec`, a reader's output redirected to a file, removing, touching, linking or restoring a rendered file (`rm`, `touch`, `truncate`, `ln`, `dd`, `patch`, `git mv`, `git checkout --`, `git restore`, an interpreter's own file writes), a write after `cd` into a rendered tree, a `../` path from a subdirectory (`relative()` does not resolve `..` for Bash words, only Edit and Write paths are normalized; read in code 2026-12-10, not run), a secret name built from a shell variable or from escapes inside `$'...'` (`parse()` reads `$'...'` and `$"..."` as quotes, without decoding `\x6b`), a command run through `env -S '...'` or `xargs`, `rendered/...` named from inside `talos/` after a `cd`, and a script written from a quoted heredoc and run on a later line.
- The gitignored `.claude/skills/cluster-guard/.claude-plugin/types/` is where Claude Code lays type declarations for a mod it hot-reloads; `/reload-plugins` did not lay it, and a plugin folder added while a session is open loads only after that session restarts or runs `/reload-plugins` (both measured 2026-10-10).
