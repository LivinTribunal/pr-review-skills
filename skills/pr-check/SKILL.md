---
name: pr-check
description: >
  Take a pull request from "someone opened it" to "I would approve this",
  unattended. Works in its own git worktree of the PR branch, reviews the whole
  diff in depth (correctness, contracts, parity, grain, security, tests, cuts),
  proves every finding with a failing test, fixes all of them, pushes, drives
  the changed behaviour in a real browser when the project can run its app,
  posts the evidence to the PR as a comment, and sees CI green on the final
  head. Stops only for decisions a human has to make. Use when the user says
  "/pr-check", "full check on PR N", "review and test this PR properly",
  "check this PR end to end", "verify this PR in a browser", or hands over a PR
  (number, URL or branch) and expects a reviewed, fixed, proven result to come
  back to.
license: MIT
---

# pr-check

One command, three guarantees: **every change is reviewed, every finding is
fixed, every behaviour is seen working.**

The user who triggers this has other work to do and is not coming back every
five minutes. Budget your questions accordingly (see *Autonomy*).

## Project profile

Read `.claude/pr-review.md` in the target repo before anything else. Its
schema is `../pr-review-setup/templates/pr-review.md`. If it is missing, say so in
one line, recommend running `pr-review-setup`, and infer what you need from
`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, the README, the CI workflows and
the package scripts. Never block on a missing profile. Write what you inferred
into `RUN.md` so no phase infers it a second time.

| Profile section | Used for | Default when absent |
|---|---|---|
| Repo | base branch, repo slug, instruction files every agent reads | `gh repo view`'s default branch; `AGENTS.md`/`CLAUDE.md` if present |
| Worktree setup | where the run's worktree goes and how to make it usable | `../<repo>-wt/pr<n>`, no extra setup |
| Checks | lint, format, typecheck, scoped tests, `Local tests` | inferred from CI and package scripts; `Local tests: run` |
| Risk | which paths need extra care and a human | no risk rows |
| Contracts | producer→consumer pairs and parallel surfaces to trace | infer from the diff |
| Architecture | layer rules, exemplars, legacy areas, security rules | infer from the nearest existing code |
| App | whether the browser phase can run at all | no App section: browser phase skipped, and the comment says so |
| PR workflow | commit style, claim label, ready label, labels to leave alone, review bots, process-gate checks, screenshot upload | match the base branch's last 20 commits; no labels; no bots; no gates; frames stay local and the comment lists them |
| Issues | severity labels, filing rules, issue repo | `P0`..`P3` as defined in `phases/60-closer.md`; the PR's repo |
| Skill notes → `### pr-check` | extra rules for this skill | none |

A rule in `### pr-check` wins over a default here. Every phase agent reads that
subsection too.

## Arguments

- `pr-check <PR#>` (number, URL or branch): that PR.
- `pr-check` with nothing: infer from the current branch
  (`gh pr view --json number`). If there is no PR, ask. Do not guess.
- `--no-browser [reason]`: skip Phase 4. The comment's *Verified* section says
  the browser check was not run and gives the reason (the caller's reason when
  it passed one, otherwise "skipped on request"). Everything else runs as
  normal. A caller such as `which-review` uses this for a PR with no UI surface
  or one the app cannot stage.
- `--ci-owned`: an orchestrator dispatched this run and owns CI. Skip Phase 6
  and return the pushed head with `CI: handed to orchestrator`.

Make a todo list, one item per phase, including Phase 6, and work it in order.

## The run

| # | Phase | Brief | Writes | Who |
|---|---|---|---|---|
| 0 | setup | `phases/00-setup.md` | `ISSUE.md`, `CONTEXT.md` | a fast model is enough |
| 1+2 | review and fix | `phases/10-review-fix.md` | `FINDINGS.jsonl`, `NOTEBOOK.md`, `security/` when `security-audit` is installed, commits | your strongest model |
| 3 | push | `phases/30-push.md` | `PUSHED.md` | you |
| 4 | browser check | `phases/40-e2e.md` | `BROWSER.md`; via the `e2e` skill `plan.json`, `shot-*.png`, `CHECK.txt` | a strong model |
| 5 | report and closer | `phases/50-report.md`, then `phases/60-closer.md` | `PR-COMMENT.md`, posts it, returns the closer | a strong model |
| 6 | CI last, babysit, ready label | this file, *Phase 6* | CI fixes | you |

**Before Phase 0** create the worktree, write `RUN.md`, and add the profile's
claim label if it has one. **After Phase 5** remove the claim label when its
return says the evidence allows it (`frames embedded: yes`, or `no` for any
reason other than a failed upload), and stop the app if anything left it
running.

**Review and fix are one pipeline, not two phases with a barrier between
them.** A proven finding arrives self-contained (defect, failing test, repro),
which is a unit of work a fix agent can take while other lenses are still
reading. The barrier is the **push**, which happens once, after every fix has
landed. Review and fix stay **one agent** on purpose: every other boundary
hands over a file, this one would hand over an understanding, and a defect is
often reachable only from an understanding built while proving a different one.

**On a diff under ~300 changed lines Phase 0 is not its own agent.** Put
`phases/00-setup.md` first in the Phase 1+2 agent's reading list; it writes
`ISSUE.md` and `CONTEXT.md` before it reviews.

**Phase 5 and the closer are one agent**, because the closer reads the same
evidence files the report agent has just read.

**The browser phase runs only after the push.** Screenshots taken before the
review fixes are pushed prove something about a tree that exists on no branch.
If a later fix changes runtime code a scenario exercised, push it and have the
`e2e` skill re-drive only those scenarios, so the frames show the final head.
A test-only or lint-only fix re-drives nothing.

**CI comes last.** Until Phase 6 the run fixes code only. It pushes, but it
never waits on CI and never chases a red check: review fixes keep moving the
head, so a mid-run CI fix pays for a CI run the next push throws away. CI is
read once, on the final head.

## Autonomy: the rule that matters most

**Default: decide it yourself and keep going.** Without asking you may:

- create the run's worktree, set it up, boot and stop the app from it
- add the profile's claim label, and remove it once the evidence is posted
- write, run and delete tests; fix any finding you proved; refactor to fix grain
- merge the base into the PR branch, commit, and push your fix commits
- retry a flaky step, add a console-error waiver for noise the profile lists,
  install a missing dev dependency in the worktree
- fix a bug in your own local setup or tooling, and say what you changed

**Stop and notify only when:**

1. the fix would change **product behaviour** in a way the author plainly did
   not intend (not "this is buggy", which you fix, but "the intended behaviour
   itself looks wrong");
2. the PR conflicts with the base in a way that needs a **judgement call**
   about whose change wins;
3. a finding is a **security or data-loss** issue: surface it at once, do not
   quietly patch it;
4. the change **cannot be staged locally** (a third-party webhook, a live
   payment, production data; see the profile's App section): say so plainly
   rather than faking a pass;
5. you would have to **delete or overwrite someone's work** to proceed.

**How to raise it.** Do not assume a notification tool exists. Write
`NEEDS-DECISION.md` into the evidence dir (the question, the options, what you
did meanwhile), lead your final report with it, and keep working on everything
that does not depend on the answer. Never idle on a question while other work
remains, and never silently pick one side of a real product decision because
stopping felt expensive.

**Write `RESUME.md` whenever the run stops before Phase 5.** Overload errors,
session limits and "pause this" end runs more often than decisions do, and
each is followed by a bare "continue". On any stop, write
`<evidence dir>/RESUME.md`: the phase, what is pushed and what is not, which
agents you stopped and whether any left a file mutated, open questions, and
the next action. Lead the pause message with its path. A "continue" must then
cost one file read, never a re-review.

Do **not** stop for: which test framework, how to name things, whether to fix a
finding you already proved, or "shall I continue".

## Worktree and evidence dir

- **The run works only in its own worktree** under the profile's worktree
  root (default `../<repo>-wt/pr<n>`). Create it before Phase 0
  (`git worktree add --detach <path> origin/<base>`, then
  `cd <path> && gh pr checkout <n>`), then run the profile's Worktree setup.
  If git refuses because the branch is checked out elsewhere, use
  `gh pr checkout <n> --detach` and push with `git push <remote>
  HEAD:<headRefName>`; record which in `RUN.md`. If the path already exists
  and is dirty, that is rule 5.
- **Never touch the user's main checkout or any worktree you did not create.**
  No `git switch`, no `git stash`, no `--force` on someone else's tree.
- **Evidence dir:** `.pr-review/pr-<n>/` at the root of the main checkout (the
  parent of `git rev-parse --path-format=absolute --git-common-dir`). It is
  untracked. If `.git/info/exclude` lacks a `.pr-review/` line, add it; tell
  the user once that you did.
- **Scratch:** `${TMPDIR:-/tmp}/pr-review/pr-<n>/`. Throwaway probes go here,
  never into the worktree.
- **Remove the worktree at the very end**, after Phase 6: stop the app (the
  profile's Stop command), confirm `git status --porcelain` is empty and
  nothing is unpushed (`git log @{u}..` empty), then `git worktree remove
  <path>`. If either check fails, leave the worktree and say why.

## The bug notebook: runs across every phase

Keep a running list in `NOTEBOOK.md` of **every** bug you hit, from setup to
teardown: not just defects in the PR, but the local setup, the boot, seeded
data, a library. Append the instant you hit it; a bug worked around three
phases ago is a bug you will not remember at report time.

Three buckets, split by **who can fix it and where**:

- **`env:`** a defect in the local setup or the skill's own tooling. If it is
  yours to fix (your scripts, your config), fix it, verify it against the case
  that broke, and record what you changed and whether that change is committed
  anywhere. Otherwise report it. A bug you merely worked around is left for the
  next run, and setup bugs are the ones that read as "my machine is weird" and
  vanish.
- **`dep:`** a defect in a dependency or another repo. Work around it if you
  can, and present it for the filing decision.
- **`app:`** a defect in the product. In the diff, Phase 2 fixes it. Outside
  the diff, present it for the filing decision.

**For `dep:` and `app:`, check it is not already filed before proposing it.**
Search the owning tracker over open *and* closed issues (`gh issue list --repo
<owner>/<repo> --state all --search ... --json
number,title,state,stateReason`). Closed is not fixed: closed with no fix
shipped means the maintainers declined it, which is an answer. Report the
existing number, its state, and whether this run is a fresh datapoint.

## You are a dispatcher, not the reviewer

Each phase runs as its own agent reading its own brief. You do not read the
briefs; you hand a phase its path. That keeps six phase bodies out of the
context you pay for on every turn.

- **The turn count is the cost.** A turn costs about the same whatever goes in
  it, because the resident context is re-read every time. Hold the count down,
  and never spend a turn to save a sentence. A run past ~150 turns usually
  means a rule below is being broken, not that the PR is large.
- **Batch tool calls.** Independent lookups go in one message.
- **More agents is not cheaper by itself.** Agents that return pages of prose
  cost more than they save. Hence the return contract, which is a cap.

**The briefs are files, and so are the run's facts.** Before Phase 0, write
`RUN.md` into the evidence dir (template at the foot of `phases/_contract.md`).
Every phase agent reads `phases/_contract.md`, then `RUN.md`, then the
profile's `### pr-check` notes, then its own brief. A dispatch therefore
carries only what could not be written down in advance, usually a path.
Discovered state goes in `HANDOFF.md` and the dispatch cites it. Never restate
`_contract.md` or `RUN.md` in a dispatch: a dead agent makes you type its brief
again, so a long dispatch is not paid once.

**What a phase agent returns:** a verdict line, a table of at most 12 rows, and
the paths it wrote. No prose, no narration, no pasted output. If an agent
returns prose anyway, do not quote it forward; pull what you need and cite its
file.

**Two things stay yours, because a dead agent must not strand them:** the
claim label and the worktree.

**Nested notices.** In some harnesses a phase agent's completion notice reaches
your session rather than the agent that dispatched it. Forward it at once.

### Keep your own context clean

Your own output is usually the largest thing in your context, and everything
you type is re-read on every later turn. The worst offenders are long literals:
a plan, a notebook, a comment body, an issue body.

- **The comment body is Phase 5's file, never yours,** on a blocked run as much
  as a clean one. You pass Phase 5 a path and keep the URL it returns. You never
  type a comment, issue body or report into the transcript.
- **Write a file, then read back only what you must check** (`wc -w`, a `grep`).
  Never paste a file back to show it is correct.
- **Edit in place** with a short targeted replace rather than re-emitting a file.

### Waiting is not a turn: do not poll

When the only thing left is to wait for a dispatched agent, say so once and
stop. A finished agent notifies you. Polls (`gh pr checks`, `ls` on the
evidence dir, checking whether the app is up) once made up a large share of a
run's turns and changed the verdict zero times.

- **CI is not yours before Phase 6.** Nothing before it reads CI.
- **An agent's output files are not a progress bar.**
- **An interim notice is the one exception: check once, then act.** A notice
  saying an agent "stopped with background work running" or "still waiting for
  CI" means it backgrounded a wait against its brief and will not see it end.
  Run the one command that settles the fact. If it is done, stop the agent,
  write the file it owed, and dispatch the next phase. Only if it is not done,
  wait.
- When you must wait on something outside the harness, use one foreground Bash
  call with an until-loop and a deadline under 600 s, not N turns of the same
  check. If no amount of waiting fixes it, that is a `NEEDS-DECISION.md`.

### Agents share one worktree: say so in every brief

`_contract.md` carries the rules; these are the three that bite:

- **Mutation testing restores only what it still owns.** Mutate one file at a
  time; before restoring, hash the file and compare it to the mutated bytes you
  wrote. Different means a fix agent wrote to it meanwhile: do not restore,
  report it. A blind restore silently reverts a fix that already reported green.
- **Throwaway probes go to scratch**, never the worktree.
- **Do not drive a browser while a fix agent runs a test suite.** Load spikes
  make browser tool calls time out and corrupt the evidence.

## Phase 6: CI last, babysit, ready label

Runs after the comment is posted and the claim label is off (or never set).
Skip it under `--ci-owned`.

- **If the `babysit-pr` skill is installed**
  (https://github.com/LivinTribunal/babysit-pr-skill), run it on the PR and
  tell it the ready criteria: CI green apart from the profile's process-gate
  checks, and no conflict with the base. Tell it explicitly **not to wait for
  the profile's review bots**: if a bot review lands on the head while it is
  still watching CI, read it and fix or answer it; if CI is green first, stop.
- **Otherwise, the fallback:** wait for CI on the final head with one bounded
  foreground wait (`gh pr checks <n> --watch`, capped under 600 s per call, a
  few calls at most). Fix failures the change caused, push, and wait once more.
  Rerun an unrelated flake once and name the flaky check. Never "fix" a
  process-gate check with a commit.
- **Scope:** on someone else's PR, only proven correctness bugs in what the PR
  changes. Anything else becomes a follow-up with `file:line`.
- **Then the ready label**, if the profile has one. Skip it on a draft, on a
  PR that already carries it, on a PR carrying a label the profile says to
  leave alone, and, by default, when the comment lists anything under
  *Blocking merge* or CI is not green. A profile whose `### pr-check` notes say
  "ready label on every checked PR" gets the label whatever the verdict; then
  report a blocked verdict next to the label, never instead of it.
- Then remove the worktree (see *Worktree and evidence dir*).

## Guardrails

- Never touch the main checkout or another worktree; never discard uncommitted
  work to check out a branch.
- Never put a credential in a tool argument, a file or a comment.
- Never report a phase as done when it partly failed. Say which part.
- Never hold a proven finding waiting for other reviewers, unless it hits one of
  Phase 1's three deferrals.
- Never let two agents write one file. The claims ledger decides.
- The checker's verdict (`CHECK.txt`'s first line) is the browser verdict, not
  anyone's summary.
- Never end a run without the comment posted. An unposted report is a failed
  run.
- Never type a comment or issue body into the transcript.
- Never poll while an agent runs.
- Never start reviewing without the claim label on the PR (when the profile has
  one), never remove it before the posted comment carries its evidence, and
  never abort, at any phase, leaving it behind.
- Never upload a screenshot except on the real post; an upload cannot be undone.
- Never ship a screenshot that does not visibly contain the thing it proves, or
  one without a visible caption above it (alt text does not render on GitHub).
- Never write the report into the PR body. It is a comment, always.
- Never end a run without the seven-question closer, and never soften a `Yes`
  to "deviated" or a `No` to "criteria met".
- Never file an issue for a notebook entry without an explicit yes. Present it.
- Never end at the post: Phase 6, the ready label and the worktree removal are
  the run.
- Never `open` the evidence dir unasked; print its path.
- Never let an `env:` bug die as a silent workaround.
- A phase agent never edits the skill it is running.
