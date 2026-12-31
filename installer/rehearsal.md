# Rehearse controller access locally

Use this optional test to check the selected management and workload charts before any cloud sync. The harness creates a disposable kind cluster on the local Docker engine and observes Argo CD comparisons. It never applies the compared resources. Production is excluded.

## Prepare the machine

Start in the guide repository. You need the following:

- The [installer dependencies](requirements.txt).
- Clean pinned sibling repositories.
- A validated installation file.
- Helm 3.19.4. If the executable is outside `PATH`, set `HELM`.
- A trusted Linux or macOS machine with Git, `curl`, `tar`, `kubectl`, and a local Unix Docker socket.
- OpenSSL that supports `req -addext`, `-keyout -`, and `passwd -6 -stdin`.
- Docker that can run Linux AMD64 or ARM64 containers and supports `docker image save --platform`. The harness selects the engine architecture for both save and import, even when platform manifests reference additional architectures.
- Network access to the distribution sites. The [kind helper](kind.py) downloads and verifies the host-specific binary and uses a digest-pinned node image. The mirror server pulls a pinned Alpine image and versioned packages inside its temporary container. Both source modes need network access to get these prerequisites.

To prepare the chart and images, do the following:

1. Download the [Argo CD 10.2.2 chart archive (TGZ)](https://github.com/argoproj/argo-helm/releases/download/argo-cd-10.2.2/argo-cd-10.2.2.tgz).
2. Place the archive in the Helm repository cache, or set `PF_ARGO_CHART` to its absolute path. The script verifies SHA-256 `4ee0aa7e01697f230c6e946fd5757f61503287db9af2d2d6bb975874ff6393b4`.
3. Preload the Argo CD and Redis images on the selected engine. Existing tags must have the reviewed index digests. On an empty engine, pull and tag the images:

   ```bash
   argo=quay.io/argoproj/argocd
   redis=ecr-public.aws.com/docker/library/redis
   argo_pin="$argo@sha256:5522c7d325415e8bcc55296d68aef9780da03679e019562ddfdf161ee2728d56"
   redis_pin="$redis@sha256:08ad0b1d280850169a790dba1393ff7a90aef951fc19632cf4d3ce4f78e679ba"
   docker pull "$argo_pin"
   docker image tag "$argo_pin" "$argo:v3.4.19"
   docker pull "$redis_pin"
   docker image tag "$redis_pin" "$redis:8.2.3-alpine"
   ```

## Choose the source

Set `PF_CONFIG` to the path of the reviewed installation document outside the checkouts. Then choose one of the following sources for both mirrors.

To use local pinned checkouts, run the harness without a source flag:

```bash
python3 -I -B installer/rehearse.py --config "$PF_CONFIG"
```

To use fresh private GitHub checkouts, add `--private-github`. This mode requires a signed-in GitHub CLI with read access. Before fetching, it checks the numeric owner and repository IDs, private visibility, and exact revisions.

```bash
python3 -I -B installer/rehearse.py --config "$PF_CONFIG" --private-github
```

The default target is development. For a selected staging environment, add `--target staging`.

Capture stdout as a new JSON record for each successful attempt. Stderr carries progress. Any failure exits nonzero. Treat incomplete evidence as unverified.

### Mirror credentials

Each mirror uses a separate random 256-bit password. OpenSSL reads it from standard input and produces a salted SHA-512 crypt verifier. The lighttpd server uses the `htpasswd` backend. It receives only the verifiers and a disposable TLS key through standard input, in a private in-memory mount. The host archive contains neither file. The client passwords reach the temporary Argo CD repository Secrets through `kubectl` standard input.

Treat the disposable cluster and local Docker engine as sensitive while the test runs. Never export or reuse these Secrets.

## Interpret the result

Use the following points to read the result:

- With `--private-github`, the isolated controller must first fail to read each private GitHub URL anonymously. Only the host fetch uses the operator's GitHub login.
- Each local HTTPS mirror has a unique temporary password. Swapping credentials must fail. Correct credentials must resolve the pinned revisions, the management plan without installer jobs, and exactly the selected domain namespaces.
- A successful comparison reports `OutOfSync`. Expect no synchronization operation and no managed namespace creation.
- At normal exit, the harness removes the disposable node, bridge, mirror container, certificate, credentials, and temporary files. After an interruption, check for leftovers. Cached images can remain.
- The mirror URL differs from production. This experiment demonstrates local credential separation and chart comparison only. Before deployment, verify direct GitHub App reads in [each real controller](github.md).

## Mirror diagnostics

The harness records the installed `libssl3` package in `mirrorTLS`. The pinned lighttpd 1.4.85 image package can log a library warning even when the runtime reports 3.5.9. Its [warning condition](https://github.com/lighttpd/lighttpd1.4/blob/lighttpd-1.4.85/src/mod_openssl.c#L4455-L4467) checks a compile-time version constant. Retain the warning and runtime version with the evidence.

Keep this temporary server on the isolated test bridge with no ports published. Don't reuse it to serve repositories.
