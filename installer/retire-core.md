# Management retirement ownership checks

The cloud stage of `pf retire` covers a disposable, isolated management installation. Keep the designated operator available until verification finishes. Use the same operator account, project, region, zone, and source release throughout the run. After provisioning, record the immutable management cluster ID. If the attempt stopped at the identity stage, retirement can proceed without a cluster ID.

## Requirements before approval

Meet all of these requirements before you approve a retirement:

- **Baseline.** Capture the baseline before you grant temporary access or dispatch the installation. The installer records the management project number, run ID, stable resource metadata, and hashes of individual project Identity and Access Management (IAM) grants. Existing unrelated resources must be preserved. Any preexisting management network, subnet, router, cluster, registry cache, managed account, or corresponding project grant blocks a new rehearsal.
- **Other writers.** Stop all writers, including any operator or automation that can create or replace cloud resources. Remove the deployer's temporary grants, and check account-level policies. Review any effective access in other projects, folders, billing accounts, or groups separately. The installer can't discover all cross-project consumers.
- **Operator access.** Keep the versioned state bucket accessible. Use the same protected Google Cloud CLI profile as the verified operator, and ordinary Google service endpoints. The operator needs permission to list, describe, and retire the owned resources, inspect user-managed service account keys, and remove the specific node and controller IAM bindings.
- **Action list.** Review the exact list that the preview returns. A full installation normally includes 15 cloud actions, in addition to Helm and any selected state archival.
- **Workload checks.** Complete the independent cluster workload and GitOps checks first. A successful inventory comparison alone can't authorize deletion of a live workload.
- **Exclusive control.** Keep exclusive administrative control. Google identifies some deletion targets by name. The installer checks ownership again immediately before submission, but concurrent changes to those resources can't be made atomic with the delete request.

## Verify GKE add-ons

After the management cluster is Ready, do the following to verify the Google Kubernetes Engine (GKE) add-ons:

1. Record the cluster's immutable ID, and restage the installation.
2. Before you install Helm releases, run the normal [GitOps access preview](access.md#review-and-apply-each-transition).

A cluster can briefly report `RUNNING` with no final pool. The preview checks the following:

- Only the `management` pool is running.
- Both Shielded VM options are enabled in the pool's configuration.
- The pool's nodes are Ready with private addresses.

These checks can't attest to the settings on a temporary VM that GKE has already removed.

The operator needs list access to nodes, namespaces, services, and workload controllers, plus ConfigMaps and service accounts in each supported add-on namespace.

The installer looks for the exact optional namespaces in the following table. It fails on unknown namespaces outside the existing system and installation sets.

| Add-on namespace | Permitted workload |
| --- | --- |
| `gke-managed-cim` | `kube-state-metrics` StatefulSet and its pod |
| `gke-managed-networking-dra-driver` | `networking-dra-driver` DaemonSet and its pods |
| `gke-managed-filestorecsi` | None |
| `gke-managed-volumepopulator` | None |

For these four namespaces, the installer checks the add-on manager's metadata. It also verifies the exact unique ID (UID) and creation timestamp against successful [GKE audit records](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/audit-logging) in the project, zone, and run window. The records must show a creation or initial patch by `system:addon-manager` within three seconds of namespace creation. Missing records, other principals, altered controllers, or extra Services block the operation.

Before you preview again, check the operator's `logging.logEntries.list` permission and allow for delivery delays. Investigate unresolved differences privately.

The access approval and retirement plan include the run-bound inventory. Each live inspection verifies namespace UIDs, supported object identities, ConfigMap content fingerprints, and controller specifications. Child pods can be replaced when the controller still matches by kind, name, and UID, and the expected container images, commands, and arguments match. Pod UIDs don't enter the digest. Receipts exclude raw ConfigMap contents and pod specs.

If an attempt stopped before GitOps, the retirement preview can capture the audited inventory itself. This fallback works only if there is no GitOps state from this run, no `argocd` namespace, and no managed releases. After GitOps starts, a missing original receipt blocks the fallback. The installer records an empty add-on set explicitly as `null`. Keep the original private journal until the final readback.

## Scope and order

The installer retires cloud resources in the following order, and matches ownership evidence for each group:

1. **Cluster.** The installer matches the project, zone, immutable ID, Terraform cluster path and DNS endpoint, available certificate authority (CA), management pool, and node identity. It retires this single cluster. GKE owns the node pool and its dependent resources, including the private control-plane endpoint subnet. The installer waits up to five additional minutes for residual GKE resources after control-plane deletion. It never issues direct deletes for individual instances, disks, or GKE-owned endpoint subnets.
2. **Network.** The installer matches the creation window and Terraform IDs or creation timestamps. It removes only the verified automatic Network Address Translation (NAT) configuration, the management router, its subnet, and the custom Virtual Private Cloud (VPC) network. Unrecognized attachments, additional NATs, and peerings stop retirement.
3. **Image caches.** The installer matches the full regional path, creation timestamp, remote Docker mode, and origin for each cache. Removing a cache removes the local cached copies. Source registries and the separate workload artifact project remain outside this operation.
4. **Identities.** The installer removes the exact unconditional project grants for the node account and the two Terraform-managed controller workload identity bindings. It matches all three service accounts to immutable IDs from Terraform. Unexpected bindings or user-managed keys stop deletion. Service account deletes use their numeric IDs.

Creation times must fall between the baseline and the reviewed stop time. The cleanup command remains available after the deadline. If an in-flight provisioning workflow created resources beyond that window, review them separately and retain the state until ownership has been reconciled.

## Resolve an interrupted account deletion

Check `pending`, `completed`, and `accountChecks` in the private retirement journal.

Before it submits a deletion, the installer checks for keys or grants and confirms that the expected email and numeric ID still refer to the same account. It records intent immediately before one request against the exact project and numeric ID. In either of the following cases, correct the problem, and then review the preview again:

- A precheck provably failed.
- The request got a definitive HTTP `400`, `401`, or `403` refusal, and the account is confirmed unchanged.

After a response or transport failure, the installer retries only reads. Both account lookups must return HTTP `404`, and a complete project list must omit both identities. The installer checks up to four times, waiting one, three, and six seconds between attempts. It preserves the sanitized response status and readback count. A changed identity stops the operation.

If the result is uncertain, do the following:

1. Keep the same run directory. After propagation, rerun the preview. The installer doesn't resubmit a pending deletion.
2. If the account persists, do the following:
   1. Inspect the [account audit history](https://docs.cloud.google.com/iam/docs/service-accounts-delete-undelete) by numeric ID.
   2. Ask the designated administrator to reconcile the approved action. Confirm ownership again before any manual action.
3. Resume with the original digest only after the remaining list is verified.

> **Warning:** Never edit the journal or delete a same-name replacement.

## Verify and resume

After each action, if a provider request failed or timed out, do the following:

1. Inspect the journal and live resources.
2. Allow pending operations to finish. A delayed control plane or endpoint subnet might take several minutes to disappear.
3. Preview the same run again.

The installer refuses replaced IDs, missing original resources, unrecognized dependencies, and new targets outside the approved list. Don't edit receipts or issue wildcard deletes.

The final comparison covers the following resources:

- GKE clusters
- Regional Artifact Registry repositories
- Service accounts
- Instances, managed instance groups, and templates
- Disks and snapshots
- Networks, subnets, routes, routers, and firewall rules
- Addresses, forwarding rules, backend services, and health checks
- Virtual private network (VPN) tunnels

It compares resource identities and selected stable metadata. It accepts only two additional unconditional project grants, for the exact Google-managed Artifact Registry and GKE node service agents derived from the project number. The installer reports and retains them. Other IAM drift blocks successful verification.

Verify the separate state, billing linkage, and service checks in the retirement result. The preserved bucket can still incur storage charges, and provider billing can lag. This inventory covers the supported management components. It doesn't audit every service or project in the organization.
