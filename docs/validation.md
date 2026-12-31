# Results of the December 2026 trial

This page covers the private trial of December 13, 2026, with development and staging only. For production and the public address, see [the live run](build-log/live-run.md) and [the sign-in test](build-log/sign-in-page.md).

On December 13, 2026, one management cluster provisioned two workload environments on Google Cloud. Each ran the same private Hello World service in its own Orders namespace. The trial used a platform-owned repository and synthetic identities.

A [second installation](build-log/isolated-rehearsal.md) used hosted Terraform from empty state. The operator corrected service account grants during management setup. After setup, one scoped request delivered a fresh development environment in 19 minutes 59 seconds, with no manual repair of the handoff. On replay, the same request kept the same running pod.

A separate [clean management installation](build-log/clean-bootstrap.md) verified the revised identity sequence. The federated runner bootstrapped both Terraform roots after the planned administrator grants. All 18 managed resources were unchanged on repeat plans.

The following table lists the questions that these tests asked and the result for each:

| Question | Observed result |
|---|---|
| Can the environments release independently? | [Development released and rolled back](build-log/development-pilot.md#independent-releases) with the management Argo CD application controller paused. Staging kept its original pod and image. Config Connector, the cloud control planes, and GitHub stayed online. |
| Can a workload choose a different image? | [Admission denied the changed image](build-log/development-pilot.md#what-ran). Both clusters served the greeting and health check privately. |
| Can a team observe only its own namespace? | A [synthetic observer](build-log/development-pilot.md#registration-and-access) could read workloads in a test namespace. It could neither change them nor read Secrets or pods in Orders. A real directory login remains untested. |
| Can services share data and retain separate access? | [Removing a bucket reader](build-log/development-pilot.md#shared-storage) preserved the object and writer access. A different namespace couldn't read it. A [private PostgreSQL and Pub/Sub test](build-log/isolated-rehearsal.md#authorization-and-data) also verified separate grants and revocation by using operator-created probes. |
| Can Kubernetes run a scheduled task? | A [temporary CronJob](build-log/development-pilot.md#scheduled-execution) ran a fixed diagnostic in the approved image and exited successfully. This was an operator test. |
| Can the platform collect telemetry? | The development collector received all three signals. A [separate local backend](build-log/isolated-rehearsal.md#delivery-and-operations) retained correlated logs, traces, and HTTP metrics across a restart. Delivery to an on-call owner remains open. |
| What survived recovery? | [Restoring a database backup](build-log/isolated-rehearsal.md#recovery-boundaries) recovered the earlier row and retained the access revocation. Recreating both Argo CD roots preserved the running workload. The clusters stayed online. |
| What protected the test traffic? | [Private proxy checks](build-log/development-pilot.md#private-traffic) exercised TLS and synthetic JSON Web Tokens (JWTs). The kgateway controller ran in disposable local clusters. The separate Istio test used temporary pods. |

## Later evidence

On December 31, 2026, the [development recovery drill and shared telemetry checks](build-log/README.md#operations-and-recovery) covered email alerts, rollback of a faulty admission rule, and delivery of container logs and metrics. The December 13 trial used a different collector. Its trace test doesn't establish that the shared environments store traces.

## Open work

The following areas still need work:

- **Setup.** The [identity setup](https://github.com/platform-factory/platform-bootstrap/pull/56) requires a separate administrator. Repeat the installation with a new operator. Billing capacity needs independent confirmation. The tested handoff required a prestarted registry watcher.
- **Ownership.** The registration trial simulated review. That tool has been removed. A service starts with a merge in [`platform-apps`](design/workload-delivery.md#add-a-service), and no second person has to approve it. An empty Google Group received the observer bindings in the second installation. An independent human approval, a real member login, and removal through the directory remain untested.
- **Production.** Mesh policy, external monitoring, alerts to a person on call, and recovery of a whole cluster remain open.

[Detailed observations](build-log/development-pilot.md) · [Test criteria and grades](build-log/README.md#results) · [Installation planning](installation.md)
