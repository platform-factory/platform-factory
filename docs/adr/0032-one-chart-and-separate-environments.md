# ADR-0032 · One chart for every service, and nothing shared between environments

Status: Accepted · 29 December 2026 · changes how a service describes its environments, from [ADR-0026](0026-management-and-domain-boundaries.md)

## Decision

**A service describes each environment with a short list of settings.** A chart turns that list into Kubernetes YAML. A chart is a versioned template for Helm, a tool that Argo CD already includes.

- One chart, `workload`, covers the four kinds of service: HTTP, worker, job and scheduled job. It lives in [platform-blueprints](https://github.com/platform-factory/platform-blueprints).
- Each environment folder in a service's repository holds two files. `values.yaml` has every setting, including the image tag. `Chart.yaml` names the chart version.
- The folders share nothing. There is no common base folder.
- Each chart version is a GitHub release with locked files. Nobody can replace the files in a published version.

## Why

**A change to one environment should not reach another.** Before this, `k8s/base` held the settings that all three environments shared. Editing it changed production at the same moment as development, with no step in between.

**Every service carried its own copy of the platform's rules.** The security settings, the health check and the pause before shutdown were about 60 lines that each team had to copy and keep correct. Now they are in the chart, and a team writes about a dozen lines.

**We considered keeping Kustomize**, which layers changes over a base folder. It solves the first problem only if every environment repeats the full YAML.

**We considered a container registry for the chart**, which is the more common choice. Argo CD would fetch the chart by its version number, and a version number in that registry can be moved to different files. Helm's lock file does not notice. A locked GitHub release cannot change.

## Consequences

- A setting that belongs in all three environments is now edited three times. That is the point: each edit is its own release. The service's check lists what differs between environments, so a forgotten one is visible.
- A chart fix reaches a service only when that service moves to the new version, one environment at a time.
- Argo CD downloads the chart from GitHub. If GitHub is unreachable, running services are not affected, but a release has to wait.
- The chart allows only the settings it knows. A service that needs something else has to ask for a chart change.
- An organization with private repositories cannot use GitHub releases this way, because the download needs a login. It should publish the chart to its own registry and refuse overwrites there.
