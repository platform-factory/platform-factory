# Build log

[Enterprise candidate and verification boundary](enterprise.md). The published preview remains unchanged.

For a short account of the current design, [start with the validation summary](../validation.md).

The latest entry brings [Hello World back behind a sign-in page](sign-in-page.md) on 28 December 2026. The one before it shows [production's gateway refusing strangers](gateway-lock.md). Before that, another follows [one change from merge to production](live-run.md).

Start with the [private deployment](development-pilot.md) and [architecture](../diagrams/management.md). Read the [scoreboard](claims-register.md#scoreboard) alongside the dated registrations and evidence below.

## Management and domain trial

The project [registered C-36 through C-40](claims-register.md#management-bootstrap-and-domain-trial--13-december-2026) on 13 December 2026. The links below distinguish what an operator observed from what each claim asks the project to prove. Formal grades remain in the register.

| Claim | Evidence to read | How to interpret it |
|---|---|---|
| C-36 · Bootstrap credentials | [Clean management test](clean-bootstrap.md) and [previous attempt](isolated-rehearsal.md#management-foundation) | Both roots converged from empty state with a planned administrator step. The earlier attempt needed a correction. |
| C-37 · Provision and replay | [Fresh development request](isolated-rehearsal.md#one-workload-environment-request) and [earlier staging attempt](development-pilot.md#staging-handoff) | With private inputs and a registry watcher in place, the second installation served the approved release and kept its identity on replay. |
| C-38 · Registration | [Trial limits](development-pilot.md#registration-and-access), [trusted runner](https://github.com/platform-factory/platform-domains/tree/main/ops) and [group access](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) | The [observer test](https://github.com/platform-factory/platform-config/pull/63) used a synthetic group. Simulated approvals exercise the worker. A live registration needs a verified review and numeric repository binding. Two accounts controlled by one maintainer cannot demonstrate independent review. |
| C-39 · Independent delivery | [Release and rollback](../design/workload-delivery.md#a-release-and-rollback-in-development) and [pilot log](development-pilot.md#independent-releases) | Development switched images and rolled back while the management Argo CD application controller was paused. Staging kept the same pod. Collector counters show ingestion only. GitHub, Config Connector and the registry remained available. |
| C-40 · Shared data | [Bucket results](development-pilot.md#shared-storage) and [procedure](https://github.com/platform-factory/platform-domains/blob/main/resources/PROBE.md) | A disposable reader lost access while the writer retained the object. A third identity ran in another namespace. This exercised bucket permissions separately from Hello World. |

### Scheduled execution

The [container tests](development-pilot.md#container-jobs) cover two questions. Would admission accept the worker, Job and CronJob definitions? Would the cluster actually start a scheduled Job? The second test ran a disposable command in the approved image and checked its exit status. See the [workload profiles](../design/workload-delivery.md#what-else-can-run) for the limits.

### Private traffic experiments

[The operator removed the temporary proxy and TLS Secret](development-pilot.md#private-traffic) after testing. The [Envoy experiment](https://github.com/platform-factory/edge-config/pull/23) used a private HTTPS endpoint and synthetic JWTs. The [kgateway controller test](https://github.com/platform-factory/edge-config/pull/24) used a synthetic responder in disposable local clusters. The [Istio experiment](https://github.com/platform-factory/platform-config/pull/61) put a separate copy of the image in a test namespace. The permitted identity received HTTP 200, a different identity received 403, and a plaintext connection closed without an HTTP response. These exercises have different clients and targets. They establish neither a public gateway nor mesh coverage across Orders.

## How to read the results

The project aims to record each test before the first build command for its milestone. C-23 entered the register five days into M1. The [registration timeline](../../README.md#what-pre-registered-means-here) explains which dates you can verify.

Build logs record grade changes and link to the evidence. The [glossary](../GLOSSARY.md) explains the original three grades and the additional outcomes in use since M3. The [methodology](../../README.md#how-this-was-built) explains the limits of self-assessment.

<details>
<summary>Historical milestones and log template</summary>

## Milestones

| # | Name | What it builds | What it set out to show | Claims | Entry |
|---|------|----------------|----------------|--------|-------|
| M1 | Spine | Org repos, `platform-bootstrap` (Terraform layer 0), GKE, Argo CD app-of-apps from `platform-config` | Terraform's-last-job + GitOps control plane; rebuild cheapness | C-01..C-04, C-23 | [m1-spine.md](m1-spine.md) |
| M2 | Paved road | System XR, `svc-hello` + database claim, Compositions + Kyverno guardrails | Declare intent in your own repo → infrastructure materializes, policy replaces review | C-05..C-08 | [m2-paved-road.md](m2-paved-road.md) |
| M2b | Engine swap (added 2026-09-19, ADR-0017; roles folded in 2026-09-21, ADR-0018; guards added 2026-09-24, ADR-0019) | Config Connector in place of Crossplane; `system` and `claims` Helm charts rendered by platform-owned Applications; the cutover as a rebuild; `platform-roles`, the engine's permissions as four custom roles; guards so that a removed, renamed or broken file deletes no tenant by itself | The paved road's results hold on a smaller engine, the form stays an allowlist without a custom API, what the engine's roles leave out is a deletion lock Google enforces, a rebuild's cost is read from the billing export, not estimated, and a removed, renamed or broken file deletes no tenant by itself | C-26..C-33 | [m2b-engine-swap.md](m2b-engine-swap.md) |
| M3 | Approval boundary (split 2026-10-27 into M3a and M3b, ADR-0021) | M3a: `edge-config` (folders only; the route chart with a closed schema; CI check), the ruleset's required reviewer on `external/**`, Kyverno reality gates. M3b: the GKE Gateway with Cloud DNS, Certificate Manager and Cloud Armor, the metadata spine's alert join, FQDN egress, per-System Cloud SQL grants, default-deny and Pod Security baseline | Repo boundaries can carry the approval model; every other door to the edge is refused; the spine joins incidents structurally | C-09..C-14, C-24, C-34 | [m3-approval-boundary.md](m3-approval-boundary.md) |
| M4 | Factory slice (pre-registered 2026-11-11, ADR-0024; dropped 2026-11-29 before its first agent pull request, ADR-0025) | One change class, a Go-module bump on `svc-hello` (`go.mod` and `go.sum`, CI-only), end-to-end: tests and a trusted class check as done-criteria, the approval packet, PRs from an agent GitHub App, the scorecard, L1→L2 promotion under a frozen rule, automatic demotion to L1 by a second App, and one release-pinned skill in `platform-knowledge`; the class file and the machinery live in a controls repo the agent cannot reach | The autonomy ladder works: a change class earns merge rights from its own track record and loses them automatically when a merged change turns out wrong. *2026-11-29:* not shown: the machinery was built and probed and never switched on, and the agent layer is not pursued in this project (ADR-0025) | C-15..C-22, C-25 | [m4-factory-slice.md](m4-factory-slice.md) |
| M5 | Stand-up from empty | Draft setup guide | Whether a new operator can deploy the example from the public repositories | C-35 | [Registered, untested](claims-register.md#m5--stand-up-from-empty) |

*2026-11-29:* the fourth column states what each milestone set out to show,
not what it showed. The grades are in the scoreboard in
[`claims-register.md`](claims-register.md): for example, C-32, a rebuild's
cost read from the billing export, did not run because the export holds no
rows for the project, and no measured cost exists for the current
configuration.

**Claims do not always stay in the milestone they were registered for.** The
Claims column above is the register's assignment, which is deliberately not
rewritten when a claim moves; the Grade column of the scoreboard in
`claims-register.md` records the move instead. C-01 and C-03 were deferred
from M1 and graded at M2's close (2026-09-17). C-08 was registered as an M2
stretch. M3 recorded it as NOT REACHED on 3 November 2026. C-26 tested a related question on the new engine.

C-25's subject is removed by ADR-0017, and its grade
column is dealt with at M2b's close. C-23 (added 2026-08-06) and C-24 and
C-25 (added 2026-09-17) were registered after the 2026-07-31
pre-registration, as were M2b's C-26..C-33; each is dated in the register.
M4's readiness note (2026-11-11) runs C-15..C-22 and does not run C-25, which
stays in M4's Claims cell. *2026-11-29:* M4 was dropped before its first agent
pull request; C-15..C-21 are NOT REACHED and retired by ADR-0025, C-22 is
PARTIAL, and C-12's remainder, which ADR-0024 moved past M4, has no
milestone.
The scoreboard in `claims-register.md` is the authority in every case.

## Entry template

The four-part layout for ADJUSTED grades was added on 2026-09-23 and applies
from M2b's grading on; the ADJUSTED grades given at M2's close (C-01, C-06,
C-07) are not rewritten to fit it.

```markdown
# M<N>: <name> — <date>

## Built
<what exists now that didn't before; key commits/PRs>

## Data
<the numbers the register asked for: wall-clock, cost, counts, review times>

## Claims graded
<C-NN: HELD/ADJUSTED/PARTIAL/UNSUPPORTED/WRONG/NOT REACHED — evidence, one paragraph each; ADR links for
ADJUSTED/WRONG. An ADJUSTED grade keeps four things apart: the prediction as
registered and how it failed; the revised mechanism (superseding ADR); what
the revised mechanism was observed to do; what is still unresolved.>

## Research verified
<[unverified] items resolved this milestone, with primary-source citations>

## Surprises
<what the design didn't anticipate, good or bad — raw material for the next ADR>
```

</details>
