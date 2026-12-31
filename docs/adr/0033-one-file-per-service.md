# ADR-0033 · One file per service, live on merge

Status: Accepted · December 29, 2026 · replaces lines in [ADR-0026](0026-management-and-domain-boundaries.md) and [ADR-0028](0028-archive-the-production-controls.md), listed [below](#what-this-replaces)

> **Update · December 31, 2026.** The example below records the original format. Use the [current service file](../design/workload-delivery.md#add-a-service) from [ADR-0036](0036-several-workloads-in-one-service.md) for new registrations. The registry requires a public repository. Machine-level collectors now gather container logs and metrics independently of application instrumentation ([ADR-0039](0039-observability-tools.md)).

## Decision

**Every service has one file in [`platform-apps`](https://github.com/platform-factory/platform-apps), and a merge there goes live by itself, production included.** The file is `<domain>/<service>.yaml`. The folder is the domain. The file name is the service, and also its repository, its image, and its identity in the cluster. This is Hello World's, `orders/hello-world.yaml`:

```yaml
repositoryId: "1495124721"
profile: http
environments: [development, staging, production]
```

- **The file is data only.** A chart in [`platform-config`](https://github.com/platform-factory/platform-config/tree/main/fleet/service) turns it into the service's identity, the limits on what its repository may create, and its `Application`. An *`Application`* is the record that tells Argo CD what to deploy from Git. Clusters use that chart at a reviewed commit.
- **A merge never stops a running service.** Dropping an environment, or losing the file, leaves the service running. A person [removes it from the cluster](https://github.com/platform-factory/platform-config/tree/main/fleet#stop-a-service).
- **A job or scheduled job names its exact image in its own repository**, by digest, a fingerprint of the image's contents. A person starts each release.
- **An organization owner's login creates the service's repository**, used by the owner or by an agent acting for them. No automation does it, and there is no extra credential for it.

## Why

**Adding a service took several edits in shared repositories.** It needed a record in `platform-domains`, an entry in `platform-config` for each environment, and an administrator to move each cluster to the new commit. Now it takes one file.

**The repository comes first because the file needs its number.** GitHub gives a repository its ID only once it exists. Creating it first means one pull request can hold the whole file.

**We considered letting a merge stop a service too.** Then one wrong commit could take down production. A person's step is slower and safer.

**We considered automating repository creation.** The code existed but was never deployed. It would have needed a stored credential that can create repositories, for something that happens rarely. It has been deleted from `main`.

## What the platform refuses, whatever the file says

The check on a pull request can be wrong or changed. These rules sit behind it.

| Refused by | What |
|---|---|
| The chart in `platform-config` | An unknown field, an unknown profile or environment, a repository ID without quotes. If a file tries to set the platform's own values, such as the domain or the registry, the cluster's values win. |
| Argo CD | An object in another namespace, or of a type that the profile does not need |
| The cluster | An image from anywhere but `<registry>/<the service's name>`. A web service or worker needs a release tag, and a job or scheduled job needs a digest. |
| The cluster | A `Deployment`, `Service`, `Job`, or `CronJob` without the mark of the service's own `Application`. Argo CD writes that mark itself, so one service's repository cannot replace another service. The Jobs a scheduled job starts are the exception. |

**The clusters do not check the repository ID.** Only the check on `platform-apps` compares it with GitHub.

## What this replaces

- **ADR-0026:** "A developer or agent requests a workload in `platform-domains`. A domain owner reviews the request before automation creates and binds the repository." A service is now a file in `platform-apps`, no owner's review is enforced, and no automation creates the repository. `platform-domains` still records the domains.
- **ADR-0026:** "owning-team approval for production". A merge in `platform-apps` can start a service in production, and no rule asks for that approval today.
- **ADR-0028:** "registration still limits the language and version". The file names neither, and nothing in the clusters checks them. The starter's `workload.yaml` still records both, and `./pf validate-build` knows only .NET 10 and Python 3.13.

## Consequences

- **Today nobody else has to approve a merge.** The project has one maintainer, who cannot approve their own pull request. The `service files` check must pass, but a pull request can still change the workflow that runs it. Require a second person when one joins.
- **A file does not let a service publish its image.** The [shared publish workflow](https://github.com/platform-factory/platform-workflows#publish-a-service) needs a separate permission for each repository.
- **The first service in a new domain needs a management step.** Until an administrator hands the domain to each cluster, its files do nothing, and nothing reports that.
- **Stopping a service is by hand, and easy to leave half done.** Until a person finishes, the service keeps running and keeps taking releases.
- **New services get no secrets or telemetry yet.** Both still read the older list that management sends.
- **An agent that uses an owner's login to create a repository holds everything that login can do.** We accept that instead of looking after another credential.
