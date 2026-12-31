# ADR-0037 · Each environment is one file

Status: Accepted · December 30, 2026 · extends [ADR-0036](0036-several-workloads-in-one-service.md), which let `platform-config` name environments freely, to the part that creates them

## Decision

**In `platform-management`, every `apps/files/<folder>.json` is one environment.** There is no other list of environments there. You choose the names and how many there are.

- **`production: true` or `false` is required in each file.** Only an environment marked `true` can have a public address, and it cannot run on [Spot machines](0030-spot-machines-outside-production.md). Nothing reads the word `production` in a name, so `live` works as well.
- **The folder is one short word without a hyphen**, such as `dev` or `live`. It is part of the name of the cluster, the projects, the network, and the grants. Without the hyphen, `dev-orders` can only mean Orders in `dev`.
- **Other repositories keep the parts they own.** `platform-config` has the name, folder, and production mark. `platform-domains` says which domains may run there. `platform-network` and `platform-access` have a folder for each environment, and a list of them at the top of their check.
- **A script compares all five** before anything is created. It reads files only, and asks the same questions as the installer.
- **Shared tools can have an environment of their own**, with a domain that may run only there. No separate kind of cluster is needed.

## Why

**The three names were written into the code that builds clusters.** A company with two environments, or five, or with other names, had to change Python and Helm templates in several places, and find them all first.

**We considered one file for the whole installation**, read by every repository. Each repository's check would then need a second repository to run, and one wrong edit could reach every environment. With separate files, a reviewer sees one environment at a time.

**We considered removing the lists in `platform-network` and `platform-access`**, and accepting any folder there. Those checks exist to refuse a surprising file, because Argo CD applies whatever is in a folder. So a new environment is a reviewed line first, and files second.

## Consequences

- **Nothing changes for `dev`, `staging`, and `prod`.** What is generated for them is the same as before.
- **One environment is described in five repositories.** The script finds a mismatch, but a person has to run it.
- **A new environment takes about seven pull requests**, because two of the repositories refuse a change to their check and to their files in one. [`platform-management` has the steps](https://github.com/platform-factory/platform-management#add-an-environment).
- **The file stays for as long as the environment exists.** Removing it removes the environment from the list, and frees its address ranges for reuse while they are still in use.
- **Some things are still fixed.** Every environment has the same region, zone, and machine size. The starters in `platform-domains` write the folders `dev`, `staging`, and `prod`. The optional secret delivery and telemetry charts know only our three names.
- **No environment with another name has been created in Google Cloud yet.** The tests build them from the files, against a pretend cluster.
