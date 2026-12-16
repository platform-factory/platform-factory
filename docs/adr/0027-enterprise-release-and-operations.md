# ADR-0027 · Enterprise release and operating authority

13 December 2026. Accepted design for the local implementation candidate. The pilot described by [ADR-0026](0026-management-and-domain-boundaries.md) retains its current settings.

## Decision

A domain team owns its software, releases and operational response. The platform controls how a managed artifact is built and what the release may change. The enterprise selects who may accept risk and which controls must become stricter. This separation permits a routine domain release without giving application contributors cluster administration.

| Boundary | Decision and consequence |
|---|---|
| D1–D5 | Enterprise security owns policy. Platform engineering owns its implementation. A protected reader verifies the final target, independent reviews and signing authority. Production requires a domain peer. Extra approval follows risk or enterprise policy. Approved exceptions expire automatically. |
| D6–D7 | Engineers may seal domain application values. Workloads consume only assigned credentials. Production human reads default to a scoped window. A standing override needs explicit policy. Key custody remains separate. |
| D8–D11 | Organization members may propose changes except where restricted. Ownership, review membership and runtime grants are independently resolved. Domain engineers operate through narrow actions. The enterprise owns authentication, MFA, recovery and revocation evidence. |
| D12–D14 | Platform engineering runs collection. Each domain owns service health, notifications and extensions. Security rules are mandatory. Collectors export logs, metrics and traces independently over authenticated paths. |
| D15–D17 | Security has independent custody of audit and security copies in a managed or supplied project. Operational telemetry retention stays with its backend. Teardown preserves the security project. Locks require separate authorization. |
| D18–D20 | Only versioned platform workflows and platform-owned recipes can yield deployable artifacts. The team selects supported runtime versions and major changes. Patches rebuild the affected pinned sources. |
| D21–D23 | Keep candidates restricted. Check current findings at deployment. An exception never waives trusted signatures or stops a fix. Verify exact provenance at promotion and again on the child, including restarts and rollbacks. |
| D24 | Disaster recovery and continuity planning belong to the enterprise. The original assessment finding remains open. Release rollback and retention remain in scope. |

## Consequences

A verification outage blocks new authorizations. Preserve the running service and investigate the failure. The enterprise must decide acceptable evidence ages and handling of a vulnerable reschedule before enabling enforcement. The isolated example rejects requests whose current evidence cannot be verified. The platform cannot adopt an untrusted image just because it previously ran.

The new execution path is optional during migration. Real credentials, group maps and exception details remain private. External governance integration is deferred. See [local evidence](../build-log/enterprise.md) and [migration gates](../releases/enterprise-candidate/README.md).
