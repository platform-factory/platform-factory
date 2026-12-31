# ADR-0034 · Machine access in one repository, applied with its own identity

Status: Accepted · December 30, 2026 · carries out part of [ADR-0026](0026-management-and-domain-boundaries.md), which asks for separate credentials to build infrastructure and to manage access

> **Correction · December 31, 2026.** Sync only the environment's machine grants and network before requesting a project. [Verify ownership before syncing `access-images`](#activation-order). The original table covers three environments. The [current grants](https://github.com/platform-factory/platform-access) cover five, including `sharednp` and `sharedprd`. There are 20 grants and one provider with two pinned workflows.

## Decision

**[`platform-access`](https://github.com/platform-factory/platform-access) lists what each cluster's machines may do in Google Cloud, and who may upload service images.** It holds eleven grants and one publish rule. A grant gives one account one role on one thing.

| Folder | What it holds |
|---|---|
| `dev`, `staging`, `prod` | Two grants each, on the cluster's own platform project: send logs and metrics, and download images stored there |
| `images` | Which clusters' machines may download from the shared image registry, `workloads`, and the one GitHub workflow, at one exact commit, that may upload to it |

- **The management cluster applies the files as a separate Google identity.** It uses Config Connector, a controller that makes Google Cloud match files in Kubernetes. A second copy handles only the namespace `platform-access`, as `pf-platform-access`, which has no downloadable key. The first still builds the environments, as `pf-management-kcc`.
- **The new identity can do two things.** In the environment projects it can give or take away the two machine roles, for any account, and no other role. In the management project it can change who uploads and downloads service images. Its role there has no right to create or delete anything, so a mistake cannot remove the registry, the publishing account, or the publish rule.
- **Nothing syncs by itself.** An administrator syncs one folder at a time, at an exact merged commit, development first.
- **A person compares the files with Google Cloud**, using `scripts/compare.py` and their own login. It lists what is missing or extra in the places it reads, and [names what it does not read](https://github.com/platform-factory/platform-access#limits). A separate check on every pull request allows only the files, grants, and formatting on its list.
- **An owner creates the identity**, with a third Terraform folder in `platform-bootstrap`, [`management/admin`](https://github.com/platform-factory/platform-bootstrap/blob/main/management/README.md#owner-only-access). It also records the rights of `pf-deployer`, the account that builds management. Its Terraform state, the record of what it made, has its own bucket, because `pf-deployer` must not be able to change its own rights.

## Why

**No single place showed this access.** The setup scripts in `platform-management` made the six machine grants. The other five and the publish rule were made by hand or by a script that a person ran, and no one place listed them. A change to those could happen without a review, and nothing noticed an extra grant. Now the setup scripts only check that `platform-access` has the two grants a cluster needs, and wait for them.

**We considered a controller that only reports differences.** We found no such mode in Config Connector. It can also say Ready while a grant is gone from Google Cloud. So the comparison is our own script, and it reads Google Cloud itself.

**We considered Google's ready-made admin roles for the image registry and the publish rule.** They can also delete what they manage. Our small custom role has no right to delete anything.

**We considered giving the identity its right on each environment project** instead of on the folder that holds them. A new environment's projects are made in the middle of an installation, so a person would have to add the right at that moment. The cost of using the folder is that the right also covers each domain's data project.

**We considered pinning the commit in Terraform**, as management does for its own files. Every access change would then need a Terraform run as well as a sync. It would add no protection, because the people who can sync can also move the pin.

**We considered a chart for these files.** Plain YAML is longer, but a reviewer reads exactly what is granted.

## Consequences

- **This limits mistakes. It does not contain a takeover.** Whoever controls the management cluster can act as every identity on it.
- **`pf-platform-access` can affect what production runs**, because it decides who may upload images. The person who approves each merge and sync is the control.
- **A new environment needs its access synced first**, both its own folder and `images`. The setup scripts stop if its two machine grants are missing. They do not check `images`.

  > **Correction · December 31, 2026.** Do **not** sync `images` at this stage. Follow the [activation order](#activation-order).

- **Deleting a file does not take access away.** That is on purpose, so a mistake cannot stop machines from downloading images. A person removes the grant by hand, in the cluster and in Google Cloud.
- **A new commit of the publish workflow needs a change here first.** Publishing fails until this rule and the service's repository name the same commit.
- **Nothing runs the comparison on a schedule**, and nothing raises an alarm. It shows one moment, when a person runs it.
- **Two kinds of grant stay in `platform-management`:** the short-lived one that installs a new cluster, and the ones for teams. They come from private settings, and `platform-access` is public.
- **Networking has not moved.** The plan is to give it the same treatment, in a repository named `platform-network`. (Note, December 30, 2026: [ADR-0035](0035-networks-in-one-repository.md) now covers this.)

## Activation order

**Correction · December 31, 2026.** The original instructions grouped the two syncs together. Applying registry access before project ownership is confirmed could let another project's machines read the images.

1. Sync the new environment's machine grants and network. Request the environment.
2. Wait for the writer to create the platform project. Verify in Google Cloud that the project belongs to your folder and that the node account belongs to that project.
3. Check **every** project and machine account receiving registry access in the selected revision. Only then sync `access-images`. Even a publisher change applies the entire folder.

The [management runbook](https://github.com/platform-factory/platform-management#activation) has the operational steps.
