# Plan a Google Cloud installation

This page explains what you will decide and in what order. The [administrator guide](../installer/README.md) has the commands. It downloads fixed versions of nine other repositories, checks them, and needs your approval for each change it makes to your cloud account. Five that the current design uses are not among them: `edge-config`, which gives services public addresses, `platform-apps`, which lists the services, `platform-blueprints`, which holds the chart that services use, `platform-access`, which lists what the machines may do and who may upload images, and `platform-network`, which lists each environment's network. The installer is older than the last four.

Start with the [local trial](TRY-IT.md). The cloud setup needs platform administrator access and creates billable resources. The published settings describe an existing installation, so you will replace them with your own.

Most links below open the versions used in the December 2026 trial. The installer downloads newer ones. Where the two differ, follow the administrator guide.

Create protected branches in repositories you control. Before you turn sync on, review the upstream URLs, branch tracking, workflow permissions, numeric IDs and workload identity conditions. The first Argo CD application is pinned to one commit of your management repository. Merging there changes nothing until you move that pin. A [platform-apps](https://github.com/platform-factory/platform-apps) repository is different: each cluster follows its `main`, and a merge goes live by itself. If you use one, protect `main` and require its `service files` check before you connect a cluster.

## 1. Decide what you will operate

The [trial layout](build-log/trial-layout.md) used five projects for three clusters, before [production was added](build-log/live-run.md#the-clusters). Management has its own project. Development and staging each have a Shared VPC host project and an Orders service project. The [preview planner](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps/files/plan.py#L126-L141) accepts the pinned Orders registration in `us-central1`. To add a domain, adapt the registration checks, project naming, access mapping and cluster handoff together. A new registry file alone cannot provision its project.

Choose a project prefix, billing account, folder and non-overlapping network ranges. For example, the prefix `acme` gives the hosted setup a management project named `acme-mgmt` and a state bucket named `acme-mgmt-state`. Verify the billing account can link every planned project. In the pilot, Google created the Orders project before rejecting its billing link. [See the manual corrections](build-log/development-pilot.md#where-manual-intervention-mattered).

## 2. Establish trust before creating clusters

Review the [management prerequisites](https://github.com/platform-factory/platform-bootstrap/blob/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management/README.md#prerequisites) and [federated deployment identity](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management/access). Separate access to deployment credentials, project creation and workload publishing.

Point the Git sources at repositories your organization controls. Review each environment declaration. Start with the bootstrap switches off. At the installer's versions, check that each environment's list of releases in `platform-config` is empty or your own.

The current design has no such lists. Make your own `platform-apps` that starts with a file for a service of your own, not our `orders/hello-world.yaml`, which holds our repository's ID. The check in `platform-config` needs at least one file. Then set `workloadRegistry` and `serviceRevision` in [platform-config](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/values.yaml) to your own registry and commit.

A fresh installation leaves out OpenTelemetry and Sealed Secrets. The [fleet chart](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/templates/controllers.yaml) adds them only when you give it a fixed version of each.

## 3. Bootstrap management once

Run the [offline checks](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management#verify-offline). Inspect each plan. Stop if it includes a workload cluster or a domain project.

For a [fresh hosted installation](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management#fresh-hosted-apply), follow the [tested order](build-log/clean-bootstrap.md).

1. Verify federation and state access. Plan and apply `core-identities` to create the three service accounts.
2. Have the identity administrator match all three account IDs to Terraform state, grant access and verify the bindings.
3. Plan and apply the full `core` root, then `gitops`. Use full plans for subsequent changes.

The current design has one more step, which is not in the installer. After `core` and before the first management sync, an owner runs [`management/admin`](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#owner-only-access) with their own login and a separate state bucket. It creates the identity that applies `platform-access`.

Verify that management Argo CD and Config Connector are healthy before requesting an environment.

## 4. Bring up one environment

Use the [management runbook](https://github.com/platform-factory/platform-management/tree/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9#initial-installation) for private settings, billing, shared networking, the installer window and the child handoff. Decide whether to [map an existing Google Group](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/docs/domain-groups.md) before provisioning.

Use the [billing check and registry watcher](https://github.com/platform-factory/platform-management/tree/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9#rehearse-an-isolated-handoff) before the request. When two installations share a Git source, set the explicit management target. A link count alone cannot tell you the available billing quota. Keep the registry runner under separate administrator control.

The current design has no registry watcher. Make your own copy of [platform-access](https://github.com/platform-factory/platform-access#use-your-own-copy) instead. Before the request, sync the new environment's folder and `images`. The setup scripts in platform-management stop if the environment's two machine grants are missing.

The network is separate too. Make your own copy of [platform-network](https://github.com/platform-factory/platform-network#use-your-own-copy), with your address ranges, and sync the new environment's folder before the request. Use the same ranges in the environment's settings in platform-management. The setup scripts stop if the network is missing or the ranges differ. The network and the grants show errors until the environment's projects and machine account exist, then turn Ready by themselves.

Confirm the host and service projects, the private cluster and the local Argo CD root. With no services listed, check for the Orders namespace and admission policies without a service's application. In the current design you will also see an ApplicationSet named `services`, which makes one Argo CD Application for each file in `platform-apps`. Retire the temporary installer permissions after handoff.

## 5. Release and verify

Verify registry access for the intended node identity. The installer's versions release a workload by exact commit and image digest, and can only plan production. Follow the [fleet guide at the installer's version](https://github.com/platform-factory/platform-config/blob/8c130f7566e59df1b542444ce6cbe61d8caa1abc/fleet/README.md) in one environment. The [newer release path](design/workload-delivery.md#how-a-release-moves) and the [service files](design/workload-delivery.md#add-a-service) are not in the installer yet. Check the running digest, health response and rejection of an unapproved image with the [fleet verification guide](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet#verify). Confirm another environment stays unchanged through a rollback.

Before accepting production traffic, test independent review, real team permissions, public routing, alert delivery, backup and recovery. Budget for ongoing cluster and network costs. Removing a declaration leaves retained infrastructure in place. Plan retirement separately.
