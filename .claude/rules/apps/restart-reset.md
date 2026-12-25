---
paths:
    - "template/config/kubernetes/apps/kube-system/restart-reset/**"
    - "kubernetes/apps/kube-system/restart-reset/**"
    - ".github/template-tests/e2e/restart-reset-select.test.sh"
---

# restart-reset

- `kube-system/restart-reset` is an hourly CronJob that evicts pods whose last restart is over an hour old, so restart counts left by a switch or gateway reboot or an API outage reset on their own. The comments in `cronjob.yaml.j2` hold the selection rules. The pods it skips keep their counts until something else replaces them. `.github/template-tests/e2e/restart-reset-select.test.sh` runs the rendered filter over fixtures (`just configure` first).
