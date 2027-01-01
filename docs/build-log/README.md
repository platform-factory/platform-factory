# Test records

These pages record what we ran, what happened, and what went wrong. One maintainer and AI coding agents ran every test. The grades have had no independent review.

## Operations and recovery

On December 31, 2026, the reference installation had six clusters. The following table lists checks that covered different failures:

| Record | What we observed | Limits |
|---|---|---|
| [Cluster rule recovery](https://github.com/platform-factory/platform-config/tree/main/fleet/checker#what-we-have-tried) | In development, the checker took 75 seconds to restore a working version after a bad rule blocked deployments. Email alerts arrived for the bad rule and for a silent checker. | Not covered: a production restore, an on-call response, and rebuilding a whole cluster |
| [Shared logs and metrics](../adr/0039-observability-tools.md) | Both shared environments received data and displayed it in Grafana. The team changed batching and send order after losing older development log lines. | Not covered: deletion at the end of the retention period |
| [Private delivery](../adr/0040-private-connection-to-shared-prod.md) | Development, staging, and production sent logs and metrics to `shared-prod`. Sending continued after the first token renewal. | For outages and restarts, see the [collector's limits](https://github.com/platform-factory/platform-config/tree/main/fleet/tools#limits). |

## Production and the public address

The following records cover the first full release to production, and who can reach the service:

| Record | What it covers |
|---|---|
| [One change from merge to production](live-run.md) | The original four clusters, one full release, a rollback, and the errors on the way |
| [Production's gateway refuses strangers](gateway-lock.md) | The gateway refuses callers without our certificate. Cloudflare wasn't connected yet. |
| [Hello World behind a sign-in page](sign-in-page.md) | Who can reach the service, and what the test doesn't show |

## What these records don't cover

The records leave the following gaps:

- **Independent approval.** The trials didn't test how a second reviewer would handle a release, a registration, or a public route.
- **Real use.** Hello World is one small service with fixed text and no data. It runs as one copy. Our release checks sent it at most about ten requests a second.
- **Adding a domain.** The [planner tests](https://github.com/platform-factory/platform-management/blob/main/tests/test_adoption.py) cover two domains offline. We have no recorded cloud test of adding a domain to a running environment.

<a name="management-and-domain-trial"></a>

## The private trial

This trial ran on December 13, 2026, before production existed. Releases worked differently then: a change in `platform-config` picked each image by its digest. For a summary, see the [results of the trial](../validation.md). The following table lists the records:

| Record | What it covers |
|---|---|
| [The first pilot](development-pilot.md) | Development and staging, with the manual fixes they needed |
| [A second installation](isolated-rehearsal.md) | A new environment from one request, database access, and recovery |
| [A clean management setup](clean-bootstrap.md) | Management built by an automated runner from empty Terraform state, after an operator prepared the project and access |
| [The layout](trial-layout.md) | Which projects, networks, and clusters the trial used |

<a name="scoreboard"></a>

## Results

We wrote down five predictions on December 13, 2026, and graded them the same day. The [original wording](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/build-log/claims-register.md#management-bootstrap-and-domain-trial--13-december-2026) is in this repository's history. The following table gives the grade for each prediction, and the paragraph after it explains the grades:

| Prediction | Grade | Evidence and limits |
|---|---|---|
| C-36: A dedicated service account builds management, with no personal login on the runner | HELD, scoped | [Clean setup](clean-bootstrap.md). It needed one planned administrator step. An [earlier attempt](isolated-rehearsal.md#management-foundation) needed a correction. |
| C-37: One request delivers an environment with a working service and no manual fixes | HELD, scoped | [Fresh development request](isolated-rehearsal.md#one-workload-environment-request). Private settings and a registry watcher had to be ready first. [Staging](development-pilot.md#staging-handoff) failed this test earlier. |
| C-38: One independent approval creates one repository tied to its team | NOT REACHED | [Trial limits](development-pilot.md#registration-and-access). Approvals were simulated. One person with two accounts can't show independent review. |
| C-39: An environment can release and roll back while management is paused | HELD, scoped | [Release and rollback](development-pilot.md#independent-releases). Only management's Argo CD controller was paused. GitHub, Config Connector, and the registry stayed up. |
| C-40: Two services can share data, and one can lose access without affecting the other | HELD | [Bucket test](development-pilot.md#shared-storage), with throwaway identities. Hello World wasn't involved. |

**How to read a grade.** HELD means the prediction came true. "Scoped" means it came true only within the limits listed. PARTIAL means some cases passed and others failed or didn't run. UNSUPPORTED means the data didn't back it up. NOT REACHED means the test couldn't run.

### Scheduled jobs

The [container tests](development-pilot.md#container-jobs) asked two questions. Would the cluster accept worker, Job, and CronJob definitions? Would it actually start a scheduled Job? The second test ran a throwaway command in the approved image and checked its exit status.

<a name="private-traffic-experiments"></a>

### Private traffic

After testing, the operator [removed the temporary proxy and certificate](development-pilot.md#private-traffic). The [Envoy test](https://github.com/platform-factory/edge-config/pull/23) used a private HTTPS address and made-up credentials. The [kgateway test](https://github.com/platform-factory/edge-config/pull/24) ran in throwaway local clusters. The [Istio test](https://github.com/platform-factory/platform-config/pull/61) put a second copy of the image in a test namespace. The permitted identity got an HTTP `200` status code, a different one got `403`, and an unencrypted connection closed without an answer. None of these tests covers a public gateway.
