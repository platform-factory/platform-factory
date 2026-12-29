# Try it on a laptop

These steps use a tested commit of the registry, so they keep working when `main` changes.

## Run the Python demo

Start with Git and Python 3.10 or later. The [sample service](https://github.com/platform-factory/platform-domains/blob/bc92863f054a097a82ec68052dd44acfc3836dcb/examples/python-http/PYTHON.md) uses the Python standard library. No cloud account, Docker, cluster or .NET SDK is needed.

```sh
git clone --no-checkout https://github.com/platform-factory/platform-domains.git
cd platform-domains
git checkout --detach bc92863f054a097a82ec68052dd44acfc3836dcb
python3 examples/python-http/server.py --check
```

The check starts a temporary server on loopback, verifies the greeting and readiness response, and stops it. Expect `{"/": 200, "/healthz": 200, "/missing": 404}`. The last request checks that an unknown route returns 404.

## Try a domain registration

Continue in the same checkout. The registry uses PyYAML. The first installation may require internet access.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
./pf validate
./pf demo
```

The [registration demo](https://github.com/platform-factory/platform-domains/tree/bc92863f054a097a82ec68052dd44acfc3836dcb#run-the-local-trial) checks four steps.

1. A request without owner review is blocked.
2. Simulated approval creates a local repository in Orders.
3. A developer adds the Python sample. Replaying registration keeps that change.
4. The HTTP checks pass. The repository’s three overlays remain empty.

Look for the repository path in the JSON. Open that directory and run `python3 server.py` to keep the service running locally, or `bash check.sh` for the optional Docker check. No image is published and no release is selected.

## Choose a workload

In the registry checkout, preview a request for your own HTTP image with `./pf workload create orders-api --domain orders --profile http --dry-run`. Try `./pf demo --profile http` for a repository with no sample code. You can also choose `worker`, `job` or `cronjob`. Use `./pf demo --example dotnet` for the original .NET starter with zero replicas.

The [generic template](https://github.com/platform-factory/template-container/tree/d1b0f97c381f3a89adfd463240309baaf58b5290) is published. This preview keeps live repository creation disabled for that starter. The Google Cloud clusters run a separate .NET Hello World service. The local Python check covers HTTP behaviour only. See [how a release moves](design/workload-delivery.md#how-a-release-moves) for promotion and rollback.

## If something does not run

Say so in the project’s [Discussions](https://github.com/platform-factory/platform-factory/discussions) with the step, your platform and the last lines of output. Report security problems [privately](https://github.com/platform-factory/.github/blob/main/SECURITY.md).
