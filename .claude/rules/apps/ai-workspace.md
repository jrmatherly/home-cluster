---
paths:
    - "template/config/kubernetes/apps/ai-workspace/**"
    - "kubernetes/apps/ai-workspace/**"
---

# AI Workspace (`[ai_workspace]`)

- `ai-workspace/ai-workspace` is AI Workspace (`ghcr.io/jrmatherly/ai-workspace`, a copy of big-AGI built from `~/dev/ai-workspace`). The gitignored `private/ai-workspace-setup.md` lists the setup steps.
- It signs users in itself with Pocket ID (Better Auth over OIDC), so its route has no gateway `SecurityPolicy`: a lapsed gateway session answers the app's streaming API calls with a 302 they cannot follow. Pocket ID's "allow users to edit their own account details" must stay off, because the app links a Pocket ID sign-in to the account with the same email.
- Never change `AUTH_SECRET` casually, because it signs everyone out.
- The probes' request also loads the auth configuration, so a bad `AUTH_*` value fails the probe by design.
- Chats stay in the browser's IndexedDB, so the pod has no volume. Vendor keys are bring-your-own in the browser unless named in `env_keys`.
- The browserless NetworkPolicy fences the in-cluster pod only: the app lets a member set their own websocket endpoint in Browsing settings, and the app pod has no egress policy, so that path is unfenced until the ai-workspace release that removes the member-set endpoint and checks target addresses (planned, 2026-10-11).
