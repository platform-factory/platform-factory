# Glossary

## Management and domains

The [management diagram](diagrams/management.md) shows the boundaries introduced by [ADR-0026](adr/0026-management-and-domain-boundaries.md).

**Management cluster.** Terraform creates this GKE cluster. It runs Argo CD and Config Connector to provision environments. An installer sets up each environment’s own Argo CD.

**Environment.** A deployment target: development, staging or production. Each has its own platform project, Shared VPC and workload cluster.

**Domain.** A team’s ownership boundary. Orders has one namespace and one resource project in each approved environment. Its resource project attaches to the environment’s Shared VPC as a service project.

**Owning group.** The domain records a logical owner. The [two mappings](design/workload-delivery.md#connect-people-to-a-domain) select a GitHub review team and an existing Google Group for environment access. Workloads have separate identities.

**Workload.** One independently released containerised application, worker or job. Each has its own repository and Kubernetes service account. Multiple workloads may belong to the same domain.

**Registration and release.** Registration binds a workload to an owner and a repository ID. A release names the image an environment runs. A service or worker names it in its own repository. A job is pinned in `platform-config`. [See how a release moves](design/workload-delivery.md#how-a-release-moves).

**Workload chart.** A versioned template that turns a short list of settings into the Kubernetes YAML for one service. Every service uses [the same one](https://github.com/platform-factory/platform-blueprints), and each environment names its version. It is separate from the fleet chart, which sets up a cluster's domains and rules.

## Decisions and tests

**ADR.** An architecture decision record: one decision, why we made it and its date. We don't rewrite a decision after it is on `main`. A new one replaces it. [See the current decisions](adr/README.md).

**Approval boundary.** The rule the design is built on. Everything a team ships lives in its own repository. A change goes to a shared repository only when someone outside the team has to approve it.

**Admission rule.** A check the cluster runs before it accepts a change. For example, it refuses an image from outside the service's registry path. It cannot tell whether a person reviewed the change on GitHub.

**C-36 to C-40.** Five predictions about the private trial, written before their results were graded. [The results page](build-log/README.md#results) lists them and explains the grades.
