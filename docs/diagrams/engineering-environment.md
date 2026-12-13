# From a pull request to a running service

> **Earlier single-cluster example.** For the Orders domain and Hello World, see [management and workload clusters](management.md) and [how a release is selected](../design/workload-delivery.md).

A platform team decides how to create infrastructure, grant access and deploy workloads. A service team uses those decisions each time it ships a release. This diagram follows the Google Cloud example, [svc-hello](https://github.com/platform-factory/svc-hello), from a pull request to a restart alert.

```mermaid
flowchart TD
    TF["Terraform"] -->|creates| GKE["Google Kubernetes Engine"]
    TF -->|installs| CD["Argo CD"]
    Config["Shared charts and policies"] --> CD
    Owner["Service definition in systems"] --> CD
    Route["Route in edge-config"] --> CD
    PR["Service pull request"] --> CI["GitHub Actions checks"]
    PR -->|merge| Git["Deployment and database request on main"]
    Git --> CD
    CD -->|syncs| GKE
    Dev["Developer"] -->|builds and pushes| Registry["Artifact Registry"]
    Registry -->|supplies the image| Pod["Service pod on GKE"]
    GKE -->|runs| Pod
    GKE -->|Config Connector provisions| SQL["Cloud SQL"]
    Pod -->|reads and writes| SQL
    Pod -->|restart count| Monitor["Cloud Monitoring"]
    Monitor -->|incident names the namespace| Incident["Operator checks the namespace label"]
    Incident -.->|looks up the owner| Team["Team and repository in systems"]
```

## Follow a release

1. **Register the service.** The [service definition](https://github.com/platform-factory/systems/blob/main/tenants/svc-hello.yaml) names the owner and source repository. The platform uses it to configure access, a namespace, an image registry and Argo CD applications.
2. **Test the change.** [GitHub Actions](https://github.com/platform-factory/svc-hello/blob/main/.github/workflows/validate.yml) builds the code, runs tests against PostgreSQL and checks the manifests and database request. GitHub requires only `go-test` to pass for this service.
3. **Publish the image.** A developer runs [the build and push steps](https://github.com/platform-factory/svc-hello/blob/main/Makefile) locally and updates the deployment with the image tag. Argo CD syncs the manifests when they reach `main`.
4. **Connect the dependencies.** The platform renders the [database request](https://github.com/platform-factory/svc-hello/blob/main/claims.yaml) and the [route](https://github.com/platform-factory/edge-config/blob/main/external/svc-hello/hello-internal.yaml) separately. Config Connector provisions Cloud SQL. A GKE Gateway serves the route.
5. **Find the owner.** In a [controlled restart test](../build-log/m3-approval-boundary.md#c-12--the-spine-joins-an-alert-to-a-team-and-a-repo), an operator read the incident, checked the namespace label in the cluster and found the `payments` team in the original service definition. The dotted arrow shows that manual lookup. The alert had no notification channel.

For your environment, decide how to promote and roll back releases, what service health looks like and who gets paged. See [production considerations](../../README.md#adapting-the-design-for-production) and [who reviews each change](approval-boundary.md).
