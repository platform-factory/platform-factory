# Rehearse and retire a private management installation

Use this procedure for one **disposable management cluster** in a dedicated Google Cloud project. It takes the operator from a protected private bootstrap repository through a paused management root, a temporary private source check and verified cleanup. Stop before synchronization, activation or workload onboarding. Keep the same operator, release and private run directory throughout. Normal installations with shared resources, upgrades and active workloads need a separate retirement plan.

| Command | Without an approval | With the reviewed digest |
| --- | --- | --- |
| `pf baseline` | Reads providers and saves the original inventory locally | No write mode |
| `pf access` | Shows direct grants or previews one stage | Changes only this run's temporary permissions |
| `pf plan` and `pf install` | Calculate and stage the local bundle | A live install dispatches one selected workflow step or performs the selected source operation |
| `pf retire` | Shows the ordered targets and retained resources, or rechecks a completed run | Executes the reviewed retirement and records each confirmed step |

## Prepare once

Complete [installer steps 1–5](README.md#1-start-with-an-unchanged-release). Review current credits, quotas and costs with the billing owner. Allow time for cleanup and billing delays. Credential expiry cannot terminate a running workflow or delete resources. Keep a human administrator available even if CI fails.

1. For an existing adopter, [incorporate the reviewed bootstrap pin](github.md#update-an-existing-private-bootstrap-repository) in the private repository before starting a new run. Verify the private GitHub Team organization, protected `platform-bootstrap` main branch, required checks and reader Apps. Prepare the [keyless federation and workflow variables](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md) with `MANAGEMENT_AUTO_SYNC=false`. Disable `management.yml` manually, wait for all runs to finish and record the original Actions restrictions.
2. Confirm project ownership, region, zone, services, billing link and independently reviewed access to the deployer and state bucket. Use a private, versioned bucket with uniform access and enforced public access prevention. Noncurrent management generations are allowed. An active state, active lock, unrelated object or preexisting management resource blocks this procedure.
3. Use the authenticated operator's GitHub CLI, Google Cloud CLI and matching Application Default Credentials. Install Helm 3.19.4 and `gke-gcloud-auth-plugin`. The operator must be able to inventory all supported resources and inspect Kubernetes, perform the [specific access changes](access.md) and [retire owned resources](retire-core.md). Keep administrative credentials off CI and the cluster. For GKE add-on verification the operator also needs [Cloud Logging read access](https://docs.cloud.google.com/logging/docs/reference/v2/rest/v2/entries/list) in the management project. The deployer needs no extra permission for this check.
4. Select a reviewed `PF_CONFIG` with no existing cluster IDs or production environment. Use a new private directory outside the sources. One directory corresponds to one attempt. Keep a secure copy of the receipts and the exact installation inputs.

```sh
RUN="$HOME/.config/platform-factory/runs/management-01"
./pf baseline --live --run-dir "$RUN" --json
./pf access --live --run-dir "$RUN" --stage status --json
```

Require a clean result. The baseline binds the project number, protected head, workflow, Actions settings, release, profile, billing link, services, direct bucket and deployer IAM policies, project IAM, inventory and state history. Check group membership, inherited access, other projects and external consumers separately. The baseline describes the starting point. It cannot certify that every initial permission is appropriate.

## Provision one stage at a time

Enable the protected management workflow and allow only the pinned actions needed for the window. The installer leaves those GitHub settings under operator control. Follow [the identity check and component approvals](README.md#6-install-the-management-foundation-under-change-control). Each access preview and each workflow dispatch needs its own review. Wait for the job to complete and any lock to clear before the next stage.

| Order | Operator action | Evidence to retain |
| --- | --- | --- |
| 1 | Run the hosted `identity` check. | Correct federation and state access. |
| 2 | Preview and approve [access stage `identities`](access.md#review-and-apply-each-transition). Preview and then apply `core-identities`. | Three new accounts and matching numeric identities in state. |
| 3 | Preview and approve `core` access. Start observing [both node pools](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md#verify-both-node-pools) before applying `core`. | Record Secure Boot and integrity monitoring on the short-lived node and its replacement. Check the private endpoint, caches and network. |
| 4 | Read the immutable GKE ID independently. Update only `clusters.management` and stage the profile again. | Original run directory, fresh bundle and new plan digest. |
| 5 | Review the [GKE inventory](retire-core.md#verify-gke-add-ons) in the `gitops` access preview, then approve the grant. Preview and apply the `gitops` component. Repeat the hosted preview. | A matching add-on receipt in `access.json`, paused management root, healthy Argo CD pods and no proposed changes on repeat. |
| 6 | Disable the workflow, wait for all runs and restore the original Actions settings. Review and approve `off`, then check status. | No temporary direct project or account grants and no active cache role. |
| 7 | Perform the [temporary source check](temporary-source.md) on the paused root. | Anonymous denial, exact private revision, isolation, Secret removal and independent token revocation. Leave sync off. |

For step 4 use a separate directory for the updated bundle. Pass the same `--directory` to subsequent install and verify commands, including `source-check`. Keep using the original `--run-dir` for access and retirement.

```sh
BUNDLE="$RUN/with-cluster"
./pf install --directory "$BUNDLE"
./pf verify --directory "$BUNDLE"
```

If provisioning stops early, stop dispatches and complete step 6. Use `off` even after expiry. It can remove owned access with a stale state lock. Never force-unlock a bucket with an unresolved writer. State and cloud resources created outside the approved interval require separate reconciliation.

## Review cleanup and retention

Keep exclusive control until the final readback. Finish the source check and confirm its temporary Secret was removed. Verify the cluster was never activated. Stop all other writers and investigate unexpected resources, permissions or workloads. Some Google Cloud deletes and Helm uninstalls identify targets by name. The installer rechecks ownership immediately before these requests, but another writer could still replace a resource.

Choose one state decision for this run.

- **archive** removes only the live core and GitOps objects after cloud and trust verification. Each request uses the reviewed live [generation precondition](https://docs.cloud.google.com/storage/docs/request-preconditions) on a [versioned bucket](https://docs.cloud.google.com/storage/docs/object-versioning). The journal checks that every original generation remains present.
- **retain** leaves stale state live for investigation. Prevent all applies until the state has been reconciled separately. A completed retention decision cannot be switched by rerunning the same approval.

```sh
DECISION=archive
./pf access --live --run-dir "$RUN" --stage status --json
./pf retire --live --run-dir "$RUN" --state "$DECISION" --json
```

Inspect the project, immutable IDs, `managedAddons` evidence, order, state history, retained resources and every action. Never expand the allowed namespace list manually or replace a saved inventory to make a preview pass. Confirm access is clean. Set `RETIRE_DIGEST` manually to the reviewed approval for this exact list. An approval digest detects a mismatch. It grants no provider access and cannot authenticate its reviewer.

```sh
./pf retire --live --run-dir "$RUN" --state "$DECISION" \
  --approve "${RETIRE_DIGEST:?Review the retirement preview first}" --json
./pf retire --live --run-dir "$RUN" --state "$DECISION" --json
```

Retirement removes the paused root before Argo CD, inspects the cluster again, then retires only [verified cloud resources](retire-core.md#scope-and-order). It leaves the project, billing link, service agents, versioned bucket, underlying identity setup and private repositories in place. It does not change Terraform protections or run `terraform destroy`.

## Resume and verify

If a request times out, read `$RUN/retirement.json`. Wait for provider operations to settle, inspect the pending step and run the preview again. The installer reconciles only that pending step against the original list. If all remaining identities and state match, use the **same** digest to resume. A changed target, unexpected disappearance or different history requires investigation. Preserve the receipts and avoid starting a second run against the same resources.

If a service account deletion was interrupted, follow [the account recovery procedure](retire-core.md#resolve-an-interrupted-account-deletion). A pending account action may need additional readbacks before a preview succeeds.

Require `result=verified`, no remaining actions, a matching inventory and the selected state outcome. The final checks compare 18 inventory categories, direct policies, expected service agent additions, retained billing linkage, services, protected bootstrap revision, federation, Actions settings and state history. Recheck access, review retained storage and reconcile delayed charges separately. No installer result establishes zero spend or a completed independent adoption trial.

Record human time, interventions, failed attempts and every step that required platform help. This management exercise prepares the [separate team handoff](README.md#8-hand-off-to-the-product-teams). Full acceptance still requires independent installation, two real teams, published builds, a deployed service, promotion, upgrade and recovery.
