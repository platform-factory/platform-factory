# ADR-0040 · A private connection to shared-prod

Status: Proposed · 30 December 2026 · uses [ADR-0039](0039-observability-tools.md)

## Decision

**`dev`, `staging` and `prod` send their logs and metrics to one receiver in `shared-prod`, each through a private address in its own network.** Google calls this Private Service Connect. The networks stay separate.

- **It works like a mail slot.** A sender can push data in and hear that it arrived. Nobody can reach back through it, and one slot does not lead to another.
- **The receiver knows a sender by its cluster's own signature.** Each cluster can sign a short note that says who it is. The receiver has one port for each environment, and each port accepts only that environment's cluster. The port decides the name the data is stored under.
- **The receiver keeps nothing.** A sender hears "done" only when the data is stored. Until then it keeps the data and tries again.
- **Each environment is switched on by itself**, development first.
- **`shared-nonprod` gets no connection.** It tests new versions of the tools with its own data.

The addresses are in [platform-network](https://github.com/platform-factory/platform-network#the-private-connection). The receiver is in [platform-config](https://github.com/platform-factory/platform-config/tree/main/fleet/tools#let-another-environment-send).

## Why

**We considered joining the networks.** That opens a road in both directions, and then only firewall rules would keep the environments apart.

**We considered a public address.** It would also work from another cloud. But it is a public door to the logs of every environment.

**We considered a certificate for each sender.** Somebody would have to make, hand out and replace each one in time. A cluster's signature is already there, lasts an hour and renews itself.

**We considered letting the cluster make Google's side of the connection.** Google then picks that name too, and all three senders need it, instead of one file.

## Consequences

- **It costs about $40 a month**, plus about $0.02 for each GiB sent. That is on top of the two shared environments.
- **It works only inside Google Cloud.** An environment in another cloud would need another road. The receiver could stay, and would need to know that cluster's signature.
- **One receiver, one copy.** While it is away, senders hold their data for about five minutes, and then drop it. Applications do not notice. Google's own logs keep working.
- **Google keeps the receiver's load balancer fixed while the connection exists.** Replacing it means taking the connection down first.
- **The receiver knows the cluster, not the program.** Any program in `development` that reaches the private address can send as `development`, but never as another environment. Network rules keep our services away from it.
- **A sender does not try again after a refusal.** If the receiver starts while Google's page with the public keys is away, it refuses everybody until the page is back. In our test that lost 11 of 194 log lines.
- **The receiver has one certificate, made by hand for a year.** Nothing warns before it ends.
- **The setup has a fixed order**, because Google picks a name in the middle of it. It cannot all be merged in one go.
- **Tested only on a throwaway local cluster**, with a small stand-in for Google's connection and for its page with the public keys. Data arrived under the right name, every wrong sender was refused, nothing was lost while the receiver and Loki were away, and sending went on after the first signature had run out. The real connection and Google's own network rules are not tested. The real addresses of the public keys were compared, but no real cluster has sent anything.
