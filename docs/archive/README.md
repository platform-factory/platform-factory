# Project history and research

Use the [current architecture](../diagrams/management.md), [eight decisions](../adr/README.md) and [validation summary](../validation.md) for the management-based design. This archive preserves the earlier work and its original evidence. Historical documents retain their dates and repository names.

## How this was built

Ronak Patel maintains Platform Factory. Coding agents helped implement, test and document the platform under his direction. The maintainer also directed merges and assessed the results. Two accounts controlled by the same person do not establish independent review. See the [original account of the method](https://github.com/platform-factory/platform-factory/blob/b481bc3dd6c8c576d375e0e9008e874fbd5814a8/README.md#how-this-was-built).

## Decision history

- [Original decisions and later changes](../adr/history.md) records the reasoning behind earlier architectures and which decisions changed.
- [The single-cluster design](../diagrams/engineering-environment.md) used the System registry and a Go service with PostgreSQL. Its [admission and review rules](../diagrams/approval-boundary.md) and [lessons](../LESSONS.md) describe that installation.
- [Alert ownership](../build-log/m3-approval-boundary.md#c-12--the-spine-joins-an-alert-to-a-team-and-a-repo) followed a restart alert back to a team and repository in the earlier build.
- [The factory research](../design/factory-framing.md) explored how automation could earn more authority. The project [retired that experiment](../adr/0025-the-agent-layer-is-not-pursued.md) before autonomous merging ran on a workload. Developers can still use their own coding agents.

## Evidence and dates

The [build logs](../build-log/README.md) link to predictions, observations and qualifications. The [register](../build-log/claims-register.md) preserves the original claims. Some early registration dates lack external corroboration. See the [timeline and exceptions](https://github.com/platform-factory/platform-factory/blob/b481bc3dd6c8c576d375e0e9008e874fbd5814a8/README.md#what-pre-registered-means-here).

[Milestone releases](https://github.com/platform-factory/platform-factory/releases) · [Citable archive](https://doi.org/10.5281/zenodo.22848132) · [Attribution](../../NOTICE)
