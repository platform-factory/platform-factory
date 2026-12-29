# From an Orders registration to a running workload

A developer merges a change to Hello World. It reaches development by itself. A pull request then moves it to staging, and another moves it to production. The [current design](#how-a-release-moves) explains each step.

[Security controls](../security.md) · [Where the clusters live](../build-log/trial-layout.md) · [Provisioning sequence](../diagrams/management.md) · [Local trial](../TRY-IT.md) · [Evidence](../build-log/README.md#management-and-domain-trial)

The [v0.2.0 manifest](../releases/v0.2.0/manifest.json) records the companion revisions, both pilot selections and the separate signed candidate.

## How a release moves

**The service's own repository decides what runs.** Earlier, every release also needed a change in `platform-config`. That was a second place to edit and a second place to get wrong. Now the platform registers a service once, and its `k8s/dev`, `k8s/staging` and `k8s/prod` folders name the image each environment runs.

| Step | What happens |
|---|---|
| Merge to `main` | The shared workflow builds, scans and publishes an image. Its tag is the short commit and the time, such as `a1b2c3d4e5f6-20260101T090000Z`. |
| Development | A bot commits the new tag to `k8s/dev`. Argo CD in that cluster watches `main` and deploys it. |
| Staging and production | A pull request copies the tag into `k8s/staging` or `k8s/prod`. The merge is the release. |
| Roll back | Revert that commit. |

### What protects it

- Each cluster accepts only images from the service's own registry path, with a tag in that format. The registry does not let anyone overwrite a tag.
- A build with a serious scan finding is not published, unless the finding is in the reviewed, expiring exception list, `scan-exceptions.json` in [platform-workflows](https://github.com/platform-factory/platform-workflows).
- Argo CD undoes manual changes in the cluster.

### What we gave up

- The cluster no longer checks one exact image digest. Whoever can change the service's `main` branch, or publish to its registry path, chooses what runs.
- A change in `k8s/base` reaches every environment at once.
- The bot can push to `main` without a pull request. GitHub cannot limit it to `k8s/dev`.

### Public addresses

Only production can be public. One file in [edge-config](https://github.com/platform-factory/edge-config) gives a service a web address. Every address gets HTTPS and the Cloud Armor web firewall, and a route file cannot turn either off. Removing the file takes the address down.

**Cloudflare sits in front of the gateway.** It asks every visitor to sign in, until a security test has passed. The gateway accepts connections only from our Cloudflare site. [ADR-0029](../adr/0029-cloudflare-in-front-of-production.md) explains why both are needed.

**The web firewall also checks whether a request came from Cloudflare's addresses, but only logs the result for now.** A request from anywhere else is still served. This backs up the certificate check and cannot replace it, because every Cloudflare customer shares those addresses. The list is copied by hand into [platform-management](https://github.com/platform-factory/platform-management/pull/27). Before the rule starts refusing requests, check that list again and make sure the logs show no real visitors from other addresses.

A public service must keep its old copy answering for about a minute after a release replaces it. Otherwise visitors get errors while the load balancer catches up. Hello World sets this in [its deployment](https://github.com/platform-factory/hello-world/pull/17). The platform does not enforce it yet.

### Status on 28 December 2026

**One change has gone the whole way on GKE.** A merge to Hello World reached development by itself in six minutes. Pull requests moved it to staging and production, and another rolled production back. [The live run](../build-log/live-run.md) has the times, the problems and what it does not show.

**Hello World is public, but only behind a sign-in page.** Its rule admits only members of this project's Cloudflare account, and production's gateway refuses anyone who goes around Cloudflare. [The latest test](../build-log/sign-in-page.md) covers both. Hello World has not had a security test, so keep the sign-in page on. The Cloudflare settings are made by hand and are not in Git.

Two approvals are switched off because the project has one maintainer, who cannot approve their own pull request: production releases in Hello World, and public routes in edge-config. Switch both on when a second person joins.

The rest of this page describes the v0.2.0 trial, where a platform change selected every release by digest.

## Bring your own container

Select a language and quoted version in the root workload record. Keep the runtime profile separate from the build.

```yaml
name: orders-api
domain: orders
runtime: http
build:
  language: dotnet
  version: "10"
dependencies: []
```

Registration accepts .NET 10 HTTP and Python 3.13 HTTP, worker, job and cronjob profiles. The image comes from your repository’s Dockerfile. The shared publishing workflow supports Hello World today. The [Python demo](../TRY-IT.md#run-the-python-demo) demonstrates local behavior only.

1. In `platform-domains`, preview `./pf workload create orders-api --domain orders --profile http --dry-run`. Registration selects the domain, name and profile. It contains no image and grants no release approval.
2. The [generic starter](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb/templates/container) supplies a workload record and empty environment overlays. The [published template](https://github.com/platform-factory/template-container/tree/d1b0f97c381f3a89adfd463240309baaf58b5290) matches the registry starter. The preview keeps its live registration mapping disabled. For live GitHub generation, an operator must [configure a maintained template and trusted worker](https://github.com/platform-factory/platform-domains/blob/bc92863f054a097a82ec68052dd44acfc3836dcb/WORKER.md#prepare-a-sandbox). Existing source repositories are never silently adopted.
3. Run domain tests on the reviewed source. Build, test and scan the image. Keep the scan result with the release. For HTTP, provide a numeric non-root user, a read-only filesystem, port 8080 and `GET /healthz`.
4. Use the [fleet tools](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/containers) to prepare a candidate in one overlay. Review it against the approved registration and build evidence. In the separate release request match the profile, repository ID, overlay commit and digest. The chart cannot verify team membership or the image’s origin.

The local exercise checks configuration. The live pilot below demonstrates the .NET fixture.

## Register a workload

The [domain record](https://github.com/platform-factory/platform-domains/blob/bc92863f054a097a82ec68052dd44acfc3836dcb/domains/orders/domain.yaml) names the owning group and allowed environments. The management planner verifies a specific revision of that record. A platform administrator has to update the approved input when the domain changes.

The [registration tool](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb#run-the-local-trial) gives developers and coding agents the same inputs. The local demo simulates review, creates a disposable Git repository and repeats the request. The [trusted worker](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb/ops) has a separate GitHub path. It checks the reviewed revision, team membership and template before binding a numeric repository ID. The worker records that binding so a retry can distinguish the original repository from another with the same name.

**The public Hello World repository is a platform fixture.** The independent registration experiment requires its own review and repository evidence. A successful deployment of this fixture cannot establish who approved a new registration.

## Connect people to a domain

The Orders record uses the logical key `orders-engineering`. Two systems use that key.

| Purpose | Mapping | What to verify |
|---|---|---|
| Review registration | [The catalogue](https://github.com/platform-factory/platform-domains/blob/bc92863f054a097a82ec68052dd44acfc3836dcb/catalog.yaml) maps the key to a GitHub team. | The trusted worker checks the reviewer’s membership and the reviewed commit. |
| Observe the environment | [Private settings for each environment](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/docs/domain-groups.md) map the key to an existing Google Group. | The [planner](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps/files/plan.py) requests cluster discovery in the platform project and monitoring access in the domain project. The [namespace role](https://github.com/platform-factory/platform-config/blob/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/dev/templates/domains.yaml) permits observation, including pod logs. |

Use the team’s primary email and confirm membership with the directory administrator. Leave the mapping empty when nobody needs access. The Google Group grants no GitHub review rights.

For a cluster created without groups, follow the [migration guidance](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/docs/domain-groups.md#clusters-originally-installed-without-groups). Updating the settings Secret alone leaves the retired bootstrap jobs inactive. A conflicting cluster definition stops the writer before it grants new access. Check both cloud and namespace permissions after a change, including explicit removal of old grants.

The [observer trial](https://github.com/platform-factory/platform-config/pull/63) used a synthetic group and a temporary namespace. It checked read access and denied writes, Secret reads and cross-namespace reads. A real member’s login and effective access need separate verification. Workload data grants use the workload identity.

<a name="trace-a-release"></a>

## Trace a v0.2.0 release

```mermaid
flowchart TD
    Source["Workload source"] --> CI["Test and scan"]
    CI --> Image["Artifact Registry · image digest"]
    Image -->|select digest| Overlay["Workload repo · environment overlay"]
    Overlay -->|record Git revision and digest| Select["platform-config · environment release"]
    Select --> Local["Local Argo CD"]
    Overlay -->|read at pinned revision| Local
    Local --> Check["Admission checks identity and image"]
    Check --> Pod["Orders · Hello World"]
    Image -->|pull by digest| Pod
```

1. **Find the artifact.** The [caller](https://github.com/platform-factory/hello-world/blob/f80c2657acd69fdd7769580bbd60bce67c87d7da/.github/workflows/publish.yml) invokes a [pinned build workflow](https://github.com/platform-factory/platform-workflows/tree/56ae51986b7e42a4d40db70bdabcb07be4a19f5f) for eligible pushes to main. It skips changes confined to `k8s/`. The workflow checks the container, scans the image and publishes through a separate identity. The tag helps people find the build. The digest identifies the bytes.
2. **Find the environment selection.** Read the entry for `orders/hello-world` in [development](https://github.com/platform-factory/platform-config/blob/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/dev/values.yaml) or [staging](https://github.com/platform-factory/platform-config/blob/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/dev/values-staging.yaml). An empty release list requests no new workload. With pruning disabled, removal alone does not retire a previously deployed workload.
3. **Check the selected source.** Open `hello-world` at the entry’s `revision`. Render the matching overlay and compare its image with the entry’s `image`. Check the repository ID against trusted registration evidence. Reading the latest branch can give the wrong answer because the shared base and the overlay may both have changed since approval.
4. **Check the running release.** Compare the local Argo CD Application’s resolved revision and the running pod’s image ID with the selection. Check `GET /` and `GET /healthz` through an authorised private connection. Two releases can return the same greeting. The [release checks](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/tests) cover the revision and digest as well.

| Environment | Workload path at selected commit | Fleet configuration |
|---|---|---|
| Development | `k8s/dev` | `fleet/dev/values.yaml` |
| Staging | `k8s/staging` | `fleet/dev/values-staging.yaml` |
| Production | `k8s/prod` | `fleet/dev/values-production.yaml` was a chart option. Management had no production environment. |

### A release and rollback in development

In the [first staging promotion](https://github.com/platform-factory/platform-config/pull/62), development and staging selected the same image from different commits. The operator changed development twice during the drill and selected the instrumented release again afterwards. Each link in the first column opens the corresponding fleet configuration. The other links open the workload overlays at the selected revisions.

| Fleet configuration | Development revision and digest prefix | Staging revision and digest prefix |
|---|---|---|
| [Before](https://github.com/platform-factory/platform-config/blob/0ed3b263e5d7aeea6018c48e086f58f12a1ddbb6/fleet/dev/values.yaml) | [62e19eb](https://github.com/platform-factory/hello-world/blob/62e19eb1870f539a6b75b7f195ef7d6c6dbfde80/k8s/dev/kustomization.yaml) · `d3f647dfe5e8` | [606d30e](https://github.com/platform-factory/hello-world/blob/606d30ec26e7eb67ccae8d9f5806c7d1eae2063f/k8s/staging/kustomization.yaml) · `d3f647dfe5e8` |
| [Instrumented release](https://github.com/platform-factory/platform-config/blob/8376e056b0c2411b67e0fcf8b65fe4fd051c514f/fleet/dev/values.yaml) | [b669cf6](https://github.com/platform-factory/hello-world/blob/b669cf6ec5ae0d649ace431949e3d9a87c66f117/k8s/dev/kustomization.yaml) · `e636d55c5eaa` | Unchanged |
| [Rollback](https://github.com/platform-factory/platform-config/blob/39529e1a2e904e4f29dfeabe50e8fada69ab1db8/fleet/dev/values.yaml) | `62e19eb` · `d3f647dfe5e8` | Unchanged |
| [After the drill](https://github.com/platform-factory/platform-config/blob/433067b77a20221fc78aa2a160d5b083bea03251/fleet/dev/values.yaml) | `b669cf6` · `e636d55c5eaa` | Unchanged |

The [pilot operator](../build-log/development-pilot.md#independent-releases) paused the **management Argo CD application controller**. Local Argo CD deployed the instrumented version and then restored the original one. The greeting gained and lost an `X-Hello-Release` header. Staging kept its pod and release throughout. Config Connector, GitHub, the registry and both workload clusters stayed online. A management project outage would also put the registry at risk.

To promote an image, keep its full digest and review the destination’s rendered configuration. Its Git revision can differ from the source environment’s revision.

For Hello World, find the full `platform-config` commit that selected the image in development. Record it with the staging change in [staging-source.txt](https://github.com/platform-factory/platform-config/blob/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/tests/staging-source.txt). The [release check](https://github.com/platform-factory/platform-config/blob/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/tests/selected.py#L23-L51) reads that commit and checks the repository ID and digest. Keep this pin when development moves on.

To roll back, restore the previous **revision and digest together** and check the live result. For staging, also restore the matching development source pin. A data migration would need its own recovery plan.

The [installer](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps/files/child.py) points the shared fleet chart at `main`. A workload pin protects that workload’s source. A change to a shared chart or policy can still affect multiple environments. The chart’s `approved` field records a deployment choice. It cannot attest to a person’s review.

## What else can run

The [fleet chart](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet#container-workloads) supports an HTTP service, a background worker, a one-off Job and a scheduled CronJob. The one-off Job requires manual sync. The [optional .NET starter](https://github.com/platform-factory/template-dotnet-webapi) provides a sample HTTP implementation. In a [development admission test](https://github.com/platform-factory/platform-config/pull/64), GKE accepted valid worker, Job and CronJob dry runs and rejected six altered requests. Those checks stopped at admission.

A separate [operator test](../build-log/development-pilot.md#scheduled-execution) scheduled a CronJob in an isolated namespace. The controller created a Job and pod. The approved image ran `dotnet --list-runtimes` and exited successfully. The operator removed the namespace and temporary admission rules. The test demonstrates scheduling and execution for that command. The normal Argo CD release path for a team’s batch workload still needs an end-to-end test, including failure handling and cleanup.

| Need | Where to look | Scope |
|---|---|---|
| Managed data | [Request review and planner](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb/resources) | A workload may request dedicated data or share a resource within its domain. The planner emits a proposal. A separate operator reconciles grants and verifies revocation. |
| Private traffic | [Route preview](https://github.com/platform-factory/edge-config/tree/e1708da611184fa35ccb88a7acf643339aa4bed6/fleet) | The [Envoy test](https://github.com/platform-factory/edge-config/tree/e1708da611184fa35ccb88a7acf643339aa4bed6/fleet/private) used synthetic credentials on GKE. The [kgateway trial](https://github.com/platform-factory/edge-config/blob/e1708da611184fa35ccb88a7acf643339aa4bed6/fleet/private/kind.md) ran in disposable local clusters. Publishing a public API needs separate review, DNS, certificates and edge protection. |
| Service identity | [Istio experiment](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/mesh) | A second copy of Hello World tested mutual TLS and caller identity in a separate namespace. The ordinary Orders deployment ran without a mesh sidecar. |
| Application signals | [OpenTelemetry Collector](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/observability) | The development Collector accepts metrics, logs and traces. Its diagnostic counters establish receipt. Retention, alerts and paging require additional configuration. |
| Secrets | [Sealed Secrets](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/secrets) | The development controller can validate an encrypted sample. Hello World runs without secret mounts or secret-backed environment variables. |

See [ADR-0026](../adr/0026-management-and-domain-boundaries.md) for the ownership rules and [the pilot log](../build-log/development-pilot.md) for observed results.
