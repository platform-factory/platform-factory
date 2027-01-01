# How management builds an environment

A team can release a new version of its application without rebuilding its cluster. Platform Factory separates the work of creating an environment from the work of deploying into it. On Google Cloud, a management cluster handles the first job. For the second, each workload cluster on Google Kubernetes Engine (GKE) runs its own Argo CD.

[Security controls](../security.md) · [Architecture decision](../adr/0026-management-and-domain-boundaries.md) · [Follow a release](../design/workload-delivery.md) · [Pilot observations](../build-log/development-pilot.md#independent-releases)

## How it fits together

Each environment has its own cluster, network, and projects, so a person can have access to one without getting the others. The following diagram shows where they sit in a Google Cloud organization. To read the small text, select the picture.

![Google Cloud projects, networks, and clusters for management, development, staging, production, and two shared environments.](google-cloud-layout.png)

## How requests and changes reach production

A visitor comes in through one public gateway. A change comes in through Git. The following diagram follows both paths to [Hello World](https://github.com/platform-factory/hello-world), the example service:

![Two paths to Hello World: a visitor through Cloudflare and the load balancer, and a change through GitHub and Argo CD.](production.png)

Cloudflare is one way to make visitors sign in, and a fork can use another. For more information, see [Cloudflare in front of production](../adr/0029-cloudflare-in-front-of-production.md).

## Who does what

The [tested layout](../build-log/trial-layout.md) shows the projects, networks, and clusters in the earlier three-cluster trial, before [production was added](../build-log/live-run.md#the-clusters). The following diagram shows the current design, for one application environment. It runs from the management installation to service releases. The same provisioning steps also apply to the two [shared environments](../adr/0038-two-shared-services-environments.md).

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
    M->>K: Administrator syncs the environment's network folder
    M->>C: Administrator syncs only the environment's machine grants
    Note over M,C: Leave access-images unsynced
    Note over M,K: Administrator activates the environment request
    M->>K: Writer checks for the network and the two machine grants, then submits projects
    K->>E: Create the projects and machine account, then the network
    C->>E: Give the machine account its two roles
    par Registry access
        Note over M,E: Administrator verifies all reader projects and node identities in Google Cloud
        M->>C: Administrator syncs access-images at the verified revision
        C->>R: Grant registry read access to the node service accounts
    and Cluster creation
        M->>K: Writer waits for the network and the two roles, then submits GKE
        K->>E: Attach the domains' projects, create the cluster, and reconcile cloud resources
    end
    E-->>M: Installer verifies readiness and identity
    M->>L: Installer seeds local root
    Note over M,L: Retire temporary bootstrap access
    L->>F: Read the fleet chart at a pinned commit
    L->>E: Apply domains and rules
    loop Each new service file or release
        L->>F: Read the service files on main in platform-apps
        L->>F: Read the chart for service files, at a pinned commit in platform-config
        L->>F: Read each workload's environment folder in the service repository
        L->>F: Download the workload chart version that folder names
        L->>E: Apply each workload's identity, limits, and resources
        E->>R: Pull the image that folder names
    end
```

The [development](https://github.com/platform-factory/platform-management/blob/main/apps/files/dev.json), [staging](https://github.com/platform-factory/platform-management/blob/main/apps/files/staging.json), and [production](https://github.com/platform-factory/platform-management/blob/main/apps/files/prod.json) declarations select different network ranges and clusters. [Each file is one environment](../adr/0037-environments-as-files.md), so a fork can have others. The networks themselves are in [`platform-network`](https://github.com/platform-factory/platform-network), and the writer stops if the ranges there differ. The [Orders registration](https://github.com/platform-factory/platform-domains/blob/main/domains/orders/domain.yaml) allows all three environments.

The clusters share an image registry. [The `images` folder in `platform-access`](https://github.com/platform-factory/platform-access/tree/main/images) lists which clusters can download from it. A node's ability to pull an image grants the application no access to Orders data.

## Follow the changes

An administrator establishes trust, syncs the environment's folders, activates the request, and syncs the image grants. An owner runs one Terraform root. The writer and the installer are temporary jobs that management runs.

1. Establish deployment trust and protect the state bucket. The two [Terraform roots](https://github.com/platform-factory/platform-bootstrap/tree/main/management) create the management foundation and install Argo CD with its first Application.
2. Before the first sync, have an owner run a third root, [`management/admin`](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#owner-only-access), with their own login. It records what only an owner can change, and creates the identity `pf-platform-access`.
3. Sync management with `bootstrap` off.
4. Sync the new environment's folder in [`platform-network`](https://github.com/platform-factory/platform-network) and its own folder in [`platform-access`](https://github.com/platform-factory/platform-access), at reviewed commits. Leave the separate `images` folder alone. The grants and network can show errors until the projects and machine account exist.
5. [Activate the request](https://github.com/platform-factory/platform-management#activation). The writer verifies the domain records, network, and two machine grants before it submits the project and machine account declarations. It waits for the network and grants to become Ready before it attaches domain projects and requests the cluster.
6. **Check ownership before you grant image access.** In Google Cloud, verify that the new platform project is in your folder and that the node service account belongs to it. Check every project and machine account that receives registry access in the reviewed revision.
7. Only after those checks pass, sync `access-images`, which applies the whole `images` folder. Verify the registry grants separately, because the writer doesn't check them.
8. Wait for the [temporary installer](https://github.com/platform-factory/platform-management/blob/main/scripts/installer-window.md) to seed Argo CD and its `workload-root` in the target cluster. Management supplies the environment, platform project, and approved domains.
9. After the handoff, retire the bootstrap jobs and temporary access. Config Connector keeps reconciling the infrastructure.
10. Before the first sync of the local Argo CD, review [which collectors run](https://github.com/platform-factory/platform-config/tree/main/fleet/tools). The supplied application environments send logs and metrics to `shared-prod`.

After that sync, the local Argo CD does the following:

- Reads [the fleet chart](https://github.com/platform-factory/platform-config/tree/main/fleet) and the environment's settings at a pinned commit.
- Reads [service files](../design/workload-delivery.md#add-a-service) from `main` in [`platform-apps`](https://github.com/platform-factory/platform-apps). If the cluster approves the service's domain and the service's release path includes this environment, a [pinned chart](https://github.com/platform-factory/platform-config/tree/main/fleet/service) creates an identity, limits, and an Application for each workload.

The service repository names the image and the version of the [workload chart](https://github.com/platform-factory/platform-blueprints). For more information, see [How a release moves](../design/workload-delivery.md#how-a-release-moves).

<a name="what-the-example-covers"></a>

## What the boundary means

A domain groups services owned by one team. In each approved environment, those services share a namespace and resource project. [One service can have several workloads](../adr/0036-several-workloads-in-one-service.md). They share the service repository and image. Each has its own release folder, Argo CD Application, and Kubernetes service account. The platform can grant each consumer different access to a shared resource. A namespace name alone can't identify which workload changed. For more information about the Google Group and GitHub team mappings, see [Connect people to a domain](../design/workload-delivery.md#connect-people-to-a-domain).

Config Connector uses `pf-management-kcc` to build environments and networks. A second controller uses `pf-platform-access` to apply grants in the `platform-access` namespace. The split limits mistakes. It doesn't contain a takeover, because whoever controls the management cluster can act as both. The architecture decision record (ADR) [ADR-0034](../adr/0034-machine-access-in-one-repository.md) has the reasons and the limits. [ADR-0035](../adr/0035-networks-in-one-repository.md) explains why networks and clusters share an identity.

The [staging handoff](https://github.com/platform-factory/platform-management/pull/8) retired the bootstrap jobs. The [staging release](https://github.com/platform-factory/platform-config/pull/62) selected an image independently of the development revision. In that trial, development also installed an OpenTelemetry Collector and Sealed Secrets under a separate controller pin.

The [development release and rollback](../build-log/development-pilot.md#independent-releases) continued while the management Argo CD application controller was paused. The local controllers still needed Git access, and the registry in the management project remained available. A change to the shared fleet chart reaches a cluster only when an administrator moves that cluster to the new commit. A merge in `platform-apps` reaches every environment on the service's path, production included, within minutes.

The [development run](../build-log/development-pilot.md) verified private HTTP responses, admission rejection of a different image, and a replay that preserved resource identities. The operator also [verified the Orders attachment](../build-log/development-pilot.md#connecting-orders-after-the-quota-increase) after a billing delay. Hello World is a platform-owned test with no data permissions. For the scope of the separate experiments, see the [evidence guide](../build-log/README.md#management-and-domain-trial).
