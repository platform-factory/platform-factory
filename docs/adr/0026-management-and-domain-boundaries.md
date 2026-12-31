# ADR-0026 • Bootstrap management once and register domains separately from workloads

Accepted December 13, 2026, for the rebuild. Implementation and validation are tracked separately. This revises the topology of ADR-0012, the Terraform exceptions in ADR-0016 §7, ADR-0017 §11, ADR-0018, and ADR-0021 §12 for new environments. Earlier builds retain their evidence.

> **Update · December 31, 2026.** The management design still applies. For service registration and releases, see [ADR-0033](0033-one-file-per-service.md) and [ADR-0036](0036-several-workloads-in-one-service.md). Today each service has a repository and its workloads have separate identities. The project has one maintainer and no required second approval.

## Decision

Terraform owns a small protected management GKE installation and its prerequisites. An independent administrator establishes initial trust. The deployment identity is a service account. Prefer short-lived credentials, keep keys out of source, and keep permission to change deployment trust outside the workload path.

The management cluster runs Argo CD and Config Connector. Its Git inputs describe downstream environments and approved domains. It provisions a platform project with one Shared VPC per environment, private nodes, network connectivity, a workload cluster, and a dedicated resource project per domain. Management seeds each workload cluster with its own Argo CD and a restricted local root. Ordinary releases depend on the local controller and its Git and image sources. A local controller cannot grant itself management authority.

The domain is the stable ownership boundary. Its group receives scoped project and namespace access. Each workload is a separately released container with its own repository, Kubernetes service account, and declared dependencies. Workload and domain names are distinct. The platform derives the cloud target from the approved domain and environment. Teams may share a logical database or choose dedicated resources. Removing a consumer revokes its grants and retains persistent data. Project deletion and infrastructure retirement require independent review.

A developer or agent requests a workload in `platform-domains`. A domain owner reviews the request before automation creates and binds the repository. Keep environment overlays beside source. Promote pinned artifacts and configuration revisions with owning-team approval for production. Public routes require security review in `edge-config`.

## Consequences

Use separate credentials for provisioning infrastructure, managing grants, installing child controllers, and running applications. Fence old writers before adopting resources. Never run the legacy cycle script against management. A missing file cannot authorize deletion. Preserve historical experiments and test the new path with a single stateless Hello World workload. The original cold-start test remains independent.
