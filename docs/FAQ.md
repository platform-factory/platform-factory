# Platform Factory FAQ

Use this guide to evaluate the [architecture](../README.md#start-here), try the Google Cloud example and decide what your organisation would need to operate it.

## 1. Who is Platform Factory for?

It’s for engineering organisations that want a consistent way to take services from development to production. A platform team can share deployment tooling, access controls and monitoring conventions across many services. Each product team still owns its code, infrastructure requests and day-to-day operations.

Start with the decisions your teams repeat today. The project hasn’t measured a team-size threshold or a return on investment.

### Do I need .NET?

No. [Run the Python example](TRY-IT.md#run-the-python-demo) using only the standard library. The clusters accept a [container](design/workload-delivery.md#add-a-service) in any language. The local tool that writes a new service's first files uses Python and PyYAML, and its build check knows only .NET 10 and Python 3.13. Hello World is a .NET service.

## 2. Can I install it or run it?

Start with the [local steps](TRY-IT.md). They run a sample service and [write a new service's first files](TRY-IT.md#start-a-new-service) on your laptop. The [Google Cloud pilot](build-log/development-pilot.md) used a management cluster, an operator with permission to establish trust and billing, and separate development and staging clusters. See the [management prerequisites](https://github.com/platform-factory/platform-bootstrap/tree/main/management) before planning a deployment.

To plan your own, start with [the installation page](installation.md).

## 3. What can I reuse, and what would I need for production?

You can reuse the layout, the Terraform for management and the cluster rules. The release path works too, but its build workflow supports only Hello World, so you would adapt it. [A release](design/workload-delivery.md#how-a-release-moves) starts in the service's own repository, and each environment has its own folder there. Production has [run Hello World](build-log/live-run.md) since 27 December 2026.

Before you take real traffic, get a second person to approve changes and test recovery with real application data. Decide where logs and metrics are kept, and who gets the alerts. The trial’s [private traffic tests](build-log/README.md#private-traffic) used made-up identities.

## 4. How can I check the results?

Start with the [test records](build-log/README.md). They separate public workflow runs, which you can open, from what one operator saw on private clusters. The grades have had no independent review.

You can also [run the local checks](TRY-IT.md) yourself.

## 5. Did another person approve the public route?

No. Hello World got a [public address](build-log/live-run.md#the-public-address) on 27 December 2026 and now sits [behind a sign-in page](build-log/sign-in-page.md). One person wrote and merged those changes, and the rule that asks for a second approver is switched off. The cluster doesn’t check whether anyone reviewed a pull request.

## 6. Can I apply this architecture on AWS?

The design could use AWS Controllers for Kubernetes (ACK). The public Google Cloud example uses Config Connector. The common idea is that the service team describes what it needs and the platform translates that request into cloud resources.

An AWS implementation needs its own identity, network, database and gateway configuration. This repository doesn’t include one.

## 7. Can an agent earn permission to merge changes?

The platform has no feature for earning it. A developer can use a coding agent to [propose a new service](design/workload-delivery.md#add-a-service) or a release, and the same checks run.

Nothing stops an agent from merging either, if its account can write to the repository. No rule asks for a second person's approval today, even where a merge reaches production. [Set those rules](security.md#review-releases-and-their-origin) before you give an agent write access.

## 8. How is the project licensed?

Platform Factory publishes its code and documentation under the [Apache 2.0 licence](../LICENSE). See [NOTICE](../NOTICE) for attribution and [CITATION.cff](../CITATION.cff) for citation details.

## 9. Does this contain code from an employer or a client?

No. It is a from-scratch, generic pattern: no client or employer code, config, or data. It is not built for any one industry. Any business that ships software could use it.
