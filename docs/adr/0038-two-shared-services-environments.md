# ADR-0038 · Two environments for shared services

Status: Accepted · December 30, 2026 · uses [ADR-0037](0037-environments-as-files.md)

## Decision

**The tools that every environment shares run in two environments of their own.** Examples are log storage, dashboards, and the machines that build private code.

| Environment | Folder | What it is for |
|---|---|---|
| `shared-prod` | `sharedprd` | Serves every environment, development included |
| `shared-nonprod` | `sharednp` | Tests a new version of a tool first, with only its own logs and metrics. No other environment depends on it |

- **Each has its own cluster, network, and projects**, built from the same files as any other environment.
- **`shared-prod` is marked `production: true`.** A tool that all teams rely on is production for them, even when it serves development. So it runs on regular machines. `shared-nonprod` uses [Spot machines](0030-spot-machines-outside-production.md).
- **Neither has a public address.**
- **Two domains may run there, and nowhere else.** `observe` is for logs, metrics, and dashboards: Loki, Mimir, and Grafana. `cicd` is for our own GitHub runners. Each gets its own namespace and Google Cloud project in both environments, so build jobs and stored logs stay apart. Orders cannot run in either environment.

## Why

**A broken tool upgrade should not reach everyone at once.** With a test environment on the same kind of cluster, the upgrade fails there first.

**An installation can have none, one, or two of these.** With none, Google Cloud already collects the logs and metrics of every cluster. With one, try upgrades in `staging` first. We chose two for this installation.

**We considered running the tools in production's own cluster.** Then a tool and an application would compete for the same machines, and development's data would sit beside production's.

## Consequences

- **Two more clusters to pay for**, with their disks and traffic.
- **If `shared-prod` stops, applications keep running.** Dashboards, stored logs, and jobs on our own runners are not available until it is back. It has one zone, like every environment here.
- **The machines are small**: one or two of the same size as in every environment. Storage and dashboards may need more, and the size cannot be set for one environment yet.
- **The networks have no route to each other.** Only logs and metrics cross, through [a private connection](0040-private-connection-to-shared-prod.md).
- **Domain names must be short.** A project ID has at most 30 characters. With our prefix, that leaves 8 for a domain in `sharedprd`. `observability` is too long, and it is also reserved for the platform's own collector.
- **The names stay.** Google Cloud does not let anyone rename a project, and `platform-config` refuses a change to a folder once it is on `main`.
- **Applications cannot be released there.** Their release path has only `dev`, `staging`, and `prod`. The shared tools have [a path of their own](0041-tools-as-ordinary-services.md), and `pf new` refuses both domains. Loki, Mimir, and Grafana use that path. The GitHub runners are [a platform part](0043-our-own-runners-for-private-repositories.md) instead.
- **Both run since December 31, 2026.** Each cluster took about 20 minutes to build, and about half an hour with its buckets and tools, from the same files and steps as `dev`, `staging`, and `prod`.
