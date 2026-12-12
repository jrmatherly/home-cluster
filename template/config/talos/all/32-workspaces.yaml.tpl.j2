{{- if .Node.Data.workspaceNode }}
# open-cowork's workspace volumes get their own disk, so a full workspace never
# fills nodefs. Proxmox gives the disk no serial or WWN, so the selector names the
# scsi1 slot's by-id link (the system disk is scsi0); a selector that matches no
# disk fails silently. No system_disk clause: with it the volume failed on Talos
# v1.14.7 ("error evaluating disk locator: no such attribute(s): system_disk"); the
# docs are silent on why. The global FilesystemTrimConfig in 71-filesystem trims it.
apiVersion: v1alpha1
kind: UserVolumeConfig
name: workspaces
volumeType: disk
provisioning:
  diskSelector:
    match: "'/dev/disk/by-id/scsi-0QEMU_QEMU_HARDDISK_drive-scsi1' in disk.symlinks"
filesystem:
  type: xfs
---
apiVersion: v1alpha1
kind: KubeNodeConfig
labels:
  open-cowork.dev/workspace-node: "true"
{{- end }}
