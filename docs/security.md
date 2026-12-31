# Who can change what?

The Orders team wants to release a private API to development. A developer can write the handler, ask a coding agent to add tests and propose a release. The workload interface has no option to create a VM, deploy a cloud function or change the shared network. The platform team can keep those permissions out of developer accounts. A mistake in a release request then has fewer ways to affect shared infrastructure.

Think of choosing a destination in a Waymo. You decide where to go and let the service handle the steering. That only works inside a clearly defined service area. In Platform Factory, **the boundary is the kind of change**. Deploying a reviewed image to development is one trip. Opening the API to the internet is another.

## A small front door for infrastructure

Kubernetes gives the platform a common place to check workloads. The controls come from scoped permissions, admission rules and network policy. They only cover the paths that enforce them. A separate cloud administrator credential would still let its holder make changes outside this process.

A new service gets one file in [platform-apps](https://github.com/platform-factory/platform-apps), which a developer or agent proposes in a pull request. This is Hello World's:

```yaml
repositoryId: "1495124721"
pathVersion: reference@1
state: active
workloads:
  hello-world: {profile: http}
```

**The file has no line for a permission, a network, an identity or an image.** It says only which repository the service comes from, which environments its releases go through and what kind each workload is. The platform's own reviewed chart decides the rest. A merge goes live by itself, production included.

| What the team asks for | Where the platform sets the limit |
|---|---|
| “Run this API in development.” | [Management](https://github.com/platform-factory/platform-management) supplies the approved domain and project. The [Argo CD project](https://github.com/platform-factory/platform-config/blob/main/fleet/service/templates/service.yaml) limits the API's Git source to its own repository. It also limits what the API can create to Deployments and Services in the local `orders` namespace. A job may create only Jobs, and a scheduled job only CronJobs. It does not limit where that repository's `Chart.yaml` downloads a chart from. |
| “Use this build.” | The service’s own repository [names the image](design/workload-delivery.md#how-a-release-moves) for each environment. [Kubernetes admission](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/admission.yaml) rejects an image from any other registry path, a tag in the wrong format or a different service account. A job or scheduled job needs an exact digest instead of a tag. Admission also rejects a Deployment, Service, Job or CronJob without the mark Argo CD writes for that service, so one service's repository cannot replace another. |
| “Give it an address.” | Admission permits an internal `ClusterIP` Service. [Namespace policy](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/domains.yaml) sets the NodePort and load balancer quotas to zero. Network policies deny traffic by default and allow specific exceptions such as DNS. A caller still needs an allowed network path. |
| “Let the API read receipts.” | [Data request checks](https://github.com/platform-factory/platform-domains/tree/main/resources) compare named consumers with a list of the domain's services. These checks run offline. An authorized member of the domain team reviews the request and a trusted operator applies and verifies the grant. |

## Keep people, agents and workloads separate

An existing [Google Group](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) can give the team cluster discovery, project monitoring and read access to workloads and logs in Orders. That mapping grants no deployment rights, Secret reads or access to application data. Each workload runs under its own service account.

Give a coding agent only the credentials needed for its task. An agent using an administrator’s session inherits that authority. Keep provisioning credentials outside the coding environment.

**Creating a service's repository does not follow that last rule here.** It takes an organization owner's login, used by the owner or by an agent acting for them, and such an agent holds everything that login can do. We chose this over automation, which would need a stored credential of its own. The new repository gets nothing until its file is merged in platform-apps.

Review inherited permissions separately, and keep sensitive data out of logs.

## Keep machine access in one place

**[platform-access](https://github.com/platform-factory/platform-access) lists what each cluster's machines may do in Google Cloud, and who may upload service images.** The machines may send logs and metrics, and download images. Two GitHub workflows, each at one exact commit, may upload them.

- **A check runs on every pull request.** It allows only the files, grants and formatting on its list.
- **A merge changes nothing by itself.** An administrator syncs one folder at a time at an exact merged commit, development first.
- **A person compares the files with Google Cloud**, using their own login. The script lists what is missing or extra in the places it reads, and [names what it does not read](https://github.com/platform-factory/platform-access#limits). It shows one moment, and nothing runs it on a schedule.
- **Management applies the files as its own Google identity**, `pf-platform-access`, with no downloadable key. In the environment projects, it can give or take away only the two roles the machines use, for any account. It also controls who uploads and downloads service images.

**The separate identity limits mistakes. It does not contain a takeover.** Whoever controls the management cluster can act as every identity on it. Deciding who uploads images can also change what production runs, so treat each sync as an administrator's action. [ADR-0034](adr/0034-machine-access-in-one-repository.md) explains the choice.

Team access is not in that repository. It stays in [platform-management](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md), because it comes from private settings.

## Keep networks in one place

**[platform-network](https://github.com/platform-factory/platform-network) lists each environment's private network, and production's public address, certificate and web firewall.** A service's file has no line for any of it.

- **A check runs on every pull request.** It allows only the files, objects and formatting on its list. A network's firewall rule may let in only Google's health checks, and address ranges must be private and must not overlap another environment's.
- **A merge changes nothing by itself.** An administrator compares the files with the management cluster, then syncs one environment at a time at an exact merged commit, development first.
- **Removing a file removes nothing**, so a mistake cannot take a network away from a running cluster.
- **From this repository, Argo CD may write only the twelve kinds of object these files use**, in one namespace on the management cluster.

The check does not judge the web firewall's rules, so read a change to them with care. Networks use the same Google identity as the clusters, because a cluster names its network in its own namespace, and each namespace has one identity. [ADR-0035](adr/0035-networks-in-one-repository.md) explains the choice.

## Review releases and their origin

The shared configuration branch requires the [render and refuse check](https://github.com/platform-factory/platform-config/pull/70) on an up-to-date pull request. A merge to platform-apps can start a service in production, so its `main` requires the `service files` check, also on an up-to-date pull request. A second copy of that check, taken from `main`, runs too, to catch a pull request that loosens a rule and uses it. That stops mistakes only, because a pull request can also change the workflow that runs both copies. **Neither repository asks for a second person's approval yet.**

The [first signed build](https://github.com/platform-factory/hello-world/actions/runs/49190844726) verified against the expected source and pinned reusable workflow. A deliberately wrong source was rejected. Earlier deployed digests do not gain provenance retroactively. The cluster checks where an image is stored and how it is tagged, not its signature. Checking the signature remains a separate step.

## Stronger controls for production

We designed and tested a release policy engine, temporary production access, a builder with a separate signing key and separate security logs, then archived them unused. [Production controls](production-controls.md) explains each one and when to add it.

## When a request falls outside the rules

If the API needs a public route, open a separate request with the platform and security teams. Identify the intended callers, authentication requirements and rollback plan. Keep the endpoint private while reviewers decide. The Orders team still owns application security, including whether a caller can see a particular order. A release flag alone cannot establish who approved a change.

The [private trial](build-log/development-pilot.md) used a platform-owned Hello World service. The cluster rejected an unapproved image. Development rolled back while staging kept its original pod. Approval by a second person, real group membership and production traffic still need verification. Workloads sharing a namespace rely on trusted review and a shared controller.

Before automating another kind of change, test what gets denied, record operator interventions and demonstrate recovery. Expand that authority only after review. If a control fails, stop automatic delivery for that class of change and restore it after the fix is verified. This is an operating recommendation. Nothing here automates that decision.

[Platform Factory](../README.md) · [Cluster layout](diagrams/management.md) · [Release walkthrough](design/workload-delivery.md)
