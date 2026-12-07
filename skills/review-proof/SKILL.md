---
name: review-proof
description: >
  Diff review that proves its findings. Review a PR (or the current branch
  diff), prove each correctness finding with a real failing test or runnable
  reproduction in a throwaway worktree, drop any finding that will not
  reproduce, fix every proven finding with a regression test and push, then
  close with a structure pass (grain: duplication, layer boundaries, reach-in,
  second conventions) and a cuts pass (over-engineering: what to delete).
  `--structure` runs the grain pass alone; `--cuts` runs the over-engineering
  pass alone (`--cuts repo-wide` audits the whole tree). Use when reviewing a
  PR or working diff and you want findings you can trust, and for "review for
  spaghetti", "is this consistent with our patterns", "structural review",
  "review for over-engineering", "what can we delete", "find bloat", "audit
  the codebase". Triggers: "/review-proof", "review and prove", "test-proof the
  findings", "proven review", "review the PR with tests", "grain review".
license: MIT
---

# review-proof

A reviewer that does not trust itself. It reviews, then makes every
correctness finding earn its place by reproducing as a real failing test or
runnable repro. Anything that will not reproduce is dropped as a false
positive. It closes with two report-only quality passes: **structure** (does
the diff go with the grain of what already exists?) and **cuts** (what should
be deleted?). Each pass is its own section of one report.

High precision over recall, by design. A finding without executable evidence
does not ship.

Detail lives next to this file:

- `LENSES.md`: the correctness lenses of Phase 1, including the enumeration
  lenses and the mandatory addenda.
- `STRUCTURE-AND-CUTS.md`: Phases 3 and 4, with tags, formats and examples.

## Project profile

Read `.claude/pr-review.md` first (written by `pr-review-setup`). This skill
uses:

| Section | For | Default when absent |
|---|---|---|
| Repo | base branch, GitHub repo for permalinks, instruction files to read | the repo's default branch; `gh repo view` |
| Checks | lint, format, typecheck and scoped test commands; what CI runs | infer from CI workflows and package scripts |
| Checks → Local tests | whether proofs execute locally (Phase 2) | `run` |
| Architecture | layer rules, conventions docs, exemplars, legacy areas, security rules (Phases 1 and 3) | infer from `AGENTS.md`/`CLAUDE.md`/`CONTRIBUTING.md` and the code |
| Contracts | the contract and parallel-surface lenses | routes, response fields, enum values, events, each traced by grep |
| Risk | which findings and fixes need a human (Phase 5) | no path is risky |
| PR workflow | commit style, labels, review bots, process gates (Phase 6) | match the last 20 commits on the base; no labels |
| Skill notes → review-proof | extra lenses, overrides | none |

The `### review-proof` notes are read after the defaults here, and a rule
there wins. Typical content: an extra lens ("check every new endpoint against
the permission matrix in `<doc>`"), a locale list for i18n parity, a CI job
that runs this skill and must not push.

No profile: say so in one line, recommend `pr-review-setup`, infer what you
can from `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, the README, CI workflows
and package scripts, and carry on. Never block on a missing profile.

## Arguments and flags

- `review-proof`: auto-detect the target (Phase 0) and run all phases.
- `review-proof <PR#>`: review that PR.
- `--comment`: post the final report to the PR as a comment (PR targets
  only). Without it the report stays in chat.
- `--diff`: force local-branch-diff mode even if an open PR exists.
- `--report-only`: skip Phase 6. Report the proven findings, fix nothing.
- `--structure`: run only Phase 0 and the structure pass (Phase 3).
- `--cuts [repo-wide]`: run only Phase 0 and the cuts pass (Phase 4). With
  `repo-wide` (or `audit`) the target is the whole tree, ranked
  biggest-cut-first.

Make a todo list first.

## The phase numbers are a launch order, not a barrier order

Phases are numbered so flags and cross-references can cite them. They are not
a sequence of barriers, and three of them overlap on purpose:

- A finding's **proof (Phase 2) starts the moment it is flagged**, not when
  every Phase 1 lens has reported. Each proof runs in its own throwaway
  worktree, so there is no shared tree to protect.
- **Phases 3 and 4 read the diff, not the findings.** Neither depends on a
  correctness result and neither applies anything, so both launch at Phase 0
  next to the correctness lenses.
- **Phase 5 is the only real barrier.** It needs the complete proven set, and
  Phase 3 must have overruled Phase 4 where they disagree (*consistency beats
  cuts*). Phase 6 runs between the final proven set and the posted report, so
  the report can name each fix commit.

Collecting every finding and then proving them all puts the slowest lens in
front of the most expensive step. Nothing requires it.

## Phase 0: resolve the target

1. A `<PR#>` argument: the target is that PR.
2. Else `gh pr view --json number,state,isDraft,url,headRefName` for the
   current branch. An **open** PR (and no `--diff`): the target is that PR;
   get the diff with `gh pr diff <n>`.
3. Else the target is the **local branch diff** against the profile's base
   branch, plus uncommitted work: `git diff $(git merge-base HEAD <base>)...HEAD`,
   `git diff`, `git diff --cached`.
4. `--cuts repo-wide` targets the whole tree; skip diff resolution.

Eligibility (PR targets): with a fast, cheap model, skip the review if the PR
is closed, a draft nobody asked you to review, trivially automated, or already
carries your review comment. Re-check right before posting.

Read the instruction files the profile's Repo section names. Record the
changed-file list. **The diff is the review scope**: findings must sit on
lines this change touched (repo-wide cuts excepted).

If the diff touches a path in the profile's Risk table, note the row now; it
goes at the top of the report.

## Phase 1: correctness review

*Skipped under `--structure` and `--cuts`.*

**First, the intended contract.** With a fast model, extract from the linked
issue (`Closes #N`) and the PR body what must be observably true when this
change works: the acceptance criteria, the outcome a downstream consumer
should see, stated independently of how the diff implements it. Phase 2
proves against this. Without it the review can only check the code against
itself and will bless code that does the wrong thing consistently.

**Then three parallel lens agents** (a mid-tier model is enough), each
returning issues with the reason each was flagged:

- **a. Bug scan**: the diff only, real bugs only, no nitpicks.
- **b. Context lens**: the history and comments around the modified lines.
- **c. Integration contract**: for every new call into a collaborator the
  diff does not define, open the callee. Is it the collaborator the real
  wiring selects on this path? Does it behave as the new code assumes?

Plus the lenses that run without an agent or with one each, all in
`LENSES.md`: the **shared-state** and **async-boundary** addenda (mandatory
when their trigger appears), the **enumeration lenses** (i18n parity,
backend-to-frontend contract, parallel surfaces from the profile's Contracts,
security rules from the profile's Architecture), the **private-helper sweep**
(mandatory), and the **scope note** against the linked issue. Add any lens
the profile's `### review-proof` notes name.

**Coarse pre-filter.** As each lens returns, a fast model scores each of its
issues 0 to 100 (0 false positive, 50 real but minor, 75 likely real in
practice, 100 certain). Drop scores below 50. Keep borderline items: the proof
step is the real filter. Score per lens, as each returns, not once across all.

**False positives, never passed to Phase 2:** pre-existing issues; things that
are not bugs; senior-engineer nitpicks; anything a linter, type checker or
compiler catches that the profile's Checks say CI runs; generic "needs more
tests / docs / security" not required by the repo's instruction files; issues
silenced on purpose in code; intentional behaviour changes tied to the PR's
purpose; findings on lines the PR did not modify.

Structural, style, placement and duplication findings are not correctness
bugs. Do not test-proof them; route them to Phase 3.

### Dispatch each proof as the finding lands

As each lens returns, pre-filter its output and hand every survivor straight
to a Phase 2 agent. Do not wait for the other lenses.

- **No shared state.** Proof agents run in isolated worktrees and never write
  to the user's tree, so a proof landing while a lens still reads disturbs
  nothing.
- **Enumeration lenses never enter Phase 2.** Their findings are proven by
  listing the missing consumer, locale file or counterpart line, and join the
  proven set directly. Never send one to a worktree agent looking for a
  failing test.
- **Keep a ledger keyed by root cause, not symptom**, and check it before
  dispatching. Lenses a, b and c overlap; two reaching one bug is routine. A
  second sighting becomes extra evidence on the proof already in flight,
  never a second worktree. A proof may boot a real subsystem, so a duplicated
  proof is the most expensive waste available in the run.

**When a later lens reframes an in-flight finding, forward the reframing; do
not restart the proof.** The framing decides the proof strategy. Lens a
reporting a wrong output invites a mock-based test; lens c naming the same bug
as a wrong collaborator means the proof must exercise the real callee or it
proves nothing. Send the reframing to the running agent so it can switch. A
slower proof that changed approach beats a fast green one that mocked the
thing in question.

Proofs overlapping running lenses raise the peak agent count. Lenses are
read-only and cheap; proof agents are not. If several proofs each need a real
subsystem, serialise those, never the whole phase.

## Phase 2: prove the findings (the core)

For each surviving correctness finding, spawn an agent in an **isolated git
worktree** (the Agent tool's `isolation: "worktree"`, or a `git worktree add`
under the profile's worktree root). Run them concurrently. Each agent's job:
**make the bug reproduce, or drop it.**

Pick the proof by the finding's kind:

- **Crash or wrong output:** a test that throws or asserts the wrong value on
  current code. Red proves it.
- **Spec or contract divergence** (runs without error but does the wrong
  thing: wrong collaborator, missing side effect, a result the real consumer
  never sees): prove it **from the consumer's vantage**. Write the test that
  encodes the Phase 1 intended contract by exercising the real downstream
  collaborator, or a stand-in that faithfully reproduces its documented side
  effects (deletes unregistered files, expires, overwrites, dedupes). Do not
  assert "the code called `upload`"; build the backend the consumer actually
  reads through, run its real sync, and assert the file is gone.

> **Tautological proofs do not count.** A test that mocks the collaborator
> whose behaviour is in question, then asserts it was called, restates the
> implementation. It passes on buggy code and proves nothing. When the finding
> is about wiring or integration, prefer a repro that boots the real
> subsystem (a local object store, a local queue, a local server). If neither a
> real-subsystem repro nor a side-effect-faithful stand-in is achievable, the
> finding is not provable: drop it, and list it among the dropped with the
> integration risk named so it is not silently lost.

1. Build the smallest test or script that shows the bug, mirroring the nearest
   existing test of its kind (location, fixtures, markers).
2. **Run it, per the profile's Local tests setting:**
   - `run` (default): run it with the profile's Scoped tests command. It must
     **fail in a way that shows the bug** on current code.
   - `ci-only`: do not execute tests locally. Argue "fails before" from the
     code instead: name the input, trace it line by line (`file:line` each
     hop) to the wrong value, and state the assertion that would fail and with
     what. A trace with a gap or a "probably" is not a proof: drop the
     finding. The test is pushed with its fix in Phase 6 for CI to run, and
     the report marks the proof **argued, CI-run** (or **argued, not run**
     under `--report-only`).
   - **UI-only behaviour** that no unit test can reach: a runnable repro
     through the `e2e` skill, if the profile has an App section. If even that
     is not practical, the finding is not provable here: drop it.
3. Verdict:
   - **proven**: the test or repro reproduces the bug (or, under `ci-only`,
     the trace is complete). Capture the full test source (the worktree is
     discarded), the command, and the failing output or the trace.
   - **dropped**: after a genuine attempt it does not reproduce (a guard
     upstream, an unreachable path, correct behaviour, a claim too vague to
     pin down). One-line reason.
4. Return strictly:
   `{ finding, file, line, status: proven|dropped, proof: executed|argued,
   test_path, test_source, command, output, note }`.

Proof agents never commit, push or leave files in the user's tree. The proof
is the captured `test_source` and `output` in the return.

The correctness result is complete only when **every dispatched proof has
returned and every Phase 1 lens has reported**. An empty proof queue is not
evidence that Phase 1 is done. The proven set is the result; list the dropped
ones compactly so the reader sees what was considered.

## Phase 3: structure (the grain pass)

*The only phase under `--structure`.* Launch it at Phase 0. One question:
does this code go with the grain of what already exists, or does it invent a
second way to do something already done? Every finding names the existing
exemplar it should have followed; a finding without one is an opinion and is
not emitted. Tags, altitude check, and the rule that in-code justification
does not exempt structure: `STRUCTURE-AND-CUTS.md`.

The core rule, if the optional grain skill
(https://github.com/LivinTribunal/grain-skill) is not installed: mirror the
nearest existing example of the same kind of thing, and make the smallest
change that fully solves the problem.

## Phase 4: cuts (the over-engineering pass)

*The only phase under `--cuts`.* Launch it at Phase 0. Report-only: one line
per finding, what to cut and what replaces it, ending with a net line count.
Tags, repo-wide audit mode and scope limits: `STRUCTURE-AND-CUTS.md`.

**Consistency beats cuts.** Before reporting, Phase 3 overrules any cut that
would break an established local convention.

## Phase 5: report

**Write plainly.** If `../pr-check/WRITING.md` exists, follow it. Otherwise:
no preamble, no restating the question, concrete `file:line` for every claim,
no hype or intensifiers, short sentences, no emoji. A finding keeps its test
id, command and `file:line` verbatim; edit the sentence around the evidence,
never the evidence.

Under `--structure` or `--cuts`, emit only that pass's section.

```
### review-proof: <PR #N | branch <name>>

<Risk: <profile Risk row> needs <what>, if the diff hits one>

**Proven correctness findings (N)**, each reproduced by a test or repro:

1. <description> (<file>:L<line>)
   Proof: `<command>` -> <one-line failing result>   [executed | argued, CI-run]
   Fixed in `<short sha>` (or: not fixed, <reason>)
   <test source in a collapsed block, or a permalink to the test>

**Dropped during proof (M)**, considered and not reproduced:
- <description>: <one-line reason>

**Scope vs #<issue>**: <out of scope / under scope / deliberate deviation, or "matches the issue">

**Structure (grain pass)**:
<findings in tag format, or the clean verdict>

**Cuts (over-engineering pass)**:
<findings in tag format and the net line, or "Lean already. Ship.">
```

Zero proven findings and both passes clean: say so plainly. `No reproducible
correctness issues; structure goes with the grain; lean already.`

Under `ci-only`, add one line under the proven findings: which proofs were
argued rather than executed, and that CI on `<sha>` is what runs them.

### Posting (`--comment`)

PR targets only, after re-running the Phase 0 eligibility check. Post with
`gh pr comment <n> --body-file <file>`. Link every cited line with a
full-SHA permalink, `https://github.com/<owner>/<repo>/blob/<full-sha>/<path>#L<a>-L<b>`,
with at least one line of context each side. Resolve the SHA with `git` or
`gh` first; never put a `$(...)` command into the comment text.

## Phase 6: fix the proven findings

*Skipped under `--report-only`, `--structure` and `--cuts`, and when running
inside CI (`GITHUB_ACTIONS=true`) unless the profile's `### review-proof`
notes say the CI job may push.*

Every proven correctness finding gets fixed. Dropped findings, the scope note,
and the structure and cuts passes stay in the report and are not applied.

1. **Get the branch.** `git status --porcelain` must be empty in the tree you
   fix in; if it is not, stop and report the proven set unfixed. Never stash,
   reset or discard someone's work. For a PR, use a worktree on the PR branch
   under the profile's worktree root (`gh pr checkout <n>` inside it), set up
   as the profile's Worktree setup says. For a local diff, stay on the current
   branch. A fork PR that does not allow maintainer pushes cannot take a push:
   report it as not fixed.
2. **One finding, one commit.** Turn the captured `test_source` into a
   permanent regression test next to the nearest existing test of its kind,
   then make the smallest change that turns it green. Stay inside the lines
   and files the diff already touches. On someone else's PR, never redesign
   their approach to make a fix fit; a fix that cannot stay that small is
   reported as not fixed, with the reason.
3. **Check it.** With `Local tests: run`, run the regression test once and see
   it pass. Always run the profile's Lint and Format commands on the touched
   files, and Typecheck if the profile says CI does not run it. CI runs the
   rest.
4. **Commit and push.** Commit messages follow the profile's PR workflow
   (default: match the last 20 commits on the base). The test goes in the same
   commit as its fix. Plain `git push`, never force. If one of the profile's
   review bots is mid-run on the branch (its in-progress label or status is
   set), wait for it to finish, `git pull`, then push: it may push to the
   same branch. For a local diff, commit, and push only when the branch
   already tracks a remote.

Who implements the fix is your call: yourself, or the subagents you normally
use. If the optional architect skill
(https://github.com/LivinTribunal/architect-skill) is installed and the
session uses it, route the fixes through it.

Then wait for CI on the new head. If the optional `babysit-pr` skill
(https://github.com/LivinTribunal/babysit-pr-skill) is installed, use it.
Otherwise: one bounded foreground wait (`gh pr checks <n> --watch`), fix
failures the change caused, rerun an unrelated flake once and name the flaky
test. The profile's process-gate checks are not code and are never "fixed" by
a commit. Under `ci-only`, a pushed proving test that CI reports green on the
fixed head is expected; one CI reports red is a failed fix, not a flake.

Report whether the PR is ready for the profile's ready label. Never approve or
merge.

## Boundaries

- **Correctness, proof, structure, cuts** is the report order, not the run
  order.
- Correctness findings reproduce or they are dropped. Structure and cuts are
  report-only and never auto-applied.
- Never spawn a second proof for a root cause already in flight, and never
  restart a proof to reframe it; forward the reframing.
- Proofs write and run tests only inside a throwaway worktree. Only Phase 6
  changes the branch, and only with a fix and its regression test per proven
  finding.
- Do not run the full suite or a build as part of the review; CI owns those.
- Never touch `git stash`, another checkout, or a worktree you did not create.
