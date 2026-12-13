# The three clusters in the private trial

Terraform bootstraps management. Management builds the environments and installs Argo CD in each workload cluster. From then on, a development release requires only the development controller, its release configuration and the image registry.

```mermaid
flowchart TB
    TF["Terraform · management only"] --> M
    R["platform-domains · Orders"] -->|pinned registration| P["platform-management"]
    P --> M
    subgraph management["Management project"]
        subgraph mgke["Management GKE"]
            M["Argo CD"] --> W["Environment writer"]
            W --> K["Config Connector"]
            M --> I["Child installer"]
        end
        G["Artifact Registry"]
    end
    subgraph development["Development"]
        subgraph devhost["Platform project · development Shared VPC"]
            subgraph devcluster["dev-primary · GKE"]
                A["Local Argo CD"] --> N["orders namespace · Hello World"]
            end
        end
        D["Development Orders project"] ---|service project| devhost
    end
    subgraph staging["Staging"]
        subgraph stagehost["Platform project · staging Shared VPC"]
            subgraph stagecluster["staging-primary · GKE"]
                S["Local Argo CD"] --> T["orders namespace · Hello World"]
            end
        end
        E["Staging Orders project"] ---|service project| stagehost
    end
    K --> devhost
    K --> D
    K --> stagehost
    K --> E
    I -.->|initial setup| A
    I -.->|initial setup| S
    B["hello-world · build, test and scan"] --> G
    C["platform-config · development pin"] --> A
    F["platform-config · staging pin"] --> S
    G -->|pull by digest| N
    G -->|pull by digest| T
```

## Where each change lives

| Change | What happens |
|---|---|
| [Bootstrap management](https://github.com/platform-factory/platform-bootstrap/tree/main/management) | Terraform sets up the management foundation, Argo CD and its root Application. It owns no workload clusters. |
| [Approve a domain](https://github.com/platform-factory/platform-domains/tree/main/domains/orders) | Orders declares its owner and allowed environments. The team can use one existing Google Group for namespace observation and project metrics. The group grants no rights to the workload itself. |
| [Request an environment](https://github.com/platform-factory/platform-management) | The writer submits cloud resources to Config Connector. Each environment has its own platform project, Shared VPC and GKE cluster. Orders gets a namespace on that cluster and an attached service project for its data. The installer seeds local delivery, then the platform retires its temporary access. |
| [Build a workload](https://github.com/platform-factory/hello-world) | The pipeline builds and scans a container from main. The repository keeps the base manifests and separate environment overlays. The platform-owned fixture has no domain data grants. |
| [Select a release](https://github.com/platform-factory/platform-config/tree/main/fleet) | Each environment pins a repository revision and image digest. Its local Argo CD reads the matching overlay. Promoting an image to staging takes a separate change. |

## What the trial shows

The [private trial](development-pilot.md) uses the same workload name in two environments. The development collector and Sealed Secrets controller run in development. Staging has a separate local root and release. There is no live production target.

The chart supports multiple container workloads per domain. This trial deploys one HTTP workload. Teams may request dedicated or shared managed data resources. The shared storage test used disposable identities and a bucket, separately from Hello World. Real team access and independent repository approval remain unverified.

See [ADR-0026](../adr/0026-management-and-domain-boundaries.md) for ownership decisions and the [claims register](claims-register.md) for evidence. The earlier single-cluster build has its own milestone results.
