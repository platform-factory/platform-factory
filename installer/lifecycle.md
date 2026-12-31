# Rehearse and retire a private management installation

Use this procedure for one disposable management cluster in a dedicated Google Cloud project. As the operator, you go from a protected private bootstrap repository through a paused management root, a temporary private source check, and verified cleanup. Stop before synchronization, activation, or workload onboarding. Keep the same operator, release, and private run directory throughout. Normal installations with shared resources, upgrades, and active workloads need a separate retirement plan.

The following table shows what each command does without an approval and with the reviewed approval digest:

| Command | Without an approval | With the reviewed digest |
| --- | --- | --- |
| `pf baseline` | Reads providers and saves the original inventory locally | No write mode |
| `pf access` | Shows direct grants or previews one stage | Changes only this run's temporary permissions |
| `pf plan` and `pf install` | Calculate and stage the local bundle | For a live install, dispatches one selected workflow step or performs the selected source operation |
| `pf retire` | Shows the ordered targets and retained resources, or rechecks a completed run | Executes the reviewed retirement and records each confirmed step |

## Prepare once

Before you start, do the following:

- Complete the installer guide from [Start with an unchanged release](README.md#1-start-with-an-unchanged-release) through "Rehearse before requesting a hosted change."
- Review current credits, quotas, and costs with the billing owner. Allow time for cleanup and billing delays.
- Keep a human administrator available even if CI fails. Credential expiry can't stop a running workflow or delete resources.

The following sections prepare the repository, the project, your workstation, and the run directory.

### Prepare the bootstrap repository

1. If you're an existing adopter, [incorporate the reviewed bootstrap pin](github.md#update-an-existing-private-bootstrap-repository) in the private repository before you start a new run.
2. Verify the private GitHub Team organization, the protected `main` branch of `platform-bootstrap`, the required checks, and the reader Apps.
3. Prepare the [keyless federation and workflow variables](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md) with `MANAGEMENT_AUTO_SYNC=false`.
4. Disable `management.yml` manually, and then wait for all runs to finish.
5. Record the original Actions restrictions.

### Confirm the project and state bucket

1. Confirm project ownership, region, zone, services, and billing link.
2. Confirm that access to the deployer and the state bucket was independently reviewed.
3. Use a private, versioned bucket with uniform access and enforced public access prevention.

Noncurrent management generations are allowed. An active state, active lock, unrelated object, or preexisting management resource blocks this procedure.

### Set up the operator workstation

1. Use the authenticated operator's GitHub CLI, Google Cloud CLI, and matching Application Default Credentials.
2. Install Helm 3.19.4 and `gke-gcloud-auth-plugin`.
3. Confirm that the operator can do the following:
   - Inventory all supported resources and inspect Kubernetes.
   - Perform the [specific access changes](access.md).
   - [Retire owned resources](retire-core.md).
   - Read Cloud Logging in the management project, which Google Kubernetes Engine (GKE) add-on verification requires. For the permission, see [Method: entries.list](https://docs.cloud.google.com/logging/docs/reference/v2/rest/v2/entries/list). The deployer needs no extra permission for this check.

Keep administrative credentials off CI and the cluster.

### Capture the baseline

1. Select a reviewed `PF_CONFIG` with no existing cluster IDs or production environment.
2. Choose a new private directory outside the sources. One directory corresponds to one attempt.
3. Capture the baseline and check the access status:

   ```bash
   RUN="$HOME/.config/platform-factory/runs/management-01"
   ./pf baseline --live --run-dir "$RUN" --json
   ./pf access --live --run-dir "$RUN" --stage status --json
   ```

4. Continue only if the result is clean.
5. Check group membership, inherited access, other projects, and external consumers separately.
6. Keep a secure copy of the receipts and the exact installation inputs.

The baseline binds the project number, protected head, workflow, Actions settings, release, profile, billing link, services, direct bucket and deployer Identity and Access Management (IAM) policies, project IAM, inventory, and state history. It describes the starting point. It can't certify that every initial permission is appropriate.

## Provision one stage at a time

Enable the protected management workflow, and allow only the pinned actions needed for the window. The installer leaves those GitHub settings under operator control. Follow [the identity check and component approvals](README.md#6-install-the-management-foundation-under-change-control). Each access preview and each workflow dispatch needs its own review. Before the next stage, wait for the job to complete and any lock to clear.

Complete these stages in order, and keep the evidence listed for each one:

1. Run the hosted `identity` check.

   Evidence: correct federation and state access.

2. Create the service accounts:
   1. Preview and approve [access stage `identities`](access.md#review-and-apply-each-transition).
   2. Preview and then apply `core-identities`.

   Evidence: three new accounts and matching numeric identities in state.

3. Install the core:
   1. Preview and approve `core` access.
   2. Before you apply `core`, start observing [both node pools](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md#verify-both-node-pools).
   3. Preview and then apply `core`.
   4. Check the private endpoint, caches, and network.

   Evidence: a record of Secure Boot and integrity monitoring on the short-lived node and its replacement, and the results of the endpoint, cache, and network checks.

4. Record the cluster ID:
   1. Read the immutable GKE ID independently.
   2. Update only `clusters.management`.
   3. Stage the profile again, with a separate directory for the updated bundle:

      ```bash
      BUNDLE="$RUN/with-cluster"
      ./pf install --directory "$BUNDLE"
      ./pf verify --directory "$BUNDLE"
      ```

   Pass the same `--directory` to subsequent install and verify commands, including `source-check`. Keep using the original `--run-dir` for access and retirement.

   Evidence: the original run directory, a fresh bundle, and a new plan digest.

5. Install the GitOps component:
   1. Review the [GKE inventory](retire-core.md#verify-gke-add-ons) in the `gitops` access preview, and then approve the grant.
   2. Preview and then apply the `gitops` component.
   3. Repeat the hosted preview.

   Evidence: a matching add-on receipt in `access.json`, a paused management root, healthy Argo CD pods, and no proposed changes on repeat.

6. Close the provisioning access:
   1. Disable the workflow, and then wait for all runs to finish.
   2. Restore the original Actions settings.
   3. Review and approve the `off` access stage, and then check the status.

   Evidence: no temporary direct project or account grants, and no active cache role.

7. Perform the [temporary source check](temporary-source.md) on the paused root. Leave sync off.

   Evidence: anonymous denial, the exact private revision, isolation, Secret removal, and independent token revocation.

If provisioning stops early, stop dispatches and complete stage 6. Use the `off` stage even after expiry. It can remove owned access with a stale state lock. State and cloud resources created outside the approved interval require separate reconciliation.

> **Warning:** Never force-unlock a bucket with an unresolved writer.

## Review cleanup and retention

Keep exclusive control until the final readback. Some Google Cloud deletes and Helm uninstalls identify targets by name. The installer rechecks ownership immediately before these requests, but another writer could still replace a resource.

Before you preview the retirement, do the following:

1. Finish the source check, and confirm that its temporary Secret was removed.
2. Verify that the cluster was never activated.
3. Stop all other writers.
4. Investigate unexpected resources, permissions, or workloads.

Choose one of the following state decisions for this run:

- `archive`: removes only the live core and GitOps objects, after cloud and trust verification. Each request uses the reviewed live [generation precondition](https://docs.cloud.google.com/storage/docs/request-preconditions) on a [versioned bucket](https://docs.cloud.google.com/storage/docs/object-versioning). The journal checks that every original generation remains present.
- `retain`: leaves stale state live for investigation. Prevent all applies until the state has been reconciled separately. You can't switch a completed retention decision by rerunning the same approval.

Check the access status and preview the retirement. This example sets the decision to `archive`:

```bash
DECISION=archive
./pf access --live --run-dir "$RUN" --stage status --json
./pf retire --live --run-dir "$RUN" --state "$DECISION" --json
```

Review the preview:

1. Inspect the project, immutable IDs, `managedAddons` evidence, order, state history, retained resources, and every action. Never expand the allowed namespace list manually or replace a saved inventory to make a preview pass.
2. Confirm that access is clean.
3. Set `RETIRE_DIGEST` manually to the reviewed approval for this exact list.

An approval digest detects a mismatch. It grants no provider access and can't authenticate its reviewer.

Execute the reviewed retirement, and then recheck the completed run:

```bash
./pf retire --live --run-dir "$RUN" --state "$DECISION" \
  --approve "${RETIRE_DIGEST:?Review the retirement preview first}" --json
./pf retire --live --run-dir "$RUN" --state "$DECISION" --json
```

Retirement removes the paused root before Argo CD, inspects the cluster again, and then retires only [verified cloud resources](retire-core.md#scope-and-order). It leaves the project, billing link, service agents, versioned bucket, underlying identity setup, and private repositories in place. It doesn't change Terraform protections or run `terraform destroy`.

## Resume and verify

If a request times out, do the following:

1. Read `$RUN/retirement.json`.
2. Wait for provider operations to settle.
3. Inspect the pending step.
4. Run the preview again. The installer reconciles only that pending step against the original list.
5. If all remaining identities and state match, use the same digest to resume.

A changed target, unexpected disappearance, or different history requires investigation. Preserve the receipts, and avoid starting a second run against the same resources.

If a service account deletion was interrupted, follow [the account recovery procedure](retire-core.md#resolve-an-interrupted-account-deletion). A pending account action might need additional readbacks before a preview succeeds.

Require `result=verified`, no remaining actions, a matching inventory, and the selected state outcome. The final checks compare 18 inventory categories, direct policies, expected service agent additions, retained billing linkage, services, protected bootstrap revision, federation, Actions settings, and state history.

Recheck access, review retained storage, and reconcile delayed charges separately. No installer result establishes zero spend or a completed independent adoption trial.

Record human time, interventions, failed attempts, and every step that required platform help. This management exercise prepares the [separate team handoff](README.md#8-hand-off-to-the-product-teams). Full acceptance still requires independent installation, two real teams, published builds, a deployed service, promotion, upgrade, and recovery.
