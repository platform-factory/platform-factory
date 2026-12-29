# Platform Factory

Platform Factory is an opinionated engineering environment for teams that build and run software on Kubernetes. It brings together container builds, releases, networking, access and telemetry. The working example runs on Google Cloud.

**The Orders team can propose a release without permission to administer a cluster, create a VM or change the network.** The team owns the code and tests. The platform checks which image can run, where it runs and which identity it uses.

[Run the Python demo](docs/TRY-IT.md#run-the-python-demo) · [Explore the architecture](docs/diagrams/management.md) · [See the security controls](docs/security.md) · [Plan an installation](docs/installation.md)

[Production controls we designed and archived](docs/production-controls.md)

## Start here

Imagine you need to ship a change to an Orders API. Your first task is to name the workload and its owner. A developer or coding agent can preview the same registration from a [registry checkout](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb#run-the-local-trial).

```sh
./pf workload create orders-api --domain orders --profile http --dry-run
```

Run it in that checkout, not in this repository. It prints a proposed registration without writing a file. Then run `./pf demo` there to simulate approval, start a Python service on your laptop and check its HTTP responses. The demo repeats the registration and verifies that the service still works.

Teams choose a supported language and runtime version. The [local container profiles](docs/design/workload-delivery.md#bring-your-own-container) cover HTTP services, workers, Jobs and CronJobs. The Google Cloud clusters run a separate .NET Hello World service.

| You decide | The platform handles |
|---|---|
| Application source, dependencies, tests and supported runtime | A shared workflow builds, scans and publishes the image. It supports Hello World today. |
| When to merge, and when to promote to staging and production | Argo CD [deploys what your repository names](docs/design/workload-delivery.md#how-a-release-moves). Kubernetes rejects images from anywhere else. |
| Which data the service needs | The domain has a separate cloud project. A request for data access gets its own review. |
| Who should call the API | Services start private. Exposing one requires a separate route decision. |

<a name="the-pattern-in-five-sentences"></a>

## What makes it opinionated

Application code runs in containers. Each deployable workload has its own repository and identity. The design gives each domain a namespace and a Google Cloud project in each environment it uses. Teams can request a shared data resource or one for a single workload.

The preview provisions the Orders example. Adding another domain requires changes to the [management planner](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps/files/plan.py#L126-L141). The generic starter creates repositories locally with simulated approval.

You should be able to hand over the steering wheel for routine infrastructure work. Pick the workload and the environment. The platform checks the destination, identity and image. A request to expose the API to the internet takes a different path with its own review.

[Eight design decisions](docs/adr/README.md) · [What a developer or agent can change](docs/security.md) · [Follow a release](docs/design/workload-delivery.md)

<a name="development-pilot"></a>
<a name="project-status"></a>

## What runs today

**As of 28 December 2026, four clusters are running on Google Cloud: management, development, staging and production.** Terraform builds management. Config Connector, which runs there, builds the other three. Each of those has its own network and its own Argo CD. In an earlier test, development [released and rolled back](docs/build-log/development-pilot.md#independent-releases) while management's Argo CD controller was stopped.

**One change has gone all the way from merge to production.** On 27 December 2026, a merge to Hello World reached development by itself in about six minutes. One pull request moved it to staging, a second moved it to production, and a third rolled production back in under two minutes. [The live run](docs/build-log/live-run.md) has the times and what went wrong.

**There is no public demo to click.** Hello World has a web address, but Cloudflare asks every visitor to sign in, and only members of this project's Cloudflare account can. Production's gateway [refuses anyone who goes around Cloudflare](docs/build-log/sign-in-page.md).

Production runs on regular machines. The other three clusters use [cheaper Spot machines](docs/adr/0030-spot-machines-outside-production.md), which Google can take back at any time.

<a name="adapting-the-design-for-production"></a>

### What this does not show

- **A second person approving anything.** The project has one maintainer. The approval rules for production releases and public addresses exist, but they are switched off.
- **Real use.** Hello World is one small service with fixed text and no data. It runs as one copy. Our release checks sent it at most about ten requests a second.
- **Day-to-day operations.** Alerts to a person on call and recovery of a whole cluster are untested.

### The last published version is older

[v0.2.0](docs/releases/v0.2.0/README.md) is a technical preview, published on 14 December 2026 (UTC). It has no production, and it releases services in a different way. The [validation summary](docs/validation.md) covers that version. In one of its tests, a [new development environment](docs/build-log/isolated-rehearsal.md) went from merge to a working private service in 19 minutes 59 seconds. [Pinned repositories](docs/releases/v0.2.0/manifest.json) · [Upgrade from v0.1.0](docs/releases/v0.2.0/README.md#upgrade)

### Installing it in your own organization

Start with the [administrator guide](installer/README.md) and run `./pf init` in this repository. The installer is a local, unpublished candidate. Its [companion pins](installer/manifest.json) differ from the [earlier adoption trial](docs/releases/adoption-candidate/README.md).

## The repos

| Task | Repository |
|---|---|
| Establish management and provision environments | [platform-bootstrap](https://github.com/platform-factory/platform-bootstrap/tree/main/management) and [platform-management](https://github.com/platform-factory/platform-management) |
| Register a domain or request a workload | [platform-domains](https://github.com/platform-factory/platform-domains) |
| Try a local Python service | [Python example](https://github.com/platform-factory/platform-domains/tree/main/examples/python-http) |
| Start with a container profile | [template-container](https://github.com/platform-factory/template-container) |
| Start a .NET HTTP service | [template-dotnet-webapi](https://github.com/platform-factory/template-dotnet-webapi) |
| Inspect a running example, its build and its releases | [hello-world](https://github.com/platform-factory/hello-world) and [platform-workflows](https://github.com/platform-factory/platform-workflows) |
| Review what each cluster allows to run | [platform-config](https://github.com/platform-factory/platform-config/tree/main/fleet) |
| Give a service a web address | [edge-config](https://github.com/platform-factory/edge-config) |

<a name="from-an-alert-to-the-owning-team"></a>
<a name="status-2026-11-29"></a>
<a name="what-pre-registered-means-here"></a>
<a name="citing-and-archives"></a>
<a name="provenance"></a>
<a name="how-this-was-built"></a>

## Project information

Maintained by Ronak Patel and built with AI coding agents. This is a from-scratch, generic pattern: no client or employer code, config, or data.

[FAQ](docs/FAQ.md) · [Discussions](https://github.com/platform-factory/platform-factory/discussions) · [Report a security concern](https://github.com/platform-factory/.github/blob/main/SECURITY.md)

[How this was built](docs/archive/README.md#how-this-was-built) · [Earlier work and test records](docs/archive/README.md) · [Citation](CITATION.cff) · [Apache 2.0](LICENSE) · [Attribution](NOTICE)
