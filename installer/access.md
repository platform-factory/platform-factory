# Temporary management permissions

Use `pf access` from the operator workstation during a disposable management installation. Keep the existing identity administrator, keyless `pf-deployer`, private versioned state bucket, and protected bootstrap workflow.

The operator needs the following access:

- Identity and Access Management (IAM) policy read and write privileges on the management project and the three management service accounts
- Permission to create, read, and delete a project custom role
- Read access to the core state

Never give the GitHub worker the operator credentials.

## Capture the baseline

In the guide checkout, with the reviewed installation profile selected by `PF_CONFIG`, do the following:

1. Reserve a fresh private run directory outside Git.
2. Disable the management workflow.
3. Confirm that no run is in flight.

Then capture the baseline once, and check the access status:

```bash
RUN="$HOME/.config/platform-factory/runs/management-01"
./pf baseline --live --run-dir "$RUN"
./pf access --live --run-dir "$RUN" --stage status --json
```

The initial status should show `clean: true`. Resolve any conflicts before provisioning.

The `status` stage inspects only direct bindings on the project and the three named accounts. Review inherited and group-derived access separately. The deployer's existing federation and bucket permissions remain in place.

## Review and apply each transition

For each stage, do the following:

1. Set `STAGE` to one stage from the following table.
2. Preview the stage. Inspect `current`, `desired`, `changes`, `accounts`, `cachePermissions`, and `expires`.
3. Copy the displayed `approval` into `ACCESS_DIGEST` only after you review the requested changes. This authorization is separate from every [Terraform preview and apply](README.md#6-install-the-management-foundation-under-change-control).
4. Apply the stage with the approved digest.
5. Check the status.

The following commands show the sequence for the `identities` stage:

```bash
STAGE=identities
./pf access --live --run-dir "$RUN" --stage "$STAGE" --json
# Set ACCESS_DIGEST to the reviewed access approval for this stage.
./pf access --live --run-dir "$RUN" --stage "$STAGE" --approve "$ACCESS_DIGEST" --json
./pf access --live --run-dir "$RUN" --stage status --json
```

The following table lists when to run each stage and what the deployer gets:

| Stage | When to run it | Result for the deployer |
| --- | --- | --- |
| `identities` | Before the first `core-identities` preview and apply. | Project service account creator and viewer. |
| `core` | After `core-identities` succeeds and before the full `core` preview and apply. | Project network admin, Google Kubernetes Engine (GKE) cluster admin, service account viewer, restricted project IAM admin, and a custom cache creation role. On the node account, service account user. On each controller account, service account admin. |
| `gitops` | After `core` succeeds. Record the immutable GKE ID and restage the profile. Before it grants GKE administration, the access check verifies the DNS-only endpoint, final pool, protected node settings, Ready private nodes, and [GKE add-ons](retire-core.md#verify-gke-add-ons). | Removes the temporary account grants and replaces the project grants with GKE admin. The cache role definition stays unbound until cleanup. |
| `off` | After you disable the management workflow and wait for outstanding runs. Use this stage even if provisioning failed or the window expired. | Removes this run's temporary project and service account grants. Retires the unbound cache role. Closes the run to further grants. |

Follow these rules throughout the run:

- Enable the protected workflow for approved dispatches. The access command leaves GitHub workflow settings unchanged.
- Wait for each job and state lock to clear before you change stages.
- Use the same run directory for every stage.
- Keep `access.json` through retirement, including after `off`.
- Skip the legacy `bind-deployer.sh apply` step when you use temporary access.

The preview of the `gitops` stage includes `managedAddons`. The approval binds the observed inventory, and the installer persists that inventory with the grant intent. The core preflight verifies account identities and accepts either the matching expiring grants or the older direct grants.

### Boundaries

The temporary access has the following limits:

- **Bindings.** Each binding names only `pf-deployer`, carries the run-specific title `pf-install-RUN_ID`, and expires at `budget.stopAtUTC`. `RUN_ID` is the ID that the status output shows as `run`. New grants require the original approved window to remain open.
- **Role changes.** The project IAM admin [condition](https://docs.cloud.google.com/iam/docs/conditions-attribute-reference) limits role changes to `roles/container.defaultNodeServiceAccount` and `roles/artifactregistry.reader`. The deployer can assign either role to other principals. Treat the protected workflow as privileged.
- **Custom role.** The custom role `pfCache_RUN_ID` grants Artifact Registry repository create and get, project get and `getIamPolicy`, and service usage use. The operator [deletes the role](https://docs.cloud.google.com/iam/docs/reference/rest/v1/projects.roles/delete) through the approved `off` transition. Google retains the deleted definition temporarily.
- **Account checks.** Before it grants account permissions, the installer checks each [service account policy](https://docs.cloud.google.com/iam/docs/reference/rest/v1/projects.serviceAccounts/getIamPolicy) by immutable ID, and checks the email, project, and Terraform resource address against one core state generation.
- **Policy writes.** Writes preserve unrelated bindings and use [version 3 and etags](https://docs.cloud.google.com/iam/docs/allow-policies). The Terraform-owned node roles and Kubernetes workload identities remain until infrastructure retirement.
- **Digests.** A digest binds the stage, run, baseline, desired bindings, observed policy versions, and private journal. It can't authenticate an operator or sign a release. Protect the run directory as an operator record.

## Interrupted runs and cleanup

The installer records intent before the first write. The journal, `$RUN/access.json`, keeps a timestamped event for each approval, confirmed write, and fully verified stage. A timed-out request might have succeeded without a recorded response. Multi-resource changes are sequential and might be partially complete.

To recover from an interrupted run, do the following:

1. Inspect the output of `--stage status` and the journal. Compare `current` against `pending`, `lastVerified`, `completed`, and `customRoleActive`.
2. If necessary, wait for propagation.
3. Review a fresh preview of the same stage, or disable the workflow and request `off`.

If `conflicts` is nonempty, inspect the named policies privately. A role collision, changed condition, or unrelated direct grant needs independent review. The installer refuses new grants and preserves unrecognized bindings. Don't delete the journal or replace it with a new baseline. Use the original operator records to resolve ambiguity.

Expiration stops further use of the conditional bindings but leaves their entries in the policy.

Require `clean: true` before retirement. This value means that the installer found no remaining temporary grants, unrecognized direct deployer bindings, or active run-specific custom role on the inspected targets. It doesn't certify that the infrastructure is retired. Continue with the separate retirement preview and inventory verification.
