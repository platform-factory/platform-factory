# Plan a Google Cloud installation

This page explains what you will decide and in what order. The [administrator guide](../installer/README.md) has the commands. It downloads fixed versions of the nine other repositories an installation needs, checks them, and needs your approval for each change it makes to your cloud account. `edge-config`, which gives services public addresses, is not one of them.

Start with the [local trial](TRY-IT.md). The cloud setup needs platform administrator access and creates billable resources. The published settings describe an existing installation, so you will replace them with your own.

Most links below open the versions used in the December 2026 trial. The installer downloads newer ones. Where the two differ, follow the administrator guide.

Create protected branches in repositories you control. Before you turn sync on, review the upstream URLs, branch tracking, workflow permissions, numeric IDs and workload identity conditions. The first Argo CD application is pinned to one commit of your management repository. Merging there changes nothing until you move that pin.

## 1. Decide what you will operate

The [trial layout](build-log/trial-layout.md) used five projects for three clusters, before [production was added](build-log/live-run.md#the-clusters). Management has its own project. Development and staging each have a Shared VPC host project and an Orders service project. The [preview planner](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps/files/plan.py#L126-L141) accepts the pinned Orders registration in `us-central1`. To add a domain, adapt the registration checks, project naming, access mapping and cluster handoff together. A new registry file alone cannot provision its project.

Choose a project prefix, billing account, folder and non-overlapping network ranges. For example, the prefix `acme` gives the hosted setup a management project named `acme-mgmt` and a state bucket named `acme-mgmt-state`. Verify the billing account can link every planned project. In the pilot, Google created the Orders project before rejecting its billing link. [See the manual corrections](build-log/development-pilot.md#where-manual-intervention-mattered).

## 2. Establish trust before creating clusters

Review the [management prerequisites](https://github.com/platform-factory/platform-bootstrap/blob/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management/README.md#prerequisites) and [federated deployment identity](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management/access). Separate access to deployment credentials, project creation and workload publishing.

Point the Git sources at repositories your organization controls. Review each environment declaration and clear the example workload release lists for your installation. Start with the bootstrap switches off. The example includes live image references and a specific GitHub repository ID.

A fresh installation leaves out OpenTelemetry and Sealed Secrets. The [fleet chart](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/controllers.yaml) adds them only when you give it a fixed version of each.

## 3. Bootstrap management once

Run the [offline checks](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management#verify-offline). Inspect each plan. Stop if it includes a workload cluster or a domain project.

For a [fresh hosted installation](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management#fresh-hosted-apply), follow the [tested order](build-log/clean-bootstrap.md).

1. Verify federation and state access. Plan and apply `core-identities` to create the three service accounts.
2. Have the identity administrator match all three account IDs to Terraform state, grant access and verify the bindings.
3. Plan and apply the full `core` root, then `gitops`. Use full plans for subsequent changes.

Verify that management Argo CD and Config Connector are healthy before requesting an environment.

## 4. Bring up one environment

Use the [management runbook](https://github.com/platform-factory/platform-management/tree/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9#initial-installation) for private settings, billing, shared networking, the installer window and the child handoff. Decide whether to [map an existing Google Group](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/docs/domain-groups.md) before provisioning.

Use the [billing check and registry watcher](https://github.com/platform-factory/platform-management/tree/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9#rehearse-an-isolated-handoff) before the request. When two installations share a Git source, set the explicit management target. A link count alone cannot tell you the available billing quota. Keep the registry runner under separate administrator control.

Confirm the host and service projects, the private cluster and the local Argo CD root. With an empty release list, check for the Orders namespace and admission policies without an application. Retire the temporary installer permissions after handoff.

## 5. Release and verify

Verify registry access for the intended node identity. The installer's versions release a workload by exact commit and image digest, and can only plan production. Follow the [fleet guide at the installer's version](https://github.com/platform-factory/platform-config/blob/8c130f7566e59df1b542444ce6cbe61d8caa1abc/fleet/README.md) in one environment. The [newer release path](design/workload-delivery.md#how-a-release-moves) is not in the installer yet. Check the running digest, health response and rejection of an unapproved image with the [fleet verification guide](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet#verify). Confirm another environment stays unchanged through a rollback.

Before accepting production traffic, test independent review, real team permissions, public routing, alert delivery, backup and recovery. Budget for ongoing cluster and network costs. Removing a declaration leaves retained infrastructure in place. Plan retirement separately.
