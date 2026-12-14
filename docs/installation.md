# Plan a Google Cloud installation

Start with the [local trial](TRY-IT.md). The cloud setup needs platform administrator access and creates billable resources. The preview is a working example that you adapt to your organization. The published settings describe an existing installation.

## 1. Decide what you will operate

The [tested layout](build-log/trial-layout.md) uses five projects for three clusters. Management has its own project. Development and staging each have a Shared VPC host project and an Orders service project. Adding another domain requires another project in each environment where it runs.

Choose your own project IDs, billing account, folder, non-overlapping ranges and state bucket. Verify the billing account can link every planned project. In the pilot, Google created the Orders project before rejecting its billing link. [See the manual corrections](build-log/development-pilot.md#where-manual-intervention-mattered).

## 2. Establish trust before creating clusters

Review the [management prerequisites](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#prerequisites) and [federated deployment identity](https://github.com/platform-factory/platform-bootstrap/tree/main/management/access). Separate access to deployment credentials, project creation and workload publishing.

Point the Git sources at repositories your organization controls. Review each environment declaration and clear the example workload release lists for your installation. Start with the bootstrap switches off. The example includes live image references and a specific GitHub repository ID.

## 3. Bootstrap management once

Run the [offline checks and Terraform steps](https://github.com/platform-factory/platform-bootstrap/tree/main/management). Inspect each plan. Management owns the cluster foundation and the first Argo CD installation. A workload cluster or domain project in these plans is a reason to stop.

For a new hosted installation, follow the [identity setup](https://github.com/platform-factory/platform-bootstrap/tree/main/management#fresh-hosted-apply) before the full core apply. The first rehearsal needed direct bindings on the node and controller accounts. Compare every service account with the saved state.

Verify that management Argo CD and Config Connector are healthy before requesting an environment. Keep the original single-cluster Terraform layers and teardown scripts away from this state.

## 4. Bring up one environment

Use the [management runbook](https://github.com/platform-factory/platform-management#initial-installation) for private settings, billing, shared networking, the installer window and the child handoff. Decide whether to [map an existing Google Group](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) before provisioning.

Use the [billing check and registry watcher](https://github.com/platform-factory/platform-management#rehearse-an-isolated-handoff) before the request. When two installations share a Git source, set the explicit management target. A link count alone cannot tell you the available billing quota. Keep the registry runner under separate administrator control.

Confirm the host and service projects, the private cluster and the local Argo CD root. With an empty release list, check for the Orders namespace and admission policies without an application. Retire the temporary installer permissions after handoff.

## 5. Release and verify

Verify registry access for the intended node identity. [Select the image and configuration](design/workload-delivery.md#trace-a-release) in one environment. Check the running digest, health response and rejection of an unapproved image with the [fleet verification guide](https://github.com/platform-factory/platform-config/tree/main/fleet#verify). Confirm another environment stays unchanged through a rollback.

Before accepting production traffic, test independent review, real team permissions, public routing, alert delivery, backup and recovery. Budget for ongoing cluster and network costs. Removing a declaration leaves retained infrastructure in place. Plan retirement separately.
