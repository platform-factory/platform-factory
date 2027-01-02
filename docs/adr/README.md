# Architecture decisions

Which changes can a service team make on its own? Releasing an Orders image should give the team no extra authority to expose the API, change a network, or grant database access. The [security guide](../security.md) describes what the platform enforces.

The following table groups the architecture decision records (ADRs) by topic:

| Topic | Decision records |
|---|---|
| Management and domains | [0026: Bootstrap management and define domains](0026-management-and-domain-boundaries.md) · [0042: Build cloud resources with Config Connector](0042-config-connector-builds-the-cloud-resources.md) · [0037: Declare each environment in one file](0037-environments-as-files.md) · [0030: Use Spot machines outside production](0030-spot-machines-outside-production.md) |
| Service registration | [0033: Register on merge](0033-one-file-per-service.md) · [0036: Group workloads in one repository and choose a release path](0036-several-workloads-in-one-service.md) |
| Releases and review | [0032: Version the workload chart and keep settings per environment](0032-one-chart-and-separate-environments.md) · [0028: Archive the unused production controls](0028-archive-the-production-controls.md) · [0046: Name a release's image by its digest](0046-a-release-names-its-image-by-digest.md) |
| Access and networking | [0034: Manage machine and publisher access](0034-machine-access-in-one-repository.md) · [0035: Declare networks](0035-networks-in-one-repository.md) · [0029: Protect public routes with Cloudflare](0029-cloudflare-in-front-of-production.md) |
| Shared tools | [0038: Separate the two shared environments](0038-two-shared-services-environments.md) · [0041: Release tools as services and approve storage separately](0041-tools-as-ordinary-services.md) · [0043: Run our own GitHub runners for private repositories](0043-our-own-runners-for-private-repositories.md) · [0044: Run our own package server](0044-our-own-package-server.md) |
| Security tools | [0045: Use one security tool for each question](0045-one-security-tool-for-each-question.md) · [0047: Report who built an image, in development](0047-a-signature-checker-that-only-reports.md) |
| Logs and metrics | [0039: Collect, store, and display telemetry](0039-observability-tools.md) · [0040: Connect senders to shared production privately](0040-private-connection-to-shared-prod.md) |
| Project history | [0031: Keep the current design on `main`](0031-main-holds-only-the-current-design.md) |

The following eight principles explain how the design works today. Individual records describe the choices at the time. For installation steps, see the [installation guide](../installation.md).

## Terraform bootstraps management

[Terraform](https://github.com/platform-factory/platform-bootstrap/tree/main/management) creates the management cluster and its prerequisites. Management uses Config Connector to provision environments. This gives each cloud resource one owner. The first installation still needed [manual billing and registry work](../build-log/development-pilot.md#staging-handoff).

<a name="2-each-environment-runs-its-own-cluster-and-argo-cd"></a>

## Each environment runs its own cluster and Argo CD

Development and staging can release independently. In the [rollback test](../build-log/development-pilot.md#independent-releases), development changed images twice while management's Argo CD controller was paused. Staging kept the same pod. Each cluster adds operating cost, and both depend on Git and the image registry.

<a name="3-a-domain-gets-a-namespace-and-a-project-in-each-environment"></a>

## A domain gets a namespace and a project in each environment

Orders runs its containers in one namespace and keeps its data resources in an attached Google Cloud project. This lets the platform scope [team access](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) to Orders. Each workload still needs its own data permissions. The pilot tested a synthetic group.

## Application compute runs in containers

Services, workers, and batch jobs use [Kubernetes workload profiles](https://github.com/platform-factory/platform-config/tree/main/fleet#container-workloads). Teams can request a scheduled task without provisioning a VM. A new runtime pattern needs platform support. The [scheduled job test](../build-log/development-pilot.md#scheduled-execution) used a temporary namespace and a diagnostic command.

## Each service has one repository

Keep code, resource requests, and environment settings together so that reviewers can see what a change needs. An API and its worker can be [workloads of one service](0036-several-workloads-in-one-service.md). They share a repository and image, but each has a folder for each environment and can roll out independently. For the workload layout, see [From one service file to a running service](../design/workload-delivery.md).

## Separate infrastructure changes from application delivery

The platform team owns shared infrastructure. A team releases from its own repository. Publishing an API requires a separate [route change](https://github.com/platform-factory/edge-config). These review boundaries work only where permissions and review rules enforce them.

## The service's repository names the image

Each workload folder in an environment specifies the image to run. HTTP servers and workers use tags. Jobs and scheduled jobs use digests, and a person starts each release. Our registry is set to refuse a second image under the same tag, so set yours the same way.

To [promote the same image](../design/workload-delivery.md#how-a-release-moves), copy its tag or digest to the next folder. To roll back, revert the commit. Database changes need their own recovery plan.

Each folder also holds all of that environment's settings and names one version of the [shared chart](0032-one-chart-and-separate-environments.md), so a change to one environment can't reach another.

This is looser than ADR-0026, which pinned the exact image and configuration of each release. [What we gave up](../design/workload-delivery.md#what-we-gave-up) lists the costs.

## Developers and coding agents use the same request

Either can propose [one file in `platform-apps`](0033-one-file-per-service.md). The same check runs on it either way. Creating the service's repository takes an organization owner's login. Members can't create one, so a coding session with a member's account can't take a service's name. [Approval by a second person](../security.md#review-releases-and-their-origin) is still missing.
