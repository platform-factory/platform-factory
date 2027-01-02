# Production controls

Platform Factory checks builds and limits what clusters accept. The project has one maintainer, so a release doesn't require a second person's approval.

In December 2026, we tested additional controls locally, then archived them before they reached a live environment. This page explains what they did and when to reconsider them.

## Release protection without these controls

The following checks and limits protect a release:

- **Repository protection.** The [pinned installer](installation.md#using-the-pinned-installer) checks for a protected `main` branch, required pull requests, and passing checks in [five control repositories](../installer/github.py). A fork of the current design also needs protection for its other repositories. In particular, the following three repositories need it:
  - `platform-apps`: a merge can start a service in production.
  - `platform-access`: this repository controls who can upload images.
  - `platform-network`: this repository holds the network and web firewall rules.
- **Image uploads.** Uploads use short-lived Google credentials. Neither publishing workflow stores a Google service account key. GitHub signs a record of where the image came from, which a person can [check before a release](https://github.com/platform-factory/platform-workflows#verify-provenance-before-a-release). No cluster refuses an image because of it. Development's [signature checker](adr/0047-a-signature-checker-that-only-reports.md) reads it and only reports.
- **Releases.** A release changes files in the service repository. [Hello World's development bot](https://github.com/platform-factory/hello-world/blob/main/.github/workflows/publish.yml) uses a deploy key stored in GitHub to push the new tag and digest directly to `main`. Staging and production use pull requests. The [shared tools](adr/0041-tools-as-ordinary-services.md) use pull requests in both environments.
- **Admission.** The cluster refuses the wrong identity, an image from outside the service's registry path, or a workload without the mark of the service's own Argo CD `Application`. Someone with direct write access to the cluster could copy that mark. Only a service with [a file in `platform-apps`](design/workload-delivery.md#add-a-service) has such an `Application`.
- **Separate environments.** Each environment gets its own projects, network, and cluster. The pinned installer stops at a plan for production.

## Archived controls

The following table lists each archived control, the question it answers, and its code:

| Question it answers | Approach | Code |
|---|---|---|
| Does this release have enough proof and approval? | Rules evaluated outside the cluster against signed evidence | [Policy engine](https://github.com/platform-factory/platform-policies/tree/7e69568fb53dd2836710656e76a198842813edca) |
| Can the cluster refuse a release without that proof? | Compare the proposed release with its evidence before the cluster accepts it | [Release gate](https://github.com/platform-factory/platform-config/tree/b8fa357ca0279fcf9dbc7c32a3a6ea6a2d766896/fleet/enforcement) |
| Can someone help in production without permanent access? | Approve one action for a short time, then remove the access | [Production access](https://github.com/platform-factory/platform-management/tree/2cb36e035db3846179fe33f71f4f672d56ec4911/domain_ops) |
| Is a release that was fine last month still fine? | Check running releases and access again as scans and approvals expire | [Reassessment](https://github.com/platform-factory/platform-management/tree/2cb36e035db3846179fe33f71f4f672d56ec4911/reassessment) |
| Can someone who controls the platform erase its records? | Send security logs to a project owned by a separate team | [Log project](https://github.com/platform-factory/platform-bootstrap/tree/cc95f6db19d2db1766eb0b89b7ef06cbe12aebd3/security) and [alert routing](https://github.com/platform-factory/platform-management/tree/2cb36e035db3846179fe33f71f4f672d56ec4911/security) |
| Can every team's image carry proof of its origin that the release gate checks? | Build from platform recipes and sign with a key that the builder can't read | [Signed builder](https://github.com/platform-factory/platform-workflows/tree/2b44b835bd1cc910e08825f54c25a0e241bce2c2/trusted_build) and [its registry](https://github.com/platform-factory/platform-bootstrap/tree/cc95f6db19d2db1766eb0b89b7ef06cbe12aebd3/artifacts) |

Architecture decision record (ADR) 0028, [Archive the production controls](adr/0028-archive-the-production-controls.md), records why we archived them. The [design](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0027-enterprise-release-and-operations.md) and the [test record](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/build-log/enterprise.md) are in this repository's history.

## When to add a control

Start with the problem that you have. Before you revive this code, check what Google Cloud or an established open source tool already offers.

The following list describes when to add some of these controls:

- **Automatic checks of image origin.** Add this when checking by hand no longer keeps up, or when a customer or auditor asks for proof on every release. Without it, anyone who gains write access to the registry could add a bad image, and only a careful reviewer would notice.
- **Short-lived production access.** Add this when more than a few people need to act in production.
- **A separate log project.** Add this when the people who run the platform shouldn't be able to change its audit records. The archived Terraform is the piece closest to reusable.
- **A policy engine and release gate.** Add these when review rules differ between teams or risk levels, and people can no longer check them by hand.

The archived code is a reference. It pins dependencies from December 2026 and gets no security updates, so review it before using any of it.
