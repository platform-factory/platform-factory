# One change from merge to production

December 26 and 27, 2026, UTC · [How a release moves](../design/workload-delivery.md#how-a-release-moves) · [Earlier trial](development-pilot.md)

**A merged change to Hello World reached development by itself, then staging and production by pull request, and opened in a browser over HTTPS.** A further pull request put production back on the earlier version. One operator did all of it, on the reference build's own clusters.

## The clusters

The management cluster came first. It then built development, staging, and production, one after another. All four were running about an hour and a half after the start. The production environment and its two Google Cloud projects were new. Earlier projects for development and staging were reused.

The first management sync failed. Argo CD checked Config Connector's new resource types before Kubernetes had finished registering them. The second attempt worked. A new installation should expect to sync twice until this is fixed.

## The release

| Step | Merged | Running | Time |
|---|---|---|---|
| Development, [the change](https://github.com/platform-factory/hello-world/pull/13) | 02:37:00 | 02:42:56 | 5 min 56 s |
| Staging, [first pull request](https://github.com/platform-factory/hello-world/pull/14) | 02:45:09 | 02:48:47 | 3 min 38 s |
| Production, [second pull request](https://github.com/platform-factory/hello-world/pull/15) | 02:51:01 | 02:53:05 | 2 min 4 s |
| Production, [rollback](https://github.com/platform-factory/hello-world/pull/16) | 02:53:31 | 02:55:24 | 1 min 53 s |

Development includes building, scanning, and publishing the image. Most of the remaining time is Argo CD waiting for its next look at Git. After the rollback, the live test passed in all three environments. In production it also checked that the web firewall refuses a SQL injection request.

## Errors during a release

A page check running once a second got three `503` errors during the first production release and two during the rollback. Hello World runs one copy. The old copy stopped as soon as the new one was ready, while the load balancer still sent it requests. Google's audit log shows the load balancer took about 12 seconds to finish removing the old copy.

[The fix](https://github.com/platform-factory/hello-world/pull/17) keeps the old copy answering for 60 seconds after it is replaced. Two rollouts compare the result, at five requests a second per check:

| Rollout | The copy being replaced | Requests | Failed |
|---|---|---|---|
| Adding the fix | Had no pause | 1,650 | 11, within 4 seconds |
| [The next release](https://github.com/platform-factory/hello-world/pull/18) | Had the pause | 3,086 | 0 |

That is one clean release, checked from one computer. Any other public service needs the same setting, and nothing enforces it yet.

## The public address

The certificate was issued about seven minutes after the DNS records changed, and the page answered over HTTPS about a minute and a half later. After about 14 and a half hours, [the address was taken down](https://github.com/platform-factory/edge-config/pull/27), because the service has not had a security test. Removing its one route file was enough. Hello World kept running inside the cluster, and no other service is public.

## What this does not show

- **Independent approval.** One person wrote and merged every pull request. The second-person rules for production releases and public routes are switched off until a second person joins.
- **Security.** Nobody has tested the public address for weaknesses.
- **Load.** The checks sent at most about ten requests a second to a page with fixed text.
- **Cost.** The clusters were still running when this was written. Final spend is unknown.
