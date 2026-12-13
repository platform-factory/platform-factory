# Glossary

## Management and domains

The [management diagram](diagrams/management.md) shows the boundaries introduced by [ADR-0026](adr/0026-management-and-domain-boundaries.md).

**Management cluster.** Terraform creates this GKE cluster. It runs Argo CD and Config Connector to provision environments. An installer sets up each environment’s own Argo CD.

**Environment.** A deployment target such as development or staging. Each has its own platform project, Shared VPC and workload cluster.

**Domain.** A team’s ownership boundary. Orders has one namespace and one resource project in each approved environment. Its resource project attaches to the environment’s Shared VPC as a service project.

**Owning group.** The domain records a logical owner. The [two mappings](design/workload-delivery.md#connect-people-to-a-domain) select a GitHub review team and an existing Google Group for environment access. Workloads have separate identities.

**Workload.** One independently released containerised application, worker or job. Each has its own repository and Kubernetes service account. Multiple workloads may belong to the same domain.

**Registration and release.** Registration binds a workload to an owner and a repository ID. A release selects the Git revision and image digest for a particular environment. [Trace a release](design/workload-delivery.md#trace-a-release).

## Decisions and earlier terminology

**ADR.** An architecture decision record: one decision, why it was taken, and
its date. An ADR is never edited once it is on `main`; a change of mind is a
new ADR that supersedes it, and [the ADR index](adr/README.md) records what
each decision later became.

**Approval boundary.** The rule the pattern is built on: everything a team
ships lives in its own repo, and a change moves to a central repo only when
its approver is someone outside the team
([ADR-0001](adr/0001-repo-boundary-is-approval-boundary.md)).

**Intent gate and reality gate.** An intent gate is a review rule, such as
security's required review on `edge-config`'s `external/`. A reality gate is
the admission rule that refuses the same change when it arrives another way,
for example a Kyverno policy that refuses edge objects created in a tenant
namespace ([ADR-0021](adr/0021-the-approval-boundary-on-the-config-connector-engine.md)
§9). GitHub can block a merge. Cluster policies check the resources submitted to the cluster and do not verify GitHub reviews.

**System, tenant.** In the earlier single-cluster build, a System is one deployable unit with its own namespace,
declared by one file in the `systems` repo; the owning team is a field in
that file, not a System of its own
([ADR-0012](adr/0012-system-is-the-unit-team-is-a-field.md)). A tenant is a
System as the platform sees it; tenants are separated against accidents, not
attackers ([the tenant model](design/platform-pattern.md#the-tenant-model)).

**Layer 0.** The earlier build’s foundation layer manages the project and identity prerequisites. Other layers manage the network, cluster and Argo CD. The [management roots](https://github.com/platform-factory/platform-bootstrap/tree/main/management) use separate state and a different lifecycle.

**Engine.** The controller that turns a platform-rendered request into cloud
resources. Crossplane through M2; Config Connector since the M2b cutover
([ADR-0017](adr/0017-config-connector-engine-platform-rendered-forms.md)).

**Claim, C-nn.** One falsifiable prediction the design makes, kept in the [claims register](build-log/claims-register.md) with the
test that grades it and the data to collect. The register is append-only:
claims are added with a date and never reworded.

**Pre-registered.** Written into the register before the milestone's first
build command, so the test cannot be fitted to the result
([ADR-0008](adr/0008-build-phase-is-a-preregistered-experiment.md)). One
exception: C-23 was added on 2026-08-06, five days into M1, and graded at
M1's close.

**Readiness note.** A dated section of the register, written at the start of a
milestone and before its first build command, that fixes how each claim is
tested and what passes; from M3 on it also names each claim's falsifiers and
ceiling. M2's is dated 2026-09-02, M3's 2026-10-27 and M4's 2026-11-11.

**Correction.** A dated, numbered note added to a readiness note after it was
tagged, each before the step it bears on. It does not edit the note or the
ADR, which are read with it; M4's fifteen corrections (2026-11-15 to
2026-11-28) changed no pass line, falsifier or ceiling.

**Grades.** A claim is UNTESTED until a build-log entry grades it. Since M3
([ADR-0020](adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md)):
**HELD**, the claim held as written; **ADJUSTED**, it held after a design
change, with the superseding ADR linked; **PARTIAL**, some named cases held
and others failed or did not run; **UNSUPPORTED**, the data do not support it
but the design is kept; **WRONG**, the claim is false and the design is
abandoned; **NOT REACHED**, a precondition of the test was not met. M1, M2 and
M2b used only HELD, ADJUSTED and WRONG, and those grades stand.

**Ceiling.** The highest grade a claim can get, written in the readiness note
before the run when the test cannot tell that grade from the ones above it.
For example, one person on both sides of a rule can show the rule is
enforced, not that duties are separated. A ceiling is never raised after the
run ([ADR-0020](adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md)
§2).

**Build-log entry.** One per milestone, in [`build-log/`](build-log/README.md):
what was built, the data, the grades and the surprises. It is the only way a
grade changes.

**Milestones.** M1 *Spine* (layer 0 and the GitOps control plane), M2 *Paved
road* (a tenant from one file, a database declared beside the service), M2b
*Engine swap* (Crossplane to Config Connector), M3 *Approval boundary* (the
routes repo and its gates), M4 *Factory slice* (an agent on the autonomy
ladder, dropped on 2026-11-29 before its first agent pull request), M5 [*Stand-up from empty*](build-log/claims-register.md#m5--stand-up-from-empty) (planned setup test, untested). The
[build-log README](build-log/README.md#milestones) has the table.

**Delegate.** "The maintainer's delegate" in the build logs: an AI coding agent
session (Claude Code) working under the maintainer's instruction. It writes,
runs the tests and grades, and it acts through the maintainer's own account.
The M2b and M3 entries and
[ADR-0024](adr/0024-the-ladder-on-one-ci-only-change-class.md) use the term
without defining it; this entry is the definition.

**[C], [I], [unverified].** Markers in the build logs and research: confirmed
(read or observed, with the source), inferred, and not checked.

## Terms from M4, a milestone dropped before its first agent pull request

These terms come from the design of milestone M4, which the maintainer
dropped on 2026-11-29 before its first agent pull request
([M4 entry](build-log/m4-factory-slice.md),
[ADR-0025](adr/0025-the-agent-layer-is-not-pursued.md)). The record uses
them, so they are kept here.

**Change class.** A kind of diff, such as a dependency bump. In the design,
trust attaches to a class, never to an agent
([ADR-0007](adr/0007-autonomy-ladder.md)). M4's class was a Go-module bump
on `svc-hello`: `go.mod` and `go.sum`, CI-only
([ADR-0024](adr/0024-the-ladder-on-one-ci-only-change-class.md) §1).

**Ladder, rung.** In the design, the autonomy ladder places each change
class on a rung: L0 a human writes it; L1 an agent writes and a human
approves; L2 the agent merges and the team is told; L3 the agent merges
silently ([ADR-0007](adr/0007-autonomy-ladder.md)). In the M4 design a rung
was the approval count of one ruleset entry, and L3 was a definition only
([ADR-0024](adr/0024-the-ladder-on-one-ci-only-change-class.md) §3).

**Escape, promotion, demotion.** In the M4 design, an escape was a merged
change that turned out wrong: a failed test run after merge, or a revert a
person labels as for cause. Promotion from L1 to L2 was to follow 20 clean
merges in a row under a rule frozen in advance, and to be a person's act;
any escape was to return the class to L1 automatically
([ADR-0024](adr/0024-the-ladder-on-one-ci-only-change-class.md) §8–§9).

**Listed human.** The one human GitHub login named in M4's class file: the
only person whose approvals and labels the M4 controls counted. It is the
maintainer's second account, not a second person
([ADR-0024](adr/0024-the-ladder-on-one-ci-only-change-class.md) §8).
