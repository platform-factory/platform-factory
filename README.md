# Platform Factory

Platform Factory is an opinionated engineering environment for teams that build and run software on Kubernetes. It brings together container builds, releases, networking, access and telemetry. The working example runs on Google Cloud.

**The Orders team can propose a release without permission to administer a cluster, create a VM or change the network.** The team owns the code and tests. The platform checks which image can run, where it runs and which identity it uses.

[Run the Python demo](docs/TRY-IT.md#run-the-python-demo) · [Explore the architecture](docs/diagrams/management.md) · [See the security controls](docs/security.md) · [Plan an installation](docs/installation.md)

[Production controls we designed and archived](docs/production-controls.md)

## Start here

Imagine the Orders team needs a new service. It starts with a repository of its own and one short file in [platform-apps](https://github.com/platform-factory/platform-apps). This is Hello World's, `orders/hello-world.yaml`:

```yaml
repositoryId: "1495124721"
pathVersion: reference@1
state: active
workloads:
  hello-world: {profile: http}
```

The folder says which team's domain it belongs to. The file says which repository the service comes from, which environments its releases go through and which workloads it has. A workload is a part that runs on its own, such as a web server or a worker. A developer or coding agent can propose one in a single pull request. **A merge there goes live by itself, production included.** After that, the team releases from its own repository.

Creating the repository takes an organization owner's login. [Write its first files on your laptop](docs/TRY-IT.md#start-a-new-service), or read [how to add a service](docs/design/workload-delivery.md#add-a-service). It can be an HTTP service, a worker, a job or a scheduled job. The clusters accept any language. Hello World, the one application running today, is written in .NET.

| You decide | The platform handles |
|---|---|
| Application source, language, dependencies and tests | A shared workflow builds, scans and publishes the image. Only a service on [platform-access's list](https://github.com/platform-factory/platform-access/blob/main/images/publish.yaml) can publish. |
| When to merge, and when to promote to staging and production | Argo CD [deploys what your repository names](docs/design/workload-delivery.md#how-a-release-moves). Kubernetes rejects images from anywhere else. |
| Which data the service needs | The domain has a separate cloud project. A request for data access gets its own review. |
| Who should call the API | Services start private. Exposing one requires a separate route decision. |

<a name="the-pattern-in-five-sentences"></a>

## What makes it opinionated

Application code runs in containers. Each service has its own repository, and each of its workloads has its own identity. The design gives each domain a namespace and a Google Cloud project in each environment it uses. Teams can request a shared data resource or one for a single workload.

Orders is the only domain for applications today. The two environments for shared tools have two of their own, `observe` for logs and metrics and `cicd` for build machines, which is still empty. The [management planner](https://github.com/platform-factory/platform-management/blob/main/apps/files/plan.py) accepts more than one, and its [offline tests](https://github.com/platform-factory/platform-management/blob/main/tests/test_adoption.py) cover two. Adding a domain to an environment that is already running is still [a manual step](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md#bring-a-registered-domain-into-the-handoff), and no cloud test of it is recorded here. The first service in a new domain waits for that step, and nothing reports it.

You should be able to hand over the steering wheel for routine infrastructure work. Pick the workload and the environment. The platform checks the destination, identity and image. A request to expose the API to the internet takes a different path with its own review.

[Eight design decisions](docs/adr/README.md) · [What a developer or agent can change](docs/security.md) · [Follow a release](docs/design/workload-delivery.md)

<a name="development-pilot"></a>
<a name="project-status"></a>

## What runs today

**As of 31 December 2026, six clusters are running on Google Cloud.** They are management, development, staging, production and [two for shared tools](docs/adr/0038-two-shared-services-environments.md). Terraform builds management. Config Connector, which runs there, builds the other five. Each of those has its own network and its own Argo CD. In an earlier test, development [released and rolled back](docs/build-log/development-pilot.md#independent-releases) while management's Argo CD controller was stopped.

**Changes have gone all the way from merge to production.** The first was on 27 December 2026. A merge to Hello World reached development by itself in about six minutes. One pull request moved it to staging, a second moved it to production, and a third rolled production back in under two minutes. [The live run](docs/build-log/live-run.md) has the times and what went wrong. Another went through on 30 December (UTC), after [the setup changed](docs/design/workload-delivery.md#status-on-30-december-2026).

**There is no public demo to click.** Hello World has a web address, but Cloudflare asks every visitor to sign in. Its rule admits only members of this project's Cloudflare account. Production's gateway [refuses anyone who goes around Cloudflare](docs/build-log/sign-in-page.md).

Production and `shared-prod` run on regular machines. The other four clusters use [cheaper Spot machines](docs/adr/0030-spot-machines-outside-production.md), which Google can take back at any time.

**Three of the platform's own tools are ordinary services.** [Loki](https://github.com/platform-factory/loki), [Mimir](https://github.com/platform-factory/mimir) and [Grafana](https://github.com/platform-factory/grafana) keep and show the logs and metrics of every cluster except management. Each has its own repository and releases, [like any other service](docs/adr/0041-tools-as-ordinary-services.md).

<a name="adapting-the-design-for-production"></a>

### What this does not show

- **A second person approving anything.** The project has one maintainer, so no rule asks for a second approval of a production release, a new service or a public address today.
- **Real use.** Hello World is one small service with fixed text and no data. It runs as one copy. Our release checks sent it at most about ten requests a second.
- **Day-to-day operations.** Alerts to a person on call and recovery of a whole cluster are untested.

The [validation summary](docs/validation.md) covers an earlier trial, on 13 December 2026, with development and staging only.

### Installing it in your own organization

Start with the [administrator guide](installer/README.md) and run `./pf init` in this repository. The installer is a local, unpublished candidate. It uses its own [pinned versions](installer/manifest.json) of the other repositories. Those install an earlier layout, without `edge-config`, `platform-apps`, `platform-blueprints`, `platform-access` or `platform-network`. The [installation plan](docs/installation.md) explains the differences.

## The repos

**A repository marks who should approve a change.** Everything a team ships lives in that team's own repository. A change goes to a shared repository only when someone outside the team has to approve it.

The platform team owns most of the shared ones. They also differ in when a change takes effect. A merge to `platform-apps` or `edge-config` goes live by itself, within minutes. A merge to `platform-management` or `platform-config` changes nothing until an administrator moves the cluster to that commit. A merge to `platform-access` or `platform-network` changes nothing until an administrator syncs it, one folder at a time.

| To change this | Go to | When it takes effect | Who should approve |
|---|---|---|---|
| A service's code, settings or version | The service's own repository, such as [hello-world](https://github.com/platform-factory/hello-world) | On merge. A new version reaches development first. Staging and production each take another pull request, and so does any change to their settings. | The team, plus a second person for production |
| What the shared workload chart sets up: security settings, health checks, shutdown | [platform-blueprints](https://github.com/platform-factory/platform-blueprints) | When a service's repository moves an environment to the new version | The platform team |
| A public web address | [edge-config](https://github.com/platform-factory/edge-config) | On merge, in production only | Security |
| Which services run, and in which environments | [platform-apps](https://github.com/platform-factory/platform-apps) | On merge, production included. A merge never stops a running service. A person does that. | A second person once one joins, because a merge can reach production. Nobody else has to approve today. |
| Which domains exist, who owns them and where they may run | [platform-domains](https://github.com/platform-factory/platform-domains) | When an administrator hands the new record to management | The platform team |
| What a cluster allows | [platform-config](https://github.com/platform-factory/platform-config) | When an administrator moves that cluster to the new commit and syncs it | The platform team |
| Which environments exist, with their projects and clusters | [platform-management](https://github.com/platform-factory/platform-management) | When an administrator moves management to the new commit and syncs it | The platform team |
| What each cluster's machines may do in Google Cloud, and who may upload service images | [platform-access](https://github.com/platform-factory/platform-access) | When an administrator syncs that folder at the merged commit, development first. Deleting a file takes no access away. A person removes it by hand. | The platform team |
| Each environment's network, and production's public address, certificate and web firewall | [platform-network](https://github.com/platform-factory/platform-network) | When an administrator syncs that environment's folder at the merged commit, development first. Removing a file removes nothing. A person does that by hand. | The platform team |
| The management cluster, and the rights of the accounts that build it and the environments | [platform-bootstrap](https://github.com/platform-factory/platform-bootstrap/tree/main/management) | When an administrator runs Terraform. Only an owner can run the part that holds those rights. | The platform team |
| How images are built and scanned | [platform-workflows](https://github.com/platform-factory/platform-workflows) | When the service's repository moves to the new commit. For the publish workflow, `platform-access` has to allow that commit first. A scan exception applies from the next build. | The platform team |

**No rule enforces these approvals today**, because the project has one maintainer.

To start a service, `./pf new` in [platform-domains](https://github.com/platform-factory/platform-domains#start-a-service) fills in the [container starter](https://github.com/platform-factory/template-container) or the [.NET starter](https://github.com/platform-factory/template-dotnet-webapi). To publish its image, it calls the [shared workflow](https://github.com/platform-factory/platform-workflows#publish-a-service), once platform-access allows it.

<a name="from-an-alert-to-the-owning-team"></a>
<a name="status-2026-11-29"></a>
<a name="what-pre-registered-means-here"></a>
<a name="citing-and-archives"></a>
<a name="provenance"></a>
<a name="how-this-was-built"></a>

## Project information

Maintained by Ronak Patel and built with AI coding agents, which wrote code, ran tests and wrote these pages under the maintainer’s direction. The results have had no independent review. This is a from-scratch, generic pattern: no client or employer code, config, or data.

[FAQ](docs/FAQ.md) · [Discussions](https://github.com/platform-factory/platform-factory/discussions) · [Report a security concern](https://github.com/platform-factory/.github/blob/main/SECURITY.md)

[Test records](docs/build-log/README.md) · [Where the earlier designs went](docs/adr/0031-main-holds-only-the-current-design.md) · [Citation](CITATION.cff) · [Apache 2.0](LICENSE) · [Attribution](NOTICE)
