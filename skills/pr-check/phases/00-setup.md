# Phase 0 brief: learn what you are reviewing

**Read `_contract.md` in this directory first, then `RUN.md` in the evidence
dir, then the profile's `### pr-check` notes.** They carry the rules every
phase obeys, the facts of this run, and this repo's overrides, so your
dispatch message repeats none of them. Profile sections you use here: Repo,
Worktree setup, Issues.

Read this whole file, do the work, then return the contract: a verdict line, a
table, and the paths you wrote. No prose.

Write `ISSUE.md` (the linked issue's problem and acceptance criteria) and
`CONTEXT.md` (PR metadata, competing and superseding PRs, staleness, what you
merged) into the evidence dir. Later phases read those files, not your return.

## Two rounds of lookups, not eight

This phase is a cheap gate in front of an expensive review. Its value is the
two aborts below: an issue already closed by a merged PR, and a competing PR on
the same issue. It fits in two messages. Round one gets the PR and its linked
issues. Round two batches everything else in one message, because none of it
depends on the rest:

```bash
# round 1
gh pr view <n> --json title,body,closingIssuesReferences,headRefName,baseRefName,isDraft,author

# round 2, one message, all of these
gh issue view <issue> --repo <issue repo> --json title,body,state,stateReason,closedByPullRequestsReferences
gh pr list --state merged --search "<issue-number>" --json number,title,mergedAt
gh pr list --state open --search "<issue-number>" --json number,title,author,headRefName
git -C <worktree> status --porcelain && git -C <worktree> log --oneline -1
```

The sections below explain each lookup. Run them batched anyway.

## The worktree and the label are already handled

**You do not create or remove the worktree, and you do not touch the claim
label.** The orchestrator did both before dispatching you and keeps them for
the whole run, so a dead phase agent cannot strand a claim. `RUN.md` names the
worktree, already on the PR branch.

If the worktree is dirty, or not where `RUN.md` says, or not on the PR's head,
stop and report it rather than discarding anyone's work (rule 5).

## Read the linked issue now, before any review

Save the issue's stated problem and its acceptance criteria to `ISSUE.md`. Two
later phases depend on it: the review cannot tell a **deviation from the
spec** from a defect without it, and the closer answers seven questions about
it. If no issue is linked, record that once and treat the PR body as the spec.
Do not infer an issue that does not exist.

## If the linked issue is closed, find what closed it

A closed issue with a merged PR against it means the work landed and this PR is
a leftover. Nothing in a stale PR says so: its diff still reads as a fix, its
body still argues for itself, its tests still pass in isolation. A sibling PR
whose every file conflicts with the base is the tell if you get that far.
Report it and stop; do not review a PR that cannot merge.

## Check for a competing PR before you review

Bots, agents and people routinely open a second PR on the same issue: an
author's PR plus a bot's partial, or two agents' attempts. Reviewing one in
ignorance of the other wastes the run.

```bash
gh pr list --state open --search "<issue-number>" --json number,title,author,headRefName
gh pr list --state open --json number,files --limit 60   # then match on the diff's paths
```

Report any overlap **in the first row of your return**, with a recommendation:
this PR is the better base, or the other is and this one should close, or they
are disjoint. Do not close or retarget anything; that is the user's call.

## If the branch is behind the base, merge the base into it

A stale branch can miss infrastructure the review and the app depend on, and
you would be reviewing behaviour that no longer exists. Plain merge
(`git merge origin/<base>`), never rebase, never force push a branch someone
else owns. If the merge conflicts in a way that needs a judgement call about
whose change wins, that is rule 2: write `NEEDS-DECISION.md` and return
`blocked`. A conflict with an obvious resolution you resolve.

Where the base already moved to a convention covering the same thing as the
PR, take the base's and note it in `CONTEXT.md`.

## If the merge moved a lock file, sync dependencies

The worktree's installed dependencies do not follow a merge. If the merge moved
a lock file (`poetry.lock`, `yarn.lock`, `package-lock.json`, `Cargo.lock`, ...),
the next phase would run its tests against whatever versions happened to be
installed, and a collection error from version drift reads exactly like the
PR broke the import tree. The review then spends turns proving it did not.

```bash
git diff --name-only HEAD@{1} HEAD -- '*.lock' '*-lock.json'   # did the merge move one?
```

If yes, re-run the install step from the profile's Worktree setup. Record in
`HANDOFF.md` whether you ran it and anything it could not install, so the next
phase can tell a real collection error from dependency drift.

## Do not boot the app here

Phases 1 to 3 are static review, tests, fixes and a push; none of them needs a
running app. If the tests need a database or another service, start only that,
as the profile says. Booting the app now costs a cold start the browser phase
throws away, and leaves an app serving a tree that fix agents are editing,
which is exactly the mixed state the browser phase must not photograph. **The
app boots once, in Phase 4, from the pushed commit.**
