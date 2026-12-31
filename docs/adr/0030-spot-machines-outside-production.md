# ADR-0030 · Spot machines outside production

Status: Accepted · December 28, 2026 · replaces "on-demand" nodes in [ADR-0009](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0009-corp-real-posture-over-cost.md) for management, development, and staging. Production does not change.

## Decision

Management, development, and staging run on Spot machines. These are spare Google capacity, sold at a discount, that Google can take back at any time. Production stays on regular machines.

## Why

These clusters run all day and serve no customers. When this was decided, the listed Spot price for the `e2-standard-2` machines used here was about 40% lower [C1].

A lost machine means something different in each cluster:

| Cluster | When Google takes a machine back |
|---|---|
| Development, staging | The environment is down until a new machine starts. |
| Management | Changes to the environments wait. The environments keep running, because each has its own Argo CD. |
| Production | The public service would go down, because it runs as one copy on one machine. |

ADR-0009 chose regular machines so that this build would behave like a company's. That reason still holds for production.

## Consequences

- Google does not promise that a Spot machine is available [C2]. Each cluster uses one zone, so a shortage there could keep it down. To recover, go back to regular machines.
- A container gets about 15 seconds to stop, however long a pause it asks for [C2]. A release test in staging can fail for this reason alone.
- Google cannot switch an existing pool to Spot [C3]. In development and staging, the Spot pool has its own name, so it starts before the old pool is removed. Management keeps its pool name, which the installer checks, so it has no machines during the change.
- Do not put data that exists nowhere else on these machines.
- Before moving production to Spot, run more than one copy of each service on more than one machine.

## Evidence

[C] means confirmed with Google, read on December 28, 2026. We have not yet seen Google take a machine back.

- [C1] Google Cloud's exported price list, November 23, 2026. Spot prices change.
- [C2] Google Cloud, [Spot VMs in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/spot-vms)
- [C3] Google Cloud, [Run workloads on Spot VMs](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/spot-vms)
