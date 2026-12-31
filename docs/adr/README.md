# Architecture decisions

[ADR-0028](0028-archive-the-production-controls.md) archives the [production controls](../production-controls.md) we designed but never switched on. [ADR-0029](0029-cloudflare-in-front-of-production.md) puts Cloudflare in front of production's public services. Both of its protections have been in place since 28 December 2026. [ADR-0030](0030-spot-machines-outside-production.md) runs everything except production and `shared-prod` on Spot machines. [ADR-0031](0031-main-holds-only-the-current-design.md) keeps only the current design in these pages. [ADR-0032](0032-one-chart-and-separate-environments.md) uses one chart for every service and shares no settings between environments. [ADR-0033](0033-one-file-per-service.md) lists each service in one file that goes live on merge, and says who creates a service's repository. [ADR-0034](0034-machine-access-in-one-repository.md) keeps what the machines may do, and who may upload images, in one repository with its own Google identity. [ADR-0035](0035-networks-in-one-repository.md) keeps each environment's network, and production's public address, in one repository. [ADR-0036](0036-several-workloads-in-one-service.md) lets one service have several workloads, and gives the order of environments a name and a version. [ADR-0037](0037-environments-as-files.md) makes each environment one file, so a fork can choose its names and how many it has. [ADR-0038](0038-two-shared-services-environments.md) adds two environments for the tools that every environment shares. [ADR-0039](0039-observability-tools.md) chooses the logs, metrics and dashboards that run there. [ADR-0040](0040-private-connection-to-shared-prod.md) sets up the private way for the other environments to send them. [ADR-0041](0041-tools-as-ordinary-services.md) makes these tools ordinary services, and says how any service gets a disk or a bucket.

**Decide what to automate one kind of change at a time.** Releasing a new Orders image should give the team no extra authority to expose the API, change a network or grant database access. Each change needs its own checks and an accountable owner.

These eight choices explain [ADR-0026](./0026-management-and-domain-boundaries.md). See [security controls](../security.md) for what the platform enforces.

## 1. Terraform bootstraps management

[Terraform](https://github.com/platform-factory/platform-bootstrap/tree/main/management) creates the management cluster and its prerequisites. Management uses Config Connector to provision environments. This gives each cloud resource one owner. The first installation still needed [manual billing and registry work](../build-log/development-pilot.md#staging-handoff).

## 2. Each environment runs its own cluster and Argo CD

Development and staging can release independently. In the [rollback test](../build-log/development-pilot.md#independent-releases), development changed images twice while management’s Argo CD controller was paused. Staging kept the same pod. Each cluster adds operating cost, and both depend on Git and the image registry.

## 3. A domain gets a namespace and a project in each environment

Orders runs its containers in one namespace and keeps its data resources in an attached Google Cloud project. This lets the platform scope [team access](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) to Orders. Each workload still needs its own data permissions. The pilot tested a synthetic group.

## 4. Application compute runs in containers

Services, workers and batch jobs use [Kubernetes workload profiles](https://github.com/platform-factory/platform-config/tree/main/fleet#container-workloads). Teams can request a scheduled task without provisioning a VM. A new runtime pattern needs platform support. The [scheduled job test](../build-log/development-pilot.md#scheduled-execution) used a temporary namespace and a diagnostic command.

## 5. Each service has one repository

Keep code, resource requests and environment settings together so reviewers can see what a change needs. Parts that share code and data, such as an API and its worker, are [workloads of one service](0036-several-workloads-in-one-service.md) and can run one image. Parts that ship separately are separate services, and a change that spans both requires two releases. See [the workload layout](../design/workload-delivery.md).

## 6. Separate infrastructure changes from application delivery

The platform team owns shared infrastructure. A team releases from its own repository. Publishing an API requires a separate [route change](https://github.com/platform-factory/edge-config). These review boundaries only work where permissions and review rules enforce them.

## 7. The service's repository names the image

Each environment folder names one image tag. A job or scheduled job names an exact image by digest instead, and a person starts each release. Our registry is set to refuse a second image under the same tag, so set yours the same way. [Promote the same image](../design/workload-delivery.md#how-a-release-moves) by copying its tag or digest to the next folder. Revert the commit to roll back. Database changes need their own recovery plan.

Each folder also holds all of that environment's settings and names one version of the [shared chart](0032-one-chart-and-separate-environments.md), so a change to one environment cannot reach another.

This is looser than ADR-0026, which pinned the exact image and configuration of each release. [What we gave up](../design/workload-delivery.md#what-we-gave-up) lists the costs.

## 8. Developers and coding agents use the same request

Both open the same pull request: [one file in platform-apps](0033-one-file-per-service.md). The same check runs on it either way. Creating the service's repository takes an organization owner's login. Members cannot create one, so a coding session with a member's account cannot take a service's name. [Approval by a second person](../security.md#review-releases-and-their-origin) is still missing.
