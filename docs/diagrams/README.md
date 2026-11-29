# Architecture diagrams

Self-contained HTML pages — open them directly in a browser, no build step or
server needed — and one Markdown page with a Mermaid figure for GitHub to
draw. The HTML pages render in light and dark mode and the topology diagrams
are zoomable (Ctrl/Cmd + wheel, drag to pan, ⛶ for full size).

| Page | What it shows |
|------|---------------|
| [`platform-factory-overall-architecture.html`](platform-factory-overall-architecture.html) | The whole pattern: the repo topology as designed for M1 (seven repos), the flow of a change (PR → CODEOWNERS tier → merge → Argo CD → Kyverno → Crossplane → cloud), three approval tiers, the autonomy ladder as designed for M4 (dropped on 2026-11-29 before its first agent pull request), build-milestone status as of early M1, with M4's added on 2026-11-29. |
| [`gcp-platform-factory-architecture.html`](gcp-platform-factory-architecture.html) | The layer-0 deep dive: `platform-bootstrap`'s four Terraform layers, persist-vs-teardown boundaries, the session teardown rhythm (claim C-02), the Artifact Registry image plane and its single egress pinhole (ADR-0010, claim C-23), the HA VPN to a peer network (never turned on, ADR-0011), and where Terraform's job ends (claim C-01). A note of 2026-11-29 at the top says its cost figures are list-price arithmetic from August, none of them measured. |
| [`approval-boundary.md`](approval-boundary.md) | A Mermaid flowchart in Markdown, checked against the repos on 2026-11-28: the three repos a team's change can live in, the approval each requires by design and on GitHub, and what the cluster refuses when a team makes a route or a raw cloud resource itself (Kubernetes RBAC, the tenant's Argo CD project, Kyverno). |

The two HTML pages cross-link: the overall page is *what the factory is*; the
layer-0 page is *the floor it stands on*. Diagrams are point-in-time snapshots
of the design — the source of truth remains `docs/design/` and the ADRs.

Note: GitHub renders HTML files as source. To view them from a clone, open the
files locally; they are fully self-contained except for Google Fonts and the
Mermaid CDN import.

For GitHub browsing, static PNG snapshots of both topology diagrams sit next
to the HTML (`overall-architecture.png`, `gcp-layer0-architecture.png`). The
HTML pages are canonical.

*2026-11-28:* both diagrams are snapshots from early M1 (the PNGs from
2026-08-06, the HTML from 2026-08-07; the HTML's only later change is a link,
on 2026-09-19), and the root README no longer embeds them. What has changed since: Config Connector, fed by Helm charts the
platform renders, replaced Crossplane and its Compositions (ADR-0017, M2b);
the site-to-site VPN was never built (ADR-0011 chose an identity-gated
endpoint and a Tailscale jump box); the root Application has auto-synced
since 2026-08-13; the edge is GKE Gateways with Cloud Armor and Certificate
Manager, and wildcard records in delegated Cloud DNS zones replaced
external-dns (ADR-0021, M3); and the org has fourteen repos, not seven. The
build logs and ADRs are current; the two HTML
diagrams and their PNGs are not.

*2026-11-29:* the agent layer the overall page draws, with its autonomy
ladder and milestone M4, was dropped on 2026-11-29 before its first agent
pull request ([M4 entry](../build-log/m4-factory-slice.md),
[ADR-0025](../adr/0025-the-agent-layer-is-not-pursued.md)). The page keeps
the drawing, says so in a dated note at the top, and no longer presents M4
as coming. Besides the link of 2026-09-19, the overall page also changed in wording
on 2026-11-28 (concept #61) and on 2026-11-29, and the layer-0 page gained a
dated note on 2026-11-29.
