# Architecture decisions

[ADR-0028](0028-archive-the-production-controls.md) archives the [production controls](../production-controls.md) designed in [ADR-0027](0027-enterprise-release-and-operations.md). [ADR-0029](0029-cloudflare-in-front-of-production.md) puts Cloudflare in front of production's public services. [ADR-0030](0030-spot-machines-outside-production.md) runs everything except production on Spot machines.

**Decide what to automate one kind of change at a time.** Releasing a new Orders image should give the team no extra authority to expose the API, change a network or grant database access. Each change needs its own checks and an accountable owner.

These eight choices explain [ADR-0026](./0026-management-and-domain-boundaries.md). See [security controls](../security.md) for what the platform enforces and the [decision history](./history.md) for the original records.

## 1. Terraform bootstraps management

[Terraform](https://github.com/platform-factory/platform-bootstrap/tree/main/management) creates the management cluster and its prerequisites. Management uses Config Connector to provision environments. This gives each cloud resource one owner. The first installation still needed [manual billing and registry work](../build-log/development-pilot.md#staging-handoff).

## 2. Each environment runs its own cluster and Argo CD

Development and staging can release independently. In the [rollback test](../build-log/development-pilot.md#independent-releases), development changed images twice while management’s Argo CD controller was paused. Staging kept the same pod. Each cluster adds operating cost, and both depend on Git and the image registry.

## 3. A domain gets a namespace and a project in each environment

Orders runs its containers in one namespace and keeps its data resources in an attached Google Cloud project. This lets the platform scope [team access](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) to Orders. Each workload still needs its own data permissions. The pilot tested a synthetic group.

## 4. Application compute runs in containers

Services, workers and batch jobs use [Kubernetes workload profiles](https://github.com/platform-factory/platform-config/tree/main/fleet#container-workloads). Teams can request a scheduled task without provisioning a VM. A new runtime pattern needs platform support. The [scheduled job test](../build-log/development-pilot.md#scheduled-execution) used a temporary namespace and a diagnostic command.

## 5. Each independently released workload has one repository

Keep code, resource requests and environment overlays together so reviewers can see what a change needs. An Orders API and a returns worker can ship separately. A change that spans both requires two releases. See [the workload layout](../design/workload-delivery.md).

## 6. Separate infrastructure changes from application delivery

The platform team owns shared infrastructure. A team proposes a release through the environment’s release list. Publishing an API requires a separate [route change](https://github.com/platform-factory/edge-config). These [review boundaries](./0001-repo-boundary-is-approval-boundary.md) only work where permissions and review rules enforce them.

## 7. Pin the image and the workload revision

The image digest identifies the executable. The Git revision fixes the configuration, including shared base files. [Promote the same image](../design/workload-delivery.md#trace-a-release) by reviewing the destination overlay. Restore both values to roll back. Database changes need their own recovery plan.

## 8. Developers and coding agents use the same request

Both submit the same [workload declaration](https://github.com/platform-factory/platform-domains#request-a-workload). Keeping repository creation permissions with the trusted worker limits what a coding session can change. The local demo simulates owner review. [Independent approval](../build-log/development-pilot.md#registration-and-access) remains unverified.
