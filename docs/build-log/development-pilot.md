# Platform Factory's private Hello World trial

December 13, 2026 · [Tested layout](trial-layout.md) · [Architecture](../diagrams/management.md) · [Decision](../adr/0026-management-and-domain-boundaries.md)

One management cluster provisioned two workload clusters through Config Connector. Development and staging each ran their own Argo CD and a copy of the same .NET service in the Orders namespace. On both clusters, `GET /` returned HTTP `200` and `Hello, World!` through a loopback port-forward. The health endpoint returned HTTP `200` and `Healthy`.

This page records one operator’s observations. The linked GitHub runs cover the build and infrastructure checks. The Kubernetes and HTTP results were observed on the private clusters.

## Clean management bootstrap

**C-36 · HELD, scoped.** The [v0.2.0 management test](clean-bootstrap.md) started with an empty backend. A federated deployment account performed both hosted applies after the documented identity setup. The repeat plans preserved all 18 managed records. Operator preparation and the separate administrator grants remain required.

## Isolated follow-up

**C-36 · PARTIAL.** The [second management installation](isolated-rehearsal.md#management-foundation) used a federated hosted account for both Terraform roots from empty state. An administrator corrected direct service account permissions after the first attempt. Both repeat plans had zero changes. The [later clean installation](clean-bootstrap.md) verified the revised sequence without an unplanned repair.

**C-37 · HELD, scoped.** The [new development request and replay](isolated-rehearsal.md#one-workload-environment-request) reached a verified response without handoff corrections after the merge. Private settings, the approved fixture, and a running registry watcher were prerequisites. The earlier staging result below remains a failed attempt.

## What ran

This table describes the first development run. The [staging handoff](#staging-handoff) and [independent release test](#independent-releases) followed.

| Step | Evidence |
|---|---|
| Management | A local operator impersonated the deployment service account for the first apply. GitHub Actions then used short-lived federated credentials to repeat the [core plan](https://github.com/platform-factory/platform-bootstrap/actions/runs/49122946362) and [GitOps plan](https://github.com/platform-factory/platform-bootstrap/actions/runs/49123008725). All 16 managed resources and two Helm releases showed no changes. |
| Environment | The [management application](https://github.com/platform-factory/platform-management/tree/e45f5e7a4d67a445df7785c99a0ec104f6ebbefb/apps) submitted the projects, Shared VPC host, private network, cluster, and node pool. There was no downstream Terraform run. |
| Image | The [build and scan](https://github.com/platform-factory/hello-world/actions/runs/49122254568) published an immutable digest. OSV reported three OpenSSL findings scored 6.5, 5.9, and 5.3. The prototype gate blocks unscored findings and scores of 7 or higher. |
| Delivery | The [workload overlay](https://github.com/platform-factory/hello-world/tree/62e19eb1870f539a6b75b7f195ef7d6c6dbfde80/k8s/dev) and [platform release](https://github.com/platform-factory/platform-config/pull/54) agreed with the running image ID. A server-side dry run using an unapproved image was denied. The `Service` had no external IP. |
| Operations | The local Argo CD root and all four child applications reported `Synced` and `Healthy`. The private Collector accepted a synthetic metric, log, and span. Sealed Secrets validated a disposable encrypted sample without storing the sample on the cluster. |
| Replay | After the [access retry change](https://github.com/platform-factory/platform-management/pull/5), both management jobs finished again. The two project numbers, GKE cluster ID, namespace UID, root `Application` UID, and workload pod UID stayed the same. The [live checks](https://github.com/platform-factory/platform-config/blob/55195ea01cb7d6ac7ad30aa858e4a1700024f5b8/fleet/tests/live.sh) passed again. |

## Where manual intervention mattered

The first attempt did **not** meet the unattended environment test in [C-37](README.md#results). An operator corrected the [billing reference](https://github.com/platform-factory/platform-management/pull/2) on two pending declarations. A linked-project billing quota then blocked Orders. Its dedicated project was reserved without billing, team permissions, or a Shared VPC service attachment. The platform project hosted the shared network. An operator ran a separate [registry reader grant](https://github.com/platform-factory/platform-bootstrap/actions/runs/49124181303) for the development nodes. Initial installer requests received HTTP `403` before a retry succeeded with the same grant.

The platform team supplied the fixture. Only development was deployed in this first run. Independent domain-owner approval, a fully automated cold start, and database isolation remain open.

## Connecting Orders after the quota increase

On December 13, 2026, after Google increased the linked-project quota, an operator verified the existing Orders project number, parent folder, billing state, and management request fingerprint. Config Connector linked billing to the same project. The operator cleared the private reservation flag and requested a new management sync. The original installer expiry stayed in place.

The management jobs completed. All eight requested Orders APIs were enabled. Google Cloud showed the development platform as the Shared VPC host from Orders and listed Orders as a service project from the host. Enabling Compute Engine also created an unused default VPC in Orders. The operator verified that it had no workloads or connections and removed it, its four default firewall rules, and the default compute service account’s automatic Editor grant. A project IAM review found no direct grant to Hello World.

Both project numbers, the GKE cluster ID, the Orders namespace UID, the root `Application` UID, and the running pod UID matched the pre-change inventory. All five development applications were healthy and synced. The live checks verified both HTTP endpoints, the original image digest, and admission rejection of a different image. This completed the network attachment. The first run still required manual intervention, and no managed data was provisioned.

## Management credentials

**C-36 · PARTIAL.** On December 13 the hosted runner used GitHub federation to assume the dedicated `pf-deployer` service account. The [core apply](https://github.com/platform-factory/platform-bootstrap/actions/runs/49131170990) reported 16 unchanged management resources. The [GitOps apply](https://github.com/platform-factory/platform-bootstrap/actions/runs/49131270579) reported two unchanged Helm releases. Neither runner needed a user login or service account key. The first apply had already run under local impersonation, so this verifies a keyless repeat on an existing installation.

Management Argo CD watched [the environment declarations](https://github.com/platform-factory/platform-management/tree/3bcd4155ce0bc47349b777952444d5f0bc680880/apps). The Config Connector controller was ready. No Orders namespace existed on management. The two Terraform roots owned no workload cluster, environment project, or domain data resource.

## Staging handoff

**C-37 · UNSUPPORTED.** The first run needed the billing corrections above. The [staging request](https://github.com/platform-factory/platform-management/pull/7) used separate project IDs, disjoint ranges, and a second Shared VPC. Both projects had billing enabled. Google Cloud listed staging Orders as a service project of the staging host. Staging had one `Ready` node, private nodes, and a DNS control-plane endpoint with IP access disabled.

The staging writer started around 15:49 UTC on December 13. GKE created the cluster between 15:55:58 and 16:00:51 UTC. Config Connector replaced the initial node pool with the declared pool. A temporary installer grant became ready at 16:07:14. After initial HTTP `403` responses, the installer retried successfully with the same grant. At 16:10:23 the child had one healthy root, an empty Orders namespace, and typed admission policies. The handoff values matched the intended staging projects.

An operator separately verified and applied the [registry pull permission](https://github.com/platform-factory/platform-bootstrap/actions/runs/49130906205). The [staging release](https://github.com/platform-factory/platform-config/pull/62) then selected the original development image without rebuilding. By 16:11:18 both HTTP checks, the live digest check, and rejection of a different image had passed. The platform [retired the hooks](https://github.com/platform-factory/platform-management/pull/8), verified empty installer and writer roles, and removed the conditional installer grant. Neither child retained a Container Admin binding for that installer.

This took about 22 minutes from the writer starting to a verified response. Setup still involved private settings, a separate registry operation, and a release decision. There was no downstream Terraform run. Complete audit coverage and an itemized cloud bill were unavailable.

## Registration and access

**C-38 · NOT REACHED.** The platform supplied [Hello World](https://github.com/platform-factory/hello-world) as a fixture. Its GitHub repository ID was `1495124721`. The [registration worker](https://github.com/platform-factory/platform-domains/tree/7a22b412d42665c9b5ea6c116ec9c8c52d27f610/ops) passed local approval and replay tests. This run had no registration App installation, trusted persistent worker, or independently approved owner request. It cannot show that one real approval produces one bound repository.

A [separate Kubernetes authorization test](https://github.com/platform-factory/platform-config/pull/63) rendered the observer role and binding for a disposable namespace. A synthetic member could read pods and list deployments after the binding. The same user without membership could not read pods. Members could not read Secrets, create or delete pods, patch deployments, or read pods in Orders. The operator removed the test namespace. This tested Kubernetes roles only. No real team received cluster or Google Cloud access.

## Independent releases

**C-39 · HELD for the management Argo CD pause.** The operator stopped the management application controller at 16:12:11 UTC. Both installer roles were empty. The child Argo CD instances, Config Connector, the GKE control planes, GitHub, and Artifact Registry remained available. This tests independence from management delivery. It does not simulate losing the management project or cloud region.

| Observed in development, UTC | Git revision in Hello World | Running digest prefix | Result |
|---|---|---|---|
| 16:12:27, controller paused | `62e19eb` | `d3f647dfe5e8` | Original greeting and health passed |
| 16:13:33, [release](https://github.com/platform-factory/platform-config/pull/65) | `b669cf6` | `e636d55c5eaa` | Greeting and health passed with `X-Hello-Release: instrumented` on the greeting |
| 16:15:22, [rollback](https://github.com/platform-factory/platform-config/pull/66) | `62e19eb` | `d3f647dfe5e8` | Original digest restored and release header absent |

In each case the operator compared the full image ID, application revision, repository ID, service account, and Orders project placement. The workload stayed in the platform-owned fixture. The wrong-image dry run failed and the private proxy checks passed after both changes. Staging kept its original pod UID, image, `Application` UID, `k8s/staging` overlay, and revision `606d30e`. Its project numbers, network ID, GKE ID, and creation time were unchanged. The management controller was restored and `Ready` by 16:16:07 UTC.

The [second build](https://github.com/platform-factory/hello-world/actions/runs/49129696141) used the main-branch tag `cca56b3e26d0-20261213T154542Z`. The collector reported 51 log records, 15 metric data points, and three spans by 16:14:17. The application logged three greeting requests in the same interval. The original release had no application exporter. The collector used its basic debug output. Aggregate counts demonstrate ingestion only. There was no durable backend, trace-level attribution, or owner notification test.

After recovery the [final development release](https://github.com/platform-factory/platform-config/pull/67) enabled instrumentation again. Staging retained the original digest. Both development project numbers, the cluster ID, the Orders namespace UID, and the root `Application` UID matched the initial inventory. Only the workload pod changed in that inventory.

## Shared storage

**C-40 · HELD for the bucket test.** A [disposable probe](https://github.com/platform-factory/platform-domains/blob/c0252fb23b6b76d0dea385fa50c0598862b58ada/resources/PROBE.md) used Config Connector to create a private Cloud Storage bucket in the development Orders project. Two Kubernetes service accounts in one test namespace received different direct Workload Identity grants. A second namespace represented another domain and used the same service account name as the reader.

| Operation | Before withdrawing the reader | After withdrawal |
|---|---|---|
| Writer reads the marker it created | `200` | `200`, same object generation |
| Reader fetches the marker | `200` | `403` |
| Reader attempts a conditional write | `403` | No further write attempted |
| Other namespace fetches the marker | `403` | `403` |

The writer created the marker once. Revocation preserved the object, its generation, and the writer's access. The operator then retired the test grants, namespaces, marker, and bucket. Storage retention can outlast deletion. Hello World received no data permissions. The test covers namespace identity and Cloud Storage IAM. It does not establish database privileges, SQL sharing, or isolation between two independently registered teams.

## Private traffic

The [development proxy](https://github.com/platform-factory/edge-config/pull/23) used standalone Envoy, a private certificate, and synthetic JWTs. A [separate integration test](https://github.com/platform-factory/edge-config/pull/24) ran the kgateway controller twice in disposable kind clusters with a synthetic Orders responder. In both setups a valid authenticated request to `GET /` returned `200`. A missing token, invalid signature, wrong issuer, and expired token returned `401`. The wrong audience returned `403`. Authenticated `POST /` and `GET /healthz` returned `404`. The health endpoint remained accessible through the private `Service`.

The tested kgateway chart requests cluster-wide `Secret` reads. Those permissions were confined to the disposable clusters. There was no public DNS record, external listener, Cloud Armor policy, or real identity provider in this trial. After the final test the operator removed the temporary development proxy, ingress exception, synthetic TLS `Secret`, and test namespace.

The [Istio experiment](https://github.com/platform-factory/platform-config/pull/61) used an isolated copy of the approved image on development. The first controller attempt lacked Gateway discovery. A read-only rule in the test namespace fixed startup. The proxy certificates identified three distinct service accounts. Strict mTLS allowed the approved caller (`200`), rejected a different authenticated identity (`403`), and closed a plaintext connection before an HTTP response. The operator removed both temporary namespaces, the test roles, and 15 unused test CRDs. The ordinary Orders pod ran without a mesh sidecar.

## Container jobs

In [development admission checks](https://github.com/platform-factory/platform-config/pull/64), GKE accepted three server-side dry runs for a worker `Deployment`, a `Job`, and a `CronJob`. Changing the approved image or adding a `Secret` reference failed for each profile. Those dry runs executed no workloads. The operator removed the six temporary policy and binding objects and the namespace.

### Scheduled execution

At 16:24 UTC on December 13, a separate operator test scheduled one `CronJob` on development. The operator rendered the [batch rules](https://github.com/platform-factory/platform-config/blob/433067b77a20221fc78aa2a160d5b083bea03251/fleet/dev/templates/_batch.tpl) for a disposable namespace. The namespace denied ingress and egress, limited the test to one pod, and had no application data grants. The test used a service account with token mounting disabled. A direct `Job` under the scheduled identity and a `CronJob` allowing overlap were both rejected before the valid schedule was submitted.

The controller created a `Job`, which created one pod. The test verified both owner UIDs, the running image digest, and exit code `0`. The approved development image ran `dotnet --list-runtimes` and reported ASP.NET Core and .NET Core 10.0.16. The operator removed the `CronJob`, temporary batch policies, bindings, and namespace.

This verifies scheduling and completion with the tested GKE controller. The fixed diagnostic command was an operator fixture. The normal workload release path, the Orders application, and its service account were unchanged. This run did not test a tenant's batch release through Argo CD.
