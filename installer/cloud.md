# Check Google Cloud before provisioning

Run live checks from a trusted setup machine with Python 3.11 or later, the [installer dependencies](requirements.txt), and an authenticated Google Cloud CLI. The cloud preflight reads Google APIs and tests permissions. It leaves Identity and Access Management (IAM), billing, services, and projects unchanged. Separate, explicitly approved [access and retirement operations](lifecycle.md) can modify permissions or remove owned resources. Keep the operator session private.

## Select the installation

Before you run the checks, do the following:

1. Set `gcp.organizationId`, `gcp.domain`, and `gcp.account` to the intended organization number, primary domain, and operator email.
2. Select the management project, a separate artifact project, and the versioned `MANAGEMENT_PROJECT-state` bucket, where `MANAGEMENT_PROJECT` is the value of `gcp.managementProject`. The candidate targets `us-central1` and `us-central1-a`.
3. Use an isolated [Cloud SDK directory](https://docs.cloud.google.com/sdk/docs/configurations) and your own [Application Default Credentials (ADC)](https://docs.cloud.google.com/docs/authentication/set-up-adc-local-dev-environment).
4. Check the active Google Cloud CLI account. The active account, its effective token, and the ADC identity must match the configured user. A browser login alone is insufficient.
5. Keep user credentials, key files, and project-specific billing identifiers outside the release checkouts, shared evidence, and CI.
6. Before you link a project, record the initial inventory, linked projects, and human time.
7. Have the billing administrator confirm eligible credit, expiration, spend limit, stop time, and cleanup owner. Never assume that a credit or alert automatically limits charges.
8. Record the cost of this billing preparation and any retained resources separately. Starting cost export might need a project.

## Interpret the checks

The following list gives the required evidence and remedy for each check:

- **Identity.** Match the active organization by both number and domain. A wrong identity stops all further Google reads. Never use a personal setup credential for the hosted deployer.
- **Organization inventory.** Obtain read access to projects and folders throughout the intended organization. The check walks descendants and counts pending deletion conservatively. It bounds traversal at 500 parents. Review visibility separately. Existing workload IDs require independent ownership verification before you acquire resources.
- **Project and billing limits.** Do the following:
  - Have an authorized reader verify [project count quota](https://docs.cloud.google.com/resource-manager/docs/creating-managing-projects), and have billing administration confirm the maximum number of projects that can be linked.
  - Set `billingLinkLimit` and `billingLimitAsOf` from that confirmation. The installer accepts dates within 30 days, in UTC. A rate limit or the number of active links alone can't establish the ceiling.
  - Count every planned project exactly once, and include unrelated existing links.
  - If capacity is missing, ask [Cloud Billing support](https://docs.cloud.google.com/support/docs/get-billing-support).
- **Management project.** Confirm that the active parent belongs to the organization, outside the isolated workload folder. Verify an open organization-owned billing account, and enable the [management APIs](https://github.com/platform-factory/platform-bootstrap/blob/7ada87998d39a03dfa3593fc92d0bff0a2461393/management/README.md) with approval. Before deployment, check for an automatically created network and address overlap.
- **State and deployer.** Prepare a dedicated versioned bucket in the management project. Reject public bucket bindings. Verify direct object access for the keyless `pf-deployer` identity, restricted recovery access, and all inherited permissions. Custom or inherited grants need separate review. To prove federation and actual access to state, run the hosted identity check.
- **Folder and operator.** Have an authorized operator prepare the isolated workload folder before the workload phase. An existing delegated folder can be used without granting the installer organization-wide folder creation. Keep the management and image projects outside the controller's folder. A separate artifact project needs its own working registry service and the intended billing link.
- **Management controller.** Create the controller identity through the approved management workflow. Verify direct, unconditional Project Creator and Shared VPC Admin roles for `pf-management-kcc` on the workload folder, and Billing Account User on the intended billing account. Inspect inherited permissions and any deny policies separately. Avoid organization-wide grants.
- **Groups.** For human access, map each selected owner to a primary group email, and verify direct membership in `gke-security-groups` in the selected domain. A directory administrator might need to provide Cloud Identity read access. Empty mappings indicate a pilot without human access. Test effective member access and cross-team isolation independently.

## Quota and capacity limits

The management check compares [quota limits](https://docs.cloud.google.com/docs/quotas/view-manage) for the exact region and zone, including the lower of the regional and all-regions CPU ceilings. The capacity screen allows two regular nodes and one temporary node at two vCPUs each. It checks for the following capacity:

- Three VM slots
- Six vCPUs
- 90 GB of balanced boot disks
- One Network Address Translation (NAT) address
- Network, router, subnet, and firewall
- One zonal cluster

Where both Compute Engine and Google Kubernetes Engine (GKE) are enabled, the check also reads live usage for CPU, address, disk, and network capacity, and counts zonal clusters. This screen is for a fresh installation. Existing nodes consume capacity on reruns.

After each approved workload host is created, recheck its own compute limits and regional cluster quota. Review its disk defaults, network utilization, serving capacity, and Shared VPC attachments separately. No check reserves capacity or determines stock.

Provider refusals, malformed results, incomplete pagination, unavailable target projects, and ambiguous quota dimensions stay unresolved. Allow IAM propagation, refresh stale credentials, or retry a transient failure. When you repeat the trial, preserve the original failed result.
