# ADR-0039 · Observability tools for the shared environments

Status: Proposed · 30 December 2026 · uses [ADR-0038](0038-two-shared-services-environments.md) · [ADR-0041](0041-tools-as-ordinary-services.md) says how they are installed

## Decision

**Loki stores logs, Mimir stores metrics, Grafana shows both, and an OpenTelemetry collector on every machine sends them.** They run in the two shared services environments.

- **Loki, Mimir and Grafana are one pod each.** Loki and Mimir keep their data in a bucket. A small disk holds what is not uploaded yet.
- **Loki, Mimir and Grafana are ordinary services.** Each has its own repository, image and releases.
- **The collector is part of the platform**, installed by [our own small chart](https://github.com/platform-factory/platform-config/tree/main/fleet/tools).
- **The collector reads one folder on the machine**, `/var/log/pods`, and cannot write to it. It has a namespace of its own, with a rule that allows only the collector and that folder.
- **Grafana has no accounts.** It cannot be reached from the cluster or the internet. People forward a port to it, which needs access to the cluster.

## Why

**The official charts are built for much larger installations.** With default settings, Mimir's chart asks for 20 pods, 2.7 CPUs and 6 GiB of memory, and brings its own Kafka. Our four tools together ask for 0.4 CPUs and about 1.2 GiB. At low load they fit in the limits that every domain already has.

**We considered Prometheus for the metrics.** It keeps them on one disk, so that disk is the only copy. Mimir needs a disk only for the last two hours or so, and it keeps each environment's data apart.

**We considered Google's own logs and metrics.** Every cluster has them already, and they stay on. They are the choice for an installation without shared environments.

## Consequences

- **We maintain the settings ourselves.** An installation that outgrows one pod for each tool should move to the official charts.
- **Only people with access to the cluster can use Grafana.** Dashboards come from Git. One made in the browser is only on Grafana's disk. Opening Grafana to more people needs a login first.
- **One identity both writes and deletes.** Loki and Mimir remove old data themselves, so each may delete objects in its own bucket. Running the cleanup as a separate program would separate those rights.
- **Logs are stored twice**, here and at Google, until someone turns one of them off.
- **`dev`, `staging` and `prod` cannot send anything here yet.** [ADR-0040](0040-private-connection-to-shared-prod.md) proposes how.
- **Tested only on a throwaway local cluster**, with a pretend bucket service. Data arrived, survived a crash and reached the bucket. Google's own storage, identity and network rules are not tested, and neither is the removal of old data.
