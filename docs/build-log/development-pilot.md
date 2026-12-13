# A private Hello World deployment on two GKE clusters

13 December 2026 · [Architecture](../diagrams/management.md) · [Decision](../adr/0026-management-and-domain-boundaries.md)

Management provisioned a development cluster through Config Connector. Argo CD inside development deployed a single .NET service to the Orders namespace. Through a loopback port-forward, `GET /` returned HTTP 200 and `Hello, World!`. The health endpoint returned HTTP 200 and `Healthy`.

This page records one operator’s observations. The linked GitHub runs cover the build and infrastructure checks. The Kubernetes and HTTP results were observed on the private clusters.

## What ran

| Step | Evidence |
|---|---|
| Management | A local operator impersonated the deployment service account for the first apply. GitHub Actions then used short-lived federated credentials to repeat the [core plan](https://github.com/platform-factory/platform-bootstrap/actions/runs/49122946362) and [GitOps plan](https://github.com/platform-factory/platform-bootstrap/actions/runs/49123008725). All 16 managed resources and two Helm releases showed no changes. |
| Environment | The [management application](https://github.com/platform-factory/platform-management/tree/e45f5e7a4d67a445df7785c99a0ec104f6ebbefb/apps) submitted the projects, Shared VPC host, private network, cluster and node pool. There was no downstream Terraform run. |
| Image | The [build and scan](https://github.com/platform-factory/hello-world/actions/runs/49122254568) published an immutable digest. OSV reported three OpenSSL findings scored 6.5, 5.9 and 5.3. The prototype gate blocks unscored findings and scores of 7 or higher. |
| Delivery | The [workload overlay](https://github.com/platform-factory/hello-world/tree/62e19eb1870f539a6b75b7f195ef7d6c6dbfde80/k8s/dev) and [platform release](https://github.com/platform-factory/platform-config/pull/54) agreed with the running image ID. A server-side dry run using an unapproved image was denied. The Service had no external IP. |
| Operations | The local Argo CD root and all four child applications reported Synced and Healthy. The private Collector accepted a synthetic metric, log and span. Sealed Secrets validated a disposable encrypted sample without storing the sample on the cluster. |
| Replay | After the [access retry change](https://github.com/platform-factory/platform-management/pull/5), both management jobs finished again. The two project numbers, GKE cluster ID, namespace UID, root Application UID and workload pod UID stayed the same. The [live checks](https://github.com/platform-factory/platform-config/blob/55195ea01cb7d6ac7ad30aa858e4a1700024f5b8/fleet/tests/live.sh) passed again. |

## Where manual intervention mattered

The first attempt did **not** meet the unattended environment test in [C-37](claims-register.md). An operator corrected the [billing reference](https://github.com/platform-factory/platform-management/pull/2) on two pending declarations. A linked-project billing quota then blocked Orders. Its dedicated project was reserved without billing, team permissions or a Shared VPC service attachment. The platform project hosted the shared network. An operator ran a separate [registry reader grant](https://github.com/platform-factory/platform-bootstrap/actions/runs/49124181303) for the development nodes. Initial installer requests received HTTP 403 before a retry succeeded with the same grant.

The platform team supplied the fixture. This run does not establish independent domain-owner approval, a fully automated cold start, application telemetry export, failover during management downtime or database isolation. Those need separate evidence. Only development was deployed.

## Connecting Orders after the quota increase

On 13 December 2026, after Google increased the linked-project quota, an operator verified the existing Orders project number, parent folder, billing state and management request fingerprint. Config Connector linked billing to the same project. The operator cleared the private reservation flag and requested a new management sync. The original installer expiry stayed in place.

The management jobs completed. All eight requested Orders APIs were enabled. Google Cloud showed the development platform as the Shared VPC host from Orders and listed Orders as a service project from the host. Enabling Compute Engine also created an unused default VPC in Orders. The operator verified that it had no workloads or connections and removed it, its four default firewall rules and the default compute service account’s automatic Editor grant. A project IAM review found no direct grant to Hello World.

Both project numbers, the GKE cluster ID, the Orders namespace UID, the root Application UID and the running pod UID matched the pre-change inventory. All five development applications were healthy and synced. The live checks verified both HTTP endpoints, the original image digest and admission rejection of a different image. This completed the network attachment. The first run still required manual intervention, and no managed data was provisioned.
