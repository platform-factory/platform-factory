# Architecture diagrams

| You want to see | Start here |
|---|---|
| Which projects, networks and clusters ran in the trial | [Three-cluster layout](../build-log/trial-layout.md) |
| Where Terraform stops and how management hands off delivery | [Provisioning sequence](management.md) |
| How one image reaches a particular cluster | [Registration and release](../design/workload-delivery.md#trace-a-release) |
| How the earlier Go service used PostgreSQL and monitoring | [Single-cluster delivery](engineering-environment.md) |
| What GitHub and Kubernetes enforced in that earlier example | [Single-cluster review and admission](approval-boundary.md) |

## Early designs from August 2026

The snapshots below show the original design. Config Connector has since replaced Crossplane. The M3 build used GKE Gateways and wildcard DNS records. The proposed VPN never went live, and the project [ended the agent experiment](../adr/0025-the-agent-layer-is-not-pursued.md).

| Historical view | Preview on GitHub | Interactive version |
|---|---|---|
| Repository layout, change flow and proposed agent permissions | [Original platform diagram](overall-architecture.png) | [Platform HTML](platform-factory-overall-architecture.html) |
| Terraform layers and cluster rebuilds | [Original infrastructure diagram](gcp-layer0-architecture.png) | [Infrastructure HTML](gcp-platform-factory-architecture.html) |

Open the HTML files locally in a browser. They load Mermaid and fonts over the network. The August cost estimates predate the current configuration. See the [rebuild measurements](../TRY-IT.md#standing-it-up-on-gcp-what-it-takes-and-what-it-costs) and the [decision index](../adr/README.md) for later changes.
