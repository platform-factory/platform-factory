# ADR-0029 · Cloudflare in front of production

Status: Accepted · December 27, 2026 · for production's public services, replaces the public DNS and certificate choices in [ADR-0021](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0021-the-approval-boundary-on-the-config-connector-engine.md) §5 and §6 and the one-domain rule in [ADR-0004](https://github.com/platform-factory/platform-factory/blob/4df56e05243deb5e3589b83cb4282d8c4ef2ea42/docs/adr/0004-single-domain-delegated-env-zones.md). It takes up the "Cloudflare-proxied edge" that ADR-0021 §16 left out. Of the new parts below, only the gateway's certificate check exists so far.

Note, December 30, 2026: both checks below have been in place since December 28, 2026, and [the sign-in test](../build-log/sign-in-page.md) covers them. The status line above and the Evidence section describe December 27.

## Decision

A visitor reaches Cloudflare first, then Google's gateway, then the service. Two checks guard that path.

1. **The gateway accepts connections only from our Cloudflare site.** Cloudflare shows the gateway a client certificate on every connection (mutual TLS). That certificate comes from a small certificate authority used for nothing else. Google drops a connection without it before choosing a route. Git holds the authority's public certificate and never a key. The production chart must refuse to create a public gateway without that certificate.

   > **Correction · December 31, 2026.** The gateway checks the client certificate. A direct request with a valid certificate can also reach the service. The [source address rule](../design/workload-delivery.md#public-addresses) only logs mismatches.

2. **Cloudflare asks every visitor to sign in** until a security test has passed. One rule covers every name one level below the domain, and only members of the Cloudflare account get through. The rule can be removed after the test. The certificate check stays.

   > **Test limit · December 28, 2026.** Membership is the configured rule. The team did not test a signed-in visitor from outside the account.

3. **Public services use a separate registered domain**, with its DNS at Cloudflare. Google still issues the gateway's own certificate, which needs one permanent DNS record there.
4. **A file in [`edge-config`](https://github.com/platform-factory/edge-config) still decides what is public.** The Cloud Armor web firewall still covers every route.

## Why

Cloudflare protects nothing if the gateway still answers everyone else. Anyone who learned the gateway's address could go around the sign-in page.

| Alternative | Why we did not choose it |
|---|---|
| Accept only Cloudflare's IP addresses | Every Cloudflare customer shares them, so an address does not prove that a request came through our site [I]. This could be added later as an extra check. |
| Cloudflare's ready-made certificate | It is shared across all Cloudflare accounts, so it proves the network and not the site [C1]. |
| Cloudflare Tunnel | It needs no public address and has fewer parts. It would leave the GKE gateway unused. If managed in Cloudflare's dashboard, it would also move the choice of what is public out of Git. This is the fallback if the certificate check stops working. |
| Names under the existing domain | A sign-in rule for the whole domain would also cover its other sites. Cloudflare's free certificate covers only one level below a domain [C2], so the current, deeper names would need a paid one. |

## Consequences

- Production depends on Cloudflare as well as Google.
- When the client certificate expires, every public service goes down. Cloudflare can send a warning 30 and 14 days before [C3].
- Google does not check whether a client certificate has been revoked [C4]. If the key leaks, replace the authority. The chart must accept more than one authority, so the old and new can overlap.
- Whoever controls the Cloudflare account can get past both checks. Protect it like a production credential.
- If something breaks, remove the route file. Never fix an outage by loosening the certificate check.
- Cloudflare is set up by hand for now, so its settings are not in Git.

## Evidence

[The gateway test](../build-log/gateway-lock.md) shows the certificate check refusing calls. The Cloudflare half of this decision has not been built or tested.

**Update · December 28, 2026.** In the [sign-in test](../build-log/sign-in-page.md), all 80 signed-out requests through Cloudflare reached the sign-in page. Direct connections without a trusted client certificate failed.

[C] means confirmed in the vendor's documentation, read on December 27, 2026. [I] is our inference.

- [C1] Cloudflare, [Authenticated Origin Pulls](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/)
- [C2] Cloudflare, [Universal SSL limitations](https://developers.cloudflare.com/ssl/edge-certificates/universal-ssl/limitations/)
- [C3] Cloudflare, [Zone-level Authenticated Origin Pulls](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/set-up/zone-level/)
- [C4] Google Cloud, [Mutual TLS overview](https://docs.cloud.google.com/load-balancing/docs/mtls)
- The gateway setting: Google Cloud, [Secure a Gateway](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/secure-gateway)
- What one sign-in rule covers: Cloudflare, [Application paths](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/app-paths/)
