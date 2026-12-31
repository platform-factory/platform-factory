# ADR-0036 · Several workloads in one service

Status: Accepted · December 30, 2026 · replaces the file format in [ADR-0033](0033-one-file-per-service.md). The rest of ADR-0033 stands

> **Update · December 31, 2026.** For the current publication steps see [the shared workflow](https://github.com/platform-factory/platform-workflows#publish-a-service). Machine-level log and metric collection is covered by [ADR-0039](0039-observability-tools.md) and [ADR-0040](0040-private-connection-to-shared-prod.md). Registering a service does not grant access to secrets.

## Decision

**One service file can list several workloads.** A workload is a part that runs on its own, such as a web server, a worker, or a job. They share the service's repository and image.

```yaml
# orders/checkout.yaml, an example
repositoryId: "123456"
pathVersion: reference@1
state: active
workloads:
  api: {profile: http}
  worker: {profile: worker}
  migrate: {profile: job}
```

- **Each workload gets its own identity, its own limits, and its own `Application`.** An *`Application`* is the record that tells Argo CD what to deploy from Git. So `migrate` can create a `Job` and nothing else, and a release of the worker leaves the web server alone.
- **Each workload has its own folder in each environment**, such as `k8s/dev/worker`.
- **In the cluster, a workload is called `<service>--<workload>`**, such as `checkout--worker`. One named like its service keeps the plain name, so Hello World is still `hello-world`.
- **A path is an ordered list of environments with a version.** `reference@1` is development, staging, production. A service names a path instead of listing environments. A published path never changes, so publishing a new one moves no service.
- **`state: retired` replaces the empty list of environments.** The file stays and keeps the name taken.
- **`platform-config` decides which environments and paths exist.** A fork can name its environments differently and say which one is production. `platform-domains` keeps a copy of the paths, so that `./pf new` can pick one.

## Why

**An API and its worker often share code and data.** With one workload in each repository, a team had to split them or run both in one container.

**The two hyphens let the cluster check the image without another list.** No name we allow contains `--`, so the part before it is always the service. The cluster accepts only that service's image. With one hyphen, `checkout-api` could be a workload of `checkout` or a service of its own.

**We considered one identity for the whole service.** Then the web server could do whatever the job may do.

**We considered letting each file list its own environments, as before.** Then a file could skip staging without anyone deciding that. Now someone has to publish a path that skips it.

**The platform does not check which program a workload starts.** The same team writes the program, the image, and the setting, so a check would add nothing.

## What this replaces

- **ADR-0033:** the file with `profile` and `environments`. It now has `pathVersion`, `state`, and `workloads`.
- **ADR-0033:** "The file name is the service, and also its repository, its image, and its identity in the cluster." It is still the service, the repository, and the image. Each workload now has its own identity.
- **ADR-0033:** "Dropping an environment, or losing the file, leaves the service running." A file no longer lists environments. Retiring the service, removing a workload, or losing the file leaves everything running in the same way.

## Consequences

- **Nothing compares the copy of the paths in `platform-domains`.** A published path never changes, so an old copy can only miss a new path. The check on `platform-apps` refuses a path that does not exist.
- **Renaming a workload makes a new one.** The old one keeps running until a person removes it.
- **A service can no longer choose its environments one by one.** Another order needs a published path.
- **Move every cluster to the new commit of `platform-config` before a file names a new path.** Until then, a cluster keeps running what it has and shows an error on that service.
- **All workloads of a domain share its limits** on containers and processors in each environment.
- **Publishing, secrets, and telemetry are still as limited as ADR-0033 says.**
