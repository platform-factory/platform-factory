# ADR-0035 · Networks in one repository, taken over in place

Status: Accepted · December 30, 2026 · carries out the plan in the last point of [ADR-0034](0034-machine-access-in-one-repository.md), which said networking had not moved

> **Update · December 31, 2026.** The [current allowlist](https://github.com/platform-factory/platform-management/blob/main/apps/templates/platform-network.yaml) covers 14 kinds across five environments. [ADR-0040](0040-private-connection-to-shared-prod.md) added forwarding rules and a service attachment for the private connection. The table records the original handoff.

## Decision

**[`platform-network`](https://github.com/platform-factory/platform-network) lists each environment's private network, and production's public address.** It holds 24 objects in four files.

| File | What it holds |
|---|---|
| `network.yaml` in `dev`, `staging`, and `prod` | Six objects each: the network, its address ranges, the setting that lets other projects use it, the router and NAT (the way out to the internet), and the firewall rule that lets in Google's health checks |
| `prod/edge.yaml` | Six objects for production's public front door: the address, the web firewall, the certificate, the proof that we own the domain, the certificate map, and the map's entry that says which certificate answers for which address |

- **Argo CD on the management cluster applies the files.** It writes them to the cluster, and Config Connector, a controller that makes Google Cloud match files in Kubernetes, does the rest. The Argo CD project for this repository allows only the twelve kinds of object in these files, in one namespace.
- **The objects are taken over where they are.** They keep their names, their namespace `environments`, and their Google identity, `pf-management-kcc`. What changes is who puts them on the cluster: Argo CD, instead of a setup script in `platform-management`.
- **Nothing syncs by itself.** An administrator syncs one environment at a time, at an exact merged commit, development first.
- **The setup script now waits for the network.** It can read these objects but no longer create them. It stops if one is missing, or if the address ranges of the subnet, the network's block of addresses, differ from the environment's settings. It waits until all of them are Ready before it attaches a domain's project or creates the cluster.
- **A check on every pull request** allows only the files, objects, and formatting on its list. It also refuses address ranges that are not private, or that overlap another environment's.

## Why

**The network had no files of its own.** It was built by Python code in the setup script, next to the projects and the cluster. That script only creates. It cannot change an object that exists. A reviewer can now read the network itself, and a merged change has a way to reach it.

**We considered a separate namespace and a separate Google identity**, as machine access has. A cluster refers to its network by plain name, in its own namespace, so the network has to stay beside it. Config Connector uses one Google identity for each namespace, so the network shares the cluster's identity too.

**We considered moving the attachments too.** An attachment lets a domain's project use the environment's network. There is one for each domain in each environment, and they follow the list of domains. Moving them would mean a change in `platform-network` for every new domain, so they stay in the setup script.

**We considered a chart for these files.** The three networks are nearly the same, so plain YAML repeats itself. But a reviewer reads exactly what is applied.

## Consequences

- **Some things cannot be edited.** Config Connector refuses to change some fields, such as a subnet's region. A change there needs a new object with a new name, and everything moved to it. [`platform-network` lists them](https://github.com/platform-factory/platform-network#what-cannot-be-edited).
- **Removing a file removes nothing.** That is on purpose, so a mistake cannot take a network away from a running cluster. A person removes the object by hand, on the management cluster first and then in Google Cloud.
- **A new environment needs its network synced first**, as well as its machine access. The setup script stops if the network or one of the two machine grants is missing.

  > **Clarification · December 31, 2026.** Only the environment's two machine grants go first. [Registry access comes after ownership verification](0034-machine-access-in-one-repository.md#activation-order).

- **The address ranges are in two places.** The cluster's settings in `platform-management` need them too. A change has to be made in both.
- **The check reads only the files.** It cannot tell whether they match what is live. An administrator compares them with the management cluster before a sync.
- **This limits mistakes. It does not contain a takeover.** Whoever controls the management cluster controls these networks.
- **The management cluster's own network has not moved.** Terraform in [`platform-bootstrap`](https://github.com/platform-factory/platform-bootstrap/tree/main/management) makes it, because it has to exist before anything here can run.
