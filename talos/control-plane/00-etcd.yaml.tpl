{{- /* Talos 1.15 moved cluster.etcd to its own document and rejects a config that has both, while
1.14 rejects the document. topf generates for the version a node runs, so ask the node;
.TalosVersion is only for an offline render. Once every node runs 1.15, keep the first branch. */ -}}
{{- if semverCompare ">= 1.15.0-0" (.Node.RuntimeData.TalosVersion | default .TalosVersion) }}
apiVersion: v1alpha1
kind: EtcdMemberConfig
extraArgs:
  listen-metrics-urls: http://0.0.0.0:2381
advertisedSubnets:
  - 192.168.20.0/22
{{- else }}
cluster:
  etcd:
    extraArgs:
      listen-metrics-urls: http://0.0.0.0:2381
    advertisedSubnets:
      - 192.168.20.0/22
{{- end }}
