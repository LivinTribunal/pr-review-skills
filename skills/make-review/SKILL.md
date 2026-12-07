---
name: make-review
description: >
  Review a PR a teammate asked you to look at, then explain it to you. Runs
  which-review on the PR (picks review-proof, pr-check without the browser
  step or full pr-check, fixes what it proves, pushes, posts the comment,
  babysits to ready), then gives a solve-issue style briefing: what the PR is
  about, whether the bug it fixes is real on the base branch, the root cause,
  how the PR fixes it, whether that fix is scalable or just a good fix, and
  what to tell the author. Use when the user says "/make-review", "X wants me
  to review this", "review this PR and tell me what it's about", or hands over
  a PR to review and understand.
license: MIT
---

# make-review

`which-review` does the review. This skill adds the part which-review leaves
out: a short read on the PR, so you can talk about it with whoever asked.

## Project profile

Read `.claude/pr-review.md` first. This skill passes it on to which-review and
solve-issue unchanged, and reads its own `### make-review` notes (for example,
what the people who usually ask for reviews want to hear first). No profile:
say so in one line, suggest `pr-review-setup`, and carry on.

## Arguments

PR numbers, URLs or branches, plus anything which-review takes (`--dry`). Each
PR gets its own briefing block.

## 1. Start the review

Invoke `which-review <PRs>` exactly as that skill says: decision table,
worktrees, one background agent per PR, merge first, babysit, ready label.
Forward phase-agent notices as its step 4b says. With `--dry`, print
which-review's table, do step 2 and stop.

Never `git switch` the user's checkout for the briefing.

## 2. Build the briefing while the review runs

Read-only, from this session, without touching any checkout:

```bash
gh pr view <n> --json title,author,body,files,closingIssuesReferences,labels
git fetch -q origin <base> "pull/<n>/head:refs/remotes/pr/<n>"
git diff --stat origin/<base>...pr/<n>
git diff origin/<base>...pr/<n> -- <the files that carry the fix>
```

Read only the hunks that carry the fix, not the whole diff. Then run
`solve-issue` steps 1-4 against the linked issue, with these changes:

- **Issue**: the PR's `closingIssuesReferences` (or a `Closes #n` in the
  body). No linked issue: take the problem from the PR body and say there is
  none, and whether the profile's process gates will be red for it.
- **Verdict on the issue** (solve-issue step 3): is the bug still on the base
  branch? "Stale" means the base already fixed it and the PR may be redundant;
  "false positive" means the PR fixes something that never broke. Both are
  worth telling the author before the review's findings.
- **The fix** (step 4): judge the PR's fix instead of shaping a new one. Run
  the scalability checklist on it: root cause or symptom, every consumer the
  profile's Contracts list names, cost at scale, related failures, the test
  that keeps it fixed.
- Skip solve-issue's step 0, the issue-level questions the review will settle,
  and step 7.

## 3. Write the answer when the review is done

Write plainly (`pr-check/WRITING.md`). Wait for which-review's report, then
one block per PR:

```
## PR #<n>: <title> (by <author>)

**What it's about:** <2-3 plain sentences, user-visible effect first>

**The problem:** <issue #m or "no linked issue">: <still on the base / already
fixed on the base by <sha> / never true>. Root cause: <one sentence,
`file:line`>.

**How the PR fixes it:** <2 sentences, naming the pattern it mirrors; say if
it guards the symptom instead of the root cause>

**Scalable and future-proof?** <Yes / Just a good fix / No>, <1-2 sentences>

**Review:** <review used>, <verdict>. Fixes pushed: <shas or none>. CI:
<state>. Comment: <URL>. <ready label added / what kept it back>.

**Tell the author:** <1-3 bullets: blockers, follow-ups worth filing,
questions for them; or "nothing beyond the comment">
```

Edge cases the PR misses, rows already broken that it leaves alone, and a
too-big warning each go in as one line under "How the PR fixes it", only when
they say something.

If the briefing found the PR redundant (issue stale) or fixing a false
positive, say so first, above the review line. Do not post the briefing to
the PR, do not approve or merge, and do not comment on the issue unless the
user says so.
