{{- if .Node.Data.gvisor }}
apiVersion: v1alpha1
kind: KubeNodeConfig
labels:
  home-cluster.io/gvisor: "true"
{{- end }}
