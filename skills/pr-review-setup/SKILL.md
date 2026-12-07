---
name: pr-review-setup
description: >
  Personalize the pr-review skills (which-review, pr-check, review-proof, e2e,
  make-review, and the companion solve-issue) for one repository: read the repo's own rules,
  CI, scripts and review history, run each command once to prove it works,
  ask only what the repo cannot answer, and write the project profile to
  `.claude/pr-review.md`. Re-run it to refresh the profile when the repo
  changes. Use when the user says "/pr-review-setup", "set up pr-check for
  this repo", "personalize the review skills", "the profile is out of date",
  or when another skill in the bundle reports that the profile is missing.
license: MIT
---

# pr-review-setup

The other skills in this bundle know how to review, prove, fix and report.
They do not know this repo: which command lints, which paths are dangerous,
which change has five consumers, how the app boots, which label means
"ready". This skill finds those things out and writes them down once, in
`.claude/pr-review.md`, so every later run starts from the same facts.

A good profile is short and specific. It holds what a strong reviewer new to
this repo would get wrong in their first week, with the source of each rule.
It does not restate the README, list every directory, or record anything the
code makes obvious.

## Arguments

- `pr-review-setup` — write the profile, or refresh it if one exists.
- `--check` — verify an existing profile: re-run its commands, check its paths
  and labels still exist, and report what is stale. Changes nothing.
- `--section <name>` — redo one section only (for example `App` after the
  boot process changed).

## 0. Ground rules

- The schema is `templates/pr-review.md` next to this file. Keep its section
  names and order, so the other skills can find what they look for.
- Every rule cites where it came from: a file and line, a CI job, a PR
  comment URL, or "asked the user". A rule nobody can trace is a guess, and a
  guess in a profile is worse than nothing because every run obeys it.
- Never write a secret, a token, a password or a real customer value. Name the
  env var that holds it.
- Never change the repo's code, CI or config. The profile is the only file
  you write, plus one line in `.git/info/exclude` for `.pr-review/` (the
  skills' evidence dir).
- Ask the user only what the repo cannot answer, one question at a time,
  multiple choice with your recommendation first. Collect the questions and
  ask them after the reading, not during it.
- If a profile already exists, read it first. Keep every rule that still holds
  and its citation. Mark nothing as removed silently: list what you dropped
  and why in your final message.

## 1. Read what the repo already says about itself

Read these when they exist, in this order. They outrank anything you infer.

1. Agent instruction files: `AGENTS.md`, `CLAUDE.md` (and the files they
   import), `.cursorrules`, `.github/copilot-instructions.md`, any
   `.claude/skills/` and `.claude/agents/` the repo ships.
2. Contributor docs: `CONTRIBUTING.md`, `docs/` pages about architecture,
   conventions, security, testing, releases. Skim the index; read only the
   pages a reviewer needs.
3. The PR template (`.github/pull_request_template.md`) and issue templates.
4. `CODEOWNERS`: the paths that have owners are usually the paths that need
   care.
5. CI: every workflow under `.github/workflows/` (or the repo's CI config).
   Note what runs on a PR, what is required, which jobs are gates on process
   rather than code (title format, linked issue, label checks), and what CI
   does not run (a typecheck the build ignores is a common one).
6. Build and task files: `package.json` scripts, `pyproject.toml`,
   `Makefile`, `justfile`, `Taskfile`, `docker-compose*.yml`, `.env.example`
   files (names only), lint and format configs.
7. Any risk or tier config the repo uses (a harness config, a
   `risk-paths` file, branch protection rules via
   `gh api repos/<owner>/<repo>/branches/<base>/protection` if readable).

## 2. Read how the team actually works

The written rules are half of it. The other half is in the history.

```bash
gh pr list --state merged --limit 30 --json number,title,author,labels,body
gh api "repos/<owner>/<repo>/pulls/comments?per_page=100&sort=created&direction=desc"
gh label list --limit 200
git log --oneline -50 origin/<base>
```

From these, note:

- **Commit and PR style** as practised (casing, prefixes, issue links, the
  sections PR bodies really have).
- **Review bots**: which bot logins comment or review, what they post, and
  whether the team acts on them.
- **Recurring review comments**: the same request made on three PRs is an
  unwritten rule ("add the new field to the client type too", "this needs a
  migration test"). These are the most valuable lines in the profile.
- **Labels with a workflow meaning**: claim, ready, blocked, do-not-merge,
  priority. Only labels the team really uses.
- **Reverts and hotfixes** (`git log --grep revert -i`): what broke, and which
  path it lived in. These feed the Risk table.

## 3. Map the risky paths and the contracts

**Risk.** A path belongs in the Risk table when a mistake there is expensive
or hard to undo: database migrations, auth and permissions, billing and
payments, anything that runs on customers' sites, public APIs other teams
call, data deletion, the core engine everything else depends on. Name what
each needs (full pr-check with browser, a human reviewer, a migration
preview). If the repo has its own tiers, copy them and cite the file.

**Contracts.** This is what makes a review catch the bugs a diff hides. For
each kind of cross-boundary change the repo has, find the producer and every
consumer, and write the path pattern of each:

- an API route or response field → the client service, the data hook, the
  typed model on the frontend, any SDK or BFF that proxies it;
- an enum value, status or error code → every `switch`/`match`/lookup table
  over it, the translations, the UI state for it;
- an event or message type → each subscriber of the stream;
- a tool or command exposed to an agent or CLI → its registry, its schema,
  its docs;
- two implementations of the same feature (a legacy and a current runtime,
  web and mobile, two integrations) → say they must change together.

Find them by reading one real example end to end: pick a recent merged PR
that added a field or a status and follow every file it touched. That PR is
the exemplar to cite.

**Architecture.** Layer rules, where new code of each kind goes, the best
existing example of each kind (endpoint, service, repository, task, hook,
component), legacy areas not to extend, and the security rules a reviewer
must check on every diff (ownership checks on client-supplied ids, escaping,
secrets, outbound URLs). Point at the doc; do not copy it.

## 4. Prove the commands

A command in the profile that does not work costs every later run a turn
and a wrong conclusion. Run each one once, in a throwaway worktree of the
base branch (`git worktree add ../<repo>-wt/setup origin/<base>`), so the
user's checkout is never touched.

- **Worktree setup.** Find the cheapest way to make a fresh worktree usable:
  symlinking a dependency directory from the main checkout, reusing a
  virtualenv, copying env files. Prove it by running the lint and one scoped
  test in that worktree.
- **Lint, format, typecheck.** Run each scoped to one or two files. Record the
  exact command with a `{files}` placeholder.
- **Scoped tests.** Run one test file per stack. Record the command and how
  long it took. If tests need services (a database, a cache), say which and
  how they are started. Ask the user whether skills may run tests locally or
  must leave them to CI (`Local tests: run | ci-only`); recommend `run` unless
  the suite needs infrastructure a laptop does not have.
- **Never run the full suite.** Record its command for reference only.
- Remove the throwaway worktree when done.

## 5. The App section (browser checks)

Without it, pr-check and e2e skip the browser and say so. With a wrong one,
they waste a run. So either prove it or leave it out.

1. Find how the app runs locally: a dev script, compose file, `make dev`, the
   README's quick start.
2. Ask the user before booting anything: booting may start containers, bind
   ports, or need credentials. If they decline, write the section from the
   docs, mark it `unverified`, and say what a human must check.
3. If agreed, boot it from the throwaway worktree. Record: the boot command,
   what "ready" looks like (a URL that returns 200, a log line), how long it
   took, how to stop it, the ports, and whether a second copy can run at the
   same time on other ports.
4. Log in once through the real login page with credentials the user puts in
   an env var. Record the env var names and the steps, never the values.
5. Find how to create the state a typical scenario needs: a seed script, a
   fixture command, an admin API, or the UI steps. Record the cheapest that
   works.
6. Note what cannot be staged locally (live payments, third-party accounts in
   a given state, production-only data) so the skills report those as not
   driven instead of faking them.
7. Open the browser console on the main pages and record the messages that
   are always there, so the e2e checker does not read them as regressions.

## 6. Skill notes

Each skill reads its own `### <skill>` subsection last, and a rule there wins
over its default. Write a note only where this repo needs the skill to behave
differently from its default. Typical ones:

- **which-review**: extra decision rows ("anything under `widget/` always gets
  full pr-check"), what counts as a UI surface here, the size above which a PR
  should be split.
- **pr-check**: extra things to drive or check ("a change to an exposed tool
  is also exercised through that tool"), extra report sections the team
  expects.
- **review-proof**: extra lenses ("every new endpoint against the permission
  matrix in `docs/permissions.md`"), test helpers to use for proofs.
- **e2e**: timing quirks, pages that need a wait, test accounts per role.
- **solve-issue**: where sibling code lives when looking for the same bug
  elsewhere, which consumers the scalability checklist must name, areas being
  retired (so a bug there is "real but not worth it").
- **make-review**: what the people who ask for reviews want in the briefing.

## 7. Ask, then write

Ask the collected questions now, one at a time. Typical ones the repo cannot
answer: local tests or CI only; may the skill push fixes to teammates' PRs;
which label means ready; may it boot the app; who must approve risky paths.

Then write `.claude/pr-review.md` from the template. Keep it under about 200
lines. Delete every placeholder; leave out a section rather than writing
"n/a". Add `.pr-review/` to `.git/info/exclude`.

Ask the user whether the profile should be committed (so teammates share it)
or kept local (add `.claude/pr-review.md` to `.git/info/exclude`). Committing
is the better default for a team; do not commit it yourself unless they say
so.

## 8. Report

In chat, at most ten lines: which sections were filled and proven, which are
unverified and what a human must check, the questions you answered by
default, and, on a refresh, what changed and what was dropped.

## `--check`

Re-read the profile. For each command, run it once in a throwaway worktree;
for each path or glob, check it still matches files on the base branch; for
each label, check it exists; for each cited doc, check it still exists. Print a
table: section, item, `ok` / `stale` / `broken`, one-line reason. Suggest
`pr-review-setup --section <name>` for each broken section.
