# ADR-0028 · Archive the production controls

Status: Accepted · December 16, 2026 · stops work on the controls in [ADR-0027](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0027-enterprise-release-and-operations.md), which stays unedited as a design that was tested locally and never switched on.

> **Update · December 31, 2026.** The build and registration limits below describe December 16. Today [registration](0033-one-file-per-service.md) uses workload profiles, and [approved services](https://github.com/platform-factory/platform-workflows#publish-a-service) can use a shared publisher. Hello World retains its original workflow.

## Decision

Platform Factory is a reference that people copy and adapt. Everything on `main` should be something a new owner needs to run, understand, or change. The controls from ADR-0027 leave `main`, and [one page](../production-controls.md) explains the approach, when to add each control, and where its last version is.

1. **Archived.** The policy engine, release gate, production access, reassessment, security log project, alert routing, and signed builder.
2. **One way to build.** A service's own Dockerfile is the build definition. This replaces the platform-owned recipes and automatic patch rebuilds in D18-D20 of ADR-0027. A pinned platform workflow still does the publishing, and registration still limits the language and version. Today that workflow supports Hello World only.
3. **Fewer repositories to install.** The installer no longer needs `platform-policies`, `edge-config`, or `systems`. The older single-cluster setup still uses the last two.

## Why

None of the controls guarded a live environment. Together they were about 20,000 lines that every copy would have to read, patch, and keep compatible. The signed builder also needed a separate signing service or GitHub Enterprise Cloud, and it supported two languages. The remaining Hello World workflow uses GitHub's own signing, which also needs Enterprise Cloud when the repository is private.

## Consequences

- The cluster does not check where an image came from. Hello World's signed build record has to be checked by hand. Anyone who gains write access to the image registry could add an image, but cluster rules still refuse one that the release did not name.
- Installation files with a `signing` section are refused. Remove the section and use a fresh installation directory.
- The archived code gets no security updates.
- Bringing a control back needs a new decision that names the problem it solves.
