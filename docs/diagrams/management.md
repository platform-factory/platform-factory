# How management builds an environment

A team can release a new version of its application without rebuilding its cluster. Platform Factory separates the work of **creating an environment** from the work of **deploying into it**. On Google Cloud, a management cluster handles the first job. Each workload cluster runs its own Argo CD for the second.

[Security controls](../security.md) · [Architecture decision](../adr/0026-management-and-domain-boundaries.md) · [Follow a release](../design/workload-delivery.md) · [Pilot observations](../build-log/development-pilot.md#independent-releases)

## Who does what

The [tested layout](../build-log/trial-layout.md) shows the projects, networks and clusters in the earlier three-cluster trial, before [production was added](../build-log/live-run.md#the-clusters). This sequence follows one environment from bootstrap through the first release. Development, staging and production repeat the same steps with different settings.

```mermaid
sequenceDiagram
    participant T as Management Terraform
    participant M as Management Argo CD
    participant K as Config Connector for environments
    participant C as Config Connector for access
    participant E as Workload environment
    participant L as Local Argo CD
    participant F as GitHub repositories and releases
    participant R as Artifact Registry
    T->>M: Install management root
    M->>C: Administrator syncs two folders of platform-access
    M->>K: Writer checks for the two machine grants, then submits projects and network
    K->>E: Create the projects, network and machine account
    C->>E: Give the machine account its two roles
    C->>R: Let the machine account download service images
    M->>K: Writer waits for the two roles, then submits GKE
    K->>E: Create the cluster and reconcile cloud resources
    E-->>M: Installer verifies readiness and identity
    M->>L: Installer seeds local root
    Note over M,L: Retire temporary bootstrap access
    L->>F: Read the fleet chart at a pinned commit
    L->>E: Apply domains and rules
    loop Each new service file or release
        L->>F: Read the service files on main in platform-apps
        L->>F: Read the chart for service files, at a pinned commit in platform-config
        L->>F: Read the environment folder in the workload repository
        L->>F: Download the workload chart version that folder names
        L->>E: Apply the service's identity, limits and workload
        E->>R: Pull the image that folder names
    end
```

The [development](https://github.com/platform-factory/platform-management/blob/main/apps/files/dev.json), [staging](https://github.com/platform-factory/platform-management/blob/main/apps/files/staging.json) and [production](https://github.com/platform-factory/platform-management/blob/main/apps/files/prod.json) declarations select different network ranges and clusters. The [Orders registration](https://github.com/platform-factory/platform-domains/blob/main/domains/orders/domain.yaml) allows all three environments. The registry is shared by the pilot. [platform-access](https://github.com/platform-factory/platform-access/tree/main/images) lists which clusters may download from it. A node’s ability to pull an image grants the application no access to Orders data.

## Follow the changes

1. An administrator establishes deployment trust and protects the state bucket. The two [Terraform roots](https://github.com/platform-factory/platform-bootstrap/tree/main/management) create the management foundation and install Argo CD with its first Application. Before the first sync, an owner also runs a third, [`management/admin`](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#owner-only-access), with their own login. It records what only an owner may change, and creates the identity `pf-platform-access`.
2. Management Argo CD reads [platform-management](https://github.com/platform-factory/platform-management). This also starts a second Config Connector controller, which handles only the namespace `platform-access`, as the Google identity `pf-platform-access`. It applies what the environments' machines may do. An administrator syncs two folders of [platform-access](https://github.com/platform-factory/platform-access) to it, each at an exact merged commit: the new environment's own, and `images`. Their grants show an error until the environment's machine account exists, then turn Ready by themselves.
3. The writer checks the pinned Orders file, and that the environment's two machine grants are there. It submits project, network and cluster declarations, and waits for those two grants before the cluster. The first Config Connector controller reconciles those declarations from the management cluster, as `pf-management-kcc`.
4. A [temporary installer](https://github.com/platform-factory/platform-management/blob/main/scripts/installer-window.md) seeds Argo CD and its `workload-root` in the target cluster. Management supplies the environment, platform project and approved domains. After handoff, retiring the bootstrap jobs leaves the infrastructure under reconciliation.
5. Local Argo CD reads [the shared fleet chart](https://github.com/platform-factory/platform-config/tree/main/fleet) and the selected environment’s values. From these it creates the domain baseline. The chart stays at one commit until an administrator moves it.
6. Local Argo CD also reads the [service files](../design/workload-delivery.md#add-a-service) on `main` in [platform-apps](https://github.com/platform-factory/platform-apps). For each one in an approved domain, a [small chart](https://github.com/platform-factory/platform-config/tree/main/fleet/service) at a reviewed commit creates the service's identity, its limits and an Application that deploys it. The workload repository names the image and the version of the [workload chart](https://github.com/platform-factory/platform-blueprints). [Follow a release](../design/workload-delivery.md#how-a-release-moves).

<a name="what-the-example-covers"></a>

## What the boundary means

A domain groups workloads owned by one team. In each approved environment those workloads share a namespace and resource project. Each workload gets its own repository, release and Kubernetes service account. The platform can grant each consumer different access to a shared resource. A namespace name alone cannot identify which workload changed. [See how team access works](../design/workload-delivery.md#connect-people-to-a-domain) for the Google Group and GitHub team mappings.

**On the management cluster, Config Connector uses two Google identities, one to build environments and one to apply access.** The split limits mistakes. It does not contain a takeover, because whoever controls the management cluster can act as both. [ADR-0034](../adr/0034-machine-access-in-one-repository.md) has the reasons and the limits.

The [staging handoff](https://github.com/platform-factory/platform-management/pull/8) retired the bootstrap jobs. The [staging release](https://github.com/platform-factory/platform-config/pull/62) selected an image independently of the development revision. In that trial, development also installed an OpenTelemetry Collector and Sealed Secrets under a separate controller pin.

The [development release and rollback](../build-log/development-pilot.md#independent-releases) continued while the management Argo CD application controller was paused. The local controllers still needed Git access, and the registry in the management project remained available. A change to the shared fleet chart reaches a cluster only when an administrator moves that cluster to the new commit. A merge in platform-apps reaches every environment that the file lists, production included, within minutes.

The [development run](../build-log/development-pilot.md) verified private HTTP responses, admission rejection of a different image and a replay that preserved resource identities. The operator also [verified the Orders attachment](../build-log/development-pilot.md#connecting-orders-after-the-quota-increase) after a billing delay. Hello World is a platform-owned test with no data permissions. See the [evidence guide](../build-log/README.md#management-and-domain-trial) for the scope of the separate experiments.
