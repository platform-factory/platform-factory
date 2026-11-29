# Lessons: what broke in the build, and what fixed it

These are things that broke, or nearly broke, in a reference build of a
developer platform on Google Cloud (GKE, Argo CD, Kyverno and Config
Connector), made by one maintainer with AI coding agents, each with the change
that fixed it or, where nothing did, what was decided. Each is one build's
observation, on one cluster or at the desk, at the versions and on the date
given, so re-test it on your own versions before you rely on it. Where a
paragraph says "review", no second person is meant. None of them needs the rest
of this project: each paragraph stands alone, with links pinned to a commit,
so the lines they cite stay put even where the file has changed on `main`
since. The fuller story, with times and error messages, is in the
[build logs](build-log/README.md).

## 1. A check is not evidence until it has been seen to fail

`edge-config` is the repository where each network route is one file, and a
script checks those files on every pull request. Before it checks the real
files, the job runs the script against 36 known-bad fixtures and 6 known-good
ones, and each bad fixture names the rule that must refuse it, so a fixture
refused for the wrong reason fails the job too. The check was not made a
required status check until it had failed on eight test pull requests, each
carrying one deliberate fault, and passed on four without one. Its first
failing run, caused by a fault in the workflow itself, was not counted.

- Where: the self-test in
  [`scripts/check_routes.py`](https://github.com/platform-factory/edge-config/blob/b1c3f99dd82f/scripts/check_routes.py#L192-L223),
  run before the real check in
  [`.github/workflows/check.yml`](https://github.com/platform-factory/edge-config/blob/b1c3f99dd82f/.github/workflows/check.yml#L49-L56);
  the story is in the build log of the approval-boundary milestone, in
  [the section on the route check](build-log/m3-approval-boundary.md#c-10--ci-can-hold-the-route-files).
- Observed: 2026-10-29, on GitHub Actions.
- Scope: general to CI checks; nothing in it is specific to Kubernetes.

## 2. A job that passes when its steps are skipped, or when nothing ran, proves nothing

A CI job meant to validate a team's database request fetched what it needed
with a secret, and skipped its work when the secret was missing. The secret was
never created, so in all 23 runs, on pull requests and on pushes, the job
printed a notice, skipped its fetch, install and validate steps, and reported
success. Two things to take from it: a job should fail, not skip, when
something it needs is missing; and the rule this project then wrote down, that
every check it relies on runs, in the same job, at least one input it has to
refuse, and fails when that input passes. The route check above also fails when
it finds no fixtures at all.

- Where: the build log of the paved-road milestone, which built the first
  tenant and its database, in the
  [post-close addendum of 2026-09-23](build-log/m2-paved-road.md#post-close-addendum-2026-09-23-the-pull-request-claim-check-never-validated-a-claim);
  the rule is decision 4 of
  [ADR-0019](adr/0019-a-file-change-deletes-no-tenant-by-itself.md); the
  empty-fixtures failure is in
  [`scripts/check_routes.py`](https://github.com/platform-factory/edge-config/blob/b1c3f99dd82f/scripts/check_routes.py#L202-L206).
- Observed: read on 2026-09-23, covering every run up to 2026-09-22, on
  GitHub Actions.
- Scope: general to CI jobs.

## 3. A pull request can edit the workflow behind its own required check

On the `pull_request` trigger, GitHub runs the workflow file as the pull
request has it, not as the default branch has it. So a test pull request that
replaced the check step in
`.github/workflows/check.yml` with `echo`, and added a route file the check
refuses, was shown by GitHub as clean and mergeable. The required review, by a
team named `security`, covered `external/` (the public routes) alone, and the
pull request did not touch it. It was not merged, and the fix, applied on
2026-11-11, adds `.github/**` to the files that need that review: reopened,
the pull request was shown as blocked, although its edited check still passed.
The build log names a second remedy, not adopted for this repository: make
the check an organisation "required workflow", run from a repository the pull
request cannot edit. A third was designed and built for this project's agent
experiment, milestone M4 (decision 5 of
[ADR-0024](adr/0024-the-ladder-on-one-ci-only-change-class.md)): a workflow on
the `pull_request_target` trigger, which runs from the default branch and
reads the pull request's files through the API as data, never checking out or
running its code. It ran on four of the build's own pull requests to
`svc-hello`, [#29](https://github.com/platform-factory/svc-hello/pull/29) to
[#32](https://github.com/platform-factory/svc-hello/pull/32) (2026-11-15 and
2026-11-16), and in probes on the throwaway repository `m4-probe`, once on a
pull request the agent App opened there
([m4-probe#36](https://github.com/platform-factory/m4-probe/pull/36)). It
never ran on an agent pull request to `svc-hello`: M4 was dropped on
2026-11-29, before its first agent pull request.

- Where: the trigger in
  [`.github/workflows/check.yml`](https://github.com/platform-factory/edge-config/blob/b1c3f99dd82f/.github/workflows/check.yml#L16-L21);
  the approval-boundary build log, in the sections on
  [the required review](build-log/m3-approval-boundary.md#c-09--the-flip-forces-review)
  and [the route check](build-log/m3-approval-boundary.md#c-10--ci-can-hold-the-route-files),
  [Surprises](build-log/m3-approval-boundary.md#surprises) (number 1), and the
  [addendum of 2026-11-11](build-log/m3-approval-boundary.md#post-close-addendum-2026-11-11-c-10s-guard-is-recorded).
- Observed: 2026-10-29; the fix recorded on 2026-11-11. GitHub rulesets and
  GitHub Actions.
- Scope: general to GitHub repositories whose required check comes from a
  workflow in the same repository, run on the `pull_request` trigger. With one
  person as both author and reviewer, the fix shows that GitHub enforces the
  review rule, not that a second person reads the change.

## 4. In a Kyverno policy, a partly wildcarded API group in a kind selector matched nothing

A Kyverno rule meant to refuse cloud resources made by hand named its kinds
with a wildcard group, `*.gcp.m.upbound.io` (the cloud engine was Crossplane
then). Kyverno wrote that string unchanged into the webhook's `apiGroups`, and
the Kubernetes API server does not expand wildcards there, so the rule matched
nothing: a database object applied by hand in a tenant namespace was admitted,
and created a real Cloud SQL instance. The AI agents that reviewed the policy
had marked the selector as verified, by reading Kyverno's source; a live test
showed otherwise. The fix lists the groups by name, and a concrete group with a
wildcard version and kind, such as `sql.cnrm.cloud.google.com/*/*`, does
expand.

- Where:
  [`kyverno/policies/deny-raw-cloud-resources.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/kyverno/policies/deny-raw-cloud-resources.yaml#L21-L28),
  with the groups listed at
  [lines 69 to 72](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/kyverno/policies/deny-raw-cloud-resources.yaml#L69-L72);
  the paved-road build log,
  [Surprises](build-log/m2-paved-road.md#surprises-running-list) (number 4).
- Observed: 2026-09-16 on GKE, Kyverno 1.19.1 (chart 3.9.1), `kyverno.io/v1`
  ClusterPolicy.
- Scope: general to Kyverno; nothing in it is specific to GKE.

## 5. An unconditioned Kyverno deny let every update through until `allowExistingViolations` was false

On an UPDATE, Kyverno judges the object as requested and as it was, and with
`allowExistingViolations` at its default of true it lets through an update to
an object that already broke the rule. A `deny` with no conditions refuses
every object, so every existing object counted as already refused and every
update was let through: a team member's `kubectl edit` of a database was
admitted, while create and delete were refused. Setting
`allowExistingViolations: false` closed it, and the chart check now fails any
unconditioned deny that does not say so. That fix then refused the garbage
collector's UPDATE that removes the finalizer an Argo CD prune leaves, so
pruned objects stuck in Terminating until the collector's identity was
exempted.

- Where:
  [`kyverno/policies/deny-raw-cloud-resources.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/kyverno/policies/deny-raw-cloud-resources.yaml#L99-L119),
  checked by
  [`scripts/check_charts.py`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/scripts/check_charts.py#L1240-L1260);
  the build log of the engine swap from Crossplane to Config Connector,
  [Surprises](build-log/m2b-engine-swap.md#surprises) (numbers 1 and 2).
- Observed: the admitted edit on 2026-10-06 in a local rehearsal; the stuck
  objects on 2026-10-19 on GKE. Kyverno 1.19.1 (chart 3.9.1), the version
  pinned at the time.
- Scope: general to Kyverno; nothing in it is specific to GKE.

## 6. Without three settings, one merge can make an Argo CD ApplicationSet delete every tenant

By default an Argo CD ApplicationSet deletes an Application when its file
disappears, even when the generator suddenly finds no files at all, so one
merge that removed the ApplicationSet's file, or renamed the tenants' folder,
could delete every tenant. Three settings on the ApplicationSet stop that:
`applicationsSync: create-update`, the sync options `Prune=false,Delete=false`,
and its own resources finalizer; a fourth, `Prune=false` on each tenant's
Namespace, stops a chart change deleting it. In a local rehearsal, removing,
renaming and `kubectl delete`-ing the ApplicationSet, and renaming the folder,
deleted nothing, and offboarding one tenant took a person's
`argocd app delete`. One case is not covered: editing the name inside a tenant
file, without renaming the file, deleted the old tenant's Applications and its
Config Connector objects, though its namespace stayed.

- Where:
  [`apps/systems.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/apps/systems.yaml#L39-L43)
  and
  [lines 59 to 60](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/apps/systems.yaml#L59-L60);
  the engine-swap build log,
  [the section on removed and renamed files](build-log/m2b-engine-swap.md#c-33--a-removed-renamed-or-broken-file-deletes-no-tenant-by-itself-a-kyverno-outage-recovers-with-one-manual-sync-per-failed-application),
  cases (a), (b) and (x).
- Observed: 2026-10-27, Argo CD v3.4.6 on k3d v5.8.3 (k3s v1.33.6).
- Scope: general to Argo CD; nothing in it is specific to GKE.

## 7. Put the platform's own facts where a team's file cannot override them

Helm merges value files in order and the last one wins, Argo CD puts
`helm.valuesObject` above every value file, and a values schema sees the merged
result, so it cannot tell which file supplied a key. The first draft of one
decision listed the environment's facts first and the team's file second,
which would have let a team's file replace the cloud project, the network or
the image registry. The platform now lists the team's file first and its own
facts last, and writes the keys a team must not set into `valuesObject`.
Rendered with a team file that set the project, and again with one that set
the tier, the output was byte-identical to the render without them.

- Where: the order of value files in
  [`apps/systems.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/apps/systems.yaml#L83-L89),
  and `valuesObject` in
  [`apps/edge-routes.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/apps/edge-routes.yaml#L117-L127);
  the near miss is in decision 4 of
  [ADR-0017](adr/0017-config-connector-engine-platform-rendered-forms.md); the
  render test is in the engine-swap build log,
  [the section on guardrails](build-log/m2b-engine-swap.md#c-28--guardrails-replace-review-without-a-custom-api),
  part (b2).
- Observed: the draft in September 2026; the render on 2026-10-29 with Helm
  3.19.4, offline, with the values passed in the order Argo CD v3.4.6
  documents. It was not compared on a cluster.
- Scope: general to Argo CD with Helm.

## 8. An Argo CD AppProject deny list missed one tool's second API group, and an absent allow list allows everything

Each tenant's AppProject lets its Application sync from its own repository into
its own namespace, and a deny list (`namespaceResourceBlacklist`) refuses the
kinds that belong to the platform. Two traps, read from Argo CD's source: a
`namespaceResourceWhitelist` that is absent allows every namespaced kind, while
one written as `[]` allows none; a `clusterResourceWhitelist` that is absent
allows no cluster-scoped kind. The deny list first named `kyverno.io` and
missed `policies.kyverno.io`, the group of Kyverno's newer policy kinds, so a
tenant's repository was not stopped from carrying admission policy; a review
found it, and no test had. In a later test, nine forbidden objects in one
commit were all refused by the project, and because Argo CD checks a whole sync
before it applies any of it, the two Services in the same commit were never
sent and had to be tested again on their own.

- Where: the traps in
  [`charts/system/templates/argocd.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/charts/system/templates/argocd.yaml#L10-L15)
  and the deny list at
  [lines 32 to 83](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/charts/system/templates/argocd.yaml#L32-L83);
  the engine-swap build log,
  [Surprises](build-log/m2b-engine-swap.md#surprises) (number 14), and the
  approval-boundary build log, in
  [the section on the other doors to the edge](build-log/m3-approval-boundary.md#c-11--every-other-door-to-the-edge-is-refused).
- Observed: the missing group on 2026-10-23, by review; the nine refusals on
  2026-10-31 on GKE. Argo CD v3.4.6.
- Scope: general to Argo CD. The `*.cnrm.cloud.google.com` and
  `networking.gke.io` entries are specific to GKE and Config Connector.

## 9. A default-deny network policy hid a DNS gap that a restarted pod showed

A default-deny NetworkPolicy went into every tenant namespace, with an allow
list that let DNS reach `kube-dns`. On this cluster a pod's lookups are
answered by NodeLocal DNSCache, the `node-local-dns` pod on its node, so every
name lookup failed. A pod that was already running kept serving, because its
connections were already open, and that hid the gap: a restarted pod and a new
Job failed for about fifteen minutes, until the fix. The fix allows UDP and TCP
53 to `node-local-dns` as well, and the chart check has a test case that
removes the rule and must fail.

- Where:
  [`charts/system/templates/networkpolicy.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/charts/system/templates/networkpolicy.yaml#L55-L83);
  the approval-boundary build log,
  [the section on tenant isolation](build-log/m3-approval-boundary.md#c-34--tenant-namespaces-are-isolated-by-default)
  and [Surprises](build-log/m3-approval-boundary.md#surprises) (number 3).
- Observed: 2026-10-31, 16:22 to 16:38 UTC, GKE Standard with Dataplane V2,
  Kubernetes 1.36.
- Scope: specific to clusters where pods resolve through NodeLocal DNSCache,
  as this GKE cluster did. Testing a network policy with a fresh pod, not a
  running one, is general.

## 10. Fail-closed admission stranded a Gateway on one webhook timeout

A Kyverno policy that stops teams making their own load balancers and routes
is set to `failurePolicy: Fail`, and its webhook is registered for the Gateway
API kinds the policy names, although the policy judges tenant namespaces
alone. Three minutes after Kyverno started, one call from GKE's Gateway
controller, adding its finalizer to the platform's external Gateway, timed out
and was refused, and the controller did not try again: the
Gateway sat at "Waiting for controller" for 48 minutes, and the later Argo CD
sync wave never ran. An annotation did nothing; deleting the Gateway, which
Argo CD put back in two seconds, recovered it. It was accepted, not fixed,
with two remedies left open: scoping the webhooks to tenant namespaces, or a
check in the start-up script that reports a Gateway still waiting after a
fixed time.

- Where:
  [`kyverno/policies/deny-edge-objects.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/kyverno/policies/deny-edge-objects.yaml#L62-L67);
  the approval-boundary build log,
  [Surprises](build-log/m3-approval-boundary.md#surprises) (number 5), and
  decision 3 of [ADR-0023](adr/0023-what-the-m3-build-changed.md).
- Observed: 2026-11-03, 17:30 UTC, Kyverno 1.19.2 (chart 3.9.2) on GKE.
- Scope: the stranding was observed with GKE's Gateway controller, which did
  not retry within 48 minutes after its finalizer update was refused. That a
  fail-closed webhook can block the platform's own objects, as well as
  tenants', is general.

## 11. An operator or chart you install can widen the namespace `admin` role by aggregation

Config Connector installs a ClusterRole, `cnrm-admin`, labelled to aggregate
into Kubernetes' built-in `admin` and `edit`, with read and write verbs on
every resource in its 164 API groups, so a team bound to `admin` in its
namespace can create, edit and delete cloud resources there with `kubectl`.
The first draft of the design hoped `admin` would carry no such verbs; reading
the role refuted it, and a Kyverno policy now refuses those writes. Kyverno's
own chart did the same by default for its namespaced policy kinds, until
`rbac.roles.aggregate.admin` was set to false. On the cluster, a request made
as the team to create a cloud resource got past RBAC and was refused by
Kyverno.

- Where:
  [`charts/system/templates/access.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/charts/system/templates/access.yaml#L13-L16)
  and
  [`apps/kyverno.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/apps/kyverno.yaml#L137-L151);
  the engine-swap build log,
  [Surprises](build-log/m2b-engine-swap.md#surprises) (number 14), and the
  approval-boundary build log, in
  [the section on the other doors to the edge](build-log/m3-approval-boundary.md#c-11--every-other-door-to-the-edge-is-refused).
- Observed: `cnrm-admin` read from Config Connector 1.156.0 in September 2026;
  Kyverno's default found by review on 2026-10-23, at Kyverno 1.19.1; the
  refusal on 2026-10-31 on GKE.
- Scope: `cnrm-admin` is specific to Config Connector. Checking what
  aggregates into `admin` after installing any operator or chart is general.

---

If a lesson is wrong, or no longer holds at a later version, say so in this
repository's
[Discussions](https://github.com/platform-factory/platform-factory-concept/discussions).
