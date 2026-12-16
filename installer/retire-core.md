# Management retirement ownership checks

The cloud stage of `pf retire` covers a **disposable, isolated management installation**. Keep the designated operator available until verification finishes. Use the same operator account, project, region, zone and source release throughout the run. Record the immutable management cluster ID after provisioning. If the attempt stopped at the identity stage, retirement can proceed without a cluster ID.

## Before approval

- Capture the baseline **before** granting temporary access or dispatching installation. The installer records the management project number, run ID, stable resource metadata and hashes of individual project IAM grants. Existing unrelated resources must be preserved. Any preexisting management network, subnet, router, cluster, registry cache, managed account or corresponding project grant blocks a new rehearsal.
- Stop all writers, including any operator or automation able to create or replace cloud resources. Remove the deployer's temporary grants and check account-level policies. Review any effective access in other projects, folders, billing accounts or groups separately. The installer cannot discover all cross-project consumers.
- Keep the versioned state bucket accessible. Use the same protected CLI profile as the verified operator and ordinary Google service endpoints. The operator needs permission to list, describe and retire the owned resources, inspect user-managed service account keys, and remove the specific node and controller IAM bindings. Review the exact list returned by the preview. A full installation normally includes 15 cloud actions, in addition to Helm and any selected state archival.
- Complete the independent cluster workload and GitOps checks first. A successful inventory comparison alone cannot authorize deletion of a live workload. Keep exclusive administrative control. Google identifies some deletion targets by name. Ownership is checked again immediately before submission, but concurrent changes to those resources cannot be made atomic with the delete request.

## Verify GKE add-ons

After the management cluster is Ready, record its immutable ID and restage the installation. Run the normal [GitOps access preview](access.md#review-and-apply-each-transition) before installing Helm releases. A cluster can briefly report `RUNNING` with no final pool. The preview checks that only the `management` pool is running, both Shielded VM options are enabled in its configuration, and its nodes are Ready with private addresses. This cannot attest to the settings on a temporary VM that GKE has already removed.

The operator needs list access to nodes, namespaces, services and workload controllers, plus ConfigMaps and service accounts in each supported add-on namespace. The installer looks for these exact optional namespaces and fails on unknown namespaces outside the existing system and installation sets.

| Add-on namespace | Permitted workload |
| --- | --- |
| `gke-managed-cim` | `kube-state-metrics` StatefulSet and its pod |
| `gke-managed-networking-dra-driver` | `networking-dra-driver` DaemonSet and its pods |
| `gke-managed-filestorecsi` | None |
| `gke-managed-volumepopulator` | None |

For these four namespaces, the installer checks the add-on manager's metadata and verifies the exact UID and creation timestamp against successful [GKE audit records](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/audit-logging) in the project, zone and run window. A creation or initial patch by `system:addon-manager` must be recorded within three seconds of namespace creation. Missing records, other principals, altered controllers or extra Services block the operation. Check the operator's `logging.logEntries.list` permission and allow for delivery delays before previewing again. Investigate unresolved differences privately.

The access approval and retirement plan include the run-bound inventory. Each live inspection verifies namespace UIDs, supported object identities, ConfigMap content fingerprints and controller specifications. Child pods can be replaced when the controller still matches by kind, name and UID and the expected container images, commands and arguments match. Pod UIDs do not enter the digest. Receipts exclude raw ConfigMap contents and pod specs.

For an attempt stopped before GitOps, the retirement preview can capture the audited inventory itself if there is no GitOps state from this run, no `argocd` namespace and no managed releases. Once GitOps starts, a missing original receipt blocks that fallback. An empty add-on set is recorded explicitly as `null`. Keep the original private journal until the final readback.

## Scope and order

| Step | Ownership evidence and action |
| --- | --- |
| Cluster | Match the project, zone, immutable ID, Terraform cluster path and DNS endpoint, available CA, management pool and node identity. Retire this single cluster. GKE owns the node pool and its dependent resources, including the private control-plane endpoint subnet. The installer waits up to five additional minutes for residual GKE resources after control-plane deletion. It never issues direct deletes for individual instances, disks or GKE-owned endpoint subnets. |
| Network | Match the creation window and Terraform IDs or creation timestamps. Remove only the verified automatic NAT, the management router, its subnet and the custom VPC. Unrecognized attachments, additional NATs and peerings stop retirement. |
| Image caches | Match the full regional path, creation timestamp, remote Docker mode and origin for each cache. Removing a cache removes the local cached copies. Source registries and the separate workload artifact project remain outside this operation. |
| Identities | Remove the exact unconditional project grants for the node account and the two Terraform-managed controller workload identity bindings. Match all three service accounts to immutable IDs from Terraform. Unexpected bindings or user-managed keys stop deletion. Service account deletes use their numeric IDs. |

Creation times must fall between the baseline and the reviewed stop time. The cleanup command remains available after the deadline. If an in-flight provisioning workflow created resources beyond that window, review them separately and retain the state until ownership has been reconciled.

## Resolve an interrupted account deletion

Check `pending`, `completed` and `accountChecks` in the private retirement journal. Before submitting a deletion the installer checks for keys or grants and confirms that the expected email and numeric ID still refer to the same account. It records intent immediately before one request against the exact project and numeric ID. A proven precheck failure or a definitive HTTP 400, 401 or 403 refusal with a confirmed unchanged account allows review after the problem is corrected.

After a response or transport failure, only reads are retried. Both account lookups must return HTTP 404 and a complete project list must omit both identities. The installer checks up to four times, waiting one, three and six seconds between attempts. It preserves the sanitized response status and readback count. A changed identity stops the operation.

If the result is uncertain, keep the same run directory and rerun the preview after propagation. The installer will not resubmit a pending deletion. If the account persists, inspect the [account audit history](https://docs.cloud.google.com/iam/docs/service-accounts-delete-undelete) by numeric ID and ask the designated administrator to reconcile the approved action. Confirm ownership again before any manual action. Never edit the journal or delete a same-name replacement. Only resume with the original digest after the remaining list is verified.

## Verify and resume

After each action, inspect the journal and live resources if a provider request fails or times out. Allow pending operations to finish and preview the same run again. A delayed control plane or endpoint subnet may take several minutes to disappear. The installer refuses replaced IDs, missing original resources, unrecognized dependencies and new targets outside the approved list. Do not edit receipts or issue wildcard deletes.

The final comparison covers GKE clusters, regional Artifact Registry repositories, service accounts, instances, disks, addresses, forwarding rules, networks, subnets, firewall rules, routers, managed instance groups, templates, snapshots, routes, backend services, health checks and VPN tunnels. It compares resource identities and selected stable metadata. Only two additional unconditional project grants are accepted, for the exact Google-managed Artifact Registry and GKE node service agents derived from the project number. They are reported and retained. Other IAM drift blocks successful verification.

Verify the separate state, billing linkage and service checks in the retirement result. The preserved bucket can still incur storage charges, and provider billing can lag. This inventory covers the supported management components. It does not audit every service or project in the organization.
