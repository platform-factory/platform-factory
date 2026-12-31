# From one service file to a running service

A developer merges a change to Hello World. It reaches development by itself. A pull request then moves it to staging, and another moves it to production. This page explains [how a release moves](#how-a-release-moves) and [how a new service gets there](#add-a-service).

[Security controls](../security.md) · [Where the clusters live](../build-log/trial-layout.md) · [Provisioning sequence](../diagrams/management.md) · [Local trial](../TRY-IT.md) · [Evidence](../build-log/README.md#management-and-domain-trial)

<a name="trace-a-release"></a>

## How a release moves

**The service's own repository decides what runs.** Earlier, every release also needed a change in `platform-config`. That was a second place to edit and a second place to get wrong. Now [one file in platform-apps](#add-a-service) says once what the service has and which environments it goes through. Its own repository has a folder for each environment and workload, such as `k8s/dev/hello-world`, which names the image that runs there.

**Each folder is complete on its own.** `values.yaml` lists every setting, and `Chart.yaml` names a version of the [shared chart](https://github.com/platform-factory/platform-blueprints), a template that turns those settings into Kubernetes YAML. [ADR-0032](../adr/0032-one-chart-and-separate-environments.md) explains why the folders share nothing.

| Step | What happens |
|---|---|
| Merge to `main` | The shared workflow builds, scans and publishes an image. Its tag is the short commit and the time, such as `a1b2c3d4e5f6-20260101T090000Z`. |
| Development | A bot commits the new tag to `k8s/dev/hello-world/values.yaml`. Argo CD in that cluster watches `main` and deploys it. |
| Staging and production | A pull request copies the tag into the same file under `k8s/staging` or `k8s/prod`. The merge is the release. |
| A setting or a new chart version | The same path: change `k8s/dev`, then staging, then production. |
| Roll back | Revert that commit. |

The tag and the automatic releases are for web services and workers. A job or scheduled job names an exact image by digest, a fingerprint of the image's contents. After each merge, a person starts the release by syncing it in Argo CD.

### What protects it

- Each cluster accepts only images from the service's own registry path, whichever of its workloads runs them, with a tag in that format, or a digest for a job or scheduled job. The registry does not let anyone overwrite a tag.
- An *Application* is Argo CD's record of one thing to deploy from Git. Each workload has its own, and Argo CD marks what it creates with that name. The cluster refuses a Deployment, Service, Job or CronJob without the right mark, so one service's repository cannot replace another service, and one workload's folder cannot replace another workload.
- A build with a serious scan finding is not published, unless the finding is in the reviewed, expiring exception list, `scan-exceptions.json` in [platform-workflows](https://github.com/platform-factory/platform-workflows).
- Argo CD undoes manual changes in the cluster.

### What we gave up

- The cluster no longer checks for one approved image. Whoever can change the service's `main` branch, or publish to its registry path, chooses what runs.
- A setting that belongs in every environment is edited three times.
- A new release now also needs GitHub's release downloads, because Argo CD gets the chart from there. It already needed GitHub to read the service's repository. Running services are not affected if GitHub is down.
- The bot can push to `main` without a pull request. GitHub cannot limit it to `k8s/dev`.

### Public addresses

Only production can be public. One file in [edge-config](https://github.com/platform-factory/edge-config) gives a service a web address. Every address gets HTTPS and the Cloud Armor web firewall, and a route file cannot turn either off. Removing the file takes the address down.

**Cloudflare sits in front of the gateway.** It asks every visitor to sign in, until we decide to open a service. The gateway accepts connections only from our Cloudflare site. [ADR-0029](../adr/0029-cloudflare-in-front-of-production.md) explains why both are needed.

**The web firewall also checks whether a request came from Cloudflare's addresses, but only logs the result for now.** A request from anywhere else is still served. This backs up the certificate check and cannot replace it, because every Cloudflare customer shares those addresses. The list is copied by hand into [platform-network](https://github.com/platform-factory/platform-network/blob/main/prod/edge.yaml). Before the rule starts refusing requests, check that list again and make sure the logs show no real visitors from other addresses.

A public service must keep its old copy answering for about a minute after a release replaces it. Otherwise visitors get errors while the load balancer catches up. The shared chart sets this for every HTTP service. The clusters do not refuse a service that leaves it out.

### Status on 30 December 2026

**A change has gone the whole way on GKE, through platform-apps and the shared chart.** On 30 December 2026 (UTC), a merge to Hello World reached development by itself in about two minutes. One pull request then moved it to staging, and another to production. Each was running about 30 seconds after its merge, and Argo CD can take a few minutes longer. The change was to documentation, so the application behaved the same before and after. A second release took the same route later that day. After it, all three clusters moved to [the file format that allows several workloads](../adr/0036-several-workloads-in-one-service.md). Staging and production kept the same container running. Hello World is still the only service, so several workloads together have run only on a throwaway local cluster. Machine access had already moved to its own repository, and networks moved before the staging step.

An earlier run on 27 December also rolled production back. It was before the chart, when the folders were laid out differently. [The live run](../build-log/live-run.md) has its times, the problems and what it does not show.

**Hello World is public, but only behind a sign-in page.** Its rule admits only members of this project's Cloudflare account, and production's gateway refuses anyone who goes around Cloudflare. [The sign-in test](../build-log/sign-in-page.md) covers both. The Cloudflare settings are made by hand and are not in Git.

**We ran our own security test on 28 December 2026.** It found no way in, but it was not an independent audit. We skipped one of its eight parts: signing in from outside the Cloudflare account. The test has not been repeated since production moved to the shared chart. The detailed results are private. The sign-in page stays on until we decide to open the service.

No rule asks for a second approval today, because the project has one maintainer, who cannot approve their own pull request. Three should: production releases in Hello World, public routes in edge-config, and service files in platform-apps. Set them up when a second person joins.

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

**A merge there goes live by itself, production included.** Each cluster's Argo CD reads `main` every few minutes. For each file in a domain the cluster has approved, it renders [one small chart](https://github.com/platform-factory/platform-config/tree/main/fleet/service) from platform-config. In each environment on the service's path, that chart creates three things for each workload: its identity, the limits on what its folder may create, and the Application that deploys it. [ADR-0033](../adr/0033-one-file-per-service.md) explains why.

1. **Write the repository.** In a checkout of [platform-domains](https://github.com/platform-factory/platform-domains#start-a-service), `./pf new status-api --domain orders --profile http` fills in a starter on your laptop. Its environment folders deploy nothing yet. [Try it](../TRY-IT.md#start-a-new-service).
2. **Create it on GitHub and protect `main`.** This takes an organization owner's login, used by the owner or by an agent acting for them. `./pf new` prints the commands.
3. **Open one pull request in platform-apps** with the service's file. The `service files` check compares it with the domain's record and with GitHub.
4. **Release from the service's own repository**, as [above](#how-a-release-moves). Build, test and scan the image, then name it in the workload's folder under `k8s/dev`.

The clusters accept a container in any language. They check where the image comes from, not what is in it. The container must run as a numeric non-root user on a read-only filesystem. An `http` service answers on port 8080 and returns success for `GET /healthz`. The starter's `workload.yaml` still records a language and version, and `./pf validate-build` knows only .NET 10 and Python 3.13. Nothing in the clusters reads that file.

**Two steps need an administrator.** A new service may use the [shared publish workflow](https://github.com/platform-factory/platform-workflows#publish-a-service) once platform-access allows its repository. The first service in a new domain also needs that domain handed to each cluster. Until then its file does nothing, and nothing reports that.

The [domain record](https://github.com/platform-factory/platform-domains/blob/main/domains/orders/domain.yaml) names the owning group and the environments the domain may use. The management planner uses a specific revision of it. A platform administrator has to update that input when the domain changes.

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
| Application signals | [OpenTelemetry Collector](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/observability) | The development Collector accepts metrics, logs and traces. Its diagnostic counters establish receipt. Retention, alerts and paging require additional configuration. |
| Secrets | [Sealed Secrets](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/secrets) | The development controller can validate an encrypted sample. Hello World runs without secret mounts or secret-backed environment variables. |

**A new service gets no secrets or telemetry yet.** Both still read the older list of services that management sends, not platform-apps.

See [ADR-0026](../adr/0026-management-and-domain-boundaries.md), [ADR-0033](../adr/0033-one-file-per-service.md) and [ADR-0036](../adr/0036-several-workloads-in-one-service.md) for the ownership rules, and [the pilot log](../build-log/development-pilot.md) for observed results.
