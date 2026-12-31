# Glossary

## Management and domains

The [management diagram](diagrams/management.md) shows the boundaries introduced by [ADR-0026](adr/0026-management-and-domain-boundaries.md).

**Management cluster.** Terraform creates this GKE cluster. It runs Argo CD and Config Connector to provision environments and to apply their networks and machine access. An installer sets up each environment’s own Argo CD.

**Environment.** A deployment target, such as development, staging or production. [A fork chooses its own](adr/0037-environments-as-files.md). Each has its own platform project, Shared VPC and workload cluster.

**Domain.** A team’s ownership boundary. Orders has one namespace and one resource project in each approved environment. Its resource project attaches to the environment’s Shared VPC as a service project.

**Owning group.** The domain records a logical owner. The [two mappings](design/workload-delivery.md#connect-people-to-a-domain) select a GitHub review team and an existing Google Group for environment access. Workloads have separate identities.

**Service.** One repository and one container image shared by one or more workloads. For example, a checkout service could run an API and a worker. Both workloads use the same codebase and can roll out different versions of the image.

**Workload.** A part of a [service](adr/0036-several-workloads-in-one-service.md) that runs independently. An HTTP server, worker, job or scheduled job has its own Kubernetes service account, Argo CD Application and folder per environment.

**Environment network.** The private network, address ranges, internet access and firewall rules for one environment. [platform-network](https://github.com/platform-factory/platform-network) also defines private connections for telemetry and production's public address, certificate and web firewall. [See why](adr/0035-networks-in-one-repository.md).

**Machine access.** Each cluster's machines can send logs and metrics and download images. [platform-access](https://github.com/platform-factory/platform-access) holds the machine grants in one folder per environment. The shared `images` folder controls access to the registry. [Human and service permissions are separate](adr/0034-machine-access-in-one-repository.md).

**Publish rule.** The setting in [platform-access](https://github.com/platform-factory/platform-access/blob/main/images/publish.yaml) that specifies which repositories may upload images and the exact workflow commit each may use.

**Service file.** The registration in [platform-apps](https://github.com/platform-factory/platform-apps) at `<domain>/<service>.yaml`. It gives the repository ID, versioned path, state and workload profiles. A merge applies that registration to every approved environment on the path. [See how to add a service](design/workload-delivery.md#add-a-service).

**Release.** The version of a workload selected in its service repository for a particular environment. Argo CD automatically applies the image tag for an HTTP server or worker. For a job or scheduled job, the folder specifies a digest and a person starts the release. [See how a release moves](design/workload-delivery.md#how-a-release-moves).

**Path.** The environments a service's releases go through, in order. `reference@1` is development, staging, production. A published path never changes. [platform-config](https://github.com/platform-factory/platform-config/tree/main/fleet#environments-and-paths) lists them.

**Application and ApplicationSet.** An Application is Argo CD's record of one thing to deploy from Git. An ApplicationSet makes Applications from a list. One reads the service files. In production, another reads the public route files.

**Workload chart.** A [shared template](https://github.com/platform-factory/platform-blueprints) that turns the settings for one workload into Kubernetes YAML. Each workload folder names a chart version. The fleet chart sets up a cluster's domains and rules.

## Decisions and tests

**ADR.** An architecture decision record: one decision, why we made it and its date. We don't rewrite a decision after it is on `main`. A new one replaces it. [See the current decisions](adr/README.md).

**Approval boundary.** The point at which a change should need a reviewer outside the team. The service repository holds routine releases. A public route goes to a shared repository for separate review. [No second approval is required today](security.md#review-releases-and-their-origin).

**Admission rule.** A check the cluster runs before it accepts a change. For example, it refuses an image from outside the service's registry path. It cannot tell whether a person reviewed the change on GitHub.

**C-36 to C-40.** Five predictions about the private trial, written before their results were graded. [The results page](build-log/README.md#results) lists them and explains the grades.
