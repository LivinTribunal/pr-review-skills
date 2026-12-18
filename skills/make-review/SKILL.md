---
name: make-review
description: >
  Review a PR a teammate asked you to look at, then explain it to you. Runs
  which-review on the PR (picks review-proof, pr-check without the browser
  step or full pr-check, fixes what it proves, pushes, posts the comment,
  babysits to ready), then gives a briefing: what the PR is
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

Read `.claude/pr-review.md` first. This skill passes it on to which-review
unchanged, and reads its own `### make-review` notes (for example,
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

Read only the hunks that carry the fix, not the whole diff. Then check the
problem against the base branch, read-only (`git show origin/<base>:<path>`,
`git grep -n <symbol> origin/<base>`):

- **Issue**: the PR's `closingIssuesReferences` (or a `Closes #n` in the
  body). No linked issue: take the problem from the PR body and say there is
  none, and whether the profile's process gates will be red for it.
- **Is the bug still on the base branch?** Split the issue into its claims and
  check each against the code, looking for whatever would make it untrue (a
  guard, a retry, a later commit to the cited files). "Stale" means the base
  already fixed it and the PR may be redundant; "false positive" means the PR
  fixes something that never broke. Both are worth telling the author before
  the review's findings.
- **Root cause**: one sentence with `file:line`. No root cause, no verdict:
  say "can't tell from the code" and name what would settle it.
- **The fix**: judge the PR's fix against five questions. Does it sit where
  the bug comes from, or guard only the caller that was seen? Does it cover
  every consumer the profile's Contracts list names for this kind of change?
  Does it add cost per request, row or run at scale? Does it catch related
  failures nobody reported? Which test stops it from coming back? All five
  good is "Yes"; correct but narrow is "Just a good fix"; a guard on the
  symptom or a cost that grows with load is "No".

The [solve-issue](https://github.com/LivinTribunal/solve-issue-skill) skill
does the same check in more depth for an issue on its own. If it is
installed, you may run its steps 1-4 here instead, judging the PR's fix
rather than shaping a new one.

## 3. Write the answer when the review is done

Write plainly (`pr-check/WRITING.md`). Wait for which-review's report, then
one block per PR:

```
## PR #<n>: <title> (by <author>)

**Verdict: <approve / approve after the pushed fixes / needs the author /
redundant / fixes a false positive>.** <one sentence: CI state, ready label,
whether anything blocks>

**What it's about:** <2-3 plain sentences, user-visible effect first>

**The problem:** <issue #m or "no linked issue">: <still on the base / already
fixed on the base by <sha> / never true>. Root cause: <one sentence,
`file:line`>.

**How the PR fixes it:** <2 sentences, naming the pattern it mirrors; say if
it guards the symptom instead of the root cause>

**Scalable and future-proof?** <Yes / Just a good fix / No>, <1-2 sentences>

**Review:** <review used>. Fixes pushed: <shas or none>. CI: <state>.
Comment: <URL>. <what kept the ready label back, if it did>.

**Tell the author:** <1-3 bullets: blockers, follow-ups, questions for them;
or "nothing beyond the comment">

Separately: <optional, one line: process notes, such as a rule the review
agent broke>

<last line, optional: the one decision waiting on the user, e.g. "File the X
and Y follow-ups as issues?">
```

Edge cases the PR misses, rows already broken that it leaves alone, and a
too-big warning each go in as one line under "How the PR fixes it", only when
they say something.

If the briefing found the PR redundant (issue stale) or fixing a false
positive, the Verdict line says so. Questions for the user never go inside
the "Tell the author" bullets; they go on the last line. Do not post the briefing to
the PR, do not approve or merge, and do not comment on the issue unless the
user says so.
