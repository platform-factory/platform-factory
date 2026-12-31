# ADR-0032 · One chart for every service, and nothing shared between environments

Status: Accepted · December 29, 2026 · changes how a service describes its environments, from [ADR-0026](0026-management-and-domain-boundaries.md)

## Decision

**A service describes each environment with a short list of settings.** A chart turns that list into Kubernetes YAML. A chart is a versioned template for Helm, a tool that Argo CD already includes.

- One chart, `workload`, covers the four kinds of service: HTTP, worker, job, and scheduled job. It lives in [`platform-blueprints`](https://github.com/platform-factory/platform-blueprints).
- Each environment folder in a service's repository holds two files. `values.yaml` has every setting, including the image tag. `Chart.yaml` names the chart version.
- The folders share nothing. There is no common base folder.
- Each chart version is a GitHub release with locked files. Nobody can replace the files in a published version.

## Why

**A change to one environment should not reach another.** Before this, `k8s/base` held the settings that all three environments shared. Editing it changed production at the same moment as development, with no step in between.

**Every service carried its own copy of the platform's rules.** The security settings, the health check, and the pause before shutdown sat in about 60 lines of Kubernetes YAML that each service had to copy and keep correct. Now the chart holds them, and a service has under 20 lines for each environment.

**We considered keeping Kustomize**, which layers changes over a base folder. Each environment could point at its own version of a shared base. But a team would still change its settings by writing Kubernetes YAML. We wanted a short list of settings that the chart checks.

**We considered a container registry for the chart**, which is the more common choice. Some registries let someone replace the files behind a published version number, and Helm did not warn us when we tried that. A registry can be set to refuse it. The files in a locked GitHub release cannot be replaced, and it adds no other service to run.

## Consequences

- A setting that belongs in all three environments is now edited three times. That is the point: each edit is its own release. Hello World's check lists what differs between environments, so a reviewer can spot a forgotten one. The starters do not do this yet.
- A chart fix reaches a service only when that service moves to the new version, one environment at a time.
- Argo CD downloads the chart from GitHub. If GitHub is unreachable, running services are not affected, but a release has to wait.
- The chart allows only the settings it knows. A service that needs something else should ask for a chart change. The clusters do not check that a service uses the chart. Each cluster's rules apply either way.
- An organization with private repositories cannot use GitHub releases this way, because the download needs a login. It should publish the chart to its own registry and refuse overwrites there.
