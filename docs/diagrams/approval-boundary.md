# The approval boundary: where a change lives and who approves it

> **Earlier single-cluster example.** For the Orders domain and Hello World, see [management and workload clusters](management.md) and [how a release is selected](../design/workload-delivery.md).

As of 2026-11-28. Solid arrows are the paths a change takes to the cluster;
dotted arrows are a team trying to make a route or a raw cloud resource
itself, and what refuses it. "By design" is what
[ADR-0001](../adr/0001-repo-boundary-is-approval-boundary.md) says, and what
the CODEOWNERS files of edge-config and systems say; "GitHub requires" is what
the repo's ruleset enforces.

```mermaid
graph TD
  T["A team's change"]
  SVC["The service's own repo: code, k8s/ manifests, and claims.yaml, which asks for a database"]
  SYS["systems repo: one file per tenant"]
  EDGE["edge-config repo: one file per route, and the route files check must pass"]
  A1["By design, in ADR-0001, the team approves. GitHub requires no approval"]
  A2["By design the platform team approves. GitHub requires no approval"]
  A3["internal/: by design the platform team. GitHub requires no approval"]
  A4["external/ and .github/: GitHub requires one approval from the security team"]
  PC["platform-config: the charts and Kyverno policies. GitHub requires no approval"]
  ARGO["Argo CD applies k8s/ as written, and renders the platform's charts for claims.yaml, tenant files and route files"]
  PROJ["The tenant's Argo CD project refuses Config Connector, Ingress, Gateway API and GKE networking kinds from k8s/"]
  RBAC["Kubernetes RBAC: the team is admin in its own namespace only, and admin does not include the Gateway API or GKE gateway kinds"]
  KYV["Kyverno refuses a LoadBalancer or NodePort Service from anyone, and an Ingress or a Cloud SQL, IAM or Artifact Registry object made with kubectl in a tenant namespace"]

  T --> SVC
  T --> SYS
  T --> EDGE
  SVC --> A1
  SYS --> A2
  EDGE --> A3
  EDGE --> A4
  A1 --> ARGO
  A2 --> ARGO
  A3 --> ARGO
  A4 --> ARGO
  PC --> ARGO
  SVC -.->|"a route or cloud resource in k8s/"| PROJ
  SVC -.->|"a LoadBalancer or NodePort Service in k8s/"| KYV
  T -.->|"a route or cloud resource with kubectl"| RBAC
  RBAC -.->|"what admin allows in its own namespace"| KYV
```

The figure shows the three places a team's change can live, the approval
each needs, and the three refusals behind the route and cloud-resource rules.
The tenant's Argo CD project refuses a route or cloud kind that arrives by
git. Kubernetes RBAC gives the team the `admin` role in its own namespace
only, and `admin` does not include the Gateway API or GKE kinds, so RBAC
refuses those. Kyverno refuses the rest: an Ingress or a cloud object made
with `kubectl`, and a Service of type LoadBalancer or NodePort from anyone,
git included. A table in the
[build log of M3](../build-log/m3-approval-boundary.md#data), the milestone
that built this boundary, lists who refused each of 33 attempts.

GitHub marked [the external route change](https://github.com/platform-factory/edge-config/pull/7) as blocked while the security rule was active. The [ruleset record](https://github.com/platform-factory/.github/blob/main/rulesets/README.md) shows the owner temporarily lifted the requirement to merge it without approval. One person held both roles.

The cluster doesn’t check for GitHub approvals. The `platform-config` repository controls route exposure and admission policies, and GitHub requires no approval there.

Checked on 2026-11-28 against:

- the rulesets, read with `gh api repos/platform-factory/<repo>/rules/branches/main`
  for edge-config, systems, platform-config and svc-hello (svc-hello's
  requires the `go-test` check and no approval);
- the CODEOWNERS files of
  [edge-config](https://github.com/platform-factory/edge-config/blob/b1c3f99dd82f/.github/CODEOWNERS)
  and [systems](https://github.com/platform-factory/systems/blob/338121729e04/.github/CODEOWNERS),
  and svc-hello's, which is `* @platform-factory/platform`;
- platform-config's
  [`kyverno/policies`](https://github.com/platform-factory/platform-config/tree/b6ec26084c75/kyverno/policies),
  [`charts/system/templates/argocd.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/charts/system/templates/argocd.yaml#L32-L83)
  (the tenant project's blacklist) and
  [`charts/system/templates/access.yaml`](https://github.com/platform-factory/platform-config/blob/b6ec26084c75/charts/system/templates/access.yaml#L5-L32)
  (the team's `admin` binding, in its namespace only).
