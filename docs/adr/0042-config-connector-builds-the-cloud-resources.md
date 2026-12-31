# ADR-0042 · Config Connector builds the cloud resources

Status: Accepted · December 31, 2026 · explains a choice that [ADR-0026](0026-management-and-domain-boundaries.md) makes without giving the reason

## Decision

**Config Connector creates each environment's projects, network, and cluster in Google Cloud.** It is Google's [open source add-on for Kubernetes](https://docs.cloud.google.com/config-connector/docs/overview). An object on the management cluster describes a cloud resource, and a controller there makes the real one match.

Terraform creates the management cluster, installs Argo CD on it, and holds the access rights that only an owner may change. It keeps owning those.

## Why

**An earlier version used Crossplane. It worked, but it was more complex than it needed to be.** We had to write and manage Crossplane's own layer: composite resource definitions (XRDs), which define a request, and Compositions, which turn it into cloud resources. To follow one request from Git to Google Cloud, a reader had to understand both of those, a pipeline of three functions, a separate object for environment settings, and a provider that runs one pod for each Google service. The [earlier record](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0017-config-connector-engine-platform-rendered-forms.md) has the details. It belongs to the retired single-cluster design, and only its reasons for leaving Crossplane carry over.

**This installation runs only on Google Cloud.** Crossplane's support for several clouds gave us nothing we used. Config Connector is Google's own, and it is easier to understand and operate.

**We use Terraform to start management, and stop there.** After that cluster exists, Argo CD applies the network files and starts the job that declares the projects and the cluster. Config Connector keeps working on all of them, so the same Kubernetes tools show an environment and the cloud resources under it.

## Consequences

- **It works only with Google Cloud.** The same design on AWS needs a different tool, such as AWS Controllers for Kubernetes.
- **The management cluster holds a lot of power.** Whoever controls it can act as every identity on it.
- **Config Connector can report `Ready` after an access grant is gone from Google Cloud.** A person runs a comparison script, described in [ADR-0034](0034-machine-access-in-one-repository.md), to find the difference. Nothing runs it on a schedule.
- **Removing a file from Git leaves the cloud resource running.** We set it up that way, so a mistake cannot take a network away from a running cluster. An administrator removes the resource by hand.
