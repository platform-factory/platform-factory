# Install Platform Factory in a private organization

Use this guide as the **platform administrator**. Start by preparing a reproducible installation locally. Then check what your organization can actually deploy. Product teams use the separate [domain registration CLI](https://github.com/platform-factory/platform-domains/blob/8b0d468cfe90d593a16d866341756925b4ff4d7a/README.md). They do not need the operator login, Terraform state, controller keys or cluster administration.

**This candidate is older than [platform-apps](../docs/adr/0033-one-file-per-service.md).** At its [pinned versions](manifest.json), a worker in `platform-domains` registers each service and `platform-config` lists its releases. Use the pinned guides linked here or the same files in the companion checkouts beside this repository. For a fork of today's design, see the [installation plan](../docs/installation.md).

**Candidate scope.** This unpublished candidate stages plans for multiple teams, verifies private installation prerequisites and supports explicitly approved steps up to a management foundation and manual Argo CD comparison. Workload activation is a separate reviewed handoff. Production is limited to planning. No account upgrade, repository creation, billing link, IAM grant by the preflight, controller sync or deletion happens automatically.

**Disposable management trial.** Follow the [management rehearsal and retirement guide](lifecycle.md) from the start. Capture a baseline before the first grant or apply. The installer can reconcile expiring access and retire an unused installation under separate approvals.

**Private repository baseline.** Choose GitHub Team or higher for protected branches. An installation file from an earlier candidate needs its `signing` section removed and a fresh installation directory.

## 1. Start with an unchanged release

Use Git, Python 3.11 or later and Helm 3.19.4. Set `HELM` to the executable path if needed. Obtain the full 40-character guide commit from the release owner through a trusted channel. Verify the guide and any archive checksum before executing code. A checksum alone provides no publisher authentication.

If you already have a reviewed bundle with every [companion repository](manifest.json) beside the guide, start in `platform-factory` and skip the download. Otherwise set `GUIDE_SHA` to the reviewed commit and run this block in a shell with HTTPS access to public GitHub.

```sh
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

The download runs once in a fresh parent directory containing only the guide. It uses anonymous HTTPS to fetch the exact public commits, including the hidden `.github` repository. It checks both manifest digests, ancestry, matching templates and inactive defaults before placing detached checkouts beside the guide. Keep their names, Git history and contents unchanged. If a pin is unavailable, confirm publication with the release owner and retry in a new directory. Never substitute branch tips.

Keep the virtual environment and installation files outside these repositories.

```sh
python3 -m venv "$HOME/.venvs/pf-install"
. "$HOME/.venvs/pf-install/bin/activate"
python3 -m pip install -r installer/requirements.txt
python3 -m pip check
export PF_CONFIG="$HOME/.config/platform-factory/installation.json"
./pf init
./pf plan
```

`init` creates a private file once with mode 0600. Use `./pf init --from /absolute/path/to/reviewed.json` to copy existing inputs. All commands accept `--config PATH` after the command and support `--json`. The path above is the default. `PF_PYTHON` selects another Python interpreter.

## 2. Describe your installation

Edit the [example](example.json) in your own installation file. Follow the [schema](installation.schema.json). Unknown fields, duplicate JSON keys, conflicting identities and unsupported environments stop processing. Never put a password, private key, billing account number, token or credential file contents in the document.

| Section | What to supply |
| --- | --- |
| `github` | Lowercase adopter organization and verified numeric owner and repository IDs as strings. Keep unknown IDs null. Use the [private GitHub checklist](github.md) for the five control repositories, required checks and two independent controller Apps. |
| `gcp` | Operator email, organization number, domain, isolated workload folder, `<prefix>-mgmt` project, a distinct image project and `<managementProject>-state` bucket. The prefix determines host and team project IDs. Use `us-central1` and management zone `us-central1-a`. Check the [cloud prerequisites](cloud.md) before approving changes. |
| `environments` and `registry` | Start with development. Replace the examples with each approved domain, owner group and allowed environments. Only selected environments count toward the plan. A null revision is a forecast. An empty binding list enrolls zero workloads. |
| `groups` | Map owner group names to primary email addresses in your domain. Confirm membership in the GKE umbrella group. Verify actual user access and isolation separately. |
| `clusters` | Initially null. After each cluster exists, record the immutable cluster ID from an independent read of the intended project. A context name or display name is insufficient. |
| `budget` | Review rates, variable usage allowance, authorized limit, operating hours, UTC stop time and a named cleanup owner. See step 3. |

Use the protected [registration worker](https://github.com/platform-factory/platform-domains/blob/8b0d468cfe90d593a16d866341756925b4ff4d7a/WORKER.md) for live domains. In a separate, trusted full checkout of the adopter’s private `platform-domains`, record the reviewed main commit as `registry.revision`. Point `PF_REGISTRY_CHECKOUT` at that absolute directory. Supply selected records from `domains/<domain>/domain.yaml` unchanged. When selecting workloads, supply the worker’s resolved rows in `registry.bindings` and point `PF_REGISTRY_LEDGER` at its authoritative SQLite ledger outside Git. Run this verification on an authorized worker or protected reader. Keep Git configuration overrides out of that process.

The live check compares protected main, catalog, allowed environments and owners. For each binding it checks the ledger, registration history and current private repository identity with the pinned ownership reader. A missing ledger for selected workloads, a moved main or a changed repository blocks the workload check. Local fixture data cannot confer access.

## 3. Review footprint and spending

```sh
./pf plan
./pf plan --json
./pf doctor
```

Inspect both management and workload address ranges, project names, per-kind object counts, repository URLs, immutable revisions, team placement and cleanup steps. Check network overlap, project ownership and quotas independently. The plan uses the existing environment planner. Forecast inputs use inert local placeholders. The bundle contains no live billing identifier or usable installer grant.

The two cost scenarios assume one or two steady nodes per cluster, one NAT address per cluster, 30 GiB per management node, 100 GiB per workload node and 730 hours per month. Example rates are rounded assumptions. No credits are deducted. Reprice [compute](https://cloud.google.com/products/compute/pricing), [disks](https://cloud.google.com/compute/disks-image-pricing), [GKE](https://cloud.google.com/kubernetes-engine/pricing), NAT and [network traffic](https://cloud.google.com/nat/pricing). Include surge capacity, CI, observability, DNS, storage, egress, taxes and cleanup time in a positive `variableAllowanceUSD`. Both estimates include that allowance once.

Record `rateDate` and a separately confirmed `gcp.billingLimitAsOf` in UTC `YYYY-MM-DD` within 30 days. Specify `limitUSD` covering the higher estimate and `stopAtUTC` as a future `YYYY-MM-DDTHH:MM:SSZ` within the costed hours. Assign `cleanupOwner`. Check the current credits, eligibility, expiry and linked projects in Billing. Record that dated observation privately. A quota, credit or budget alert cannot enforce a spending cap. The installer has **no automatic shutdown**.

## 4. Stage locally and check access

```sh
./pf install
./pf verify
./pf doctor --live
./pf doctor --live --component identity
```

`install` creates a 0700 directory called `installation` beside the configuration with a plan and manual-sync root previews. Its files have mode 0600. These are local evidence. Do not apply them as manifests. Repeating the command verifies an unchanged bundle. `verify` rebuilds it and compares the complete file set. On drift, preserve the original and review the difference. Stage a fresh bundle with `--directory /new/path` and pass that same directory to subsequent install and verify commands. Do this after **any** profile or release change.

Full live checks need authenticated `gh` and `gcloud` sessions, matching Application Default Credentials, Bash and jq. The [cloud guide](cloud.md) covers quota scope and separate operator, controller and deployer permissions. The [GitHub guide](github.md) describes App key files. By default the live check reads existing access. `PF_VERIFY_GITHUB_APPS=1` explicitly enables minting and revoking short-lived read tokens. Never give an administrator token to Argo CD.

| Exit | Interpretation |
| --- | --- |
| 0 | The requested operation or selected check passed within its stated scope. |
| 2 | Invalid inputs, release drift, missing tools, refused operation or unverified completion. Inspect the message before retrying. |
| 3 | Prerequisites failed or evidence is incomplete. An offline doctor always returns 3. Resolve the earliest missing dependency first. |

The full report includes later steps and can remain blocked until workload hosts exist. Component checks isolate the prerequisites needed for that step. A component pass cannot certify the whole installation. Save dated reports privately and retain failed attempts.

## 5. Rehearse before requesting a hosted change

```sh
python3 -B -m unittest discover -s installer/tests
python3 -I -B installer/check.py
```

The offline acceptance run uses two example organizations with different teams, tests the existing planner, validates adopter-owned roots and checks production stays plan-only. It also repeats installation and tests drift refusal. Follow the [optional controller rehearsal](rehearsal.md) to compare both charts in a disposable local cluster. Only a direct comparison on the real controller proves its access.

## 6. Install the management foundation under change control

The rest of this guide concerns **hosted actions**. For a disposable trial use the [stage order](lifecycle.md#provision-one-stage-at-a-time) and [temporary grants](access.md) in place of the direct account binding step below. Stop if the selected prerequisites fail. Have the responsible administrator prepare the [dedicated project, state, service accounts and workflow variables](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md) and [federation trust](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/access/README.md). Keep `MANAGEMENT_AUTO_SYNC=false`. Use the candidate's administrator CLI for dispatch. Dispatch only from the reviewed private repository, using your own settings.

```sh
./pf doctor --live --component identity
./pf plan --component identity
# Set REVIEWED_DIGEST to the exact --approve value after reviewing the action.
./pf install --live --component identity --approve "$REVIEWED_DIGEST"
```

Each dispatch starts a protected GitHub workflow. The identity check confirms federation and state access. For each Terraform component, review the hosted preview, then separately review and authorize an apply. The following example shows the two distinct steps for the three service accounts.

```sh
./pf doctor --live --component core-identities
./pf plan --component core-identities
./pf install --live --component core-identities --approve "$PREVIEW_DIGEST"
./pf plan --component core-identities --apply
./pf install --live --component core-identities --apply --approve "$APPLY_DIGEST"
```

1. After `core-identities`, have the identity administrator check account IDs against protected state and authorize only the [required account bindings](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md#fresh-hosted-apply). Check them again after propagation.
2. Repeat the preview and separate apply sequence for `core`. Verify network, GKE, identity and state outputs. Record the immutable management cluster ID and restage the updated profile.
3. Verify the management App and repeat for `gitops`. Confirm the paused management root exists. Keep the environment writer and child installer inactive.

Use each action digest only for its exact component, target and mode. The digest detects mismatched installation inputs. It provides neither a signature nor permission. The worker checks the target and branch head, refuses reruns and destructive plans, and generates a fresh Terraform plan on each run. An apply does not reuse the previously previewed plan file. The request expires within 30 minutes and before the configured stop time for infrastructure operations. A running operation can continue past the deadline. On timeout, inspect the request ID and workflow state before any retry.

## 7. Verify private Git before synchronization

For a rehearsal choose [the temporary source check](temporary-source.md) first and skip the persistent Secret procedure below. The temporary check leaves the App key on the workstation and requires proof of token revocation.

**Persistent access.** With the matching cluster ID staged, configure the [two App paths](github.md) outside Git and opt into verification for the authorized session. Start with management.

```sh
export PF_VERIFY_GITHUB_APPS=1
./pf doctor --live --component source --target management
./pf plan --component source --target management
./pf install --live --component source --target management --approve "$SOURCE_DIGEST"
unset PF_VERIFY_GITHUB_APPS
./pf verify --live --target management
```

The source step checks the intended project, GKE DNS endpoint, immutable cluster ID, Argo CD root and App permissions. It creates the repository Secret only when absent, compares any existing Secret and requests a hard refresh. A differing Secret requires a separately reviewed rotation. If comparison fails, a newly created Secret can remain. Inspect it privately and revoke unused access. The installer never requests sync.

A fresh matching `OutOfSync` is a valid comparison. Authorize an independent manual sync only after inspecting the changes. Then use `./pf verify --live --target management --synced` to require the exact revision, `Synced` and `Healthy`. Repeat the source sequence for `development` or `staging` only after a separately authorized child installation.

## 8. Hand off to the product teams

The shipped management pin has no active bootstrap jobs. Syncing that pin alone creates no team environments. The plan reports the registry digest, domain revision and management target for each environment. Never use a forecast digest to request access.

- Follow the [management activation and retirement procedure](https://github.com/platform-factory/platform-management/blob/45447548f6438813181275f25be3fbcf10060d77/README.md#activation) in the adopter’s protected data repository. Review a separate activation revision, private environment settings, expiry and authorized rollout. The initial installer pins the inactive release and will refuse an activation revision as a replacement for that release. Verify each new host’s quotas again before cluster creation. Retire bootstrap hooks and temporary privileges after handoff.
- Prepare image publishing separately. The [pinned workflow](https://github.com/platform-factory/platform-workflows/blob/40021a980dd35d1f6b7d12abfbf49f0c489af28c/README.md) supports only Hello World. Publishing from another repository requires a separate workflow and corresponding trust configuration. This installer does not include `platform-access`. No Terraform here creates its `workloads` registry yet. The `dev-pull` and `staging-pull` components grant cluster nodes read access to a `workloads` registry in the **management** project. They grant nothing in the separate `gcp.artifactProject`, which `doctor` still checks but no component uses yet.
- Have two real teams register workloads, demonstrate allowed and denied access and release a real service without platform administration. Retain the protected revision, workflow, image digest, controller comparison and service response. Record elapsed time, manual interventions, support requests and spending.

**Recovery and exit.** For a disposable management installation that has never synced, use the [reviewed retirement procedure](lifecycle.md#review-cleanup-and-retention) with its original baseline. For activated environments, preserve the previous known-good release, registry ledger, state versions and audited configuration. Pause old writers before restoring state. Verify identities, revision and ownership before resuming. Removing a hook or a local bundle leaves cloud resources intact. At the stop time inventory projects, clusters, NAT, addresses, disks, registries, grants and billing links. Retire approved resources separately, revoke temporary access and reconcile delayed charges. Record retained resources and who owns them.

A formal independent trial also requires a supported release pair, verified upgrade and recovery, and separately authorized production promotion. Record every undocumented repair as an adoption finding. These steps remain outside the installation candidate.
