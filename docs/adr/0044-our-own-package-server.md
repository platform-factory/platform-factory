# ADR-0044 · Our own package server, for jobs on our own runners

Status: Accepted · December 31, 2026 · uses [ADR-0038](0038-two-shared-services-environments.md) and [ADR-0043](0043-our-own-runners-for-private-repositories.md)

## Decision

**Pulp runs in both shared environments.** It keeps copies of the public Python packages that jobs download, and it stores private ones.

- **Only jobs on our own runners can connect.** Public repositories stay on GitHub's runners, so they download from pypi.org as before. Today, only our private test repository uses the package server.
- **A job signs in with the short-lived token that GitHub gives it.** Pulp has no users and no passwords. The environment's file names, by number, the repositories that can publish. They can add new files, and never replace or delete one.
- **Pulp answers only the pages that jobs need.** Its other pages are closed, because some of them are open to anyone who signed in.
- **Python first.** Pulp has other parts, such as npm and Maven. Each one makes the image larger and needs its own upgrades, so we add one when a team needs it.
- **It is a platform part, like the runners**, not an ordinary service. It takes calls from another domain's jobs, which an ordinary service can't, and it has a database beside it.
- **Container images stay in Google's registry.** It already scans, keeps, and controls them.

## Why

**Companies often want their own copy of what they build with.** A public registry can be down, or a package can disappear from it. They also need a place for packages that are not public.

**We considered Artifactory's open source version.** JFrog makes it for Java builds. In our test, it had no support for .NET packages, which we used then, or for container images.

**We considered Artifact Keeper.** It is small and does the job, and it was our first choice. But it is less than a year old, and the image that we built of it had 20 findings to accept by hand. Pulp is older, has many contributors, and our image of it had none on the same day.

**We considered Harbor and Google's own registry.** Harbor stores container images and Helm charts, not Python packages. Google's registry can copy Python packages, and is less work. We chose a server that runs the same in any cloud, because this is a reference for others.

**We considered Pulp's official image.** It holds eleven parts, and we use one.

## Consequences

- **One more database to look after.** It runs beside Pulp in one pod, on the same disk, so one snapshot holds everything that belongs together.
- **An upgrade can change the database, and only a snapshot takes it back.**
- **Every package that Pulp needs is pinned with a checksum.** That is 111 packages, and we rebuild the image to update one.
- **Any runner job can read the list of private packages.** Pulp protects the files and their descriptions.
- **Repositories that can publish share one list**, so each of them can add a file to another one's package. We name only repositories that we trust.
- **Traffic inside the cluster is not encrypted.**
- **It is slower than pypi.org.** On our runner, 90 files took 46 seconds from Pulp and 10 from pypi.org. Pulp signs the address of every file of a project each time that someone asks for the list. We accept this, because the reasons for our own copy are safety and private packages, not speed.
- **A build no longer needs pypi.org for packages that it used before.** In our test with the internet cut off, a project's 51 files still installed. It took up to four minutes instead of less than half a minute, because Pulp asks pypi.org first each time.
