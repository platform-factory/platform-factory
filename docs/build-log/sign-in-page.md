# Hello World is back, behind a sign-in page

December 28, 2026, UTC · [The decision](../adr/0029-cloudflare-in-front-of-production.md) · [Previous entry](gateway-lock.md)

**Hello World has a public address again, and only people we let in can open it.** Visitors reach Cloudflare first and must sign in there. Production's gateway refuses anyone who tries to go around Cloudflare. The address is under `juniperbaylabs.com`; Juniper Bay Labs is a made-up company.

## The change

- **Domain:** production moved to `*.juniperbaylabs.com`, with a new Google certificate. The gateway's own check for our client certificate now comes from Git instead of an operator's manual change.
- **Cloudflare:** one proxied DNS record sends every name directly under the domain through Cloudflare. A sign-in rule covers the same names. Cloudflare holds our client certificate and shows it to the gateway. These settings are made by hand and are not in Git.
- **Hello World:** [one file in `edge-config`](https://github.com/platform-factory/edge-config/pull/31) gave it an address.

## It took two tries

On the first try, everyone who signed in got `403 Forbidden`. Cloudflare keeps a visitor signed in with a cookie that holds a long random token. Our web firewall's SQL injection rule read that token as an attack. We took the address down again, 11 minutes after publishing it.

The test before that could not have found it. With no service published, requests never reach the web firewall.

The firewall now [skips that one cookie](https://github.com/platform-factory/platform-management/pull/24) and checks everything else. An attack hidden in that cookie would pass this rule, but Cloudflare checks the cookie first and sent a forged one to the sign-in page.

## The test

These calls ran for 45 seconds on the second try, soon after Hello World first answered:

| The caller | Calls | Result |
|---|---|---|
| Signed out, through Cloudflare | 80 | Sign-in page, 80 times |
| Direct to the gateway, no certificate | 40 | No answer, 40 times |
| Direct, a lookalike certificate | 40 | No answer, 40 times |
| Direct, our certificate | 38 | `Hello, World!` 36 times, `404` twice |
| Direct, our certificate and a made-up sign-in cookie | 37 | `Hello, World!`, 37 times |
| Direct, our certificate and a fake SQL injection | 105 | `403`, 105 times |

Then in a signed-in browser, `Hello, World!` loaded 20 times out of 20, and the same fake attack was refused 20 times out of 20.

Both protections also held while the address was coming up: 54 signed-out calls and 54 direct calls without a certificate, and none got through.

## Delays to expect

- **A new address is patchy at first.** Google first served Hello World about seven minutes after the merge. For the next 15 minutes or so, about 1 call in 100 still got `404`, because some of Google's servers had not received the new route. After that, 1,850 calls in a row worked. Wait about 20 minutes before trusting a new address.
- **A new certificate can be late.** Google first looked for our proof of domain ownership before we had added it to DNS. It tried again by itself, about 40 minutes later.

## What this does not show

- **Someone else signing in.** The rule should refuse a person who is not a member of our Cloudflare account. Nobody has tried it.
- **Other locations.** All calls came from one computer.
- **The Cloudflare settings surviving a mistake.** They are not in Git, so nothing would put them back.
- **Hello World itself.** It still has not had a security test. The sign-in page stays until it has.
