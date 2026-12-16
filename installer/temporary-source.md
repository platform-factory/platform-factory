# Check a private source with a temporary token

Run this check on a fresh controller before installing persistent repository access. A successful check shows that the paused root could compare the exact private release after anonymous access failed. It leaves synchronization off. The GitHub App private key stays on the operator's machine.

## Prepare the operator and target

Use the [private repository and App setup](github.md). Choose `management`, `development` or `staging`. For a workload target, verify the protected domain registration, owner groups and host project first. Use the profile containing the independently observed immutable cluster ID for that target. Review the staged URL, chart, revision, destination and target before approving.

The controller must have only the selected paused root, with no prior sync, existing repository credentials or credential templates. Management also requires the original Helm root and no activated environment plan, jobs or pods. The operator needs permission to verify the Google identity and cluster, read the relevant Kubernetes inventory, request a hard refresh of the selected Application, and create, inspect and remove the temporary Secret in `argocd`. Keep other installers and sync writers idle during the check.

From the guide checkout, select the reviewed `PF_CONFIG` and set the applicable key file path using `PF_MANAGEMENT_APP_KEY_FILE` or `PF_FLEET_APP_KEY_FILE`. Stage the matching local bundle with `./pf install` if needed. When using a separate bundle path, append `--directory "$BUNDLE"` to both the verify and live install commands below. The live preflight also checks configured Apps with temporary host-side credentials.

```sh
target=management
./pf verify
./pf plan --component source-check --target "$target" --json
PF_VERIFY_GITHUB_APPS=1 ./pf doctor --live --component source-check --target "$target"
```

Review the plan and preflight. Set `REVIEWED_SOURCE_CHECK_SHA` to the displayed `approval` for this command and target. The approval for `source` is separate. A source check does not run Terraform.

```sh
PF_VERIFY_GITHUB_APPS=1 ./pf install --live --component source-check \
  --target "$target" --approve "${REVIEWED_SOURCE_CHECK_SHA:?Review the source-check plan first}" --json
```

## Interpret the result

| Evidence | Meaning |
| --- | --- |
| `anonymous` | A fresh hard refresh produced a repository authentication error with no rendered resources. A successful cached comparison, generic network error or old timestamp makes this step inconclusive and stops the check. |
| `otherPrivateCommitHTTP` | The one-repository, read-only installation token returned HTTP 404 for the other private commit from the operator host. The check also verified the App, installation, complete accessible repository inventory, exact commit and chart. |
| `authenticated` | Argo CD reported a fresh `OutOfSync` result matching the selected source, destination and revision. Management checks the expected object count and environment plan. Workload roots check the approved namespaces and cluster binding. The installer requested no sync. |
| `temporarySecretRemoved` and `revokedTokenHTTP` | The temporary repository Secret was absent after cleanup. GitHub returned HTTP 401 when the operator retried the installation inventory read with the revoked token. A successful DELETE response alone cannot pass this test. |
| `postRemoval` | Another hard refresh either failed authentication or could still compare the same revision. Cached data can survive credential removal. The GitHub response establishes revocation independently of the controller cache. |

A repeat check on a warm controller can stop at the anonymous step. Use a fresh, isolated controller to repeat the experiment. The installer never restarts the repository server or purges someone else's cache. Ordinary `pf verify --live` inspects the latest comparison or sync status. Use [the persistent source procedure](README.md#7-verify-private-git-before-synchronization) when a controller needs ongoing access. That procedure has separate key custody and rotation requirements.

## If the check stops

The only repository credential created by this check is a randomly named `pf-source-check-…` Secret with a `platform-factory.io/source-check` label. Its password is the installation token. Protect Kubernetes storage, audit policy and Secret access. No credential belongs in output or a run receipt.

During the check, an interrupt, termination or hangup requests cancellation and allows cleanup to finish. The installer verifies the ownership marker, contents and identity, sends a deletion request bound to UID and resource version, checks absence, and attempts GitHub revocation even if Kubernetes cleanup failed. Repeated failures return a nonzero result. Never treat an interrupted or inconclusive run as proof of access.

A machine failure, forced kill or lost token issuance response can interrupt cleanup. Keep sync disabled. Inspect only names and metadata in the verified cluster. If cleanup was unconfirmed, verify the run's Secret ownership and identity before removing it under operator control. Never delete by prefix, overwrite a replacement, or print Secret data. Confirm revocation with the App owner or wait for any outstanding installation token to expire before retrying. Retire an unused cluster only after verifying the credential inventory is empty.
