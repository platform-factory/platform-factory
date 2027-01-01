# Try it on a laptop

Run a Python service, create a local Git repository, and preview the Kubernetes resources that it would use. The example uses a [tested revision of platform-domains](https://github.com/platform-factory/platform-domains/tree/c6e025571567db91fed6a35b01ec3ecdc26b829e). Nothing in this walkthrough publishes your code or changes a cluster.

## Run the Python demo

You need Git and Python 3.10 or later. You don't need a cloud account, Docker, or a cluster. The [sample service](https://github.com/platform-factory/platform-domains/blob/c6e025571567db91fed6a35b01ec3ecdc26b829e/examples/python-http/PYTHON.md) uses the Python standard library.

Clone the repository, check out the tested revision, and run the sample service's check:

```bash
git clone --no-checkout https://github.com/platform-factory/platform-domains.git
cd platform-domains
git checkout --detach c6e025571567db91fed6a35b01ec3ecdc26b829e
python3 examples/python-http/server.py --check
```

The check starts a temporary server on loopback, verifies the greeting and readiness response, and stops the server. Expect the output `{"/": 200, "/healthz": 200, "/missing": 404}`. The last request checks that an unknown route returns `404`.

To keep the service running, use `python3 examples/python-http/server.py`. For the optional Docker check, use `bash examples/python-http/check.sh`.

<a name="try-a-domain-registration"></a>

## Start a new service

The following steps install PyYAML and run `./pf new`, which creates a local repository and makes its first commit.

1. In the same `platform-domains` checkout, check your Git name and email. The starter creates a separate repository, so it normally uses your global settings. Run these commands locally, and keep the output private.

   ```bash
   git config --global user.name
   git config --global user.email
   ```

   If you publish the repository, anyone can read the commit identity. To keep your email private, use a GitHub no-reply address.

2. Install PyYAML in a virtual environment, and create the starter.

   > **Caution:** Skip the four steps that `./pf new` prints. The first publishes your repository and its history on GitHub.

   ```bash
   python3 -m venv .venv
   . .venv/bin/activate
   python3 -m pip install -r requirements.txt
   ./pf new status-api --domain orders --profile http
   ```

You have a local Git repository, `status-api`, beside `platform-domains`. It has a folder for each environment (`k8s/dev`, `k8s/staging`, and `k8s/prod`) and no application source. Each environment folder contains one folder for each workload, which is a part that runs on its own. You start with one workload, `status-api`. Every environment starts with `tag: unpublished`, which means that nothing is released.

If you later decide to publish the repository, review the actual commit first. The running service starts with a private endpoint, but the [registration process](design/workload-delivery.md#add-a-service) requires a public repository.

## See what a cluster would get

You need [Helm](https://helm.sh/docs/intro/install/) 3.19.4 and internet access. A Helm chart is a template that turns a few settings into Kubernetes YAML.

To preview the resources for the development environment, follow these steps from the `platform-domains` checkout:

1. In `../status-api/k8s/dev/status-api/values.yaml`, replace the `tag: unpublished` line with the following two example lines. Keep their indentation the same as the line that you replace. A release names a tag for people to read, and the digest of one exact image:

   ```yaml
       tag: a1b2c3d4e5f6-20260101T090000Z
       digest: sha256:0000000000000000000000000000000000000000000000000000000000000000
   ```

2. Download the chart, and render the YAML:

   ```bash
   helm dependency update ../status-api/k8s/dev/status-api
   helm template status-api ../status-api/k8s/dev/status-api --namespace orders
   ```

   Expect a private Service and a Deployment with the security settings, health check, and shutdown pause filled in. The image doesn't exist, and nothing is sent to a cluster.

3. When you finish, delete the `status-api` folder.

## Choose another kind

Instead of `http`, the profile can be `worker`, `job`, or `cronjob`. For a working Python API, use `--template python-webapi` in place of `--profile http`. Give each service a different name. For promotion and rollback, see [How a release moves](design/workload-delivery.md#how-a-release-moves).

## Get help

If a step fails, do the following:

1. Remove tokens, cookies, account IDs, email addresses, private hostnames, and local paths from what you plan to share.
2. In [Discussions](https://github.com/platform-factory/platform-factory/discussions), share the step, your platform, and the shortest error message that explains the problem.

Don't post suspected exposures or other security problems there. Instead, [report them privately](https://github.com/platform-factory/.github/blob/main/SECURITY.md).
