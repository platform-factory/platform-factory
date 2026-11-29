# ADR-0025: The agent layer is not pursued in this project

Status: Accepted 2026-11-29, at M4's close · does not pursue, in this
project, the agent layer of ADR-0006 (heavier gates for knowledge that agents
execute), ADR-0007 (the autonomy ladder) and ADR-0024 (the ladder on one
CI-only change class); retires C-15..C-21, which no later milestone will test;
says that C-22's cases that did not run will not be run; leaves C-12's
remainder and C-18's type (c), which ADR-0024 moved past M4, with no
milestone; supersedes nothing: ADR-0006, ADR-0007 and ADR-0024 stay unedited,
as a design that was written and not run, and this ADR says nothing about
whether that design is right or wrong · from the maintainer's decision of
2026-11-29, before M4's first agent pull request

## Context

ADR-0006 and ADR-0007 were written in July 2026. ADR-0024 is dated
2026-11-11 and merged at 2026-11-12T01:22:53Z (concept #45), with M4's
readiness note in the claims register, before any M4 build command ran. M4's record is in
[`docs/build-log/m4-factory-slice.md`](../build-log/m4-factory-slice.md).
Where things stood when the decision was taken, one line each:

1. **The machinery was built and probed.** The controls repo, two GitHub
   Apps, `class-scope` and `go-test` on `svc-hello`, the skill and its
   freshness check in `platform-knowledge`, and probes P1 to P4 on a
   throwaway repository, from 2026-11-12 to 2026-11-21.
2. **The L1 switch-on did not happen.** It waited from 2026-11-21, because
   the `claude` App's installation had been widened back to all
   repositories, undoing human step 1; it still read so on 2026-11-29 (the
   build log, Surprise 2). The reason the maintainer gave is a different one,
   in the Decision below. No queue item and no agent pull request was opened
   on `svc-hello`.
3. **The register had no path for a stop before the window opened.** Its
   window runs eight weeks from the first agent pull request, and its
   readiness note says "No claim is cut from M4 here, because a cut would be
   a reschedule and NOT REACHED is the honest word for one."

ADR-0020 item 1 says a claim graded NOT REACHED "stays open for a later
milestone, or an ADR retires it." This ADR is that ADR for C-15..C-21.

## Decision

The maintainer decided on 2026-11-29 to drop M4 before its first agent pull
request, because how agent-made changes are admitted is left to whoever uses
this pattern, or one like it.

### 1. The agent layer is not pursued in this project — retires C-15..C-21

No later milestone of this project builds or runs ADR-0006's heavier gates,
ADR-0007's ladder or ADR-0024's slice. C-15..C-21 are graded NOT REACHED at
M4's close, each with the precondition of its own test named, and no later
milestone will test them. "Retires" means only that: each claim's text and
its NOT REACHED grade stay in the register as they are, under its append-only
rule (ADR-0008).

### 2. C-22's cases that did not run will not be run

C-22 is graded PARTIAL, its ceiling, on the cases that ran in order step 5,
before the L1 switch-on was due: the staged true positive, the skill's
re-verification (a local run), release 1 and its pin. Its true negative and
its pin advance and revert needed merged class bumps, and none merged. They will not be run, and neither will the
question bank, its grader, gap tickets or the comparison arms, which M4 did
not build.

### 3. ADR-0006, ADR-0007 and ADR-0024 stay as written

They are not superseded and not edited. They stand as a design that was
written and not run in this project. This ADR does not say whether the design
is right or wrong, and nothing in M4's record grades it.

## Consequences

- C-15..C-21: NOT REACHED, retired by §1. C-22: PARTIAL, at its ceiling,
  with §2's cases not run. The scoreboard cells link M4's entry.
- C-12's PARTIAL stands. Its remainder, "the PRs merged since the last healthy
  state", and C-18's type (c) need a change class with a deploy event, which
  ADR-0024 §2 and §15 moved past M4; they now have no milestone. The CI
  image identity, which ADR-0024 §2 moved with the prod-tag-bump class to a
  later milestone, has no milestone either; the answer to svc-hello#16
  follows from this. C-25's cell does not change.
- The record stays published: the three ADRs, the register's M4 claims, its
  readiness note and corrections 1 to 15, the `m4-preregistered` tag and its
  archives, the controls repo, the probe repository, the skill and its tags,
  and the class-scope history on `svc-hello`. The close-out acts, done and
  pending, and the plan to archive are listed in M4's entry.
- `docs/adr/README.md` carries a dated row for ADR-0006, ADR-0007 and
  ADR-0024, and for ADR-0021 §11 and §16, whose M4 parts ADR-0024 decided.
  Those ADRs are not edited.
- Taking the layer up again in this project would need a new ADR and new
  claims. This ADR does not plan one.
- Not decided here: whether the design of ADR-0006, ADR-0007 and ADR-0024 is
  right or wrong; and the stale lines ADR-0024 left to a sweep.
- No grade of an earlier milestone changes, and no ceiling moves.
