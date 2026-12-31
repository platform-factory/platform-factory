# Offline installation trial

The [installer's check](../../../installer/check.py) runs this trial on every pull request. It plans an installation for two made-up organizations and changes nothing in any cloud account. `manifest.json` lists the earlier set of repository versions that the installer's [own list](../../../installer/manifest.json) builds on. The installer checks both, so don't edit either by hand.

## What the trial exercises

The trial covers the following parts:

1. The [two-team input](fixtures/booking-messaging.json) names Booking and Messaging. The [second input](fixtures/alternate.json) changes the organization, registry, IDs, project prefix, team names, and membership count. The same code runs both. The trial requests all listed domains in all three environments. A real reader supplies an independently approved subset for each environment.
2. The local registration provider creates temporary Git histories, checks a simulated peer review, provisions and replays each repository, and then resolves private repository bindings from a temporary ledger. The organization and numeric IDs are synthetic. The trial compares the result against frozen registry pins before using it.
3. Management compares the registry revision and full snapshot digest with the request, validates each binding, and checks placement. The real planner emits the host, domain projects, network attachments, scoped group grants, and cluster. The writer replays the batches against an in-memory service that reports immediate readiness. No cloud resources are created.
4. The bootstrap chart takes an explicit GitHub owner and an immutable management revision. It forwards that owner to management. The child root takes a matching owner and an immutable fleet revision. The trial checks that a fresh install selects no applications. A second render supplies synthetic release and controller selections to check destinations and manual sync. These synthetic rows are never installed.
5. Production is a planning target. It has an explicit plan-only flag, no bootstrap jobs, and no installer grant. Development and staging installer jobs are rendered only in a temporary chart. The production cluster, access, and workload promotion remain untested.
6. The trial reads each registered workload's committed source revision. Until December 16, 2026, it also resolved a recipe for the signed builder, which is now [archived](../../production-controls.md). No container is built, scanned, signed, or published by this trial.

## Live boundaries

The trial doesn't establish a second organization's access, a production rollout, a service upgrade, recovery, or time saved. No external identity is enrolled. Keep existing installations separate. Validate private Git authentication, the installer chart version, effective cloud permissions, independent deployment approval, real build attestations, and runtime verification before a hosted exercise.
