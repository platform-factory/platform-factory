# Private GitHub sources

Use GitHub.com repositories under the adopting organization. Prepare the repositories with Actions disabled. Review the pinned sources and every credential boundary before enabling workflows. The installer uses the operator's existing `gh` session for read-only checks. A successful operator clone proves only that operator's access.

## Prepare the five repositories

1. Start each private, standalone repository at the matching [manifest](manifest.json) commit on `main`. Record the organization's numeric ID and each repository ID as decimal strings in [the installation document](example.json). Verify the IDs independently with the organization owner. A replacement repository can keep a name while changing IDs.
2. Use an adopter-controlled team with write access for the wildcard in `.github/CODEOWNERS`, for example `* @example-adopter/platform`. Replace the other review teams with real local teams. Verify GitHub reports no ownership errors. Keep the original pins intact. The current branch may descend from a release to update CODEOWNERS, the domain catalog and domain declarations or the build registration data (`registrations.json`, `registrations.json.sig` and `registrar.allowed_signers`). The checker compares all other file modes and blob hashes, including workflow files. A successful comparison does not authorize registrations. Review the registrar key independently and pin the signed enrollment commit in each authorized caller and its federation trust.
3. Review the workflow permissions, then enable Actions and let validation run. For private reusable workflow calls, share `platform-workflows` with the organization only. Require the check below from GitHub Actions on each protected `main`. Require branches to be up to date, at least one approval, CODEOWNERS approval and approval of the latest push. Dismiss stale reviews. Apply the rules to administrators, prohibit bypass lists and block force pushes and deletions. Confirm the required check succeeded on the current commit.

| Repository | Required check |
| --- | --- |
| `platform-bootstrap` | Security mock plans and retirement |
| `platform-management` | render |
| `platform-config` | render and refuse |
| `platform-domains` | registry |
| `platform-workflows` | verify registered builds |

The checker verifies the classic [branch protection API](https://docs.github.com/en/rest/branches/branch-protection#get-branch-protection). A ruleset-only deployment needs separate verification. If the policy cannot be read, the result stays unresolved. [GitHub Free does not support private branch protection for organizations](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches). Verify plan eligibility and effective controls separately. An SSH deploy-key restriction is informational for this HTTPS setup.

The private baseline is GitHub Team or higher. Use a [separate signer](signing.md) backed by Cloud KMS or OpenBao with Team. Only the optional `github-native` provider requires GitHub Enterprise Cloud for [private GitHub artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations). Changing a provider requires an explicitly reviewed installation and enrollment. No fallback occurs when a check fails.

## Update an existing private bootstrap repository

Use the new [bootstrap commit](manifest.json) for a fresh installation. Finish any in-progress run with its original files and pins. In the adopter repository, merge the exact release history through the existing protected review process. Preserve the release commit as an ancestor of `main`. Rewriting its commits or copying only the Terraform file will not satisfy the ancestry and tree checks.

Before approval, compare the merged source with the pinned tree and review any local changes to `.github/CODEOWNERS`. For this repository only that ownership file may differ. Keep the management workflow disabled until the new baseline is recorded. Do not weaken review rules or force-push `main`. Once checks and review are complete, use the new installer with a fresh run directory.

## Check fleet and review settings during an upgrade

Compare the old and new manifests before enabling installation. The new fleet pin includes updated local test fixtures and a TLS 1.2 minimum on its test receiver. A test-only update still changes the expected Git tree. Finish a running trial with its original files. For the next installation, merge the exact `platform-config` revision, keep the adopter's owner map and wait for the required render check on the new protected head. Never replace an active run's source revisions.

Check the owners resolved by GitHub at each proposed head. A sample team in a catalog does not grant repository access. Register real teams, grant only the required access and verify that an eligible reviewer different from the author and last pusher can approve. A maintainer exception during a rehearsal leaves independent review unproven. Keep a record of any exception with the run and verify that the original controls are in place before dispatch.

## Give the controllers independent read access

Use two dedicated [GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app). For each App, select one installation in the adopting organization and grant access to only its own repository. Allow Contents read-only and the mandatory Metadata read-only permission. Use separate Apps for registration and publishing. Do not give controller Apps administration or write access.

| Source | Controller | Verified path | Environment variable containing a key file path |
| --- | --- | --- | --- |
| `platform-management` | Management | `apps/Chart.yaml` | `PF_MANAGEMENT_APP_KEY_FILE` |
| `platform-config` | Workload | `fleet/dev/Chart.yaml` | `PF_FLEET_APP_KEY_FILE` |

Record each distinct App ID, installation ID and Kubernetes Secret name in `github.apps`. Keep each private key in an owner-only, single-link, unencrypted RSA PEM file outside all Git repositories. Use at least 2048 bits, mode 0600, an absolute physical path and no symlinks. Point the environment variables above at these files. Never put a key or token in the installation document, CI output, chart values or Terraform state.

By default, `pf doctor` reports App access as unverified. For the authorized verification run, set `PF_VERIFY_GITHUB_APPS=1` for that process. This allows the verifier to sign an App JWT, inspect the installation, request a short-lived [read-only token](https://docs.github.com/en/rest/apps/apps#create-an-installation-access-token-for-an-app), list the entire accessible repository set, check the pinned commit and chart, and [revoke the token](https://docs.github.com/en/rest/apps/installations#revoke-an-installation-access-token) on exit. A failed revocation blocks a pass. Allow outstanding tokens to expire before retrying after an interruption.

For an isolated rehearsal, use [temporary source verification](temporary-source.md) before installing persistent access. The host verifies that GitHub rejects the revoked token even if Argo CD has cached a successful comparison.

For persistent access, each [Argo CD repository Secret](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/#repositories) belongs in the selected controller's `argocd` namespace. It carries the specific HTTPS URL ending in `.git`, the App ID, installation ID and key. Restrict Secret read access, protect storage at rest and rotate or revoke the App key when decommissioning. Use the installer’s trusted delivery path. Never print the Secret or share a wildcard credential across repositories.

Before authorizing sync, have each running controller read its own approved revision. Verify the expected path and rendered objects, test that swapped credentials fail in isolation, and confirm no automatic sync occurred. A successful REST read still requires this controller comparison.
