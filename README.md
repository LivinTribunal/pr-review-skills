# pr-review-skills

Claude Code skills that review pull requests the way a careful teammate does:
they read the change, prove every bug they report with a failing test, fix
what they prove, push, check the change in a real browser when it has a UI,
and leave one plain comment on the PR.

A review that says "this might be a problem" costs the author time to check.
A review that says "this test fails on your branch, here is the fix, CI is
green" costs them a glance. These skills only ship the second kind.

## The skills at a glance

| Skill | You run it when | You get back |
|---|---|---|
| `pr-review-setup` | once per repo, and when the repo's setup changes | `.claude/pr-review.md`, the profile every other skill reads |
| `which-review` | you have one or more PRs to review and don't want to pick how | each PR reviewed the right way, fixes pushed, comments posted |
| `pr-check` | a PR needs the full treatment | a reviewed, fixed, browser-checked PR with a comment and green CI |
| `review-proof` | a PR needs a careful but lighter review | proven findings, their fixes, and notes on structure and bloat |
| `e2e` | you want to see a change working in the real app | screenshots and a pass/fail verdict decided by a script |
| `make-review` | a teammate asked you to review their PR | the review done, plus a briefing on what the PR is about |

## What each skill does

### pr-review-setup: teach the skills your repo

Every repo has rules nobody writes down in one place: the lint command, the
paths where a mistake costs a weekend, the frontend file that must change
whenever the backend adds a status, the label that means "ready". This skill
reads the repo's instruction files, CI, scripts, labels and recent review
comments, runs each command once to prove it works, asks you what it cannot
find, and writes it all to `.claude/pr-review.md`. The other skills read that
file first. See [Personalize it for your repo](#personalize-it-for-your-repo).

### review-proof: a review that does not trust itself

It reads the diff through several lenses (correctness, contracts, security,
concurrency, tests) and then makes every finding earn its place: each one has
to reproduce as a failing test or a runnable script. A finding that will not
reproduce is dropped as a false positive, so what reaches the author is real.
Each proven finding is then fixed, with its test kept as the regression test.
Last come two report-only passes: **structure** (does the change look like the
rest of the code, or does it invent a second way of doing something?) and
**cuts** (what could be deleted?). `--structure` and `--cuts` run those passes
alone; `--cuts repo-wide` audits the whole tree.

### e2e: see it working, and let a script judge

It writes down the scenarios first (what each one proves, the steps, what you
should see on screen), then boots the app from the profile, logs in, seeds the
data, and drives each scenario in a real browser with Playwright MCP, taking
screenshots as it goes. When it is done, `scripts/e2e-check.py` compares what
was planned with what was recorded. A scenario with no result, a missing
screenshot, or a scenario added after driving started fails the check, so an
agent cannot quietly drop the case that went wrong. Without an App section in
the profile it reports `BLOCKED` instead of pretending.

### pr-check: the full review, from opened to ready

The heaviest review, built to run unattended while you do something else. It
creates a worktree of the PR branch and works in phases, each one an agent
with its own brief:

1. **Setup**: reads the PR, the linked issue and the profile; merges the base
   branch if needed.
2. **Review and fix**: reviews in depth and proves each finding the
   review-proof way. A proven finding is fixed at once, while other reviewers
   are still reading. With Cloudflare's `security-audit` skill installed, the
   security reviewer also runs its diff review. What that finds has to be proven
   like everything else.
3. **Push**: all fixes go up in one push.
4. **Browser**: runs `e2e` on the pushed code, so the screenshots show the
   final version. Skipped, with the reason stated, when there is no UI to
   check or the app cannot stage it.
5. **Report**: writes and posts one PR comment: what blocks a merge, what
   needs a human, what was fixed (with commits), what was verified (with
   screenshots). It ends with a fixed set of closing questions it must answer
   honestly, such as "did anything go untested?".
6. **CI last**: waits for CI on the final head, fixes what the change broke,
   then adds your ready label.

It stops only for things a person has to decide: a product question, a
security or data-loss finding, a conflict where someone has to choose whose
change wins. Those go into `NEEDS-DECISION.md`, and it keeps working on
everything else.

### which-review: pick the right review for each PR

Not every PR needs a browser, and not every one needs the full review. This
skill reads each PR's file list, size, review history and risk, and picks
using a fixed table:

- **full pr-check** for risky changes with a UI, and for unreviewed PRs whose
  UI can be checked locally;
- **pr-check without the browser** for API or contract changes, backend-only
  work, and UI the app cannot stage;
- **review-proof** for small, single-layer PRs that a human already approved,
  and for docs, config or test-only changes.

It prints the table, then runs up to three reviews in parallel, each in its own
worktree, and reports one row per PR at the end.

### make-review: review it, and explain it to me

When a teammate asks you to review their PR, you need two things: the review
done, and enough understanding to talk to them about it. This skill starts
`which-review` on the PR and, while that runs, checks the PR's linked issue
against the base branch. Is the bug it fixes still real on the base
branch? Does it fix the cause or the symptom? Does it reach every consumer?
When the review finishes you get one short block: what the PR is about, the
problem and its root cause, how the PR fixes it, whether the fix is
future-proof, the review's result, and what to tell the author.

## How they work together

```
                ┌──────────────── .claude/pr-review.md ───────────────┐
                │      (written once by pr-review-setup, read by all) │
                └─────────────────────────────────────────────────────┘

  "is #87 real?"           "review #412, #415"        "Ana asked me to look at #418"
        │                          │                              │
   solve-issue *                   │                         make-review
        │ on "go": fix + PR        │                              │ + briefing
        └──────────────────► which-review ◄───────────────────────┘
                                   │  picks one per PR
              ┌────────────────────┼──────────────────────┐
              ▼                    ▼                      ▼
        review-proof     pr-check --no-browser        pr-check
                                                         │
                                                         ▼
                                                        e2e
```

`make-review` (and `solve-issue`) are entry points for a person.
`which-review` is the dispatcher. `pr-check`, `review-proof` and `e2e` do the work, and you
can also call any of them directly.

\* `solve-issue` lives in its own repo,
[solve-issue-skill](https://github.com/LivinTribunal/solve-issue-skill). It
decides whether an issue is still real and worth fixing, and on "go" fixes it
and hands the PR to `which-review` from this bundle.

## Example

Say you work on a web shop. Issue #87 reports: "Orders paid with a gift card
show as *pending* forever."

**1. Set up once.**

```
> /pr-review-setup
```

It finds `make lint` and `pytest {files}`, learns from the CI workflow that
typecheck is not run in CI, sees that `payments/` and `migrations/` caused
the last two reverts and puts them in the Risk table, follows a recent PR that
added an order status and records that every new status needs the frontend's
`OrderStatusBadge` and the email templates updated. It asks you whether it may
boot the app with `docker compose up` and which label means ready, then writes
the profile.

**2. Review the fix.**

Someone opens PR #412 for it.

```
> /which-review 412
```

The PR touches `payments/` (a Risk row) and changes what the order page shows,
so it picks **full pr-check**. That run finds that the badge has no case for
one of the statuses, proves it with a failing test, fixes it, checks the order
page in the browser, posts the comment with screenshots, and adds the ready
label once CI is green.

**3. Review a teammate's PR.**

```
> /make-review 418
```

You get back:

```
## PR #418: show estimated delivery date on order page (by Ana)
Verdict: approve after the pushed fix. CI green, ready label added.
What it's about: the order page now shows when the parcel should arrive...
The problem: issue #402, still on main. Root cause: ...
How the PR fixes it: ...
Scalable and future-proof? Just a good fix: covers the courier API we use
today, the second courier would need the same mapping.
Review: review-proof, 1 finding proven and fixed (a3f9c1e).
Tell the author: nothing beyond the comment.
```

## Install

```bash
git clone https://github.com/LivinTribunal/pr-review-skills.git
cp -r pr-review-skills/skills/* ~/.claude/skills/
```

For one project instead of your whole account, copy them into
`.claude/skills/` inside the repo.

Requirements: an authenticated `gh`, `git` with worktree support, Python 3.10+
for the e2e checker, and the [Playwright MCP server](https://github.com/microsoft/playwright-mcp)
for browser checks.

## Personalize it for your repo

The skills know how to review. They do not know your repo: which command
lints, which paths are dangerous, which change has five consumers, how the app
boots, which label means "ready". That goes in `.claude/pr-review.md`.

In the repo, run:

```
/pr-review-setup
```

It reads your `AGENTS.md`/`CLAUDE.md`, contributor docs, CI workflows,
scripts, labels and the last few dozen merged PRs and their review comments.
It runs each command once in a throwaway worktree to prove it works, asks you
only what the repo cannot answer (may tests run locally, may it boot the app,
which label means ready), and writes the profile with the source of every
rule.

What it records, and why each part matters:

| Section | What goes in | What breaks without it |
|---|---|---|
| Worktree setup | how to make a fresh worktree usable fast | every run reinstalls dependencies |
| Checks | exact lint, typecheck and scoped test commands; local tests or CI only | proofs run the wrong command or the whole suite |
| Risk | paths where a mistake is expensive, and what they need | a migration gets the light review |
| Contracts | for each kind of cross-boundary change, where its consumers live | a new enum value ships with a frontend that cannot show it |
| Architecture | layer rules, best example of each kind of code, legacy areas | fixes that work but do not look like the rest of the code |
| App | boot, login (env var names), seed data, what cannot be staged | no browser check; the comment says so |
| PR workflow | commit style, labels, review bots, process-gate checks | wrong labels, chasing a check no commit can fix |
| Issues | priority labels, who may start work | work starts on untriaged issues |
| Skill notes | per-skill rules that override the defaults | the defaults |

Commit the profile so the whole team's runs share it. Run
`/pr-review-setup --check` now and then: it re-runs the commands and reports
what went stale.

Without a profile every skill still runs. It says so, infers what it can from
the repo, and suggests the setup.

## How the runs stay safe

- Every PR gets its own git worktree. The skills never switch, stash or reset
  your checkout.
- Only one browser check runs per machine at a time, unless your profile says
  parallel app instances are safe.
- On a teammate's PR the scope is strict: only proven correctness bugs inside
  what the PR changes get fixed. Everything else is a follow-up in the
  comment.
- They never approve, merge, or force-push a branch someone else owns.
- Product decisions, security findings and anything that would delete
  someone's work are written to `NEEDS-DECISION.md` for you. A security bug the
  PR introduces is also fixed, and the comment asks a person to check the fix.

## Works well with

Optional skills these call when they are installed:

- [solve-issue](https://github.com/LivinTribunal/solve-issue-skill): is this
  issue stale, a false positive, or worth fixing? On "go" it fixes it and runs
  `which-review` on the PR.
- [babysit-pr](https://github.com/LivinTribunal/babysit-pr-skill): watches CI
  and review bots until the PR is ready. Without it, `pr-check` waits for CI
  on the final head itself.
- [security-audit](https://github.com/cloudflare/security-audit-skill) (by
  Cloudflare, needs Node.js 18+): `pr-check` runs its diff review as part of the
  security lens. Without it, that lens is checked by hand from your profile's
  security rules.
- [grain](https://github.com/LivinTribunal/grain-skill): mirror what the repo
  already has, add the least that solves the problem.
- [architect](https://github.com/LivinTribunal/architect-skill): the session
  model plans and reviews while a cheaper model writes the code.

## License

MIT
