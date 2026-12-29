# How management builds an environment

A team can release a new version of its application without rebuilding its cluster. Platform Factory separates the work of **creating an environment** from the work of **deploying into it**. On Google Cloud, a management cluster handles the first job. Each workload cluster runs its own Argo CD for the second.

[Security controls](../security.md) · [Architecture decision](../adr/0026-management-and-domain-boundaries.md) · [Follow a release](../design/workload-delivery.md) · [Pilot observations](../build-log/development-pilot.md#independent-releases)

## Who does what

The [tested layout](../build-log/trial-layout.md) shows the projects, networks and clusters in the earlier three-cluster trial, before [production was added](../build-log/live-run.md#the-clusters). This sequence follows one environment from bootstrap through the first release. Development, staging and production repeat the same steps with different settings.

```mermaid
sequenceDiagram
    participant T as Management Terraform
    participant M as Management Argo CD
    participant K as Config Connector
    participant E as Workload environment
    participant L as Local Argo CD
    participant F as Fleet and workload Git repositories
    participant R as Artifact Registry
    T->>M: Install management root
    M->>K: Writer submits approved projects, network and GKE
    K->>E: Provision and reconcile cloud resources
    E-->>M: Installer verifies readiness and identity
    M->>L: Installer seeds local root
    Note over M,L: Retire temporary bootstrap access
    loop Each release change
        L->>F: Read shared chart and environment selection
        L->>F: Fetch workload overlay at selected revision
        L->>E: Apply policy and workload
        E->>R: Pull approved image by digest
    end
```

The [development](https://github.com/platform-factory/platform-management/blob/main/apps/files/dev.json), [staging](https://github.com/platform-factory/platform-management/blob/main/apps/files/staging.json) and [production](https://github.com/platform-factory/platform-management/blob/main/apps/files/prod.json) declarations select different network ranges and clusters. The [Orders registration](https://github.com/platform-factory/platform-domains/blob/main/domains/orders/domain.yaml) allows all three environments. The registry is shared by the pilot. A node’s ability to pull an image grants the application no access to Orders data.

## Follow the changes

1. An administrator establishes deployment trust and protects the state bucket. The two [Terraform roots](https://github.com/platform-factory/platform-bootstrap/tree/main/management) create the management foundation and install Argo CD with its first Application.
2. Management Argo CD reads [platform-management](https://github.com/platform-factory/platform-management). The writer checks the pinned Orders file and submits project, network and cluster declarations. Config Connector reconciles those declarations from the management cluster.
3. A [temporary installer](https://github.com/platform-factory/platform-management/blob/main/scripts/installer-window.md) seeds Argo CD and its `workload-root` in the target cluster. Management supplies the environment, platform project and approved domains. After handoff, retiring the bootstrap jobs leaves the infrastructure under reconciliation.
4. Local Argo CD reads [the shared fleet chart](https://github.com/platform-factory/platform-config/tree/main/fleet) and the selected environment’s values. It creates the domain baseline and an Application for each selected release. The workload repository supplies the pinned manifests. [Follow the Hello World example](../design/workload-delivery.md#trace-a-release).

<a name="what-the-example-covers"></a>

## What the boundary means

A domain groups workloads owned by one team. In each approved environment those workloads share a namespace and resource project. Each workload gets its own repository, release and Kubernetes service account. The platform can grant each consumer different access to a shared resource. A namespace name alone cannot identify which workload changed. [See how team access works](../design/workload-delivery.md#connect-people-to-a-domain) for the Google Group and GitHub team mappings.

The [staging handoff](https://github.com/platform-factory/platform-management/pull/8) retired the bootstrap jobs. The [staging release](https://github.com/platform-factory/platform-config/pull/62) selected an image independently of the development revision. Development also installs an OpenTelemetry Collector and Sealed Secrets under a separate controller pin.

The [development release and rollback](../design/workload-delivery.md#a-release-and-rollback-in-development) continued while the management Argo CD application controller was paused. The local controllers still needed Git access, and the registry in the management project remained available. Changes to the shared fleet chart can affect every environment.

The [development run](../build-log/development-pilot.md) verified private HTTP responses, admission rejection of a different image and a replay that preserved resource identities. The operator also [verified the Orders attachment](../build-log/development-pilot.md#connecting-orders-after-the-quota-increase) after a billing delay. Hello World is a platform-owned test with no data permissions. See the [evidence guide](../build-log/README.md#management-and-domain-trial) for the scope of the separate experiments.

## Reading the earlier design

The [single-cluster example](engineering-environment.md) used a System per service, a Go app called `svc-hello`, and a Cloud SQL request. The management design uses `platform-domains` and a separate, stateless .NET workload called `hello-world`. Keep the old `systems` registry, `apps/` root in `platform-config` and `cycle.sh` teardown procedure confined to that earlier installation.
