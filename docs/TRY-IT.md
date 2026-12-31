# Try it on a laptop

Run a Python service, create a local Git repository and preview the Kubernetes resources it would use. The example uses a [tested revision of platform-domains](https://github.com/platform-factory/platform-domains/tree/2797f59f2643f22e8b078240e6a46f4723192e8b). Nothing in this walkthrough publishes your code or changes a cluster.

## Run the Python demo

Start with Git and Python 3.10 or later. The [sample service](https://github.com/platform-factory/platform-domains/blob/2797f59f2643f22e8b078240e6a46f4723192e8b/examples/python-http/PYTHON.md) uses the Python standard library. No cloud account, Docker, cluster or .NET SDK is needed.

```sh
git clone --no-checkout https://github.com/platform-factory/platform-domains.git
cd platform-domains
git checkout --detach 2797f59f2643f22e8b078240e6a46f4723192e8b
python3 examples/python-http/server.py --check
```

The check starts a temporary server on loopback, verifies the greeting and readiness response, and stops it. Expect `{"/": 200, "/healthz": 200, "/missing": 404}`. The last request checks that an unknown route returns 404.

Run `python3 examples/python-http/server.py` to keep the service running, or `bash examples/python-http/check.sh` for the optional Docker check.

<a name="try-a-domain-registration"></a>

## Start a new service

Continue in the same checkout. The next steps install PyYAML and run `./pf new`, which creates a local repository and makes its first commit.

**Check your Git name and email first.** The starter creates a separate repository, so it normally uses your global settings. Run these commands locally and keep the output private.

```sh
git config --global user.name
git config --global user.email
```

Anyone can read the commit identity if you publish the repository. Use a GitHub no-reply address if you want to keep your email private. Review the actual commit before publishing.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
./pf new status-api --domain orders --profile http
```

You now have a local Git repository, `status-api`, beside `platform-domains`. It has a folder for each environment, `k8s/dev`, `k8s/staging` and `k8s/prod`, and no application source. Inside each is one folder for each workload, a part that runs on its own. You start with one, `status-api`. Every environment starts with `tag: unpublished`, which means nothing is released.

**Skip the four steps that `./pf new` prints.** The first publishes your repository and its history on GitHub. The running service starts with a private endpoint, but the [registration process](design/workload-delivery.md#add-a-service) requires a public repository. Continue with the local preview below.

## See what a cluster would get

This needs [Helm](https://helm.sh/docs/intro/install/) 3.19.4 and internet access. A Helm chart is a template that turns a few settings into Kubernetes YAML.

In `../status-api/k8s/dev/status-api/values.yaml`, replace `tag: unpublished` with the example tag `tag: a1b2c3d4e5f6-20260101T090000Z`. Then run:

```sh
helm dependency update ../status-api/k8s/dev/status-api
helm template status-api ../status-api/k8s/dev/status-api --namespace orders
```

Expect a private Service and a Deployment with the security settings, health check and shutdown pause filled in. The image does not exist, and nothing is sent to a cluster. Delete the `status-api` folder when you are done.

## Choose another kind

Instead of `http`, the profile can be `worker`, `job` or `cronjob`. For a working .NET API, use `--template dotnet-webapi` in place of `--profile http`. Give each service a new name. See [how a release moves](design/workload-delivery.md#how-a-release-moves) for promotion and rollback.

## If something does not run

In [Discussions](https://github.com/platform-factory/platform-factory/discussions), share the step, your platform and the shortest error message that explains the problem. Remove tokens, cookies, account IDs, email addresses, private hostnames and local paths before posting. Report suspected exposures or other security problems [privately](https://github.com/platform-factory/.github/blob/main/SECURITY.md).
