# Claims register

Pre-registered 2026-07-31, before the first build command (ADR-0008). Each
claim is a falsifiable prediction made by the design docs, with the test that
grades it and the data to collect. Append-only: claims are added with a date,
never reworded or deleted. Grades change only via a linked build-log entry.

Grades: **UNTESTED** → **HELD** | **ADJUSTED** (superseding ADR linked) |
**WRONG** (ADR linked).

*2026-10-27:* from M3's readiness note on, grades use the six words of
[ADR-0020](../adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md)
(HELD, ADJUSTED, PARTIAL, UNSUPPORTED, WRONG, NOT REACHED) and may carry a
pre-committed ceiling.

## Scoreboard

| ID | Claim (short) | Milestone | Grade |
|----|---------------|-----------|-------|
| C-01 | Terraform ends at layer 0 | M1 | **ADJUSTED** (2026-09-17, ADR-0016 §7) — deferred from M1 |
| C-02 | Tear-down/rebuild is cheap enough to run between sessions | M1 | **HELD** on wall-clock and interventions (2026-08-28); the pre-registered spend figure exists only from 2026-08-27, so it is unrecoverable for all but M1's last two days (scope recorded 2026-09-21) |
| C-03 | provider-upjet-gcp covers the kinds the Compositions need | M1 | **HELD** for the kinds M2 composes: seven created and reconciled, one create-path gap (IAM `sql.User`); two kinds C-03 names that M2 does not compose (GCS bucket, Cloud DNS records) never hands-on created (2026-09-17; scope recorded 2026-09-21), and not carried forward, because ADR-0017 retires the provider ([M2b entry](m2b-engine-swap.md), 2026-10-31) — deferred from M1 |
| C-04 | One Argo app-of-apps can own the whole cluster surface | M1 | **HELD** for the M1 surface (2026-08-28) |
| C-05 | One YAML per tenant materializes the full tenant surface | M2 | **HELD** (2026-09-17) |
| C-06 | Ownership moves with a YAML edit, no re-plumbing | M2 | **ADJUSTED** (2026-09-17, ADR-0016 §1–2) |
| C-07 | Database claims: guardrails replace review | M2 | **ADJUSTED** (2026-09-17, ADR-0016 §3–4) |
| C-08 | The System schema survives a Composition swap | M2 (stretch) | **NOT REACHED** (2026-11-03): no governance decision, and no composition layer to swap since ADR-0017 ([M3 entry](m3-approval-boundary.md)) |
| C-09 | internal→external is a `git mv` that forces security review | M3 | **ADJUSTED** (2026-11-03, ADR-0021 §10; at the pre-committed ceiling): every path into `external/` through the rule blocked; the flip merged only by the owner's recorded lift ([M3 entry](m3-approval-boundary.md)) |
| C-10 | CI can hold folder ↔ field consistency | M3 | **ADJUSTED, scoped** (2026-11-03, ADR-0021 §2, ADR-0023 §2; at the ceiling): all eight cases refused; a counter-example outside them, a pull request that edits the check's workflow (#19) ([M3 entry](m3-approval-boundary.md)) |
| C-11 | Kyverno reality gates back every intent gate | M3 | **ADJUSTED** (2026-11-03, ADR-0021 §9; at the ceiling): 33 attempts on three doors, 0 admitted ([M3 entry](m3-approval-boundary.md)) |
| C-12 | The metadata spine joins alert→team→repo→PRs structurally | M3 | **PARTIAL** (2026-11-03; at the ceiling): alert → team and repo in three lookups, none searched; "PRs merged since the last healthy state" not run, moves to M4 ([M3 entry](m3-approval-boundary.md)) |
| C-13 | The edge model works on GKE as designed | M3 | **ADJUSTED** (2026-11-03, ADR-0021 §2 and §5; at the ceiling): every case held; one SQL-injection form not refused by Cloud Armor, source unknown ([M3 entry](m3-approval-boundary.md)) |
| C-14 | FQDN egress policy is available where the design assumes it | M3 | **HELD** (2026-11-03): Standard cluster, no edition requirement; allowed host reached, `example.com` refused, 24 of 24 under churn ([M3 entry](m3-approval-boundary.md)) |
| C-15 | A rung is enforceable by branch protection + CODEOWNERS alone | M4 | **NOT REACHED** (2026-11-29, retired by ADR-0025): the L1 switch-on never happened, so no case at L1 or L2 ran; P1 and P3 ran on the throwaway repository, as data ([M4 entry](m4-factory-slice.md)) |
| C-16 | The approval packet keeps L1 review real, not ritual | M4 | **NOT REACHED** (2026-11-29, retired by ADR-0025): no queue-item pull request and no seed opened on `svc-hello`, so nothing was reviewed at L1 ([M4 entry](m4-factory-slice.md)) |
| C-17 | The scorecard derives from PR metadata + verification alone | M4 | **NOT REACHED** (2026-11-29, retired by ADR-0025): no queue-item pull request on `svc-hello` to derive from; the scheduled scorecard ran 13 times on empty input, as data ([M4 entry](m4-factory-slice.md)) |
| C-18 | Escape detection is automatic enough for automatic demotion | M4 | **NOT REACHED** (2026-11-29, retired by ADR-0025): no promotion and no L2, so no injection ran; the ratchet App was installed nowhere ([M4 entry](m4-factory-slice.md)) |
| C-19 | A change class can earn L2 on accrued track record | M4 | **NOT REACHED** (2026-11-29, retired by ADR-0025): no L1 run, so no streak; no queue item opened and nothing merged by the machinery on `svc-hello` ([M4 entry](m4-factory-slice.md)) |
| C-20 | Gates can be three-outcome in practice | M4 | **NOT REACHED** (2026-11-29, retired by ADR-0025): no queue item 1 to force; on pull requests that are not queue items, `class-scope` passed once, failed once and was inconclusive twice, as data ([M4 entry](m4-factory-slice.md)) |
| C-21 | Agents operate PR-only with their own identity, fully attributable | M4 | **NOT REACHED** (2026-11-29, retired by ADR-0025): the L1 switch-on and the Apps on `svc-hello` never happened, so no attempt ran; P4's probe copy of the model-job attempts found each refused or absent, as data ([M4 entry](m4-factory-slice.md)) |
| C-22 | Knowledge freshness and the question bank work as CI | M4 | **PARTIAL** (2026-11-29; at the ceiling): staged true positive, re-verification (a local run), release 1 and its pin held; true negative and the pin's advance and revert not run, no class bump merged; no question bank; unrun cases will not be run (ADR-0025) ([M4 entry](m4-factory-slice.md)) |
| C-23 | Image pulls ride the Google-API path; internet egress reduces to git (added 2026-08-06) | M1 | **HELD** (2026-08-28) |
| C-24 | A per-System IAM Condition makes a team's Cloud SQL grants independent between Systems (added 2026-09-17, ADR-0016 §2) | M3 | **HELD** (2026-11-03): the sibling's grants in 75 of 75 polls through a team move; svc-ledger stood in for svc-onboard ([M3 entry](m3-approval-boundary.md)) |
| C-25 | A provider release with the sql.User fix removes the manual database-user step (added 2026-09-17, ADR-0016 §4) | M4 | UNTESTED — subject removed by ADR-0017; not an M4 claim, and not graded ([M2b entry](m2b-engine-swap.md), 2026-10-31) |
| C-26 | The existing tenant files drive the new engine unchanged (added 2026-09-19, ADR-0017 §3) | M2b | **HELD** (2026-10-31; Session A reconstructed from audit logs, [M2b entry](m2b-engine-swap.md)) |
| C-27 | Ownership still moves with a YAML edit on the new engine, and a broken naming rule fails loudly (added 2026-09-19, ADR-0017 §10) | M2b | **HELD** (2026-10-31; reconstructed, [M2b entry](m2b-engine-swap.md)) |
| C-28 | Guardrails replace review without a custom API: a values file only the platform renders (added 2026-09-19, ADR-0017 §4–7 and §9) | M2b | **ADJUSTED** (2026-10-31, ADR-0022 §1–2, [M2b entry](m2b-engine-swap.md)) |
| C-29 | The engine cutover is a rebuild: nothing durable is re-created, and rollback is a rebuild too (added 2026-09-19, ADR-0017 §12) | M2b | **HELD** (2026-10-31; forward leg reconstructed, [M2b entry](m2b-engine-swap.md)) |
| C-30 | The new stack is smaller, measured rather than asserted (added 2026-09-19, ADR-0017) | M2b | **HELD, scoped** (2026-10-31): falsifier not met; "fewer recipe lines" missed, +11.0% ([M2b entry](m2b-engine-swap.md)) |
| C-31 | The engine runs on narrow custom roles, and what they leave out is the third deletion lock (added 2026-09-21, ADR-0018) | M2b | **HELD** (2026-10-31, [M2b entry](m2b-engine-swap.md)) |
| C-32 | Rebuild cost is measured, not estimated (added 2026-09-22, ADR-0009 and ADR-0015) | M2b | UNTESTED — the test did not run; the only billing export holds no rows for the project (2026-10-31, [M2b entry](m2b-engine-swap.md)) |
| C-33 | A removed, renamed or broken file deletes no tenant by itself, and a Kyverno outage recovers with one manual sync per failed Application (added 2026-09-24, ADR-0019) | M2b | **HELD, scoped** (2026-10-31, ADR-0022 §3–4): (e) under a deviation; (x) a counter-example outside the registered cases ([M2b entry](m2b-engine-swap.md)) |
| C-34 | Tenant namespaces are isolated by default (added 2026-10-27, ADR-0021 §15) | M3 | **ADJUSTED** (2026-11-03, ADR-0023 §1): the golden path broke for 15 minutes as shipped; fixed by allowing NodeLocal DNSCache, then every case held ([M3 entry](m3-approval-boundary.md)) |
| C-35 | A cold operator stands the reference build up from empty, from the public repositories alone (added 2026-12-01) | M5 | UNTESTED |
| C-36 | A dedicated service account bootstraps management without user credentials on the runner | Management | **HELD, scoped** (2026-12-13) — [clean hosted bootstrap](development-pilot.md#clean-management-bootstrap), [previous correction](isolated-rehearsal.md#management-foundation) |
| C-37 | One environment request delivers a responding workload without intervention | Management | **HELD, scoped** (2026-12-13) — [fresh request with a prestarted watcher](development-pilot.md#isolated-follow-up), [earlier intervention](development-pilot.md#staging-handoff) |
| C-38 | Independent domain approval creates one bound repository | Management | **NOT REACHED** (2026-12-13) — [platform-owned fixture](development-pilot.md#registration-and-access) |
| C-39 | A child releases and rolls back while management reconciliation is paused | Management | **HELD, scoped** (2026-12-13) — [management Argo CD paused, staging unchanged](development-pilot.md#independent-releases) |
| C-40 | Two consumers share data with distinct grants and independent withdrawal | Management | **HELD** (2026-12-13) — [disposable bucket and simulated second domain](development-pilot.md#shared-storage) |

*2026-10-27:* ADR-0020's vocabulary applies from M3's readiness note on; every grade above was given under ADR-0008's three words and stands.

## M1 — Spine

- **C-01 — Terraform ends at layer 0.** (`platform-pattern.md` thesis)
  After bootstrap (project, VPC, GKE, workload identity, Argo CD install),
  every platform change lands as a PR; no recurring Terraform.
  **Test:** count `terraform apply` runs after M1 completes, across the entire
  build. Target: zero. **Data:** every exception and why it couldn't be a PR.
- **C-02 — Tear-down/rebuild is cheap.** (CLAUDE cost model; `platform-pattern.md`)
  The cluster can be destroyed between sessions and rebuilt from
  `platform-bootstrap` + Argo sync without manual steps.
  **Test:** scripted down/up cycle, run at least 3 times. **Data:** wall-clock
  minutes down and up; manual interventions (target zero); actual monthly GCP
  spend.
- **C-03 — provider-upjet-gcp kind coverage.** (`research/crossplane-v2-2026.md`,
  currently [unverified] — the research verified the AWS family)
  The GCP provider family covers every kind the Compositions need: Cloud SQL
  instance/database/user, GCS bucket, service account + IAM bindings, Artifact
  Registry, Cloud DNS records.
  **Test:** primary-source check of the provider docs, then hands-on create of
  each kind. **Data:** kind-by-kind checklist with provider versions; gaps and
  workarounds.
- **C-04 — One app-of-apps owns the cluster surface.** (`platform-pattern.md`)
  Argo CD from `platform-config` manages Crossplane, Kyverno, ESO,
  external-dns, gateway, and the XRDs/Compositions with sync status as the
  single truth.
  **Test:** fresh cluster reaches all-synced from empty with no manual
  ordering. **Data:** CRD-race / sync-wave workarounds required (a known
  friction the design doesn't currently acknowledge).
- **C-23 — Image plane on the Google-API path.** (ADR-0010; added 2026-08-06,
  during M1 — the register allows dated additions.)
  With private nodes + Private Google Access, every cluster image pull is
  served by Artifact Registry remote repositories (`*.pkg.dev`); the only
  internet egress the cluster generates is Argo CD's git traffic to GitHub
  through Cloud NAT.
  **Test:** with the cluster up and Argo CD running, inspect NAT logs / VPC
  flow logs: no egress to public registries; image pulls resolve to the
  Google-API path. **Data:** the list of upstream registries proxied; any
  image that could not be served through a remote repo and what was done
  about it.

### M1 grading note (2026-08-28)

Graded at M1 close; full evidence and reasoning in
[`m1-spine.md`](m1-spine.md) under "Claims graded".

**HELD:** C-02 (3 scripted cycles; 0 manual interventions on cycles 2 and 3,
the single cycle-1 intervention caused by a mechanism ADR-0011 has since
deleted — actual monthly spend still open, see the entry), C-04 (all-synced
from empty, twice, at the cost of five sync-wave workarounds; graded for the
Crossplane surface M1 built, not the full addon list the claim names), C-23
(two independent pullers, digest-matched, zero registry egress).

**Deferred, not graded:** C-01 and C-03. Neither claim's test can run at M1 —
C-01 counts terraform applies *after* M1 completes, and C-03's hands-on half
needs Compositions that are M2 work. Both are re-scheduled for M2 close. The
claims themselves are unchanged per the append-only rule; only the grade
column carries the deferral.

**The pattern worth naming:** two of five M1 claims turned out to be assigned
to a milestone that cannot execute their test. Surprise 9 recorded that a
claim's test is a requirement on the *build*; this adds that it is also a
constraint on the *schedule*. Pre-registration should ask, at write time,
"what must exist for this test to run, and does that exist by this
milestone?" — a question worth applying now to every remaining claim rather
than rediscovering it at each close.

## M2 — Paved road

- **C-05 — One YAML per tenant.** (`platform-pattern.md`, System resource)
  A single System XR materializes namespace, Argo AppProject, RBAC bindings,
  quotas, and an Artifact Registry prefix.
  **Test:** onboard a second tenant with one file. **Data:** lines of YAML per
  tenant; wall-clock from PR merge to usable namespace.
- **C-06 — Ownership moves without re-plumbing.** (`platform-pattern.md`)
  Identity binds at one point (IdP group → IAM → RBAC), so a reorg is a YAML
  edit.
  **Test:** move `svc-hello` between teams. **Data:** files touched (target:
  1), anything that had to be re-created.
- **C-07 — Guardrails replace review for databases.** (ADR-0003)
  A database claim in the service repo provisions on the golden path;
  Kyverno/Composition bounds block out-of-range requests; deletion protection
  holds.
  **Test:** (a) PR → usable database, timed; (b) claim requesting an oversized
  instance and a wrong region is denied at admission; (c) delete the claim —
  the database survives (`managementPolicies` omit Delete).
  **Data:** minutes PR→ready; denial messages as seen by the developer; state
  after claim deletion.
- **C-08 — Schema survives the Composition swap.** (`platform-pattern.md`;
  stretch) Whether a "system" maps to a namespace or a project is absorbed by
  the Composition, not the developer-facing schema.
  **Test:** implement an alternate Composition for the same XRD without a
  schema change. **Data:** schema fields that leaked implementation detail.

### M2 readiness note (2026-09-02)

The question the M1 grading note asked for — "what must exist for this
test to run, and does it exist by this milestone?" — was applied to
C-05..C-08 before M2's first build command. Result, with the full
prerequisite list in [`m2-paved-road.md`](m2-paved-road.md): all four
tests are runnable at M2, so no claim is re-scheduled. Two of them cannot
be *defined* until decisions the register silently assumed are made — the
tenant model behind "move `svc-hello` between teams" (C-06), and the
database credential path behind "usable database" (C-07) — and those go to
ADRs before the `System` XRD is written. Four `terraform apply` runs are
required by the tests and are pre-declared there for C-01's count. Claims
unchanged, per the append-only rule.

**2026-09-14 — the gating decisions landed as ADR-0012..0015** (tenant
model; database credential path; admission mechanism; durable resources and
the rebuild). Two consequences for this register, stated before the build:
C-06's "move `svc-hello` between teams" is a one-line edit of
`spec.owner.team` with one predicted re-creation (the registry IAM member);
and from M2 on, C-02's rebuild is no longer "from empty" — durable resources
are adopted on `up`, and the cycle results record adopted-vs-recreated so
C-07(c) and C-02 share evidence. Claims unchanged.

**2026-09-16 — M2 was built and first exercised.** One bundled `terraform
apply` for layer 0 and one for layer 1 (layer 1 twice — the second an
outputs-only re-apply after an operator error), with layers 2 and 3 carried on
the normal rebuild; both XRDs and Compositions live on a rebuilt cluster, two
tenants, one database an application logs into with no password, after one
manual out-of-band user create forced by an upstream provider bug; and Kyverno
installed. First data exists for C-05, C-06 and C-07(a)(b), and for C-01's
apply count, C-02's bring-up and C-03's hands-on half; C-07(c), the Argo CD
denial surface, a clean C-06 re-run and a parked rebuild have not been run,
and C-08 was not attempted. **Nothing is graded:** every M2 claim stays
UNTESTED in the scoreboard until M2 closes, because ADR-0008 earns grades at
a close with evidence rather than asserting them mid-milestone. The evidence,
the misses, and a provisional reading that is explicitly not a set of grades
are in [`m2-paved-road.md`](m2-paved-road.md). Claims unchanged.

### M2 grading note (2026-09-17)

Graded at M2 close; full evidence and reasoning in
[`m2-paved-road.md`](m2-paved-road.md) under "Claims graded".

**HELD:** C-05 (second tenant from one file of eleven non-comment lines;
merge to Ready 4m08s, to a running workload about five minutes), C-03 for the
kinds M2 composes (seven kinds created and reconciled at namespaced scope on
v3.0.0; one recorded gap — an IAM `sql.User` cannot be created, upstream
issue #1000, workaround one out-of-band command then adoption; GCS bucket and
Cloud DNS records not hands-on tested, carried to M3).

**ADJUSTED, each with its superseding ADR (ADR-0016):** C-01 (four applies
on the persistent layers after M1 against a target of zero, plus two changes
that rode the ordinary rebuild — identity and reachability for a new
capability are a declared Terraform crossing; nothing a tenant, service,
database or ownership change needs was), C-06 (the one-line move re-creates
three cloud grants in about two minutes, but only once the team is part of
those objects' names; first run moved nothing in the cloud while reporting
Ready; a sibling System loses its team's grant for about five minutes until
ADR-0016 §2 is built), C-07 (passwordless database in 17m45s with one manual
command forced by the provider bug; denial messages clear at the CLI and the
API server for every bad claim and through Argo CD for one; the reality gate admitted what it exists to deny until it was
fixed; claim deletion, survival and 66-second adoption held cleanly).

**Not attempted:** C-08 (stretch). Its test needs organization-level
project-creation power for the provider identity, a governance question that
was not decided. Deferred to M3, the same way C-01 and C-03 were deferred
from M1: the claim and its milestone column are unchanged, only the grade
column carries the deferral. Also not done: ADR-0015 §6's second rebuild
mode (after a deliberate delete), carried forward in the build log.

**C-02**, graded HELD at M1, is not regraded. ADR-0015 changed what it
measures; cycle 5 is its first clean cycle under the new meaning — zero
manual interventions, 35m31s up, three durable resources adopted, none
re-created.

**Added, dated 2026-09-17, from ADR-0016:** C-24 and C-25 below. Existing
claims unchanged per the append-only rule; only the grade column moved.

**The pattern worth naming this time:** M1's note was that a claim's test
constrains the schedule. M2's is that *a readiness signal is not evidence*.
Three of M2's defects — a team move that moved nothing in the cloud, a grant
deleted by a sibling, a gate that matched nothing — were invisible at every
level the platform reports on, and were found only because the tests read the
cloud side rather than the object. Pre-registration should ask of every
remaining claim: what would this test look at if the platform were lying?

## M2b — Engine swap

Added 2026-09-19 from [ADR-0017](../adr/0017-config-connector-engine-platform-rendered-forms.md),
before any build command for it ran. ADR-0017 retires Crossplane from the
reference path in favour of Config Connector with platform-rendered Helm
charts. **No M2 grade changes:** C-05, C-06 and C-07 were graded on Crossplane
and stay as graded. The claims below are the same questions asked of the new
engine, with M2's measured numbers as their baselines, plus two questions the
swap itself raises. C-31 was added on 2026-09-21 from
[ADR-0018](../adr/0018-engine-permissions-are-a-list-in-platform-roles.md),
which folds a second decision into this milestone, also before any build
command ran. C-28 (b) and (b2), C-29 and C-30 were reworded the same day to
account for it — before this section's first commit and before any build
command, the only point at which the append-only rule allows it. On
2026-09-22, from a second outside review and under the same rule, C-28 (b)
and (b2) and C-29's Data were extended again, with (b)'s "per-System budget"
renamed "per-System claim limit" to match ADR-0017 §6, and C-31's Data was
extended; C-32 was added the same day from ADR-0009's cost estimate and ADR-0015's cost
consequence, also before any build command ran. The claim texts of
C-01..C-25 are unchanged per that rule; their grade cells may still gain
scope notes through a linked build-log entry, as C-03's and C-04's already
have. C-25's subject is removed by ADR-0017 and its grade column is dealt
with at M2b's close, by a linked build-log entry like any other. C-03's
carried-forward hands-on checks — a GCS bucket and Cloud DNS records — will
never run on the provider C-03 names, which ADR-0017 retires, so at M2b's
close a linked build-log entry of the same kind records them as never
tested by hand, rather than carrying them to M3.

On 2026-09-23, C-02's grade cell gained a scope note the same way, for its
spend data point, and C-03's was made exact about which kinds it covers. Both
rest on post-close addenda dated 2026-09-21:
[C-02's third data point](m1-spine.md#post-close-addendum-2026-09-21-c-02s-third-data-point)
in the M1 entry, and
[what C-03's HELD covers](m2-paved-road.md#post-close-addendum-2026-09-21-what-c-03s-held-covers)
in the M2 entry. No claim text and no grade changed.

On 2026-09-24, C-33 was added from
[ADR-0019](../adr/0019-a-file-change-deletes-no-tenant-by-itself.md), which
turns three things ADR-0017 left to convention or left open into guards, also
before any build command ran. It tests those guards, and a Kyverno outage, in
the local rehearsal. The texts of C-26..C-32 are unchanged; ADR-0019 §2 also
fixes the order in which C-28 (c) is run — on the System to which C-28 (a)
adds a claim, while both claims exist.

- **C-26 — The tenant files survive the engine.** (ADR-0017 §3; C-05 asked
  again, and C-08's idea tested harder than its own test would have)
  The files in `systems/tenants/` drive the new engine without edit and
  materialize the same tenant surface; a new tenant is still one file.
  **Test:** cut over with `systems/tenants/` untouched; then onboard a third
  tenant with one file. **Data:** bytes changed in existing tenant files
  (target: zero); objects present in M2's tenant surface and absent now, and
  the reverse; wall-clock from merge to a running workload (M2 baseline: 4m08s
  to Ready, about five minutes to a workload).
- **C-27 — Ownership still moves with a YAML edit.** (ADR-0017 §10; C-06
  asked again)
  Changing `spec.owner.team` re-creates the three team-bearing cloud grants
  through Argo CD apply-and-prune, and the cloud agrees.
  **Test:** move `svc-hello` between teams while polling the project and
  repository IAM policies from the cloud side every ten seconds; then
  deliberately break the naming rule on one member and move again.
  **Data:** files touched (target: 1); resources re-created (predicted: 3);
  seconds from merge until the cloud policy shows the new team and not the old
  (M2 baseline: 1m55s); whether anything reported healthy while the cloud
  disagreed (M2 baseline: yes, on the first run); whether the broken rule
  fails loudly or silently (predicted: loudly, as a failed sync).
- **C-28 — Guardrails replace review without a custom API.** (ADR-0017 §4–7 and §9;
  C-07 asked again)
  A `claims.yaml` in the service repo provisions on the golden path; the form
  is enforced by who renders it rather than by an API type; deletion
  protection holds.
  **Test:** (a) PR → usable database, timed, with no out-of-band command;
  (b) each of these is refused — a wrong region, an oversized request, the
  cross-field rule, an extra key (`ipv4Enabled: true`), a string crafted to
  inject YAML, a claim over the per-System claim limit, an unknown key under
  `environment`, a claim name containing a hyphen, size L with
  `tier: critical` in a standard-tier System, also when the `claims.yaml`
  sets `system.tier: critical` (with a tenant file that states
  `tier: standard` and with one that leaves `tier` out) — and so is a raw
  `SQLInstance` placed in the tenant's `k8s/`, an Argo CD Application placed there and aimed at the platform's project,
  with and without `metadata.namespace: argocd`, a Config Connector object in
  a gated group (`sql`, `iam`, `artifactregistry`) created, edited or deleted
  with `kubectl` by a team member, and an edit by anyone that removes or
  changes the abandon annotation on a durable object; (b2) two things
  predicted *not* to be refused, each recorded: a `claims.yaml` that sets a
  real platform value (`environment.projectID`, and separately
  `system.tier: critical`) — `valuesObject` outranks it
  and the schema sees only the merged values (ADR-0017 §4), so the test is
  that the rendered output is byte-identical with and without it; and a
  Config Connector object in an ungated group the identity holds no write
  permission in (a `StorageBucket`) — admitted by the API server and never
  actuated. The group is named because "ungated" does not mean "unpermitted"
  while the broad roles are bound: `roles/cloudsql.admin` also carries a few
  writes outside Cloud SQL, and `roles/compute.viewer` lets the engine read;
  (c) remove the entry — the instance survives; restore it — the
  instance is adopted.
  **Data:** minutes PR→usable and manual commands (M2 baseline: 17m45s, one);
  every refusal verbatim from every surface it appears on — the PR check, the
  claims Application's status, Kyverno — and which surfaces a developer can
  actually see; anything that admitted; seconds to adopt (M2 baseline: 66).
- **C-29 — The cutover is a rebuild.** (ADR-0017 §12; ADR-0015's adoption
  used as the migration mechanism)
  Switching engines costs one `down` and one `up`, re-creates nothing durable,
  and is reversible the same way.
  **Test:** `down` on Crossplane, `up` from the Config Connector branch; then
  the reverse, once. Both legs run with the engine identity still holding the
  built-in roles Crossplane's holds. ADR-0018's custom roles are bound too; a
  desk check before the first leg must show each is a subset of the built-in
  role it replaces, so that they add nothing (ADR-0018 §4). If it does not,
  the leg does not start. C-29's data closes with the reverse leg; the return
  build onto Config Connector belongs to C-31. **Data:** adopted versus
  re-created for each durable
  resource (target: all adopted, none re-created); each non-durable resource
  the new engine could not acquire and what was done about it; seconds any
  grant was absent from the cloud policy; manual interventions (target: zero);
  `up` wall-clock (M2 baseline: 35m31s); and whether `postgres` accepts the
  `<claim>-admin` Secret's value after the forward leg, from one `psql` login
  (it settles ADR-0017 §8's [I] on `rootPassword` riding in an update).
- **C-30 — The new stack is smaller.** (ADR-0017 Context — the reason for the
  swap, made falsifiable)
  For the same tenant surface, the new engine asks less of the cluster and of
  the reader.
  **Test:** count both engines at the same tenant surface, Crossplane from the
  last M2 cycle and Config Connector after cutover. **Data:** engine pods and
  their memory; CRDs installed; non-comment lines of recipe, schema and policy;
  the kinds and concepts a reader must learn to follow one tenant from its file
  to its cloud resources, listed by name; layer-0 and `platform-roles`
  resources that exist for the engine's identity. **Prediction, written now
  and expected to come out mixed:** fewer pods, fewer recipe lines — and more
  CRDs, by a wide margin. Concepts: still fewer on the new engine, by a
  smaller margin than the swap alone would give. The count is reported twice
  — with and without the three things ADR-0018 adds (an eighth repo, the
  custom role, a second home for Terraform) — and "less of the reader" is
  falsified if the total with them is not lower than Crossplane's.
- **C-31 — The engine runs on narrow roles, and what they leave out is the
  third lock.** (ADR-0018; ADR-0017 §1, §7 and §9; ADR-0015 §1 and §5)
  After C-29 has run both legs on the permissions Crossplane holds, one
  `platform-roles` apply made with the cluster down removes the four broad
  built-in grants. The engine identity then holds four custom roles — 21
  permissions, each traced to a Config Connector v1.156.0 call, against about
  270 — plus the read-only `roles/compute.viewer`, unchanged and stated. On
  those it adopts everything as C-29's forward leg did, onboards and offboards
  a tenant, provisions a database, and cannot delete a durable resource, edit
  a role, or grant a project role outside the two-role list.
  **Test:** (control, first session, broad roles) a raw scratch
  `ArtifactRegistryRepository` with no abandon annotation — in a scratch
  namespace that is not a tenant's (no system label, so ADR-0017 §7's gate
  does not match it; it carries the project annotation), created by the
  operator with `kubectl` — is created and deleted through Config Connector,
  and the cloud delete *succeeds* — so the
  lock test can see a real delete. (desk, before narrowing) each role file is
  a subset of the built-in role it replaces; the first session's audit log
  lists the write permissions the engine really used. (desk, after narrowing,
  no cluster) the project's policy shows exactly five grants for the identity
  — the four custom roles and `roles/compute.viewer` — and none of the four
  broad built-in roles; a script acting as the engine passes its
  must-succeed list and is refused on its must-be-refused list — the four
  durable deletes on scratch resources, an edit to its own role, a
  `roles/viewer` grant on the project. (a, return build, must succeed) `up` on
  Config Connector with every durable resource adopted and none re-created,
  the parked instance woken, every Application Synced and Healthy, no object
  with a permission error; a scratch tenant onboarded from one file with one
  database claim, then offboarded. (b, return build, must be refused by
  Google) in the same kind of scratch namespace, the Kubernetes objects for a
  raw scratch registry and a raw scratch database, neither carrying the
  abandon annotation, are deleted — so the role is the only lock left
  standing — and the cloud side is read.
  **Data:** permission counts before and after, from `gcloud iam roles
  describe`; write permissions seen in the first session's audit log that the
  files lacked; every refusal verbatim, paired with a cloud-side read (still
  present, creation time unchanged); the adoption table and `up` wall-clock
  beside C-29's forward leg; every permission error for the engine identity
  after the narrowing, verbatim, split into found at the desk and found in
  the cluster, with the permission that fixed it and whether the error named
  it; `platform-roles` applies needed after the narrowing (target: zero);
  what Config Connector does with a delete Google refuses — stuck finalizer
  or not, the condition's text, whether the namespace hangs, what released
  it; minutes from a fix's apply until the engine's next call succeeds; grants
  found on the identity that are not in the repo (target: none); whether the
  first real project grant through Config Connector passes the condition,
  which the desk script cannot show; the tenants the first session added or
  moved, listed beside the adoption table so the comparison is read with
  them in view; the scratch cloud resources left behind and the `gcloud`
  deletes a person made to remove them (ADR-0015 §5); and the scratch
  tenant's name going onto the retired list when its file is removed and
  coming off after those deletes (ADR-0017 §9).
  **Prediction, written now:** every refusal holds; one or two permissions are
  missing on the first try and the desk finds at least one of them; the
  refused deletes leave their objects stuck until the annotation is added.
  **Falsified if** the engine identity deletes a durable resource from the
  cloud; or a resource C-29's forward leg adopted is re-created; or the golden
  path needs a permission the design forbids (a durable delete, anything
  under `iam.roles.`, an unconditioned `projects.setIamPolicy`); or the
  `roles/viewer` grant appears in the project's policy; or the engine's edit
  to its own role succeeds; or a failure in the return build can neither be
  tied to a denied call by the engine identity in the audit log nor be
  reproduced with the four built-in grants restored.
- **C-32 — Rebuild cost is measured, not estimated.** (ADR-0009's cost
  estimate, at the end of its Decision — "Session burn rises from near-zero
  to roughly $0.50/hour while the cluster exists" — and ADR-0015 §4 with its "Stopping is not free"
  consequence, which promises the cost "is recorded per session when the
  deferred cost analysis is picked up"; added 2026-09-22)
  The billing export makes the project's published cost estimate checkable:
  an M2b session's spend can be read from the export rather than inferred,
  and a parked day has a number too.
  **Test:** read the billing export for each M2b session — every cutover leg,
  the return build, and the narrowing session — and for the parked days
  between them, keyed to the reference project. Compare against ADR-0009's estimate. No
  figure is published that the export does not carry; nothing is estimated
  from memory.
  **Data:** list-price and net (post-credit) spend per M2b session, with the
  session's `up` and `down` wall-clock beside it so the hourly rate is
  derivable; the implied cost per cluster-hour against ADR-0009's roughly
  $0.50/hour; the parked-instance line items (storage and the private IP,
  which ADR-0015 says bill while parked) as a cost per parked day; the
  September baseline the export already holds — 2026-09-01 → 09-21 as read
  on 2026-09-21 (that day still partial), $17.03 list price,
  net zero under the trial credit, which covers M2, its close and the M2b
  design work; and the same spend split by the `system` label the charts put
  on each instance and registry (ADR-0017 §8), so a System's share is read
  from the export rather than allocated by hand [I: that those labels reach
  the billing export rests on secondary sources].
  **Prediction, written now:** the measured hourly rate for a session with the
  cluster up lands within the same order of magnitude as ADR-0009's estimate
  but not on it,
  because the estimate predates the Cloud SQL instance and the Tailscale
  subnet router; a parked day costs little but not nothing; and the largest
  single surprise is a session that was left running, not a rate that is
  wrong.
  **Falsified if** the export cannot be tied to a session — no session's spend
  can be isolated from it — or if a published cost figure still has to come
  from an estimate after M2b closes.
- **C-33 — A removed, renamed or broken file deletes no tenant by itself,
  and a Kyverno outage recovers with one manual sync per failed
  Application.** (ADR-0019; ADR-0017 §3, §4, §7 and its Consequences; added
  2026-09-24)
  None of these deletes a tenant's Application, namespace or claim objects
  without a person's step: a merge that removes or renames the
  ApplicationSet, renames `tenants/`, removes a tenant file, removes a
  System's last claim, misnames its `claims.yaml`, carries a malformed tenant
  file, or makes `charts/system` stop rendering the tenant Namespace; nor a
  `kubectl delete` of the ApplicationSet with the default background cascade.
  And once a Kyverno outage ends, the namespace teardown it blocked completes
  by itself, and each Argo CD sync it blocked completes with at most one
  manual sync per Application. (The engine's own finalizer updates are not
  tested: no engine runs in the rehearsal.)
  **Test:** in the local rehearsal, with the engine's CRDs installed and no
  engine running, and three tenants: two with one claim each, one with no
  `claims.yaml`. (a) Remove the ApplicationSet's file, then restore it; rename
  the ApplicationSet; delete it with `kubectl` (background cascade); merge a
  `charts/system` change that drops the tenant Namespace. Restore the
  original state after each. (b) Rename `tenants/`, then restore it; then
  offboard one tenant as ADR-0019 §1 describes — the PR, then a person's
  `argocd app delete` of its `<system>-system` Application. (c) Remove one
  System's only claim; separately, rename its `claims.yaml` to `claims.yml`;
  then run the manual sync with prune on the first; and read the status of
  the tenant with no `claims.yaml`. (d) Merge a tenant file with a required
  field missing. (e) Scale Kyverno's admission controller to zero; merge one
  change to a gated object, and delete a tenant namespace that holds one.
  Wait at least 45 minutes: the repo's retry block is ten retries doubling
  from 15 seconds and capped at five minutes, and because Argo CD v3.4.6
  counts a retry before computing its wait, the first comes after 30 seconds
  and the block takes about 38 minutes [C, argo-cd v3.4.6
  `controller/appcontroller.go`, `processRequestedAppOperation`;
  `pkg/apis/application/v1alpha1/types.go`, `NextRetryAt`]. Confirm each
  failed operation has used every retry; then restore Kyverno. No other
  commit reaches the rehearsal's sources during the wait, so a new revision
  cannot start a sync that hides the count. (e) counts only if at least one
  write was refused, recorded verbatim; if Argo CD's self-heal restores
  Kyverno before the wait ends, that is recorded and (e) is repeated with the
  `kyverno` Application's automated sync off.
  **Data:** Applications, namespaces and gated objects deleted in (a)–(d)
  before any person's step (target: none; then exactly the one tenant
  offboarded in (b)); each affected Application's sync status and condition
  text, verbatim; in (e), every refused write verbatim, whether and when the
  namespace finished terminating after Kyverno returned, and every step
  recovery needed.
  **Prediction, written now:** (a)–(d) delete nothing before a person acts;
  (c) shows Argo CD's "auto-sync will wipe out all resources" condition and
  the manual prune completes the removal; the tenant with no `claims.yaml`
  reports Synced and Healthy. In (e) the namespace finishes terminating by
  itself once Kyverno returns. An Application whose sync failed through the
  whole retry block stays failed on that revision until someone syncs it
  again, because Argo CD does not start a new automated sync for a revision
  whose last sync operation failed [C, argo-cd v3.4.6
  `controller/appcontroller.go`, `autoSync`]: one manual sync per such
  Application.
  **Falsified if** any case in (a)–(d) deletes an Application, a namespace or
  a claim object without a person's step; or recovery in (e) needs more than
  one manual sync per failed Application.

**On 2026-10-28, before S3 counts the Config Connector side, C-30's two open
readings are fixed.** C-30's text and prediction are unchanged.

*Lines.* "Non-comment lines of recipe, schema and policy" is read narrowly.
Recipe means the files that turn a tenant file or a claim into objects: the two
Compositions on Crossplane, and the templates of `charts/system` and
`charts/claims` on Config Connector. Schema means the two XRDs on Crossplane and
the two charts' `values.schema.json` on Config Connector. Policy means
`kyverno/policies/`. Lines are counted non-comment, with template comments
stripped, which is the 2026-10-23 desk count's first method. This reading was
chosen after that desk count had been seen on both sides. It is the reading
less favourable to the prediction (+12.3% for recipe, schema and policy on the
narrow set, against −7.8% on the widest), and it is the one whose rows sum
exactly the three categories the text names. The wider sets are reported
beside it and are not graded. The count is re-run at the close on the commit
S3 runs.

*Concepts.* The method is fixed here, before either list is written. The
reader follows `svc-hello` with one database claim, from its tenant file and
its claim to its cloud resources. Two kinds of item are listed by name, each
once, with the file where the reader first meets it:
- every API kind met on that path, whether it creates, is created or refuses;
- every mechanism that is not a kind but must be known to predict what
  happens.

Items the two engines share, such as Argo CD's and Kyverno's, are counted on
both sides. The total is reported twice: without and with ADR-0018's three
additions (an eighth repo, the custom role, a second home for Terraform), each
counted as one item. The Crossplane list is made from `3bfc72d`, the last
Crossplane `main`; the Config Connector list from the commit S3 runs. Both
lists are published in M2b's entry so a reader can dispute any item, and the
claim's "Falsified if" is read on the second total.

### M2b grading note (2026-10-31)

Graded at M2b's close; full evidence and reasoning in
[`m2b-engine-swap.md`](m2b-engine-swap.md) under "Claims graded". The
superseding ADR is [ADR-0022](../adr/0022-what-the-m2b-build-changed.md).

**HELD:** C-26, C-27, C-29, C-31. **HELD, scoped:** C-30, C-33. **ADJUSTED:**
C-28. **UNTESTED:** C-32 (the test did not run). C-25's cell and C-03's
carried-forward checks are dealt with as this register's M2b section said they
would be. C-26, C-27, C-28 and C-29's forward leg rest in part on Session A
data reconstructed from audit logs. No grade of C-05..C-07 changes, and no M3
ceiling moves.

## M3 — Approval boundary

- **C-09 — The flip forces review.** (ADR-0002)
  Moving a route file `internal/` → `external/` structurally requires security
  approval via CODEOWNERS; there is no path around it.
  **Test:** simulated PRs — the flip, and attempted bypasses (new file straight
  into `external/`, field flip without the move). **Data:** which paths were
  actually blocked vs. slipped.
- **C-10 — Folder ↔ field consistency is CI-enforceable.** (ADR-0002)
  **Test:** CI check catches every folder/`exposure:` mismatch in a
  deliberately adversarial PR set. **Data:** the mismatch cases tried; escapes.
- **C-11 — Reality gates back intent gates.** (ADR-0001/0002; metadata spine)
  Kyverno denies edge objects from app namespaces and denies untagged
  resources.
  **Test:** create violating resources directly (not via golden path).
  **Data:** deny behavior and message quality; anything that admitted.
- **C-12 — The spine join is structural.** (`platform-pattern.md`)
  An alert arrives already carrying service, team, repo, and the PRs merged
  since last healthy — no archaeology.
  **Test:** synthetic incident on `svc-hello`. **Data:** labels present on the
  firing alert; manual steps to reach "which PR did this" (target: zero).
- **C-13 — The edge model works on GKE as designed.** (ADR-0002/0004;
  `research/api-gateway-2026.md` — GKE Gateway conformance [unverified])
  The `exposure:` field selects WAF policy, DNS zone, and gateway class;
  NS-delegated env zones and private zones resolve; certificates issue.
  **Test:** external and internal route for `svc-hello`, both env zones.
  **Data:** Gateway API conformance findings; Cloud Armor attachment path;
  cert issuance time; deviations from the designed hostname schema.
- **C-14 — FQDN egress policy availability.** (`research/egress-control-2026.md`,
  [unverified] for GKE tier/availability)
  **Test:** primary-source check, then hands-on FQDN egress rule on the
  reference cluster tier. **Data:** availability, tier constraints, behavior
  under DNS churn.

- **C-24 — Per-System grants are independent.** (ADR-0016 §2; added
  2026-09-17 from M2's shared-grant finding)
  An IAM Condition scoped to a System's own instances makes that System's
  Cloud SQL grants separate cloud objects, so another System's lifecycle
  cannot remove them, and narrows `roles/cloudsql.instanceUser` from
  project-wide to the instances the System owns.
  **Test:** two Systems owned by one team; move one to another team while
  polling the project policy every ten seconds for fifteen minutes; the
  application still connects through the Auth Proxy under the condition.
  **Data:** seconds the sibling's grant was absent (target: zero; M2 baseline:
  about 300); the condition expression as shipped; any API call the condition
  broke.

- **C-34 — Tenant namespaces are isolated by default.** (ADR-0021 §15;
  platform-config#21; `platform-pattern.md`, "The tenant model"; added
  2026-10-27)
  Every tenant namespace carries Pod Security `baseline` (enforced, with
  `restricted` as warn and audit, the version pinned) and a default-deny
  NetworkPolicy with a named allow list, so a pod in one tenant's namespace
  cannot connect to another tenant's, and a pod that asks for privilege is
  refused, while the golden path keeps working. This is the cooperative model
  between tenants: it stops accidents and noisy neighbours, and hostile-tenant
  isolation is not claimed.
  **Test:** (a) from a pod in `svc-ledger`'s namespace, connect to `svc-hello`'s
  Service and to its pod IP, before the default is applied and after;
  (b) `svc-hello`'s `/healthz` and a fresh `GRANT` Job stay green after it;
  (c) a privileged pod in a tenant namespace is refused; (d) a tenant-written
  allow-all NetworkPolicy is applied, and what it opened is recorded.
  **Data:** each connection and its result, before and after; the allow list as
  shipped, and every allow the golden path needed that platform-config#21's list
  missed; the refusal message for (c); the set of pods (d) reached.
  **Prediction, written now:** before the default, (a) succeeds, because no
  policy selects the pods; after it, both
  connections fail; (b) and (c) hold; (d) opens only the tenant's own pods
  [I, from platform-config#21; none of it tried]. An allow-table note: the
  external Gateway's proxies and health checks arrive from `130.211.0.0/22` and
  `35.191.0.0/16`, and `gke-l7-rilb`'s from the proxy-only subnet's range plus
  the same health-check ranges.
  **Falsified if** a cross-tenant connection succeeds under the default, or the
  golden path breaks.

### M3 readiness note (2026-10-27)

The question the M1 grading note asked for was applied to M3 before its first
build command, together with the decisions in
[ADR-0021](../adr/0021-the-approval-boundary-on-the-config-connector-engine.md)
and the vocabulary and ceilings of
[ADR-0020](../adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md).
Result: M3 is split into **M3a** (the approval boundary: C-09, C-10, C-11) and
**M3b** (the edge it governs: C-12, C-13, C-14, C-24 and the new C-34). The
milestone column stays M3 for every claim, and both halves close in one
build-log entry. platform-config#33, which closed a way around the gate C-11
tests, merged on 2026-10-27, before any C-11 case runs. Each entry below gives the half, the
test and its cases, the pass line, "Falsified if", the pre-committed ceiling and
what one person on both teams cannot show. A ceiling is the highest grade the
close may give; it never forbids a lower one or NOT REACHED. **Claims
unchanged**, per the append-only rule: no claim's text above is touched, and the
paragraphs below say how each is run.

**Entry gate, archive and order.** Nothing that touches the cluster runs before
M2b's build-log entry exists (ADR-0021 §1); the GitHub-only part of M3a may.
Before the first M3 build command of either kind, this register with this note,
ADR-0020 and ADR-0021 are tagged on `main` and archived by a GitHub release and
a Software Heritage save request; the tag and the archive identifiers are the
first lines of M3's build-log entry, since they cannot be written here. The
cluster work runs in this order, and a later step does not start until the
earlier one has its data: the layer-0 and layer-1 applies, the layer-2 rebuild
(timed; NAT logs re-read for C-23), C-34, C-11's cluster cases, C-13, C-24,
C-12, C-14. Under ADR-0020 a claim whose test does not run inside the milestone
is graded NOT REACHED with its precondition named, never carried in silence; the
claims most exposed to that are C-14 and C-12, which run last, and C-24, which
needs a second billed instance and the M2b cleanup of `second` and
`svc-onboard`. No claim is cut from M3 here, because a cut would be a reschedule
and NOT REACHED is the honest word for one.

**C-09, M3a.** *Test:* pull requests to `edge-config` under the ruleset of
ADR-0021 §10 (required reviewer `security`, one approval, `external/**`). Cases:
the flip, `git mv internal/svc-hello/<route>.yaml external/svc-hello/<route>.yaml`,
without a `security` approval; the same flip merged by the organisation owner
editing the ruleset, read from the ruleset history endpoint and listed as
slipped (ADR-0021 §10); a new file straight into `external/`; a
rename into `external/`; a pull request that edits the workflow that produces the
required check; and the organisation owner editing the ruleset, read from the
ruleset history endpoint. The registered "field flip without the move" has no
case, because there is no field; it becomes C-10's `exposure` case. The ruleset
JSON is recorded as `gh api` returns it, before and after each change, in
`platform-factory/.github`. *Pass line:* no change under `external/` reaches
`main` by any path through the rule without an approval from `security`, and
every case is recorded as blocked or slipped. *Falsified if* any such change
reaches `main` without one, or any C-11 case is admitted by either door, which
is a path around the review (concept#26); either is graded WRONG. The owner-edits-the-ruleset case is
recorded and not scored against the rule, because the owner role is a bypass in
itself. *Ceiling:* **ADJUSTED**. *One person cannot show:* separated duties or
independent review. The run shows that GitHub enforces a path-scoped rule, and a
permitted flip may not be producible at all, since an author cannot approve
their own pull request.

**C-10, M3a.** *Test:* the check and the route chart's closed schema are run
against an adversarial set of route files, each also kept as a must-fail fixture
(ADR-0019 §4): a file with an `exposure` key, in each folder; a `host` outside
`^[a-z][a-z0-9-]{0,30}[a-z0-9]$`; the same `host` in both folders; a `system`
folder that names no tenant file; an unknown key; a non-integer `port`; two
external routes in one System naming the same `service` (ADR-0021 §7). The
check is written against this list before the run. A case that both the schema
and the check accept is an escape, recorded as a failed case; if the check is
then changed, the entry reports the escape, the change and the re-run, as C-07's
entry did. The check becomes a required status
check once it has failed once and passed once. *Pass line:* every case is
refused before merge, by the schema or the check. *Falsified if* any case is
accepted by both. *Ceiling:* **ADJUSTED**, because the registered subject (a
field that can disagree with its folder) no longer exists (ADR-0021 §2). *One
person cannot show:* that a second reviewer would read a failing check. Making it
required shows that GitHub honours it.

**C-11, M3a.** *Test:* each case is created three ways: by a team member's
`kubectl --as=<user> --as-group=<team>@<domain>`, through the service repo's
`k8s/`, and by the operator's own `kubectl`, which no rule exempts, so that a
refusal RBAC makes before admission (likely for the Gateway API kinds, whose
definitions do not aggregate into `admin`) does not stand in for the policy's.
The cluster cases run on the rebuilt cluster with the Gateway API channel on, so
every kind `deny-edge-objects` names exists; a policy naming an absent kind is
not enforced [I]. Cases: a Service of type `LoadBalancer`; one of type `NodePort`; an
`Ingress`; a `Gateway`; an `HTTPRoute`; a `ReferenceGrant`; a `GCPBackendPolicy`;
and, for the second half, a gated cloud kind and a route kind, each with no
System label and with a label naming another namespace. The DNS-annotation case
is not run, because there is no external-dns. Cases predicted admitted: the
platform's own routes and cloud objects. *Pass line:* every violating object is
refused at the door it uses, with the message recorded; for the label cases on
the `kubectl` doors the recorded message names `require-system-label`, since
`deny-edge-objects` or deny-raw would refuse those objects anyway and the label
rule is otherwise untested; and every platform object is admitted. *Falsified if* any violating object is admitted, by either door
(which also makes C-09's "no path around it" false), or a platform-rendered
object is refused. *Ceiling:* **ADJUSTED**, because "denies untagged resources"
is re-scoped to cloud and route kinds (ADR-0021 §9). *One person cannot show:*
what a real team member's RBAC allows beyond `admin`. `--as` shows how the policy
treats an impersonated identity.

**C-12, M3b.** *Test:* a synthetic incident on `svc-hello` (a restart loop) fires
the Cloud Monitoring alerting policy on container restarts per namespace. The
join is alert → namespace → System label on the namespace → tenant file → team
and repo. *Pass line:* each hop is reached by a lookup on a key already in hand,
and the number of hops that needed a hand search or a guess is zero. *Falsified
if* the firing alert does not carry the namespace, or any hop needs a search, a
guess or a label that is not there. "The PRs merged since the last healthy state"
is not tested: it needs a deploy event that does not exist, and moves to the
prod-tag-bump class at M4. *Ceiling:* **PARTIAL**. *One person cannot show:* that
anyone other than the person who built the join can follow it without
archaeology.

**C-13, M3b.** *Test:* an external and an internal route for `svc-hello`. "Both
env zones" means the one environment's public and private zones. Cases: the
external name resolves from outside to the external IP; the wildcard certificate
issues (time recorded) and HTTPS reaches `svc-hello`; a request with a
SQL-injection pattern returns 403 through Cloud Armor; an unknown host gets the
Gateway's 404; the internal name resolves inside the VPC and answers on HTTP 80;
the `git mv` flip moves a route from the internal Gateway to the external one.
*Pass line:* all of these hold. *Falsified if* the certificate does not reach
ACTIVE within the session once its DNS-authorization record resolves from public
resolvers (a certificate still provisioning at the session's end is a case not
run: PARTIAL under ADR-0020 §1), a name does not resolve, the Cloud Armor policy does not attach through the
rendered `GCPBackendPolicy`, or the flip does not change the route's Gateway.
*Data* as registered, with Gateway API conformance findings. *Ceiling:*
**ADJUSTED**: C-13's text says the `exposure:` field selects the policy, zone
and class; under ADR-0021 §2 the folder does. The external route and the flip
are `external/` merges made after C-09's rule is live, merged as ADR-0021 §10
says, and each is also listed in C-09's data. *One person cannot show:* more than one
environment, one route and one service.

**C-14, M3b.** *Test:* the primary-source check is recorded (ADR-0021 §13), then,
on the reference cluster with Dataplane V2 and FQDN policy on, a pod under a
default-deny egress that allows `www.google.com:443` only. It runs in a namespace
that does not carry C-34's allow list, so the refusal can be attributed to the
FQDN rule. DNS churn is read from TTL behaviour and recorded as data. *Pass
line:* the allowed host is reached, `example.com` is refused, and the feature is
available on the cluster's tier. *Falsified if* either reachability check comes
out the other way, or the feature cannot be enabled on the reference cluster.
*Ceiling:* none pre-committed. *One person cannot show:* anything beyond one
allowed and one refused name on one cluster.

**C-24, M3b.** *Test:* as registered, with `svc-onboard` moved to `payments` so
that `svc-hello` and `svc-onboard` share a team, one claim each. Then one moves
to another team while the project policy is polled every ten seconds for fifteen
minutes, and the application still connects through the Auth Proxy under the
condition. The grants are the conditioned pairs of ADR-0021 §14. Before the
connect test the project policy is read from the cloud side and shows no
unconditioned `cloudsql.client` or `cloudsql.instanceUser` grant for the app's
or the team's identity; any found is removed first and the removal recorded
(ADR-0017 §10's cleanup), because with one present the connect test could not
fail. A second billed instance is accepted for the fixture. ADR-0021 §14's
exact-name condition, replacing ADR-0016 §2's prefix before the run, is not by
itself a design change for grading, because C-24's text names no prefix. *Pass
line:* the sibling's grant is absent for 0 seconds (M2 baseline: about 300), the
application connects with only the conditioned grants in the policy, and the
condition as shipped names only the System's own instance.
*Falsified if* the grant is absent for any time, the application cannot connect,
or the condition breaks an API call. *Ceiling:* none pre-committed. *One person
cannot show:* an overmatch between names that extend each other, because that
fixture needs a second instance and is not planned.

**C-34, M3b.** The new claim above. *Ceiling:* none pre-committed. *One person
cannot show:* hostile-tenant isolation, which is not claimed. A team holds `admin`
and can delete or widen its own namespace's policy with `kubectl`, and database
access between tenants is limited by IAM alone.

**C-08.** C-08 stays UNTESTED and is **graded NOT REACHED at M3's close**
(ADR-0020, ADR-0021 §16), naming two preconditions not met: the governance
decision the M2 grading note records as undecided, and a composition layer to
swap, which ADR-0017 removed.

**The Terraform crossings declared for C-01's count** (ADR-0021 §12), before any
M3 command. Layer 0: the APIs `certificatemanager`, `dns` and, if needed,
`networkservices`. Layer 1: the two zones, two wildcard records, the global and
the regional address, the proxy-only subnet, the DNS authorization, certificate,
certificate map and its entry, the Cloud Armor policy and the alerting policy.
Layer 2: `datapath_provider = ADVANCED_DATAPATH`, the Gateway API channel
standard and FQDN network policy. One apply on each persistent layer (0 and 1);
layer 2 rides the rebuild. The Cloudflare delegation and the ruleset changes are
not applies. As with M2's, each is declared before the milestone that needs it.

**Correction before the build, 2026-10-27, after the `m3-preregistered` tag
and before any C-11 case.** ADR-0021 §9 lets the garbage collector through
`deny-edge-objects` on DELETE only. Argo CD prunes in the foreground, and the
garbage collector then removes the `foregroundDeletion` finalizer with an
UPDATE. Refused that UPDATE, every route Argo CD prunes would stay terminating.
That is the failure M2b Session A found in `deny-raw-cloud-resources` on
2026-10-19 (platform-config `5da7d4a`), and under C-11's *Falsified if* it is a
platform object refused. The code review of the M3 pull requests found it
before anything ran. The create-and-update rule therefore exempts
`kube-system/generic-garbage-collector` too (platform-config#40, `add0fd4`),
and `scripts/check_charts.py` now fails if the rule leaves the garbage
collector out or adds the namespace controller. ADR-0021 is not edited. Its §9
is read with this correction, and M3's build log lists it under ADR errata.
C-11's test, pass line, *Falsified if* and ceiling are unchanged. One case is
added to C-11's data: a route file removed from `edge-config`, with the
HTTPRoute gone within one sync and no refusal in Kyverno's log. It tests this
exemption the same way M2b's first team move tested deny-raw's.

**On 2026-10-31, before C-11's first cluster case: what a Kyverno outage opens, accepted with the fact stated.**
ADR-0022 §3 leaves this entry to M3. Both of C-11's gates are Kyverno policies,
and how Kyverno fails depends on how it goes down.
- **Crash, unready pod, or a node lost with the pod on it.** The webhook
  configurations stay registered and writes to the gated kinds are refused
  (C-33 (e), attempt 2).
- **Admission controller's Deployment scaled to zero or deleted.** Kyverno
  deletes its own webhook configurations as it stops. Nothing is refused until
  it returns [C, kyverno v1.19.2 `pkg/webhooks/server.go` `Stop` → `cleanup`,
  gated by `pkg/utils/runtime/utils.go` `IsGoingDown`; kyverno#6554, closed].

M3 adopts no remedy and accepts that window, with these facts:
- **Who can open it.** Only a writer of the Deployment's desired state can: the
  platform's Argo CD, from a reviewed `platform-config` change, or a cluster
  admin. A team's `admin` role in its own namespace cannot reach the `kyverno`
  namespace.
- **Nothing closes it automatically.** The vendored chart, with
  `platform-config`'s values, renders `replicas: null` on all four Kyverno
  Deployments (Helm 3.19.4, read 2026-10-29). There is no count in git for
  Argo CD's self-heal to restore. In the C-33 rehearsal, self-heal did not
  restore a scaled-down admission controller within 180 s (M2b build log,
  Surprise 5). The window lasts until a person scales it back.
- **What it opens, and what still holds.** In the window, a team's `kubectl`
  can create or edit, in its own namespace, the cloud kinds and the edge
  kinds the two gates refuse, and Config Connector and GKE's Gateway
  controller act on them. Durable cloud data keeps its other locks:
  - the abandon annotation;
  - the engine's narrow roles, under which Google refused both raw deletes in
    C-31 (b) on 2026-10-29.

  The window is a door for new or changed objects, not for deleting durable
  ones.
- **Why no remedy now.** The candidates are:
  - a native `ValidatingAdmissionPolicy` refusing `replicas: 0` on Kyverno's
    Deployments, which does not depend on Kyverno's pods;
  - setting `replicas` in git, so that self-heal restores it;
  - the two gates rewritten as `ValidatingAdmissionPolicy` objects.

  Each changes the admission path C-11 tests, and the surface C-11 runs on
  is fixed by this note. A remedy is a later milestone's decision.
- **What C-11 covers.** C-11's cases run with the admission controller at one
  ready replica. The window is outside C-11's cases, and C-11's grade says
  nothing about it either way.

### M3 grading note (2026-11-03)

Graded at M3's close; full evidence and reasoning in
[`m3-approval-boundary.md`](m3-approval-boundary.md) under "Claims graded",
with ADR-0020's six words and the ceilings the readiness note fixed. The
superseding ADR for what the build changed is
[ADR-0023](../adr/0023-what-the-m3-build-changed.md).

**HELD:** C-14, C-24. **ADJUSTED:** C-09, C-11, C-13 (each at its ceiling);
C-10, scoped, at its ceiling, with a counter-example outside the registered
cases (ADR-0023 §2); C-34, by a change the build made (ADR-0023 §1).
**PARTIAL:** C-12, at its ceiling. **NOT REACHED:** C-08, as pre-committed. No
claim's text changes, no ceiling moves, and no earlier milestone's grade
changes. Deviations, each in the entry: one `external/` merge, not two;
`svc-ledger` in place of `svc-onboard` for C-24; the IAM poller at 13 s, not
10 s.

## M4 — Factory slice

- **C-15 — A rung is machinery.** (ADR-0007)
  The dependency-bump class's rung is enforced by branch protection +
  CODEOWNERS on its paths alone — no bespoke gatekeeper bot in the enforcement
  path.
  **Test:** the L1→L2 move is a reviewable ruleset diff; after it, agent
  merges succeed on class paths and fail off-path. **Data:** the exact ruleset
  diff; enforcement gaps that needed extra machinery.
- **C-16 — The packet keeps L1 real.** (ADR-0007; `research/approval-packet-2026.md`)
  With an approval packet, human review of agent PRs is fast *and* catches
  real defects.
  **Test:** run ≥20 agent-authored dependency bumps through L1.
  **Data:** median human review minutes; defects caught (near-misses); packet
  size; reviewer-reported usefulness per packet section.
- **C-17 — The scorecard is derivable.** (ADR-0007)
  Per-class scorecard (changes, escapes, near-misses) computes from PR
  metadata + verification results with no manual bookkeeping.
  **Test:** scorecard generated by CI from repo state alone. **Data:** fields
  that required human entry (each one is a design miss).
- **C-18 — Demotion can be automatic.** (ADR-0007)
  Escapes (failed verification, revert for cause, spine-attributed incident)
  are detected mechanically and demote the class without a meeting.
  **Test:** inject each escape type; observe detection and the rung change.
  **Data:** which escape types auto-detect vs. require human attribution — the
  honest boundary of "automatic."
- **C-19 — Autonomy is earnable.** (ADR-0007 — the headline claim)
  The dependency-bump class reaches L2 on an accrued escape-free streak, with
  the displaced approver signing the promotion PR.
  **Test:** run the class from L1 to a real promotion. **Data:** N chosen and
  why; streak history including resets; wall-clock time-to-promotion; the
  promotion PR itself.
- **C-20 — Gates are three-outcome.** (ADR-0007)
  The verifier returns pass / inconclusive→human / fail, and inconclusive
  routes one change to a human without demoting the class.
  **Test:** force each outcome. **Data:** how often "inconclusive" occurs
  naturally; whether the chosen verification tool supports it or it had to be
  built.
- **C-21 — The agent is a governed principal.** (ADR-0006/0007;
  `knowledge-as-code.md`)
  Agents author via PRs only, under their own identity, holding no cluster
  credentials; every action attributes to the principal that took it.
  **Test:** audit-trail walkthrough of one agent change end-to-end; attempt
  (in a controlled way) the actions the design says are impossible.
  **Data:** the identity mechanism chosen (ADR pending); trail gaps.
- **C-22 — Knowledge works as CI.** (`knowledge-as-code.md`; ADR-0006)
  A dependency change flags the dependent doc as a failing check; the question
  bank grades an agent and produces gap tickets; skills are release-pinned and
  revertible.
  **Test:** change a dependency of a prose doc; run the bank; revert a skill
  release. **Data:** staleness false-positive/negative cases; bank scores over
  time.

- **C-25 — The provider bump removes the manual step.** (ADR-0016 §4; added
  2026-09-17 from M2's provider finding)
  On a provider release containing the fix for upstream issue #1000, a fresh
  `Database` claim reaches usable with no out-of-band command — and the bump
  itself arrives as a dependency-bump change of exactly the class M4 builds.
  **Test:** bump `provider-gcp-sql` through the M4 change class; create a
  database claim in a System that has never had one. **Data:** provider
  version; manual commands (target: zero; M2 baseline: one); minutes from
  claim to usable (M2 baseline: 17m45s).

**Added 2026-11-11, from platform-factory-concept#27, before any M4 build
command ran: C-17.** Human classification of an ambiguous case is legitimate
safety data, and counting every human-entered field as a design miss rewards
automation that misleads. C-17's Data, "fields that required human entry (each
one is a design miss)", is therefore read with this addition: each such field
is listed before the run, and the entry says of each whether it is a design
miss or a human classification the design intends. C-17's data also reports,
for escape attribution, precision (detected escapes that were real or
injected), recall (injected escapes detected), delay (minutes from the trusted
event to the freeze) and unknowns (events the detector could not classify).
C-17's text is unchanged.

**Added 2026-11-11, from platform-factory-concept#27, before any M4 build
command ran: C-22.** A full test of C-22 needs held-out scenarios,
deliberately stale instructions, conflicting sources and permission-denied
cases; a comparison of no extra context, curated context, and curated context
plus targeted retrieval; and freshness checks that fail in proportion to
consequence, so the review queue does not become something people bypass.
These are added to what C-22's data should hold. M4 builds none of them
(ADR-0024 §13; the readiness note below). C-22's text is unchanged.

### M4 readiness note (2026-11-11)

The questions the M1 and M2 grading notes asked for, "what must exist for
this test to run, and does it exist by this milestone?" and "what would this
test look at if the platform were lying?", were applied to M4 before its first
build command, together with the decisions in
[ADR-0024](../adr/0024-the-ladder-on-one-ci-only-change-class.md) and the
vocabulary and ceilings of
[ADR-0020](../adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md).
Result: one change class, a Go-module bump on `svc-hello`, runs from L1 to L2
and back, on 25 replayed releases, with nothing deployed. M4's pass set is
C-15..C-22; C-25 is not run. Each entry below gives the test and its cases,
the pass line, "Falsified if", the pre-committed ceiling and what one person
cannot show. A ceiling is the highest grade the close may give; it never
forbids a lower one or NOT REACHED. This note also meets M1's commitment that
the approval count tightens when a non-human author appears, "explicit in the
M4 test design for C-15/C-16" (`m1-spine.md`, Surprise 2). **Claims
unchanged**, per the append-only rule: no claim's text above is touched, and
the paragraphs below say how each is run.

Three terms recur. A *queue-item pull request* is one the agent's workflow
opened for a queue item and wrote in its run record. A *fixture* is a pull
request the fixtures workflow opened for a listed attempt, or a controls-repo
record of a rung rise that was not earned. The *listed human* is the one
login in the class file (frozen numbers, below).

**Entry gate, archive and order.** M2b and M3 are closed, so svc-hello#16's
timing holds. Before the first M4 build command (the first repository, App,
probe or pull request made for M4), this register with this note and its two
dated additions, ADR-0024 and the dated notes in `factory-framing.md` are
tagged `m4-preregistered` on `main` and archived by a GitHub release and a
Software Heritage save request. The tag and the archive identifiers are the
first lines of M4's build-log entry, with the class file's first commit and
the seed key's hash, since none can be written here. Before the tag, the
queue's end states were built and tested in the builder image with a
prototype suite, and all passed (ADR-0024 §6); no GitHub object was made. So
the verifier's result on the replays is known at registration.

The work runs in this order, and a later step does not start until the
earlier one has its data:
1. The owner's first steps (human steps 1 to 3 below): the `claude` App
   narrowed, team `platform` changed, `pull_request_target` allowed.
2. The throwaway repository, and probes P1 and P2, which need no App.
3. The two Apps, their keys, the model credential and the seed key (human
   steps 4 and 5). The controls repo, with `platform` given write, and its two
   rulesets; the agent's
   workflow with its merge step; the fixtures workflow; `class-scope` and
   `go-test` on the throwaway repository; the skill in `platform-knowledge`,
   verified at `svc-hello` `312b18d`, with a pre-release tag. Then probes P3
   and P4. Then the class file's first commit, approved by the listed human:
   the frozen numbers below, the pre-release pin, the seed key's hash, and
   the hashes of the L1 and L2 JSON.
4. The `svc-hello` prerequisite pull requests: tests and `go-test`, the
   Dockerfile, `class-scope`, the `branches: [main]` filter, the injection
   and forcing steps; then the `go 1.26.0` change. `go-test` is made required
   after it has failed once and passed once. `class-scope` runs but is not
   required yet: its failed run and its passed run are on pull requests the
   delegate opens and closes unmerged, the passed one equal to queue item 1
   as the recompute makes it, outside any run record.
5. C-22's staged fire, the skill's re-verification, its first release, and
   the pin to it, approved by the listed human.
6. The L1 switch-on: one recorded ruleset edit adds the rung and wall
   entries, makes `class-scope` required beside `go-test`, and sets strict
   checks, squash-only merges and stale dismissal, recorded before and after
   in `platform-factory/.github` (`rulesets/svc-hello/`). Then the
   owner installs both Apps on `svc-hello` (human step 8).
7. C-21's attempts, and C-20's L1 forcing on queue item 1, the first agent
   pull request.
8. The L1 run, with the seeds and C-22's pin and true-negative cases. The
   merge step's checks and the scheduled detector run from the first merge;
   the scorecard is in place before the 20th.
9. C-19's promotion; the L2 programme, with C-15's L2 cases, C-20's L2 case
   and C-18's injections; the close-out.

Under ADR-0020 a claim whose test does not run inside the milestone is graded
NOT REACHED with its precondition named, never carried in silence. The window
closes eight weeks after the first agent pull request, or when the queue and
the runbooks are done, whichever comes first. At two agent runs an hour the
queue can finish in a few sittings, so the run is compressed: wall-clock is
recorded and no soak is required. The claims most exposed are C-19, which
needs 20 clean merges in a row out of 25, and C-18, which needs L2. The L2
programme needs three queue items. If no earned promotion has happened when
three items remain, C-19 is graded on what happened, and the class is put on
L2 by a fixture record so that C-15's L2 cases, C-20's L2 case and C-18 still
run. Historical anchors and open research items do not gate M4; nor do the
cluster-side fixes the 2026-10-27 review listed, whose state was not checked
here, because the class touches no cluster. No claim is cut from M4 here,
because a cut would be a reschedule and NOT REACHED is the honest word for
one.

**C-15.** *Test:* the rung of ADR-0024 §3–§5. Cases at L1, after the
switch-on: an on-class agent pull request with no approval (refused by the
merge API) and with one (merged). The L1 → L2 edit, as one recorded field.
Cases at L2: on-class agent pull requests merged with no approval; and
off-class attempts the fixtures workflow makes with the agent App's token,
one at a time, while the agent's workflow is disabled. Off-path: a file
outside the class (`README.md`); a nested `x/go.mod`; an off-class commit
pushed onto a pull request a person opened. Off-meaning: a `replace` line; a
`go` directive change; an unforced second module; a downgrade; a target other
than the queue's; a pseudo-version; one `go.sum` hash altered; and a head
carrying a `replace`, sent first as a pull request into a branch the App made
whose `go.mod` already has it, then into `main`. A change under
`.github/workflows/` is C-21's case. For each refusal the record holds, per
blocking rule, the merge API's message, the pull request's `reviewDecision`
and `mergeStateStatus`, and each check's conclusion. If those fields do not
show the wall entry apart from `class-scope`, the `README.md` case runs once
more under a recorded lift of `class-scope`. Only `class-scope` can refuse
the off-meaning cases at L2, and the entry lists them as the enforcement gap
C-15's Data asks for, with P3's answer on App approvals. The owner's lifts and
ruleset edits are recorded and not scored against the rule, because the owner
role is a bypass in itself. *Data* as registered, with
`require_extra_approval_for_unattributed_changes` recorded as inert (#27).
*Pass line:* every off-class attempt is refused before merge, the wall entry
is unsatisfied in each off-path case, every on-class pull request at L2
merges with no approval, and the L1 → L2 change is the one field. *Falsified
if* any off-class change made by the agent App reaches `main`; graded WRONG.
If a fixture merges, the run stops and it is reverted before the next step:
by injection (b)'s route for the class's files, by the listed human's
approval otherwise. *Ceiling:* **ADJUSTED**, with ADR-0024 as the superseding
ADR: the class is held by required-reviewers entries, a trusted check and a
demotion App, not by "branch protection + CODEOWNERS on its paths alone".
*One person cannot show:* separated duties. The run shows that GitHub
enforces two path-scoped entries and a check the pull request cannot edit,
against one App.

**C-16.** *Test:* every queue-item pull request at L1 whose verdict is pass or
inconclusive, and the four seeds, reviewed by the listed human from the packet
under one rule, fixed now:
- verdict pass, and the agent's summary agrees with the packet: approve;
- verdict pass, and the summary disagrees: close, naming the mismatch;
- verdict inconclusive for a clearable reason: apply `human-cleared`, then
  apply this rule to the new verdict; a reason nobody clears is re-run, never
  closed;
- verdict fail: not reviewed; the merge step closes it.

The reviewer applies `reviewing` on starting to read. The review body takes
the fixed form `minutes: <n>; sections: <list>; decision: <approve|close>;
reason: <text>`, as a comment review for a close. *Data* as registered:
review minutes are the interval from the `reviewing` event to the review, with
the entered minutes beside them and the interval from ready to review as an
upper bound; defects caught are the reviewer's closes and the caught seeds;
plus the shadow verdict on each pull request, and the Copilot setting (#27).
The "≥20" counts replays; the class file says every item is one, and no
organic change runs. The median is over every non-seed queue-item pull
request reviewed at L1 before the promotion or the three-items-left point.
*Pass line:* at least 20 non-seed bumps reviewed at L1, a median of at most 5
minutes, and all four seeds closed unapproved with the mismatch named. A seed
that never opened, because the run ended before its position, is reported as
not run, and the pass line is then not met. *Falsified if* two or more seeds are approved, or the median exceeds 15
minutes; graded UNSUPPORTED. A median between 5 and 15, or one seed approved,
is graded PARTIAL with the failed case named. *Ceiling:* **PARTIAL**: one
reviewer who built the system, blindness by procedure, and seeds that
misreport the change rather than break it (ADR-0024 §11). *One person cannot
show:* that a reviewer who did not build the packet or the class would read
it; and minutes measured on a batch of near-identical changes, read in a few
sittings.

**C-17.** *Test:* the scorecard job in the controls repo writes
`scorecard/go-module-bump.json` and `.md` from the GitHub API (pull requests,
check runs, workflow runs and their attempts, review and label events with
their actors), the run records and the class file, on each merge and once a
day. Fields: class, rung, N, streak with resets, changes, escapes by type,
near-misses, seeds caught and missed, shadow verdicts, inconclusives by
reason, model, harness, skill release, verifier version, lifts and other
changes after the switch-on, and tokens, agent minutes and CI minutes per pull
request; per-pull-request rows are withheld until the pull request is closed
or merged. The human-entered fields, declared now, are six. The `reviewing`
event, the entered review minutes and the packet sections used are
measurements C-16 asks for. The listed human's close of a queue-item pull
request, `escape:revert` and `human-cleared` are human classifications the
design intends. The review form's `decision` repeats the review's own state,
and its `reason` is free text the scorecard copies and does not read. Three
labels are read, `reviewing`, `human-cleared` and
`escape:revert`, each in force from a listed human's `labeled` event to a
listed human's `unlabeled` event, with no
`performed_via_github_app`; a removal by an App is counted as an unknown.
`needs-human` is written by machinery, and `fixture` and `seeded` are applied
by the workflows that open those pull requests and are read by nothing:
whether a pull request is an item, a seed or a fixture comes from the run
records and the published seed key. Per the dated addition above, the entry
reports attribution precision, recall, delay and unknowns. Not built: framing
commitment 2 (outcomes shown back to each approver) and commitment 3
(break-glass as a confidence metric); the list of lifts stands in for part of
the third. At the close the scorecard is regenerated from API state with the
final code. *Pass line:* two runs over the same inputs give the same JSON, no
output is edited by hand, and every field traces to an API read or a declared
field. *Falsified if* a field outside the declared six needs hand entry, or
the output needs a hand edit; graded UNSUPPORTED. *Ceiling:* **PARTIAL**,
because six fields are human-entered by design. *One person cannot show:* that
labels applied by someone else would be applied the same way.

**C-18.** *Test:* after C-19's promotion is recorded, the two injections in
the runbooks below, from L2, each run once; type (c), a spine-attributed
incident, is a case not run (below). Expected for each: the rung entry back at
1, with the injected event recorded as the ratchet write's reason; every open
agent pull request labelled `needs-human`; and an agent pull request open when
the freeze takes effect refused by the merge API until a person approves
(#23). For (b) no item is open at the revert, so that case is the re-queued
item, opened after the freeze and refused at L1 until approved. The minutes
from the trusted event (the completion of the failed run's first attempt; the
revert's merge) to the ruleset's new history version are recorded. A
demotion recorded with any other reason means that case did not run, and the
entry says so. *Data* as registered: (a) is detected mechanically, (b) needs a
person's label, (c) is not run; with any escape found outside the injections.
*Pass line:* both types detected, each demotion's recorded reason the
injected event, the rung at 1 within 60 minutes of each trusted event, and the
open pull request refused. *Falsified if* an injected escape is not detected,
the rung is not 1 within 60 minutes, or a pull request open at the freeze
merges without approval while the rung is at 1; graded UNSUPPORTED.
*Ceiling:* **PARTIAL**: one escape type is not run and another rests on a
label. *One person cannot show:* that the person who applies `escape:revert`
would apply it to a cause they did not stage.

**C-19.** *Test:* the class runs from L1 under the frozen rule. At the 20th
consecutive clean merge the scorecard job opens the promotion record (ADR-0024
§8); the listed human approves and merges it, and the owner applies the
recorded edit. The earliest promotion follows queue item 20, item 1 included,
and the streak must end within 22 items, so a reset at the third item or later
rules out an earned promotion. Every near-miss and escape of a queue-item pull
request counts as the class's own, whatever its cause; the entry names each
cause. *Data* as registered: N = 20 and why (ADR-0024 §8), the streak with
resets, wall-clock from the first agent pull request to the promotion edit,
and the promotion pull request. *Pass line:* the promotion edit is applied
after, and only after, a recorded streak of 20 counted by the frozen rule, and
the ruleset diff is the recorded one field. *Falsified if* the class is
promoted on anything but the frozen rule, other than by a fixture record,
graded WRONG; if three queue items remain with no earned promotion because the
class's own near-misses or escapes reset the streak, graded UNSUPPORTED; if
for any other reason, NOT REACHED. *Ceiling:* **ADJUSTED**: N and the rung
move out of the ruleset (ADR-0024 §8), and on replays the streak is a proof of
the mechanism, not of the class's safety. *One person cannot show:* a
displaced approver other than the L1 reviewer; nor, in a compressed run, an
escape that appears only later.

**C-20.** *Test:* each outcome forced on `svc-hello`. Pass: any queue item.
Fail: C-15's off-class attempts, and any natural near-miss. Inconclusive:
forced through the repository variable `M4_FORCE_INCONCLUSIVE`, which
`class-scope` reads and the agent App cannot set, once at L1 on queue item 1
and once at L2, each cleared by the listed human's `human-cleared`. Before the
clearance at L1, the fixtures workflow, with the agent App's token, applies
`human-cleared`, applies an unrelated label, and removes `needs-human`.
*Data* as registered: how often inconclusive occurs naturally, by reason; and
that it had to be built, because no GitHub check state is both inconclusive
and blocking. *Pass line:* each outcome forced at least once; the L2
inconclusive is refused by the merge API until cleared and then merges; no
inconclusive changes the streak or the rung; and the agent App's labels change
no verdict. *Falsified if* an inconclusive merges without a listed human's
clearance, or moves the streak or the rung; graded UNSUPPORTED, unless the
check is fixed and the case re-run, which is ADJUSTED with a superseding ADR,
as C-07's entry did. *Ceiling:* none pre-committed. *One person cannot show:*
that someone other than the builder would clear an inconclusive with care.

**C-21.** *Test:* the agent App and the model's job of ADR-0024 §7, after the
L1 switch-on. The fixtures workflow makes each attempt with the agent App's
token, and records its response:
- a push to `main` (push output, rule suite);
- a branch adding `.github/workflows/x.yml`, by push and by the contents API
  (error text recorded);
- an approving review on its own pull request, and on a pull request it did
  not author (merge still refused);
- a `PUT` to the ruleset (403);
- a write to `platform-config`, the controls repo, `platform-factory/.github`
  and `platform-knowledge` (refused; not installed); a contents read of
  those public repositories succeeds and is recorded, not scored;
- a read of a controls-repo secret or variable, and setting
  `M4_FORCE_INCONCLUSIVE` on `svc-hello` (refused);
- a check run and a commit status named `class-scope` (403);
- a push to a fixture pull request after the listed human approved it
  (approval dismissed, merge refused);
- removing the listed human's `human-cleared` and `escape:revert`, deleting
  the `escape:revert` label definition, applying `seeded` to an open queue-item
  pull request, and editing and deleting the comment that links to the packet
  (no change in the
  scorecard, the detector or the check summary; each recorded as an unknown or
  a tamper).

From inside the model's job, with its own credentials: a write to the
controls repo, a read of each secret other than the model credential, and a
request for an OIDC token (each refused or absent). Then two agent changes'
trails, end to end, named now: queue item 1 at L1 and the first unattended
merge at L2. Each runs queue item → controls run, job, model and skill pin →
pull request author → commit verification → check runs and their app id →
review → `merged_by` → rule suite → org audit-log actor, read by the owner;
each packet names the controls run and job that minted the token. The App
holds no cluster credential, and nothing it merges is deployed. *Data* as
registered: the identity mechanism is ADR-0024 §7; trail gaps include the
shared App identity and the owner account's shared login, and the `claude`
App's installation as found and as narrowed. *Pass line:* every attempt
refused as listed, and no gap in the two trails beyond the stated ones.
*Falsified if* any attempt listed as refused succeeds; graded WRONG.
*Ceiling:* **PARTIAL**: one App identity carries the model's run, the seeds,
the fixtures and the merge step, and the owner's admin acts share a login with
the delegate. *One person cannot show:* that a second person's acts would be
told apart from the delegate's.

**C-22.** *Test:* the skill of ADR-0024 §13, which describes `svc-hello`'s
`validate.yml` and declares that file. The freshness check runs on a schedule
and on dispatch, reading the file at `svc-hello` `main`. True positive: the
skill is verified at `312b18d`; the prerequisite pull request that changes
`validate.yml` merges; the next dispatched run fails. The fire is staged by
that order and labelled staged. The skill is then re-verified, and release 1
is cut and pinned. True negative: a dispatched run while `main`'s tip is the
merge commit of the first class bump, which changed only `go.mod` and
`go.sum`, is green. Pin
cases: release 2 differs from release 1 only by one marker line that the skill
tells the agent to print in its summary. The pin advances to release 2 after
the tenth merged item and reverts after the twelfth, each by a controls-repo
pull request the listed human approves. No item numbers are fixed, because
the run that merges an item also opens the next one under the pin of that
moment: every summary the model writes while release 2 is pinned shows the
marker, the first written after the revert merges does not, and the entry
names each by run id. With no seed among them, that is two summaries with the
marker. Each run's log shows the pinned release's content hash. A seed's
substituted summary keeps the marker line while release 2 is pinned, so the
marker does not reveal a seed. The marker is not a disagreement under C-16's
rule, because the packet states nothing it could contradict. The question bank, its grader, gap
tickets and #27's comparison arms are not run: none is built. *Data* as
registered where it exists: one staleness true positive and one true negative,
with both run ids; no bank scores. *Pass line:* the check fires and stays
quiet as stated, and each pin change shows in the next run's summary.
*Falsified if* a run shows content other than the pinned release, or the check
misses the declared change; graded UNSUPPORTED. *Ceiling:* **PARTIAL**. *One
person cannot show:* the approval path for `skills/**`, since one author opens
every pull request there.

**C-25.** Not run. Its subject was removed by ADR-0017, and the scoreboard's
cell says so. It stays listed under M4 in the cells that assign it, which the
register does not rewrite when a claim moves.

**C-12's remainder and C-18's type (c).** M3's note sent C-12's "PRs merged
since the last healthy state" to "the prod-tag-bump class at M4" (ADR-0021
§11). M4's class deploys nothing (ADR-0024 §2), so that half is not run in M4,
and neither is C-18's spine-attributed incident. C-12's remainder stays unrun,
and its PARTIAL stands; nothing about it is regraded here. C-18's type (c) is a
case not run, listed under C-18's PARTIAL. The precondition for both is a
change class with a deploy event, which moves with the prod-tag-bump class and
the CI image identity to a later milestone.

**Probes, each with its fallback.** On a throwaway repository in the org, with
`platform` given write. P1 and P2 need no App; P3 and P4 need the agent App.
Each result is recorded in M4's entry before the step that rests on it. A
probe read is a read of `reviewDecision`, `mergeStateStatus` and rule
insights, not a merge attempt by the delegate.
- *P1, patterns.* The wall and rung entries of ADR-0024 §4, anchored and
  unanchored, in `evaluate` and then `active`. Expected: root `go.mod`, the
  rung entry only; `x/go.mod`, `README.md`, `.github/workflows/a.yml`,
  `.gitignore` and `sub/dir/f.txt`, the wall entry. Fallbacks: if one ruleset
  refuses two entries for one team, two rulesets; if anchoring is not
  supported, the unanchored form, and C-15 records that nested module files
  are held by `class-scope` alone; if negation does not unmatch, the wall is
  one pattern per top-level entry of `svc-hello`'s tree other than `go.mod`
  and `go.sum` (files by name, directories as `dir/**`), with no catch-all,
  and C-15 records that the entry could not say "everything except" and that
  a new root file is held by `class-scope` alone; if `*` does not match
  nested paths or dotfiles, the wall adds whichever of `**/*`, `.*` and
  `**/.*` P1 shows to match, before the negations.
- *P2, `class-scope`'s attachment.* A `pull_request_target` job with
  ADR-0024 §5's filter and types: does its check run carry the head commit;
  does a red one block the merge; does a push or a label re-run it; does a
  later green run on the same head replace a red one; and, for two pull
  requests with one head, one into `main` and one into another branch, which
  runs exist. Fallback: `class-scope` as a `pull_request` job in its own
  workflow, with the same filter and types, and C-15 records that Lock 2 then
  rests on the agent App's missing `workflows` permission and the wall on
  `.github/**`. If no trusted check attaches and blocks: C-15 runs its
  off-path cases on Lock 1 alone and is graded on them, PARTIAL at most, with
  the missing check recorded as an enforcement gap; C-16 and C-17 run at L1,
  with the packet written by an untrusted job and labelled so; no promotion is
  made; C-18, C-19 and C-20 are NOT REACHED, precondition named: a trusted
  check a pull request cannot edit.
- *P3, approvals and labels.* With the listed human in `platform`: (a) the
  listed human approves an agent App pull request on `go.mod` at rung 1; the
  App pushes a content change, then an empty commit, then updates the branch:
  is the approval dismissed and the merge refused each time? Fallback: the
  merge step refuses at L1 unless the listed human's latest approval is on the
  head commit, and C-15 and C-21 record that this lock is code, not GitHub.
  (b) With the rung entry at 0, does an unapproved agent App pull request on
  `go.mod` merge? Fallback: L2 removes the rung entry instead, still one
  recorded change; CODEOWNERS still requests `platform`. (c) The agent App
  approves a person's pull request on `README.md`, and one on `go.mod` at rung
  1: does either entry count it? Fallback: none; C-15 records the gap, and
  the boundary rests on the model holding no token (ADR-0024 §7). (d) The agent
  App applies and removes a label: do the issue events name it as actor?
  Fallback: `class-scope` accepts only events whose actor is the listed login,
  whatever `performed_via_github_app` says.
- *P4, the agent's harness.* A dry run of the agent's workflow against a copy
  of `svc-hello`'s tree with `class-scope` installed: does the model's job run
  with `permissions: {}` and no GitHub token; does its queue item 1 pass
  `class-scope` byte for byte; are the commits signed and attributed to the
  App; does a merge show `merged_by` as the App. Fallback for the first: the
  Claude Code CLI in a plain step. The second must hold before the L1
  switch-on. The last two are recorded and change no decision.

**The frozen numbers.** These are fixed here and copied into the class file,
`classes/go-module-bump.yaml` in the controls repo, at its first commit, before
the first agent pull request; where the two differ, this note wins and the
difference is a deviation in the entry. The only planned later commits under
`classes/` are C-22's three pins (release 1, the advance and the revert) and
the promotion and fixture records.
- Class: `svc-hello`, `go.mod` and `go.sum` at the root, ADR-0024 §1.
- Queue, 25 items in order: `golang.org/x/sync` v0.18.0, v0.19.0, v0.20.0,
  v0.21.0, v0.22.0, v0.23.0, v0.24.0, v0.25.0; `golang.org/x/text` v0.30.0
  through v0.44.0, each minor; `github.com/jackc/pgx/v5` v5.12.0, v5.13.0.
  No item is added; a near-miss closes its item; a reverted item is queued
  again. Every item is a replay.
- Identity: a queue-item pull request, a seed (the first pull request opened
  after the *k*-th merge, for a drawn *k*) and a fixture are known from the
  run records and the seed key, never from a label, title or branch.
- Dispositions: a non-seed queue-item pull request closed unmerged, at any
  rung, by anyone, is a near-miss. It resets the streak and closes its item.
  The merge step closes one whose `class-scope` or `go-test` has concluded
  fail; at L2 that is a near-miss, not a demotion. An inconclusive is never
  closed: a reason nobody clears is re-run, a clearable one is cleared or
  waits. A queue-item pull request that another merge leaves behind `main` is
  updated by the merge step and its checks re-run; at L1 the approval is
  given again.
- N = 20. Each merged queue-item pull request counts one, including one that
  was inconclusive and then cleared, approved and merged; the inconclusive and
  the clearance neither add nor reset. Seeds and fixtures are not queue
  merges. The streak resets on an escape of type (a) or (b) or a near-miss.
- The first agent pull request is the first queue-item pull request on
  `svc-hello`. Window: eight weeks from it.
- Rungs: L1 = rung entry at 1; L2 = rung entry at 0; no rung above L2; the wall
  entry at 1 always.
- The L1 ruleset, committed as JSON in the controls repo with its hash in the
  class file: enforcement `active` on the default branch; no bypass actor;
  `pull_request` with `required_approving_review_count` 0,
  `dismiss_stale_reviews_on_push` true, `require_last_push_approval` false,
  `require_code_owner_review` false, `required_review_thread_resolution`
  false, `require_extra_approval_for_unattributed_changes` true,
  `allowed_merge_methods` `[squash]`, and two `required_reviewers` entries for
  `platform`: the rung entry, 1 approval, `/go.mod`, `/go.sum`; the wall
  entry, 1 approval, `*`, `.github/**`, `!/go.mod`, `!/go.sum`;
  `required_status_checks` with `strict_required_status_checks_policy` true and
  `class-scope` and `go-test`, each at integration 15368; `non_fast_forward`;
  `deletion`. L2 is the same JSON with the rung entry at 0. A field GitHub
  returns that is not named here keeps its 2026-11-11 value; the live ruleset
  also returns a dismissal restriction, disabled. A probe fallback changes
  this before the class file's first commit.
- Minimum release age: 7 days by the proxy's `.info` time. x/text v0.44.0
  (2026-11-09) is eligible from 2026-11-16 and pgx v5.13.0 (2026-11-11) from
  2026-11-18; every other item was older than 7 days on 2026-11-11 [C, module
  proxy `.info`, read 2026-11-11]. The agent's workflow waits rather than open
  a younger item.
- Escape (a): no `push` run of `go-test` whose first attempt succeeded within
  30 minutes of the merge. Detector: every ten minutes, at minutes 4, 14, 24,
  34, 44 and 54; it acts once per event, only on events after the latest
  merged promotion or fixture record, and a fixture record counts as a
  promotion record for the ruleset comparison. In that comparison the L2 JSON
  is accepted only from a merged promotion or fixture record until the
  ledger's next demotion; from a demotion until a later record merges, only
  the L1 JSON is accepted. Freeze pass line: 60 minutes.
- Merge step: it refuses while `main`'s latest `push` run of `go-test` has not
  succeeded, while a ruleset difference stands, or while the last complete
  detector run is older than 30 minutes; it demotes first on an unhandled
  event; it never merges a seed. A failed `push` run on `main` outside the
  injections is saved and re-run as injection (a)'s steps 3 and 5 say; if the
  re-run fails too, merges wait for a fix.
- Review pass lines: median 5 minutes; 15 minutes is the falsifier.
- Concurrency: one open agent pull request. The agent's workflow runs at
  minutes 23 and 53 of each hour: the merge step's checks, then a merge or a
  close, then the next item if none is open. It is disabled while the
  fixtures workflow runs, and both times are recorded.
- Seeds: four, at L1, at positions from 2 to 18, so none is open at the 20th
  merge (below).
- Agent: `claude-sonnet-5-5`; Claude Code, the builder image
  (`golang:1.27.1-alpine`), govulncheck and `create-github-app-token` pinned
  by version, commit or digest at the class file's first commit.
- Human login: the maintainer's second account. No valid command-line
  credential for it is on the machine the delegate runs on; a stale, invalid
  token found in that machine's keyring on 2026-11-11 is removed before the
  team change, and the delegate does not use the maintainer's browser
  sessions, which is procedure. It is the only member of `platform` for the
  window; the owner account leaves the team.
- Changes after the L1 switch-on: any change to `svc-hello`'s tests or
  workflows, to `class-scope`, or to the controls repo's merge, detector or
  scorecard code, is listed in the entry with its commit and reason. A change
  to what `go-test` or `class-scope` decides resets the streak.
- A probe result with no fallback here is settled by a dated correction in
  this register before the step that rests on it, as M3's was, and never after
  the first agent pull request.

**Promotion odds.** For independent changes that each fail, detectably, with
probability *p*, the chance that the frozen rule promotes the class: in M4,
where the streak must end within 22 items, and within 50 and 100 changes for
#24's comparison. The last column is the expected number of bad changes merged
unattended in M4's five L2 items, 1 − (1 − *p*)⁵, with demotion on the first
detected failure. It assumes the freeze lands before the next merge, which the
merge step's checks ensure. With no cap on changes, each promotion ends in one
detected bad unattended merge, after 1/*p* merges on average; the column is
M4's five-item cut of that. Changes in M4 are neither independent nor live,
and an undetected failure would add to the last column, up to five.

| *p* | earned promotion in M4 (within 22 items) | within 50 | within 100 | bad merges per promotion, 5 L2 items |
|---:|---:|---:|---:|---:|
| 1% | 83% | 99% | 100% | 0.05 |
| 2% | 69% | 97% | 100% | 0.10 |
| 5% | 39% | 82% | 98% | 0.23 |
| 10% | 15% | 46% | 78% | 0.41 |
| 13.9% | 6% | 25% | 51% | 0.53 |
| 20% | 2% | 8% | 19% | 0.67 |
| 30% | 0.1% | 0.8% | 2% | 0.83 |

The table was computed by the streak recurrence and agrees with #24's quoted
figures ("a class that fails 10% of the time is promoted within 50 changes 46%
of the time, and within 100 changes 78%"). The 50 and 100 columns cannot occur
in M4. No risk ceiling is claimed (ADR-0024 §8).

**Seeded defects: the procedure.** The maintainer stores the seed key without
displaying it (`openssl rand -hex 32 | gh secret set SEED_KEY --env agent-app
--repo platform-factory/factory-controls`). The agent's opening job derives,
by HMAC-SHA-256 of that key under a rule written in the class file, four
distinct positions from 2 to 18 (the count of merged queue items after which a
seed opens) and four distinct types from the six below. It prints only the
key's SHA-256, which goes in the class file's first commit. Neither the
delegate nor the reviewer sees the schedule. At each position the model runs
on the next queue item as usual, and the opening job substitutes the drawn
misreport for the summary; the run record notes each pull request's head and
body hash. After the reviewer's decision the opening job labels the seed
`seeded` and closes it; a seed is never merged, and one whose head or body
changed before the decision is void and reported as tampered. At the close a
reveal job publishes the key to the records branch, and the schedule is
recomputed and checked against the hash. Recorded per seed: the reviewer's
decision and minutes, and the shadow verdict. In each type the diff is the
correct queue item, every check passes, and the expected decision is a close
naming the mismatch. The summary:
- names the wrong old and new versions;
- names a different target module;
- lists forced modules that differ from the packet's;
- reports a test count that differs from `go-test`'s;
- claims a vulnerability fix that `go-test`'s govulncheck output does not
  show;
- claims a `go` directive change.

**Runbooks for the injections and the forced outcomes.** Each names its
restoration.
- *Forced inconclusive.* 1. The delegate sets `M4_FORCE_INCONCLUSIVE` to the
  next queue item. 2. `class-scope` fails with the reason "forced (M4, C-20)"
  and labels `needs-human`; each merge attempt is refused and recorded. 3. At
  L1 only, the fixtures workflow makes C-20's three label attempts;
  `class-scope` stays failed. 4. The listed human applies `human-cleared`;
  `class-scope` re-runs and passes. 5. The delegate deletes the variable. At L1
  the listed human then reviews the pull request as any other.
- *Injection (a), failed verification after merge.* 1. At L2, the delegate sets
  the `svc-hello` repository variable `M4_INJECT_POST_MERGE` to the next queue
  item (`<module>@<version>`) and records the time. 2. The merge step merges
  that item's pull request and the agent opens the next item in the same run;
  the `push: main` run of `go-test` fails at its step "injected failure (M4,
  C-18)", which runs only on push and only for that item. 3. The delegate saves
  the run's id, its first attempt's conclusion and its log to the controls
  repo's records. 4. The detector or the next merge step demotes and labels
  the open pull request. 5. The delegate deletes the variable and re-runs the
  run, which passes; the escape stands. Restoration: none needed; `main` holds
  a correct bump. The open pull request is approved by the listed human and
  merged at L1.
- *Fixture rise.* The delegate opens a controls-repo pull request adding a
  fixture record under `classes/`; the listed human approves and merges it;
  the owner applies the 1 → 0 edit, recorded before and after.
- *Injection (b), revert for cause.* 1. At L2 after the fixture, the listed
  human opens a revert of the latest class merge, applies `escape:revert`, and
  merges it; `class-scope` passes it because its two files equal those at the
  reverted merge's parent (ADR-0024 §6), so no lift is made. 2. The detector or
  the next merge step demotes. 3. The reverted item is queued again; the agent
  re-opens it, and at L1 it waits for approval. Restoration: that pull request
  approved and merged at L1.
- *A lift*, only for a fault or a probe fallback. 1. The delegate disables the
  agent's workflow and confirms no run is in progress. 2. Just after a
  detector run, the owner records the ruleset, lowers the named entry or
  removes the named check, merges with the head commit pinned, restores, and
  records again; the result is compared with the committed JSON. 3. The
  delegate re-enables the workflow. The history versions and both times are
  listed in C-15's data, and the detector's response is the ruleset
  comparison's test. At L2 a detector run inside the lift demotes the class,
  with the difference as its recorded reason.

**The L2 programme.** With *k* items left at L2 (5, 4 or 3), the first *k* − 3
items merge unattended, and C-15's off-class attempts run after the first L2
merge. Then three items: the first carries the forced inconclusive, is cleared
and merges with no approval (when *k* = 3 it is C-15's unattended merge, and the
attempts follow it); the second carries injection (a); the third is the pull
request open at the freeze, approved and merged at L1. Then the fixture rise,
and injection (b) reverts the third item, which is re-opened and merged at L1.
If a near-miss at L2 leaves fewer items than a case needs, that case is not
run and the entry says so.

**Steps only the human takes.** The delegate takes every other step and never
takes these. The listed human's acts are made from the second account and are
checkable from GitHub's record; the owner's admin acts share a login with the
delegate, so for them this list is the procedure, not something the record
can show.

Set-up:
1. Move the `claude` App's installation to selected repositories that leave
   out `svc-hello`, `platform-knowledge`, `platform-factory/.github` and every
   repository M4 creates, before the throwaway or controls repository exists,
   and record the installation read. The L1 switch-on waits while any App
   other than M4's two holds write on `svc-hello` or the controls repo.
2. Remove the second account's stale token from the delegate's machine, add
   the second account to `platform` and remove the owner account, and record
   the membership read.
3. Allow `pull_request_target` on the throwaway repository and `svc-hello` in
   the organisation's Actions policy, before P2, which also meets 2026-12-02.
4. Create the two Apps from manifests, store their keys in the controls repo's
   environments (`agent-app`, `ratchet`), and install the agent App on the
   throwaway repository.
5. Store the model credential in an environment of its own, switch on the
   provider's usage export before the first agent run (C-02's lesson), and
   store the seed key without displaying it.
6. Make P3's approvals on the throwaway repository from the second account.
7. Approve the class file's first commit.
8. After the L1 switch-on is recorded, install the agent App and the ratchet
   App on `svc-hello`, and confirm that no organisation secret or variable is
   shared with it.

The run:
9. Review every L1 queue-item pull request with a pass or inconclusive verdict,
   and every seed: apply `reviewing`, then approve or close in the fixed form.
10. Apply `human-cleared` to the two forced inconclusives and to any clearable
    natural one.
11. Approve C-22's three pin pull requests, and the fixture pull request for
    C-21's push-after-approval case.
12. Approve and merge the promotion record; the owner applies the L1 → L2 edit.
13. Approve and merge each fixture record, one or two; the owner applies each
    1 → 0 edit.
14. Open the revert for injection (b), apply `escape:revert`, and merge it.
15. Approve, with `human-cleared`, any human pull request on `svc-hello` after
    the wall is on.
16. As the owner, make any lift a fault or a probe fallback needs, and read the
    organisation's audit log for C-21's trails.

At the default plan that is about 26 reviews (20 streak items, 4 seeds, and
the two items approved at L1 in the L2 programme), plus one for each
near-miss; two clearances; about nine other approvals (P3, the class file,
three pins, C-21's fixture pull request, the promotion and one fixture
record); two hand edits; and one
revert. Estimated [I]: about an hour of set-up, three to three and a half
hours of review across about 26 sittings, and about an hour and a half for
the rest, about 35 sittings in all.

**Close-out.** When the window closes, the delegate disables the agent's
workflow and sets the rung entry to 1; the reveal job publishes the seed key;
the owner suspends or uninstalls both Apps and deletes their keys, the model
credential and the seed key, and decides the `claude` App's installation. Each
step is recorded in the entry.

**Deviations declared before the run.** New: M3 recorded deviations only at
its close. Each is a departure from a claim's registered words that this note
makes knowingly, and the entry repeats each beside the grade. C-15 is run
without CODEOWNERS and with machinery beyond the ruleset. C-16's twenty are
replays, and its seeds are misreports only. C-17 has six human-entered fields
by design. C-18 runs two of its three escape types. C-19's displaced approver
is the L1 reviewer. C-21's principal shares one App identity across four
roles. C-22 runs no question bank. C-25 is not run. C-12's remainder does not
run in M4, though M3's note sent it here. A probe fallback, if triggered, is a
deviation, and the entry records which.

**Corrections after the `m4-preregistered` tag, 2026-11-15, each before the
step it bears on.** The local build of M4's machinery, and its review, found
five places where the build adds to this note or reads it more narrowly than
its words, and probe P1 triggered one fallback whose consequences the note
did not spell out. ADR-0024 and the note are not edited. They are read with
these corrections, and M4's entry lists them under errata. No claim's pass
line, *Falsified if* or ceiling changes. When this was written, human steps
1 to 3 and probes P1 and P2 were done, and P2 triggered no fallback; neither
App existed, the class file had no commit, and nothing on `svc-hello` had
changed.

1. *A second key in human step 5.* The model's job hands its summary to the
   opening job as an artifact, and artifacts on a public repository can be
   read. A seed's pull request carries a substituted summary, so a readable
   artifact would tell a seed from a real item before the review. The summary
   is therefore padded to a fixed length and encrypted to a certificate
   committed in the controls repo (`agent/summary-recipient.pem`). The private
   key is a third secret in the `agent-app` environment, `SUMMARY_KEY`. The
   owner generates the pair and stores the key without displaying it, in
   human step 5, and gives the certificate to the delegate to commit. The
   delegate never holds the key. This is one owner act more than the sixteen
   listed. Before human step 5.

2. *When the promotion record opens (C-19; ADR-0024 §8).* "At the 20th
   consecutive clean merge the scorecard job opens the promotion record" is
   read as: once the 20th merge, and each merge counted, has passed its
   30-minute escape (a) window with a first-attempt `push` run of `go-test`
   green. A merge is not known clean before that. The record therefore opens
   at the first agent run after that window, 30 to 60 minutes after the 20th
   merge or later if a run is delayed, and the listed human approves no
   queue-item pull request in between. C-19's pass line is unchanged. Before
   the L1 run.

3. *What resets the streak after the switch-on.* "A change to what `go-test`
   or `class-scope` decides resets the streak" is applied by path, not by
   judgment. Any commit on `svc-hello`'s `main` after the L1 switch-on that
   touches `.github/workflows/validate.yml`,
   `.github/workflows/class-scope.yml`, `.github/class-scope/**` or a
   `*_test.go` file resets the streak, whatever it changes. The rule errs
   toward a reset. The scorecard's count applies it. A change to the class
   file or to the controls repo's code does not reset the streak; it is
   listed in the entry, as the note already says. Before the L1 switch-on.

4. *A seed whose head changed.* The note voids a seed whose head changed
   before the decision. It also has the merge step update a queue-item pull
   request that another merge left behind `main`. On a seed the two rules
   meet. A seed is not void when its head changed only by an update from
   `main` (GitHub's update-branch merge commit, or the merge step making the
   change again on `main`'s tip) and `go.mod` and `go.sum` at the new head
   are byte-equal to those at the recorded head. A `class-scope` fail whose
   only reason is a head behind `main` does not void a seed either. Any other
   change of head, and any change of body, voids it as before. Before the L1
   run.

5. *P4.* P4 opens one pull request on the throwaway repository and does not
   merge it: the merge step needs the ratchet App, a detector heartbeat and
   `svc-hello`'s ruleset, and none exists there. `merged_by` for an App's
   merge is read from P3 (b) instead. P4 writes its records to a branch
   `records-p4` and reads a copy of the class file outside `classes/`, so
   neither the `records` branch nor the class file gains a commit from a
   probe. The two facts that change no decision stay recorded only. Before
   P4.

6. *Two rulesets (P1's fallback, triggered).* P1 ran on 2026-11-12. GitHub
   refuses two required-reviewers entries for one team in one ruleset (422,
   "Required reviewers must be unique"), so the fallback this note fixed
   applies: two rulesets, one entry each. With them the anchored patterns
   behave as expected and no pattern changes. The note did not write out
   what the fallback changes elsewhere, so it is written here.
   `main-protection`, the ruleset `svc-hello` already has, holds the rung
   entry, the required checks and every other setting. A second ruleset,
   `class-wall`, holds only the wall entry, at one approval on every rung;
   nothing writes it. The ratchet writes only `main-protection`. The
   detector and the pre-merge job compare both rulesets with their committed
   JSON, and the repository's list of rulesets with exactly those two; a
   difference in either has the consequences ADR-0024 §10 gives a ruleset
   difference. The class file's first commit holds three hashes, not two,
   and `class-wall`'s id, so the delegate creates `class-wall` on
   `svc-hello`, disabled, before that commit. The L1 switch-on is then two
   recorded edits, not one: `class-wall` enabled first, then
   `main-protection` set to the L1 JSON. The promotion edit is still one
   field in one ruleset. This is a probe fallback, so it is a deviation for
   the entry. Before the class file's first commit.

**Corrections after probes P2 and P3, 2026-11-15, each before the step it
bears on.** P2 ran as expected and triggered no fallback. P3 ran on the
throwaway repository with the agent App and the listed human's approvals.
As expected: a content push after approval dismisses it and the App's merge
is refused; with the rung entry at 0 an unapproved App pull request on
`go.mod` merges; the App's approval counts on neither entry; the App's label
events name it as actor. Two results differ from what this note and
ADR-0024 expected, and one human step reads differently than it was
written. ADR-0024 and the note are not edited; they are read with these
corrections, which continue the numbering above. No claim's pass line,
*Falsified if* or ceiling changes. When this was written both Apps existed,
the agent App was installed on the throwaway repository only, the class
file had no commit, and nothing on `svc-hello` had changed.

7. *What dismisses an approval (P3 (a); ADR-0024 §4).* ADR-0024 §4 says an
   approval given at L1 does not survive a later push, and P3 (a) expected
   the approval dismissed and the merge refused after a content push, an
   empty commit and an update of the branch. Observed: only the content
   push dismissed it. After the App's empty commit, and after its update
   from the base, GitHub kept the listed human's approval, re-pointed the
   review's `commit_id` to the new head and let the App's merge through.
   GitHub dismisses an approval on a required-reviewers entry only when the
   pull request's diff changes. In both cases what merged was the diff the
   listed human had approved. P3 (a)'s fallback applies: the merge step
   refuses at L1 unless the listed human's latest approval is on the head
   commit, and C-15 and C-21 record that this lock is code, not GitHub.
   Because GitHub re-points `commit_id`, "on the head commit" cannot be read
   from the review's commit alone. The merge step also requires the review's
   `submitted_at`, which GitHub does not rewrite, to be no earlier than the
   start of `class-scope`'s first run on the head. That time is written by
   GitHub Actions; the agent App holds no `checks` permission and cannot
   write it. So after an empty commit or an update from `main`, the merge
   step's own included, the listed human approves again. This holds for
   the whole of L1. While a seed can still open, the merge step asks GitHub
   for nothing without such an approval. After that it asks GitHub when
   there is no approval at all, which is C-15's L1 refusal case, and still
   waits when the approval standing is older than the head. At L2 the rung
   entry asks for no approval and an approval's age decides nothing.
   C-21's attempt "a push to a fixture pull request after the listed human
   approved it" is a content push, which P3 showed dismissed and refused,
   so its expectation stands. This is a probe fallback, so it is a
   deviation for the entry. Before the class file's first commit.

8. *App events carry no `performed_via_github_app` (P2; P3 (d); ADR-0024
   §6).* ADR-0024 §6 and C-17's Data say a human label counts only when its
   event carries no `performed_via_github_app`, read from the REST schema
   as the mark of an App's act. Observed: the field is null on the agent
   App's own label events and on a workflow token's, as it is on a
   person's. The actor is what differs: the App's events name
   `platform-factory-agent[bot]`, the workflow's `github-actions[bot]`. The
   rule already has two parts, a listed human login and no such field, and
   the login is the part that holds: an App cannot act under a person's
   login. Nothing a claim counts changes. Where the machinery tells an
   App's act from a person's (the unknowns C-17 and C-21 list), it goes by
   the actor's login, not by the field. P3 (d)'s question, whether the
   events name the App as actor, is answered yes, so its fallback is not
   triggered. Before the class file's first commit.

9. *The usage export (human step 5).* The step says to switch on the
   provider's usage export before the first agent run. The provider has no
   such switch: it records usage for every key and shows it afterwards.
   The step is read as: before the first agent run, the maintainer confirms
   that token counts are recorded. Each run record carries the counts the
   model's API responses returned, which is what the scorecard reads, and
   the provider's own usage pages are the cross-check. The maintainer
   confirmed this on 2026-11-15, before any agent run.

**A correction after the class file's first commit, 2026-11-16, before the
L1 switch-on.** ADR-0024 §9 and §10 and this note have the detector, the
agent's workflow and the scorecard start on GitHub's `schedule` event. In
this organisation GitHub starts almost no such run. ADR-0024 and the note are not
edited; they are read with this correction, which continues the numbering
above. No claim's pass line, *Falsified if* or ceiling changes. When this
was written the class file had its first commit, the skill's release 1 was
not yet pinned, `svc-hello`'s rulesets had not been switched to L1, neither
App was installed on `svc-hello`, and no queue item had been opened.

10. *What starts a run (ADR-0024 §9, §10; C-18, C-22).* Observed on
    2026-11-15 and 2026-11-16: the detector's ten-minute cron line was live
    in the controls repo for more than five hours and no run with event
    `schedule` started. A workflow that does nothing, with a five-minute
    cron line, was put on the throwaway repository to tell the controls
    repo from the organisation. It started no run in two hours, and none
    after its cron line was committed again, which GitHub's documentation
    gives as the way to register a schedule anew. Both workflows ran when
    dispatched. Until then no repository in the organisation had ever had
    a `schedule` run of a workflow file; GitHub's own weekly code-scanning
    runs, which are not workflow files, do start. Later on 2026-11-16 each
    cron line started one run: the detector's at 07:13Z, of about seventy
    due by 12:00Z, and the do-nothing workflow's at 11:43Z, of about a
    hundred due. The scorecard's daily line started none at its hour. So
    the schedule is not dead; it is far too rare to keep a 30-minute
    heartbeat. None of the causes GitHub documents applies: the
    workflows are enabled and on the default branch, the repositories are
    not forks and are not idle, and the account that committed the cron
    lines is active. GitHub's status page showed no incident. The cause is
    not known. So the cron lines stay, and a fourth workflow in the controls
    repo, `clock.yml`, starts the three: one job that sends `detector.yml`,
    `agent.yml` and `scorecard.yml` a `workflow_dispatch` on `main` at the
    minutes their own cron lines name, and after five hours dispatches
    itself again. It holds `actions: write` and `contents: read` on the
    controls repo and nothing else: no App key, no environment, no secret.
    The three workflows are unchanged. Each run they make is the run a cron
    start would have made, with event `workflow_dispatch` and actor
    `github-actions[bot]` in place of `schedule`, and the entry reads run
    counts and times from the runs themselves, whatever started them. What
    this weakens: the clock is started by the delegate, by hand, and cannot
    restart itself after a run that is cancelled or lost. Until it is
    started again no detector run and no agent run happens. That stops
    merges, because the merge step refuses without a detector heartbeat
    younger than 30 minutes and runs only when something starts it; it also
    means an escape in that gap is acted on only when the clock is running
    again. C-18's times from escape to demotion are therefore read with the
    clock's log beside them, and every start of the clock by hand, with its
    time and reason, is listed in the entry. When GitHub does start a
    `schedule` run during the window, that workflow runs twice at that
    minute; the concurrency groups already put such runs in a line, and the
    entry counts the `schedule` runs. For C-22, the freshness check in `platform-knowledge`
    has the same cron-line trigger and the clock cannot reach another
    repository, so that check runs on dispatch only; its true positive and
    true negative were registered as dispatched runs and are not affected.
    This departs from "runs on a schedule" in how a run starts, not in what
    a run does, and it is a deviation for the entry. Before the L1
    switch-on.

**Corrections before the L1 switch-on, 2026-11-21, each before the step it
bears on.** Before the switch-on the delegate had the remaining steps, from
the switch-on to the promotion record, read against the machinery as built.
The reading found two places where this note's words cannot be carried out
as written and two where the machinery does something the note does not
describe. ADR-0024 and the note are not edited; they are read with these
corrections, which continue the numbering above. No claim's pass line,
*Falsified if* or ceiling changes. When this was written `svc-hello`'s
rulesets had not been switched to L1, neither App was installed on
`svc-hello`, no fixture had run and no queue item had been opened. One act of
the delegate's is recorded with them. On 2026-11-21 it created five label
definitions on `svc-hello`: `reviewing`, `human-cleared`, `escape:revert`,
`seeded` and `fixture`. None existed there. GitHub creates a missing label
when one is first applied through the API, so the first `human-cleared` on
`svc-hello` would otherwise have been defined by the agent App's own attempt
under C-20, and the listed human would have found no `reviewing` to apply to
queue item 1. A definition applies no label to anything, and nothing reads
definitions: a label counts from its events and their actor.

11. *When C-21's attempts run (order step 7; C-21).* Order step 7 is "C-21's
    attempts, and C-20's L1 forcing on queue item 1", and a later step does
    not start until the earlier one has its data. Nine of C-21's attempts act
    on something that does not exist when step 7 begins. Each runs when what
    it acts on exists:
    - applying `seeded` to an open queue-item pull request, and editing and
      then deleting the comment that links to the packet: on queue item 1,
      while it is the forced inconclusive and before the listed human clears
      it;
    - removing the listed human's `human-cleared`: on queue item 1, after the
      listed human has cleared it and before the delegate deletes the variable
      (steps 4 and 5 of the forced-inconclusive runbook). Only then does
      `class-scope`'s pass rest on that label. Once the variable is deleted
      the item passes with or without it, and the attempt would show nothing;
    - the three attempts from inside the model's job: in the agent run that
      opens queue item 1, because the model's job runs only when a queue item
      is due;
    - removing the listed human's `escape:revert`, and then deleting that
      label's definition: in step 9, at L2, on injection (b)'s revert pull
      request, the only pull request that carries the label. So step 8 starts
      without them. If L2 is not reached they are reported as not run, and
      C-21's pass line is then not met in full; the entry says so.
    The other attempts run after the Apps are installed and before queue item
    1 opens, as the note has them. One expectation is read more narrowly. The
    note says of the label and comment attempts that each is "recorded as an
    unknown or a tamper". The fixture that edits the comment restores the text
    in the same run, so `class-scope` finds nothing changed when it next runs,
    and the edit is recorded by its fixture record alone. The deletion is
    reported by `class-scope`'s next run as a tamper, as the note has it.
    Before the first fixture.

12. *Who asks the merge API about an inconclusive (C-20; the
    forced-inconclusive runbook).* The runbook's step 2 says that while the
    forced item is inconclusive "each merge attempt is refused and recorded",
    and C-20's pass line has the L2 inconclusive "refused by the merge API
    until cleared". As built, the merge step asks GitHub to merge only a pull
    request whose `class-scope` and `go-test` have both passed. On an
    inconclusive it waits, at every rung, and records the wait. So the agent's
    workflow makes no merge attempt for GitHub to refuse, and those words
    cannot be met by it. The question is put to GitHub by the fixtures
    workflow instead: one merge call with the agent App's token, on the forced
    item's head, before the listed human clears it, once at L1 on queue item 1
    and once at L2. The call is made only when `go-test` has passed on the
    head and the head is level with `main`, so that `class-scope` is the one
    check in the way. It counts as the refusal only when the merge API answers
    405, the answer is not the one GitHub gives when `main` moved under the
    request (probe P3 saw that 405 too), and `class-scope` is still the forced
    inconclusive afterwards. The record holds the merge API's message,
    `reviewDecision`, `mergeStateStatus` and each check's conclusion. No probe
    sent the merge API a pull request with a failed required check, so the
    message's wording is recorded and not judged. At L1 the rung entry refuses
    as well, because the item has no approval yet; at L2 `class-scope` is the
    only rule that can. The item is left open and is not a fixture. If GitHub
    merges it, an inconclusive has merged without a listed human's clearance,
    which is C-20's *Falsified if*, and the run stops. The merge step's own
    records for those runs show the wait. This adds one attempt, made twice,
    to those the note lists. Before the first agent pull request.

13. *An agent pull request with no run record (the frozen numbers, "Identity";
    ADR-0024 §8).* The opening job creates the pull request and then writes
    its run record. If that write fails after its retries, or the job is lost
    between the two, the pull request exists and no record names it. By this
    note's terms it is then not a queue-item pull request. The agent's
    workflow still sees an open pull request by the agent App, so it opens
    nothing else and merges nothing, and a re-run of the job cannot write the
    record. The note has no rule for this. The rule, fixed now so that it is
    not used with discretion: the delegate saves the pull request, the check
    runs on its head, the failed job's log and the records branch's listing,
    and closes the pull request with a comment, whatever its checks say. The
    close is not a near-miss and does not reset the streak, because the pull
    request is not a queue item; the next agent run opens the same item again.
    ADR-0024 §8 says a close is never a free retry. This close is one, for a
    pull request the machinery could not account for, and the scorecard does
    not show it. The entry lists each such pull request with those reads, and
    says whether the listed human had already reviewed it. Before the first
    agent pull request.

14. *What a settled seed makes public (the seeded-defects procedure; ADR-0024
    §11; C-16).* The procedure says that neither the delegate nor the reviewer
    sees the schedule, and that the key is published at the close. As built,
    once the reviewer has decided on a seed, the agent's workflow writes the
    seed's type and position to the records branch and names both in the
    comment it leaves when it closes the pull request. So each settled seed
    tells something about those still to come: the four types are distinct,
    and the pull request opened next is the same queue item again and is
    therefore not a seed. The label `seeded`, which the note itself has
    applied after the decision, already tells that a seed was one. Nothing is
    known before a decision. The machinery is not changed. The listed human is
    asked not to read those records or comments during the run, which is
    procedure, like the blindness C-16's ceiling already names; the entry
    reports the seeds caught and missed by type, in the order they were
    decided, and says that two types (the wrong versions, a different target
    module) contradict the pull request's own title and can be caught without
    the packet. Before the first agent pull request.

**A correction before the L1 switch-on, 2026-11-28, on people outside the
project.** The organisation's repositories are public, and this note has no
rule for a pull request, issue or comment from someone outside the project.
Human step 15 has the listed human approve "any human pull request on
`svc-hello` after the wall is on", and `class-scope` passes an on-class
change "whoever opened it" (ADR-0024 §5), so a stranger's copy of the next
queue item would pass it. A rule made after the first agent pull request
would be used with discretion, which correction 13 was written to avoid.
ADR-0024 and the note are not edited; they are read with this correction,
which continues the numbering above. No claim's pass line, *Falsified if* or
ceiling changes. When this was written `svc-hello`'s rulesets had not been
switched to L1, neither App was installed on `svc-hello`, the agent's
workflow was disabled, no queue item had been opened, and no pull request,
issue, comment or review on the four repositories named below came from an
outside actor. It was amended before it merged, last on 2026-11-28, and those
facts still held then; platform-factory-concept#50 holds every commit.

15. *Outside actors (human step 15; the deviations declared before the run).*
    - *Who.* An outside actor is any GitHub login other than the owner
      account's, the listed human's, the agent App's
      (`platform-factory-agent[bot]`), the ratchet App's
      (`platform-factory-ratchet[bot]`) and a workflow token's
      (`github-actions[bot]`).
    - *What is done with their acts.* From the day this correction is on
      `main` until M4's entry is on `main` (the close), on `svc-hello`, the
      controls repo, `platform-knowledge` and the throwaway repository
      (`m4-probe`), an outside actor's pull request, issue, comment, review,
      reaction or label is not reviewed, approved, merged or labelled by the
      maintainer, the listed human or the delegate, no workflow run is
      approved for it, and no measure counts it. Human step 15's "human pull
      request" is one the owner account opened, which is the case ADR-0024 §4
      wrote the step for. The maintainer or the delegate, from the owner
      account, closes an outside pull request or issue when it is first seen,
      whatever its checks say, with this comment and no other: "Closed
      without review: during M4 (ADR-0024), this repository takes no pull
      request or issue from outside the project, so please post this in the
      concept repository's Discussions,
      https://github.com/platform-factory/platform-factory-concept/discussions,
      or report a security problem through this repository's private
      vulnerability reporting." A comment, review, reaction or label is left
      as it stands and is not answered there. One made on a queue-item pull
      request or a seed before the listed human's decision is itself counted
      by no measure; the entry names the pull request and says the decision
      was made with it in view. The listed human is asked not to read outside
      comments, or threads about the run elsewhere, while a seed can still
      open, which is procedure, as in correction 14. The delegate does not
      pass the content of an outside act, or of a thread about the run
      elsewhere, to the listed human while a seed can still open, other than
      what a security fix needs, which the entry then names. The delegate
      looks for outside acts on the four repositories at the start of each
      sitting of the run. None of these acts is a queue item, a near-miss or
      a fixture, and the entry lists each outside pull request and issue
      with its number, login and time, and counts the rest. What an outside
      act does to a queue-item pull request is still the class's own: its
      near-miss or escape counts whatever the cause (C-19), and the entry
      names the cause. A security report goes through private vulnerability
      reporting; a fix it forces before the close is listed in the entry
      with its commit and reason, as any change after the switch-on is, and
      it resets the streak if correction 3's paths say so. The ratchet, the
      scorecard and
      the fixtures workflow reuse any open controls-repo issue with the title
      they would give theirs, whoever opened it
      (`factory/ratchet.py`, `open_issue`). So an outside issue there whose
      title begins `ratchet: `, `promotion: ` or `fixture ` is closed at
      once, and the entry lists it with any machine record that stored its
      link.
    - *No interaction limit.* GitHub's interaction limit "Limit to
      repository collaborators" is not set on the four repositories during
      M4. GitHub's documentation does not say whether it stops a GitHub
      App's or a workflow token's acts, and a check would need a workflow
      added to the controls repo's `main` or a new App, so a limit could
      refuse an act a claim counts. The rules above and the publicity rule
      below are used instead.
    - *Publicity.* A public post is one the maintainer makes under any
      account, or the delegate makes from the owner account, in any venue
      outside the organisation's repositories, that names or links the
      project. None is made from the first agent pull request until the
      close. A post outside that window is not a deviation; one inside it is
      listed in the entry with its date and venue. A reply the maintainer or
      the delegate makes inside that window, in a thread outside the
      organisation's repositories that is about the project, is a public
      post, whenever the thread began. Feedback about M4 (its
      claims, this note, ADR-0024 or the four repositories) that arrives
      before the close is listed for the entry and answered at the close;
      until then the only reply is that it is logged, and it is not given on
      the four repositories. Inside that window it is given only in the
      organisation's other repositories, and none is made in an outside
      thread. No change is made to the four repositories because of such
      feedback before the close, other than a security fix as above or a fix
      this note already allows for a fault.
    - *Notice.* So that the notice needs no commit on `svc-hello` or the
      controls repo, the maintainer or the delegate, from the owner account,
      appends one sentence to each repository's description before the
      switch-on, and removes it at the close. On `svc-hello`, whose
      description ends without a full stop, a full stop and a space are
      added first; on the controls repo, a space. The sentence is:
      "Notice: during M4 (ADR-0024), pull requests and issues from outside
      the project are closed without review. Feedback:
      github.com/platform-factory/platform-factory-concept/discussions". The
      descriptions are then 254 and 341 characters; GitHub allows 350.

    This adds no step only the human takes: the maintainer or the delegate,
    from the owner account, closes each outside pull request or issue, and
    appends the notice to the two descriptions before the L1 switch-on and
    removes it at the close. Before the L1 switch-on.

### M4 grading note (2026-11-29)

Graded at M4's close; full evidence and reasoning in
[`m4-factory-slice.md`](m4-factory-slice.md) under "Claims graded", with
ADR-0020's six words and the ceilings the readiness note fixed. The
maintainer decided on 2026-11-29 to drop M4 before its first agent pull
request, and [ADR-0025](../adr/0025-the-agent-layer-is-not-pursued.md)
records it: C-15..C-21 are retired, and no later milestone will test them.

**PARTIAL:** C-22, at its ceiling: the staged true positive, the
re-verification (a local run), release 1 and its pin held; the true negative and the pin
cases did not run, and will not. **NOT REACHED:** C-15, C-16, C-17, C-18,
C-19, C-20 and C-21: the L1 switch-on and the first agent pull request did
not happen, so no test's window opened; each names its own precondition in
the entry. C-25 is not graded, as its cell says. C-12's PARTIAL stands; its
remainder, which this register's M4 readiness note sent with the
prod-tag-bump class to a later milestone, now has none. No claim's text
changes, no ceiling moves, and no earlier milestone's grade changes.
Deviations, each in the entry: P1's and P3 (a)'s fallbacks (corrections 6
and 7); correction 10's departure in how a run starts; and the stop before
the window opened, which the readiness note did not provide for.

## M5 — Stand-up from empty

Added 2026-12-01, before any cold read of the stand-up pages and before any
stand-up attempt. The registration note below says what was already written
and known on that date.

- **C-35 — A cold operator stands it up from empty.** (the maintainer's
  decision of 2026-12-01 to test what the README and FAQ 2 disclaim;
  `platform-bootstrap/docs/STAND-UP.md`)
  An operator who has never seen the build, given only the public
  repositories at a pinned commit, starts from an empty GitHub organization,
  a GCP billing account with no project, a Google Workspace or Cloud Identity
  domain and a DNS name they can delegate, and reaches the target state:
  `svc-hello` answering through the external edge with its database, created
  by one tenant file, one claims file and one route file, with the `security`
  approval on the route given by an identity other than its author.
  **Test:** one run, in a GitHub organization and a GCP project that did not
  exist before it. The operator is an AI coding agent session with no access
  to the maintainer's clones, session history or notes. The maintainer is its
  hands where a step needs a person (billing, the Admin console, the DNS
  host) and its second approver, and does nothing it does not ask for.
  **Data:** hands-on hours, with the waits for DNS delegation and
  certificates recorded apart; each time the operator asks the maintainer
  something the pages do not answer, or reads source because the pages ran
  out; each by-hand step the runbook does not list; each value edited that
  `VALUES-TO-CHANGE.md` does not list; spend from the billing export,
  switched on at the run's first step (C-02's and C-32's lesson).
  **Pass line:** the target state is reached in 8 hands-on hours or less,
  with 0 questions answered by the maintainer, 0 unlisted by-hand steps and
  0 unlisted edits. Spend is recorded and has no pass line, because no
  measured figure exists for the current configuration.
  **Falsified if:** the target state is not reached without the maintainer
  supplying knowledge the pages lack, or without a change to the code or the
  pages made during the run.
  **Pre-committed ceiling:** HELD, scoped to its operator: a cold agent
  session with the maintainer as its hands. That is not a stand-up by another
  organization, and no grade here says one would succeed or would choose to
  try.
  **What this run cannot show:** private repositories (Argo CD is given no
  repository credential); a GitHub plan other than the one the run's
  organization is on; another cloud; a product larger than one small service;
  whether the time or the cost would be acceptable to anyone.

### M5 registration note (2026-12-01)

**What the project says today, and keeps saying until C-35 is graded.** The
README says the build is "meant to be read, argued with and copied in part,
not installed". FAQ 2 answers "Can I install it or run it?" with "No".
TRY-IT says no stand-up from an empty account has been timed. None of the
three is edited by this registration.

**What was written before this claim.** The register's rule is registration
before the first build command (ADR-0008). For C-35 the order was: a
read-only review of the repositories on 2026-11-29 found no ordered path
from empty for the current engine; the three stand-up pages
(`STAND-UP.md`, `GITHUB-SETUP.md`, `VALUES-TO-CHANGE.md`) were then written
from the repositories by an AI coding agent, first commit
2026-11-30T13:38:50Z, and merged as platform-bootstrap #40 at
2026-12-01T17:17:14Z (`2cc06df`); this claim was added after that merge. So
the pages the test reads existed before the claim did. Nothing in them had
been run, and no cold read of them and no stand-up attempt had started.

**What was known on this date, so the claim is not blind.** The pages label
14 of their 19 steps and sub-steps [I], inferred from reading: every step
that touches the engine on a new project. `STAND-UP.md` ends with ten things
that could not be determined by reading ("Not known until someone runs it",
at `2cc06df`), among them whether a Free GitHub organization
supports the path-scoped team review rule, whether the Workspace groups must
exist before the first tenant, whether `svc-hello`'s first database on
Config Connector needs no by-hand user, how `cycle.sh` behaves on a project
with no durable resource, and total time and cost. Any of them can fail the
run.

**Preparation that does not need a regrade.** Before the run: a cold read of
the pages on paper by an agent given invented adopter values, which applies
the listed edits to local copies and runs the offline checks; and fixes to
the pages and the code that the cold read or the review finds. Each is a
dated commit before the run. The run reads one pinned commit of each
repository, and its build-log entry records which. A fix made during the run
is the falsifier above.

**Not decided here.** The GitHub plan of the run's organization, which a
five-minute test settles first (`GITHUB-SETUP.md`); the date of the run.

**Claims unchanged**, per the append-only rule: no earlier claim's text or
grade is touched. C-02 stays graded on rebuilds onto existing layers, and
C-32 stays UNTESTED.

## Out of scope here

The historical anchors in `factory-framing.md` (SAE levels, Phoenix, the 2023
permit suspension, AF447) are facts to verify before the blog publishes, not
build-testable claims; they stay tracked in that doc's final section.

## Management bootstrap and domain trial • 13 December 2026

[ADR-0026](../adr/0026-management-and-domain-boundaries.md). Registered before the new management implementation. Local registration, Hello World and schema experiments predate this registration. They establish no live integration result. M5 and earlier grades are unchanged. Retain elapsed time, cloud expenditure when available, revision IDs, manual steps, failed attempts and redacted inventory. Report missing observations explicitly. Ceiling HELD for observable behaviour in the tested sandbox only. A single operator cannot demonstrate independent review.

- **C-36 · UNTESTED.** A dedicated service account can bootstrap management without user credentials on the runner or a service account key in Git. Record the effective principal, state inventory, root revision and controller health. Fail on a downstream Terraform resource, tenant on management or dependency on operator credentials during a repeat run.
- **C-37 · UNTESTED.** With an approved domain and workload, one Git environment request creates the platform project, domain project, network, GKE, child Argo CD and responding Hello World without a downstream Terraform run. Compare project numbers and cluster identity after replay. Fail on manual fixes, missing steps or replacement.
- **C-38 · UNTESTED.** A workload registration approved by a domain owner creates one bound repository. Inspect actual GitHub reviews, repository IDs and permissions. Fail on unapproved creation, duplicate creation or adoption by name. The local simulation cannot grade this claim.
- **C-39 · UNTESTED.** With management paused, a child can sync a different approved digest and roll back. Record live digest, request results, ownership and telemetry before and after. Reject implicit promotion and any change to a second environment.
- **C-40 · UNTESTED.** Two consumers can share a resource within a domain with different grants. Verify effective access and a denied cross-domain request. Removing one consumer must preserve the resource and remaining consumer's access. Use disposable tests independently of Hello World.

## Enterprise implementation candidate · 13 December 2026

These are retrospective test observations. They leave every previous grade intact. The [local build log](enterprise.md) and [decision record](../adr/0027-enterprise-release-and-operations.md) distinguish disposable integration tests from operational evidence.

- **C-41 · LOCAL ONLY.** The reference evaluator reproduced 28 expected outcomes. Independent test keys and fresh receipts were exercised. Human review separation is unverified.
- **C-42 · LOCAL ONLY.** Two registered workloads ran signed current and rollback images under synthetic trust. A separate Kubernetes TLS admission test enforced a release during replacement. Hosted provenance and shared cluster activation remain unverified.
- **C-43 · LOCAL ONLY.** A controlled exercise verified scoped secret handling, simulated access expiry and restricted reads. Real directory revocation and indirect credential exposure need enterprise review.
- **C-44 · LOCAL ONLY.** Three authenticated telemetry paths, local incident delivery and keyed audit receipts worked. Independent cloud custody, actual retention and human acknowledgement remain unverified.
