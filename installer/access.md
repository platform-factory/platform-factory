# Temporary management permissions

Use `pf access` from the **operator workstation** during a disposable management installation. Keep the existing identity administrator, keyless `pf-deployer`, private versioned state bucket and protected bootstrap workflow. The operator needs IAM policy read and write privileges on the management project and the three management service accounts, permission to create, read and delete a project custom role, and read access to the core state. Never give the GitHub worker the operator credentials.

Start in the guide checkout with the reviewed installation profile selected by `PF_CONFIG`. Reserve a fresh private run directory outside Git. Disable the management workflow, confirm no run is in flight, then capture the baseline once.

```sh
RUN="$HOME/.config/platform-factory/runs/management-01"
./pf baseline --live --run-dir "$RUN"
./pf access --live --run-dir "$RUN" --stage status --json
```

The initial status should show `clean: true`. Resolve any conflicts before provisioning. Status inspects only direct bindings on the project and the three named accounts. Review inherited and group-derived access separately. The deployer's existing federation and bucket permissions remain in place.

## Review and apply each transition

Set `STAGE` to a single row from the table below. Inspect `current`, `desired`, `changes`, `accounts`, `cachePermissions` and `expires`. Copy the displayed `approval` into `ACCESS_DIGEST` only after reviewing the requested changes. This authorization is separate from every [Terraform preview and apply](README.md#6-install-the-management-foundation-under-change-control).

```sh
STAGE=identities
./pf access --live --run-dir "$RUN" --stage "$STAGE" --json
# Set ACCESS_DIGEST to the reviewed access approval for this stage.
./pf access --live --run-dir "$RUN" --stage "$STAGE" --approve "$ACCESS_DIGEST" --json
./pf access --live --run-dir "$RUN" --stage status --json
```

| Stage | When to run it | Result for the deployer |
| --- | --- | --- |
| `identities` | Before the first `core-identities` preview and apply | Project service account creator and viewer. |
| `core` | After `core-identities` succeeds and before the full `core` preview and apply | Project network admin, GKE cluster admin, service account viewer, restricted project IAM admin and a custom cache creation role. On the node account, service account user. On each controller account, service account admin. |
| `gitops` | After `core` succeeds. Record the immutable GKE ID and restage the profile. The access check verifies the DNS-only endpoint, final pool, protected node settings, Ready private nodes and [GKE add-ons](retire-core.md#verify-gke-add-ons) before granting GKE administration. | Removes the temporary account grants and replaces the project grants with GKE admin. The cache role definition stays unbound until cleanup. |
| `off` | Disable the management workflow and wait for outstanding runs. Use this stage even if provisioning failed or the window expired. | Removes this run's temporary project and service account grants. Retires the unbound cache role. Closes the run to further grants. |

The access command leaves GitHub workflow settings unchanged. Enable the protected workflow for approved dispatches. Wait for each job and state lock to clear before changing stages. Use the same directory throughout the run. The GitOps preview includes `managedAddons`. The approval binds the observed inventory, and the installer persists that inventory with the grant intent. Keep `access.json` through retirement, including after `off`. Skip the legacy `bind-deployer.sh apply` step when using temporary access. The core preflight verifies account identities and accepts either the matching expiring grants or the older direct grants.

### Boundaries

- Each binding names only `pf-deployer`, carries the run-specific title `pf-install-<run ID>` and expires at `budget.stopAtUTC`. New grants require the original approved window to remain open. The project IAM admin [condition](https://docs.cloud.google.com/iam/docs/conditions-attribute-reference) limits role changes to `roles/container.defaultNodeServiceAccount` and `roles/artifactregistry.reader`. The deployer can assign either role to other principals. Treat the protected workflow as privileged.
- The custom role `pfCache_<run ID>` grants Artifact Registry repository create and get, project get and getIamPolicy, and service usage use. The operator [deletes the role](https://docs.cloud.google.com/iam/docs/reference/rest/v1/projects.roles/delete) through the approved `off` transition. Google retains the deleted definition temporarily.
- The installer checks each [service account policy](https://docs.cloud.google.com/iam/docs/reference/rest/v1/projects.serviceAccounts/getIamPolicy) by immutable ID and checks the email, project and Terraform resource address against one core state generation before granting account permissions. Writes preserve unrelated bindings and use [version 3 and etags](https://docs.cloud.google.com/iam/docs/allow-policies). The Terraform-owned node roles and Kubernetes workload identities remain until infrastructure retirement.
- A digest binds the stage, run, baseline, desired bindings, observed policy versions and private journal. Protect the run directory as an operator record. A digest cannot authenticate an operator or sign a release.

## Interrupted runs and cleanup

Inspect `--stage status` and `$RUN/access.json`. The installer records intent before the first write. The journal keeps a timestamped event for each approval, confirmed write and fully verified stage. A timed-out request might have succeeded without a recorded response. Compare `current` against `pending`, `lastVerified`, `completed` and `customRoleActive`. Wait for propagation if necessary, then review a fresh preview of the same stage, or disable the workflow and request `off`. Multi-resource changes are sequential and may be partially complete.

If `conflicts` is nonempty, inspect the named policies privately. A role collision, changed condition or unrelated direct grant needs independent review. The installer refuses new grants and preserves unrecognized bindings. Do not delete the journal or replace it with a new baseline. Use the original operator records to resolve ambiguity. Expiration stops further use of the conditional bindings but leaves their entries in the policy.

Require `clean: true` before retirement. This means the installer found no remaining temporary grants, unrecognized direct deployer bindings or active run-specific custom role on the inspected targets. It does not certify that the infrastructure is retired. Continue with the separate retirement preview and inventory verification.
