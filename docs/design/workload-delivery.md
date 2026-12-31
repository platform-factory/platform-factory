# From one service file to a running service

A team [registers a service](#add-a-service) once, then [releases from its own repository](#how-a-release-moves). Publishing an image makes it available. A release chooses which workload runs that image in which environment.

[Security controls](../security.md) · [What runs today](../../README.md#what-runs-today) · [Provisioning sequence](../diagrams/management.md) · [Local trial](../TRY-IT.md) · [Test records](../build-log/README.md)

<a name="trace-a-release"></a>

## How a release moves

[One file in platform-apps](#add-a-service) lists the workloads and their path through the environments. In the service repository, each workload has a folder in each environment, such as `k8s/dev/hello-world`. Its `values.yaml` names the image and settings. Its `Chart.yaml` chooses a version of the [shared chart](https://github.com/platform-factory/platform-blueprints) that turns those settings into Kubernetes YAML. [ADR-0032](../adr/0032-one-chart-and-separate-environments.md) explains why each folder is self-contained.

**Hello World automates its development release.** Its [GitHub workflow](https://github.com/platform-factory/hello-world/blob/main/.github/workflows/publish.yml) has a second job that the starters do not include.

| Step | What happens in Hello World |
|---|---|
| Merge a change outside `k8s/` to `main` | The [Hello World publisher](https://github.com/platform-factory/platform-workflows#hello-world) builds, tests, scans and publishes an image. The tag combines the short commit and UTC build time, such as `a1b2c3d4e5f6-20260101T090000Z`. |
| Development | A bot uses a stored deploy key to commit the tag to `k8s/dev/hello-world/values.yaml`. Argo CD watches `main` and deploys it. |
| Staging and production | A pull request copies the same tag to staging. A second takes it to production. Each merge releases that version. |
| Change a setting or chart version | Edit the workload folder in development first, then staging and production. A change confined to `k8s/` skips the image build. |
| Roll back | Revert the release commit for that environment. |

**Other services choose when to release.** The [shared publisher](https://github.com/platform-factory/platform-workflows#publish-a-service) returns the published image tag and digest. The team updates its deployment files separately. [Loki, Mimir and Grafana](../adr/0041-tools-as-ordinary-services.md) use pull requests, first for `shared-nonprod`, then for `shared-prod`.

For an HTTP service or worker, put the tag in the workload's `values.yaml`. Argo CD syncs the change on merge. For a job or scheduled job, use an exact image digest and sync the release manually in Argo CD.

### What protects it

- Each cluster accepts only images from the service's own registry path, whichever of its workloads runs them, with a tag in that format, or a digest for a job or scheduled job. The registry does not let anyone overwrite a tag.
- An *Application* is Argo CD's record of one thing to deploy from Git. Each workload has its own, and Argo CD marks what it creates with that name. The cluster refuses a Deployment, Service, Job or CronJob without the right mark, so one service's repository cannot replace another service, and one workload's folder cannot replace another workload.
- [Both publishers](https://github.com/platform-factory/platform-workflows#review-a-scan) block high or unscored findings unless a reviewed exception applies. Hello World reads temporary exceptions from `scan-exceptions.json`. The shared publisher reads `scan-exceptions/<service>.json`, which also supports a verified fix in a packaged program's base image.
- Argo CD automatically corrects manual changes to the resources it manages for HTTP services and workers. Jobs and scheduled jobs require a manual sync.

### What we gave up

- The cluster no longer checks for one approved image. Whoever can change the service's `main` branch, or publish to its registry path, chooses what runs.
- A setting shared across environments needs an edit in each one.
- A new release now also needs GitHub's release downloads, because Argo CD gets the chart from there. It already needed GitHub to read the service's repository. Running services are not affected if GitHub is down.
- Hello World's deploy key lets the bot push to `main` without a pull request. Its write access extends beyond `k8s/dev`.

### Public addresses

Only production can be public. One file in [edge-config](https://github.com/platform-factory/edge-config) gives a service a web address. Every address gets HTTPS and the Cloud Armor web firewall, and a route file cannot turn either off. Removing the file takes the address down.

**Cloudflare asks visitors to sign in.** It presents a client certificate when connecting to the gateway. The gateway validates that certificate on every connection. [ADR-0029](../adr/0029-cloudflare-in-front-of-production.md) explains the two checks.

**The web firewall also checks whether a request came from Cloudflare's addresses, but only logs the result for now.** That rule alone rejects no traffic. The gateway still requires the client certificate. This backs up the certificate check and cannot replace it, because every Cloudflare customer shares those addresses. The list is copied by hand into [platform-network](https://github.com/platform-factory/platform-network/blob/main/prod/edge.yaml). Before the rule starts refusing requests, check that list again and make sure the logs show no real visitors from other addresses.

A public service must keep its old copy answering for about a minute after a release replaces it. Otherwise visitors get errors while the load balancer catches up. The shared chart sets this for every HTTP service. The clusters do not refuse a service that leaves it out.

### Status on 30 December 2026

**A change has gone the whole way on GKE, through platform-apps and the shared chart.** On 30 December 2026 (UTC), a merge to Hello World reached development by itself in about two minutes. One pull request then moved it to staging, and another to production. Each was running about 30 seconds after its merge, and Argo CD can take a few minutes longer. The change was to documentation, so the application behaved the same before and after. A second release took the same route later that day. After it, all three clusters moved to [the file format that allows several workloads](../adr/0036-several-workloads-in-one-service.md). Staging and production kept the same container running. At the time, Hello World was the only service. We had tested several workloads in one service only on a throwaway local cluster. Machine access had already moved to its own repository, and networks moved before the staging step.

An earlier run on 27 December also rolled production back. It was before the chart, when the folders were laid out differently. [The live run](../build-log/live-run.md) has its times, the problems and what it does not show.

**Hello World's public address requires sign-in.** Cloudflare is configured to admit members of this project's account. In the [sign-in test](../build-log/sign-in-page.md), direct requests without a trusted client certificate failed. Direct requests with the valid certificate could reach Hello World. The Cloudflare settings are made by hand and are outside Git.

**We tested access on 28 December 2026.** This was an internal check. We did not try signing in from outside the Cloudflare account. The test has not been repeated since production moved to the shared chart. The detailed results are private. The sign-in page stays on until we decide to open the service.

The project has one maintainer. When a second reviewer joins, require independent approval for production releases, public routes in `edge-config` and registrations in `platform-apps`.

<a name="bring-your-own-container"></a>
<a name="register-a-workload"></a>

## Add a service

**Every service has one file in [platform-apps](https://github.com/platform-factory/platform-apps).** This is Hello World's, `orders/hello-world.yaml`:

```yaml
repositoryId: "1495124721"
pathVersion: reference@1
state: active
workloads:
  hello-world: {profile: http}
```

The folder is the domain. The file name is the service, and also its repository and its image.

| Line | Meaning |
|---|---|
| `repositoryId` | GitHub's number for the repository |
| `pathVersion` | The environments its releases go through, in order. `reference@1` is development, staging, production |
| `state` | `active`, or `retired` for a service that is gone. The file stays, so nobody can take the name |
| `workloads` | Each part that runs on its own, with its kind: `http`, `worker`, `job` or `cronjob` |

**A service can have several workloads that run one image**, such as a web server, a worker and a job that changes the database. Each has its own identity, its own folder and its own release. In the cluster, the worker of `checkout` is called `checkout--worker`. A workload named like its service keeps the plain name. [ADR-0036](../adr/0036-several-workloads-in-one-service.md) explains why.

**Registration can affect production.** Each cluster's Argo CD reads `platform-apps` on `main` every few minutes. For an approved domain on the service's path, the [service chart](https://github.com/platform-factory/platform-config/tree/main/fleet/service) creates each workload's identity, permissions and Argo CD Application. That Application can deploy an image already named in the service repository. A starter with `tag: unpublished` deploys nothing. [ADR-0033](../adr/0033-one-file-per-service.md) explains the choice.

**Before the first service in a domain**, ask an administrator to confirm that management has handed the [domain record](https://github.com/platform-factory/platform-domains/blob/main/domains/orders/domain.yaml) to each cluster. The planner reads a pinned revision. An administrator updates that revision when the domain changes. Until the handoff, the service file has no effect and the checks cannot tell you why.

1. **Check your Git identity.** In [platform-domains](https://github.com/platform-factory/platform-domains#start-a-service), `./pf new status-api --domain orders --profile http` creates a local starter and commits it with your configured name and email. [Try it locally](../TRY-IT.md#start-a-new-service).
2. **Publish the repository and protect `main`.** Review the files and commit history first. The [registration check](https://github.com/platform-factory/platform-apps/blob/main/scripts/check_apps.py) requires a public repository. The HTTP endpoint starts private. `./pf new` prints the commands, which require an organization owner's login here.
3. **Register the service.** Open a pull request in `platform-apps` with the service file. The `service files` check compares it with the domain record and GitHub.
4. **Set up publishing.** The starter runs checks. Add the [publishing workflow](https://github.com/platform-factory/platform-workflows#publish-a-service), its three variables, a Dockerfile if needed and `tests/image.sh`. [Publishing access](https://github.com/platform-factory/platform-access#let-a-service-publish-its-image) takes two pull requests and an administrator sync.
5. **Release from the service repository.** After the build publishes an image, [verify its origin](https://github.com/platform-factory/platform-workflows#verify-provenance-before-a-release). Set its repository path and tag or digest in `k8s/dev/<workload>/values.yaml`. Open a pull request, then [promote the same image](#how-a-release-moves).

The clusters accept containers in any language. Use a numeric non-root user and a read-only filesystem. An `http` service listens on port 8080 and returns success for `GET /healthz`. The optional `./pf validate-build` check of `workload.yaml` knows only .NET 10 and Python 3.13. Nothing in the clusters reads that file.

### Stop a service

**A merge never stops a running service.** Remove its public address first, if it has one. Then set `state: retired`, or remove one workload's line. A person then [removes it from the cluster](https://github.com/platform-factory/platform-config/tree/main/fleet#stop-a-service). Until that is done, it keeps running and keeps taking releases.

## Connect people to a domain

Most of the rest of this page comes from the private trial of mid-December 2026. A link to a fixed commit opens the version we tested. The code on `main` has moved on since then.

The Orders record uses the logical key `orders-engineering`. Two systems use that key.

| Purpose | Mapping | What to verify |
|---|---|---|
| Review changes to a service | [The catalogue](https://github.com/platform-factory/platform-domains/blob/main/catalog.yaml) maps the key to a GitHub team. `./pf new` writes that team into the new repository's CODEOWNERS file, GitHub's list of who reviews what. | GitHub ignores the team until it exists and can write to the repository. No rule requires its approval today. |
| Observe the environment | [Private settings for each environment](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/docs/domain-groups.md) map the key to an existing Google Group. | The [planner](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps/files/plan.py) requests cluster discovery in the platform project and monitoring access in the domain project. The [namespace role](https://github.com/platform-factory/platform-config/blob/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/dev/templates/domains.yaml) permits observation, including pod logs. |

Use the team’s primary email and confirm membership with the directory administrator. Leave the mapping empty when nobody needs access. The Google Group grants no GitHub review rights.

For a cluster created without groups, follow the [migration guidance](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/docs/domain-groups.md#clusters-originally-installed-without-groups). Updating the settings Secret alone leaves the retired bootstrap jobs inactive. A conflicting cluster definition stops the writer before it grants new access. Check both cloud and namespace permissions after a change, including explicit removal of old grants.

The [observer trial](https://github.com/platform-factory/platform-config/pull/63) used a synthetic group and a temporary namespace. It checked read access and denied writes, Secret reads and cross-namespace reads. A real member’s login and effective access need separate verification. Workload data grants use the workload identity.

## What else can run

The [fleet chart](https://github.com/platform-factory/platform-config/tree/main/fleet#container-workloads) supports an HTTP service, a background worker, a one-off Job and a scheduled CronJob. A person starts each release of a Job or CronJob. The [optional .NET starter](https://github.com/platform-factory/template-dotnet-webapi) provides a sample HTTP implementation. In a [development admission test](https://github.com/platform-factory/platform-config/pull/64), GKE accepted valid worker, Job and CronJob dry runs and rejected six altered requests. Those checks stopped at admission.

A separate [operator test](../build-log/development-pilot.md#scheduled-execution) scheduled a CronJob in an isolated namespace. The controller created a Job and pod. The approved image ran `dotnet --list-runtimes` and exited successfully. The operator removed the namespace and temporary admission rules. The test demonstrates scheduling and execution for that command. The normal Argo CD release path for a team’s batch workload still needs an end-to-end test, including failure handling and cleanup.

| Need | Where to look | Scope |
|---|---|---|
| Managed data | [Request review and planner](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb/resources) | A workload may request dedicated data or share a resource within its domain. The planner emits a proposal. A separate operator reconciles grants and verifies revocation. |
| Private traffic | [Route preview](https://github.com/platform-factory/edge-config/tree/e1708da611184fa35ccb88a7acf643339aa4bed6/fleet) | The [Envoy test](https://github.com/platform-factory/edge-config/tree/e1708da611184fa35ccb88a7acf643339aa4bed6/fleet/private) used synthetic credentials on GKE. The [kgateway trial](https://github.com/platform-factory/edge-config/blob/e1708da611184fa35ccb88a7acf643339aa4bed6/fleet/private/kind.md) ran in disposable local clusters. Publishing a public API needs separate review, DNS, certificates and edge protection. |
| Service identity | [Istio experiment](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/mesh) | A second copy of Hello World tested mutual TLS and caller identity in a separate namespace. The ordinary Orders deployment ran without a mesh sidecar. |
| Application signals | [OpenTelemetry Collector](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/observability) | In the development trial, the collector received metrics, logs and traces from applications. Its diagnostic counters established receipt. |
| Secrets | [Sealed Secrets](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/secrets) | The development controller could validate an encrypted sample. Hello World runs without secret mounts or secret-backed environment variables. |

**What a new service gets today.** In the reference deployment, the [machine-level collector](https://github.com/platform-factory/platform-config/tree/main/fleet/tools) reads container logs and usage metrics automatically. Keep secrets and personal data out of logs. A service file does not configure the earlier application telemetry or secret delivery features.

See [ADR-0026](../adr/0026-management-and-domain-boundaries.md), [ADR-0033](../adr/0033-one-file-per-service.md) and [ADR-0036](../adr/0036-several-workloads-in-one-service.md) for the ownership rules, and [the pilot log](../build-log/development-pilot.md) for observed results.
