# ADR-0041 · The shared tools are ordinary services, with a disk and a bucket by permission

Status: Accepted · December 30, 2026 · uses [ADR-0039](0039-observability-tools.md)

## Decision

**Loki, Mimir, and Grafana reach a cluster the way any service does.** Each has its own repository, its own file in [`platform-apps`](https://github.com/platform-factory/platform-apps), its own image, and releases by pull request: first `shared-nonprod`, then `shared-prod`.

They need three things that Hello World does not. Any service can now have them, but only if the platform says yes to that service by name:

| Need | Who allows it | Who asks for it |
|---|---|---|
| A disk that keeps data | The environment's file in `platform-config` | The service, in its own repository |
| A bucket | The same | The same |
| Other programs that may connect | The same | Nobody. The platform decides it alone |

- **Each tool builds its own image**: the official one, at one exact version, with our settings added. It is scanned, tested, and published like any other.
- **One publish workflow serves every new service.** Hello World still has its own, and moves later. The shared one names the image after the repository that calls it, so no service can publish under another's name. A service's own test runs on a separate machine, where it can stop a release but not change what was scanned.
- **The cluster makes the disk. Management makes the bucket.** A person syncs a new bucket.
- **Nothing deletes a disk or a bucket.** A person does that by hand.
- **The collector and the receiver stay part of the platform.** One reads the machine's folders, the other has an address outside the cluster, and no service may have either.

## Why

**The platform is its own first customer.** If our own tools need a side door, so will the next team's service. Building the front door for them gives it to everyone.

**We considered one chart for all the tools, and built it first.** It was less work. But it had its own rules, its own releases, and its own way to get storage, next to the ones we already had.

**We considered the official images without changes.** The cluster accepts only images from our own registry under the service's own name. An exception for these three would be a second rule to keep. Building our own also let us take fourteen unused readers out of Grafana, and update its system packages.

**We considered letting each cluster make its own buckets.** That needs Google's Config Connector there, which reserves more than one CPU. The tools need about a third of one. It would have meant a second machine in each cluster, to make two buckets once.

## Consequences

- **A service with a disk runs as one copy**, and is away for a short time in every release.
- **We rebuild an image to change a setting.** One image serves both environments, and what differs is in the environment's own folder.
- **We now own the findings in three programs we did not write.** We can only wait for a new version. Each accepted finding has a reason, and an end date unless the version we use already has the fix.
- **A stop used to lose log lines.** Loki numbers a program's lines anew after it uploads them, and after a restart it took new lines for old ones. In our test a normal restart lost 50 of 110 lines. Now Loki uploads everything before it stops, and the same test loses none. A crash can still lose a few.
- **A bucket needs two approvals in two repositories**, and a check compares them.
- **Tested in two places.** On a throwaway local cluster, every service that asked for something it was not allowed was refused. On Google Cloud, in `shared-nonprod`, all three tools were ready within three minutes after their files were merged, each with its own disk, and Loki and Mimir with their buckets.
