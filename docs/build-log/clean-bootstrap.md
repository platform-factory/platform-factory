# Clean management bootstrap for v0.2.0

December 13, 2026, Pacific time · [C-36](README.md#results) · [Earlier attempt](isolated-rehearsal.md#management-foundation) · [Source manifest](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/releases/v0.2.0/manifest.json)

**C-36 · HELD, scoped.** A dedicated service account on a hosted runner bootstrapped the management installation from empty state. The planned administrator step ran between creation of the identities and creation of the cluster. Neither full apply required an unplanned repair. Both repeat plans showed no changes.

## What the operator prepared

One maintainer used a new Google Cloud project linked to the existing billing account and a versioned state bucket. Before the first plan, the operator listed every object version and found none. The operator configured the cloud APIs, deployment identity, repository variables, workload identity federation, and project grants. During preparation, the operator corrected an invalid project display name and retried the budget and federation setup after initial permission denials. The private copy of the [bootstrap source](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management) had the same Git tree, `1840d464221200190fb372003d828477f1f8cc88`. The provider required the numeric organization and repository, the management workflow, a manual dispatch, and the exact `main` commit of that copy.

The hosted [workflow](https://github.com/platform-factory/platform-bootstrap/blob/b32823c70b1f29936e7de1138b1f2d68d2b8e264/.github/workflows/management.yml) used the federated `pf-deployer` service account. Its user-managed key list was empty. The cloud audit log identified that account as the caller that requested cluster creation. The runner received no operator login or account key. No workstation applied Terraform.

## Observations

| Pacific time | Event | Result |
|---|---|---|
| 18:47:37 | Backend inventory | No state objects or previous versions. |
| 18:47:41-18:47:51 | First identity check | The token exchange failed with a permission denial. No Terraform ran. |
| 18:48:18-18:48:28 | Repeated identity check | The same binding succeeded without an additional permission grant. |
| 18:48:40-18:48:58 | Targeted plan | Three service accounts proposed. |
| 18:49:15-18:49:51 | Targeted apply | Three accounts created. The operator verified that these were the only managed records. |
| 18:50:25-18:50:47 | Full core plan | Thirteen creates and three unchanged identities after the administrator check. |
| 18:51:04-19:02:45 | Full core apply | The expected private cluster, network, controllers’ identities, bindings, and registry caches were present. |
| 19:02:57-19:03:19 | GitOps plan | Two Helm releases proposed. |
| 19:03:34-19:05:24 | GitOps apply | Argo CD and its management root installed. |
| 19:05:41-19:06:03 | Full core recheck | All 16 records unchanged. |
| 19:06:12-19:06:38 | Full GitOps recheck | Both releases unchanged. |

Between the targeted apply and full core plan, the [administrator command](https://github.com/platform-factory/platform-bootstrap/blob/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management/access/bind-deployer.sh) compared immutable account IDs with the state records. Its first check identified exactly three missing direct grants. The operator applied the node attachment grant and the two controller identity administration grants. All three checks passed before the full plan. This separation keeps the administrator step explicit.

## What stayed separate

Argo CD reported degraded health during the initial sync, retried automatically, and waited for Config Connector. The operator observed the retry and made no controller changes. At 19:09:51, the management root reported healthy, synced, and successful at [the tested management revision](https://github.com/platform-factory/platform-management/tree/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps). All six observed Config Connector pods in `cnrm-system` were ready, including the environment controller. The service account CRD was established. One webhook pod initially lacked CPU capacity. The node pool scaled from one to two nodes. Three consecutive samples confirmed that both nodes and all controller pods were ready. The cluster had a single management `Application`, empty installer and writer roles, no environment Jobs, and no Orders workload.

The core state contained one network, subnet, router, NAT, cluster, and node pool, three registry caches, three service accounts, two project IAM members, and two service account IAM members. The GitOps state contained two Helm releases. Neither root managed downstream infrastructure. The cluster identity, both state lineages and serials, and all 18 resource records matched across the repeat plans.

The operator retired the temporary cluster, removed its budget alert, and confirmed that the dedicated project was pending deletion with no active billing link. The private workflow copy was archived again with Actions disabled and all four variables removed. The billing export was incomplete at verification. Final spend is unknown.

This test covered hosted management setup. The earlier [environment handoff](isolated-rehearsal.md#one-workload-environment-request) took 19 minutes 59 seconds in a separate installation. The maintainer knew the installation. An independent installation from the public guide alone remains untested. Independent workload approval and cluster replacement also remain open.
