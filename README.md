# Platform Factory

Platform Factory is a reference implementation of a developer platform for Kubernetes on Google Cloud. It separates changes that a service team can make in its own repository from changes that call for a wider review.

The Orders team can ship a fix and roll it back without cluster administrator access. Giving its service a public address or access to more data takes a separate decision.

One maintainer operates this example. Automated checks run on proposed changes. No rule requires a second person to approve a production release.

To look around, choose a starting point:

- [Run the Python demo locally](docs/TRY-IT.md#run-the-python-demo)
- [Follow a release](docs/design/workload-delivery.md#how-a-release-moves)
- [Explore the architecture](docs/diagrams/management.md)
- [Review the controls](docs/security.md)

## Start here

The Orders team runs one small Python service, [Hello World](https://github.com/platform-factory/hello-world). A merge to its application code triggers a build, tests, and a scan. A bot writes the published image tag to the development folder. Orders promotes the same tag to staging and then to production in separate pull requests.

Registering the service is a different change. Orders adds one [registration file](https://github.com/platform-factory/platform-apps/blob/main/orders/hello-world.yaml) to the `platform-apps` repository. The folder names the domain, and the filename names the service. The file for Hello World contains the following:

```yaml
repositoryId: "1495124721"
pathVersion: reference@1
state: active
workloads:
  hello-world: {profile: http}
```

In this file, `reference@1` means development, staging, and production, in that order. A workload is one part of a service that runs on its own, such as a web server or a worker. A service can have [several workloads](docs/adr/0036-several-workloads-in-one-service.md) with separate identities and deployment folders.

> **Caution:** A registration merge can reach production. Argo CD applies the registration in each approved environment on the path. If the service already names an image there, it can start running.

A [fresh starter](docs/TRY-IT.md#start-a-new-service) has no published image or release bot.

The current registry requires a public GitHub repository. Creating one here takes an organization owner's login. The service's endpoint starts private. For the steps from a local starter to a first release, see [Add a service](docs/design/workload-delivery.md#add-a-service).

The following table shows what the team chooses and what the platform checks:

| The team chooses | The platform checks |
|---|---|
| Language, dependencies, tests, and Dockerfile | The [publish workflow](https://github.com/platform-factory/platform-workflows#publish-a-service) builds, scans, and tests the image. Only [authorized repositories](https://github.com/platform-factory/platform-access#let-a-service-publish-its-image) can publish. |
| Which version to run in each environment | Kubernetes checks the registry path, the tag format or digest, and the workload identity. Verifying the [build signature](docs/security.md#review-releases-and-their-origin) is a separate step. |
| Which data the service needs | Each domain gets a cloud project in each environment it uses. Data access requires a separate grant. |
| Who should reach the API | Exposing an endpoint to the internet requires a [public route](https://github.com/platform-factory/edge-config). |

<a name="the-pattern-in-five-sentences"></a>

## What makes it opinionated

A repository marks who should review a change. Orders owns its code, tests, and releases. The platform team owns the shared rules. Changing an image tag gives Orders no additional authority to change those rules.

Every domain has a namespace and a Google Cloud project in each environment it uses. Orders is the only application domain today. The shared environments use `observe` for logs and metrics. They use `cicd` for [our own GitHub runners](https://github.com/platform-factory/platform-config/tree/main/fleet/runners), the machines that run jobs for private repositories. The `platform-packages` namespace holds [our own package server](https://github.com/platform-factory/platform-config/tree/main/fleet/packages), which only those jobs can use.

Adding a domain to a running environment takes a [manual handoff](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md#bring-a-registered-domain-into-the-handoff). Until that happens, the first service waits silently. The [planner tests](https://github.com/platform-factory/platform-management/blob/main/tests/test_adoption.py) cover two domains offline. We have no recorded cloud test of adding a domain to a running environment.

For more information, see the [design decisions](docs/adr/README.md) and [what a developer or agent can change](docs/security.md). To find the repository for a change, see the [Repositories](#the-repos) section of this page.

<a name="development-pilot"></a>
<a name="project-status"></a>

## What runs today

As of December 31, 2026, six clusters are running on Google Cloud: management, development, staging, production, and [two for shared tools](docs/adr/0038-two-shared-services-environments.md). Terraform builds management. Config Connector, which runs there, builds the other five. Each of those has its own network and its own Argo CD. In an earlier test, development [released and rolled back](docs/build-log/development-pilot.md#independent-releases) while management's Argo CD controller was stopped.

Hello World's first production release was on December 27, 2026. A merge to Hello World reached development by itself in about six minutes. One pull request moved it to staging, a second moved it to production, and a third rolled production back in under two minutes. The [live run record](docs/build-log/live-run.md) has the times and what went wrong. We repeated the release on December 30 (UTC), after [the setup changed](docs/design/workload-delivery.md#status-on-30-december-2026).

The live example requires sign-in. Cloudflare is configured to admit members of this project's account. In the [sign-in test](docs/build-log/sign-in-page.md), signed-out visitors reached the sign-in page. The gateway refused direct connections without a valid client certificate. Anyone can [run the local demo](docs/TRY-IT.md).

Production and `shared-prod` run on regular machines. The other four clusters use [cheaper Spot machines](docs/adr/0030-spot-machines-outside-production.md), which Google can take back at any time.

Logs and metrics from development, staging, and production go to `shared-prod`. Both shared environments run [Loki](https://github.com/platform-factory/loki), [Mimir](https://github.com/platform-factory/mimir), and [Grafana](https://github.com/platform-factory/grafana). The team releases each tool by pull request, [first to `shared-nonprod`](docs/adr/0041-tools-as-ordinary-services.md), where it runs with that environment's own data. Management is outside this collection path.

<a name="adapting-the-design-for-production"></a>

### What this does not show

The trials and the live example leave the following gaps:

- **Independent approval.** The trials didn't test how a second reviewer would handle a release, a registration, or a public route.
- **Real use.** Hello World is one small service with fixed text and no data. It runs as one copy. Our release checks sent it at most about ten requests a second.
- **Day-to-day operations.** A [development drill](docs/build-log/README.md#operations-and-recovery) rolled back a bad rule in 75 seconds and delivered email alerts. A production restore, a staffed on-call response, and recovery of a whole cluster remain untested.

The [validation summary](docs/validation.md) covers an earlier trial, on December 13, 2026, with development and staging only.

### Install it in your own organization

Start with the [administrator guide](installer/README.md), and run `./pf init` in this repository. The installer is a local, unpublished candidate. It uses its own [pinned versions](installer/manifest.json) of the other repositories. Those install an earlier layout, without `edge-config`, `platform-apps`, `platform-blueprints`, `platform-access`, or `platform-network`. The [installation plan](docs/installation.md) explains the differences.

<a name="the-repos"></a>

## Repositories

The following table shows which repository to change and when each change takes effect. The last column describes the review that we recommend. For the checks that run today, see [Review releases and their origin](docs/security.md#review-releases-and-their-origin).

| To change this | Go to | When it takes effect | Who should approve |
|---|---|---|---|
| A service's code, settings, or version | The service's own repository, such as [`hello-world`](https://github.com/platform-factory/hello-world) | Argo CD follows each workload's folder. Hello World's bot updates development. Other releases need an explicit image change. Jobs also need a manual sync. | The team, plus a second person for production |
| Default security settings, health checks, and shutdown | [`platform-blueprints`](https://github.com/platform-factory/platform-blueprints) | When a service's repository moves an environment to the new version | The platform team |
| A public web address | [`edge-config`](https://github.com/platform-factory/edge-config) | On merge, in production only | Security |
| Which services run, and in which environments | [`platform-apps`](https://github.com/platform-factory/platform-apps) | On merge in each approved environment on the path. A merge never stops a running service. Stopping it takes a separate manual step. | A second reviewer for registration changes |
| Which domains exist, who owns them, and where they may run | [`platform-domains`](https://github.com/platform-factory/platform-domains) | When an administrator hands the new record to management | The platform team |
| What a cluster allows | [`platform-config`](https://github.com/platform-factory/platform-config) | When an administrator moves that cluster to the new commit and syncs it | The platform team |
| Which environments exist, with their projects and clusters | [`platform-management`](https://github.com/platform-factory/platform-management) | When an administrator moves management to the new commit and syncs it | The platform team |
| What each cluster's machines may do in Google Cloud, and who may upload service images | [`platform-access`](https://github.com/platform-factory/platform-access) | When an administrator syncs that folder at the merged commit, development first. Deleting a file takes no access away. A person removes the access by hand. | The platform team |
| Each environment's network, and production's public address, certificate, and web firewall | [`platform-network`](https://github.com/platform-factory/platform-network) | When an administrator syncs that environment's folder at the merged commit, development first. Removing a file removes nothing. A person does that by hand. | The platform team |
| The management cluster, and the rights of the accounts that build it and the environments | [`platform-bootstrap`](https://github.com/platform-factory/platform-bootstrap/tree/main/management) | When an administrator runs Terraform. Only an owner can run the part that holds those rights. | The platform team |
| How images are built and scanned | [`platform-workflows`](https://github.com/platform-factory/platform-workflows) | When the service's repository moves to the new commit. For the publish workflow, `platform-access` has to allow that commit first. A scan exception applies from the next build. | The platform team |

## Discuss the design

Would you let a team register a service for production in one pull request? Which changes would need a second reviewer in your organization? [Join the discussion](https://github.com/platform-factory/platform-factory/discussions). To raise a security concern, [report the concern privately](https://github.com/platform-factory/.github/blob/main/SECURITY.md).

<a name="from-an-alert-to-the-owning-team"></a>
<a name="status-2026-11-29"></a>
<a name="what-pre-registered-means-here"></a>
<a name="citing-and-archives"></a>
<a name="provenance"></a>
<a name="how-this-was-built"></a>

## Project information

Ronak Patel maintains this project. It was built with AI coding agents, which wrote code, ran tests, and wrote these pages under the maintainer's direction. The results have had no independent review. This is a from-scratch, generic pattern: no client or employer code, config, or data.

For more information, see the following pages:

- [FAQ](docs/FAQ.md)
- [Glossary](docs/GLOSSARY.md)
- [Installation guide](docs/installation.md)
- [Archived production controls](docs/production-controls.md)
- [Test records](docs/build-log/README.md)
- [Where the earlier designs went](docs/adr/0031-main-holds-only-the-current-design.md)
- [Citation](CITATION.cff)
- [Apache 2.0](LICENSE)
- [Attribution](NOTICE)
