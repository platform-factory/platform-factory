# Production controls

Platform Factory protects releases with review, a locked-down build and cluster rules. A larger company may need more. In December 2026 we designed and tested a fuller set of controls, then archived them. They ran only in offline and local tests, and never guarded a live environment. Keeping about 20,000 lines of unused controls on `main` would have made every copy harder to understand and update.

This page explains the ideas, so you can decide when you need one and where to start.

## What protects a release without them

- The installer checks that `main` is protected in your copies of the five control repositories, so a change there needs a pull request and a passing check. It does not check `platform-apps`, `platform-access` or `platform-network`, which are newer than the installer. Protect those yourself. A merge in the first can start a service in production, the second says who may upload images, and the third holds production's network and web firewall.
- Hello World, the only service the build workflow supports today, publishes its image with a short-lived credential. No long-lived key is stored. GitHub also signs a record of where that image came from, which a person can [check before a release](https://github.com/platform-factory/platform-workflows#verify-provenance-before-a-release). The cluster does not check it.
- The cluster refuses the wrong identity, an image from outside the service's registry path, or a workload without the mark of the service's own Argo CD Application. Someone with direct write access to the cluster could copy that mark. Only a service with [a file in platform-apps](design/workload-delivery.md#add-a-service) has such an Application.
- Each environment gets its own projects, network and cluster. The installer can only plan production, not switch it on.

## What we archived

| Question it answers | Approach | Code |
|---|---|---|
| Does this release have enough proof and approval? | Rules evaluated outside the cluster against signed evidence | [Policy engine](https://github.com/platform-factory/platform-policies/tree/7e69568fb53dd2836710656e76a198842813edca) |
| Can the cluster refuse a release without that proof? | Compare the proposed release with its evidence before the cluster accepts it | [Release gate](https://github.com/platform-factory/platform-config/tree/b8fa357ca0279fcf9dbc7c32a3a6ea6a2d766896/fleet/enforcement) |
| Can someone help in production without permanent access? | Approve one action for a short time, then remove the access | [Production access](https://github.com/platform-factory/platform-management/tree/2cb36e035db3846179fe33f71f4f672d56ec4911/domain_ops) |
| Is a release that was fine last month still fine? | Check running releases and access again as scans and approvals expire | [Reassessment](https://github.com/platform-factory/platform-management/tree/2cb36e035db3846179fe33f71f4f672d56ec4911/reassessment) |
| Can someone who controls the platform erase its records? | Send security logs to a project owned by a separate team | [Log project](https://github.com/platform-factory/platform-bootstrap/tree/cc95f6db19d2db1766eb0b89b7ef06cbe12aebd3/security) and [alert routing](https://github.com/platform-factory/platform-management/tree/2cb36e035db3846179fe33f71f4f672d56ec4911/security) |
| Can every team's image carry proof of its origin that the release gate checks? | Build from platform recipes and sign with a key the builder cannot read | [Signed builder](https://github.com/platform-factory/platform-workflows/tree/2b44b835bd1cc910e08825f54c25a0e241bce2c2/trusted_build) and [its registry](https://github.com/platform-factory/platform-bootstrap/tree/cc95f6db19d2db1766eb0b89b7ef06cbe12aebd3/artifacts) |

[ADR-0028](adr/0028-archive-the-production-controls.md) records why we archived them. The [design](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0027-enterprise-release-and-operations.md) and the [test record](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/build-log/enterprise.md) are in this repository's history.

## When to add one

Start with the problem you have, and check what Google Cloud or an established open source tool already offers before reviving this code.

- **Checking image origin automatically.** Add this when checking by hand no longer keeps up, or when a customer or auditor asks for proof on every release. Without it, anyone who gains write access to the registry could add a bad image, and only a careful reviewer would notice.
- **Short-lived production access.** Add this when more than a few people need to act in production.
- **A separate log project.** Add this when the people who run the platform should not be able to change its audit records. The archived Terraform is the piece closest to reusable.
- **A policy engine and release gate.** Add these when review rules differ between teams or risk levels and people can no longer check them by hand.

The archived code is a reference. It pins dependencies from December 2026 and gets no security updates, so review it before using any of it.
