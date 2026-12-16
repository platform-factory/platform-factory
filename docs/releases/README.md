# Publishing a guide preview

[Enterprise candidate and verification boundary](enterprise-candidate/README.md). The published preview remains unchanged.

The guide tag identifies a document set. Each release folder records its own public repository commits and pilot observations. [v0.2.0](v0.2.0/README.md) is the first snapshot with a machine-readable [manifest](v0.2.0/manifest.json). The [v0.1.0 release](https://github.com/platform-factory/platform-factory/releases/tag/v0.1.0) keeps its original guide and evidence.

## Prepare a candidate

1. Choose the version, scope and comparison point. Keep the previous release and its evidence intact. Add a new folder containing release notes, migration guidance and a manifest. Record full commit IDs for the companion sources and separate pins for the overlays, controllers, domain and any candidate build. Do not treat the tip of the workload repository as a deployed release.
2. Link each new claim to a dated build log. Record the starting conditions, manual actions, failures, observations, recovery and remaining limitations. Keep cloud account details, credentials, Terraform state and raw operator logs private.
3. Recheck the companion repositories from clean sources. Exercise the quickstart, both pilot selections, registry and infrastructure tests, and the documented negative cases. If a cloud rehearsal is required, confirm its scope and budget first. Retire only the resources created for the test and verify the original installation.
4. Update the preview paths in the [evidence workflow](../../.github/workflows/trial-evidence.yml) and the tests when adding a version. Keep the previous pins available. Check the README, quickstart, installation, validation, and release links before merging.

For v0.2.0 use a virtual environment with Python 3.10 or later and PyYAML 6.0.3. Run these commands from the guide root. Use a new destination for checkout.

```sh
python3 -B docs/build-log/check_trial.py
python3 -B docs/releases/snapshot.py v0.2.0 --checkout ../pf-test-v0.2.0
python3 -B docs/releases/snapshot.py v0.2.0 --verify ../pf-test-v0.2.0
PF_SNAPSHOT=../pf-test-v0.2.0 python3 -B docs/releases/test_snapshot.py
```

## Publish and verify

Merge the reviewed guide PR after checks pass. Compare its Git tree with the resulting commit on the default branch. Create a GitHub prerelease targeting that exact commit. Include the manifest and its SHA-256 checksum. Leave the existing tags and deployed workload selections in place.

Verify the published tag and release flags, download the assets and compare the manifest with the tagged file. Follow the tagged quickstart in a fresh checkout. Check the organization profile against the published release URL, then update its preview link. Record the tag, commit, source revisions and verification results.

If a published preview has a defect, describe its impact on the release page and publish a corrected version. Preserve the original tag. Reverting a guide does not roll back applications or infrastructure.
