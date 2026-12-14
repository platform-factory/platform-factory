# Try it on a laptop

Follow the [v0.2.0 snapshot](releases/v0.2.0/README.md) for the exact companion revisions. The checkout below selects the tested registry commit.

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

The [generic template](https://github.com/platform-factory/template-container/tree/d1b0f97c381f3a89adfd463240309baaf58b5290) is published. This preview keeps live repository creation disabled for that starter. The [private deployment](build-log/development-pilot.md) used the separate .NET Hello World fixture. The local Python check covers HTTP behaviour only. See the [fleet checks](https://github.com/platform-factory/platform-config/tree/5dec5322fd74959b71ff25b30f8e6b6d51690936/fleet#verify) for placement and the [release walkthrough](design/workload-delivery.md) for promotion and rollback.

<details>
<summary>Historical walkthrough · Go, PostgreSQL and the single-cluster build</summary>

## Try the earlier single-cluster example

Start the remaining walkthrough in a separate directory. It covers `svc-hello`, the Go and PostgreSQL example. Its checks, Terraform layers and cost measurements all belong to the earlier build.

Use Docker to render the platform’s configuration and run local checks without a cloud account. You’ll need internet access for downloads. Allow 15 to 30 minutes for the walkthrough, plus download time.

To see the result first, compare [one tenant file](https://github.com/platform-factory/systems/blob/main/tenants/svc-hello.yaml) with the [17 objects the chart generates](try-it/svc-hello.yaml).

## What you are looking at

The checks can catch errors in tenant files, database requests and routes. GitHub requires the `route files` check in `edge-config` and `go-test` in `svc-hello`. Other checks here can report errors without blocking a merge. Testing admission policies requires a cluster.

The walkthrough covers four areas.

1. Render the tenant and database files (steps 2 and 3).
2. Check the charts, tenants, routes and permissions (steps 4 to 7).
3. Test the service against two PostgreSQL servers and build its image (steps 8 and 9).
4. Test the rebuild script and validate the Terraform configuration (steps 10 and 11).

These checks show how the configuration behaves locally. The [build logs](build-log/README.md) record the cloud tests.

The [glossary](GLOSSARY.md) defines the project's terms.

## What you need

- Docker with BuildKit, which `docker build` uses by default since Docker
  Engine 23: Docker Desktop, Colima, OrbStack or a Linux engine. Every image
  is multi-arch, so it runs natively on Apple silicon and on x86-64; nothing
  is emulated.
- `git`, `tar`, `curl` and a shell (bash or zsh).
- About 2 GB of disk for images, which is also most of the download. The
  largest are the Go image (about 750 MB unpacked) and Postgres (about
  410 MB).
- Network access to GitHub, Docker Hub, gcr.io (svc-hello's distroless base
  image), PyPI, Alpine's package mirror, get.helm.sh, the Go module proxy,
  registry.terraform.io and releases.hashicorp.com. None of them needs an
  account.

**How the commands work.** Each step streams the clones it needs into a
throwaway container with `tar`, rather than mounting your folder. It works the
same whatever your Docker's file sharing is set to (Colima, for instance,
mounts a folder outside its shared paths as an empty folder), and the
container cannot write to your clones. Every container is removed when its
step ends.

## 1. Get the code and build the toolbox

```sh
mkdir pf-try && cd pf-try
for r in platform-factory systems platform-config edge-config platform-roles platform-bootstrap svc-hello; do
  git clone -q https://github.com/platform-factory/$r
done
docker build -t pf-try platform-factory/docs/try-it
```

The toolbox, [`try-it/Dockerfile`](try-it/Dockerfile), is Python 3.12 with
PyYAML 6.0.3, plus **Helm 3.19.4**, checked against get.helm.sh's published
checksum. The Helm version matters. Helm 3.19.x is what the platform's Argo CD
(v3.4.6) bundles, so it is what renders the charts in the cluster;
platform-config's check refuses any other version; and Homebrew's `helm`
formula is Helm 4 (4.3.2, as Homebrew reported it on 2026-11-28), which
fails that check.

The results below were measured against these commits. To run exactly what
was measured, `git -C <repo> checkout <commit>`; to see where your clones are:

```sh
for r in */; do printf '%-26s %s\n' "${r%/}" "$(git -C "$r" rev-parse --short HEAD)"; done
```

| Repo | Commit (2026-11-29) | Commit date |
|---|---|---|
| systems | `87e9d41` | 2026-11-29 |
| platform-config | `0124fd2` | 2026-11-29 |
| edge-config | `dcc272a` | 2026-11-29 |
| platform-roles | `eb42cc1` | 2026-11-29 |
| platform-bootstrap | `00fb25f` | 2026-11-29 |
| svc-hello | `8e8491c` | 2026-11-29 |

## A. What one file becomes

### 2. Render one tenant file the way Argo CD does

*Exercises:* C-05 ("one YAML per tenant materializes the full tenant
surface"), C-26 ("the existing tenant files drive the new engine unchanged"),
ADR-0012, ADR-0017 §3.

```sh
tar -cf - systems platform-config | docker run --rm -i pf-try sh -euc '
  tar -xf -
  helm template svc-hello-system platform-config/charts/system --namespace svc-hello \
    -f systems/tenants/svc-hello.yaml \
    -f systems/retired.yaml \
    -f platform-config/environments/reference.yaml' > svc-hello.yaml
grep '^kind:' svc-hello.yaml | sort | uniq -c
sed -n '/^---$/,$p' platform-factory/docs/try-it/svc-hello.yaml | diff - svc-hello.yaml && echo "same as the committed copy"
```

The three value files go in the order the tenants' ApplicationSet gives them
(`platform-config/apps/systems.yaml`): the tenant file, the retired list,
then the environment's facts, which win, so no tenant file can replace them.
The release name is `<name>-system`, as Argo CD names it.

*Result:* 17 objects from five fields: a Namespace, two NetworkPolicies
(default deny, and the platform's allow list), a ResourceQuota, two
ServiceAccounts, a ConfigMap, a Role, two RoleBindings (one gives the owning
team's group admin in the namespace), the tenant's Argo CD AppProject and two
Applications (its `k8s/` directory, and its database claims), and four
Config Connector objects: an Artifact Registry repository, a Google service
account and two IAM members (Workload Identity for the app, registry writer
for the team). The last line prints `same as the committed copy` while
platform-config and systems are at the commits the copy's header names. If
either has moved, the diff shows what changed.

### 3. Render the service's database claim against the platform's charts

*Exercises:* ADR-0003 (database claims live in the service repo), ADR-0017 §6
(the schema denies first, at render time and in CI), C-28 (guardrails replace
review through a values file only the platform renders).

```sh
tar -cf - svc-hello systems platform-config | docker run --rm -i pf-try sh -euc '
  tar -xf -
  python3 svc-hello/.github/scripts/check_claims.py --platform-config platform-config --systems systems'
```

This is svc-hello's own pull-request check. It first proves it refuses three
bad claims, then renders the real `claims.yaml`.

*Result:* `every check passed.`, with the three refusals (a claim name with a
hyphen, size L in a standard-tier System, a key the form does not have) and
the ten objects one database claim becomes: a Cloud SQL instance, database and
IAM user, four IAM members, two Jobs and a ConfigMap.

## B. Check the configuration files

### 4. The platform's chart checks

*Exercises:* ADR-0017 §3 to §9, ADR-0019 §1 and §4, ADR-0021 §2 to §4, §9,
§14 and §15; the render half of C-24, C-28, C-33 and C-34.

```sh
tar -cf - systems platform-config | docker run --rm -i pf-try sh -euc '
  tar -xf - && cd platform-config
  python3 scripts/check_charts.py --systems ../systems --branch main'
```

Two inputs are not obvious. `--systems` is a checkout of the systems repo,
because one check renders every real tenant file. `--branch main` says which
branch is being checked, because on main every source that reads
platform-config must name `main` (ADR-0017 §12). What each numbered check
covers is at the top of `scripts/check_charts.py`.

*Result:* 325 `ok` lines, no `FAIL`, last line `every check passed.` With
an installed Homebrew Helm 4 instead (4.1.1 here), the same run gives one
`FAIL Helm is v4.1.1+g5caf004; Argo CD v3.4.6 bundles 3.19.x` and
`1 check(s) failed.`

### 5. The tenant-file check (systems)

*Exercises:* ADR-0019 §3 (removing or renaming a tenant file must add its name
to the retired list), ADR-0019 §4, C-33.

```sh
tar -cf - systems | docker run --rm -i pf-try sh -euc '
  tar -xf - && cd systems
  python3 scripts/check_tenants.py --self-test
  python3 scripts/check_tenants.py'
```

*Result:* 16 fixtures (14 must-fail, each refused by the rule it names, and 2
must-pass), then `ok   every tenant file and retired.yaml pass`.

### 6. The route check (edge-config)

*Exercises:* ADR-0021 §2 (the folder is the only input: `external/` or
`internal/` decides exposure, and a file may not say it), C-09, C-10.

```sh
tar -cf - systems edge-config | docker run --rm -i pf-try sh -euc '
  tar -xf - && cd edge-config
  python3 scripts/check_routes.py --self-test
  python3 scripts/check_routes.py --systems ../systems'
```

`--systems` is needed because a route must name a System that has a tenant
file.

*Result:* 42 fixtures (36 must-fail, each refused by the rule it names, and 6
must-pass), then `ok   every route file passes`. C-10's grade records a
counter-example these fixtures cannot catch: a pull request that edits the
check's own workflow (see the register).

### 7. The engine's permission list (platform-roles)

*Exercises:* the intent gate of ADR-0018 §6 (its reality gate is three
read-only commands against the live project, so it is not here), C-31 (the
engine runs on narrow custom roles, and what they leave out is the third
deletion lock).

```sh
tar -cf - platform-roles | docker run --rm -i pf-try sh -euc '
  tar -xf - && cd platform-roles
  python3 scripts/check_roles.py --self-test
  python3 scripts/check_roles.py'
```

The check needs nothing outside the repo. The conditioned grant's condition
is compared, byte for byte, with the applied text pinned in the script.

*Result:* 21 must-fail fixtures, each refused by the rule it names, then
`ok   every role file and grant passes`.

## C. The service

### 8. svc-hello's tests against two real Postgres servers

*Exercises:* ADR-0013 (the service sends no password; on GCP the Cloud SQL
Auth Proxy does the IAM login).

```sh
docker network create pf-try
docker run -d --rm --name pf-try-pg --network pf-try -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16.15-alpine3.24
docker run -d --rm --name pf-try-pgscram --network pf-try -e POSTGRES_PASSWORD='pässwörd✓' -e POSTGRES_INITDB_ARGS=--auth-host=scram-sha-256 postgres:16.15-alpine3.24
for c in pf-try-pg pf-try-pgscram; do docker exec $c sh -c 'until pg_isready -q -h 127.0.0.1 -U postgres; do sleep 1; done'; done
tar -cf - svc-hello | docker run --rm -i --network pf-try \
  -e GOTOOLCHAIN=local -e GOFLAGS=-mod=readonly \
  -e TEST_DB_HOST=pf-try-pg -e TEST_DB_PORT=5432 \
  -e TEST_SCRAM_HOST=pf-try-pgscram -e TEST_SCRAM_PORT=5432 -e TEST_SCRAM_PASSWORD='pässwörd✓' \
  golang:1.27.1-alpine3.24 sh -euc '
    mkdir /w && cd /w && tar -xf - && cd svc-hello
    go mod download && go mod verify && go vet ./... && go build ./...
    go test -count=1 -v ./...'
docker rm -f pf-try-pg pf-try-pgscram && docker network rm pf-try
```

This is CI's `go-test` job (`svc-hello/.github/workflows/validate.yml`) by
hand, without its `go mod tidy -diff` and govulncheck steps. The non-obvious
inputs, and why:

- Two servers. `pf-try-pg` trusts every connection, which is what lets the
  service's real connection code run without a password. `pf-try-pgscram`
  asks for a SCRAM password, and the password is deliberately non-ASCII,
  because that is the only path by which the service reaches the
  `golang.org/x/text` module.
- The `TEST_*` variables. Leave them out and seven of the ten tests skip, and
  `go test` still prints `ok`. A skip is a pass to `go test`, which is why CI
  fails the job on any `--- SKIP`.

*Result:* `all modules verified`, ten `--- PASS`, no `--- SKIP`, then
`ok  	github.com/platform-factory/svc-hello` in under half a second.

### 9. Build the image and run it with no database

*Exercises:* no claim rests on this step. It shows that the service the
platform deploys is an ordinary container that answers without a database.

```sh
docker build -t svc-hello:try-it svc-hello
docker run -d --rm --name pf-try-hello -p 18080:8080 svc-hello:try-it
curl -s --retry 5 --retry-connrefused localhost:18080/
curl -s -o /dev/null -w '%{http_code}\n' localhost:18080/healthz
curl -s -w ' %{http_code}\n' localhost:18080/notes
docker rm -f pf-try-hello
```

This builds for your own machine's architecture. `make build` in svc-hello
builds `linux/amd64`, for the GKE nodes, and tags the image into the
reference project's registry path, which is why this page calls
`docker build` directly.

*Result:* a 20.7 MB image; `/` answers `hello from svc-hello` and the
container's hostname, `/healthz` returns 200, and `/notes` returns
`no database available yet` with 503.

## D. The rebuild harness and the Terraform

### 10. cycle.sh's function tests

*Exercises:* the harness behind C-02's rebuild times and C-29 (the engine
cutover is a rebuild, and so is the rollback). `cycle.sh` had to read both
engines' Applications, so its functions are tested on lists in both shapes.

```sh
tar -cf - platform-bootstrap | docker run --rm -i pf-try sh -euc '
  tar -xf - && cd platform-bootstrap
  bash scripts/test-cycle.sh'
```

*Result:* nine `ok` lines in two groups, then `every check passed.`

### 11. terraform validate on all five Terraform roots

*Exercises:* the four bootstrap layers, the Terraform that C-01 and C-02 are
about (a rebuild re-applies layers 2 and 3), and platform-roles' Terraform,
which its CI checks the same way.
`validate` proves only that the configuration parses and type-checks against
the pinned providers. It says nothing about what GCP would do with it.

```sh
tar -cf - platform-bootstrap platform-roles | docker run --rm -i --entrypoint sh hashicorp/terraform:1.15.9 -euc '
  tar -xf -
  for d in platform-bootstrap/layers/0-foundation platform-bootstrap/layers/1-network platform-bootstrap/layers/2-cluster platform-bootstrap/layers/3-argocd platform-roles/terraform; do
    echo "== $d"
    terraform -chdir=$d init -backend=false -input=false -no-color >/dev/null
    terraform -chdir=$d validate -no-color
    terraform -chdir=$d fmt -check -recursive
  done'
```

`-backend=false` skips the GCS state bucket, so no credentials are needed.
`init` downloads the providers that each root's committed
`.terraform.lock.hcl` pins.

*Result:* `Success! The configuration is valid.` five times, and `fmt` finds
nothing to change.

## What this does not show

Everything that happens on GCP: that a team's Cloud SQL grants stay
independent between Systems (C-24), that Kyverno refuses a raw object (C-11),
what Cloud Armor refuses (C-13), FQDN egress (C-14), namespace isolation in a
live cluster (C-34), and the rebuild times (C-02). Those rest on the
build-log entries. The rebuild times are in the published
`platform-bootstrap/scripts/cycle-results.tsv`; M3's raw evidence holds IAM
policies and addresses and is not published, so its entry quotes what it
cites.

## Standing it up on GCP: what it takes and what it costs

This box separates what was measured from what is arithmetic on list prices.
Nothing in it is a quote.

**What you need first.** A GCP billing account; a domain whose subdomain you
can delegate, because layer 1's edge certificate and DNS zones are not
optional; and a Google Workspace or Cloud Identity domain with an admin who
can create the team groups. The [draft setup guide](https://github.com/platform-factory/platform-bootstrap/blob/main/docs/STAND-UP.md) covers the full sequence. The [bootstrap README](https://github.com/platform-factory/platform-bootstrap#runbook-bootstrap-from-nothing) covers the Terraform layers.

In M3 the
delegation was the longest wait: the NS records went in three days after the
edge was ready, and about 12 hours of cluster ran with no test meanwhile (the
M3 entry, Surprise 8).

**Time, measured** [C] (`platform-bootstrap/scripts/cycle-results.tsv`). These
are rebuilds: `cycle.sh up` re-creates layers 2 and 3 on layers 0 and 1, which
stay up. No first stand-up from an empty account has been timed end to end.

| When (`up`) | `up` | Manual interventions in `up` | The same cycle's `down` |
|---|---|---|---|
| M1, cycles 2 and 3 (2026-08-28) | 1052 s and 1038 s (about 17 min) | 0 and 0 | 708 s and 597 s |
| M2, cycle 5 (2026-09-17) | 2131 s (35m31s) | 0 | 642 s |
| M2b, cycles 6 and 7 (2026-10-27, 10-29) | 2106 s and 1960 s | none recorded, and 0 | 577 s and 720 s |
| M3, cycles 9 and 10 (2026-10-31, 11-03) | verify timed out at 2402 s and 2401 s; on cycle 10 everything was ready 65 min after the start | 1 and 2 | 636 s and 583 s |

M3's closing `down` (cycle 11, 2026-11-03) took 876 s, 242 s of it the edge
drain that M3 added. Parking the Cloud SQL instances after a `down` took 35
to 167 s. C-02 is graded HELD on wall-clock and interventions only. The M3
rows are the current configuration.

**Spend, measured** [C] (M1 entry, C-02). The billing export holds data for
the reference project only from 2026-08-27: $3.84 at list price for 2026-08-27
to 08-31 and $17.03 for 2026-09-01 to 09-21, all of it offset by Free Trial
credit and product discounts. There is no measured spend after that: C-32
("rebuild cost is measured, not estimated") is UNTESTED, because the export
holds no rows for the project. **No measured figure exists for the current
configuration** (Config Connector, the Gateway, Cloud Armor).

**Spend, list-price arithmetic** [I] (platform-bootstrap README, "Teardown").

- About **$0.50 an hour** while the cluster exists: the regional control-plane
  fee plus three on-demand `e2-standard-4` nodes. Written 2026-08-06, before
  M3's edge, so it leaves out the load balancers, Cloud Armor, the DNS zones
  and the certificate, and it leaves out Cloud SQL while an instance is awake.
- About **$5 a month** idle for layers 0 and 1, almost all of it Cloud NAT
  (`layers/1-network/nat.tf`, checked against Cloud NAT pricing 2026-08-20).
  That was before M3 added the edge to layer 1: the DNS zones, reserved
  addresses, certificate and Cloud Armor policy stay up between sessions too,
  and are not counted. Parked Cloud SQL instances still bill for storage; no
  figure has been worked out.
- So a four-hour session is about $2 of cluster on that rate, plus the edge,
  any awake database and the idle cost of layers 0 and 1, edge included.
  That is arithmetic, not a measurement. Deleting the project leaves nothing
  running; `cycle.sh down` and `park` leave layers 0 and 1 up and the database
  instances parked.

## Results as of 2026-11-29

Measured on an Apple-silicon laptop (arm64) with Docker Engine 29.2.1 under
Colima, every command run as written above in a fresh folder, from zsh,
except that step 1 copied the seven repos from up-to-date local clones of
`main` with `git archive` rather than cloning them. The base images were
already on the machine, and Docker's build cache held the toolbox. The
svc-hello image was built again, because its source had changed that day.
Built with `--no-cache` on 2026-11-28, the toolbox took 7 s. The first
download of the images comes on top, and depends on your connection.

| Step | What ran | Repo at | Result | Time |
|---|---|---|---|---|
| 1 | get seven repos; build the toolbox | `main` on 2026-11-29 | Helm in the toolbox: `v3.19.4+g7cfb6e4` | 0.5 s (build cached, no clone) |
| 2 | render svc-hello's tenant file | systems `87e9d41`, platform-config `0124fd2` | 17 objects; same as the committed copy | 0.5 s |
| 3 | svc-hello's claims check | svc-hello `8e8491c` | 3 refusals; 10 objects; `every check passed.` | 0.7 s |
| 4 | platform-config's chart checks | platform-config `0124fd2` | 325 `ok`, 0 `FAIL` | 13 s |
| 5 | systems' tenant check | systems `87e9d41` | 16 fixtures; real files pass | 0.4 s |
| 6 | edge-config's route check | edge-config `dcc272a` | 42 fixtures; real files pass | 0.4 s |
| 7 | platform-roles' check | platform-roles `eb42cc1` | 21 fixtures; real files pass | 0.4 s |
| 8 | svc-hello's Go tests | svc-hello `8e8491c` | 10 PASS, 0 SKIP | 8.4 s |
| 9 | svc-hello's image | svc-hello `8e8491c` | 20.7 MB; `/` answers, `/healthz` 200, `/notes` 503 | 10 s (image built again) |
| 10 | cycle.sh's tests | platform-bootstrap `00fb25f` | 9 `ok` | 0.3 s |
| 11 | terraform validate, five roots | platform-bootstrap `00fb25f`, platform-roles `eb42cc1` | 5 valid, fmt clean | 18 s, provider downloads included |

*2026-11-29:* every step was run again on 2026-11-29 at the commits above.
The earlier results, of 2026-11-28, including a twelfth step on the M4
controls that this page no longer has, are in this file's history at
[`6ef6a62`](https://github.com/platform-factory/platform-factory/blob/6ef6a62bad2f3a4f17a92265f89009bb6cc36396/docs/TRY-IT.md#results-as-of-2026-11-28).

## If something does not run

Say so in the project’s
[Discussions](https://github.com/platform-factory/platform-factory/discussions)
(Q&A), with the step, your platform, your Docker version and the last lines
of output. Security problems go
to the repo's private vulnerability reporting
(`https://github.com/platform-factory/<repo>/security/advisories/new`), not
to a public thread; see [SECURITY.md](https://github.com/platform-factory/.github/blob/main/SECURITY.md).

To clean up afterwards: `docker rmi pf-try svc-hello:try-it`, then delete the
`pf-try` folder.

</details>
