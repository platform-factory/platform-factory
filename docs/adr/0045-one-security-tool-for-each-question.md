# ADR-0045 · One security tool for each question

Status: Accepted · December 31, 2026 · uses [ADR-0038](0038-two-shared-services-environments.md) and [ADR-0043](0043-our-own-runners-for-private-repositories.md)

## Decision

**Each tool answers one question that nothing else answers.** All except Google's are open source.

| Question | Tool | Where it runs |
|---|---|---|
| Can we release this image? | OSV-Scanner | In the image's build, as before |
| Did a running image become unsafe since then? | [Trivy Operator](https://github.com/platform-factory/platform-config/tree/main/fleet/trivy) | In every environment's cluster |
| Is a program doing what attackers do? | [Falco](https://github.com/platform-factory/platform-config/tree/main/fleet/falco) | On every machine, management included |
| Does a change to our cluster files weaken them? | [Kubescape](https://github.com/platform-factory/platform-config/tree/main/fleet/security) | On pull requests only |
| Did Google find a problem? | Google's own free check | In every project |

- **They report, and never stop a service.** Kubescape is the exception: it refuses a pull request.
- **The reports arrive by email through Google's alerts.** We run no other alert service.
- **Each tool in a cluster has its own namespace, one exact version, and only the access it needs.** A rule in the cluster refuses every other program there. None downloads new rules or code by itself. Only the scanner's list of known flaws is always fresh, because an old list finds nothing new.
- **An environment gets a tool by naming a commit**, so a change reaches development first.

## Why

**A build checks an image only once.** Most flaws become known later, and some images, such as Argo CD, come from others. Only a scan of what runs finds those.

**A known flaw and an attack are different things.** Scanners look at files. Falco looks at what programs do, so it can notice an attack through a flaw that nobody knows yet.

**An installed tool is less work than our own script.** We considered a scheduled job that runs OSV-Scanner on the images in a cluster. We would have to maintain the job, its reports, and its access.

**Kubescape stays out of the clusters.** There, even with only its settings check on, it can read every Secret, and it reserves about a fifth of one of our machines. On a pull request, it has no login and no network, and it gets only the files that our charts make.

**We narrowed what the official charts ask for.** By default, Trivy Operator could start jobs in every namespace, including Argo CD's. Ours can start them only in its own, and can't read another namespace's Secrets.

## Consequences

- **Falco can control the machines that it watches.** It needs a connection to the machine's container software, and that connection has no read-only form. It has no network path except to look up names, and no login for the cluster.
- **One email an hour at most for Falco.** An attack causes several reports, so read the log after an email.
- **Each exception needs a written reason**, in Git. Falco has one exception, for programs that talk to the cluster's API as their job. Jobs on our runners needed none.
- **Scans give way to everything else.** In a full cluster, a scan waits. One that fails or loses its place can take about ten hours to run again. Before we set this, two scans led to a failed runner job. Afterward, we repeated that case, and the job passed.
- **A shared cluster sometimes needs its second machine.** In `shared-prod`, a runner job no longer fits beside the tools. Our test job waited two and a half minutes for the machine. Google keeps such a machine for about an hour.
- **Management runs Falco, not the scanner.**

## Trial: stopping an attack

[Tetragon](https://github.com/platform-factory/platform-config/tree/main/fleet/tetragon) can end a program as it starts. We tried it in development on December 31, 2026, with one policy: Hello World runs Python and nothing else.

- It ended every other program at once. The service answered all 49 requests meanwhile, and a restart and a release worked.
- The first version of the policy would have stopped the service. Its report-only mode showed that before it did harm.
- It can't stop an attacker who stays inside Python, and a new Python version needs a new policy.

**We removed it the same day.** Hello World's image has no shell, its files are read-only, and its network is closed, so little is left for Tetragon to stop. The setup stays in Git. We expect to need it for a service that has a shell in its image, or that holds sensitive data.
