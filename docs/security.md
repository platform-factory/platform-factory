# Who can change what?

The Orders team wants to release a private API to development. A developer can write the handler, ask a coding agent to add tests and propose a release. The workload interface has no option to create a VM, deploy a cloud function or change the shared network. The platform team can keep those permissions out of developer accounts. A mistake in a release request then has fewer ways to affect shared infrastructure.

Think of choosing a destination in a Waymo. You decide where to go and let the service handle the steering. That only works inside a clearly defined service area. In Platform Factory, **the boundary is the kind of change**. Deploying a reviewed image to development is one trip. Opening the API to the internet is another.

## A small front door for infrastructure

Kubernetes gives the platform a common place to check workloads. The controls come from scoped permissions, admission rules and network policy. They only cover the paths that enforce them. A separate cloud administrator credential would still let its holder make changes outside this process.

In a checkout of [platform-domains](https://github.com/platform-factory/platform-domains), a developer or agent can preview the same request.

```sh
./pf workload create orders-api --domain orders --profile http --dry-run
```

The preview shows the registration a reviewer would see. It creates no repository, credentials or running service. This local example selects the HTTP profile. Publishing an image and choosing it for an environment are separate decisions.

| What the team asks for | Where the platform sets the limit |
|---|---|
| “Run this API in development.” | [Management](https://github.com/platform-factory/platform-management) supplies the approved domain and project. The [Argo CD project](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/releases.yaml) limits the API to its source repository, the local `orders` namespace and two resource types, Deployment and Service. |
| “Use this build.” | The [release selection](https://github.com/platform-factory/platform-config/tree/main/fleet/dev) pins the Git revision and image digest. [Kubernetes admission](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/admission.yaml) rejects a Deployment with a different image or service account. |
| “Give it an address.” | Admission permits an internal `ClusterIP` Service. [Namespace policy](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/domains.yaml) sets the NodePort and load balancer quotas to zero. Network policies deny traffic by default and allow specific exceptions such as DNS. A caller still needs an allowed network path. |
| “Let the API read receipts.” | [Data request checks](https://github.com/platform-factory/platform-domains/tree/main/resources) compare named consumers with the domain registration. These checks run offline. A domain owner reviews the request and a trusted operator applies and verifies the grant. |

## Keep people, agents and workloads separate

An existing [Google Group](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) can give the team cluster discovery, project monitoring and read access to workloads and logs in Orders. That mapping grants no deployment rights, Secret reads or access to application data. The API runs under its own service account.

Give a coding agent only the credentials needed for its task. An agent using an administrator’s session inherits that authority. Keep provisioning credentials outside the coding environment. Review inherited permissions separately, and keep sensitive data out of logs.

## Review releases and their origin

The shared configuration branch requires the [render and refuse check](https://github.com/platform-factory/platform-config/pull/70) on an up-to-date pull request. Independent approval remains open. The [first signed build](https://github.com/platform-factory/hello-world/actions/runs/49190844726) verified against the expected source and pinned reusable workflow. A deliberately wrong source was rejected. Earlier deployed digests do not gain provenance retroactively. The cluster checks the selected digest. Signature verification remains a separate release step.

## Enterprise policy design

The following decisions describe the intended enterprise design. The pilot has yet to implement this policy service or demonstrate independent approvals.

- A dedicated `platform-policies` repository would hold the enterprise rules. The initial design assumes no external governance integration.
- A domain team could promote a compliant production release with independent peer approval. The enterprise would define high-risk changes and when a separate release authority must approve the exact digest and configuration.
- An exception would require a justification, designated risk owner approval and an expiry time. At expiry the exception would lapse automatically. The default for an existing affected workload would be to flag noncompliance and notify the owner. An enterprise could set a stricter response for a particular policy.

GitHub team ownership and Google Group access require separate checks. A code owner assignment alone gives no cloud permissions. The scope of developer access to workload secrets remains an open design decision.

## When a request falls outside the rules

If the API needs a public route, open a separate request with the platform and security teams. Identify the intended callers, authentication requirements and rollback plan. Keep the endpoint private while reviewers decide. The Orders team still owns application security, including whether a caller can see a particular order. A release flag alone cannot establish who approved a change.

The [private trial](build-log/development-pilot.md) used a platform-owned Hello World service. The cluster rejected an unapproved image. Development rolled back while staging kept its original pod. Independent registration approval, real group membership and production traffic still need verification. Workloads sharing a namespace rely on trusted review and a shared controller.

Before automating another kind of change, test what gets denied, record operator interventions and demonstrate recovery. Expand that authority only after review. If a control fails, stop automatic delivery for that class of change and restore it after the fix is verified. This is an operating recommendation. The preview does not automate that decision.

[Platform Factory](../README.md) · [Cluster layout](diagrams/management.md) · [Release walkthrough](design/workload-delivery.md)
