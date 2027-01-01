# Glossary

The pages in this repository use the following terms.

## Management and domains

The [management diagram](diagrams/management.md) shows the boundaries that [ADR-0026](adr/0026-management-and-domain-boundaries.md), an architecture decision record (ADR), introduced.

**Management cluster.** Terraform creates this Google Kubernetes Engine (GKE) cluster. It runs Argo CD and Config Connector to provision environments and to apply their networks and machine access. An installer sets up each environment's own Argo CD.

**Environment.** A deployment target, such as development, staging, or production. A fork [chooses its own environments](adr/0037-environments-as-files.md). Each environment has its own platform project, Shared Virtual Private Cloud (VPC), and workload cluster.

**Domain.** A team's ownership boundary. Orders has one namespace and one resource project in each approved environment. Its resource project attaches to the environment's Shared VPC as a service project.

**Owning group.** The domain records a logical owner. Two [mappings from the owner to groups](design/workload-delivery.md#connect-people-to-a-domain) select a GitHub review team and an existing Google Group for environment access. Workloads have separate identities.

**Service.** One repository and one container image shared by one or more workloads. For example, a checkout service could run an API and a worker. Both workloads use the same codebase and can roll out different versions of the image.

**Workload.** A part of a service that runs independently. An HTTP server, worker, job, or scheduled job has its own Kubernetes service account, Argo CD Application, and folder in each environment. For more information, see [ADR-0036](adr/0036-several-workloads-in-one-service.md).

**Environment network.** The private network, address ranges, internet access, and firewall rules for one environment. The [`platform-network`](https://github.com/platform-factory/platform-network) repository also defines private connections for telemetry, and production's public address, certificate, and web firewall. For the reasons, see [ADR-0035](adr/0035-networks-in-one-repository.md).

**Machine access.** Each cluster's machines can send logs and metrics, and can download images. The [`platform-access`](https://github.com/platform-factory/platform-access) repository holds the machine grants in one folder for each environment. The shared `images` folder controls access to the registry. Human and service permissions are separate. For more information, see [ADR-0034](adr/0034-machine-access-in-one-repository.md).

**Publish rule.** The setting in the [`images/publish.yaml`](https://github.com/platform-factory/platform-access/blob/main/images/publish.yaml) file of `platform-access` that specifies which repositories may upload images and the exact workflow commit that each may use.

**Service file.** The registration in the [`platform-apps`](https://github.com/platform-factory/platform-apps) repository at `DOMAIN/SERVICE.yaml`, where `DOMAIN` is the domain's name and `SERVICE` is the service's name. It gives the repository ID, versioned path, state, and workload profiles. A merge applies that registration to every approved environment on the path. For the steps, see [Add a service](design/workload-delivery.md#add-a-service).

**Release.** The version of a workload selected in its service repository for a particular environment. For an HTTP server or worker, the folder names the image's tag and digest, and Argo CD applies a change automatically. For a job or scheduled job, the folder specifies a digest alone, and a person starts the release. For more information, see [How a release moves](design/workload-delivery.md#how-a-release-moves).

**Path.** The environments that a service's releases go through, in order. The `reference@1` path is development, staging, and production. A published path never changes. The `platform-config` repository [lists the paths](https://github.com/platform-factory/platform-config/tree/main/fleet#environments-and-paths).

**Application and ApplicationSet.** An Application is Argo CD's record of one thing to deploy from Git. An ApplicationSet makes Applications from a list. One ApplicationSet reads the service files. In production, another reads the public route files.

**Workload chart.** A [shared template](https://github.com/platform-factory/platform-blueprints) that turns the settings for one workload into Kubernetes YAML. Each workload folder names a chart version. The fleet chart sets up a cluster's domains and rules.

## Decisions and tests

**ADR.** An architecture decision record: one decision, why we made it, and its date. We don't rewrite a decision after it's on `main`. A new one replaces it. For the current decisions, see the [ADR index](adr/README.md).

**Approval boundary.** The point at which a change should need a reviewer outside the team. The service repository holds routine releases. A public route goes to a shared repository for separate review. No second approval is required today. For more information, see [Review releases and their origin](security.md#review-releases-and-their-origin).

**Admission rule.** A check that the cluster runs before it accepts a change. For example, it refuses an image from outside the service's registry path. It can't tell whether a person reviewed the change on GitHub.

**C-36 to C-40.** Five predictions about the private trial, written before their results were graded. The [test results](build-log/README.md#results) list them and explain the grades.
