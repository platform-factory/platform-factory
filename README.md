# Platform Factory

Platform Factory is an opinionated reference architecture for an engineering environment. It connects infrastructure, CI/CD, monitoring and access so teams can build and operate containerised workloads on Kubernetes.

When a team starts a second service, which decisions should it have to make again? Here the platform team owns the cluster, network and deployment rules. Each domain gets a namespace and a cloud project per environment. Developers keep code, resource requests and release settings with their workload.

## Development pilot

[Follow the management and workload clusters](docs/diagrams/management.md) from a Terraform bootstrap to the [Hello World test](https://github.com/platform-factory/hello-world). The pilot targets one private development workload on Google Cloud. Production readiness and independent team approval remain open. [ADR-0026](docs/adr/0026-management-and-domain-boundaries.md) records the decision and the [claims register](docs/build-log/claims-register.md) tracks what has been tested.

Ronak Patel maintains the project. [How this was built](#how-this-was-built) describes the tools, authorship and limits of the evaluation.

## Earlier single-cluster build

The original build tested where one team's authority ends and another's begins. The examples, milestone results and setup notes below describe that build.

## Start here

- The rule on one page: [ADR-0001](docs/adr/0001-repo-boundary-is-approval-boundary.md),
  and [a diagram](docs/diagrams/approval-boundary.md) of where a change lives
  and who approves it.
- Eleven things that broke in the build and what fixed them, each one
  paragraph with a link to the file: [docs/LESSONS.md](docs/LESSONS.md). None
  needs the rest of the project.
- Run its pull-request checks on a laptop, with Docker and no cloud account:
  [docs/TRY-IT.md](docs/TRY-IT.md). The admission rules do not run offline.
- Questions a reader asks, such as whether it can be installed and why the
  grades should be believed: [docs/FAQ.md](docs/FAQ.md).
- Say where it is wrong: [Feedback](#feedback).

## The pattern in five sentences

1. **Git is the source of truth; Kubernetes is the control plane.** Terraform
   bootstraps what the control plane cannot create, at a declared boundary.
2. **The repo boundary is the approval boundary.** A change leaves the team's
   repo only when its approver is someone else.
3. **Developers declare intent in their own repo.** A `claims.yaml` beside
   the service's code asks for a database; the platform renders it into
   Config Connector resources through its own Helm charts, and a closed schema
   and admission policy hold the guardrails (ADR-0017).
4. **The edge is config.** A route is a file in `edge-config`; its folder
   decides its review (security approves `external/`), and the cluster
   refuses a route a team makes itself.
5. **Knowledge is treated like code.** One release-pinned skill and a check
   that flags it stale were built for the agent work that was dropped; they
   are kept as a record. The question bank is designed, not built.

## How this was built

One maintainer, with AI coding agents: Claude Code sessions, under his
direction, wrote much of the code and the documents (the design docs, the
ADRs and the claims register among them), ran the tests and graded the
claims. The build logs call such a session "the maintainer's delegate". On
2026-11-28 at 21:00 UTC, 259 of 274 non-merge commits on the
default branches of the org's 14 repos carried a trailer naming a Claude
model as co-author (counted with `git log --format=%B` and a case-insensitive
search for `Co-Authored-By:` followed by a Claude model name). The sessions
use the maintainer's GitHub account, and since 2026-11-28 a session also
merges pull requests on his instruction, so the history does not separate
his acts from theirs. A separate model instance re-checked M3's grades. The
maintainer also has a second GitHub account, `vishdev-ai`; it is not a
second person.

That account's name is on commits too. On 2026-11-28,
`git log --no-merges --format='%an|%cn'` shows it as author of 52 commits in
11 of the 14 repos. 49 of them, dated 2026-10-27 to 2026-11-12 UTC, show it
as committer too and carry a Claude trailer, so the git identity they were
made with was that account's in those weeks. GitHub shows 48 of these in pull
requests the owner account opened and merged; the 49th is `m4-probe`'s copy
of an `svc-hello` commit. They include the M3 and M4 pre-registration commits
and the M2b and M3 close commits. The other three are `.github`'s first
commits, on 2026-09-21, with no Claude trailer and no pull request; GitHub
records the first as made on github.com by that account. These counts are of
the commits as they stood on GitHub on 2026-11-28.

So nothing here shows separated duties or independent review. Where one
person on both sides of a rule limits what a test can show, the highest grade
it could get (a ceiling) was fixed before the run
([ADR-0020](docs/adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md)).

## What this does not show

As of 2026-11-29:

- **Separated duties.** Outside `factory-controls` and `m4-probe`, two of the
  repos that record the dropped agent work, only `edge-config`'s `external/**`
  and `.github/**` require an approval, and the same person gives it.
- **An admission rule behind every review rule.** The cluster refuses a route
  or cloud resource a team makes itself. It does not check that a merged
  change was approved, so those two approval rules rest on GitHub alone.
  `platform-config`, which holds the admission policies and the mapping from
  a route's folder to its exposure, requires no approval and no passing
  check, so either can change with no security review. `platform-roles`'
  CODEOWNERS asks for security's approval and says it is "Declared, not yet
  enforced".
- **A portable engine.** It is GCP-only. ADR-0017 argues the arrangement would
  carry to another cloud; nothing here tests that.
- **A running system.** The cluster is torn down between sessions on purpose.
- **Hostile-tenant isolation.** Tenants are separated against accidents, not
  attackers ([tenant model](docs/design/platform-pattern.md#the-tenant-model),
  written 2026-09-23, before M3 tested isolation).
- **An agent layer.** One was designed and dropped on 2026-11-29 before it
  was switched on: its controls were built and probed on a throwaway
  repository, and no agent pull request was opened on the service it was to
  change ([M4 entry](docs/build-log/m4-factory-slice.md),
  [ADR-0025](docs/adr/0025-the-agent-layer-is-not-pursued.md)).
- **Raw evidence.** M2b's and M3's raw files hold IAM policies, and M4's
  hold organisation settings and account details; none is published, and the
  entries quote what they use.

## Status, 2026-11-29

| Milestone | When | Built | Grades |
|---|---|---|---|
| [M1 Spine](docs/build-log/m1-spine.md) | closed 2026-08-28 | Terraform layer 0, GKE, Argo CD; rebuilt between sessions | 3 HELD, 2 deferred |
| [M2 Paved road](docs/build-log/m2-paved-road.md) | closed 2026-09-17 | A tenant from one file; a database declared beside the Deployment | 2 HELD, 3 ADJUSTED, 1 not attempted |
| [M2b Engine swap](docs/build-log/m2b-engine-swap.md) | closed 2026-10-31 | Config Connector in place of Crossplane | 6 HELD, 1 ADJUSTED, 1 not run |
| [M3 Approval boundary](docs/build-log/m3-approval-boundary.md) | closed 2026-11-03 | A routes repo with security review, Kyverno admission rules, GKE Gateways | 2 HELD, 5 ADJUSTED, 1 PARTIAL, 1 NOT REACHED |
| [M4 Factory slice](docs/build-log/m4-factory-slice.md) | closed 2026-11-29, dropped before its first agent pull request | Controls for an AI agent to earn merge rights on one change class ([ADR-0024](docs/adr/0024-the-ladder-on-one-ci-only-change-class.md)), built and probed; no agent pull request on `svc-hello` | 7 NOT REACHED, 1 PARTIAL |

The sessions that built it gave these grades
([how](#how-this-was-built)); they are self-awarded, not an outside check.
Of 34 claims, 32 are graded: 13 HELD (five scoped in the register), 9
ADJUSTED (held only after a design change), 2 PARTIAL, 8 NOT REACHED, none
WRONG, which is not a result to rely on. The other two are C-25 (its subject
was removed by ADR-0017) and C-32 (its test did not run)
([scoreboard](docs/build-log/claims-register.md#scoreboard),
[glossary](docs/GLOSSARY.md)). Five of M3's nine grades sit at their
ceiling.

## What "pre-registered" means here

Claims enter the append-only [register](docs/build-log/claims-register.md)
before a milestone's first build command, with one exception: C-23 was added
on 2026-08-06, five days into M1, and graded at M1's close. What you can check
without trusting the author:

- **M3, to the minute, by GitHub's clock.** The
  [readiness note](docs/GLOSSARY.md) merged at 2026-10-27 20:30Z (concept
  #39); the first M3 pull request, platform-bootstrap#30, was opened at
  20:35Z. The
  [GitHub release](https://github.com/platform-factory/platform-factory-concept/releases/tag/m3-preregistered)
  and the Software Heritage save request came at 2026-10-29 05:31Z, before
  the first M3 build command (a push at about 05:36Z) and seven minutes before
  edge-config#6, the first M3 pull request to merge, merged
  ([Archive](docs/build-log/m3-approval-boundary.md#archive)).
- **M4**, dropped before its first agent pull request: see its entry's
  [Readiness and provenance](docs/build-log/m4-factory-slice.md#readiness-and-provenance).
- **M2b, to the day:** GitHub dates its claims' pull requests 2026-09-23 and
  2026-09-24; its first build commits are dated 2026-09-27.
- **M1 and M2, not from outside:** the first 22 claims are dated 2026-07-31,
  but the earliest third-party copy of the register text that issue #33 found
  is from 2026-09-19, after both closed
  ([#33](https://github.com/platform-factory/platform-factory-concept/issues/33)).

## The repos

| Repo | Holds | State |
|---|---|---|
| [platform-factory-concept](https://github.com/platform-factory/platform-factory-concept) | Design, 25 ADRs, register, build logs | built |
| [platform-bootstrap](https://github.com/platform-factory/platform-bootstrap) | Terraform layer 0, rebuild script | built |
| [platform-config](https://github.com/platform-factory/platform-config) | Argo CD app-of-apps, platform charts, Kyverno policies | built |
| [platform-roles](https://github.com/platform-factory/platform-roles) | The engine's custom roles | built |
| [systems](https://github.com/platform-factory/systems) | One file per tenant | built |
| [edge-config](https://github.com/platform-factory/edge-config) | Every route | built |
| [svc-hello](https://github.com/platform-factory/svc-hello) | Example service | built |
| [svc-ledger](https://github.com/platform-factory/svc-ledger) | Second tenant | placeholder tenant |
| [svc-onboard](https://github.com/platform-factory/svc-onboard) | Third tenant, offboarded | placeholder tenant |
| [template-service](https://github.com/platform-factory/template-service) | Service template | scaffold |
| [platform-knowledge](https://github.com/platform-factory/platform-knowledge) | One skill and its freshness check, built for the dropped agent work | record, archived 2026-11-29 |
| [factory-controls](https://github.com/platform-factory/factory-controls) | Controls built for the dropped agent work | record, archived 2026-11-29 |
| [m4-probe](https://github.com/platform-factory/m4-probe) | Probes of those controls | record, archived 2026-11-29 |
| [.github](https://github.com/platform-factory/.github) | Org profile, ruleset records | org files |

## A reading path

About 34 minutes:
[glossary](docs/GLOSSARY.md) (5),
[the platform pattern](docs/design/platform-pattern.md) (9),
[ADR-0001](docs/adr/0001-repo-boundary-is-approval-boundary.md) and
[ADR-0008](docs/adr/0008-build-phase-is-a-preregistered-experiment.md) (3),
[ADR-0020](docs/adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md) (6),
[the scoreboard](docs/build-log/claims-register.md#scoreboard) (5),
[M3's grades](docs/build-log/m3-approval-boundary.md) and
[Surprises](docs/build-log/m3-approval-boundary.md#surprises) (6).
The rest is reference.

## Try it without a cloud account

[docs/TRY-IT.md](docs/TRY-IT.md) runs the repos' pull-request checks and
tests offline, not the admission rules. What a GCP build takes and costs,
measured and unmeasured, is set out
[near its end](docs/TRY-IT.md#standing-it-up-on-gcp-what-it-takes-and-what-it-costs);
no measured figure exists for the current configuration.

## Feedback

Use [Discussions](https://github.com/platform-factory/platform-factory-concept/discussions).
Three questions worth answering:

1. Take a change your team shipped last month: which repo would the rule put
   it in, and where does the rule give the wrong answer?
2. Which grade is too generous, and what test would you have registered?
3. Would your security team accept a folder plus an admission rule in place of
   a ticket?

Defects are issues on the repo concerned, or Discussions if that repo takes
no issues. Security reports go privately
([SECURITY.md](https://github.com/platform-factory/.github/blob/main/SECURITY.md)).
See [CONTRIBUTING.md](https://github.com/platform-factory/.github/blob/main/CONTRIBUTING.md).

## Citing and archives

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22848132.svg)](https://doi.org/10.5281/zenodo.22848132)

Cite [10.5281/zenodo.22848132](https://doi.org/10.5281/zenodo.22848132)
([CITATION.cff](CITATION.cff)). Zenodo holds one version, `m2-close`
(2026-09-19); the later releases are not on Zenodo.
[Software Heritage](https://archive.softwareheritage.org/) also archives this
repo; the M3 entry records the save made at `m3-preregistered`.

Until 2026-09-19 this repo was `github.com/thecloudgeek/platform-factory`.
Its commit dates survived the move; its commit ids were rewritten before it
([#33](https://github.com/platform-factory/platform-factory-concept/issues/33)).

## Provenance

A from-scratch, generic pattern: no client or employer code, config, or data.
It is not written for any one industry.

## License

Apache-2.0; keep the attribution in [NOTICE](NOTICE).
