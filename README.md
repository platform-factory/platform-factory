# Platform Factory

This is the place to start with Platform Factory, a developer platform for Kubernetes on Google Cloud. This repository has the design, the reasons behind it, and the guides for running it yourself.

The platform is split across several repositories. Each one holds one kind of change, so the people who own that part can review it. To release a service, a team only needs that service's repository.

To look around, choose a starting point:

- [Run the Python demo locally](docs/TRY-IT.md#run-the-python-demo)
- [Follow a release](docs/design/workload-delivery.md#how-a-release-moves)
- [Explore the architecture](docs/diagrams/management.md)
- [Review the controls](docs/security.md)

<a name="start-here"></a>

## What a team decides, and what the platform checks

A team knows its own service best, so it decides how the service is built and when it's released. The platform sets the limits, and they're the same for every service. Because the limits are checked automatically, a release can't change the rules for other teams. Who approves a release is up to your organization.

The following table shows how that splits up:

| The team decides | The platform checks |
|---|---|
| Language, dependencies, and tests | The [publish workflow](https://github.com/platform-factory/platform-workflows#publish-a-service) builds and scans the image. Only [approved repositories](https://github.com/platform-factory/platform-access#let-a-service-publish-its-image) can publish one. |
| Which version runs in each environment | The image belongs to that service |
| Which data the service needs | Access is granted separately, and only to what was approved |
| Who should reach the service | A public address is [a separate change](https://github.com/platform-factory/edge-config), in a different repository |

A service joins the platform with [one file](https://github.com/platform-factory/platform-apps/blob/main/orders/hello-world.yaml). This one registers Hello World, an example service, in the Orders domain:

```yaml
repositoryId: "1495124721"
pathVersion: reference@1
state: active
workloads:
  hello-world: {profile: http}
```

The file says where the service's code is, which environments it goes through, and what kind of workload it is. The limits aren't in the file, because a team doesn't set them.

> **Caution:** Merging this file registers the service in every environment on its path, including production. If the service already names an image there, it can start running.

For the steps, see [Add a service](docs/design/workload-delivery.md#add-a-service).

<a name="the-repos"></a>

## Where each change goes

Each kind of change has its own repository. GitHub sets permissions and required checks for each repository, so you can decide separately who approves each kind of change.

That depends on how your organization is set up. One platform team might own all of it. Another organization might have a network team, or ask for a security approval on public addresses, or let teams approve their own changes.

The repositories are grouped by how much a change can affect, which helps when you decide how much review each one needs.

The following changes affect one service:

| To change this | Go to | Takes effect |
|---|---|---|
| Code, settings, or the version that runs | The service's own repository, such as [`hello-world`](https://github.com/platform-factory/hello-world) | On merge. Jobs and scheduled jobs also need a person to start the release. |
| Where a service is registered to run | [`platform-apps`](https://github.com/platform-factory/platform-apps) | On merge |
| A public address | [`edge-config`](https://github.com/platform-factory/edge-config) | On merge |

The following changes can affect every service:

| To change this | Go to | Takes effect |
|---|---|---|
| Default security settings, health checks, and shutdown | [`platform-blueprints`](https://github.com/platform-factory/platform-blueprints) | When a service moves to the new version |
| How images are built and scanned | [`platform-workflows`](https://github.com/platform-factory/platform-workflows) | When a service moves to the new version |
| What a cluster allows | [`platform-config`](https://github.com/platform-factory/platform-config) | When an administrator applies it |

The following changes affect the foundation that everything runs on:

| To change this | Go to | Takes effect |
|---|---|---|
| Which domains exist, and where they can run | [`platform-domains`](https://github.com/platform-factory/platform-domains) | When an administrator applies it |
| Environments, with their projects and clusters | [`platform-management`](https://github.com/platform-factory/platform-management) | When an administrator applies it |
| Networks, and the public gateway's address and firewall | [`platform-network`](https://github.com/platform-factory/platform-network) | When an administrator applies it |
| What the clusters can do in Google Cloud, and who can publish images | [`platform-access`](https://github.com/platform-factory/platform-access) | When an administrator applies it |
| The management cluster | [`platform-bootstrap`](https://github.com/platform-factory/platform-bootstrap/tree/main/management) | When an administrator runs Terraform |

Removing a file from `platform-network` or `platform-access` doesn't remove the network or the access. Someone has to do that by hand.

<a name="the-pattern-in-five-sentences"></a>
<a name="adapting-the-design-for-production"></a>

## Make it your own

The design comes down to four rules:

- Everything runs in a container.
- Git decides what runs.
- A release doesn't give a service more access.
- Environments and domains are separate from each other.

It also comes with a set of tools, so you don't have to pick and connect them yourself: Argo CD for releases, Config Connector for cloud resources, Loki, Mimir, and Grafana for logs and metrics, Trivy and Falco for security, GitHub runners for private repositories, and Pulp for packages.

Some things depend on your organization, so you decide them:

- **Environments.** You pick [the names and how many there are](https://github.com/platform-factory/platform-management#environments).
- **Approvals.** You decide who reviews each kind of change, and turn on the GitHub rules that require it.
- **Sign-in.** The public gateway can sit behind an identity provider, use API keys, or be open.

Setting it up is hands-on. You operate several repositories, run some of the management steps yourself, and pay for the clusters. To see what's involved, read [Plan a Google Cloud installation](docs/installation.md).

The [installer](installer/README.md) in this repository sets up an earlier version of the design. To use the current one, follow [the steps for a fork](docs/installation.md#1-decide-what-you-will-operate).

<a name="what-runs-today"></a>
<a name="project-status"></a>
<a name="development-pilot"></a>
<a name="what-this-does-not-show"></a>
<a name="from-an-alert-to-the-owning-team"></a>
<a name="status-2026-11-29"></a>
<a name="what-pre-registered-means-here"></a>
<a name="citing-and-archives"></a>
<a name="provenance"></a>
<a name="how-this-was-built"></a>

## Project information

Ronak Patel maintains this project. It was built with AI coding agents, which wrote code, ran tests, and wrote these pages under the maintainer's direction. The results have had no independent review. This is a from-scratch, generic pattern: no client or employer code, config, or data.

Questions and ideas are welcome in [Discussions](https://github.com/platform-factory/platform-factory/discussions). To raise a security concern, [report it privately](https://github.com/platform-factory/.github/blob/main/SECURITY.md).

For more information, see the following pages:

- [FAQ](docs/FAQ.md)
- [Glossary](docs/GLOSSARY.md)
- [Design decisions](docs/adr/README.md)
- [Test records](docs/build-log/README.md)
- [Citation](CITATION.cff)
- [Apache 2.0 license](LICENSE)
- [Attribution](NOTICE)
