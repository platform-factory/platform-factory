# ADR-0039 · Observability tools for the shared environments

Status: Proposed · 30 December 2026 · uses [ADR-0038](0038-two-shared-services-environments.md)

## Decision

**Loki stores logs, Mimir stores metrics, Grafana shows both, and an OpenTelemetry collector on every machine sends them.** They run in the two shared services environments. [Our own small chart](https://github.com/platform-factory/platform-config/tree/main/fleet/tools) installs them.

- **Loki, Mimir and Grafana are one pod each.** Loki and Mimir keep their data in a bucket. A small disk holds what is not uploaded yet.
- **Each tool names its own commit**, in the environment's file. A new version goes to `shared-nonprod` first, then the same commit goes to `shared-prod`. One tool can go back without the others.
- **Every tool is approved by name.** The cluster refuses any other program of this kind in the `observe` domain, any image that is not pinned to its exact contents, and any secret.
- **The collector reads one folder on the machine**, `/var/log/pods`, and cannot write to it. It has a namespace of its own, with a rule that allows only the collector and that folder.
- **Grafana has no accounts.** It cannot be reached from the cluster or the internet. People forward a port to it, which needs access to the cluster.

## Why

**The official charts are built for much larger installations.** With default settings, Mimir's chart asks for 20 pods, 2.7 CPUs and 6 GiB of memory, and brings its own Kafka. Our four tools together ask for 0.4 CPUs and about 1.2 GiB. At low load they fit in the limits that every domain already has.

**We considered Prometheus for the metrics.** It keeps them on one disk, so that disk is the only copy. Mimir needs a disk only for the last two hours or so, and it keeps each environment's data apart.

**We considered Google's own logs and metrics.** Every cluster has them already, and they stay on. They are the choice for an installation without shared environments.

## Consequences

- **We maintain the settings ourselves.** An installation that outgrows one pod for each tool should move to the official charts.
- **The tools do not have a repository each.** Their settings are in `platform-config`, because only the platform team changes them and one check covers them all.
- **Only people with access to the cluster can use Grafana, and it saves nothing.** Dashboards come from Git. Opening it to more people needs a login first.
- **Each disk is made with its tool.** Deleting the claim on a disk deletes the disk. A shared template that keeps it does not exist yet.
- **One identity both writes and deletes.** Loki and Mimir remove old data themselves, so each may delete objects in its own bucket. Running the cleanup as a separate program would separate those rights.
- **Logs are stored twice**, here and at Google, until someone turns one of them off.
- **The buckets and the permission to use them do not exist yet.** Nothing creates them today.
- **`dev`, `staging` and `prod` cannot send anything here yet.** That needs a private connection and a receiver that checks who is sending.
- **Tested only on a throwaway local cluster**, with a pretend bucket service. Data arrived, survived a crash and reached the bucket. Google's own storage, identity and network rules are not tested, and neither is the removal of old data.
