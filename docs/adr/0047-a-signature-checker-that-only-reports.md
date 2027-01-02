# ADR-0047 · A signature checker that only reports, in development

Status: Accepted · January 1, 2027 · uses [ADR-0046](0046-a-release-names-its-image-by-digest.md) and [ADR-0045](0045-one-security-tool-for-each-question.md)

## Decision

**Development's cluster checks who built a service's image, and only reports.** ADR-0046 left this decision open.

- **Every image that the [publish workflows](https://github.com/platform-factory/platform-workflows) build now carries a build record that GitHub signed.** The workflow stores the record beside the image in the registry.
- **Development runs Sigstore's [policy-controller](https://github.com/sigstore/policy-controller)**, from [`fleet/signatures`](https://github.com/platform-factory/platform-config/tree/main/fleet/signatures). When a workload in a domain's namespace is created or changed, the checker reads the record of each image that has a policy.
- **Only a listed service has a policy.** Today that's Hello World. Its image passes if a listed commit of its publish workflow built it, called from the service's own repository on `main`, on a machine that GitHub hosts.
- **A failed check is a warning and a line in the checker's log.** The checker stops no workload that the cluster's own rules accept. A workload goes through when the checker is down or slow.
- **No other environment has the checker.** The configuration fails if another environment asks for one.

Whether a cluster ever refuses an image, and whether another environment gets the checker, are separate decisions, and we haven't made them.

## Why

**The digest rule proves which image runs, and not who built it.** Since [ADR-0046](0046-a-release-names-its-image-by-digest.md), a cluster starts exactly the image that Git names, from the service's own registry path. Someone who can upload an image to that path and change the service's `main` branch can still run an image that our workflows never built. Only a person could notice, by verifying the signature by hand.

**The proof already existed.** GitHub signs a record of each build: which workflow ran, at which commit, and for which repository. The publish workflows already made that record, and GitHub kept it. They now also store it beside the image, where a checker in the cluster can read it. That needs no new key and no second signing step.

**We report first, because a checker that refuses can stop every release.** A wrong policy, a registry that it can't reach, or a checker that's down would each block a whole domain. So we first read its verdicts on real changes.

**We chose the tool that has one job.** We compared three, and tried only the first:

| Tool | Reads GitHub's record | What it adds |
|---|---|---|
| Sigstore policy-controller | Yes | One program that checks signatures |
| Kyverno | Yes, by its documentation | A whole policy engine, which overlaps the rules that the clusters already have built in |
| Google's Binary Authorization | Not in the mode that refuses | A second signature, made with a key that we would have to keep |

Two cells are unverified. Kyverno's "yes" comes from its documentation, and we didn't try it. Binary Authorization also has a check that only reports, and we didn't confirm whether that check can read GitHub's record.

**We wrote our own templates, because the official chart does more than we want.** It has no setting for the three differences that matter most:

- **The checker never writes into a workload.** The official chart also changes each workload: for an image with a tag and no digest, it looks up the digest and writes it in. Kubernetes runs that step before the cluster's own rule looks. The rule from ADR-0046 would then let through any tag that the checker can look up. Here, that step asks about no namespace.
- **It can't read Secrets outside its own namespace.** The official chart lets it read every Secret in the cluster.
- **It can change the definitions of its own two kinds only.** The official chart lets it change the definition of any kind in the cluster.

A test renders both charts and fails on any difference that it doesn't list. The others are small, such as three objects left out, and two lines that the namespace's pod security level needs. The test lists them all.

## Consequences

- **Nobody gets a message.** ADR-0045's tools send an email, and this one doesn't. A warning reaches whoever made the change, and the log. A warning never stops a change, so Argo CD applies it like any other. No alert reads the log.
- **Every change to a publish workflow needs a change in `platform-config` first.** A record names the exact commit of the workflow that made it, so the policy lists each commit that it accepts. An image from a commit that isn't listed gets a warning.
- **An image that has no policy or no record in the registry gets a warning.** That covers every service that isn't listed, and every image built before the workflows stored the record. Those records are only at GitHub.
- **The checker still refuses two things.** One is an image with a tag and no digest, which the cluster's own rule refuses first. The other is a policy of its own kind that it can't read.
- **The checker can reach any public address over HTTPS.** It needs the registry and Sigstore's public keys, and neither has fixed addresses that a network rule could name. It downloads those keys by itself, which ADR-0045's tools don't do with rules or code. Only Google's relay pod for the cluster's API can reach the checker.
- **It trusts GitHub and Sigstore's public service.** A record proves which workflow built an image, and not that anyone reviewed the source.
- **Falco's exception covers one more program.** The checker keeps its own entries with the cluster's API up to date, so it talks to the API as its job.
- **A person still [verifies the signature](../security.md#review-releases-and-their-origin) before a release.** A warning in one environment replaces nothing.

## What we tested

We ran the following tests in development. We sent each change without applying it:

- An image with a record passed and left a line in the checker's log.
- An image without a record got a warning, and the cluster still accepted the change.
- With the checker running, the cluster's own rule still refused a tag alone.

The checker also started again under its network rules and narrower rights, and Argo CD stayed in sync with it.

We haven't tested the following:

- A release through the checker as Git installs it, or a release that gets a warning
- The renewal of the checker's own certificate
- A first start on a new cluster
- Turning the checker off by removing it from the configuration
