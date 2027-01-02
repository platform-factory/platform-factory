# Who can change what

The Orders team wants to release a private API to development. A developer can write the handler, ask a coding agent to add tests, and propose a release. The workload interface has no option to create a VM, deploy a cloud function, or change the shared network. The platform team can keep those permissions out of developer accounts. A mistake in a release request then has fewer ways to affect shared infrastructure.

The same team might also want customers to call the API. A release and a public route are separate changes. One selects an image. The other determines who can reach it.

## A small front door for infrastructure

Kubernetes gives the platform a common place to check workloads. The controls come from scoped permissions, admission rules, and network policy. They cover only the paths that enforce them. A separate cloud administrator credential would still let its holder make changes outside this process.

A developer or agent proposes one file in [`platform-apps`](https://github.com/platform-factory/platform-apps). The [registry check](https://github.com/platform-factory/platform-apps/blob/main/scripts/check_apps.py) requires a public GitHub repository. A private endpoint can therefore have publicly readable source and commit history.

The following example is [Hello World's registration](https://github.com/platform-factory/platform-apps/blob/main/orders/hello-world.yaml):

```yaml
repositoryId: "1495124721"
pathVersion: reference@1
state: active
workloads:
  hello-world: {profile: http}
```

The file names the repository, release path, state, and workloads. The platform sets the limits for each workload. Merging the file registers the service in each approved environment on its path. If the repository already specifies an image for production, that merge can deploy it. An [unpublished starter](TRY-IT.md#start-a-new-service) runs no container.

The following table shows where the platform checks each request:

| What the team asks for | Where the platform sets the limit |
|---|---|
| "Run this API in development." | [Management](https://github.com/platform-factory/platform-management) supplies the approved domain and project. The [Argo CD project](https://github.com/platform-factory/platform-config/blob/main/fleet/service/templates/service.yaml) limits the API's Git source to its own repository. It also limits what the API can create to Deployments and Services in the local `orders` namespace. A job can create only Jobs, and a scheduled job only CronJobs. The Argo CD project doesn't limit where that repository's `Chart.yaml` downloads a chart from. |
| "Use this build." | The service's own repository [names the image](design/workload-delivery.md#how-a-release-moves) for each environment. [Kubernetes admission](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/admission.yaml) rejects an image from any other registry path, a tag in the wrong format, a tag without the image's digest, or a different service account. A job or scheduled job names a digest alone. Admission also rejects a Deployment, Service, Job, or CronJob without the mark that Argo CD writes for that service, so one service's repository can't replace another. |
| "Give it an address." | Admission permits an internal `ClusterIP` Service. [Namespace policy](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/domains.yaml) sets the NodePort and load balancer quotas to zero. Network policies deny traffic by default and allow specific exceptions such as DNS. A caller still needs an allowed network path. |
| "Let the API read receipts." | [Data request checks](https://github.com/platform-factory/platform-domains/tree/main/resources) compare named consumers with a list of the domain's services. These checks run offline. An authorized member of the domain team reviews the request, and a trusted operator applies and verifies the grant. |

## Keep people, agents, and workloads separate

An existing [Google Group](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) can give the team cluster discovery, project monitoring, and read access to workloads and logs in Orders. That mapping grants no deployment rights, Secret reads, or access to application data. Each workload runs under its own service account.

Give a coding agent only the credentials that it needs for its task. An agent that uses an administrator's session inherits that authority. Keep provisioning credentials outside the coding environment.

Creating a service's repository doesn't follow that last rule here. It takes an organization owner's login, used by the owner or by an agent acting for them. Such an agent holds everything that the login can do. We chose this over automation, which would need a stored credential of its own. The new repository gets nothing until its file is merged in `platform-apps`.

Review inherited permissions separately, and keep sensitive data out of logs.

## Keep machine access in one place

[`platform-access`](https://github.com/platform-factory/platform-access) lists what each cluster's machines can do in Google Cloud, and who can upload service images. The machines can send logs and metrics, and download images. Two GitHub workflows, each at one exact commit, can upload them.

The following checks and steps control a change to machine access:

- **Pull request check.** A check runs on every pull request. It allows only the files, grants, and formatting on its list.
- **Sync.** An administrator applies a merged commit to one folder at a time. For a new environment, follow this order:
  1. Sync the environment's machine grants and network.
  2. Wait for project creation.
  3. [Verify the projects and machine accounts](https://github.com/platform-factory/platform-management#activation) for every image pull grant in the `access-images` revision.
  4. Sync `access-images`. The sync applies the entire `images` folder, even when the change only adds a publisher.
- **Comparison.** Using their own login, a person runs a script that compares the files with Google Cloud. The script lists what is missing or extra in the places that it reads, and [names what it doesn't read](https://github.com/platform-factory/platform-access#limits). It shows one moment, and nothing runs it on a schedule.
- **Identity.** Management applies the files as its own Google identity, `pf-platform-access`, with no downloadable key. In the environment projects, it can give or take away only the two roles that the machines use, for any account. It also controls who uploads and downloads service images.

The separate identity limits mistakes. It doesn't contain a takeover. Whoever controls the management cluster can act as every identity on it. Deciding who uploads images can also change what production runs, so treat each sync as an administrator's action. Architecture decision record (ADR) 0034, [Machine access in one repository](adr/0034-machine-access-in-one-repository.md), explains the choice.

Team access isn't in that repository. It stays in [`platform-management`](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md), because it comes from private settings.

## Keep networks in one place

[`platform-network`](https://github.com/platform-factory/platform-network) lists each environment's private network, and production's public address, certificate, and web firewall. A service's file has no line for any of it.

The following checks and limits control a change to a network:

- **Pull request check.** A check runs on every pull request. It allows only the files, objects, and formatting on its list. A network's firewall rule can let in only Google's health checks, and address ranges must be private and must not overlap another environment's.
- **Sync.** A merge changes nothing by itself. An administrator compares the files with the management cluster, then syncs one environment at a time at an exact merged commit, development first.
- **Removal.** Removing a file removes nothing, so a mistake can't take a network away from a running cluster.
- **Allowed kinds.** Argo CD can write only the kinds listed in the [network project's allowlist](https://github.com/platform-factory/platform-management/blob/main/apps/templates/platform-network.yaml), in one namespace on the management cluster. On December 31, 2026, that list contained 14 kinds. Forwarding rules and service attachments provide the [private connection for logs and metrics](adr/0040-private-connection-to-shared-prod.md).

Review changes to the web firewall separately. The gateway requires a client certificate from this installation's Cloudflare site. The additional [source address rule](design/workload-delivery.md#public-addresses) only logs mismatches. Networks and clusters share a Google identity because Config Connector assigns one identity to their namespace. ADR-0035, [Networks in one repository](adr/0035-networks-in-one-repository.md), explains the choice.

## Review releases and their origin

The shared configuration branch requires the [render and refuse check](https://github.com/platform-factory/platform-config/pull/70) on an up-to-date pull request. A merge to `platform-apps` can start a service in production, so its `main` requires the `service files` check, also on an up-to-date pull request. A second copy of that check, taken from `main`, runs too, to catch a pull request that loosens a rule and uses it. That stops mistakes only, because a pull request can also change the workflow that runs both copies.

Neither repository asks for a second person's approval.

The [first signed build](https://github.com/platform-factory/hello-world/actions/runs/49190844726) verified against the expected source and pinned workflow. A deliberately wrong source was rejected. The cluster checks the image path, the tag's format, and that the image's digest follows the tag. It pulls the image by that digest, so [a different image behind the same tag can't start](adr/0046-a-release-names-its-image-by-digest.md). No cluster refuses an image because of who built it. In development, a [signature checker](adr/0047-a-signature-checker-that-only-reports.md) reports a Hello World image that our publish workflow didn't build, and it stops nothing that the cluster would accept. A person still has to [verify the signature](https://github.com/platform-factory/platform-workflows#verify-provenance-before-a-release).

The publisher uses short-lived credentials to upload images. Hello World's [development release bot](https://github.com/platform-factory/hello-world/blob/main/.github/workflows/publish.yml) uses a separate deploy key to write the tag and digest to Git. Other services can [release by pull request](adr/0041-tools-as-ordinary-services.md) without a deploy key.

## Notice a flaw or an attack

Nobody has to look for problems. An email arrives when one of the following tools finds something:

- **[Image scanner](https://github.com/platform-factory/platform-config/tree/main/fleet/trivy).** It checks the images that run in each environment every day for known flaws that have a fix.
- **[Falco](https://github.com/platform-factory/platform-config/tree/main/fleet/falco).** It watches what programs do on every machine. It reports, for example, a shell in a running container or a program that wasn't in the image.
- **[Google's own check](https://github.com/platform-factory/platform-config/tree/main/fleet/security).** It reports security bulletins and risky settings for each cluster.

None of them stops a program, so a person still has to act. On pull requests to `platform-config`, Kubescape refuses a new dangerous setting until someone accepts it with a written reason. ADR-0045, [One security tool for each question](adr/0045-one-security-tool-for-each-question.md), explains the choice.

## Stronger controls for production

We designed and tested a release policy engine, temporary production access, a builder with a separate signing key, and separate security logs. We then archived them unused. For what each one does and when to add it, see [Production controls](production-controls.md).

## Requests outside the rules

If the API needs a public route, open a separate request with the platform and security teams. Identify the intended callers, authentication requirements, and rollback plan. Keep the endpoint private while reviewers decide. The Orders team still owns application security, including whether a caller can see a particular order. A release flag alone can't establish who approved a change.

The [private trial](build-log/development-pilot.md) used a platform-owned Hello World service. The cluster rejected an unapproved image. Development rolled back while staging kept its original pod. Approval by a second person, real group membership, and production traffic still need verification. Workloads sharing a namespace rely on trusted review and a shared controller.

Before you automate another kind of change, test what gets denied, record operator interventions, and demonstrate recovery. Expand that authority only after review. If a control fails, stop automatic delivery for that class of change, and restore it after the fix is verified. This is an operating recommendation. Nothing here automates that decision.

[Platform Factory](../README.md) · [Cluster layout](diagrams/management.md) · [Release walkthrough](design/workload-delivery.md)
