# Private GitHub sources

Use GitHub.com repositories under the adopting organization. Prepare the repositories with Actions disabled. Review the pinned sources and every credential boundary before you enable workflows. The installer uses the operator's existing `gh` session for read-only checks. A successful operator clone proves only that operator's access.

## Prepare the five repositories

To prepare the repositories, do the following:

1. Start each private, standalone repository at the matching [manifest](manifest.json) commit on `main`.
2. Record the organization's numeric ID and each repository ID as decimal strings in [the installation document](example.json). Verify the IDs independently with the organization owner. A replacement repository can keep a name while changing IDs.
3. In `.github/CODEOWNERS`, use an adopter-controlled team with write access for the wildcard, for example `* @example-adopter/platform`. Replace the other review teams with real local teams.
4. Verify that GitHub reports no ownership errors.
5. Review the workflow permissions, and then enable Actions and let validation run.
6. For private reusable workflow calls, share `platform-workflows` with the organization only.
7. Protect each `main` branch with the following rules:
   - Require the check listed in the following table, from GitHub Actions.
   - Require branches to be up to date.
   - Require at least one approval, `CODEOWNERS` approval, and approval of the latest push.
   - Dismiss stale reviews.
   - Apply the rules to administrators.
   - Prohibit bypass lists.
   - Block force pushes and deletions.
8. Confirm that the required check succeeded on the current commit.

Keep the original pins intact. The current branch can descend from a release to update `CODEOWNERS`, the domain catalog, and domain declarations. The checker compares all other file modes and blob hashes, including workflow files. A successful comparison doesn't authorize registrations.

The following table lists the required check for each repository:

| Repository | Required check |
| --- | --- |
| `platform-bootstrap` | `management mock plans` |
| `platform-management` | `render` |
| `platform-config` | `render and refuse` |
| `platform-domains` | `registry` |
| `platform-workflows` | `verify image builds` |

The checker verifies the classic [branch protection API](https://docs.github.com/en/rest/branches/branch-protection#get-branch-protection). A ruleset-only deployment needs separate verification. If the checker can't read the policy, the result stays unresolved. An SSH deploy-key restriction is informational for this HTTPS setup.

The private baseline is GitHub Team or higher, which protected branches need. [GitHub Free does not support private branch protection for organizations](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches). Verify plan eligibility and effective controls separately.

The Hello World publishing workflow also signs a build record with [GitHub artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations). In a private repository, that step needs GitHub Enterprise Cloud.

## Update an existing private bootstrap repository

For a fresh installation, use the [bootstrap commit in the manifest](manifest.json). Finish any in-progress run with its original files and pins.

To update the adopter repository, do the following:

1. Keep the management workflow disabled until the new baseline is recorded.
2. Merge the exact release history through the existing protected review process. Preserve the release commit as an ancestor of `main`. Rewriting its commits or copying only the Terraform file doesn't satisfy the ancestry and tree checks.

   Before approval, compare the merged source with the pinned tree, and review any local changes to `.github/CODEOWNERS`. For this repository, only that ownership file can differ.

3. After checks and review are complete, use the new installer with a fresh run directory.

Don't weaken review rules or force-push `main`.

## Check fleet and review settings during an upgrade

Compare the old and new manifests before you enable installation. The new fleet pin includes updated local test fixtures and a TLS 1.2 minimum on its test receiver. A test-only update still changes the expected Git tree.

Finish a running trial with its original files. Never replace an active run's source revisions. For the next installation, do the following:

1. Merge the exact `platform-config` revision, and keep the adopter's owner map.
2. Wait for the required render check on the new protected head.

Check the owners that GitHub resolves at each proposed head. A sample team in a catalog doesn't grant repository access. Register real teams, grant only the required access, and verify that an eligible reviewer different from the author and last pusher can approve.

A maintainer exception during a rehearsal leaves independent review unproven. Keep a record of any exception with the run, and verify that the original controls are in place before dispatch.

## Give the controllers independent read access

Use two dedicated [GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app). For each App, select one installation in the adopting organization, and grant access to only its own repository. Allow read-only access to Contents and the mandatory read-only access to Metadata. Use separate Apps for registration and publishing. Don't give controller Apps administration or write access.

The following table lists the source, verified path, and key variable for each controller:

| Source | Controller | Verified path | Environment variable for the key file's path |
| --- | --- | --- | --- |
| `platform-management` | Management | `apps/Chart.yaml` | `PF_MANAGEMENT_APP_KEY_FILE` |
| `platform-config` | Workload | `fleet/dev/Chart.yaml` | `PF_FLEET_APP_KEY_FILE` |

### Store the App identities and keys

Record each distinct App ID, installation ID, and Kubernetes Secret name in `github.apps`. Never put a key or token in the installation document, CI output, chart values, or Terraform state.

Keep each private key in a file that meets the following requirements:

- An unencrypted RSA key in PEM format, with at least 2048 bits
- Owner-only access, with mode `0600`
- A single link and no symlinks
- An absolute physical path outside all Git repositories

Set the environment variables in the preceding table to the paths of these files.

### Verify App access

By default, `pf doctor` reports App access as unverified. For the authorized verification run, set `PF_VERIFY_GITHUB_APPS=1` for that process. This setting lets the verifier do the following:

1. Sign an App JSON Web Token (JWT).
2. Inspect the installation.
3. Request a short-lived [read-only token](https://docs.github.com/en/rest/apps/apps#create-an-installation-access-token-for-an-app).
4. List the entire accessible repository set.
5. Check the pinned commit and chart.
6. [Revoke the token](https://docs.github.com/en/rest/apps/installations#revoke-an-installation-access-token) on exit.

A failed revocation blocks a pass. After an interruption, allow outstanding tokens to expire before you retry.

For an isolated rehearsal, use [temporary source verification](temporary-source.md) before you install persistent access. The host verifies that GitHub rejects the revoked token even if Argo CD has cached a successful comparison.

### Install persistent access

For persistent access, each [Argo CD repository Secret](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/#repositories) belongs in the selected controller's `argocd` namespace. It carries the specific HTTPS URL ending in `.git`, the App ID, installation ID, and key.

Use the installer's trusted delivery path. Restrict Secret read access and protect storage at rest. When decommissioning, rotate or revoke the App key. Never print the Secret or share a wildcard credential across repositories.

Before you authorize a sync, do the following:

1. Have each running controller read its own approved revision.
2. Verify the expected path and rendered objects.
3. Test that swapped credentials fail in isolation.
4. Confirm that no automatic sync occurred.

A successful REST read still requires this controller comparison.
