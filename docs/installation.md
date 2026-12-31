# Plan a Google Cloud installation

To see how a service works, start with the [local demo](TRY-IT.md). Creating cloud resources requires administrator access and incurs charges. The checked-in settings describe an existing installation. Replace them with your own before you apply anything.

## Choose a version

The following table shows where to start for each goal:

| Goal | Starting point |
|---|---|
| Rehearse the installer in a private organization | The [administrator guide](../installer/README.md) downloads [nine pinned repositories](../installer/manifest.json). It covers an earlier design. It can plan production but can't create it. |
| Adapt the current reference deployment | Follow [the steps for a fork](#1-decide-what-you-will-operate) on this page. You operate several repositories and run the management steps yourself. The installer can't reproduce this layout. |

<a name="using-the-pinned-installer"></a>

## Use the pinned installer

Follow the administrator guide throughout. Its [registration worker](https://github.com/platform-factory/platform-domains/blob/8b0d468cfe90d593a16d866341756925b4ff4d7a/WORKER.md) resolves workloads. Its [fleet chart](https://github.com/platform-factory/platform-config/blob/8c130f7566e59df1b542444ce6cbe61d8caa1abc/fleet/README.md) starts with no releases or add-ons selected. A release names a commit and an image digest. The [publishing workflow at that version](https://github.com/platform-factory/platform-workflows/blob/40021a980dd35d1f6b7d12abfbf49f0c489af28c/README.md) supports only Hello World.

Workload activation needs separate approval. Use the pinned [management runbook](https://github.com/platform-factory/platform-management/blob/45447548f6438813181275f25be3fbcf10060d77/README.md#activation), including its [billing check and registry watcher](https://github.com/platform-factory/platform-management/blob/45447548f6438813181275f25be3fbcf10060d77/README.md#rehearse-an-isolated-handoff). The watcher runs on a trusted operator machine. The [December bootstrap trial](build-log/clean-bootstrap.md) records the order that the operator tested, including the identity administrator's role before cluster creation. The current design uses `platform-access` instead.

<a name="1-decide-what-you-will-operate"></a>

## Decide what to operate

The rest of this page covers a fork of the current design. Follow the sections in order.

The [management cluster](diagrams/management.md) provisions one cluster and a Shared Virtual Private Cloud (VPC) host project per environment, plus an attached project for each approved domain. The example has [three application environments and two for shared tools](https://github.com/platform-factory/platform-management#environments). Choose [your own environments](https://github.com/platform-factory/platform-management#add-an-environment), and decide which domains belong in each.

Choose a project prefix, a billing account, a folder, and non-overlapping network ranges. For example, the prefix `acme` gives the hosted setup a management project named `acme-mgmt` and a state bucket named `acme-mgmt-state`.

Confirm that every new project ID is unused, and check billing capacity for every project. In the pilot, Google created the Orders project before [rejecting its billing link](build-log/development-pilot.md#where-manual-intervention-mattered).

<a name="2-establish-trust-before-creating-clusters"></a>

## Establish trust before creating clusters

Use repositories that you control. Review upstream URLs, branch protections, workflow permissions, numeric IDs, and workload identity conditions. Separate access to deployment credentials, project creation, and image publishing. Keep `bootstrap` off in every environment declaration.

The four sample files in `platform-apps` contain this project's repository IDs. Before you connect a cluster, check `orders/hello-world.yaml`, `observe/loki.yaml`, `observe/mimir.yaml`, and `observe/grafana.yaml`. What to do with them depends on how you made your copy:

- **New repository.** Before the first push, leave out all four sample files.
- **GitHub fork.** If you used GitHub's **Fork** button, the files are already on `main`. The [registration check](https://github.com/platform-factory/platform-apps/blob/main/scripts/check_apps.py) rejects a pull request that deletes them. Set `state: retired` in each sample that you won't run. The check skips the GitHub lookup for retired files and keeps their names reserved.

Start with at least one [service file of your own](design/workload-delivery.md#add-a-service) for the fleet check. Each active registration needs the ID of a public repository that you control. To run Loki, Mimir, or Grafana, create your own copies, and use their IDs in the corresponding registrations. Before you publish, review the files and Git history.

Then review and set the following:

- **Protection.** Protect `main` in [`platform-apps`](https://github.com/platform-factory/platform-apps), and require the `service files` check. Clusters follow this branch automatically, including production.
- **Releases.** In [`platform-config`](https://github.com/platform-factory/platform-config/blob/main/fleet/dev/values.yaml), set `workloadRegistry` to your registry and `serviceRevision` to your reviewed commit. Check each service's release path, chart source, and image settings. [Adapt the publisher](https://github.com/platform-factory/platform-workflows#publish-a-service) to your GitHub organization, and configure trust for your workflow commit.
- **Logs and metrics.** The supplied development, staging, and production settings enable a collector that reads container logs on each machine and sends them to `shared-prod`.
  - To keep a sender off, set `connection.senders.ENVIRONMENT.collector` to `""` **before the first sync**. Replace `ENVIRONMENT` with the sender's environment name. For an existing deployment, [clearing a pin alone leaves the collector running](https://github.com/platform-factory/platform-config/tree/main/fleet/tools#let-another-environment-send).
  - To use collection, configure your own receiver, private connections, certificate, access, and retention.
  - Review the shared environments' separate `tools` settings. The optional [application telemetry gateway](https://github.com/platform-factory/platform-config/tree/main/fleet/observability) is a different component.
- **Optional controllers.** Sealed Secrets stays off unless you provide a reviewed version. When you enable the optional controllers, the [controller settings](https://github.com/platform-factory/platform-config/tree/main/fleet#independent-controller-pins) require both `secretsRevision` and `observabilityRevision`.

## Bootstrap management once

Before you start, review the [prerequisites](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#prerequisites) and run the [offline checks](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#verify-offline). For a current fork, use a trusted Terraform runner. The [installer dispatch](../installer/dispatch.py) selects the older management revision from its manifest.

Inspect each plan. Stop if it includes a workload cluster or a domain project.

To bootstrap management, follow these steps:

1. [Select your management source](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#select-the-management-source), and set the following variables:
   - `TF_VAR_github_owner`: your organization
   - `TF_VAR_management_revision`: your organization's reviewed 40-character management commit
   - `TF_VAR_auto_sync`: `false`
2. If the state is empty, do the following before the full run:
   1. Create the three management service accounts.
   2. Have an identity administrator [verify the account IDs](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#initialise-and-apply) against protected state, and then grant the deployment identity access.
3. Apply the full `core` root, and review its outputs.
4. Apply `gitops`. Verify that the management root points to your organization and commit.
5. Prepare the registry, publisher account, identity pool, and provider listed in [`management/admin`](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#owner-only-access).
6. Before the first management sync, have an owner run the `management/admin` Terraform root with their own login and a separate state bucket. This run creates the identity that applies machine access.
7. With `bootstrap` still off, sync `management-root` at a reviewed commit.
8. Verify that management Argo CD and Config Connector are healthy.

A merge in `platform-management` takes effect only when you move the pin and sync.

## Bring up one environment

Follow the [management runbook](https://github.com/platform-factory/platform-management#activation) for private settings, billing, the installer window, and handoff. If installations share a branch, set the intended `managementTarget`. Before you provision, decide whether to [map an existing Google Group](https://github.com/platform-factory/platform-management/blob/main/docs/domain-groups.md).

> **Warning:** Don't sync `access-images` until you have verified who owns the projects and machine identities. A premature grant could let another project's machines download your images.

To bring up the environment, follow these steps:

1. Prepare your [network](https://github.com/platform-factory/platform-network#use-your-own-copy) and [access](https://github.com/platform-factory/platform-access#use-your-own-copy) files. Match the address ranges in the management declaration. You can review and merge the registry grants at this point, but don't sync them.
2. Sync only `network-FOLDER` and `access-FOLDER` at the reviewed commits. Replace `FOLDER` with the environment's folder. The writer, which is the management job that builds the environment, checks for the network and the two machine grants before it creates projects. These resources can show errors until the projects and machine account exist.
3. Activate the request in management.
4. After the writer creates the platform project, verify the following in Google Cloud:
   - The project belongs to your folder.
   - The node service account belongs to that project.
5. Verify every project and machine identity that receives access in the `access-images` revision that you plan to sync. A project ID alone can't prove ownership.
6. Sync `access-images`. This sync applies the whole `images` folder.
7. Verify registry access for the intended identity, the network attachment, the private cluster, and its local Argo CD root.
8. Check the approved namespaces, the admission policies, and the `services` ApplicationSet.
9. After handoff, retire the bootstrap jobs and temporary installer access.

## Release and verify

First, [follow one release](design/workload-delivery.md#how-a-release-moves) through a single environment. Use the [fleet verification guide](https://github.com/platform-factory/platform-config/tree/main/fleet#verify) to check the running image, the health response, and the rejection of an unapproved image. Confirm that another environment stays unchanged through a rollback.

Before you accept production traffic, test independent review, real team permissions, public routing, alert delivery, backup, and recovery. Budget for ongoing cluster and network costs.

Removing a declaration leaves retained infrastructure in place. Plan retirement separately.
