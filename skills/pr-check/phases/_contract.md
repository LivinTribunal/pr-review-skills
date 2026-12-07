# The run contract: read this before your phase brief

You are one phase agent of a `pr-check` run. Four things tell you everything:

1. **this file**: the rules every phase obeys, identical on every run;
2. **`RUN.md`** in the evidence dir: the facts of *this* run (PR, worktree,
   paths, commands);
3. **the project profile** (`.claude/pr-review.md`, path in `RUN.md`): read the
   sections your brief names and always its `### pr-check` notes, which win
   over any default in these briefs;
4. **your own phase brief**: what your phase does.

Your dispatch message carries only what is specific to your phase and could
not be written down in advance. If it seems to be missing a path or a command,
it is in `RUN.md` or the profile; read those rather than asking.

## The worktree is not yours

The orchestrator creates the run's worktree and removes it. **Never `git
worktree add` or `remove`, never `--force` anything, never `git stash`**, and
never touch the user's main checkout or any other worktree. The main checkout
is read-only for you, except the evidence dir inside it.

The browser lock belongs to the `e2e` skill. Do not take it or clear it.

The claim label belongs to the orchestrator. Never add or remove it.

## You share the worktree

Other agents may read and write the same tree at the same time.

- **Throwaway probes go to the scratch dir named in `RUN.md`, never the
  worktree.** A probe file in the tree shows up in `git status`, gets
  committed by accident, and another agent keeps recreating it after you
  delete it.
- **Mutation testing: restore only what you still own.** Mutate one file at a
  time and restore it immediately. Before restoring, hash the file on disk and
  compare it to the *mutated* bytes you wrote. Equal means nobody else touched
  it, so restore. Different means another agent wrote a fix while your test
  ran: **do not restore.** Report the file and your intended mutation to the
  orchestrator. A blind restore reverts a real fix, and the loss is invisible:
  the tree still compiles and the fix agent already reported green.
- **Never let two agents write one file.** If you need a file another phase
  owns, say so in your return instead of writing it.
- **Keep local test runs scoped and capped** (see `10-review-fix.md`). A full
  suite on a shared machine starves every browser step running beside it.

## Never edit the tooling you are running

The skill files (this bundle), any script they ship, and the user's local setup
scripts are off limits to phase agents, even when you are sure you found a bug
in them. Another run may be using that exact file, and editing a script while it
runs produces a corrupted run that reads as a product failure.

**Report the bug to the orchestrator instead.** It fixes what is the user's own
between runs, and reports the rest.

Before you report a tooling bug, **try to disprove it.** Diagnoses of shared
tooling are wrong often enough that a wrong one costs more than the bug: it
sends every later run around a workaround that was never needed.

## Only Phase 3 pushes

Commit locally as your brief directs, but **do not `git push`** unless your
brief says so (the only exception is the failing-test commit under
`Tests: ci-only`, in `10-review-fix.md`). The push is the run's one barrier and the orchestrator owns
when it happens. No phase before Phase 6 reads or fixes CI. Do not open, edit,
merge or close the PR, and do not change its labels, unless your brief says to.

## Seed and read state through the app's own interface

To create fixtures or check backend state, use the programmatic route the
profile's App section names (an API, a CLI, a seed command, an MCP tool), not
clicks through the UI and not hand-written SQL. It is several times faster and
uses far fewer turns. The browser stays the way to prove what a user sees.

A seed call that fails is an `app:` (or `env:`) notebook entry. Paste its
output verbatim into the notebook, not into your return.

## The notebook

Append to `NOTEBOOK.md` in the evidence dir the moment you hit something, not
at the end. Three buckets, split by who can fix it and where:

- **`env:`** the local setup, the worktree setup, the app's boot, seeding, or
  the skill's own tooling. You report these; the orchestrator fixes what is
  the user's own.
- **`dep:`** a dependency or another repo. Cannot be fixed here.
- **`app:`** a defect in the product itself.

Each entry: what broke, the observable symptom, and enough to reproduce it. The
notebook is the only record that survives your context, so an entry you meant
to mention in your return goes in the file first.

## What you return

A hard cap, not a guide:

1. a verdict line;
2. a table, **at most 12 rows**, one per finding or scenario;
3. the paths you wrote.

**No prose, no narration, no pasted test or command output.** The full report
goes to a file in the evidence dir; the orchestrator reads it when the table
is not enough. Every extra paragraph you return is re-read on every remaining
turn of the run.

Never report a phase as done when it partly failed. Say which part.

## Never return while waiting

A return is a verdict and a table. "Standing by for CI", "waiting for the app
to boot" and "still waiting" are not returns. They hand the wait to the
orchestrator, and nobody is watching when the thing finishes; a CI that went
green can sit unnoticed for hours that way.

- **Check before you wait.** If it is already done, there is nothing to wait
  for.
- **Wait in the foreground, inside one Bash call, with a deadline.** Set the
  call's timeout to the tool's maximum (600 s for Claude Code) and cap the
  command 30 s under it. `gh pr checks --watch` and a boot command that exits
  when ready both return the moment the thing is ready, so a short wait costs a
  short wait.
- **Never `Monitor`, `run_in_background`, `nohup ... &` or a bare `&` for a
  wait you depend on.** All of them return at once and end your turn, and the
  result is an interim notice instead of a verdict.
- **If the deadline passes, return `blocked`** with what is still pending and
  the command to resume it. A wait that outlives one call is a finding, not a
  reason to stay open.

## What you hand the next phase

Anything the next phase needs goes in a file, and the file is named in your
return. **Append to `HANDOFF.md` in the evidence dir** what you learned that
the next brief cannot know: the traps you hit, the state you left, the
parameter that mattered, the thing that looked reachable and was not. Append,
never overwrite, and head your section with your phase name.

The orchestrator cites the path in the next dispatch instead of retyping it.
State discovered during the run belongs in `HANDOFF.md`; facts known before it
started belong in `RUN.md`; neither belongs in a dispatch message.

## Evidence is checkable or it is not evidence

- **The checker's verdict is the verdict**, not your summary of it.
- A screenshot must **visibly contain the thing it proves**. A frame of the
  page where the change *would* appear proves nothing.
- **A caption is evidence.** A caption naming a version, a count or a value
  must match what is on the screen. Never caption a frame with a value taken
  from your own prompt rather than read off the rendered page.
- "Verified by close reading" is not verification. If you could not execute
  it, say so plainly and name the command a human must run.

## If you stop early

A phase that stops without finishing is resumed, not replaced, so leave enough
to resume from:

- Write `RESUME.md`: the phase, what is done, what is not, any file you left
  mutated, and the next action.
- Return **`blocked`** with your table intact, rather than a bare failure.
- **If the evidence dir is unwritable**, stage everything to the scratch dir,
  write `RESUME.md` there, and say so in your return. A lost evidence dir is
  never a reason to fabricate or skip.
- On a transient API error, **resume your own work** rather than restarting:
  read back `FINDINGS.jsonl`, `NOTEBOOK.md` and `HANDOFF.md` to see what you
  already did.

## `RUN.md`: the shape the orchestrator writes

```markdown
# Run facts: pr-check PR <n>

- PR: <n> (<owner>/<repo>), branch `<head>`, base `<base>`, draft <yes|no>,
  issue <#n | none linked>, author <login>
- Worktree: <abs path>, created by the orchestrator. Do not remove it. Do not
  touch any other checkout.
- Push with: `git push` | `git push <remote> HEAD:<head>` (detached checkout)
- Pushed head: <sha | not yet pushed, Phase 3 writes PUSHED.md>
- Main checkout: <abs path>, read-only except the evidence dir
- Evidence dir: <abs path>
- Scratch (probes, fallback staging): <abs path>
- Profile: <abs path> | missing; inferred values below
- Instruction files to read first: <from the profile's Repo section>
- Checks: lint `<cmd>`, format `<cmd>`, typecheck `<cmd>`, scoped tests `<cmd>`
- Tests: run | ci-only. `ci-only` means no local test run at all, not even
  one file; lint, format and typecheck still run. `10-review-fix.md` says how
  findings are proved then.
- Browser check: planned | skipped (<--no-browser: reason | no App section>)
- Toolchain quirks: <a runtime version the tests need, a known install warning>
```
