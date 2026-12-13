# How a workload reaches development

Terraform starts one management cluster. Management provisions the environment. A separate Argo CD instance in that environment deploys the application.

```mermaid
flowchart TB
    TF["Terraform bootstrap"] --> M
    R["platform-domains · Orders"] -->|pinned registration| P["platform-management"]
    P --> M
    subgraph management["Management GKE"]
        M["Argo CD"] --> W["Environment writer"]
        W --> K["Config Connector"]
        M --> I["Child installer"]
    end
    subgraph development["Development"]
        subgraph platform["Platform project · Shared VPC host"]
            V["Shared VPC"]
            subgraph cluster["Development GKE"]
                A["Local Argo CD"] --> N["orders namespace · Hello World"]
            end
        end
        D["Orders resource project"] ---|service project| V
    end
    K --> V
    K --> D
    K --> cluster
    I -->|initial setup| A
    C["platform-config · release approval"] --> A
    H["hello-world · k8s/dev"] --> A
    H --> B["Build, test and scan"]
    B --> G["Artifact Registry"]
    G -->|pull by digest| N
```

## Follow the changes

1. An administrator establishes the [deployment identity and Terraform state](https://github.com/platform-factory/platform-bootstrap/tree/main/management). Two Terraform roots own management infrastructure and its first GitOps application.
2. The [management repository](https://github.com/platform-factory/platform-management) pins the [Orders registration](https://github.com/platform-factory/platform-domains/tree/main/domains/orders). The writer submits projects, network and cluster resources to Config Connector. The installer uses a temporary grant to seed a local Argo CD.
3. The [build workflow](https://github.com/platform-factory/platform-workflows) tests and scans [Hello World](https://github.com/platform-factory/hello-world), a .NET HTTP service. A separate service account publishes an immutable image. The [development overlay](https://github.com/platform-factory/hello-world/tree/main/k8s/dev) selects the digest.
4. The [child root](https://github.com/platform-factory/platform-config/tree/main/fleet) checks the domain, workload identity, repository revision and image before deployment. Ordinary delivery runs inside the workload cluster.

## What the example covers

The [live development pilot](../build-log/development-pilot.md) reached a responding workload. The development platform project hosts the Shared VPC. The [Orders project has billing enabled and is attached as a service project](../build-log/development-pilot.md#connecting-orders-after-the-quota-increase). The platform-owned test uses no managed data and has no public route. A domain can contain multiple services in the design. The current release chart accepts only the Hello World fixture. The [registration trial](https://github.com/platform-factory/platform-domains#run-the-local-trial) simulates reviews. It cannot demonstrate independent approval in GitHub.

Read [ADR-0026](../adr/0026-management-and-domain-boundaries.md) for ownership decisions and the [claims register](../build-log/claims-register.md) for evidence requirements. Earlier milestone results describe a different, single-cluster installation.
