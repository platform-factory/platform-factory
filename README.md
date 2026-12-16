# Platform Factory

**Installing in a new organization?** Start with the [administrator guide](installer/README.md) and run `./pf init` in this repository. The installation candidate is local and unpublished. Its [12 companion pins](installer/manifest.json) differ from the [earlier adoption trial](docs/releases/adoption-candidate/README.md). The developer commands below run in the separate platform-domains repository.

Platform Factory is an opinionated engineering environment for teams that build and run software on Kubernetes. It brings together container builds, releases, networking, access and telemetry. The working example runs on Google Cloud.

**The Orders team can propose a release without permission to administer a cluster, create a VM or change the network.** The team owns the code and tests. The platform checks which image can run, where it runs and which identity it uses.

[Run the Python demo](docs/TRY-IT.md#run-the-python-demo) · [Explore the architecture](docs/diagrams/management.md) · [See the security controls](docs/security.md) · [Plan an installation](docs/installation.md)

[Review the local enterprise candidate](docs/releases/enterprise-candidate/README.md) · [See what was tested](docs/build-log/enterprise.md)

## Start here

Imagine you need to ship a change to an Orders API. Your first task is to name the workload and its owner. A developer or coding agent can preview the same registration from a [registry checkout](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb#run-the-local-trial).

```sh
./pf workload create orders-api --domain orders --profile http --dry-run
```

The command prints a proposed registration without writing a file. Run `./pf demo` to simulate approval, start a Python service on your laptop and check its HTTP responses. The demo repeats the registration and verifies that the service still works.

Teams choose a supported language and runtime version. The [local container profiles](docs/design/workload-delivery.md#bring-your-own-container) cover HTTP services, workers, Jobs and CronJobs. The private Google Cloud trial uses the separate .NET Hello World example.

| You decide | The platform handles |
|---|---|
| Application source, dependencies, tests and supported runtime | A central workflow selects the approved recipe and records build evidence. |
| Which version to propose for development | The environment’s Argo CD deploys the selected revision and image digest. Kubernetes rejects a different image. |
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

The [three-cluster pilot](docs/build-log/trial-layout.md) has one management cluster, one development cluster and one staging cluster. Terraform bootstraps management. Config Connector provisions the environments. Each environment has its own Shared VPC and Argo CD.

A [fresh development request](docs/build-log/isolated-rehearsal.md) went from merge to a verified private response in 19 minutes 59 seconds. It used an approved workload, private settings and a separate registry watcher. Replaying the request kept both project numbers, the cluster and the running pod.

During a [live rollout and rollback](docs/build-log/development-pilot.md#independent-releases), development changed versions while the management Argo CD application controller was stopped. Staging kept the same pod and image. The [scheduled task](docs/build-log/development-pilot.md#scheduled-execution) ran separately under the batch policies.

<a name="adapting-the-design-for-production"></a>
<a name="what-this-does-not-show"></a>

**[v0.2.0 technical preview](docs/releases/v0.2.0/README.md)** · [Pinned repositories](docs/releases/v0.2.0/manifest.json) · [Upgrade from v0.1.0](docs/releases/v0.2.0/README.md#upgrade)

The cloud trial used a private, platform-owned Hello World service. A platform administrator prepares the project and identity grants. Independent owner approval, real team access, public traffic, production recovery and an external monitoring backend remain open. [Read the validation summary](docs/validation.md).

## The repos

| Task | Repository |
|---|---|
| Establish management and provision environments | [platform-bootstrap](https://github.com/platform-factory/platform-bootstrap/tree/main/management) and [platform-management](https://github.com/platform-factory/platform-management) |
| Register a domain or request a workload | [platform-domains](https://github.com/platform-factory/platform-domains) |
| Try a local Python service | [Python example](https://github.com/platform-factory/platform-domains/tree/main/examples/python-http) |
| Start with a container profile | [template-container](https://github.com/platform-factory/template-container) |
| Start a .NET HTTP service | [template-dotnet-webapi](https://github.com/platform-factory/template-dotnet-webapi) |
| Inspect a running example and its build | [hello-world](https://github.com/platform-factory/hello-world) and [platform-workflows](https://github.com/platform-factory/platform-workflows) |
| Select a release or review admission policy | [platform-config](https://github.com/platform-factory/platform-config/tree/main/fleet) |
| Review a proposed API route | [edge-config](https://github.com/platform-factory/edge-config/tree/main/fleet) |

<a name="from-an-alert-to-the-owning-team"></a>
<a name="status-2026-11-29"></a>
<a name="what-pre-registered-means-here"></a>
<a name="citing-and-archives"></a>
<a name="provenance"></a>
<a name="how-this-was-built"></a>

## Project information

Maintained by Ronak Patel. [FAQ](docs/FAQ.md) · [Discussions](https://github.com/platform-factory/platform-factory/discussions) · [Report a security concern](https://github.com/platform-factory/.github/blob/main/SECURITY.md)

[How this was built](docs/archive/README.md#how-this-was-built) · [Earlier work and test records](docs/archive/README.md) · [Citation](CITATION.cff) · [Apache 2.0](LICENSE) · [Attribution](NOTICE)
