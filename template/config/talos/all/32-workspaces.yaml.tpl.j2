{{- if .Node.Data.workspaceNode }}
# open-cowork's workspace volumes get their own disk, so a full workspace never
# fills nodefs. Proxmox gives the disk no serial or WWN, so the selector names the
# scsi1 slot's by-id link; a selector that matches no disk fails silently. The
# global FilesystemTrimConfig in 71-filesystem trims it.
apiVersion: v1alpha1
kind: UserVolumeConfig
name: workspaces
volumeType: disk
provisioning:
  diskSelector:
    match: "!system_disk && '/dev/disk/by-id/scsi-0QEMU_QEMU_HARDDISK_drive-scsi1' in disk.symlinks"
filesystem:
  type: xfs
---
apiVersion: v1alpha1
kind: KubeNodeConfig
labels:
  open-cowork.dev/workspace-node: "true"
{{- end }}
