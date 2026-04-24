# Troubleshooting Knowledge

Captured fixes will be appended here by `dcc knowledge-agent fix`.


## Pod stuck in Terminating

_Captured: 2026-04-23 20:09:07_

Issue:
Pod stuck in Terminating

Fix:
kubectl delete pod --force --grace-period=0
