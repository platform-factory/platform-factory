# Platform Factory project instructions

Public repository (Apache-2.0): an opinionated developer-platform pattern (GitOps
control plane, approval-boundary repository topology, knowledge-as-code layer) with a
Google Cloud reference implementation. This repository holds the documentation and the
installer. The code that runs is in the other repositories of the `platform-factory` GitHub
organization. For the list, see the repository table in `README.md`.

## Layout

The repository has the following parts:

- `docs/design/` and `docs/diagrams/`: how the current design works.
- `docs/adr/`: numbered architecture decision records (ADRs). Never rewrite a decision
  after it's on `main`. A new one replaces it. When a decision no longer applies, remove
  it and link its last version from the one that replaces it (ADR-0031).
- `docs/build-log/`: test records for the current design. Never change a result to
  look better. A new test gets a new record.
- `docs/GLOSSARY.md`: the terms that the pages use.
- `installer/`: the installation candidate. It reads
  `docs/releases/adoption-candidate/`, so don't move or edit that manifest.
- `CLAUDE.local.md`: private working context, ignored by Git. Read it at session
  start. Never commit it or copy its contents into public files.

## Conventions

This repository has the following conventions:

- **Only the current design (ADR-0031):** `main` describes what runs today. When
  something is replaced, remove it. Git history keeps it.
- **Record decisions:** any session that changes the design ends with an
  ADR or design-doc update in the same session. Decisions without an ADR didn't
  happen.
- **Provenance discipline:** no client names, employer names, industries, or
  internal project codenames anywhere in committed content, ever. Provenance
  is always phrased as "a from-scratch, generic pattern: no client or employer
  code, config, or data." Never say the patterns were run in production (the
  factory layer is new, so this is not what ran anywhere), and never name an
  industry (the pattern is for any business). The same goes for other
  companies: never cite a vendor's reference customers or named adopters as a
  signal for a tool. Judge tools on their own properties. If you're unsure whether a
  detail is generic, put it in `CLAUDE.local.md`, not here.
- **Research standard:** verify load-bearing claims against primary sources, and
  label them [C] for confirmed or [I] for inferred. List unverified items explicitly. Don't
  soften this. It's the repository's credibility.
- **Everything public-facing gets written to be read:** give plain explanations, in the
  order why, mental model, and mechanism, before code or YAML.

## Cloud target

The target is Google Cloud: Google Kubernetes Engine (GKE) Standard, Argo CD in every cluster, and Config Connector in management
(ADR-0026). What the machines may do, and who may upload images, is in
`platform-access`, which management applies with its own Google identity (ADR-0034). Each environment's
network, and production's public address, is in `platform-network` (ADR-0035).
Admission rules use ValidatingAdmissionPolicy, which is built into Kubernetes. Only
production is public, through a GKE Gateway with Cloud Armor, behind Cloudflare
(ADR-0029). Images come from Artifact Registry. Everything except production
and `shared-prod` runs on Spot machines (ADR-0030). What carries to another cloud is the arrangement, not the
engine.
