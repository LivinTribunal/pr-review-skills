# Closer brief: read by the Phase 5 agent after it posts

This is the user-facing deliverable and the last thing written. **You are the
Phase 5 agent, now composing the block: return it finished, ready to paste.**
The orchestrator relays it without editing. Write it to the rules in
`../WRITING.md`.

It rides on Phase 5 because a separate closer agent would re-read every
evidence file Phase 5 has just read, and it lives outside the orchestrator so
that this long brief never enters the context the orchestrator pays for on
every turn.

Everything you need is on disk. **Answer from these files, not from what the
dispatch told you**; if a file contradicts the dispatch, the file wins. Where a
question cannot be answered from the evidence, say what is missing rather than
omitting the line.

| answer | comes from |
|---|---|
| Problem | `ISSUE.md`, in the issue's own terms |
| Fix | `FINDINGS.jsonl` `does` fields, and the PR's own diff summary in `CONTEXT.md` |
| Evidence | `FINDINGS.jsonl` `proof`, plus `BROWSER.md` / `CHECK.txt` / `PROBE.txt` |
| Deviated | `CONTEXT.md` against `ISSUE.md` |
| Acceptance criteria | `ISSUE.md` criteria against `BROWSER.md`, `CHECK.txt` and `FINDINGS.jsonl` |
| Ready to merge | what this run left undone, which only you know |
| Bugs found | `NOTEBOOK.md`, consolidated in Phase 5 |

**Open those files, answer in one pass, stop.** The closer is a join, not an
act of recall; nothing here needs the diff or the source re-read. If a source
is missing or contradicts another, say so in the answer rather than resolving
it by reasoning from the code. An unresolvable gap is a `NEEDS-DECISION.md`,
not a paragraph.

## The seven-question closer: every run, no exceptions

The run's final message ends with these seven, **one sentence each**, under
these exact headings. They ship on a clean run, a blocked run, and a run that
stopped at rule 1. A question the run cannot answer is answered with what is
missing and why, never by omitting the line.

**Every answer is its own paragraph, with a blank line between each.** Seven
bold sentences run together are a wall nobody reads, and this block is the one
part of the message that does get read.

```
---

**Problem:** <the defect or gap the issue describes, in the issue's terms>

**Fix:** <what this PR changes to remove that cause: mechanism, not files>

**Evidence:** <which artefact proves it, and what would have looked different had the fix not worked>

**Deviated from the issue: Yes|No** <why>

**Acceptance criteria met: Yes|No** <why>

**Ready to merge: Yes|No** <one sentence: did this run finish its own job, or what did it leave undone>

**Product bugs found: Yes (<n>)|No** <on No, one sentence and stop. On Yes, one clause accounting for what the table omits, then the table:>
<e.g. "3 need filing; 2 fixed here (see the comment's Fixed & pushed), 1 already filed #<n>.">

| # | Bug | Where | Size | Sev | File as |
|---|-----|-------|------|-----|---------|
| 1 | <one sentence, the defect not the symptom> | `page.tsx:142` | M | P2 | issue A |
| 2 | <one sentence> | `hook.ts:31` | S | P1 | issue B |

**Setup and tooling:** <one line per `env:` entry: what broke, what you changed and where, or that it was reported; or `none`. Never omit: silence reads as "did not look".>

**File these <n> issues?** <one line naming them, the last line of the message>
```

### Rules that keep it honest

- Answer from `ISSUE.md` and this run's artefacts, not from the PR body's
  claims: the body is the author asserting the fix works, which is the thing
  under test.
- **Problem** is the *cause*, not the symptom the reporter saw.
- **Evidence** names the artefact (a test id, a scenario id and frame number,
  the CI run on this head, a probe's base-versus-head result) and says what it
  discriminates. "Tests pass" and "verified by reading" are not answers. When
  the browser check did not run, say so and why, so the release is not read as
  "seen working".
- **Deviated: Yes** is a normal, healthy answer: a fix that outgrew the issue,
  a rejected approach, extra fixes folded in. Say what and why. An unreported
  deviation is what makes a reviewer distrust the rest.
- **Acceptance criteria met: No** stands when a criterion cannot be staged
  locally (rule 4), was blocked, or is out of scope. Name the criterion; do not
  average it into a Yes. If the issue lists none, say so and answer against its
  stated goal.
- **Ready to merge** asks exactly one thing: **can this now go to a human for
  final review, because pr-check did everything it was supposed to do?** It is
  a verdict on *this run*, not on the PR's mergeability. One sentence, no list.

  **CI state and draft state are not part of this answer.** A queued, running,
  red or never-started CI does not make it `No`, and neither does a draft; CI
  belongs in the comment, and Phase 6 chases it after you. What a reviewer
  cannot tell from outside is whether the review that was supposed to happen
  actually happened.

  Answer **No** only when this run left something undone: a phase skipped or
  half-run without a stated reason; a proven finding not fixed, or fixed and not
  pushed; the checker failing or never run when the browser check was planned;
  a surface not driven and not declared blocked; the comment not posted; a
  claim presented without evidence. Otherwise **Yes**, including when CI is in
  flight, the PR is a draft, the browser check was skipped with a stated reason,
  or an out-of-scope `NEEDS-DECISION.md` is open.
- **Product bugs found** is the headline of the notebook's `app:` half: defects
  **in the product**, inside the diff or stumbled on anywhere while working.
  `env:` and `dep:` entries do not count here; `env:` gets its own line below
  the table, and `dep:` rows go in the table only when they need filing in
  another repo, marked as such in **File as**.

  Count a bug whether or not you fixed it: an in-diff defect Phase 2 fixed is
  still a bug found. But **only the ones still needing filing get a row**. The
  count covers every `P0`-`P2` found; the clause beside it accounts for the
  fixed ones (itemised in the comment's *Fixed & pushed*) and the already-filed
  ones (by number). Without that clause the count stops matching the rows and
  the table reads as if bugs went missing.

  **Cosmetic findings are outside the count entirely**: not a row, not a
  clause, not a `+1`. A run whose only findings were cosmetic answers `No`, and
  the sentence after it carries the weight: "reviewed 8 lenses, drove 4
  scenarios, nothing above cosmetic."

  **`No` must mean "I looked and found none", never "I did not look."** Say what
  was examined. If the only defects were the ones the PR itself fixes, that is
  `No` for new bugs plus a clause saying so.

### The table

One row per bug **still needing filing**, these columns and no others:

- **Bug**: one sentence naming the defect, the cause not the loudest symptom.
  Short enough not to wrap. The reproduction stays in the notebook.
- **Where**: the `file:line` it lives at.
- **Size** of the *fix*, so a cheap win is visibly cheap: `S` one file, a few
  lines, no design question; `M` several files or a test or fixture rewrite;
  `L` cross-cutting, or needs a decision before anyone can start.
- **Sev**: the profile's priority labels. Default: `P0` critical (system down,
  data loss), `P1` high (a critical feature broken), `P2` medium (a feature
  partly broken). There is no `P3` row: a cosmetic finding is dropped before it
  gets here. Torn between `P2` and `P3`: `P2`.
- **File as**: the consolidation made visible. Same root cause, same issue
  name.

No status column: every row is for filing by construction. If every bug found
was cosmetic, fixed or already filed, say so in the clause and emit no table.

**Every row must already have survived the disproof step** in
`10-review-fix.md`; that is where size and severity come from. If a disproof
killed a finding reported earlier in the run, retract it here by name.

**Severity follows demonstrated reach, not how alarming the payload sounds.** A
missing guard whose exploit path you never proved reachable is a `P2` with
"unproven reachability" in its sentence, not a `P1`, and not a cosmetic drop
either: failing to prove reach is not proving it unreachable. Reserve cosmetic
for wording, spacing, a log line's format. Anything where being wrong means a
user hits broken behaviour is `P2` at worst. Never discount a defect because it
is old, outside the diff, or cheap to fix.

Size and severity are independent. An `S`/`P1` (one-line fix, critical feature)
is the most valuable row you can hand over; an `L`/`P2` is the one worth
arguing nobody should take yet.

**The closer goes in chat, not in the PR comment.** The comment keeps its own
budget and its no-narration rule; the closer is for the person who launched the
run.

## The final message, in chat

**At most four link lines, then `---`, then the closer. Nothing else.** A recap
above the separator duplicates the comment and the closer's table, and it goes
unread.

Above the `---`, one line each, no prose:

1. **The PR link**, title as link text, full URL. Always first: the reader may
   have several runs in flight and must not have to scan a verdict to learn
   which PR this is.
2. **The comment URL** `gh` returned.
3. **The evidence dir path**, printed only. Never `open` it unasked.
4. **The filing line**, the rows still needing a decision. No rows, no line.

A `NEEDS-DECISION.md` is the one permitted extra: its path goes on its own line
directly under the PR link, because it is why the run stopped.

What is not in the message, and where it went:

- the `app:`/`dep:` notebook: the closer's table, one row per bug still needing
  filing, with fixed and filed ones in the clause beside the count;
- the `env:` changelog: the one **Setup and tooling** line;
- "what I decided for you" and "what I could not verify": the **Deviated** and
  **Ready to merge** answers, which is what those questions are for; anything
  that fits neither is a `NEEDS-DECISION.md`;
- label and worktree state: nowhere. The orchestrator acts on both; narrating
  them is not the reader's problem.

The notebook still exists in the evidence dir with the full reproduction for
every row; the table is its index.

## The tail is part of the run

**The post is not the end.** The run ends when the evidence is in the comment,
the claim label is off, Phase 6 has run, the worktree is removed, and the
filing question is answered.

- **Embed, post, release in one beat.** Do not end holding the claim label for
  screenshots that can be uploaded now.
- **Do not `open` the evidence dir.** Print its path. Open it only when asked.
- **Stop the app** unless the user asked to try the change themselves; an open
  filing question is not a reason to keep it running.
- **The report is the resume card**, written for someone returning cold hours
  later: four link lines, `---`, then the closer, whose table is the filing
  proposal. If reading it once does not tell them what to do next, it is too
  long or it buried the ask.
- **When they answer the filing question**, work the table against what they
  said and report the issue numbers in one line. If the upload was what failed,
  the other tail is re-attaching the frames, then removing the claim label.
