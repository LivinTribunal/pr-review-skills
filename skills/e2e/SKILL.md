---
name: e2e
description: >
  Run an end-to-end UI check of a PR's changes in a real browser and produce
  evidence whose verdict is decided by a checker, not by the agent's prose.
  Declares the scenarios before driving anything, boots the app from a git
  worktree, drives it with the Playwright MCP, saves a frame for every claim,
  then runs e2e-check.py over the plan, the results and the frames. Use when
  the user says "/e2e", asks for an E2E or UI smoke test of a PR, wants
  browser evidence or screenshots for a PR, or needs to see a change working
  in the real UI. `pr-check` calls it for its browser phase.
license: MIT
---

# e2e

Take a PR, exercise its changes end to end in a real browser, and leave
evidence a human can audit. **The checker's exit code is the verdict, not your
summary.** If `scripts/e2e-check.py` says FAIL, the run failed, however good
the screenshots looked.

Detail lives next to this file:

- `PLAN.md`: `plan.json` and `results.json` formats, the coverage lenses, and
  how to derive scenarios from the diff.
- `DRIVING.md`: frame rules, Playwright MCP gotchas, and the PR comment.

## Why it is shaped this way

Three ways a browser run can lie, and what handles each:

| Failure mode | Handled by |
|---|---|
| Fabricating an observation | the harness injects tool results; you quote them, you do not write them |
| A vacuous assertion that always passes | you write no assertions; you quote the page text you were handed |
| **Selective reporting**: skipping a scenario, never checking the console, widening the plan after the fact, declaring PASS anyway | **`e2e-check.py`, against a plan frozen before the first browser action** |

That last one is why the plan is written and frozen first. A plan written
afterwards shrinks to whatever happened to pass, and the check becomes
theatre.

## Project profile

Read `.claude/pr-review.md` first (written by `pr-review-setup`). This skill
uses:

| Section | For | Default when absent |
|---|---|---|
| App | boot, stop, URL, login, seed data, what cannot be staged, console noise | **no App section: write BLOCKED and stop** (Phase 0) |
| App → Ports / parallel runs | whether the browser lock is needed | not parallel-safe: take the lock |
| Worktree setup | where the app is booted from | `../<repo>-wt/pr<n>`, no extra setup |
| Contracts | consumers and parallel surfaces to drive (Phase 2) | trace by grep |
| Architecture, Risk | which surfaces a changed path reaches | infer from the code |
| PR workflow → Screenshot upload | how frames get into a comment when run standalone | frames stay in the evidence dir; the comment lists their paths |
| Skill notes → e2e | waits, gates, extra lenses, surface map | none |

The `### e2e` notes are read after the defaults here, and a rule there wins.
Typical content: "the editor needs ~10 s after load before it is
interactive", "an onboarding screen must be skipped first", "a change to the
tool layer is also driven through its endpoint", extra coverage lenses.

No profile at all: say so in one line, recommend `pr-review-setup`, and look
for run instructions in `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, the
README and package scripts. If you cannot find a boot command, a URL and a
login route you can use without a human, write BLOCKED (Phase 0). **Never fake
a pass.**

## Arguments

`e2e <PR#> [--worktree <path>] [--evidence <dir>]`

- `<PR#>`: the PR to test. Without it, infer from the checked-out branch
  (`gh pr view --json number,headRefName,title,body`). None found: ask; do not
  guess.
- `--worktree <path>`: a worktree already on the PR head (pr-check passes
  its own). Use it as is; do not remove it at the end.
- `--evidence <dir>`: where the evidence goes. Default `.pr-review/pr-<n>/`
  under the **main** checkout (`dirname "$(git rev-parse --path-format=absolute --git-common-dir)"`),
  so removing a worktree never deletes evidence. Make sure the folder is
  ignored: if `git check-ignore -q .pr-review` fails, add `.pr-review/` to
  `.git/info/exclude` (never to a tracked `.gitignore`).

`CHECKER` below means `<this skill's dir>/scripts/e2e-check.py` and `LOCK`
means `<this skill's dir>/scripts/browser-lock.sh`.

Make a todo list, one item per phase, and run them in order.

## Phase 0: preconditions

1. Read the profile. **No App section** (and nothing found by inference):
   `CHECKER <evidence> --blocked "no App section in .claude/pr-review.md: cannot boot the app"`,
   return that verdict, stop.
2. Resolve the PR, the evidence dir, and the worktree. Without `--worktree`,
   create one under the profile's worktree root:
   `git worktree add <root>/pr<n> --detach`, then `gh pr checkout <n>` inside
   it, then the profile's Worktree setup steps. If that path already exists
   and you did not create it, stop: another run owns it.
3. Record the head SHA (`git rev-parse HEAD` in the worktree).

**Never touch another checkout.** Do not remove, reset, stash, or `cd` into a
worktree you did not create; other agents may be working there. Never discard
uncommitted work to check out a branch.

## Phase 1: boot, log in, seed

1. **Boot** with the profile's Boot command from the worktree, in the
   background, logging to `<evidence>/_audit/boot.log`. Wait for its ready
   signal (URL responds or log line appears) with one bounded wait, up to the
   profile's timeout. Not ready: read the log, fix it if the cause is the
   worktree setup (`env:`), otherwise BLOCKED with the log's last error.
2. **Log in** the way the profile's Log in says. Credentials come from the
   env vars it names. **Never put a credential in a tool argument**: tool
   arguments are written to the transcript, and the Playwright MCP does not
   substitute placeholders. Routes, best first: a login command that writes a
   session (storage state or cookies) the browser loads; a one-time login
   link a CLI prints; a dev-only test account whose password is not a secret.
   If the only route is typing a real password into the page, write BLOCKED
   and say so. An env var that is not set: BLOCKED, naming the variable.
3. **Seed** with the profile's Seed data steps: an API call, CLI or script
   takes seconds and needs no browser, so do it now, before taking the lock.
   Read state back the same way to corroborate a frame later. Every fixture
   goes in the plan's `seed` list (`PLAN.md`); a route other than the
   profile's own steps needs a reason.

## Phase 2: declare the plan, before driving anything

`gh pr diff <n>` is the scope. Every scenario exercises something this PR
touched. If the PR fixes a reported bug, reproducing that bug is scenario
one. Aim for a tight smoke set, not a regression suite. **Backend-only is not
an exemption**: a changed response, permission, limit or error path surfaces
somewhere a user can see, and that is what you drive.

Write `<evidence>/plan.json` with every scenario (id, what it proves, steps,
expected visible result, required frames), the `seed` list, the `coverage`
block giving every lens a disposition, and the head SHA. Format, lenses and
how to derive scenarios from the backend-to-frontend contract: `PLAN.md`.

Then freeze it:

```bash
CHECKER <evidence> --freeze
```

The checker records the plan's hash, each scenario's hash, and the time. Any
later edit to `plan.json` fails the run, and a frame older than its scenario's
freeze does not count. If the plan was wrong (a step impossible, a scenario
missing), say so, edit it, run `--freeze --refreeze`, and re-drive every
scenario you added or changed. Unchanged scenarios keep their freeze time and
their frames. Every re-freeze is printed in `CHECK.txt` for the reviewer.

Everything above is parallel-safe. Do all of it before Phase 3.

## Phase 3: take the browser lock, and only now

Unless the profile's App section says parallel runs are safe:

```bash
LOCK acquire "e2e PR <n>"          # waits up to 600 s; exit 75 = still busy
```

Two browsers on one machine starve each other: steps time out, and the
timeouts read as product failures in both runs. So the lock is not advisory.
Waiting is one foreground command; do not poll `status` in a loop, and do not
"just take a quick screenshot while waiting". Exit 75: run `LOCK status`; if
the holder is past its lease and no browser run of theirs is alive, rerun
with `--break-stale`; otherwise report BLOCKED (busy) to the caller.

The lock is a 90-minute lease, so a dead agent cannot block everyone. A drive
that will run longer: `LOCK refresh "e2e PR <n>"` between scenarios.

## Phase 4: drive

Use the `mcp__playwright__*` tools (load them with ToolSearch if they are
deferred). Per scenario, in plan order:

1. Do the declared steps. Read the page with `browser_snapshot`; quote the
   rendered text you rely on, never "it looked right".
2. Save each declared frame with `browser_take_screenshot` to the absolute
   path `<evidence>/shot-<scenario>-<frame>.png`. The name is final; never
   rename afterwards.
3. Call `browser_console_messages` and record the errors.
4. Append the scenario's result to `<evidence>/results.json` **now**, not at
   the end: id, status (`pass`, `fail`, `blocked` + reason), the quoted
   observed text, console errors, the head SHA it was driven on. Files survive a crashed session; a
   transcript does not.

A scenario whose expected result does not appear is `fail`, with what you saw
instead. One you cannot drive at all is `blocked` with what you tried. Never
mark a scenario `pass` because the next one worked. Frame rules and MCP
gotchas: `DRIVING.md`.

## Phase 5: the checker decides

```bash
CHECKER <evidence>
LOCK release "e2e PR <n>"          # right after the checker, before writing anything
```

`CHECK.txt` line 1 is the verdict (`PASS`, `FAIL`, `BLOCKED`), then one line
per scenario, then run-level checks. Exit 0, 1, 2. It fails on: a declared
scenario with no result, a result for an undeclared scenario, a plan changed
after the freeze, a missing, empty, stale or duplicated required frame, a
`pass` with no quoted observation, an unwaived console error, a console never
checked, and a coverage lens with no disposition.

Report its output verbatim, then per scenario the quoted text or frame that
backs it. **If the checker says FAIL, report FAIL** and name the failing
check; do not narrate around it.

A console error that is genuinely not the PR's (a blocked third-party
script): it may be standing noise, which belongs in the profile's App section
for every future run, not in this run's plan. Adding a waiver after seeing
the failure means a re-freeze and a re-drive, and your report says plainly
that you did it and why. A waiver added silently is the thing this design
exists to prevent.

If the checker failed and you will re-drive, keep (or re-acquire) the lock.
Writing the report needs no browser and must not hold it.

**Re-drive on a new head.** When a caller pushes a fix and asks for some
scenarios again, reuse the same evidence dir: update the worktree to the new
head, restart the app if runtime code changed, take the lock, re-drive only
those scenarios (overwriting their frames and result entries, with the new
head SHA), and run the checker again. The plan does not change, so no
re-freeze. A fix that needs a new scenario is a re-freeze, and only the new
scenario has to be driven.

## Phase 6: hand over

1. Write `<evidence>/PR-COMMENT.md`: the checker verdict line, then one
   section per scenario with its frames inlined by local path
   (`![after: new name in header](./shot-rename-saves-after.png)`) and the
   quoted page text that backs it. Format and upload rules: `DRIVING.md`.
2. **Posting.** When called by `pr-check` (or any caller that posts), stop
   here: the caller posts. When run standalone and the user asked for a post,
   post it the way the profile's Screenshot upload says; without one, post the
   text and list the frame paths. An upload cannot be undone, so attach only
   on the real post.
3. Clean up: stop the app with the profile's Stop command; remove the
   worktree only if this run created it (`git worktree remove <path>`). The
   evidence dir's top level holds only `plan.json`, `results.json`,
   `CHECK.txt`, `PR-COMMENT.md` and `shot-*.png`; everything else goes in
   `_audit/`.

## Return

To a calling skill, exactly:

```
E2E: <PASS|FAIL|BLOCKED> <evidence dir>
<CHECK.txt, verbatim>
comment: <evidence dir>/PR-COMMENT.md
gaps: <coverage lenses marked blocked, one line each, or "none">
env: <defects in the local setup or this skill's tooling you hit, or "none">
```

## Guardrails

- The checker's exit code is the verdict. No App section, no login route, no
  boot: BLOCKED with the reason. Never a pass you did not observe.
- Plan first, frozen before the first browser action.
- One browser check per machine unless the profile says parallel is safe.
- Never put a credential in a tool argument.
- Never touch a checkout or worktree you did not create; never discard
  uncommitted work.
- Never attach anything except on the real post.
