# Plan a Google Cloud installation

Start with the [local demo](TRY-IT.md) if you want to see how a service works. Creating cloud resources requires administrator access and incurs charges. The checked-in settings describe an existing installation. Replace them with your own before you apply anything.

## Choose a version

| Goal | Starting point |
|---|---|
| Rehearse the installer in a private organization | The [administrator guide](../installer/README.md) downloads [nine pinned repositories](../installer/manifest.json). It covers an earlier design. It can plan production but cannot create it. |
| Adapt the current reference deployment | Follow [the steps for a fork](#1-decide-what-you-will-operate) below. You will operate several repositories and run the management steps yourself. The installer cannot reproduce this layout. |

## Using the pinned installer

Follow the administrator guide throughout. Its [registration worker](https://github.com/platform-factory/platform-domains/blob/8b0d468cfe90d593a16d866341756925b4ff4d7a/WORKER.md) resolves workloads. Its [fleet chart](https://github.com/platform-factory/platform-config/blob/8c130f7566e59df1b542444ce6cbe61d8caa1abc/fleet/README.md) starts with no releases or add-ons selected. A release names a commit and an image digest. The [publishing workflow at that version](https://github.com/platform-factory/platform-workflows/blob/40021a980dd35d1f6b7d12abfbf49f0c489af28c/README.md) supports only Hello World.

Workload activation needs separate approval. Use the pinned [management runbook](https://github.com/platform-factory/platform-management/blob/45447548f6438813181275f25be3fbcf10060d77/README.md#activation), including its [billing check and registry watcher](https://github.com/platform-factory/platform-management/blob/45447548f6438813181275f25be3fbcf10060d77/README.md#rehearse-an-isolated-handoff). The watcher runs on a trusted operator machine. The [December bootstrap trial](build-log/clean-bootstrap.md) records the order the operator tested, including the identity administrator's role before cluster creation. The current design uses `platform-access` instead.

## 1. Decide what you will operate

**The rest of this page covers a fork of the current design.** The [management cluster](diagrams/management.md) provisions one cluster and a Shared VPC host project per environment, plus an attached project for each approved domain. The example has [three application environments and two for shared tools](https://github.com/platform-factory/platform-management#environments). Choose [your own environments](https://github.com/platform-factory/platform-management#add-an-environment) and decide which domains belong in each.

Choose a project prefix, billing account, folder and non-overlapping network ranges. For example, the prefix `acme` gives the hosted setup a management project named `acme-mgmt` and a state bucket named `acme-mgmt-state`. Confirm that every new project ID is unused and check billing capacity for every project. In the pilot, Google created the Orders project before [rejecting its billing link](build-log/development-pilot.md#where-manual-intervention-mattered).

## 2. Establish trust before creating clusters

Use repositories you control. Review upstream URLs, branch protections, workflow permissions, numeric IDs and workload identity conditions. Separate access to deployment credentials, project creation and image publishing. Keep `bootstrap` off in every environment declaration.

The four sample files in `platform-apps` contain this project's repository IDs. Check `orders/hello-world.yaml`, `observe/loki.yaml`, `observe/mimir.yaml` and `observe/grafana.yaml` before connecting a cluster.

- **New repository.** Before the first push, leave out all four sample files.
- **GitHub fork.** If you used GitHub's **Fork** button, the files are already on `main`. The [registration check](https://github.com/platform-factory/platform-apps/blob/main/scripts/check_apps.py) rejects a pull request that deletes them. Set `state: retired` in each sample you won't run. The check skips the GitHub lookup for retired files and keeps their names reserved.

Start with at least one [service file of your own](design/workload-delivery.md#add-a-service) for the fleet check. Each active registration needs the ID of a public repository you control. To run Loki, Mimir or Grafana, create your own copies and use their IDs in the corresponding registrations. Review the files and Git history before publishing.

- **Protection.** Protect `main` in [platform-apps](https://github.com/platform-factory/platform-apps) and require the `service files` check. Clusters follow this branch automatically, including production.
- **Releases.** Set `workloadRegistry` and `serviceRevision` in [platform-config](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/values.yaml) to your registry and reviewed commit. Check each service's release path, chart source and image settings. [Adapt the publisher](https://github.com/platform-factory/platform-workflows#publish-a-service) to your GitHub organization and configure trust for your workflow commit.
- **Logs and metrics.** The supplied development, staging and production settings enable a collector that reads container logs on each machine and sends them to `shared-prod`. **Before the first sync**, set `connection.senders.<environment>.collector` to `""` for each sender you want off. To use collection, configure your own receiver, private connections, certificate, access and retention. Review the shared environments' separate `tools` settings. The optional [application telemetry gateway](https://github.com/platform-factory/platform-config/tree/main/fleet/observability) is a different component. For an existing deployment, [clearing a pin alone leaves the collector running](https://github.com/platform-factory/platform-config/tree/main/fleet/tools#let-another-environment-send).
- **Optional controllers.** Sealed Secrets stays off unless you provide a reviewed version. The [controller settings](https://github.com/platform-factory/platform-config/tree/main/fleet#independent-controller-pins) require both `secretsRevision` and `observabilityRevision` when enabled.

## 3. Bootstrap management once

Review the [prerequisites](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#prerequisites) and run the [offline checks](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#verify-offline). Inspect each plan. Stop if it includes a workload cluster or a domain project.

Use a trusted Terraform runner for a current fork. The [installer dispatch](../installer/dispatch.py) selects the older management revision from its manifest.

1. [Select your management source](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#select-the-management-source). Set `TF_VAR_github_owner` to your organization and `TF_VAR_management_revision` to its reviewed 40-character management commit. Keep `TF_VAR_auto_sync=false`.
2. For empty state, create the three management service accounts first. An identity administrator must [verify their IDs against protected state and grant the deployment identity access](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#initialise-and-apply) before the full run.
3. Apply the full `core` root, review its outputs and apply `gitops`. Verify that the management root points to your organization and commit.
4. Prepare the registry, publisher account, identity pool and provider listed in [management/admin](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#owner-only-access). Before the first management sync, an owner runs this Terraform root with their own login and a separate state bucket. This creates the identity that applies machine access.

Sync `management-root` at a reviewed commit with `bootstrap` still off. Verify that management Argo CD and Config Connector are healthy. A merge in `platform-management` takes effect only when you move the pin and sync.

## 4. Bring up one environment

Follow the [management runbook](https://github.com/platform-factory/platform-management#activation) for private settings, billing, the installer window and handoff. If installations share a branch, set the intended `managementTarget`. Decide whether to [map an existing Google Group](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md) before provisioning.

1. Prepare your [network](https://github.com/platform-factory/platform-network#use-your-own-copy) and [access](https://github.com/platform-factory/platform-access#use-your-own-copy) files. Match the address ranges in the management declaration. You can review and merge the registry grants now. **Wait to sync `access-images`.**
2. Sync only `network-<folder>` and `access-<folder>` at the reviewed commits. The writer checks for the network and the two machine grants before creating projects. These resources can show errors until the projects and machine account exist.
3. Activate the request in management. Once the writer creates the platform project, verify in Google Cloud that it belongs to your folder and that the node service account belongs to that project.
4. **Only then sync `access-images`.** This applies the whole `images` folder. Verify every project and machine identity receiving access in that revision first. A project ID alone cannot prove ownership. A premature grant could let another project's machines download your images.
5. Verify registry access for the intended identity, the network attachment, the private cluster and its local Argo CD root. Check the approved namespaces, admission policies and `services` ApplicationSet. Retire the bootstrap jobs and temporary installer access after handoff.

## 5. Release and verify

[Follow one release](design/workload-delivery.md#how-a-release-moves) through a single environment first. Use the [fleet verification guide](https://github.com/platform-factory/platform-config/tree/main/fleet#verify) to check the running image, health response and rejection of an unapproved image. Confirm another environment stays unchanged through a rollback.

Before accepting production traffic, test independent review, real team permissions, public routing, alert delivery, backup and recovery. Budget for ongoing cluster and network costs. Removing a declaration leaves retained infrastructure in place. Plan retirement separately.
