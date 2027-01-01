---
paths:
    - "template/config/kubernetes/apps/media/**"
    - "kubernetes/apps/media/**"
    - "template/config/kubernetes/apps/storage/csi-driver-nfs/**"
    - "kubernetes/apps/storage/csi-driver-nfs/**"
---

# Media (`[media]`)

- **Shared storage.** Every pod that mounts the share runs on `media.node`: the NFS server is that worker's host, and the PersistentVolume's `nodeAffinity` enforces it. The `nolock` option does nothing on NFSv4.1 (`local_lock=none` in the pod's `/proc/mounts`, 2026-12-26), so locks go to the server. Both export lines (`/srv/media`, `/srv/media/ext`) and the host's firewall allow only that worker's address (2027-01-01). Before you move `media.node` or give the worker another address, add the new one to all three, or the mount is refused.
- **Configure hooks.** Only the Usenet server and the indexers are typed once into SABnzbd and Prowlarr; the hooks converge the rest. Reloader restarts a pod when `media-keys` changes, but the hook does not run again by itself, so after changing a key or the Plex token in the vault, raise `keys_revision`, run `just configure` and merge the pull request: the release is upgraded and the hook pushes the new keys into the apps.
- **SABnzbd.** The hook sets `verify_xff_header` through `set_config`, which works on 5.1.3. 5.2.0 protects the key and refuses requests with `X-Forwarded-For` while it is off, so `.renovaterc.json5` holds SABnzbd below 5.2.0 and says what lifts the hold.
- **Sonarr, Radarr and Prowlarr.** `/data/ext/tv` and `/data/ext/movies` are the media host's parity-protected USB tier, exported inside the same tree. No arr's Kustomization depends on another arr's, since `wait` is false on them and Ready would only mean applied; the hooks wait on each other instead.
- **Recyclarr.** `delete_old_custom_formats` is on for both apps, so never rename a format's `trash_id` in the same change that drops or adds one. v9 needs `sse4_2` and `popcnt`, which `k8s-worker-4` has.
- **Recyclarr sign-in.** It serves a web UI at `/` on 7982 with no key, but with no sign-in configured `GET /api/v1/auth/sign-in-options` answers `"methods":[]` and every API path still needs `RECYCLARR_API_KEY`, so nobody can sign in. Configure a sign-in (password or Pocket ID) before any route exposes 7982, and never set `RECYCLARR_AUTH_DISABLED`. Unknown server arguments now stop startup, so set settings through env.
- **Movie size caps.** Under Radarr's 16 GiB indexer cap and TRaSH's per-minute minimums (measured 2026-10-08: WEBDL-2160p 34.5 MB/min, Bluray-2160p 102 MB/min), the UHD profile admits WEB-DL 2160p up to about 7 hours and Bluray-2160p up to about 160 minutes; Remux is not in the profile at all. A long film that gets nothing there belongs on HD Bluray + WEB.
- **Second wave.** Bazarr, Tautulli, Seerr and Maintainerr have no configure hook, and each is set up once in its UI (`private/media-setup.md` section 7). Bazarr cannot take its API key from env or a flag, and its providers need the operator's credentials. Maintainerr has no authentication at all, so the gateway sign-in and the namespace NetworkPolicy are its only login.
