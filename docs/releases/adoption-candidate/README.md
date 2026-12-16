# Adoption readiness · local candidate

This candidate covers the seven local adoption checks. The [manifest](manifest.json) pins twelve companions, including five changed repositories. The earlier [enterprise manifest](../enterprise-candidate/manifest.json) remains intact. Use its original checkouts for historical replay. Neither candidate is a hosted release.

## Run the checks

Use Python 3.11 or newer, PyYAML 6.0.3, Git and Helm 3.19.4. Start in this directory with all twelve sibling repositories at the specified revisions. Set `HELM` to the Helm executable if it is outside PATH. Each output directory must be new and outside all source checkouts.

```sh
python3 -I -B verify.py
results=$(mktemp -d)
python3 -I -B run.py --output "$results/primary"
python3 -I -B run.py --fixture fixtures/alternate.json --output "$results/alternate"
```

The checks verify revisions and clean trees before and after each run. A matching checksum detects differences from the recorded bytes. The local manifest is unsigned. It confers no independent trust.

## What the trial exercises

1. The [two-team input](fixtures/booking-messaging.json) names Booking and Messaging. The [second input](fixtures/alternate.json) changes the organization, registry, IDs, project prefix, team names and membership count. The same code runs both. The trial requests all listed domains in all three environments. A real reader supplies an independently approved subset for each environment.
2. The local registration provider creates temporary Git histories, checks a simulated peer review, provisions and replays each repository, then resolves private repository bindings from a temporary ledger. The organization and numeric IDs are synthetic. The trial compares the result against frozen registry pins before using it.
3. Management compares the registry revision and full snapshot digest with the request, validates each binding and checks placement. The real planner emits the host, domain projects, network attachments, scoped group grants and cluster. The writer replays the batches against an in-memory service that reports immediate readiness. No cloud resources are created.
4. The bootstrap chart takes an explicit GitHub owner and immutable management revision. It forwards that owner to management. The child root takes a matching owner and an immutable fleet revision. The trial checks that a fresh install selects no applications. A second render supplies synthetic release and controller selections to check destinations and manual sync. These synthetic rows are never installed.
5. Production is a planning target. It has an explicit plan-only flag, no bootstrap jobs and no installer grant. Development and staging installer jobs are rendered only in a temporary chart. The production cluster, access and workload promotion remain untested.
6. Each registered source commit is resolved to an approved Python build recipe and a local context. The resulting `registrations.json` is scoped to the offline installation. The hosted reader rejects it. The hosted allowlist remains empty. No container is built, scanned, signed or published by this trial.

## Try different domains

Copy a fixture outside these checkouts and edit the organization and workload records. Use a lowercase adopter owner, a distinct nonzero numeric repository ID string for each workload and the HTTP or worker trial profile. Use `--fixture PATH --preview-registry` to inspect the candidate snapshot without accepting it. Review the domains, ownership, environment lists and repository IDs. Record the reviewed `registryRevision` and `registryDigest` in the fixture and rerun with `--fixture PATH`. A stale pin is rejected. These hashes bind test records only. Real installations require independent approval, current private host observations and actual Git read credentials.

## Live boundaries

The trial does not establish a second organization’s access, a production rollout, a service upgrade, recovery or time saved. No external identity is enrolled. Keep existing installations separate. Validate private Git authentication, the installer chart version, effective cloud permissions, independent deployment approval, real build attestations and runtime verification before a hosted exercise.
