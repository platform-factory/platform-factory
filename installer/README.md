# Install Platform Factory in a private organization

This guide is for the platform administrator. You first prepare a reproducible installation locally, and then check what your organization can actually deploy. Product teams use the separate [domain registration CLI](https://github.com/platform-factory/platform-domains/blob/8b0d468cfe90d593a16d866341756925b4ff4d7a/README.md). They don't need the operator login, Terraform state, controller keys, or cluster administration.

This candidate is older than [platform-apps](../docs/adr/0033-one-file-per-service.md). At its [pinned versions](manifest.json), a worker in `platform-domains` registers each service, and `platform-config` lists its releases. Use the pinned guides linked from this page, or the same files in the companion checkouts beside this repository. For a fork of the current design, see the [installation plan](../docs/installation.md).

Before you start, check the following points:

- **Candidate scope.** This unpublished candidate stages plans for multiple teams, verifies private installation prerequisites, and supports explicitly approved steps up to a management foundation and manual Argo CD comparison. Workload activation is a separate reviewed handoff. Production is limited to planning. No account upgrade, repository creation, billing link, Identity and Access Management (IAM) grant by the preflight, controller sync, or deletion happens automatically.
- **Disposable management trial.** Follow the [management rehearsal and retirement guide](lifecycle.md) from the start. Capture a baseline before the first grant or apply. The installer can reconcile expiring access and retire an unused installation under separate approvals.
- **Private repository baseline.** Choose GitHub Team or a higher plan for protected branches. If your installation file comes from an earlier candidate, remove its `signing` section and use a fresh installation directory.

The following sections are in the order in which you do them.

<a name="1-start-with-an-unchanged-release"></a>

## Start with an unchanged release

Use Git, Python 3.11 or later, and Helm 3.19.4. If needed, set `HELM` to the path of the Helm executable.

Obtain the full 40-character guide commit from the release owner through a trusted channel. Verify the guide and any archive checksum before you execute code. A checksum alone provides no publisher authentication.

If you already have a reviewed bundle with every [companion repository](manifest.json) beside the guide, start in `platform-factory` and skip the download. Otherwise, set `GUIDE_SHA` to the reviewed commit. Then, in a shell with HTTPS access to public GitHub, download the guide and its companion repositories:

```bash
test "${#GUIDE_SHA}" -eq 40 &&
  printf '%s\n' "$GUIDE_SHA" | grep -Ex '[0-9a-f]{40}' &&
  workspace=$(mktemp -d "$HOME/platform-factory.XXXXXXXX") &&
  cd "$workspace" &&
  git clone --no-checkout https://github.com/platform-factory/platform-factory.git &&
  cd platform-factory &&
  git checkout --detach "$GUIDE_SHA" &&
  test "$(git rev-parse HEAD)" = "$GUIDE_SHA" &&
  python3 -I -B installer/fetch.py --fetch-public &&
  pwd
```

The download runs once in a fresh parent directory that contains only the guide. It uses anonymous HTTPS to fetch the exact public commits, including the hidden `.github` repository. Before it places detached checkouts beside the guide, it checks both manifest digests, ancestry, matching templates, and inactive defaults.

Keep the names, Git history, and contents of the checkouts unchanged. If a pin is unavailable, confirm publication with the release owner and retry in a new directory. Never substitute branch tips.

Keep the virtual environment and installation files outside these repositories. The following commands create the environment, install the dependencies, and create your installation file, and calculate a first plan:

```bash
python3 -m venv "$HOME/.venvs/pf-install"
. "$HOME/.venvs/pf-install/bin/activate"
python3 -m pip install -r installer/requirements.txt
python3 -m pip check
export PF_CONFIG="$HOME/.config/platform-factory/installation.json"
./pf init
./pf plan
```

`./pf init` creates a private file once, with mode `0600`. To copy existing inputs instead, use `./pf init --from REVIEWED_FILE`, where `REVIEWED_FILE` is the absolute path to your reviewed JSON file.

All commands accept `--config PATH` after the command, and support `--json`. The `PF_CONFIG` path in the preceding commands is the default. To use another Python interpreter, set `PF_PYTHON`.

## Describe your installation

Start from the [example](example.json), and edit the values in your own installation file. Follow the [schema](installation.schema.json). Unknown fields, duplicate JSON keys, conflicting identities, and unsupported environments stop processing. Never put a password, private key, billing account number, token, or credential file contents in the document.

The following table lists what to supply in each section of the file:

| Section | What to supply |
| --- | --- |
| `github` | Lowercase adopter organization, and verified numeric owner and repository IDs as strings. Keep unknown IDs `null`. For the five control repositories, required checks, and two independent controller Apps, use the [private GitHub checklist](github.md). |
| `gcp` | Operator email, organization number, domain, isolated workload folder, `PREFIX-mgmt` project, a distinct image project, and `MANAGEMENT_PROJECT-state` bucket. `PREFIX` determines the host and team project IDs. `MANAGEMENT_PROJECT` is the value of `managementProject`. Use `us-central1` and management zone `us-central1-a`. Check the [cloud prerequisites](cloud.md) before you approve changes. |
| `environments` and `registry` | Start with development. Replace the examples with each approved domain, owner group, and allowed environments. Only selected environments count toward the plan. A `null` revision is a forecast. An empty binding list enrolls zero workloads. |
| `groups` | Map owner group names to primary email addresses in your domain. Confirm membership in the Google Kubernetes Engine (GKE) umbrella group. Verify actual user access and isolation separately. |
| `clusters` | Initially `null`. After each cluster exists, record the immutable cluster ID from an independent read of the intended project. A context name or display name is insufficient. |
| `budget` | Review rates, variable usage allowance, authorized limit, operating hours, UTC stop time, and a named cleanup owner. For more information, see the [Review footprint and spending](#review-footprint-and-spending) section of this document. |

For live domains, use the protected [registration worker](https://github.com/platform-factory/platform-domains/blob/8b0d468cfe90d593a16d866341756925b4ff4d7a/WORKER.md). To prepare the live registry check, do the following:

1. In a separate, trusted full checkout of the adopter's private `platform-domains`, record the reviewed `main` commit as `registry.revision`.
2. Set `PF_REGISTRY_CHECKOUT` to the absolute path of that checkout.
3. Supply selected records from `domains/DOMAIN/domain.yaml` unchanged, where `DOMAIN` is the name of each domain.
4. If you select workloads, supply the worker's resolved rows in `registry.bindings`. Set `PF_REGISTRY_LEDGER` to the path of the worker's authoritative SQLite ledger, outside Git.

Run this verification on an authorized worker or protected reader. Keep Git configuration overrides out of that process.

The live check compares protected `main`, catalog, allowed environments, and owners. For each binding, it checks the ledger, registration history, and current private repository identity with the pinned ownership reader. A missing ledger for selected workloads, a moved `main`, or a changed repository blocks the workload check. Local fixture data can't confer access.

## Review footprint and spending

Calculate the plan as text and as JSON, and then check the installation requirements offline:

```bash
./pf plan
./pf plan --json
./pf doctor
```

Inspect the following parts of the plan:

- Management and workload address ranges
- Project names
- Object counts for each kind
- Repository URLs and immutable revisions
- Team placement
- Cleanup steps

Check network overlap, project ownership, and quotas independently. The plan uses the existing environment planner. Forecast inputs use inert local placeholders. The bundle contains no live billing identifier or usable installer grant.

The two cost scenarios assume the following footprint:

- One or two steady nodes per cluster
- One Network Address Translation (NAT) address per cluster
- 30 GiB per management node and 100 GiB per workload node
- 730 hours per month

Example rates are rounded assumptions. No credits are deducted. Reprice [compute](https://cloud.google.com/products/compute/pricing), [disks](https://cloud.google.com/compute/disks-image-pricing), [GKE](https://cloud.google.com/kubernetes-engine/pricing), [NAT](https://cloud.google.com/nat/pricing), and [network traffic](https://cloud.google.com/vpc/network-pricing). In a positive `variableAllowanceUSD`, include surge capacity, CI, observability, DNS, storage, egress, taxes, and cleanup time. Both estimates include that allowance once.

Record the following values in your installation file:

- **`rateDate` and `gcp.billingLimitAsOf`:** UTC dates in `YYYY-MM-DD` format, within 30 days. Confirm `gcp.billingLimitAsOf` separately.
- **`limitUSD`:** an amount that covers the higher estimate.
- **`stopAtUTC`:** a future time in `YYYY-MM-DDTHH:MM:SSZ` format, within the costed hours.
- **`cleanupOwner`:** the person responsible for cleanup.

In Billing, check the current credits, eligibility, expiry, and linked projects. Record that dated observation privately.

> **Warning:** The installer has no automatic shutdown. A quota, credit, or budget alert can't enforce a spending cap.

## Stage locally and check access

Stage the bundle, verify it, and then run the full live check and the live check for the `identity` component:

```bash
./pf install
./pf verify
./pf doctor --live
./pf doctor --live --component identity
```

`./pf install` creates a directory called `installation` beside the configuration, with mode `0700`. The directory contains a plan and manual-sync root previews, in files with mode `0600`. These files are local evidence. Don't apply them as manifests. If you repeat the command, it verifies an unchanged bundle.

`./pf verify` rebuilds the bundle and compares the complete file set. If it reports drift, preserve the original, review the difference, and stage a fresh bundle. Also stage a fresh bundle after any profile or release change.

To stage a fresh bundle, use `--directory NEW_DIRECTORY`, where `NEW_DIRECTORY` is the path of the new bundle. Pass that same directory to subsequent install and verify commands.

Full live checks need authenticated `gh` and `gcloud` sessions, matching Application Default Credentials, Bash, and `jq`. The [cloud guide](cloud.md) covers quota scope and separate operator, controller, and deployer permissions. The [GitHub guide](github.md) describes App key files.

By default, the live check reads existing access. Setting `PF_VERIFY_GITHUB_APPS=1` explicitly lets it mint and revoke short-lived read tokens. Never give an administrator token to Argo CD.

The following table explains the exit codes:

| Exit code | Interpretation |
| --- | --- |
| `0` | The requested operation or selected check passed within its stated scope. |
| `2` | Invalid inputs, release drift, missing tools, refused operation, or unverified completion. Inspect the message before you retry. |
| `3` | Prerequisites failed or evidence is incomplete. An offline `doctor` always returns `3`. Resolve the earliest missing dependency first. |

The full report includes later steps and can remain blocked until workload hosts exist. Component checks isolate the prerequisites needed for that step. A component pass can't certify the whole installation. Save dated reports privately and retain failed attempts.

## Rehearse before requesting a hosted change

Run the installer tests, and then the offline acceptance run:

```bash
python3 -B -m unittest discover -s installer/tests
python3 -I -B installer/check.py
```

The offline acceptance run uses two example organizations with different teams, tests the existing planner, validates adopter-owned roots, and checks that production stays plan-only. It also repeats installation and tests drift refusal.

To compare both charts in a disposable local cluster, follow the [optional controller rehearsal](rehearsal.md). Only a direct comparison on the real controller proves its access.

<a name="6-install-the-management-foundation-under-change-control"></a>

## Install the management foundation under change control

The rest of this guide concerns hosted actions. For a disposable trial, use the [stage order](lifecycle.md#provision-one-stage-at-a-time) and [temporary grants](access.md) in place of the direct account binding step in this section. If the selected prerequisites fail, stop.

### Prepare the project and check identity

Before the first dispatch, do the following:

1. Have the responsible administrator prepare the [dedicated project, state, service accounts and workflow variables](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md) and [federation trust](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/access/README.md).
2. Keep `MANAGEMENT_AUTO_SYNC=false`.
3. Use the candidate's administrator command, `./pf`, for dispatch. Dispatch only from the reviewed private repository, using your own settings.

Check the prerequisites, review the action, and then dispatch the identity check:

```bash
./pf doctor --live --component identity
./pf plan --component identity
# Set REVIEWED_DIGEST to the exact --approve value after reviewing the action.
./pf install --live --component identity --approve "$REVIEWED_DIGEST"
```

Each dispatch starts a protected GitHub workflow. The identity check confirms federation and state access.

### Preview and apply each component

For each Terraform component, review the hosted preview, and then separately review and authorize an apply. The following example shows the two distinct steps for the three service accounts:

```bash
./pf doctor --live --component core-identities
./pf plan --component core-identities
./pf install --live --component core-identities --approve "$PREVIEW_DIGEST"
./pf plan --component core-identities --apply
./pf install --live --component core-identities --apply --approve "$APPLY_DIGEST"
```

Set `PREVIEW_DIGEST` and `APPLY_DIGEST` to the `--approve` values that the first and second `./pf plan` commands report, after you review each action.

Work through the components in the following order:

1. After `core-identities`, have the identity administrator check account IDs against protected state and authorize only the [required account bindings](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md#fresh-hosted-apply). Check them again after propagation.
2. Repeat the preview and separate apply sequence for `core`.
3. Verify the network, GKE, identity, and state outputs.
4. Record the immutable management cluster ID, and restage the updated profile.
5. Verify the management App, and repeat the sequence for `gitops`.
6. Confirm that the paused management root exists. Keep the environment writer and child installer inactive.

### Approval digests

Use each action digest only for its exact component, target, and mode. The digest detects mismatched installation inputs. It provides neither a signature nor permission.

The worker checks the target and branch head, refuses reruns and destructive plans, and generates a fresh Terraform plan on each run. An apply doesn't reuse the previously previewed plan file.

The request expires within 30 minutes and, for infrastructure operations, before the configured stop time. A running operation can continue past the deadline. If the command times out, inspect the request ID and workflow state before any retry.

<a name="7-verify-private-git-before-synchronization"></a>

## Verify private Git before synchronization

For a rehearsal, choose [the temporary source check](temporary-source.md) first and skip the following persistent Secret procedure. The temporary check leaves the App key on the workstation and requires proof of token revocation.

### Configure persistent access

Stage the matching cluster ID, and configure the [two App paths](github.md) outside Git. Then opt into verification for the authorized session, starting with management:

```bash
export PF_VERIFY_GITHUB_APPS=1
./pf doctor --live --component source --target management
./pf plan --component source --target management
./pf install --live --component source --target management --approve "$SOURCE_DIGEST"
unset PF_VERIFY_GITHUB_APPS
./pf verify --live --target management
```

Set `SOURCE_DIGEST` to the `--approve` value that `./pf plan` reports, after you review the action.

The source step checks the intended project, GKE DNS endpoint, immutable cluster ID, Argo CD root, and App permissions. It creates the repository Secret only when the Secret is absent, compares any existing Secret, and requests a hard refresh. A differing Secret requires a separately reviewed rotation. If the comparison fails, a newly created Secret can remain. Inspect it privately and revoke unused access. The installer never requests a sync.

### Authorize the manual sync

A fresh matching `OutOfSync` status is a valid comparison. Authorize an independent manual sync only after you inspect the changes. Then, to require the exact revision, `Synced`, and `Healthy`, use `./pf verify --live --target management --synced`.

Repeat the source sequence for `development` or `staging` only after a separately authorized child installation.

<a name="8-hand-off-to-the-product-teams"></a>

## Hand off to the product teams

The shipped management pin has no active bootstrap jobs. Syncing that pin alone creates no team environments. The plan reports the registry digest, domain revision, and management target for each environment. Never use a forecast digest to request access.

### Activate environments

In the adopter's protected data repository, follow the [management activation and retirement procedure](https://github.com/platform-factory/platform-management/blob/45447548f6438813181275f25be3fbcf10060d77/README.md#activation), and do the following:

1. Review a separate activation revision, private environment settings, expiry, and authorized rollout. The initial installer pins the inactive release and refuses an activation revision as a replacement for that release.
2. Before cluster creation, verify each new host's quotas again.
3. After handoff, retire bootstrap hooks and temporary privileges.

### Prepare image publishing

Prepare image publishing separately. The [pinned workflow](https://github.com/platform-factory/platform-workflows/blob/40021a980dd35d1f6b7d12abfbf49f0c489af28c/README.md) supports only Hello World. Publishing from another repository requires a separate workflow and corresponding trust configuration.

This installer doesn't include `platform-access`. No Terraform here creates its `workloads` registry yet. The `dev-pull` and `staging-pull` components grant cluster nodes read access to a `workloads` registry in the management project. They grant nothing in the separate `gcp.artifactProject`, which `doctor` still checks but no component uses yet.

### Run the team trial

Have two real teams do the following:

- Register workloads.
- Demonstrate allowed and denied access.
- Release a real service without platform administration.

Retain the protected revision, workflow, image digest, controller comparison, and service response. Record elapsed time, manual interventions, support requests, and spending.

A formal independent trial also requires a supported release pair, verified upgrade and recovery, and separately authorized production promotion. Record every undocumented repair as an adoption finding. These steps remain outside the installation candidate.

### Recover or exit

For a disposable management installation that has never synced, use the [reviewed retirement procedure](lifecycle.md#review-cleanup-and-retention) with its original baseline.

For activated environments, preserve the previous known-good release, registry ledger, state versions, and audited configuration. Pause old writers before you restore state. Verify identities, revision, and ownership before you resume.

Removing a hook or a local bundle leaves cloud resources intact. At the stop time, do the following:

1. Inventory projects, clusters, NAT, addresses, disks, registries, grants, and billing links.
2. Retire approved resources separately.
3. Revoke temporary access.
4. Reconcile delayed charges.
5. Record retained resources and who owns them.
