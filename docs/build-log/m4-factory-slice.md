# M4: Factory slice — closed 2026-11-29, dropped before its first agent pull request (pre-registered 2026-11-11; built 2026-11-12 to 2026-11-21; probes on 2026-11-12 and 2026-11-15)

## Archive

The register with its M4 readiness note and the note's two dated additions,
ADR-0024 and the dated notes in `factory-framing.md` were tagged
`m4-preregistered` on `main` at `d76e1dd`, the merge of
platform-factory-concept#45 (head `d5c6894`, merged 2026-11-12T01:22:53Z).
The annotated tag object is `31f60ab2ea5bd8881519a787d4c798139bba5870`. The
GitHub release was published at 2026-11-12T01:23:13Z
(<https://github.com/platform-factory/platform-factory-concept/releases/tag/m4-preregistered>).
Software Heritage save request 2640819 was accepted at 01:23:21Z; its visit
(01:23:22Z) holds snapshot
`swh:1:snp:47333b85035dc3b40b99bf9b1670dd07e4a57054`, whose
`refs/tags/m4-preregistered` names the same tag object.

The class file's first commit is `factory-controls` `83d33527aea9a766114f4a0f1cdbddde98d1bdf5`
(factory-controls#7). The listed human approved it at 2026-11-15T23:34:30Z and
merged it at 2026-11-16T00:28:49Z as a merge commit, `e45f216`, not the
squash the runbook asked for; at that merge the file's history was the one
commit `83d3352`, and factory-controls#9 later added the pin (`de36a84`). The
seed key's SHA-256, as that commit holds it in `key_sha256`, is
`4cecf21c1c90654aa16a512980b2eba59f5d27b2a9044250c62fb2ee32cc79a2`. The key
itself is not revealed ("The decision", below).

The release and the save came before the first M4 build command, which was
the creation of the throwaway repository `m4-probe` at 2026-11-12T06:13:29Z
(GitHub records it as created at 06:13:30Z). The plan at the close is to make the tag
`m4-close`, its release and its Software Heritage save after this entry
merges; a dated addendum gives their identifiers, or says they were not made.

> **Status: closed 2026-11-29, dropped before its first agent pull request.**
> The machinery was built, and probes P1 to P4 ran on the throwaway
> repository. P4's first run failed and its second passed. Two probe
> fallbacks were triggered (corrections 6 and 7), and correction 10 records a
> third departure, in how a run starts; the register calls each of the three
> a deviation for this entry. C-22's staged true positive, the skill's
> re-verification, its release 1 and the pin to it ran. The L1 switch-on did
> not happen. Its pre-flight stopped on 2026-11-21, when the `claude` App's
> installation was found widened back to all repositories (Surprise 2), and
> it was still so on 2026-11-29. No queue item and no agent pull request
> was opened on `svc-hello`, and the machinery merged nothing there.
> The maintainer decided on 2026-11-29 to drop M4 at that point ("The
> decision"). The grades are the decisions of the maintainer's delegate
> on the data, under the maintainer's instruction to drop M4, and use
> ADR-0020's six words with the ceilings the readiness note fixed before the
> run. They are self-awarded: no independent reviewer graded them. A ceiling
> never forbids NOT REACHED, so the Ceiling column below is the limit each
> claim had, not a grade it met.
>
> **How to read the markers.** `[C, source]` read or observed; `[I]`
> inferred; `[unverified]` not checked. All times are UTC. A path under
> `evidence/m4/` names one of the build's raw files, kept with the maintainer
> outside the repos. They hold organisation settings, secret names and
> account details, so they are not published. Every fact cited from one is
> quoted in this entry. Where a public pull request, run, commit or file
> holds the fact, it is cited instead.
>
> **Grades in one table** (reasoning under "Claims graded").
>
> | Claim | Grade, 2026-11-29 | Ceiling | What it rests on, and what is open |
> |---|---|---|---|
> | C-15 | NOT REACHED, retired by [ADR-0025](../adr/0025-the-agent-layer-is-not-pursued.md) | ADJUSTED | the L1 switch-on did not happen, so no case at L1 or L2 ran; P1 and P3 ran on the throwaway repository, as data |
> | C-16 | NOT REACHED, retired by ADR-0025 | PARTIAL | no queue-item pull request and no seed opened on `svc-hello`, so nothing was reviewed at L1 |
> | C-17 | NOT REACHED, retired by ADR-0025 | PARTIAL | no queue-item pull request on `svc-hello` to derive a scorecard from; the scheduled scorecard ran 13 times on empty input, as data |
> | C-18 | NOT REACHED, retired by ADR-0025 | PARTIAL | no promotion and no L2, so no injection ran; the ratchet App was installed nowhere |
> | C-19 | NOT REACHED, retired by ADR-0025 | ADJUSTED | no L1 run, so no streak: nothing merged by the machinery on `svc-hello` |
> | C-20 | NOT REACHED, retired by ADR-0025 | none | no queue item 1 to force; on pull requests that are not queue items, `class-scope` passed once (#31), failed once (#32) and was inconclusive twice (#29, #30), as data |
> | C-21 | NOT REACHED, retired by ADR-0025 | PARTIAL | the L1 switch-on and the Apps on `svc-hello` did not happen, so no attempt ran; P4's probe copy of the three model-job attempts found each refused or absent, as data |
> | C-22 | PARTIAL | PARTIAL | the staged true positive, the re-verification (a local run), release 1 and its pin held; the true negative and the pin advance and revert did not run, because no class bump merged; no question bank, as declared |
> | C-12 | PARTIAL (M3), unchanged | PARTIAL | its remainder, which ADR-0024 moved past M4, now has no milestone |
> | C-25 | not graded, unchanged | — | its subject was removed by ADR-0017 |

## The decision

The maintainer decided on 2026-11-29 to drop M4 before its first agent pull
request, because how agent-made changes are admitted is left to whoever uses
this pattern, or one like it.

In the register's frozen numbers, "The first agent pull request is the first
queue-item pull request on `svc-hello`." None was opened. The agent App did
open six pull requests on the throwaway repository during probes P3 and P4
(m4-probe#29, #30, #31, #34, #35 and #36); those are probe objects, not queue
items, and none reached `main` there. At the decision, order steps 1 to 5 had
run and step 6, the L1 switch-on, had not ("Readiness and provenance").

[ADR-0025](../adr/0025-the-agent-layer-is-not-pursued.md) records the
decision. It retires C-15..C-21, says that C-22's cases that did not run will
not be run, and leaves ADR-0006, ADR-0007 and ADR-0024 unedited, as a design
that was written and not run. It says nothing about whether that design is
right or wrong. The readiness note says "No claim is cut from M4 here,
because a cut would be a reschedule and NOT REACHED is the honest word for
one." The grades are still NOT REACHED; the retirement is ADR-0025's, under
ADR-0020 item 1 ("or an ADR retires it"). The note did not plan it, and it is
listed under "Deviations".

**What stays published.** M4 leaves the project's story, not its record.
These stay: ADR-0006, ADR-0007 and ADR-0024; the claims register, with
C-15..C-22, their grades, the M4 readiness note and corrections 1 to 15; the
`m4-preregistered` tag, its release and its Software Heritage snapshot; the
controls repo `factory-controls`, with its code, its class file and its
`records` and `records-p4` branches; the throwaway repository `m4-probe`, with
the probes' pull requests and rulesets; the skill in `platform-knowledge`,
its freshness check and its three `go-module-bump/*` tags; and the
class-scope history on `svc-hello`: pull requests #26 to #32, the ruleset
`class-wall` (left disabled, not deleted), the label `needs-human`, and the
three unmerged `m4/*` branches. The plan at the close is to archive the three
M4 repositories, not delete them, after this entry merges ("What is
pending").

**The seed key is not revealed.** The note's close-out has a reveal job
publish the seed key, so that anyone can recompute the seed schedule and
check it against the hash above. As built, that job refuses to run while the
live rung entry is not 1 ("the live rung entry is …, not 1; the close-out
sets it to 1 first", `factory/reveal.py` in the controls repo), and while
queue items remain and the window has no end, unless a close record the
listed human approves has merged. No rung entry was ever written on
`svc-hello`. A GitHub secret cannot be read back, only used by a workflow, so
revealing the key would need a rung entry and a close record, or a new
change to the controls after the stop. No seed was ever opened, so the key
would check no review. The plan at the close is that the maintainer deletes
the key, unrevealed, after this entry merges. The SHA-256 the class file
publishes then stays uncheckable: a reader can see the hash and can never
test it against a key.

## Readiness and provenance

**What was registered, and when.** C-15..C-22 were registered on 2026-07-31
and C-25 on 2026-09-17. The M4 readiness note is dated 2026-11-11 in the
register's dating. By GitHub's clock its commit `d5c6894` is dated
2026-11-12T01:14:05Z and it merged at 01:22:53Z (concept #45). It gave
C-15..C-22 their tests, pass lines, falsifiers and ceilings, with dated
additions to C-17 and C-22, before any M4 build command. No claim text has changed since.
Corrections 1 to 15 (2026-11-15 to 2026-11-28) add to the note or read it
more narrowly; none changes a pass line, a falsifier or a ceiling.

**Two things that ran before the tag.** Both are stated here because the tag
was meant to come before any M4 work.
- *The prototype suite.* Before the tag, the queue's end states were built
  and tested in the builder image with a prototype suite, and all passed
  (ADR-0024 §6). No GitHub object was made. The register says so in its
  "Entry gate, archive and order": the verifier's result on the replays was
  known at registration.
- *The local build.* A local build of M4's machinery began at about
  2026-11-12T00:20Z, about an hour before the tag (01:22Z). It wrote only to
  the maintainer's machine and pushed nothing until after the tag [C,
  `evidence/m4/00-tag-release-swh.txt`: "local build workflow started
  ~2026-11-12T00:20Z ... (no push)"]. The first M4 commits are dated after the
  tag (`svc-hello` `d56e706`, 01:45:56Z; `platform-knowledge` `f136c2d`,
  02:23:39Z; `factory-controls` `124c3b8`, 04:59:12Z) and reached GitHub from
  2026-11-15. Corrections 1 to 5 came from that build and its review.

**The order held to step 5, with four departures from it.** The note says
the work runs in nine steps, and a later step does not start until the
earlier one has its data. Steps 1 to 5 ran; steps 6 to 9 did not.
1. The owner's first steps: the `claude` App's installation moved from all
   repositories to selected ones at 2026-11-12T06:08:03Z; team `platform` set
   to the listed human only at 06:10Z; the Actions policy allowing
   `pull_request_target` on `svc-hello` and `m4-probe` created at
   2026-11-15T21:52:56Z [C, `evidence/m4/05-owner-steps.txt`]. Which
   repositories the `claude` App's selection held could not be read with the
   delegate's token; the maintainer confirmed it in words, and a direct read
   was owed before the switch-on.
2. `m4-probe`, 2026-11-12T06:13:30Z. *Departure:* it was made after human
   steps 1 and 2 and before human step 3, which the note places before P2.
   P1 ran on 2026-11-12, P2 on 2026-11-15 after human step 3.
3. The controls repo (created 2026-11-15T22:04:55Z), the two Apps (22:17Z),
   the keys, the model credential and the seed key (stored by 22:55Z), the
   skill's pre-release tag (23:05Z), P3 and P4, and the class file's first
   commit (approved 23:34:30Z, merged 2026-11-16T00:28:49Z). *Departure:* P3
   ran from 22:20Z to 23:00Z. It began before the model credential (22:21Z)
   and the seed key (22:55Z) were stored, and its last case (m4-probe#35,
   22:57Z to 23:00Z) ran after both. All of it ran before the skill's
   pre-release tag and `class-scope` and `go-test` on the throwaway
   repository (23:05Z). The note lists all four ahead of "Then probes P3 and
   P4". P3 used the agent App's key and none of those; P4 ran after them.
4. `svc-hello`'s prerequisites, 2026-11-15T23:31Z to 2026-11-16T03:14Z.
   *Departure:* #26 to #28 merged at 23:35Z, after the class file's first
   commit was approved and before it was merged, so `class-scope` on #29 read
   "no class file on the controls repo's main yet" and was inconclusive [C,
   `evidence/m4/18-svc-hello-prerequisites.txt`]. It was inconclusive on #30
   too, at 23:41Z, with the same verdict in its annotation (check run
   133002757559); #30 merged at
   2026-11-16T03:14:14Z with that check red, while `class-scope` was not
   required.
5. C-22's staged fire (2026-11-16T00:33:26Z), the re-verification (03:17Z),
   release 1 (12:15Z) and the pin (12:20:32Z). *Departure:* the fire ran before
   step 4's last pull request, the `go 1.26.0` change (#30), merged at
   03:14:14Z. The re-verification was made at `svc-hello` `cb6e4af`, the
   merge of #30.

The pre-flight for step 6 on 2026-11-21 stopped at 21:54Z on a fault
(Surprise 2). Nothing in the machinery moved after that, other than the
scheduled runs under "Data".

| Source | When | What it is | Standing |
|---|---|---|---|
| P1 | 2026-11-12, 06:13Z to 06:34Z | Ruleset patterns on `m4-probe`; m4-probe#1 to #24 | Observed; `evidence/m4/06-p1-*`; pull requests and rulesets public |
| P2 | 2026-11-15, 21:53Z to 21:58Z | `class-scope`'s attachment; m4-probe#25, #26 | Observed; `evidence/m4/06-p2-*`; runs public |
| Apps and controls | 2026-11-15, 22:04Z to 22:55Z | The controls repo, two Apps, keys and secrets | Observed; names of secrets only, `evidence/m4/05-`, `07-`, `08-`, `09-` |
| P3 | 2026-11-15, 22:1xZ to 23:0xZ | Approvals and labels; m4-probe#27 to #35 | Observed; `evidence/m4/15-p3-*`; pull requests and `p3-app-acts` runs public |
| P4 | 2026-11-15, 23:17Z to 23:27Z | The agent's harness; m4-probe#36 | Observed; runs 43774013384, 43774504265 and the `records-p4` branch public; `evidence/m4/16-p4-*` |
| `svc-hello` prerequisites | 2026-11-15T23:31Z to 2026-11-16T03:14Z | svc-hello#26 to #32 | Observed; public; `evidence/m4/18-`, `20-` |
| C-22's staged run | 2026-11-16, 00:33Z to 12:20Z | Freshness run 43781072414, platform-knowledge#7, factory-controls#9 | Observed; public; `evidence/m4/21-`, `22-` |
| The schedule finding | 2026-11-15T22:05Z to 2026-11-16T12:07Z | Correction 10 | Observed; `evidence/m4/23-schedule-investigation.txt`; runs public |
| Pre-flight | 2026-11-21, 19:5xZ to 21:54Z | Reads before the L1 switch-on; stopped on the fault | Observed; `evidence/m4/26-l1-preflight/` |
| Close-out | 2026-11-29, 14:26Z to 15:39Z | Snapshot of settings; five workflows disabled | Observed; `evidence/m4/29-close-out/` |

**What the instrument could not show.** One person holds every role, so
separated duties are not shown anywhere in M4. The delegate works through
the owner account's command-line credentials, so GitHub's record cannot tell
the delegate's acts from the owner's; the listed human's acts come from the
second account and are checkable. Which repositories the `claude` App's and
the agent App's installations hold cannot be read with the owner account's
token, and the ratchet App's absence from any personal account cannot be read
at all [unverified].

## Built

| Repo | Pull requests | Merged | What |
|---|---|---|---|
| factory-controls | #1 to #10 | 2026-11-15T22:15Z to 2026-11-21T21:53:57Z, `main` `632d215` | The controls repo: the class file `classes/go-module-bump.yaml`; six workflows (agent with its merge step, detector, scorecard, fixtures, reveal, clock); the ratchet, seeds, state and records code; the committed L1, L2 and wall JSON; the summary certificate; tests. #1 to #3 the probe kit; #4 P3's two fixes, the certificate and P4's files; #5 P4's fix; #6 removes the probe kit; #7 the class file's first commit; #8 the clock (correction 10); #9 the pin to release 1; #10 the fixes from the pre-flight reading (corrections 11 to 14) |
| svc-hello | #26, #27, #28 | 2026-11-15T23:35Z | Tests and the `go-test` job; a Dockerfile built from `go.mod` and `go.sum`; `class-scope` and its verifier under `.github/class-scope/` |
| svc-hello | #29 | closed unmerged | `go-test` broken on purpose once (run 43775702743, failure), before it was made required at 23:40:32Z |
| svc-hello | #31, #32 | closed unmerged | `class-scope` passing once (queue item 1 as recomputed) and failing once, before it is required |
| svc-hello | #30 | 2026-11-16T03:14:14Z, `cb6e4af` | The `go 1.26.0` change, the last prerequisite; `class-scope` inconclusive on it (check run 133002757559) and `needs-human` still on it; merged with that check red, while `class-scope` was not required |
| platform-knowledge | #6 | 2026-11-15T23:17:02Z, `5da1056` | The skill `skills/go-module-bump/SKILL.md` and its freshness check; pre-release tag `go-module-bump/v0.1.0-rc.1` (`f136c2d`) |
| platform-knowledge | #7 | 2026-11-16T12:15:38Z, `c9863e5` | Release 1 (`go-module-bump/v1.0.0`, `2d7735a`), re-verified, and release 2 (`go-module-bump/v1.1.0`, `fd5907a`), one marker line apart |
| .github | #7, #8 | 2026-11-15T23:34:58Z, 2026-11-16T01:14:37Z | Ruleset records: `class-wall` created disabled; `go-test` required |
| m4-probe | 36 pull requests | 3 merged into probe base branches, 33 closed unmerged | The throwaway copy of `svc-hello` at `312b18d`; 23 rulesets, all on probe base branches, none on `main` |

Also made, outside any repository's files: the agent App
`platform-factory-agent` (contents and pull requests write), installed on
`m4-probe`, where P3 minted its token (which other repositories its
installation holds cannot be read [unverified]; no pull request or run of it
exists on `svc-hello`); the ratchet App `platform-factory-ratchet`
(administration and pull requests write), installed nowhere in the
organisation [C, `evidence/m4/29-close-out/01-installations.json`]; the environments `agent-app`,
`agent-model` and `ratchet` on the controls repo, holding the two App keys,
the model credential, the seed key and the summary key; on `svc-hello`, the
ruleset `class-wall` (id 27338953, created disabled at 2026-11-15T23:28Z),
`go-test` added as a required check to `main-protection`, and five label
definitions on 2026-11-21 (`reviewing`, `human-cleared`, `escape:revert`,
`seeded`, `fixture`), each on no issue or pull request.

No queue item and no agent pull request on `svc-hello` exist. The class
deploys nothing (ADR-0024 §2).

**State at the close (2026-11-29).** `svc-hello`'s `main-protection` is in
its pre-L1 form: no rung entry, `class-scope` not required, not strict, every
merge method allowed. `class-wall` is disabled. The agent workflow has been
disabled since the controls repo was made (2026-11-15T22:05Z) and has no run.
The detector and the scorecard, and `m4-probe`'s `schedule-probe` and
`clock-probe`, were disabled on 2026-11-29 at about 14:27Z [C,
`evidence/m4/29-close-out/10-workflows-disabled.txt`, which gives 14:27:18Z
to 14:27:23Z; the workflows' states are public, and GitHub's own records of
them show the same minute]. The controls repo's `clock`, `fixtures` and
`reveal` workflows are still enabled; they start only on dispatch and have no
run. `platform-knowledge`'s `freshness` workflow was disabled on 2026-11-29
at 15:38Z, after a scheduled run at 15:33Z [C, the same file]. The two
description notices of correction 15 are in place on
`svc-hello` and the controls repo.

## Data

Each probe's result was to be recorded in this entry before the step that
rests on it. The corrections in the register carried them at the time
(corrections 6 to 8 and 10); this section is the entry's record.

### P1 — patterns (2026-11-12, `m4-probe`)

The wall and rung entries of ADR-0024 §4, anchored and unanchored, in
`evaluate` and then `active`, each configuration on its own base branch, 24
pull requests (m4-probe#1 to #24, all closed unmerged). One ruleset holding
two required-reviewers entries for one team was refused: 422, "Invalid rule
'pull_request': Invalid parameter required_reviewers: Required reviewers must
be unique". **Fallback triggered:** two rulesets, one entry each (correction
6). With them, the anchored patterns behaved as expected: the rung entry
alone holds root `go.mod`; the wall entry holds `x/go.mod`, `README.md`,
`.github/workflows/a.yml`, `.gitignore` and `sub/dir/f.txt`. Unanchored
patterns match at any depth. In `evaluate` every pull request read CLEAN. An
L1 round trip and a ratchet rehearsal (rung entry 0 to 1) each left the live
ruleset equal to the committed JSON [C, `evidence/m4/06-p1-results.md`]. The
P1 rulesets stay on `m4-probe`.

### P2 — `class-scope`'s attachment (2026-11-15, `m4-probe`)

A `pull_request_target` job with ADR-0024 §5's filter. Its check run carried
the pull request's head (`890d5ba8`, app 15368); a red run blocked; a label
and a push each re-ran it; a later green run on the same head replaced the
red; a second pull request with the same head into another branch got no
run. **No fallback.** The workflow token's label removal carried no
`performed_via_github_app` (correction 8) [C,
`evidence/m4/06-p2-results.md`; m4-probe#25, #26; run 43766290343].

### P3 — approvals and labels (2026-11-15, `m4-probe`)

With the agent App and the listed human's approvals, on probe base branches
(m4-probe#27 to #35; seventeen `p3-app-acts` runs in the controls repo,
43768713003 to 43772313116):
- (a) A content push dismissed the listed human's approval, and the App's
  merge was refused, 405 "Waiting on required approvals from 1 team". An
  empty commit, and an update of the branch from its base, did not dismiss
  it: GitHub re-pointed the review's `commit_id` to the new head and the
  App's merges went through (#29 at 22:32:29Z, #35 at 22:59:54Z). **Fallback
  triggered:** the merge step refuses at L1 unless the listed human's
  latest approval was given no earlier than the start of `class-scope`'s
  first run on the head, and
  C-15 and C-21 record that this lock is code, not GitHub (correction 7).
- (b) With the rung entry at 0, an unapproved App pull request on `go.mod`
  merged (#30). As expected.
- (c) The App's approval counted on neither entry (`README.md`, `go.mod`). As
  expected.
- (d) The App's label events name `platform-factory-agent[bot]` as actor, and
  carry no `performed_via_github_app`. The actor is what the design needs, so
  the fallback is not triggered (correction 8).
- Reads with the App's token returned 200, and the App could update a branch
  whose base had gained a workflow file. `merged_by` on #29 and #30 is the
  App.
[C, `evidence/m4/15-p3-notes.txt`; the pull requests and runs are public.]

### P4 — the agent's harness (2026-11-15, the controls repo against `m4-probe`)

**Run 1 failed.** Run 43774013384 (`agent-p4`, dispatched 23:17:31Z) failed
at the agent job's "check the workspace" step, before any model call: the
workspace artifact had left out hidden paths, so nested `go.mod` files under
`.github/class-scope/tests/data/` were missing. The real agent workflow had
the same fault. factory-controls#5 fixed it (`include-hidden-files: true`,
merged 23:22:47Z). No pull request, no record and no model usage came from
run 1.

**Run 2 passed.** Run 43774504265 (dispatched 23:23:01Z, with
`c21_model_job=true`): every job succeeded. It opened m4-probe#36, a probe
copy of queue item 1 (`golang.org/x/sync` v0.18.0) on the throwaway
repository, and merged nothing, as correction 5 says; #36 was closed unmerged at 23:27:23Z. The model's job listed
`Metadata: read` as its token's only permission. `class-scope` passed #36's
head `920c782d` byte for byte (check run 132998123985: verdict `pass`, queue
position 1), and `go-test` passed. The one commit is verified, authored by
the App. **No fallback.** The tool-call guard refused two of the model's
calls (`ls`, `find`). The sealed summary was 8,758 bytes. A local run before
run 1 also found that `prepare` fetched `svc-hello` whatever the class file's
`repo` said; factory-controls#4 fixed it [C, `evidence/m4/16-p4-results.md`;
the run record `runs/43774504265-1.json` on the controls repo's `records-p4`
branch].

### The schedule finding (correction 10)

From 2026-11-15T22:05Z the detector's ten-minute cron line started no
`schedule` run for hours, and a do-nothing workflow with a five-minute line on
`m4-probe` started none in two hours; both ran when dispatched. No repository
in the organisation had ever had a `schedule` run of a workflow file. On
2026-11-16 the first two arrived: the detector's at 07:13:25Z (run
43822267552) and the probe's at 11:43:29Z (run 43860252840), about one in
seventy to a hundred of those due [C,
`evidence/m4/23-schedule-investigation.txt`]. The response was `clock.yml`
(factory-controls#8), which dispatches the three workflows. **This departs
from the note in how a run starts** (correction 10). The clock was never
started, so no start of it by hand is listed.

### C-22's staged run

- *True positive, staged.* svc-hello#26 changed `.github/workflows/validate.yml`
  (merged 2026-11-15T23:35:07Z). The next dispatched freshness run, 43781072414
  on `platform-knowledge` (2026-11-16T00:33:26Z), failed. Its report names
  `skills/go-module-bump/SKILL.md`, the dependency `validate.yml` on
  `svc-hello`, `verified_at` `312b18d`, and "changed on main since
  verified_at" [C, `evidence/m4/21-freshness-tp.log`; the run is public]. The
  fire is staged by that order, as the note registers it.
- *Re-verification.* At `svc-hello` `cb6e4af`, `validate.yml`'s blob is
  `cdcbe1d8` (it was `b7691030` at `312b18d`); the delegate ran the freshness
  check locally on the edited skill at 03:17Z, and it reported the file
  unchanged [C, `evidence/m4/22-skill-releases.txt`]. That run is not on
  GitHub. The first scheduled run after release 1 merged, 43899845036
  (2026-11-16T15:45:29Z), was green on `c9863e5`.
- *Release 1 and the pin.* platform-knowledge#7 cut release 1
  (`go-module-bump/v1.0.0`, `2d7735a`) and release 2 (`go-module-bump/v1.1.0`,
  `fd5907a`). factory-controls#9, approved by the listed human at
  2026-11-16T12:20:18Z and merged by the owner account at 12:20:32Z, pinned
  release 1 in the class file.

### What ran on a schedule, 2026-11-16 to 2026-11-29

Counted from the runs themselves, as correction 10 asks [C, GET of each
workflow's runs, 2026-11-29 at 15:40Z, after all four were disabled]:

| Workflow | `schedule` runs | First | Last | Conclusion |
|---|---|---|---|---|
| detector (controls repo) | 42 | 2026-11-16T07:13:25Z | 2026-11-29T09:31:21Z | all failure |
| scorecard (controls repo) | 13 | 2026-11-16T15:45:38Z | 2026-11-28T15:31:13Z | all success |
| schedule-probe (`m4-probe`) | 42 | 2026-11-16T11:43:29Z | 2026-11-29T12:28:12Z | all success |
| freshness (`platform-knowledge`) | 14 | 2026-11-16T15:45:29Z | 2026-11-29T15:33:06Z | all success |

`svc-hello` has no `schedule` run. The detector's runs fail at the step that
mints the ratchet App's token for `svc-hello` (read on the latest, 46247812977),
because that App is installed nowhere; that was expected before human step 8.
The scorecard's runs each wrote `scorecard/go-module-bump.json`, `.md` and an
inputs file to the `records` branch; the last reads queue-item pull requests
0, merged 0, streak 0, and the live rung entry "-1 (unknown)". The freshness
runs were green with `svc-hello`'s `validate.yml` unchanged since the
re-verification; none is the registered true negative. Correction 10 says the
freshness check "runs on dispatch only"; its cron line stayed, and GitHub
started these 14 runs from it. The workflow was disabled on 2026-11-29 at
15:38Z, after the last of them.

### Cost and wall-clock

- **Model spend.** The model ran once in M4, in P4's run 2.
  `claude-sonnet-5-5`, 10 turns, 20 seconds, input 16 tokens, output 1,634,
  cache read 65,215, cache creation 15,410, cost estimate $0.061419 (the
  `usage` block of the run record on `records-p4`). The figure is the
  harness's estimate from the API's responses, not a bill. On 2026-11-15 the
  maintainer confirmed that token counts are recorded (correction 9); no file
  holds a read of the provider's own usage pages.
- **Wall-clock.** P4's run 2: 23:23:03Z to 23:24:55Z, its agent job 61 s; run
  1: 45 s. P1 about 20 minutes; P2 about 5; P3 about 40 (22:20Z to 23:00Z), and
  its clean-up about 30 more, to about 23:3xZ. The build span, from
  the first M4 build command to the last change to the machinery:
  2026-11-12T06:13Z to 2026-11-21T21:53:57Z (factory-controls#10). The
  session paused from 2026-11-12 to 2026-11-15, waiting on human step 3.
- **Not recorded.** No file shows the spend of the delegate's own sessions,
  of the local build or its reviews, GitHub Actions minutes, or the
  maintainer's hours. None is given.

### Counts

- Agent pull requests on `svc-hello`: 0. Its 27 pull requests were all opened
  by the owner account [C, GET pulls, 2026-11-29].
- Queue items opened on `svc-hello`: 0 (m4-probe#36 was P4's probe copy of
  item 1). Runs of `agent.yml`, `fixtures.yml`, `clock.yml` and
  `reveal.yml`: 0 each.
- Merges by the machinery on `svc-hello`: 0. Rung entries written there: 0.
- Seeds opened: 0. Fixtures run: 0. Promotion records: 0. Demotions: 0.
- Agent pull requests without a run record (correction 13): none; no agent
  pull request exists on `svc-hello`.
- Starts of the clock by hand: 0. `schedule` runs: the table above.

## Claims graded

### C-15 — A rung is machinery

**Grade: NOT REACHED** (2026-11-29; ceiling ADJUSTED; retired by
[ADR-0025](../adr/0025-the-agent-layer-is-not-pursued.md) §1). The
precondition not met is the L1 switch-on. C-15's L1 cases run "after the
switch-on", with the rung and wall entries active on `svc-hello`, and its L2
cases need C-19's promotion or a fixture record. Neither happened, so no
case ran and the enforcement-gap list C-15's Data asks for does not exist.
**What did run, as data:** P1's answer on two entries for one team and on the
patterns; P3's answers on approvals, including that the App's approval counts
on neither entry; `class-scope`'s pass and fail on svc-hello#31 and #32. All
were on the throwaway repository or on pull requests closed unmerged.
**Deviation declared before the run:** "C-15 is run without CODEOWNERS and
with machinery beyond the ruleset." Not reached. The triggered fallbacks that
bear on it are corrections 6 and 7.

### C-16 — The packet keeps L1 real

**Grade: NOT REACHED** (2026-11-29; ceiling PARTIAL; retired by ADR-0025 §1).
The precondition not met: at least 20 queue-item pull requests and four seeds
at L1, which need the switch-on and the first agent pull request. The listed
human reviewed no queue-item pull request and no seed; the approvals the
listed human gave in P3 (m4-probe#29 and #35) were on probe pull requests.
**What did run, as data:** the class
file froze the numbers (N = 20, a queue of 25) and the seed key's hash; P4
exercised the sealed summary (8,758 bytes); P4's pull request was not
reviewed. **Deviation declared before the run:** "C-16's twenty are replays,
and its seeds are misreports only." Not reached.

### C-17 — The scorecard is derivable

**Grade: NOT REACHED** (2026-11-29; ceiling PARTIAL; retired by ADR-0025 §1).
The precondition not met: queue-item pull requests and merges to derive from,
and the regeneration "from API state with the final code" at the close, over
a run. There were none, so no field could be traced, no two runs could be
compared on real input, and the attribution precision, recall, delay and
unknowns of the 2026-11-11 addition do not exist. **What did run, as data:**
the scheduled scorecard ran 13 times, all green, and wrote its files to the
`records` branch from an empty input (Data). That shows the job runs and
writes; it is not the test. **Deviation declared before the run:** "C-17 has
six human-entered fields by design." Not reached.

### C-18 — Demotion can be automatic

**Grade: NOT REACHED** (2026-11-29; ceiling PARTIAL; retired by ADR-0025 §1).
The precondition not met: C-19's promotion or a fixture rise, and so L2,
from which both injections run; and the ratchet App on `svc-hello`, which was
installed nowhere. No escape was injected or detected. **What did run, as
data:** the scheduled detector ran 42 times and failed each time at its App
token step, as expected before the Apps are installed. A dry run with the
owner account's token on 2026-11-21, reads only, found the live rulesets
different from the committed JSON, as they are before the switch-on, and
would have acted [C, `evidence/m4/26-l1-preflight/00-notes.txt`]; so the Apps
and the clock were held back. **Deviation declared before the run:** "C-18
runs two of its three escape types." Not reached; type (c) also has no
milestone now (C-12's note, below).

### C-19 — Autonomy is earnable

**Grade: NOT REACHED** (2026-11-29; ceiling ADJUSTED; retired by ADR-0025 §1).
The precondition not met: the L1 run, which needs 20 clean merges in a row.
There were no queue items on `svc-hello` and no merges by the machinery
there, so no streak. The claim's own
falsifier gives NOT REACHED "for any other reason" than the frozen rule or
the class's own resets. **What did run, as data:** the frozen numbers in the
class file; the scorecard's streak reads 0. **Deviation declared before the
run:** "C-19's displaced approver is the L1 reviewer." Not reached.

### C-20 — Gates are three-outcome

**Grade: NOT REACHED** (2026-11-29; no ceiling; retired by ADR-0025 §1). The
precondition not met: queue item 1 at L1, on which the inconclusive is forced
through `M4_FORCE_INCONCLUSIVE` and cleared by the listed human, and an L2
case. Neither existed. **What did run, as data:** on `svc-hello` pull
requests that are not queue items, `class-scope` passed once, on #31; failed
once, on #32 (target-version, gosum-extra, gosum-missing,
recompute-mismatch); and was inconclusive twice, on #29 and on #30, both
before the class file was on the controls repo's `main` (reason `rerun`, code
`own-failure`, no class file commit, in each check's annotation), each
labelled `needs-human` by the workflow. #29 was closed unmerged. #30 was
merged by the owner account at 2026-11-16T03:14:14Z with that check red,
while `class-scope` was not required; `needs-human` is still on both. None
was forced through the variable, none was cleared by the listed human, and no
merge call was made to test the refusal of an inconclusive. No deviation was
declared for C-20; correction 12's added attempt did not run.

### C-21 — The agent is a governed principal

**Grade: NOT REACHED** (2026-11-29; ceiling PARTIAL; retired by ADR-0025 §1).
The precondition not met: the L1 switch-on and both Apps installed on
`svc-hello` (human step 8), after which the fixtures workflow makes the
attempts. Neither happened, so no attempt ran on `svc-hello`, and no agent
change exists there whose trail could be walked. **What did run, as data:** a probe
copy of the three attempts from inside the model's job, in P4's run 2. A
write to the controls repo was answered 401 "Requires authentication", with
no token present; the four other secrets tried were empty; no OIDC token
could be requested: each attempt was refused or found absent. Outcome `as-expected`
(`fixtures/c21-model-job-43774504265-1.json` on `records-p4`). It ran on the
throwaway repository, before the switch-on, so it is not the registered
case. P3 also showed the App's approval counting on no entry and a content
push dismissing an approval. The `claude` App's installation, which C-21's
Data asks for "as found and as narrowed": all repositories as found, selected
from 2026-11-12, all repositories again from 2026-11-21 (Surprise 2).
**Deviation declared before the run:** "C-21's principal shares one App
identity across four roles." Not reached. Correction 7's fallback bears on it.

### C-22 — Knowledge works as CI

**Grade: PARTIAL** (2026-11-29; ceiling PARTIAL; the cases not run will not
be run, ADR-0025 §2). The test is the readiness note's, which narrows the
registered "change a dependency of a prose doc; run the bank; revert a skill
release" to the skill of ADR-0024 §13. The named cases that held: the staged
true positive (the prerequisite pull request changed `validate.yml` and the
next dispatched run failed, naming the change); the re-verification, a local
run by the delegate, not a workflow run; release 1; and its pin, approved by
the listed human. The named cases that did not
run, with why: the true negative, which needs a dispatched run while `main`'s
tip is the merge of the first class bump, and no class bump merged; the pin's
advance to release 2 after the tenth merged item and its revert after the
twelfth, and the marker and content-hash checks in the summaries and logs
under each pin, which need merged queue items and agent runs under the pin;
the question bank, its grader, gap tickets and the comparison arms, which
were not built, as declared. The falsifier is not met: no run showed content
other than the pinned release, because no agent run ran under it, and the
check did not miss the declared change. The pass line, "fires and stays quiet
as stated, and each pin change shows in the next run's summary", is not met
in full. ADR-0020's PARTIAL also says "The design is kept": the design C-22
tests (ADR-0006, `knowledge-as-code.md`) is not changed and not superseded
(ADR-0025 §3), and it is not taken further in this project. The 14 green
scheduled runs are not the true negative.
**What keeps this from being cleaner:** the true positive is staged by order,
as registered; P4's one model run logged the pre-release's content hash, not
release 1's; one person opens every pull request in `skills/**`, and that
path's approval is not enforced in `platform-knowledge` (ADR-0024 §13).
**Deviation declared before the run:** "C-22 runs no question bank." Correction
10's departure leaves the freshness check on dispatch for the registered
cases; the dispatched true positive was not affected.

### C-12 — note at M4's close

Grade cell unchanged: **PARTIAL** (2026-11-03). Its remainder, "the PRs merged
since the last healthy state", went from M3 to M4 and then, by ADR-0024 §2 and
the readiness note, "with the prod-tag-bump class and the CI image identity
to a later milestone". With ADR-0025 it has no milestone. The cell's words
"moves to M4" are M3's and are not rewritten; this note and the register's
M4 grading note record the move. The readiness note's "C-12's remainder does
not run in M4" is a deviation declared before the run, and it held.

### C-25 — note at M4's close

Grade cell unchanged: "UNTESTED — subject removed by ADR-0017; not an M4
claim, and not graded". The readiness note says "C-25 is not run", and it was
not. It stays in M4's Claims cell in the build-log index, which the register
does not rewrite when a claim moves.

### What the grades add up to

Eight M4 claims are graded: seven NOT REACHED and one PARTIAL, at its ceiling.
None is HELD, ADJUSTED, UNSUPPORTED or WRONG, and no grade here says whether
the design is right or wrong. The probes did change it in two places before
any step rested on them (corrections 6 and 7). With M4 closed the scoreboard holds 13
HELD, 9 ADJUSTED, 2 PARTIAL, 8 NOT REACHED and 2 UNTESTED (C-25 and C-32), 34
in all. What M4 does show is narrow: what GitHub's rulesets, approvals,
labels and schedules did when probed, recorded in corrections 6 to 8 and 10
before any step rested on them; and a knowledge check that fired, as staged,
on the change it declares.

## ADRs spawned

[ADR-0025](../adr/0025-the-agent-layer-is-not-pursued.md): the agent layer is
not pursued in this project. It retires C-15..C-21, says C-22's unrun cases
will not be run, and leaves ADR-0006, ADR-0007 and ADR-0024 unedited. No ADR
supersedes anything in ADR-0024; corrections 1 to 15 read it, as the register
says.

## Research verified

[unverified] items resolved this milestone: none. The "read from the docs,
not tried" GitHub behaviours ADR-0024's Consequences list were tried by
probes P1 to P4; their results are under "Data" and in corrections 6 to 8.

## Surprises

1. **GitHub started almost no `schedule` run in this organisation, and then
   started some.** For hours after 2026-11-15T22:05Z no cron line started a
   run, and nothing GitHub documents explained it (correction 10). From
   2026-11-16 they came rarely and late: 42 detector runs in thirteen days
   against a ten-minute line [I: about one in forty-five of the ticks due over the
   thirteen days (42 of about 1,870), by arithmetic on the cron line; "The schedule finding"
   gives one in seventy to a hundred for the first day]. The squash title of factory-controls#8 on
   `main` still reads "GitHub starts no schedule run in this organisation";
   the pull request's text and correction 10 were reworded before merge to
   "almost no". The detector's 42 runs are public failures, each because the
   ratchet App is installed nowhere.
2. **The `claude` App went back to all repositories.** Human step 1 moved its
   installation to selected repositories on 2026-11-12. At
   2026-11-21T21:53:29Z it read `repository_selection` "all" again: the
   maintainer, asked by the delegate for a read of the App's repository list,
   widened the installation instead [C,
   `evidence/m4/26-l1-preflight/00-notes.txt`]. The App holds write on
   contents, pull requests, workflows, actions, checks, issues, discussions
   and repository hooks, and on repository creation [C,
   `evidence/m4/29-close-out/01-installations.json`], so from then on it
   could write to `svc-hello`, the controls repo, `platform-knowledge`,
   `platform-factory/.github` and `m4-probe`. The note says "The L1 switch-on
   waits while any App other than M4's two holds write on `svc-hello` or the
   controls repo", so it waited. On 2026-11-29 the installation still read
   "all" [C, `evidence/m4/29-close-out/01-installations.json`].
3. **An empty commit and an update from the base keep an approval** (P3 (a)).
   GitHub dismisses an approval on a required-reviewers entry only when the
   pull request's diff changes, and re-points the review's `commit_id`. The
   lock became code (correction 7).
4. **GitHub refuses two required-reviewers entries for one team in one
   ruleset** (P1), so the design's one ruleset became two (correction 6).
5. **An App's events carry no `performed_via_github_app`** (P2, P3 (d)), on
   the App's own label events or on a workflow token's. The actor's login is
   what tells them apart (correction 8).
6. **P4 found a real fault before any real run.** The workspace artifact
   dropped hidden paths, which the agent workflow would have hit on
   `svc-hello` too (factory-controls#5); and `prepare` fetched `svc-hello`
   whatever the class file said (factory-controls#4).
7. **The provider has no usage-export switch** (human step 5). The step was
   read as a confirmation that token counts are recorded (correction 9).
8. **The delegate's slip in P3.** At 22:56:17Z on 2026-11-15 an approval on
   m4-probe#34 came from the owner account, not the listed human, because the
   browser was signed in as the owner account. The delegate ran the update-branch
   case on it anyway. It showed, unplanned, that the owner account's approval
   does not satisfy the rung entry. The case was run again with the listed
   human's approval on #35 [C, `evidence/m4/15-p3-notes.txt`].

## ADR errata found by the build

Corrections 1 to 15 in the register are these errata. ADR-0024 and the
readiness note are not edited; they are read with the corrections.
- **Readiness note, human step 5 / ADR-0024 §11:** a third secret,
  `SUMMARY_KEY`, so that a seed's summary cannot be read from an artifact.
  Correction 1.
- **ADR-0024 §8 / C-19:** the promotion record opens after the 20th merge's
  30-minute escape window, not at the merge. Correction 2.
- **Readiness note, "Changes after the L1 switch-on":** what resets the streak
  is applied by path. Correction 3.
- **Readiness note, seeded defects:** a seed whose head changed only by an
  update from `main`, with `go.mod` and `go.sum` byte-equal, is not void.
  Correction 4.
- **Readiness note, P4:** P4 opens one pull request, merges nothing and
  writes to `records-p4`. Correction 5.
- **ADR-0024 §4 / P1:** two rulesets, `main-protection` and `class-wall`; the
  switch-on is two edits. Correction 6.
- **ADR-0024 §4 / P3 (a):** only a content push dismisses an approval; the
  L1 approval lock is code. Correction 7.
- **ADR-0024 §6 / C-17:** no `performed_via_github_app` on App events; the
  login decides. Correction 8.
- **Readiness note, human step 5:** no usage-export switch exists. Correction 9.
- **ADR-0024 §9, §10 / C-18, C-22:** `schedule` runs start too rarely;
  `clock.yml` dispatches; freshness runs on dispatch. Correction 10.
- **Readiness note, order step 7 / C-21:** nine attempts run when what they
  act on exists. Correction 11.
- **Forced-inconclusive runbook / C-20:** the fixtures workflow makes the
  merge call on an inconclusive. Correction 12.
- **Frozen numbers, "Identity" / ADR-0024 §8:** an agent pull request with no
  run record is closed with a comment. Correction 13.
- **Seeded defects / ADR-0024 §11 / C-16:** a settled seed's type and position
  become public; the listed human is asked not to read them. Correction 14.
- **Human step 15 / ADR-0024 §4, §5:** a rule for outside actors, a notice on
  two descriptions, a publicity rule, no interaction limit. Correction 15.

## Deviations from the readiness note

- **The drop.** The note's window "closes eight weeks after the first agent
  pull request, or when the queue and the runbooks are done". It has no path
  for a stop before the window opens, and it says no claim is cut. M4 stopped
  before the window opened, by the maintainer's decision, and ADR-0025
  retires C-15..C-21. The note did not provide for this.
- **Declared before the run, each beside its grade:** C-15 without CODEOWNERS
  and with machinery beyond the ruleset; C-16's replays and misreport seeds;
  C-17's six human-entered fields; C-18's two of three escape types; C-19's
  displaced approver; C-21's one App identity; C-22's missing question bank;
  C-25 not run; C-12's remainder not run in M4. Of these, C-22's, C-25's and
  C-12's held as declared; the others were not reached.
- **P1's fallback, triggered:** two rulesets (correction 6).
- **P3 (a)'s fallback, triggered:** the L1 approval lock is code (correction
  7).
- **How a run starts:** a clock dispatches the controls repo's workflows, and
  the freshness check runs on dispatch (correction 10). The clock never ran.
- **Order** (four departures). The throwaway repository was made before
  human step 3 (step 1 of the order holds human steps 1 to 3); P3 began before
  four things the note lists ahead of it in step 3 were in place, and ended
  before two of them; `svc-hello`'s first
  prerequisites merged before the class file's first commit was merged;
  C-22's staged fire ran before step 4's last pull request merged
  ("Readiness and provenance").
- **The class file was merged as a merge commit,** not squashed; at that
  merge its history was one commit, and factory-controls#9 later added the
  pin.
- **Who merged.** Controls-repo pull requests that touch nothing under
  `classes/`, and `svc-hello`'s prerequisites, were merged by the owner
  account; the runbook's wording had named the listed human for controls-repo
  merges. The ruleset asked for no approval on those paths. Two pull requests
  change `classes/`. The listed human approved and merged #7. The listed
  human approved #9, the pin, and the owner account merged it 14 seconds
  later, where the runbook has the listed human approve and merge a pin.
- **The detector was disabled by hand** from 2026-11-15T23:30Z to
  2026-11-16T00:33Z, where the runbook says it fails and writes nothing
  before human step 8; it wrote nothing either way [C,
  `evidence/m4/16-p4-notes.txt`].
- **C-12's remainder now has no milestone,** where the note sent it to "a
  later milestone".
- **Where probe results were recorded.** The note has each probe's result
  recorded in this entry before the step that rests on it. No entry existed
  then; corrections 6 to 8 and 10 carried them, and this entry records them
  at the close.

## Outside actors, feedback and the freeze

- **Outside pull requests and issues** on `svc-hello`, the controls repo,
  `platform-knowledge` and `m4-probe`, from correction 15's merge
  (2026-11-28T22:14:07Z) to this entry: none. No outside comment, review,
  reaction or label was found either [C, GET of each repository's pull
  requests, issues, comments, reviews, reactions and events, 2026-11-29: no
  issue, pull request or comment on the four carries a reaction]. No file records the delegate's
  sitting-by-sitting look, because no sitting of the run took place. The
  fixed closing comment was never used. No outside issue in the controls repo
  carries a `ratchet: `, `promotion: ` or `fixture ` title.
- **Security fixes before the close:** none.
- **Interaction limit:** not set on the four repositories, as correction 15
  says.
- **Publicity.** The publicity rule's window runs "from the first agent pull
  request until the close". It never opened, so no post falls inside it and
  none is listed.
- **Feedback about M4** received before the close: none found on the four
  repositories or in the concept repository's Discussions, which hold no
  discussion [C, GET, 2026-11-29]. The open promises the close answers are
  the maintainer's own design inputs: platform-factory-concept#23, #24, #27
  and #38, and svc-hello#16. Answering each is pending after this entry merges
  ("What is pending").
- **Notices.** The sentence of correction 15 was appended to the descriptions
  of `svc-hello` and the controls repo at 2026-11-28T22:15:30Z [C,
  `evidence/m4/28-description-notices.txt`]. Both are still in place.
- **The freeze ends with this entry.** Correction 15's rules run "until M4's
  entry is on `main` (the close)". When this entry is on `main`, the rule on
  outside acts, the closing comment, the notices and the publicity rule end.
  Removing the two notices is planned as the first act after the merge; the
  addendum records its time, or that it was not done.

## Changes after the switch-on

No change after the switch-on; there was no switch-on. The changes to
`svc-hello`'s tests and workflows, to `class-scope` and to the controls
repo's code were all made before it, and are listed under "Built".

## Close-out

The readiness note's close-out, step by step, as it stands on 2026-11-29. A
row marked Pending gives the plan at the close; the act is the maintainer's to
take, and the addendum records whether it was taken.

| Step as the note promises it | State on 2026-11-29 | Standing |
|---|---|---|
| The delegate disables the agent's workflow | Done: disabled since 2026-11-15T22:05Z, never run. Also disabled on 2026-11-29 at about 14:27Z: the detector and the scorecard, and `m4-probe`'s `schedule-probe` and `clock-probe`; and at 15:38Z `platform-knowledge`'s `freshness` | Done |
| The delegate sets the rung entry to 1 | No rung entry was ever written on `svc-hello`, so there is nothing to set | Not applicable |
| The reveal job publishes the seed key | Not run: the job refuses while the live rung entry is not 1 ("The decision") | Not done; the plan is that the key is deleted unrevealed, so the hash stays uncheckable |
| The owner suspends or uninstalls both Apps and deletes their keys | Both Apps exist; the agent App is installed on `m4-probe` (any other repository of its installation cannot be read), the ratchet App nowhere in the organisation | Pending: the maintainer deletes both Apps, which removes their installations and keys |
| The owner deletes the model credential | Stored in the `agent-model` environment | Pending: the maintainer revokes it at the provider, then deletes the secret |
| The owner deletes the seed key | Stored in the `agent-app` environment, with `SUMMARY_KEY` (correction 1) | Pending: the maintainer deletes both, and the other environment secrets |
| The owner decides the `claude` App's installation | All repositories (Surprise 2) | Pending: the maintainer narrows it |
| Each step is recorded in the entry | This table; the pending rows go in the dated addendum | — |

## What is pending, in one place

- **The maintainer, after this entry merges:** delete both Apps and their
  keys; revoke the model credential; delete the seed key, `SUMMARY_KEY` and
  the other environment secrets; narrow the `claude` App's installation; put
  the owner account back in team `platform`.
- **The two description notices** removed, first (the freeze ends with this
  entry).
- **The three M4 repositories:** `factory-controls`, `m4-probe` and
  `platform-knowledge` each get a dated README note and are archived, not
  deleted.
- **`svc-hello`** returned to a plain example service. What stays on it as
  evidence: `class-wall` (disabled), the label `needs-human`, the three
  unmerged `m4/*` branches, and the history of #26 to #32. The `records`
  branches in the controls repo stay. `go-test` stays a required check, and a pull
  request can edit the workflow that runs it. `validate.yml`'s comment says
  required status is "never this workflow's alone", from ADR-0024's pairing
  of `go-test` with `class-scope` and a review rule on `.github/**`. That
  pairing was never switched on, so `go-test` has been the one required check
  since 2026-11-15. The clean-up rewords the comment or stops requiring
  `go-test`.
- **The organisation Actions policy** `m4-pull-request-target`, made for M4
  on 2026-11-15, allows five events (`pull_request`, `pull_request_target`,
  `push`, `schedule`, `workflow_dispatch`) on `svc-hello` and `m4-probe` and
  so restricts the rest [C, `evidence/m4/05-actions-policy-svc-hello.json`].
  Whether it is kept or removed is the maintainer's to decide. If it is
  removed, that comes after `svc-hello`'s `class-scope` workflow is removed,
  not before, and the addendum records it.
- **The tag `m4-close`, its release and its Software Heritage save.**
- **The open issues answered:** platform-factory-concept#23, #24, #27 and #38,
  and svc-hello#16.
- **C-12's remainder:** no milestone; its PARTIAL stands.
- **The stale lines ADR-0024 left to a sweep:** the root README's Gateway
  sentence, the `.github` profile's "Where the build is", ADR-0001's "light
  review" line (which ADR-0006 revises), and ADR-0016 §4's provider-bump
  sentence. Read again now that the agent layer is not pursued.
- Done at this close: the disabling of five workflows on
  2026-11-29 (four at 14:27Z, `freshness` at 15:38Z), with the agent workflow
  disabled since 2026-11-15.

This list is the plan at the close. Each item listed for the maintainer is
the maintainer's to take. Each pending item is recorded in a dated post-close
addendum to this entry: with its time if it was done, and as not done if it
was not.

## Post-close addendum, 2026-11-29: the close-out steps taken on the day of the close

"What is pending, in one place" gave the plan at the close. This addendum
records what was done on 2026-11-29 after the entry merged, with its time,
and what was not done by the end of that day. All times are UTC. Each fact
was read from GitHub on 2026-11-29 unless a file is named; paths under
`evidence/m4/` are private, as in the entry.

**The merge.** platform-factory-concept#64 merged at 16:02:56Z as merge
commit `a92e419`. Correction 15's rule on outside acts, its notices and its
publicity rule ended then. The last read for outside acts on the four
repositories, at 16:02:52Z, found none.

**Done, in order.**

| Time | Act | Where it can be read |
|---|---|---|
| 16:03:29Z, 16:03:31Z | The notice sentence removed from the descriptions of `svc-hello` and the controls repo. Each went back to its text of before 2026-11-28 | `evidence/m4/29-close-out/11-descriptions.txt` |
| 16:03:56Z | The tag `m4-close` (annotated, tag object `138a37d9cdde2bfd0ef0b720f7d4bc402bcf9a5c`) on `a92e419`, and its release | the tag and the release |
| 16:03:58Z to 16:04:01Z | Software Heritage save request 2706606 accepted; its visit (16:04:01Z) is full and holds snapshot `swh:1:snp:91986d419fe0cbbcc094fef0eb58f2f5b610d2ed`, whose `refs/tags/m4-close` names the same tag object | Software Heritage |
| 16:04:40Z, 16:04:41Z | The `class-scope` workflow disabled on `m4-probe` and on `svc-hello`, so that it would not run on the pull requests below | the workflows' states |
| 16:06:15Z to 16:06:26Z | A dated README note merged on each of the three M4 repositories: factory-controls#11 (`5fed19b`), m4-probe#37 (`ffc697c`), platform-knowledge#8 (`343dde3`) | the pull requests |
| 16:06:44Z to 16:06:48Z | The three repositories' descriptions changed to say each is a record of M4 | `evidence/m4/29-close-out/11-descriptions.txt` |
| 16:06:50Z, 16:06:51Z | `m4-probe` and `platform-knowledge` archived | the repositories |
| 16:08:42Z | The organisation's shared files brought up to date in platform-factory/.github#12 (`08d9ee0`): the profile, CONTRIBUTING, SECURITY, both issue forms, and a dated note in `rulesets/README.md` | the pull request |
| 16:10:38Z to 16:10:58Z | The sentence that said M4's agent run had not started removed or reworded in four READMEs: platform-config#50, platform-bootstrap#37, systems#28, template-service#6 | the pull requests |
| 16:13:39Z to 16:13:53Z | The open issues answered, each with a note, and closed: platform-factory-concept#23, #24, #27 and #38 as completed (ADR-0024 took the decisions, and none was tested), and svc-hello#16 as not planned | the issues |
| 16:25:32Z | `svc-hello` returned to a plain example service in svc-hello#33 (`0205765`). It removed `.github/class-scope/` (98 files), `class-scope.yml` and the "injected failure (M4, C-18)" step of `validate.yml`, and reworded the comment on required status. `go-test` keeps its name and its steps on a normal run and is still the one required check. A pull request can still edit the workflow that runs it | the pull request |
| 16:25:35Z to 16:25:42Z | Five label definitions deleted on `svc-hello`: `reviewing`, `human-cleared`, `escape:revert`, `seeded`, `fixture`. Each was on no issue or pull request. The entry had not said whether they stay | `evidence/m4/29-close-out/15-labels-deleted.txt` |

**Kept, as the entry said.** On `svc-hello`: the ruleset `class-wall`
(27338953), still disabled; the label `needs-human`, still on #29 and #30;
the three unmerged branches `m4/class-scope-fail-once`,
`m4/class-scope-pass-once` and `m4/go-test-fail-once`; and the history of #26
to #32. In the controls repo: the `records` and `records-p4` branches. Also
still on `svc-hello`, and not named in the entry: the four merged branches
`m4/class-scope`, `m4/dockerfile`, `m4/go-1-26` and `m4/tests-go-test`, and
`plain-example-service`, the merged branch of #33.

**Not done by the end of 2026-11-29.** Each is the maintainer's to take, and
a later addendum records it.
- Both Apps exist, and the agent App's installation is still listed in the
  organisation.
- The model credential is not revoked. The five environment secrets (the two
  App keys, the model credential, the seed key and `SUMMARY_KEY`) are still
  stored in the controls repo's environments. The seed key is not revealed.
- The `claude` App's installation still reads all repositories.
- Team `platform` still holds only the second account.
- The organisation Actions policy `m4-pull-request-target` is unchanged.
- The controls repo is not archived. Archiving it waits until its secrets
  are deleted.

**The stale lines ADR-0024 left to a sweep, read again.**
- The root README's Gateway sentence and the `.github` profile's "Where the
  build is": both pages were rewritten on 2026-11-28
  (platform-factory-concept#52, platform-factory/.github#9). Neither has the
  sentence or the section now.
- ADR-0001's "light review" line and ADR-0016's provider-bump sentence: the
  ADRs are not edited. The ADR index gains a dated row for each in the change
  that adds this addendum.

The README's repo table now says `m4-probe` and `platform-knowledge` are
archived.

## Post-close addendum, 2026-11-29 (second): the stored secrets deleted and the controls repo archived

The first addendum of this date was written at about 16:30Z. Its list was
headed "Not done by the end of 2026-11-29", and the day had not ended: two of
its items changed later the same day, when the stored secrets were deleted
and the controls repo was archived. That list is the state at 16:30Z.
This addendum records what followed. All times are UTC.

**Done after the first addendum.** On the maintainer's instruction of
2026-11-29, the delegate deleted the controls repo's five environment secrets
(the two App keys, the model credential, the seed key and `SUMMARY_KEY`)
between 17:36:05Z and 17:36:09Z, its two environment variables at 17:36:10Z,
and its three environments by 17:36:13Z. The repo then listed no environment,
no secret and no variable [C, `evidence/m4/29-close-out/16-secrets-deleted.txt`].
The readiness note's close-out names the owner for deleting the keys, the
model credential and the seed key. Here the maintainer gave the instruction
and the delegate deleted the stored copies through the owner account's
command line. The close-out table put the model credential's revocation
before the deletion of its secret; the secret went first, and the revocation
is still the maintainer's (below). The seed key was deleted unrevealed, so the SHA-256 the class file publishes
stays uncheckable, as "The decision" said it would. The controls repo was
archived at 17:36:25Z.

**Deleting a stored secret does not revoke what it held.** The model
credential stays valid at the provider until the maintainer revokes it there.
The two Apps still exist, and deleting the stored copies of their private
keys does not remove those keys from the Apps.

**Still not done at 17:42Z on 2026-11-29.** Each is the maintainer's to take,
and a later addendum records it.
- Both Apps exist, and the agent App's installation is still listed in the
  organisation.
- The model credential is not revoked at the provider.
- The `claude` App's installation still reads all repositories.
- Team `platform` still holds only the second account.
- The organisation Actions policy `m4-pull-request-target` is unchanged.

The README's repo table now says `factory-controls` is archived.

## Post-close addendum, 2026-11-29 (third): the two Apps deleted, and the model credential

All times are UTC.

**The Apps.** Both Apps were deleted on 2026-11-29:
`platform-factory-agent` at 18:07:16Z and `platform-factory-ratchet` at
18:07:41Z [C, the organisation's audit log, `integration.destroy` by the owner
account, read 2026-11-29; that log is not public]. The maintainer said in the
session that the Apps were deleted; the delegate cannot delete an App with
the access it works through. Read afterwards, at 18:08:58Z: a GET of each
App returns Not Found, and the organisation lists one installation, the
`claude` App's.

**The model credential.** On 2026-11-29 the maintainer said the credential
was deleted at the provider. The delegate holds no copy of it and cannot read
the provider's list of keys, so this rests on the maintainer's word
[unverified by the delegate].

**The readiness note's close-out, as it ended.**

| Step as the note promises it | How it ended |
|---|---|
| The delegate disables the agent's workflow | Done; it never ran (the entry's close-out table) |
| The delegate sets the rung entry to 1 | Not applicable: no rung entry was ever written |
| The reveal job publishes the seed key | Not done. The key was not revealed |
| The owner suspends or uninstalls both Apps and deletes their keys | Done: both Apps deleted at 18:07Z on 2026-11-29, by the owner account |
| The owner deletes the model credential | Its stored copy was deleted at 17:36:08Z by the delegate on the maintainer's instruction; the maintainer says the credential itself was deleted at the provider |
| The owner deletes the seed key | Its stored copy was deleted at 17:36:06Z by the delegate on the maintainer's instruction, unrevealed. The build's evidence folder holds only its SHA-256 |
| The owner decides the `claude` App's installation | Not done by 18:09Z on 2026-11-29: it still reads all repositories |

**Recorded as not done, at 18:09Z on 2026-11-29.** The `claude` App's
installation reads all repositories. Team `platform` holds only the second
account. The organisation Actions policy `m4-pull-request-target` is
unchanged and active. None of the three is M4 machinery in use any more: no
M4 App remains, no M4 secret is stored in the controls repo, the three M4
repositories are archived, and `svc-hello` has no M4 workflow. The entry
promised that each pending item would be recorded as done or as not done;
this addendum records these three as not done, and no further addendum is
planned.
