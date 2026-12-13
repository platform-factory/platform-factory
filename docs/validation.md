# What the preview demonstrated

On 13 December 2026, one management cluster provisioned two workload environments on Google Cloud. Each ran the same private Hello World service in its own Orders namespace. The trial used a platform-owned repository and synthetic identities.

| Question | Observed result |
|---|---|
| Can the environments release independently? | [Development released and rolled back](build-log/development-pilot.md#independent-releases) with the management Argo CD application controller paused. Staging kept its original pod and image. Config Connector, the cloud control planes and GitHub stayed online. |
| Can a workload choose a different image? | [Admission denied the changed image](build-log/development-pilot.md#what-ran). Both clusters served the greeting and health check privately. |
| Can a team observe only its own namespace? | A [synthetic observer](build-log/development-pilot.md#registration-and-access) could read workloads in a test namespace. It could neither change them nor read Secrets or pods in Orders. A real directory login remains untested. |
| Can services share data and retain separate access? | [Removing a bucket reader](build-log/development-pilot.md#shared-storage) preserved the object and writer access. A different namespace could not read it. Database permissions remain a separate test. |
| Can Kubernetes run a scheduled task? | A [temporary CronJob](build-log/development-pilot.md#scheduled-execution) ran a fixed diagnostic in the approved image and exited successfully. This was an operator test. |
| Can the platform collect telemetry? | The development collector received application logs, metrics and traces. It counted the signals locally. No external backend or on-call notification was tested. |
| What protected the test traffic? | [Private proxy checks](build-log/development-pilot.md#private-traffic) exercised TLS and synthetic JWTs. The kgateway controller ran in disposable local clusters. The separate Istio test used temporary pods. |

## What still needs work

- **Setup.** The first deployment needed manual billing and registry work. Hosted Terraform runs used short-lived credentials after the initial local apply.
- **Ownership.** The registration demo simulates owner review. The trial did not demonstrate a live, independent approval or grant a real Google Group access.
- **Production.** Public traffic, permanent mesh enforcement, external monitoring, production recovery and cost controls remain outside the trial. The example image passed its scan threshold with three medium findings.

[Detailed observations](build-log/development-pilot.md) · [Test criteria and grades](build-log/claims-register.md#scoreboard) · [Installation planning](installation.md)
