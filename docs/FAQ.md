# Platform Factory FAQ

Use this guide to evaluate the [architecture](../README.md#start-here), try the Google Cloud example and decide what your organisation would need to operate it.

## 1. Who is Platform Factory for?

It’s for engineering organisations that want a consistent way to take services from development to production. A platform team can share deployment tooling, access controls and monitoring conventions across many services. Each product team still owns its code, infrastructure requests and day-to-day operations.

Start with the decisions your teams repeat today. The project hasn’t measured a team-size threshold or a return on investment.

### Do I need .NET?

No. [Run the Python example](TRY-IT.md#run-the-python-demo) using only the standard library. The [container profiles](design/workload-delivery.md#bring-your-own-container) let you choose an application language. The local registration tool itself uses Python and PyYAML. The private pilot uses a separate .NET service.

## 2. Can I install it or run it?

Start with the [local registration trial](TRY-IT.md#try-a-domain-registration). It creates disposable repositories on your laptop. The [Google Cloud pilot](build-log/development-pilot.md) used a management cluster, an operator with permission to establish trust and billing, and separate development and staging clusters. See the [management prerequisites](https://github.com/platform-factory/platform-bootstrap/tree/main/management) before planning a deployment.

The [draft setup guide](https://github.com/platform-factory/platform-bootstrap/blob/main/docs/STAND-UP.md) and [M5 test](build-log/claims-register.md#m5--stand-up-from-empty) concern the earlier single-cluster installation. Its teardown script must never target management.

## 3. What can I reuse, and what would I need for production?

The [Hello World release](design/workload-delivery.md) shows how to pin both the workload revision and its scanned image. Development and staging use separate release files. Each approved domain shares a namespace across its workloads within an environment. Production has [run Hello World](build-log/live-run.md) since 27 December 2026.

The [development rollback](design/workload-delivery.md#a-release-and-rollback-in-development) restored a stateless service. Before taking production traffic, establish independent review, test recovery with real application state, and decide how to store telemetry and notify responders. The pilot’s [private traffic tests](build-log/README.md#private-traffic-experiments) use test identities. They grant no public exposure.

The [earlier Go service](https://github.com/platform-factory/svc-hello) demonstrates Cloud SQL and a [restart alert](build-log/m3-approval-boundary.md#c-12--the-spine-joins-an-alert-to-a-team-and-a-repo). Its manual image publishing and the policies below belong to that single-cluster example.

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

## 4. How can I check the results?

The [pilot log](build-log/development-pilot.md) distinguishes public workflow runs from private cluster observations. The [evidence guide](build-log/README.md#management-and-domain-trial) maps them to C-36 through C-40. The [methodology](../README.md#how-this-was-built) explains why these grades lack independent review.

Compare a prediction in the [register](build-log/claims-register.md) with the corresponding build log. You can [repeat the local checks](TRY-IT.md) and [check which dates GitHub confirms](#6-was-it-really-registered-in-advance). From M3 onward, the project also [limited the grade](adr/0020-a-failed-test-is-graded-without-abandoning-the-design.md) when a test could only answer part of the question.

## 5. Did another person approve the public route?

No. Hello World got a [public address](build-log/live-run.md#the-public-address) on 27 December 2026 and now sits [behind a sign-in page](build-log/sign-in-page.md). One person wrote and merged those changes, and the rule that asks for a second approver is switched off. In the earlier single-cluster example, GitHub marked [the route change](https://github.com/platform-factory/edge-config/pull/7) as blocked. The [ruleset record](https://github.com/platform-factory/.github/blob/main/rulesets/README.md) shows that the owner lifted the requirement for ten seconds to merge it. The maintainer held both the author and reviewer roles.

The cluster tests answered a separate question. The [M3 log](build-log/m3-approval-boundary.md#data) records 33 attempts to expose services or create cloud resources outside the platform’s templates. All 33 failed. The cluster doesn’t check whether anyone reviewed the pull request.

## 6. Was it really registered in advance?

The [registration timeline](archive/README.md#evidence-and-dates) explains what you can verify. C-23 was added five days into M1. The earliest external copy found for M1 and M2 dates from after both milestones closed. GitHub records give stronger evidence for M2b and M3.

The [M4 log](build-log/m4-factory-slice.md#readiness-and-provenance) records its own timeline. For M5, the [setup instructions predate the claim](build-log/claims-register.md#m5-registration-note-2026-12-01).

## 7. Can I apply this architecture on AWS?

The design could use AWS Controllers for Kubernetes (ACK). The public Google Cloud example uses Config Connector. The common idea is that the service team describes what it needs and the platform translates that request into cloud resources.

An AWS implementation needs its own identity, network, database and gateway configuration. [ADR-0017](adr/0017-config-connector-engine-platform-rendered-forms.md#consequences) explains the design. This repository doesn’t include the AWS implementation or its test results.

## 8. Can an agent earn permission to merge changes?

A developer can use a coding agent to [prepare a registration](design/workload-delivery.md#register-a-workload) under the same review rules. The project explored autonomous merging in [M4](build-log/m4-factory-slice.md). The maintainer tested controls in a separate repository and [ended the experiment](adr/0025-the-agent-layer-is-not-pursued.md) on 29 November 2026, before the first agent pull request on `svc-hello`. The reference platform offers no such feature.

## 9. How is the project licensed?

Platform Factory publishes its code and documentation under the [Apache 2.0 licence](../LICENSE). See [NOTICE](../NOTICE) for attribution and [CITATION.cff](../CITATION.cff) for citation details.

## 10. Does this contain code from an employer or a client?

No. It is a from-scratch, generic pattern: no client or employer code, config, or data. It is not built for any one industry. Any business that ships software could use it.
