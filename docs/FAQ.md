# Questions a reader asks

Ten questions, answered on 2026-11-28 from the files in the organisation's
repositories. The project's own words, such as claim, grade, ceiling and
milestone, are in the [glossary](GLOSSARY.md). The
[approval-boundary diagram](diagrams/approval-boundary.md) draws where a
change lives and who approves it.

## 1. Who is this for, and at what size does it start to pay?

It is for platform engineers and architects at the point where several teams
ship through one platform and some of their changes need an approver outside
the team (the [README](../README.md)'s opening). The rule it rests on,
[ADR-0001](adr/0001-repo-boundary-is-approval-boundary.md), keeps everything
a team ships in the team's own repo and moves a change to a central repo only
when its approver is someone other than that team. So if nobody outside the
team approves anything, the rule puts everything in one repo, and a single
team should keep one. By the same rule, a change can leave the team's repo
only when its approver is outside the team, such as security's review of an
external route. Nothing here measures when that saves anyone time or money.

## 2. Can I install it or run it?

No. It is one maintainer's reference build on one cloud (Google Cloud), and
the cluster is torn down between sessions on purpose, so there is usually
nothing live. No stand-up by anyone else is recorded here, and none from an
empty account has been timed
([TRY-IT](TRY-IT.md#standing-it-up-on-gcp-what-it-takes-and-what-it-costs)).
Its values are tied to one environment: platform-config's
[`environments/reference.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/environments/reference.yaml)
names one GCP project, one Google Workspace domain and one network. What does
run on a laptop, with Docker and no cloud account, is the pull-request checks,
the chart renders and the test suites in [TRY-IT](TRY-IT.md). The admission
rules, which refuse things inside the cluster, do not run offline.

## 3. What can I take without adopting it?

The rule itself, on one page:
[ADR-0001](adr/0001-repo-boundary-is-approval-boundary.md). The
[Surprises](build-log/m3-approval-boundary.md#surprises) in the build log of
milestone M3 (the one that built the approval boundary), which record what
broke and why, such as a pull request that switches off the required check
judging it. [LESSONS](LESSONS.md) gives eleven of those as one paragraph each,
with links to the files. And a few files that make sense on their own; their
names, label keys and API groups are this build's, so they need changing
before use:

- platform-config
  [`kyverno/policies/deny-raw-cloud-resources.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/kyverno/policies/deny-raw-cloud-resources.yaml):
  a Kyverno policy that refuses cloud resources made with `kubectl` in a
  tenant namespace. Its comment at
  [lines 112 to 119](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/kyverno/policies/deny-raw-cloud-resources.yaml#L112-L119)
  explains why `allowExistingViolations` must be false: left at its default,
  a deny with no conditions let every update through.
- platform-config
  [`kyverno/policies/deny-edge-objects.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/kyverno/policies/deny-edge-objects.yaml):
  refuses a Service of type LoadBalancer or NodePort, and an Ingress or
  Gateway API object a team makes itself, with a header saying who is exempt
  and why.
- platform-config
  [`charts/system/templates/argocd.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/charts/system/templates/argocd.yaml#L32-L83):
  the tenant's Argo CD project, whose blacklist keeps cloud resources, Argo CD
  objects, RBAC, quotas, policy and edge kinds out of a team's own manifests,
  each entry with its reason.
- edge-config
  [`.github/workflows/check.yml`](https://github.com/platform-factory/edge-config/blob/b1c3f99dd82f/.github/workflows/check.yml#L49-L56)
  and
  [`scripts/check_routes.py`](https://github.com/platform-factory/edge-config/blob/b1c3f99dd82f/scripts/check_routes.py):
  a route check that first proves it refuses every known-bad fixture, then
  checks the real files.

## 4. AI agents built and graded this. Why should I believe the grades?

You should not treat them as an outside check. The README's
[How this was built](../README.md#how-this-was-built) says that Claude Code
sessions, under the maintainer's direction, wrote much of the code and the
documents, ran the tests and graded the claims; its
[Status](../README.md#status-2026-11-28) section calls the grades
self-awarded. What you can re-test without trusting the author: the dates
GitHub records ([question 6](#6-was-it-really-registered-in-advance)), the
pull-request checks in [TRY-IT](TRY-IT.md), and each repo's CODEOWNERS file
and live branch rules, which
`gh api repos/platform-factory/<repo>/rules/branches/main` prints. Since
milestone M3, a test that cannot tell one grade from a better one gets
a ceiling, the highest grade it can get, written down before the run; one
person standing on both sides of a rule is one such case.
[ADR-0020](adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md)
says a ceiling is never raised afterwards. That limits how generous a grade
can be; it does not make the grader independent.

## 5. One person holds every role. What does that leave?

The README's [What this does not show](../README.md#what-this-does-not-show)
starts with separated duties: the few approvals GitHub requires are given by
the same person, and the one human reviewer in the agent experiment (M4) is
the maintainer's second GitHub account, not a second person. So the build can
show that GitHub enforces a path-scoped review rule. The build log of M3, the
milestone that built the approval boundary, also records
[33 attempts](build-log/m3-approval-boundary.md#data) to expose a service or
make a cloud resource outside the platform's charts, by `kubectl` and through
a service's own repo; none was admitted, and its table says whether
Kubernetes RBAC, the tenant's Argo CD project or Kyverno refused each. It
cannot show that a second person
read or approved anything. The README adds that the cluster does not check
that a merged change was approved, and that platform-config, which holds the
admission policies, requires no approval.

## 6. Was it really registered in advance?

Partly, and the README's
[What "pre-registered" means here](../README.md#what-pre-registered-means-here)
says how far. M3, the approval-boundary milestone, can be checked to the
minute by GitHub's clock: the note fixing how each claim would be tested
merged, and a GitHub release of it was made, before the first M3 build
command. M4, the agent experiment, can be checked to the minute too, though a
prototype of its test queue ran locally before its release was tagged. M2b,
the swap to Config Connector, can be checked only to the day, from the dates
of its pull requests and first build commits. M1 and M2, the first two
milestones, cannot be checked from outside: their claims are dated
2026-07-31, but the earliest third-party copy of the register that
[issue #33](https://github.com/platform-factory/platform-factory-concept/issues/33)
found is from 2026-09-19, after both had closed, and the repo's commit ids
were rewritten before it moved to this organisation. One claim was not
registered in advance: it was added on 2026-08-06, five days into M1.

## 7. It is GCP-only. Does the design carry to another cloud?

[ADR-0017](https://github.com/platform-factory/platform-factory-concept/blob/840a93b4f122/docs/adr/0017-config-connector-engine-platform-rendered-forms.md#L664-L671)
argues that the arrangement would: a form in git, a recipe only the platform
may run, and a cloud controller behind it. Nothing here tests that. What a
tenant file becomes is mostly plain Kubernetes and Argo CD: a namespace, a
quota, a RoleBinding to Kubernetes' `admin` role, network policies (whose
allow rules name Google's load-balancer ranges and metadata server), an
Argo CD project and Applications; routes become Gateway API HTTPRoutes, and
the admission rules are Kyverno policies, though they name Config Connector's
API groups and GKE's kinds. The cloud side is Config Connector and GCP:
Cloud SQL objects for a database a service asks for in its `claims.yaml`, a
service account and an Artifact Registry repository per tenant, GKE's Gateway
classes with a `GCPBackendPolicy` for Cloud Armor, the Terraform in
`platform-bootstrap`, and the custom roles in `platform-roles`. ADR-0017
names ACK on AWS and ASO on Azure as the equivalent controllers, with charts
per cloud. Which of these parts would carry over is this page's reading of
the files, not the ADR's, and the Google-specific lines in the first group
would need replacing too.

## 8. How is the agent part different from an auto-merge rule for a dependency bot, or from letting an AI reviewer's approval count?

A person switches an auto-merge rule on, and it stays on until a person
switches it off. The agent experiment's design (milestone M4,
[ADR-0024](adr/0024-the-ladder-on-one-ci-only-change-class.md)) covers one
class of change, a Go-module bump on one service, for which GitHub requires
one human approval. After 20 clean merges in a row, a count fixed before the
run, a person lowers that to none; the design also allows at most two such
drops that are not earned, recorded as test fixtures. The requirement goes
back to one automatically after a failed test run on a merged change, or
after a revert a person labels as for cause, before anyone decides why. No AI
reviewer's approval counts: only the `platform` team can approve, its one
member for the run is the maintainer's second account, and four seeded pull
requests, whose summaries misreport a correct change, test whether that
reviewer notices. All of this is built and pre-registered and has not run, so
there is no result.
At least one other team has described an earned-merge system by class of
change: the talk "Progressive Delivery for Trust: How Agents Earn the Right to
Merge" (KubeCon + CloudNativeCon North America, 2026-11-11) describes a merge
right for one narrow class of change, granted after a fixed count of clean
merges and suspended automatically on a revert.

## 9. Why are four repositories closed to outside pull requests and issues, and why does one workflow show red?

The agent experiment (milestone M4, built and not yet run) measures what
happens in `svc-hello`, `factory-controls`, `platform-knowledge` and
`m4-probe`. A dated correction to its test plan, number 15 at the end of
[M4's readiness note](build-log/claims-register.md#m4-readiness-note-2026-11-11),
says that until the experiment's build-log entry, with its results, is on
`main`, a pull request or issue there from anyone outside the project is
closed when first seen, without review, and no measure counts it, so that
nothing from outside changes the run. Comments there are not answered.
Feedback goes to the
[Discussions](https://github.com/platform-factory/platform-factory-concept/discussions)
here, where feedback about the experiment is logged and answered when it
closes, and security reports go through private vulnerability reporting. The
red workflow is the escape detector, `detector.yml` in `factory-controls`: on
2026-11-28 its five latest runs, all scheduled, from 2026-11-27 13:50Z to
2026-11-28 20:51Z, all ended in failure, and the newest one's log shows
GitHub answering 404 Not Found when the workflow looks up its GitHub App's
installation. The controls repo's runbook (`docs/RUNBOOK.md`) says the
detector fails at that step until the run's set-up installs the experiment's
two GitHub Apps on `svc-hello`, and correction 15 records that neither App
was installed when it was written.

## 10. Is anything sold?

No. The maintainer's statement of 2026-11-28 is that nothing related to this
project is sold. Everything in the organisation's repositories is under the
Apache-2.0 licence ([LICENSE](../LICENSE), [NOTICE](../NOTICE)).
