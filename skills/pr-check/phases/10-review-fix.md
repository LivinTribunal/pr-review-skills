# Phase 1 and 2 brief: review in depth, and fix everything you prove

**Read `_contract.md` in this directory first, then `RUN.md` in the evidence
dir, then the profile's `### pr-check` notes.** Profile sections you use here:
Repo (instruction files), Checks, Risk, Contracts, Architecture, PR workflow
(commit style).

**One agent, deliberately.** Review and fix are not split, because their
handoff is comprehension rather than a file. A defect is often reachable only
from an understanding built while proving a different one.

Append notebook entries to `NOTEBOOK.md` and write `FINDINGS.jsonl`, one object
per proven finding. Return a table of at most 12 rows and those paths. Never
paste test output into your return; the ledger holds it.

If the bundle's `review-proof` skill is installed, its proving rules are the
same standard as below and you may follow it for the mechanics. This brief is
complete without it.

## `FINDINGS.jsonl` is what the comment is rendered from

```json
{"file": "src/billing/service.py", "line": 236, "sev": "P2",
 "was": "the cache clear ran after the batch delete, which one failing statement skips",
 "does": "moves the clear above the batch delete",
 "proof": "test_partly_failed_delete_still_clears_cache, assert 0 == 1 before the fix",
 "commit": "7947ed0", "surface": "none, no UI distinguishes this"}
```

**Write `was`, `does` and `proof` now, while the mechanism is in your
context.** One line each; they are the exact strings Phase 5 renders. Phase 5
has your ledger and not your reasoning, so a finding without them makes that
phase reconstruct it from the diff, which is where report phases lose most of
their turns.

Each field has exactly one destination: `was`/`does`/`commit` become one
*Fixed & pushed* bullet, `proof` its parenthetical, `sev` decides whether it
is a blocker, and `surface` is what the browser phase owes a scenario for.
Under `Tests: ci-only` add `ci_red: <job url>`, and on a security finding
`"lens": "security"` (both below).

## Phase 1: review, in depth

**A correctness finding does not exist until a test reproduces it.** Anything
you cannot make fail is dropped, not downgraded to a "consideration".

Read the instruction files `RUN.md` lists before the diff. Scope is the whole
diff (`gh pr diff <n>`). Cover each lens below, one sub-agent each, in
parallel:

- **correctness**: logic, edge cases, error paths, async and concurrency,
  N+1 queries, state that changes over time (pays then cancels, edited after
  use, runs twice, fails halfway).
- **contracts, both directions, proven by enumeration, not by tests.** Backend
  tests assert the response and frontend tests mock it, so the hand-off is
  invisible to CI. *Producer → consumer:* for every new or changed route,
  response field, enum value, event type and terminal error state, name the
  consumer `file:line` (the profile's Contracts section says where consumers
  live). No caller anywhere means dead on arrival, and a field in a client
  model that nothing reads is the same defect one layer in. *Consumer →
  producer:* trace every new control's click to a real endpoint; flag handlers
  that only set local state, forms omitting a field the backend requires, and
  success paths that ignore error, empty and loading. Multipliers: a new enum
  value obliges every branch site over it (dropdown, badge, form, validator,
  translation key, status map), and each independent consumer of a stream must
  handle a new event separately.
- **parity**: if the profile names parallel surfaces (two runtimes for one
  feature, a UI and an API or agent tool that must offer the same actions),
  say for each changed behaviour whether the counterpart (a) shares the code,
  (b) needs the same change, or (c) does not apply, with a reason. "The issue
  only mentioned one" and "the tests pass" are not reasons: each surface has
  its own tests, so a missing surface has no failing test to notice. Where the
  counterpart is callable (an API route, a CLI, a tool endpoint), prove it by
  calling it; its presence in the diff is not proof.
- **grain**: does new code match the nearest existing example's shape,
  location and naming (the profile's exemplars); is there a new second
  convention; a layer-boundary violation (the profile's layer rules); a
  legacy area being extended; duplication of a helper that already exists.
  Core rule: mirror the nearest existing example, and write the smallest change
  that fully solves the problem. (Optional deeper reference:
  https://github.com/LivinTribunal/grain-skill.)
- **component grain (frontend)**: for every UI primitive the diff renders **or
  encloses** (table, dialog, form field, button, badge, tabs, pagination, empty
  state, toast), name the app's canonical component for it and say whether this
  code uses it. A local reimplementation is a finding unless the PR argues for
  it. **Scope is the component the change lives in, not just the changed
  lines.** Prove it by enumeration: grep the canonical import and count how
  many places use it against this one. This is its own lens because a one-line
  change inside a hand-rolled table reads as perfectly in-grain when you look
  only at the diff; several reviewers and a full browser run can pass a bespoke
  table that a human rejects in one line, especially when the bespoke
  component's own docstring asserts the deviation as a decision.
- **security and tenancy**: two parts, done by one sub-agent.
  *By hand, always:* permission checks on every new handler, ownership checks
  on every request-supplied id, quota or billing gates on creates, untrusted
  input reaching code execution, the network or another tenant's data. Apply
  the profile's Architecture security rules.
  *With the `security-audit` skill, when it is installed:* its diff review, as
  described in *The security diff review* below.
- **tests**: does the PR's own test suite cover the branches it changed.
- **cuts**: what in the diff is over-engineered and should be deleted.

A path that hits a row in the profile's Risk table gets every lens, and its
"Needs" column becomes a line in the comment's *Needs a human* when it asks
for a human.

**No sampling.** Every changed file lands in some sub-agent's brief. On a large
diff, split by directory and add sub-agents; never review "the interesting
parts".

Each sub-agent returns: finding, `file:line`, the failing test or runnable
repro, severity. Kill anything unproven.

### The security diff review

Optional. It needs Cloudflare's `security-audit` skill
(https://github.com/cloudflare/security-audit-skill) and Node.js 18+. If the
skill is missing, the security lens is its by-hand part alone: return `security
diff review: not installed` and carry on.

`SA` is the directory of the installed skill, usually next to `pr-check`.
Follow `$SA/DIFF-REVIEW.md`, the part about an agent that runs the mode inside
its own session, from the run's worktree, with these settings:

1. Set `OUT=<evidence dir>/security`. Build the packet against the PR head as
   pushed, not `HEAD`, because fix agents commit locally while you read:

   ```bash
   node "$SA/diff-review/build-packet.cjs" --base origin/<base> \
     --head "$(gh pr view <n> --json headRefOid -q .headRefOid)" \
     --out "$OUT/review-packet.md" --meta "$OUT/review-meta.json"
   ```

   Exit 10 means the diff holds nothing to review (only docs, tests or
   lockfiles): write the status in step 4 and stop. Any other exit but 0 is
   `not completed`.
2. Follow the packet yourself as its reviewer, read-only and within its tool
   budget. Write the JSON reply to `$OUT/review-output.txt`.
3. Run the gate:

   ```bash
   node "$SA/diff-review/gate.cjs" --input "$OUT/review-output.txt" \
     --meta "$OUT/review-meta.json" --repo . --fail-on medium \
     --markdown "$OUT/review-comment.md" --json "$OUT/review-result.json"
   ```

   Exit 0 and 1 both mean the review ran, 2 that it did not complete, and 4
   that it read only part of the change. Skip the skill's optional second
   check: the proof rule filters harder.
4. Write one line to `$OUT/STATUS`: `ran`, `nothing to review`, `not completed`
   or `partial: <files>`. Return it as the lens verdict. The last two are never
   "no findings". Phase 5 reads this file, because the gate writes no JSON when
   the review did not complete.

**A gate finding is a candidate, whatever its severity.** It meets the same
proof rule as every other lens's, and one you cannot reproduce is dropped. The
skill reads code and runs none of it, so its findings arrive unproven.

**A proven security finding is never fixed quietly**, whichever part found it.
Give it `"lens": "security"` in `FINDINGS.jsonl`, raise it in
`NEEDS-DECISION.md` at once (*Autonomy* rule 3 in `SKILL.md`), and fix it like
any other finding in the PR. Phase 5 lists it under *Needs a human* with its fix
sha. A vulnerability that was there before the PR goes in `NEEDS-DECISION.md`
only: a PR comment would publish it before it is fixed.

### Dispatch the fix the moment the finding is proven

**Do not wait for the other lenses.** A proven finding is a complete brief;
hand it to a fix agent (or fix it yourself, or route it through the `architect`
skill if installed: https://github.com/LivinTribunal/architect-skill) and keep
the other reviewers running. Most findings are independent. The exceptions are
exactly three; everything else is fixed eagerly:

- **A file another agent already holds.** Keep a **claims ledger**: the files
  each in-flight fix agent will edit. A new finding on a claimed file does not
  get its own agent: hand it to the agent holding the file, or hold it until
  that agent returns. Two agents editing one file lose one of the edits.
- **Grain and cuts findings wait for the barrier.** Both restructure rather
  than repair: a move relocates code someone is fixing inside, and a deletion
  throws a fix away. Apply them after every correctness fix has landed, so the
  restructuring happens to the fixed code. A purely local grain finding (a
  name, a docstring, one misplaced import) is not restructuring; fix it
  eagerly.
- **A root cause already being fixed.** Key the ledger by **root cause**, not
  symptom; several lenses routinely reach one bug from several angles. A second
  report of a cause in flight becomes extra evidence on the existing fix, not a
  second agent.

Because fixes land mid-review, tell every reviewer: **a repro that
unexpectedly passes may mean a fix already landed.** Report it as "repro no
longer reproduces, suspect concurrent fix" and resolve it against the ledger.
Never silently drop a finding because its test went green, and never re-prove
one by reverting the fix.

Review and fix agents overlap, so watch the machine's load: the limits in
*Never run the whole suite locally* apply to fix agents as much as reviewers.

## Phase 2: fix everything

Every surviving finding gets fixed. Most were dispatched during Phase 1; this
is where the deferred set lands and the whole is reconciled. Nothing is "noted
for follow-up" unless it is outside the PR's scope (below).

Reconcile before you hand over for the push:

- Every ledger entry has a fix agent that **returned**, and its regression test
  is present and passing (or, under `ci-only`, committed and shown red by CI).
- The deferred grain and cuts findings are applied now, against the fixed tree,
  and re-checked. A cut that deleted code a fix added means one of the two was
  wrong; decide which.
- Every file a reviewer refused to restore (the hash guard) is accounted for:
  either the fix is intact and the mutation was never needed, or the reviewer
  re-runs.

Fix rules:

- One fix agent per finding or tight cluster, briefed with the finding, the
  repro, and the conventions it must match.
- The regression test comes **with** the fix and must fail before it.
- Run the profile's scoped tests for what you touched and keep the real output
  in the evidence dir. "Verified by reading" is not verification. Lint, format
  and typecheck run on every touched file regardless of `Tests`.
- Re-run the relevant scoped suites once at the end; fixes interact.
- Commit one coherent fix per commit, in the profile's commit style (default:
  match the base branch's last 20 commits). Do not push.
- **Scope on someone else's PR:** fix proven correctness bugs inside what the
  PR changes. Never redesign the author's approach, never implement a finding
  you would call non-blocking. Everything else becomes a follow-up row with
  `file:line`.

If a finding cannot be fixed without a product decision, that is rule 1:
write `NEEDS-DECISION.md` and carry on with the rest.

### `Tests: ci-only`: every failing test lands before any fix

When `RUN.md` says `ci-only`, CI is the only place a test can be seen failing,
so the commit order is the proof:

1. Write the regression test for **every** proven finding, with no fix.
2. Commit them all in one commit and push it (the one push a phase before
   Phase 3 makes), then record the CI job that shows each test red as `ci_red`
   in `FINDINGS.jsonl`. Wait only on the test job, in the foreground, not the
   whole workflow.
3. Then commit the fixes, one per root cause.

A test CI shows green before its fix is unproven: drop the finding, or rewrite
the test until it fails for the stated reason. Interleaving test and fix
commits and pushing once leaves CI no commit where any test is red, so none of
those findings has proof. Reviewers still prove a finding with a reproduction
that needs no test runner (a script against the app's API, a static read cited
`file:line`); the CI red proves the test itself is right.

### Never run the whole suite locally: that is CI's job

Run the **scoped paths your change touches**, plus the suites that import them.
Never the profile's full-suite command, never a test runner with no path. CI
runs the full suite on clean machines on every push; locally it buys nothing CI
will not tell you, and it is the single largest source of load. If you cannot
tell what is in scope, re-read the diff rather than running everything.

When two full suites ran at once on one machine, load and swap spiked and every
browser step in a third run died on tool timeouts, corrupting evidence that had
to be gathered again.

Limits on every local run:

- Cap parallel test workers at about 3 (`pytest -n 3`, `vitest
  --maxWorkers=3`, `jest --maxWorkers=3`). Runner defaults are one worker per
  core.
- Check `uptime` first; if the 1-minute load is far above the core count, wait
  rather than add to it.
- Never run a suite while a browser check is driving on the same machine.

### Try to disprove every bug before you present it

**No `app:` or `dep:` entry reaches the user until you have actively tried to
kill it.** Not a re-read: an attempt to make the bug not be a bug. This is the
bar correctness findings already meet, applied to the ones you stumbled into
outside the diff, where it is easy to skip.

Two questions, in order:

1. **Is the mechanism real?** Does the code do what you think, executed, not
   inferred? Run the functions, print the bytes, call the endpoint.
2. **Does it reach anything?** Find the consumer and check whether something
   already makes it inert: a validator upstream, a guard downstream, a
   constraint on the input, a framework that already escapes what you think is
   unescaped. A defect with no reachable path is a consistency gap, not a
   vulnerability. Both may be worth filing; they are not the same ticket.

**The failure mode is stopping at step 1.** "These two implementations differ"
is a finding about code; whether the difference does anything decides
severity. Example: two CSV formula neutralizers disagreed on most test
payloads, which read as an injection hole, until step 2 asked which leading
characters a spreadsheet actually evaluates. Every payload where they
disagreed was one no spreadsheet evaluates. Real divergence, no exploit path:
a cosmetic gap, not the P1 it first looked like.

That drop was earned because step 2 was **executed** and came back negative. "I
did not check reachability" is a different answer: a `P2` carrying the words
"unproven reachability".

**This step is where the issue body comes from.** A candidate that survives
arrives with its mechanism, its reach, its blast radius and a defensible
severity: that is the ticket, already written. One that dies costs ten minutes
and saves a bogus ticket.

Record the attempt either way. When a bug survives, say **what you could not
rule out**; that sentence sets severity and stops the next person redoing your
work. When a premise depends on behaviour you cannot execute here (a
spreadsheet, a browser quirk, a third-party provider), name it as unsettled.
**Never promote an unsettled premise to a defect, and never quietly drop the
finding either**; say which way it would break.

If a check turns something you already reported into a false positive, **say
so plainly and retract it** in the notebook. A withdrawn finding costs one
line; one left standing costs the reader trust in every other row.
