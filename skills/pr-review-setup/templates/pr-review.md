# PR review profile

<!--
The project profile for the pr-review skills (which-review, pr-check,
review-proof, e2e, make-review, and the companion solve-issue). It lives at
`.claude/pr-review.md` in the repo it describes, and every skill reads it
before doing anything.

Write it with the `pr-review-setup` skill, not by hand: that skill reads the
repo, runs the commands once to check they work, and asks only what it cannot
find. Keep each section short. A rule belongs here only when a reviewer who
does not know this repo would get it wrong without it. Cite where each rule
comes from (`AGENTS.md`, `.github/workflows/ci.yml`, a PR comment) so the next
person can tell a real rule from a guess.

Delete a section's placeholder text once it is filled. Leave a section out
entirely rather than writing "n/a": a missing section means "use the skill's
default", which each skill states.
-->

## Repo

- Base branch: `main`
- GitHub repo: `<owner>/<repo>` (issues tracked in: `<owner>/<repo>`)
- Instruction files every agent must read first: `AGENTS.md`, `CLAUDE.md`, ...
- Stacks: <e.g. Python 3.13 / FastAPI in `backend/`, Next.js in `frontend/`>

## Worktree setup

How to get a working checkout of a PR branch without touching the main
checkout. The skills create worktrees under `<worktree root>/pr<n>`.

- Worktree root: `../<repo>-wt`
- After `git worktree add`: <commands, e.g. symlink `frontend/node_modules`
  from the main checkout; `poetry install` is not needed because the main
  checkout's venv is reused via `poetry -C <main>/backend run ...`>
- Env files to copy from the main checkout (names only, never values):
  `<backend/.env>`
- Remove with: `git worktree remove <path>`

## Checks

The exact commands, run from the repo root unless stated. `{files}` is a
space-separated list of changed files of that stack.

- Lint: `<cmd {files}>`
- Format: `<cmd {files}>`
- Typecheck: `<cmd>`
- Scoped tests: `<pytest {files} -q>` / `<npx vitest run {files}>`
- Full suite (never run by a skill locally; CI runs it): `<cmd>`
- What CI runs, and what it does not: <e.g. CI skips typecheck, so run it
  yourself>
- Local tests: `run` | `ci-only`
  <`ci-only` means a skill writes the proving test, pushes, and lets CI run
  it; it may still run lint, format and typecheck.>

## Risk

Paths where a mistake is expensive, and what they need.

| Paths | Why | Needs |
|---|---|---|
| `<migrations/**>` | irreversible in production | full pr-check, human reviewer |
| `<auth/**>` | security | full pr-check |

Tiers, if the repo defines them: <where, e.g. `harness.config.json`>

## Contracts

Changes that cross a boundary and must be traced to every consumer. For each
kind, where the producer lives and where its consumers live.

- <API route or response field> → <client service in `frontend/src/lib/api/`,
  hook in `frontend/src/queries/`>
- <enum value / status> → <every `switch` over it in the frontend>
- <event type> → <each consumer of the stream: `useX`, `useY`>
- Parallel surfaces that must change together: <e.g. two runtimes for the same
  feature; say where each lives>

## Architecture

- Layer rules: <e.g. `presentation → application → domain ← infrastructure`>
- Conventions docs: <paths>
- Exemplars to mirror: <kind of thing → path of the best example>
- Legacy areas not to extend: <paths>
- Security rules a reviewer must check: <e.g. every client-supplied id is
  ownership-checked; doc path>

## App

How to run the app for a browser check. Without this section, pr-check and
e2e skip the browser step and say so in the PR comment.

- Boot: `<cmd>` (foreground; ready when `<url or log line>`), timeout `<s>`
- Stop: `<cmd>`
- URL: `<http://localhost:3000>`
- Ports / parallel runs: <can two worktrees run at once? if not, the skills
  run one browser check at a time>
- Log in: <how; credentials come from env vars `<NAME>`, never written here>
- Seed data: <commands or UI steps that create the state a scenario needs>
- Cannot be staged locally: <third-party accounts, live payments, prod data>
- Standing console noise to ignore: <message patterns that are not
  regressions>

## PR workflow

- Commit messages: <style, e.g. lowercase, starts with a verb>
- Branch names: <pattern>
- PR body must contain: <e.g. `Closes #n`, risk tier, test evidence>
- Claim label (set while a skill works on a PR, removed when done): `<label>`
- Ready label (set when the PR is ready for a human to merge): `<label>`
- Labels a skill must leave alone: `<labels>`
- Review bots and what they post: <bot login → what to do with its findings>
- Checks that are process gates, not code (never "fixed" by a commit):
  `<check names>`
- Screenshot upload: <how images get into a PR comment, e.g. a `gh`
  extension; without one, frames stay in the evidence dir and the comment
  lists their paths>
- Who may approve or merge: <never the skill>

## Issues

- Priority labels and who sets them: <e.g. `P0`..`P3`, set only by
  maintainers>
- Filing rules: <template, duplicate search, required sections>
- Work only on issues that: <e.g. carry a priority label>

## Skill notes

Extra rules for one skill. Each skill reads its own subsection after its
defaults; a rule here wins over the default.

### which-review

<e.g. extra decision rows: "a PR touching `widget/` always gets full
pr-check">

### pr-check

<e.g. "a change to an MCP tool is also driven through the MCP endpoint">

### review-proof

<e.g. lenses to add: "check every new endpoint against the permission
matrix in `docs/permissions.md`">

### e2e

<e.g. "the flow editor needs ~10 s after load before the canvas is
interactive">

### solve-issue

<e.g. where sibling code lives when searching for the same bug elsewhere;
which consumers the scalability checklist must name>

### make-review

<e.g. who usually asks for reviews and what they want in the briefing>
