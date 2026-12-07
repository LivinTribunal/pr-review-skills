---
name: which-review
description: >
  Look at one or more PRs, pick the right review for each (review-proof,
  pr-check without the browser step, or full pr-check) from a fixed set of
  criteria and the repo's profile, run it, fix what it proves, push, and post
  the review comment. Use when the user says "/which-review", "review these PRs
  however fits", "pick the review for", or hands over a list of PRs without
  naming a review type.
license: MIT
---

# which-review

The orchestrator decides and dispatches; it never reads a whole diff itself.
One agent per PR, one PR per git worktree, never two agents on the same
branch.

## Project profile

Read `.claude/pr-review.md` first (written by `pr-review-setup`). This skill
uses:

| Section | For | Default when absent |
|---|---|---|
| Repo | base branch, repo name | the repo's default branch |
| Risk | rows 2 and 4 of the decision table | no path is risky; say so in the table |
| Contracts | row 4 | routes, response fields, enums, events, exposed tools |
| App | whether a UI surface can be staged | no App section: nothing can be staged |
| Worktree setup | where each run happens | `../<repo>-wt/pr<n>`, no extra setup |
| Checks → Local tests | override 2 below | `run` |
| PR workflow | commit style, labels, process gates | the repo's own commit style, no labels |
| Skill notes → which-review | extra rows, overrides | none |

No profile: say so in one line, suggest `pr-review-setup`, infer what you can
from `AGENTS.md`/`CLAUDE.md`/CI, and carry on.

## Arguments

PR numbers, URLs or branches. With no arguments, ask for them. `--dry` prints
the decision table and stops.

## 1. Gather the facts (one `gh` call per PR)

```bash
gh pr view <n> --json number,title,author,isDraft,mergeable,additions,deletions,\
changedFiles,files,reviews,labels,baseRefName,headRefName,body
```

From that, note for each PR:

- **layers**: which stacks the files touch (the profile's Repo stacks).
- **contract**: does it add or change anything in the profile's Contracts
  list? Read the file list, not the diff: a new response model, a new client
  type, a new enum member, a new tool module, locale keys next to backend
  changes.
- **UI surface**: does it change something a user sees? If so, can it be
  staged locally (the profile's App section: seed data, settings the app can
  flip) or does it need state listed under "Cannot be staged locally"?
- **risk**: which rows of the profile's Risk table it hits.
- **prior review**: approvals from a human other than the author; whether
  commits landed after the last approval.
- **author**: a teammate, the user, or a bot.
- **conflicts**: `mergeable == CONFLICTING`, or behind the base on files that
  conflict (migrations are the usual case).
- **size**: changed files and lines.

## 2. Decide (first matching row wins)

Rows from the profile's `### which-review` notes go first, in the order
written.

| # | Condition | Review |
|---|---|---|
| 1 | Draft, or over ~150 files, or an epic | **none**: report it and say who should split or finish it |
| 2 | Hits a Risk row and has a UI surface | **full pr-check**: risky UI needs browser evidence |
| 3 | No human has reviewed it yet, and its UI surface can be staged | **full pr-check** |
| 4 | Changes a contract, or touches only non-UI code, or hits a Risk row without UI | **pr-check without browser**: needs the contract lens, push and CI |
| 5 | Has a UI surface the app cannot stage | **pr-check without browser**, and the comment says which states were not driven and why |
| 6 | Single-layer, no contract change, already approved by a human, under ~30 files | **review-proof** + fix + push + comment |
| 7 | Docs, config or tests only | **review-proof** structure and cuts passes only |

Conflicts do not change the row; they add a merge step (below). A PR that
already had a full pr-check and only gained a merge from the base since gets
row 6.

Print the table before running anything:

```
PR     review               why (one line)                              where
#412   full pr-check        no review yet, the new card can be seeded   worktree, browser
#415   pr-check, no browser new error codes; empty state not stageable  worktree
#418   review-proof         frontend-only, approved                     worktree
```

## 3. Where each one runs

- Every run gets its own git worktree on the PR branch under the profile's
  worktree root, set up as the profile's Worktree setup says. Never
  `git switch` the user's main checkout. Never touch a worktree you did not
  create.
- **full pr-check** also boots the app from its worktree. Only one browser
  check runs at a time on a machine unless the profile says parallel runs are
  safe; the `e2e` skill holds the lock, so a second full pr-check simply waits
  for it.
- **pr-check without browser** and **review-proof** never boot the app.
- Run at most three agents at once. Remove each worktree when its PR is done.

## 4. Dispatch (one background agent per PR)

The agent invokes the chosen skill (`pr-check <n>`, `pr-check <n> --no-browser`
or `review-proof <n>`) with these overrides, stated in the first brief:

1. **Merge first** when conflicting or behind: `git merge origin/<base>`,
   plain merge, never rebase or force push a branch someone else owns. Where
   the base already moved to a convention covering the same thing, take the
   base's and update the PR body if the PR's behaviour changes.
2. **Local tests** follow the profile. With `ci-only`: write the proving test,
   push, CI runs it, and "fails before" is argued from the code, not executed.
   Lint, format and typecheck are always allowed.
3. **Scope**: fix only proven correctness bugs inside what the PR changes. On
   a teammate's PR this is strict: never redesign their approach, never
   implement a finding you would call non-blocking. Everything else goes to
   follow-ups with `file:line`.
4. **Commits** follow the profile's PR workflow (default: match the last 20
   commits on the base). Plain push.
5. **CI**: wait for the pushed head; fix failures the change caused; rerun an
   unrelated flake once and name the flaky test. Ignore the profile's process
   gates.
6. **Comment**: written plainly (`pr-check/WRITING.md`) to the evidence dir as
   `PR-COMMENT.md`, then posted by the agent, with screenshots uploaded the
   way the profile's Screenshot upload says. Remove the claim label if the run
   added one.
7. Never touch `git stash`, other checkouts, or worktrees it did not create.
8. **Babysit, then the ready label.** A pr-check run ends with its own CI
   phase. A review-proof run does the same after posting its comment: run
   `babysit-pr` (if installed) or wait for CI on the final head and fix what
   the change broke, within the scope of override 3, then add the profile's
   ready label under the same rule as pr-check's Phase 6 (not on a draft, not
   twice, not while something blocks merge unless the profile says otherwise).

## 4b. Keep the agents moving

A dispatched pr-check may spawn its own phase agents, and in some harnesses
their completion notices reach **this** session, not the pr-check agent that
is waiting for them. Left alone, that pr-check waits forever.

- When a notice arrives for a phase agent, forward its full result to the
  parent pr-check agent at once and tell it to proceed.
- When a pr-check agent reports "waiting for X", check whether X's notice
  already arrived here; if so, forward it in the same turn.
- Every ~20 minutes while runs are open, and on any "status?", check each
  agent's last activity. An agent idle for more than ~10 minutes with no CI
  wait in progress is stuck: read its last message and unblock it.

## 5. Report back

One table, one row per PR: review used, verdict, fixes pushed (sha), CI state
(excluding process gates), comment URL, babysit result (ready label added, or
what kept it back), follow-ups count. Then the decisions only the user can
make: a blocker that needs a product call, follow-ups worth filing (yes/no
each), anything the profile's Issues section requires before work can start.
Do not approve or merge PRs unless the user says so.
