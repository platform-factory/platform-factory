# ADR-0043 · Our own GitHub runners, for private repositories only

Status: Accepted · December 31, 2026 · uses [ADR-0038](0038-two-shared-services-environments.md)

## Decision

**The `cicd` domain runs our own GitHub Actions runners.** A runner is the machine that carries out a job. GitHub's own tool, Actions Runner Controller, starts one for each job and deletes it afterwards.

- **Only private repositories may use them.** Each environment has a runner group that lists the repositories by name. Public repositories stay on GitHub's runners. Today, only our private test repository uses our own.
- **Publishing, signing, and recovery stay on GitHub's runners**, for private repositories too.
- **A new version runs in `shared-nonprod` first**, and then in `shared-prod`.
- **Jobs cannot use Docker**, so they cannot build container images.
- **It is a platform part, like the log collector**, not an ordinary service. It adds new kinds of object to the cluster, and no service may do that.

## Why

**Companies often need jobs that run inside their own network.** That is the reason to have this in a reference. It is not cheaper or faster for us: GitHub's runners are free for our public repositories, and larger than ours.

**A pull request from a stranger is code from a stranger.** On a public repository, anyone can open one. [GitHub says](https://docs.github.com/en/actions/reference/security/secure-use) that our own runners "should almost never be used for public repositories," and makes no exception for runners that do only one job.

**We considered Docker inside the runners.** It needs a container with full rights over the machine, and that machine also runs our log storage. Building images inside needs machines of its own, which is a later step.

**We considered the controller's normal setup**, which gives it rights over the whole cluster. It can also watch a single namespace, and then it needs none.

## Consequences

- **The runners need an upgrade about every two months.** GitHub stops giving jobs to a runner when a newer version has been out for 63 days. A weekly check warns after 30.
- **The clusters hold a GitHub App's private key.** With it, a program can change the runner groups and add a runner of its own, which would then receive private jobs with their code and secrets. Jobs cannot read the key.
- **A job can send data to any public website.** Network rules work with addresses, and GitHub has no fixed ones.
- **A job can reach one private address: the package server.** That traffic is plain HTTP inside the cluster, including a token that is valid for minutes.
- **One job runs at a time**, on the same machine as Loki, Mimir, Grafana, and Argo CD. It may use half of the machine's two CPUs. In the first test on `shared-prod`, a job could use both, and Argo CD's repository server missed its health checks and was restarted.
- **If `shared-prod` stops, private jobs wait.** Nothing that we publish depends on it.
- **A fork must check that its GitHub plan allows extra runner groups.** GitHub's pages disagree about the free plan, and we haven't tested it.
