# Check a private source with a temporary token

Run this check on a fresh controller before you install persistent repository access. A successful check shows that the paused root could compare the exact private release after anonymous access failed. It leaves synchronization off. The GitHub App private key stays on the operator's machine.

## Prepare the operator and target

The controller must have only the selected paused root, with no prior sync, existing repository credentials, or credential templates. Management also requires the original Helm root and no activated environment plan, jobs, or pods.

The operator needs permission to do the following:

- Verify the Google identity and cluster.
- Read the relevant Kubernetes inventory.
- Request a hard refresh of the selected `Application`.
- Create, inspect, and remove the temporary Secret in the `argocd` namespace.

Keep other installers and sync writers idle during the check.

To prepare and preview the check, do the following:

1. Use the [private repository and App setup](github.md), but don't install persistent access.
2. Choose `management`, `development`, or `staging` as the target. For a workload target, first verify the protected domain registration, owner groups, and host project.
3. From the guide checkout, select the reviewed `PF_CONFIG`. Use the profile that contains the independently observed immutable cluster ID for that target.
4. Set the applicable key file path by using `PF_MANAGEMENT_APP_KEY_FILE` or `PF_FLEET_APP_KEY_FILE`.
5. If needed, stage the matching local bundle with `./pf install`.
6. Verify the bundle, print the plan, and run the live preflight. The preflight also checks configured Apps with temporary host-side credentials. If you use a separate bundle path, append `--directory "$BUNDLE"` to both the `./pf verify` command in this step and the live install command in the next section. This example uses the `management` target:

   ```bash
   target=management
   ./pf verify
   ./pf plan --component source-check --target "$target" --json
   PF_VERIFY_GITHUB_APPS=1 ./pf doctor --live --component source-check --target "$target"
   ```

## Run the check

1. Review the plan and preflight, including the staged URL, chart, revision, destination, and target.
2. Set `REVIEWED_SOURCE_CHECK_SHA` to the displayed `approval` for this command and target. The approval for `source` is separate.
3. Run the approved source check, which doesn't run Terraform:

   ```bash
   PF_VERIFY_GITHUB_APPS=1 ./pf install --live --component source-check \
     --target "$target" --approve "${REVIEWED_SOURCE_CHECK_SHA:?Review the source-check plan first}" --json
   ```

## Interpret the result

The following table explains each piece of evidence in the result:

| Evidence | Meaning |
| --- | --- |
| `anonymous` | A fresh hard refresh produced a repository authentication error with no rendered resources. A successful cached comparison, generic network error, or old timestamp makes this step inconclusive and stops the check. |
| `otherPrivateCommitHTTP` | The one-repository, read-only installation token returned HTTP `404` for the other private commit from the operator host. The check also verified the App, installation, complete accessible repository inventory, exact commit, and chart. |
| `authenticated` | Argo CD reported a fresh `OutOfSync` result matching the selected source, destination, and revision. Management checks the expected object count and environment plan. Workload roots check the approved namespaces and cluster binding. The installer requested no sync. |
| `temporarySecretRemoved` and `revokedTokenHTTP` | The temporary repository Secret was absent after cleanup. GitHub returned HTTP `401` when the operator retried the installation inventory read with the revoked token. A successful `DELETE` response alone can't pass this test. |
| `postRemoval` | Another hard refresh either failed authentication or could still compare the same revision. Cached data can survive credential removal. The GitHub response establishes revocation independently of the controller cache. |

A repeat check on a warm controller can stop at the anonymous step. To repeat the experiment, use a fresh, isolated controller. The installer never restarts the repository server or purges someone else's cache.

Ordinary `pf verify --live` inspects the most recent comparison or sync status. When a controller needs ongoing access, use [the persistent source procedure](README.md#7-verify-private-git-before-synchronization). That procedure has separate key custody and rotation requirements.

## Recover from a stopped check

The only repository credential that this check creates is a Secret that has a `platform-factory.io/source-check` label and a random name that starts with `pf-source-check-`. Its password is the installation token. Protect Kubernetes storage, audit policy, and Secret access. No credential belongs in output or a run receipt.

During the check, an interrupt, termination, or hangup requests cancellation and allows cleanup to finish. To clean up, the installer does the following:

1. Verifies the ownership marker, contents, and identity.
2. Sends a deletion request bound to the unique ID (UID) and resource version.
3. Checks that the Secret is absent.
4. Attempts GitHub revocation, even if Kubernetes cleanup failed.

Repeated failures return a nonzero result. Never treat an interrupted or inconclusive run as proof of access.

A machine failure, forced stop, or lost token issuance response can interrupt cleanup. In that case, do the following:

1. Keep sync off.
2. Inspect only names and metadata in the verified cluster.
3. If cleanup was unconfirmed, verify the run's Secret ownership and identity before you remove it under operator control. Never delete by prefix, overwrite a replacement, or print Secret data.
4. Before you retry, confirm revocation with the App owner or wait for any outstanding installation token to expire.

Retire an unused cluster only after you verify that the credential inventory is empty.
