# Plan a Google Cloud installation

For a new private organization, follow the [installation readiness candidate](../installer/README.md) in its own set of pinned checkouts. The instructions below describe the older public preview. Keep their credentials, release pins and state separate.

[Enterprise candidate and verification boundary](releases/enterprise-candidate/README.md). The published preview remains unchanged.

Start with the [local trial](TRY-IT.md). The cloud setup needs platform administrator access and creates billable resources. The preview is a working example that you adapt to your organization. The published settings describe an existing installation.

## Get the v0.2.0 sources

Start with Git and Python 3.10 or later. In an empty working directory, download the [v0.2.0 guide](../README.md) and the sources it documents. The destination must be new. The helper downloads nine public repositories and checks the commit, template, domain record and image selections against the [manifest](releases/v0.2.0/manifest.json). It runs no infrastructure commands.

```sh
git clone --branch v0.2.0 --single-branch https://github.com/platform-factory/platform-factory.git
cd platform-factory
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install 'PyYAML==6.0.3'
python3 docs/releases/snapshot.py v0.2.0 --checkout ../pf-v0.2.0
python3 docs/releases/snapshot.py v0.2.0 --verify ../pf-v0.2.0
```

Keep the virtual environment in the guide checkout. Verification rejects changes in the companion clones. If a download stops partway through, use a fresh destination on retry. Existing directories are never overwritten.

Use these sources for inspection and offline checks. For a hosted installation, create protected branches in repositories you control from the verified commits. Review the upstream URLs, branch tracking, workflow permissions, numeric IDs and workload identity conditions before enabling sync. The seed follows the management repository's `main` branch. A local checkout cannot lock what a running controller fetches.

## 1. Decide what you will operate

The [tested layout](build-log/trial-layout.md) uses five projects for three clusters. Management has its own project. Development and staging each have a Shared VPC host project and an Orders service project. The [preview planner](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/apps/files/plan.py#L126-L141) accepts the pinned Orders registration in `us-central1`. To add a domain, adapt the registration checks, project naming, access mapping and cluster handoff together. A new registry file alone cannot provision its project.

Choose a project prefix, billing account, folder and non-overlapping network ranges. For example, the prefix `acme` gives the hosted setup a management project named `acme-mgmt` and a state bucket named `acme-mgmt-state`. Verify the billing account can link every planned project. In the pilot, Google created the Orders project before rejecting its billing link. [See the manual corrections](build-log/development-pilot.md#where-manual-intervention-mattered).

## 2. Establish trust before creating clusters

Review the [management prerequisites](https://github.com/platform-factory/platform-bootstrap/blob/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management/README.md#prerequisites) and [federated deployment identity](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management/access). Separate access to deployment credentials, project creation and workload publishing.

Point the Git sources at repositories your organization controls. Review each environment declaration and clear the example workload release lists for your installation. Start with the bootstrap switches off. The example includes live image references and a specific GitHub repository ID.

On a fresh v0.2.0 installation, empty release lists omit the OpenTelemetry and Sealed Secrets applications. The [development chart](https://github.com/platform-factory/platform-config/blob/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/dev/templates/controllers.yaml#L1-L8) adds them only for a pinned controller revision and the Orders Hello World HTTP release. Plan their installation separately for your own workload.

## 3. Bootstrap management once

Run the [offline checks](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management#verify-offline). Inspect each plan. Stop if it includes a workload cluster or a domain project.

For a [fresh hosted installation](https://github.com/platform-factory/platform-bootstrap/tree/b32823c70b1f29936e7de1138b1f2d68d2b8e264/management#fresh-hosted-apply), follow the [tested order](build-log/clean-bootstrap.md).

1. Verify federation and state access. Plan and apply `core-identities` to create the three service accounts.
2. Have the identity administrator match all three account IDs to Terraform state, grant access and verify the bindings.
3. Plan and apply the full `core` root, then `gitops`. Use full plans for subsequent changes.

Verify that management Argo CD and Config Connector are healthy before requesting an environment. Keep the original single-cluster Terraform layers and teardown scripts away from this state.

## 4. Bring up one environment

Use the [management runbook](https://github.com/platform-factory/platform-management/tree/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9#initial-installation) for private settings, billing, shared networking, the installer window and the child handoff. Decide whether to [map an existing Google Group](https://github.com/platform-factory/platform-management/blob/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9/docs/domain-groups.md) before provisioning.

Use the [billing check and registry watcher](https://github.com/platform-factory/platform-management/tree/52e439c7bd28d2fd14502dfa9e6b0a9fac1e18f9#rehearse-an-isolated-handoff) before the request. When two installations share a Git source, set the explicit management target. A link count alone cannot tell you the available billing quota. Keep the registry runner under separate administrator control.

Confirm the host and service projects, the private cluster and the local Argo CD root. With an empty release list, check for the Orders namespace and admission policies without an application. Retire the temporary installer permissions after handoff.

## 5. Release and verify

Verify registry access for the intended node identity. [Select the image and configuration](design/workload-delivery.md#trace-a-release) in one environment. Check the running digest, health response and rejection of an unapproved image with the [fleet verification guide](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet#verify). Confirm another environment stays unchanged through a rollback.

Before accepting production traffic, test independent review, real team permissions, public routing, alert delivery, backup and recovery. Budget for ongoing cluster and network costs. Removing a declaration leaves retained infrastructure in place. Plan retirement separately.
