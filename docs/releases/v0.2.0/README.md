# Platform Factory v0.2.0

**Automated environment provisioning · Technical preview**

Start with the [Python demo](../../TRY-IT.md#run-the-python-demo) on a laptop. For the infrastructure walkthrough, [check out the nine companion repositories](../../installation.md#get-the-v020-sources) using the [release manifest](manifest.json). The tag identifies this guide and its evidence. Each companion repository keeps its own history.

## What changed since v0.1.0

| Area | What you can verify |
|---|---|
| Management setup | The revised identity sequence completed a [clean hosted bootstrap](../../build-log/clean-bootstrap.md). Repeat plans left 16 core resources and two Helm releases unchanged. |
| Environment creation | One preapproved development request reached a private, responding workload in **19 minutes 59 seconds**. Replaying the request preserved both project numbers, the cluster and the running pod. An operator had already configured the installation, provided private settings and started the registry watcher. [Handoff timeline](../../build-log/isolated-rehearsal.md#one-workload-environment-request) |
| Developer experience | The quickstart runs a Python service and simulates approval, repository generation and replay. The container starter covers HTTP, worker, Job and CronJob profiles. The cloud example still uses the separate .NET Hello World service. [Workload guide](../../design/workload-delivery.md) |
| Release controls | Mandatory configuration checks cover the selected overlays, digest admission and the historical development selection used for staging. The publisher signed a candidate. Verification rejected a different source commit. [Build evidence](../../build-log/isolated-rehearsal.md#delivery-and-operations) |
| Operations | Local tests covered TLS and JWT rejection, telemetry correlation across a backend restart, and firing and resolved alerts at test receivers. [Alert rehearsal](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet/observability#test-orders-alert-routing-locally) |
| Recovery | A private PostgreSQL backup restored the original row and retained an access revocation. Both Argo CD roots were recreated while their clusters remained online. [Recovery evidence](../../build-log/isolated-rehearsal.md#recovery-boundaries) |

## Verification before publication

The release checks covered 152 Python tests across the registry, management, configuration, gateway and snapshot suites, plus six Terraform mock tests. Separate integration checks ran the Python demo from a fresh checkout, verified the Hello World container, exercised gateway authentication and alert routing, and queried the telemetry backend after restart. The build attestation verified for the selected signer and source. Changing the expected source caused verification to fail.

## What the manifest identifies

The source snapshot lists the inputs for local review. The environment selections record older workload commits and immutable image digests that actually ran in development and staging. The development controller and Orders domain also have separate pins. The earlier rehearsal section identifies the bootstrap, activation and retirement commits used for the timed trial. Keep the activation commit for historical inspection only.

The signed candidate is listed separately. Neither environment selected it. Its scan reported three medium OpenSSL findings. The checker compares source files and Git objects. It does not contact the cloud, verify a live signature or grant registry access.

## Verify the release files

Download `manifest.json` and `SHA256SUMS` from the same GitHub prerelease into an empty directory. In that directory run `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Linux. Compare the manifest with the copy in the tagged guide. Matching files confirm consistency. The checksum alone does not authenticate the publisher.

## Upgrade

- **Local evaluation.** Keep existing checkouts. Use a new directory for the [quickstart](../../TRY-IT.md#run-the-python-demo) or the [complete snapshot](../../installation.md#get-the-v020-sources). To revisit the previous guide, use [v0.1.0](https://github.com/platform-factory/platform-factory/releases/tag/v0.1.0).
- **Existing pilot.** Publishing this guide changes no cluster or workload. Compare each pinned revision with your own, review changes to workflow trust and preserve state, registry permissions, identities and release selections. Existing installations use full plans. The identity-only step is for a fresh bootstrap. Stop on any proposed replacement or deletion.
- **New installation.** Review [prerequisites and trust](../../installation.md#2-establish-trust-before-creating-clusters) first. Clear the example release lists and keep both bootstrap requests off until the target and billing scope are verified. A new source checkout cannot undo a cloud change. Use the [release rollback walkthrough](../../design/workload-delivery.md#a-release-and-rollback-in-development) for the application.

## Limits

Live registration remains disabled for the generic starter. Independent approval, real team sign-in and removal, permanent ingress, external monitoring, on-call receipt, cluster replacement and production recovery remain open. Verify ownership mappings in each installation. The published starter and example Orders record refer to teams whose permissions still need configuration. Review the [validation summary](../../validation.md) and [security boundaries](../../security.md) before adapting the source.

[Publishing checklist](../README.md) · [Project home](../../../README.md)
