# Production's gateway refuses strangers

December 27, 2026, UTC · [The decision](../adr/0029-cloudflare-in-front-of-production.md) · [Previous entry](live-run.md)

**Production's public gateway now refuses any connection that does not show our certificate.** This is the first of two protections that must be in place before a service is public again. The second, a Cloudflare sign-in page, is not built.

## The change

We made a small certificate authority and one client certificate signed by it. An operator then gave production's gateway the authority's public certificate and turned on a strict check, by hand. In Kubernetes this is the Gateway's `spec.tls.frontend` setting.

GKE did not apply it at first, because Google's Network Security API was off in that project. Results were steady a little over three minutes after the API was turned on. During the last minute of that, some calls were refused and others still got through. Wait before trusting a result.

## The test

No service was public, so a call that gets through receives the gateway's own `404` page. A refused call receives no HTTP response at all. Before the change, calls without a certificate got the `404`.

These calls went straight to Google's address during one minute:

| The caller shows | Calls | Got through |
|---|---|---|
| No certificate | 89 | 0 |
| A lookalike certificate, with the same names but from another authority | 88 | 0 |
| Our certificate | 88 | 88 |

Single calls using TLS 1.2 and HTTP/1.1 gave the same results.

**HTTP/3 stopped working for everyone.** The gateway accepted HTTP/3 connections before the change. Afterward, all 54 attempts failed, including the 27 that offered our certificate. The same command reached a public HTTP/3 site 25 times out of 25. The gateway's responses now tell browsers to stop using HTTP/3. We did not find this in Google's documentation, so test it again after any change to the gateway.

## What this does not show

- **Cloudflare.** It is not connected yet. The test used the certificate from an operator's computer.
- **Other locations.** Google serves this address from many places. All calls came from one computer.
- **A rebuild.** The check is not in Git, so a new gateway would not have it. A dry run suggests that applying the version in Git leaves the check in place. A real Argo CD sync has not been tried.
- **An expired certificate.** Nobody tested one.
- **Hello World itself.** It still has not had a security test.
