# ADR-0031 · `main` holds only the current design

Status: Accepted · December 28, 2026 · changes the rules that decision records and test predictions are never removed

## Decision

These pages describe the design that runs today, plus the test records behind it. Earlier designs leave `main` here, in `platform-config`, in `platform-bootstrap`, and in `edge-config`. Whole repositories that belong to the old design, such as `systems`, are a separate step.

| What left | Last version |
|---|---|
| The single-cluster platform: its decisions (ADR-0001 to ADR-0025), build logs, diagrams, and research | [Documents](https://github.com/platform-factory/platform-factory/tree/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs) and [research](https://github.com/platform-factory/platform-factory/tree/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/research) |
| The design of the archived production controls (ADR-0027) and its test record | [`platform-factory`](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0027-enterprise-release-and-operations.md) |
| The files behind v0.2.0 | [`platform-factory`](https://github.com/platform-factory/platform-factory/tree/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/releases) |
| The single-cluster code | [`platform-config`](https://github.com/platform-factory/platform-config/tree/cf23fbb5d048c3b5cb8968d183fb3ed65c875d41) and [`platform-bootstrap`](https://github.com/platform-factory/platform-bootstrap/tree/eaf2e631fbb7cbd837c16caa69f68c3e6414a0b1) |

ADR-0026, ADR-0028, ADR-0029, and ADR-0030 still apply, except where they describe a stricter release. A service's release no longer fixes an exact configuration, as ADR-0026 asked. The cluster also no longer refuses an image just because the release did not name it, as ADR-0028 says. It accepts any release tag from that service's registry path. We changed where their links to removed pages point, and nothing else in them.

ADR-0001 to ADR-0025 were written for the single-cluster platform. A few of their ideas still hold, such as the approval boundary (ADR-0001) and keeping public routes in `edge-config` (ADR-0002).

## Why

Platform Factory is a reference that people copy and adapt. A new reader met several generations of the design at once and had to work out which one was real. Most pages described something that no longer runs.

[ADR-0028](0028-archive-the-production-controls.md) already said that `main` should hold only what a new owner needs. This applies the same rule to the documents.

## Consequences

- Git history is kept. The clusters and the image publishing rule point at exact commits, so rewriting history would break them.

  > **Update · December 31, 2026.** This repository's history was rewritten once, to remove private information. Its commit IDs changed, and its earlier issues and pull requests are no longer public. No cluster or publishing rule points at this repository. The other repositories kept their history.

- A decision that no longer applies is removed. The decision that replaces it links to the last version.
- Test records stay while they describe the current design. We still never change a result to look better.
- Old links to removed pages on `main` stop working. Links to an exact commit still work.
