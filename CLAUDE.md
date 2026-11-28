# Platform Factory — project instructions

Public repo (Apache-2.0): an opinionated developer-platform pattern (GitOps
control plane, approval-boundary repo topology, knowledge-as-code layer) with a
GCP reference implementation. This working repo is the design seed; the reference
implementation is the other repos of the `platform-factory` GitHub org (see the
README's repo map).

## Layout

- `docs/design/` — the core design docs (platform pattern, knowledge layer,
  factory framing/articulation)
- `docs/adr/` — decision records, numbered; ADRs are **superseded, never
  edited** once committed to `main` (a correction before that first commit is
  disclosed rather than hidden — in the ADR's status line or in the linked
  build-log entry; the index in `docs/adr/README.md` records what each
  decision later became)
- `docs/build-log/` — build-as-experiment evidence trail (ADR-0008): the
  claims register is append-only and grades change only via a linked
  build-log entry; every build milestone ends with an entry
- `docs/GLOSSARY.md` — the terms the README and the entries use
- `research/` — primary-source research digests with confidence labels
- `CLAUDE.local.md` — private working context, gitignored; read it at session
  start, never commit it or copy its contents into public files

## Conventions

- **Dogfood knowledge-as-code:** any session that changes the design ends with an
  ADR or design-doc update in the same session. Decisions without an ADR didn't
  happen.
- **Provenance discipline:** no client names, employer names, industries, or
  internal project codenames anywhere in committed content — ever. Provenance
  is always phrased as "a from-scratch, generic pattern: no client or employer
  code, config, or data." Never say the patterns were run in production (the
  factory layer is new, so this is not what ran anywhere), and never name an
  industry (the pattern is for any business). The same goes for other
  companies: never cite a vendor's reference customers or named adopters as a
  signal for a tool; judge tools on their own properties. If unsure whether a
  detail is generic, it goes in CLAUDE.local.md, not here.
- **Research standard:** load-bearing claims verified against primary sources,
  labeled [C] confirmed / [I] inferred; unverified items listed explicitly. Don't
  soften this — it's the repo's credibility.
- **Everything public-facing gets written to be read:** plain explanations,
  why → mental model → mechanism, before code or YAML.

## Cloud target

GCP, as built through M3: GKE Standard, Argo CD, Config Connector fed by Helm
charts only the platform renders (ADR-0017; Crossplane ran until the M2b
cutover and is the documented alternative), Kyverno, GKE Gateways with Cloud
Armor and Certificate Manager, Cloud DNS with delegated environment zones and
wildcard records (ADR-0021 §5), images through Artifact Registry (ADR-0010),
and the engine's permissions as custom roles in `platform-roles` (ADR-0018).
Not built: ESO (out of M3, ADR-0021 §16) and external-dns (superseded,
ADR-0021 §5). The reference engine is GCP-only: what carries to another cloud
is the arrangement, not the engine (ADR-0017, Consequences). AWS-specific
survey material in `research/` is retained and labeled.
