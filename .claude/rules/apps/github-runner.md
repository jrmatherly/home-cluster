---
paths:
    - "template/config/kubernetes/apps/actions-runner/**"
    - "kubernetes/apps/actions-runner/**"
    - ".github/workflows/update-apps.yaml"
    - ".claude/skills/update-apps/references/auto-checks.yaml"
    - "template/config/kubernetes/apps/network/runner-logs-rbac.yaml.j2"
---

# Actions runner (`[github_runner]`)

- The vault item `github-runner` holds `TOKEN`, a fine-grained PAT on this repository with Administration read and write, which GitHub requires to register a repository runner; it was made with no expiry.
- In the runner container sudo fails under no-new-privileges (measured in Docker 2026-10-25).
- In `update-apps.yaml`, without bubblewrap and socat Bash refuses to start and the run still reads green with no verdicts (run of 2026-11-01), so the workflow installs them itself. `operations/app-updates.mdx` has the rest of the research job's guards.
