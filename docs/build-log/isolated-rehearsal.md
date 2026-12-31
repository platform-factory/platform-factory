# A second installation and a fresh development environment

December 13, 2026, Pacific time · [Earlier pilot](development-pilot.md) · [Acceptance criteria](README.md#results)

The operator started with a new management project, an empty workload folder, and a separate state bucket. The original development and staging selections stayed in place. One maintainer performed the run without independent approval.

## Management foundation

The test used an isolated private copy of [the management workflow](https://github.com/platform-factory/platform-bootstrap/blob/d160284b9149e8e60929700b1f3e7839605ac2c9/.github/workflows/management.yml), with trust restricted to the numeric organization and repository, exact workflow, `main` commit, and manual dispatch. An administrator prepared the project, billing, versioned state, federation, and grants. No workstation ran Terraform against this new state.

Two early identity exchanges failed before a successful exchange with the same binding. The first hosted apply created 12 resources. GKE then rejected attachment of the node account. An administrator granted the deployer access directly on the node and two controller accounts. The retry retained all 12 objects and created the remaining four. The GitOps apply created two Helm releases. Subsequent plans reported 16 and two unchanged managed resources respectively. The management cluster ran no Orders workload.

[Bootstrap #56](https://github.com/platform-factory/platform-bootstrap/pull/56) introduces an identity-only first step and a separate administrator command that compares cloud account IDs with Terraform state. Its read-only check passed against this state. This installation required an administrator correction. A [separate clean installation](clean-bootstrap.md) later verified the revised sequence.

## One workload environment request

Before [management #12](https://github.com/platform-factory/platform-management/pull/12), the operator checked the empty destination, prepared private settings, and selected the existing platform-owned Hello World release. An empty temporary Google Group was nested under the existing GKE security parent. The billing check found nine active links and could not establish the account ceiling. The operator started the [bounded registry watcher](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/scripts/registry_reader.py) with access to the existing workloads repository. That operator process is an explicit dependency. Neither proposed project existed at merge.

| Pacific time | Observation |
|---|---|
| 17:02:16 | The environment request merged. The management project selector kept the original pilot's two bootstrap roles empty. |
| 17:04:04 | The writer started. Config Connector created both projects, linked billing, enabled services, attached the Orders project to the Shared VPC, and prepared the cluster and node pool. |
| 17:19:09 | The writer finished. The watcher had added one reader for the verified node identity. |
| 17:19:10-17:22:09 | The installer retried transient endpoint denials, installed child Argo CD, and observed a healthy workload root. |
| 17:22:15 | The private check verified the selected digest, expected greeting and health response, and rejection of another image by server-side dry run. |
| 17:22:35-17:23:13 | The operator requested reconciliation of the same Git revision. Both hooks completed again. The registry check found the existing reader. |
| 17:23:23 | The private checks passed again with identical cloud and Kubernetes identities. |

The measured interval from merge to verified response was **19 minutes 59 seconds**. The comparison included both project numbers, cluster ID and creation time, network ID, node pool name, Orders namespace UID, both `Application` UIDs, pod UID, and running image ID. No downstream Terraform or manual repair of the handoff was required. The operator separately created data probes during provisioning. Those resources supplied no application dependencies. The run did not test every cloud quota, an unattended management installation, or independent team onboarding.

[Management #13](https://github.com/platform-factory/platform-management/pull/13) retired the hooks. Both installation roles were empty afterward. The child still served the original release.

## Authorization and data

- The cluster used the directory security parent. The temporary Orders group appeared in the intended IAM bindings and namespace `RoleBinding`. A synthetic subject with the group could read Orders pods. It could not read Secrets, create Deployments, or read Argo CD pods. Removing the group from the simulated subject denied Orders pod access. Nobody signed in as a real group member.
- Two temporary service accounts tested a Pub/Sub topic and subscription. The publisher could send but could not pull. The subscriber could pull and acknowledge the exact message but could not publish. A pull still worked shortly after the grant was removed. Subsequent pulls returned HTTP `403` while publication still succeeded.
- A separate PostgreSQL 16 Cloud SQL instance had private addressing and required encrypted connections. A restricted test pod verified the server CA. The writer inserted a marker. A second database role could read it, could not insert, and lost read access after revocation. The writer retained the marker. These operator-run database and messaging tests do not establish automated database grants for tenant workloads.

## Delivery and operations

[Required checks](https://github.com/platform-factory/platform-config/pull/70) now evaluate the selected Hello World manifests against admission and check the staging digest against its historical development selection. Independent owner approval is pending. The published [container template](https://github.com/platform-factory/template-container) matched the 12 reviewed starter files. The local onboarding trial blocked an unapproved request, generated one repository after simulated approval, and preserved developer edits on replay. The [worker recovery test](https://github.com/platform-factory/platform-domains/pull/9) restored a real SQLite backup with synthetic GitHub responses. Replay preserved the original repository ID and refused a replacement. The catalog keeps live registration off. GitHub recognized the platform team in the management and registry ownership files. The separate Orders team entry remained unresolved.

[Publication](https://github.com/platform-factory/hello-world/actions/runs/49190844726) built a new candidate using the [pinned signer](https://github.com/platform-factory/platform-workflows/pull/2). GitHub CLI verified its signed manifest against the registry, workflow, and source commit. A deliberately different source commit failed verification. The scan reported three medium OpenSSL findings. Neither environment selected that candidate. Signature verification at admission remains open.

The [local telemetry test](https://github.com/platform-factory/platform-config/pull/71) matched log and trace IDs and the successful HTTP metric for the same instance, release, environment, and namespace. The same data remained queryable after the sender stopped and the backend restarted. The [gateway test](https://github.com/platform-factory/edge-config/blob/main/fleet/private/kind.md) in a disposable cluster returned `200` for the approved request, `401` or `403` for invalid credentials, and `404` for the excluded method and path. It used synthetic credentials. A permanent gateway, external telemetry storage, and delivery to an on-call owner remain unverified.

## Recovery boundaries

The operator backed up the private database after withdrawing reader access, then inserted and confirmed a second row. The in-place restore ran from 17:22:58 to 17:35:46 Pacific time. At 17:35:56 the private client confirmed that only the original row remained and the former reader still received a permission denial. This exercise covered a small synthetic dataset on the same instance. Its duration provides no recovery guarantee for a larger database.

The operator saved both Argo CD root definitions, checked for cascading deletion, and recreated each root with automatic sync paused. The first comparison stopped because the API omitted an empty sync policy. After checking that difference, the operator restored each original specification and verified both roots were healthy. Only the workload root UID changed among the 11 child inventory fields. The private HTTP and admission checks passed again. Both clusters, the resource controllers, and their underlying infrastructure remained available during the root test. It did not replace a cluster or recover a region.

## Retirement and original pilot

The operator checked project numbers, creation times, and resource identities before removing this installation. First the request was retired and its writers were disabled. The operator removed the installer, group, folder, and billing grants, detached the temporary directory group, and deleted it. Both test clusters, the database, and the messaging resources were removed. The existing image repository's IAM bindings matched the original snapshot.

Detaching the Shared VPC initially failed because the provisioning account's folder grant had already been retired. The operator used a ten-minute network administration grant restricted to the disposable folder, detached its only service project, disabled the test host, and removed the grant. The folder policy again matched the saved bindings. Future rehearsals should plan for a separate retirement identity before disabling the provisioning identity.

By 17:43:55 Pacific time all three temporary projects and their workload folder reported `DELETE_REQUESTED`. None had an active billing link. Both temporary budgets were removed. A [project cost report](https://github.com/platform-factory/platform-management/pull/14) found no posted usage for the three IDs at the first check. Actual spend remains unknown. The private bootstrap repository was archived with Actions disabled and its deployment variables removed. Repository deletion required interactive authentication.

The original five projects remained active. A separate check found all three original clusters running and all eight Argo CD applications healthy and synced. Development and staging each returned the expected greeting and health response over private connections. Neither deployed digest changed.
