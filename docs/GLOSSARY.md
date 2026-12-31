# Glossary

## Management and domains

The [management diagram](diagrams/management.md) shows the boundaries introduced by [ADR-0026](adr/0026-management-and-domain-boundaries.md).

**Management cluster.** Terraform creates this GKE cluster. It runs Argo CD and Config Connector to provision environments and to apply their networks and machine access. An installer sets up each environment’s own Argo CD.

**Environment.** A deployment target, such as development, staging or production. [A fork chooses its own](adr/0037-environments-as-files.md). Each has its own platform project, Shared VPC and workload cluster.

**Domain.** A team’s ownership boundary. Orders has one namespace and one resource project in each approved environment. Its resource project attaches to the environment’s Shared VPC as a service project.

**Owning group.** The domain records a logical owner. The [two mappings](design/workload-delivery.md#connect-people-to-a-domain) select a GitHub review team and an existing Google Group for environment access. Workloads have separate identities.

**Workload.** One independently released containerised application, worker or job. Each has its own repository and Kubernetes service account. Multiple workloads may belong to the same domain.

**Environment network.** An environment's private network: its address ranges, its way out to the internet and the rule that lets in Google's health checks. The files are in [platform-network](https://github.com/platform-factory/platform-network), one folder for each environment. Production's folder also holds the public address, its certificate and the web firewall. [See why](adr/0035-networks-in-one-repository.md).

**Machine access.** What a cluster's machines may do in Google Cloud: send logs and metrics, and download images. The files are in [platform-access](https://github.com/platform-factory/platform-access): one folder for each environment, and `images` for the service images they share. Access for people and for services is separate. [See why](adr/0034-machine-access-in-one-repository.md).

**Publish rule.** The setting that tells Google Cloud which GitHub workflow may upload service images, at one exact commit. It is in the `images` folder of platform-access.

**Service file.** The one file in [platform-apps](https://github.com/platform-factory/platform-apps) that puts a service on the platform: `<domain>/<service>.yaml`. It names the repository's ID, the path, the state and each workload with its kind. A merge goes live by itself. [See how to add a service](design/workload-delivery.md#add-a-service).

**Release.** The image an environment runs, named in the workload's own repository. A service or worker names a tag, and the merge is the release. A job or scheduled job names an exact image by digest, and a person starts each release. [See how a release moves](design/workload-delivery.md#how-a-release-moves).

**Workload.** One part of a service that runs on its own: a web server, a worker, a job or a scheduled job. Workloads of one service share its repository and its image. Each has its own identity.

**Path.** The environments a service's releases go through, in order. `reference@1` is development, staging, production. A published path never changes. [platform-config](https://github.com/platform-factory/platform-config/tree/main/fleet#environments-and-paths) lists them.

**Application and ApplicationSet.** An Application is Argo CD's record of one thing to deploy from Git. An ApplicationSet makes Applications from a list. One reads the service files. In production, another reads the public route files.

**Workload chart.** A versioned template that turns a short list of settings into the Kubernetes YAML for one service. Services share [one chart](https://github.com/platform-factory/platform-blueprints), and each environment names its version. It is separate from the fleet chart, which sets up a cluster's domains and rules.

## Decisions and tests

**ADR.** An architecture decision record: one decision, why we made it and its date. We don't rewrite a decision after it is on `main`. A new one replaces it. [See the current decisions](adr/README.md).

**Approval boundary.** The rule the design is built on. Everything a team ships lives in its own repository. A change goes to a shared repository only when someone outside the team has to approve it.

**Admission rule.** A check the cluster runs before it accepts a change. For example, it refuses an image from outside the service's registry path. It cannot tell whether a person reviewed the change on GitHub.

**C-36 to C-40.** Five predictions about the private trial, written before their results were graded. [The results page](build-log/README.md#results) lists them and explains the grades.
