# Rehearse controller access locally

Use this optional test to check the selected management and workload charts before any cloud sync. The harness creates a disposable kind cluster on the local Docker engine and observes Argo CD comparisons. It never applies the compared resources. Production is excluded.

## Prepare the machine

Start in the guide repository with the [installer dependencies](requirements.txt), clean pinned sibling repositories, a validated installation file and Helm 3.19.4. Set `HELM` if the executable is outside PATH. Use a trusted Linux or macOS machine with Git, curl, OpenSSL supporting `req -addext`, `-keyout -` and `passwd -6 -stdin`, tar, kubectl and a local Unix Docker socket. Docker must run Linux AMD64 or ARM64 containers and support `docker image save --platform`. The harness selects the engine architecture for both save and import, even when platform manifests reference additional architectures.

Place the [Argo CD 10.2.2 archive](https://github.com/argoproj/argo-helm/releases/download/argo-cd-10.2.2/argo-cd-10.2.2.tgz) in the Helm repository cache or set `PF_ARGO_CHART` to its absolute path. The script verifies SHA-256 `4ee0aa7e01697f230c6e946fd5757f61503287db9af2d2d6bb975874ff6393b4`. Preload these images on the selected engine. Existing tags must have the reviewed index digests. On an empty engine, use these commands.

```sh
argo=quay.io/argoproj/argocd
redis=ecr-public.aws.com/docker/library/redis
argo_pin="$argo@sha256:5522c7d325415e8bcc55296d68aef9780da03679e019562ddfdf161ee2728d56"
redis_pin="$redis@sha256:08ad0b1d280850169a790dba1393ff7a90aef951fc19632cf4d3ce4f78e679ba"
docker pull "$argo_pin"
docker image tag "$argo_pin" "$argo:v3.4.19"
docker pull "$redis_pin"
docker image tag "$redis_pin" "$redis:8.2.3-alpine"
```

The [kind helper](../../edge-config/fleet/private/kind_check.py) downloads and verifies the host-specific binary and uses a digest-pinned node image. The mirror server pulls a pinned Alpine image and versioned packages inside its temporary container. Allow access to those distribution sites. Both modes need network connectivity to obtain these prerequisites.

## Choose the source

Set `PF_CONFIG` to the path of the reviewed installation document outside the checkouts. The first command uses local pinned checkouts for both mirrors. The second uses fresh private GitHub checkouts and requires a signed-in GitHub CLI with read access. It checks the numeric owner and repository IDs, private visibility and exact revisions before fetching. Use either command. For a selected staging environment add `--target staging`.

```sh
python3 -I -B installer/rehearse.py --config "$PF_CONFIG"
python3 -I -B installer/rehearse.py --config "$PF_CONFIG" --private-github
```

Each mirror uses a separate random 256-bit password. OpenSSL reads it from standard input and produces a salted SHA-512 crypt verifier. The lighttpd server uses the htpasswd backend. It receives only the verifiers and a disposable TLS key through standard input, in a private in-memory mount. The host archive contains neither file. The client passwords reach the temporary Argo CD repository Secrets through kubectl standard input. Treat the disposable cluster and local Docker engine as sensitive while the test runs. Never export or reuse these Secrets.

The default target is development. Capture stdout as a new JSON record for each successful attempt. Stderr carries progress. Any failure exits nonzero. Treat incomplete evidence as unverified.

## Interpret the result

- With `--private-github`, the isolated controller must first fail to read each private GitHub URL anonymously. Only the host fetch uses the operator’s GitHub login.
- Each local HTTPS mirror has a unique temporary password. Swapping credentials must fail. Correct credentials must resolve the pinned revisions, the management plan without installer jobs, and exactly the selected domain namespaces.
- A successful comparison reports `OutOfSync`. No synchronization operation or managed namespace creation is expected. The disposable node, bridge, mirror container, certificate, credentials and temporary files are removed at normal exit. Check for leftovers after an interruption. Cached images can remain.
- The mirror URL differs from production. This experiment demonstrates local credential separation and chart comparison only. Verify direct GitHub App reads in [each real controller](github.md) before deployment.

## Mirror diagnostics

The harness records the installed `libssl3` package in `mirrorTLS`. The pinned lighttpd 1.4.85 image package can log a library warning even when the runtime reports 3.5.9. Its [warning condition](https://github.com/lighttpd/lighttpd1.4/blob/lighttpd-1.4.85/src/mod_openssl.c#L4455-L4467) checks a compile-time version constant. Retain the warning and runtime version with the evidence. Keep this temporary server on the isolated test bridge with no ports published. Do not reuse it to serve repositories.
