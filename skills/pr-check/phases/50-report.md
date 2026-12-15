# Phase 5 brief: write the comment, post it, then write the closer

**Read `_contract.md` in this directory first, then `RUN.md` in the evidence
dir, then the profile's `### pr-check` notes.** Profile sections you use here:
Repo, PR workflow (screenshot upload, review bots), Issues (severity labels,
issue repo, filing rules).

Posting is the deliverable. Write `PR-COMMENT.md`, post it with its frames,
verify the posted body, then read `60-closer.md` in this directory and write
the closer. You are also the closer agent, because it reads the evidence files
you have just read.

Before writing anything a human reads, read `../WRITING.md`.

**You never touch the claim label.** The orchestrator owns it and removes it
after you return. Tell it whether it may, with one of the `frames embedded`
lines below.

Return: the comment URL, the `frames embedded` line, and the finished closer
block, which already carries the consolidated bug table.

## Post the comment, always

**A run that ends with an unposted `PR-COMMENT.md` has failed.** Write the file
and post it, in that order, unconditionally: when everything is clean, and when
an earlier pr-check comment exists (it covers an older head).

```bash
gh pr comment <n> --repo <owner>/<repo> --body-file <evidence dir>/PR-COMMENT.md
```

Capture the comment URL `gh` returns. If the post fails, retry and say so
loudly; never fall back to "ready to paste".

`gh pr comment`, never `gh pr edit`. The report is a comment: timestamped,
attributable, answerable, and it leaves the author's description intact.

### A blocked run still gets its comment, written here

A failed phase does not move the comment to the orchestrator. This phase runs
on a blocked run exactly as on a clean one, and the comment says plainly what
did not happen: which declared scenarios were never driven, the checker's
verdict or its absence, and the cause. Report `blocked`, never a pass, and
never drop a declared scenario from the table.

- **The evidence dir is unreadable or unwritable.** Write `PR-COMMENT.md` to the
  scratch dir and post from there with `--repo` (without it `gh` resolves the
  repo from the current directory). Report both paths.
- **Frames exist that you did not capture.** Open every frame before you attach
  it. A caption is evidence and needs checking like evidence: a frame can carry
  a banner naming versions the PR does not touch, or a model "answer" that only
  echoes a token the prompt already contained. Drop any frame whose caption
  you cannot confirm against the diff and the scenario.

## Screenshot evidence

**Never ask the user for image URLs.** Use the profile's Screenshot upload
method.

**If the method is `gh`'s `--attach` on `pr comment`** (check `gh pr comment
--help` for the flag), write `PR-COMMENT.md` with ordinary image references to
the **local filenames**, then post and attach in one command from inside the
evidence dir:

```bash
cd <evidence dir>       # references resolve against the current directory
gh pr comment <n> --repo <owner>/<repo> --body-file ./PR-COMMENT.md \
  --attach './shot-settings-empty.png#Settings page with no saved key' \
  --attach './shot-settings-saved.png#Key row after saving'
```

- References that resolve to an attached file are rewritten in place; anything
  attached but unreferenced is appended at the end. Run from the evidence dir
  or use absolute paths on both sides, or a shot silently lands at the bottom.
- `<file>#<alt text>` sets the alt text; make it say what the frame proves.
- Read the posted body back (`gh api repos/<owner>/<repo>/issues/comments/<id>
  --jq .body`) and confirm no `./shot-*.png` is left. A leftover local path
  renders as broken text for every reviewer.
- **An upload cannot be undone.** Attach on the real post only, never on a dry
  run or to test the flag.

**If the profile names another method**, follow it, then read the body back the
same way.

**If there is no method, or the upload fails, do not block and do not skip the
post.** Post the comment with the `### Evidence` section listing each frame by
number, caption and filename, marked "not uploaded". Say so in your return.

Local image references are the one local path allowed in a body, and only
because an upload rewrites them. Nothing else local belongs there.

### The claim label gate, reported by you

The orchestrator removes the claim label once the comment a reviewer reads
carries the evidence. **The gate is the evidence, not the phase.** Report one:

- `frames embedded: yes`: the posted body came back with uploaded image URLs.
- `frames embedded: no (upload failed)`: posted without them. The label stays
  until the orchestrator re-attaches (for `--attach`, `gh pr comment <n>
  --edit-last --attach ...`).
- `frames embedded: no (no upload method)`: frames listed by filename. The
  label comes off; the closer says the frames are local only.
- `frames embedded: no (nothing driven: <reason>)`: skipped, `--no-browser`, or
  rule 4. The label comes off, and the closer says no screenshots exist and
  why, so the release is not read as "verified in a browser".

## Format: dense, actionable, no narration

- **At most 120 words when clean, 300 with findings.** Headings count. Drop
  sections rather than pad.
- Plain `path/file.ext:line` references. **At most two permalinks** in the
  whole comment, for lines a human must open, in full-sha form
  (`https://github.com/<owner>/<repo>/blob/<full-sha>/<path>#L<a>-L<b>`;
  resolve the sha first, never inline a `$(...)` into the markdown).
- One bullet, one fact. No nested bullets, no blockquotes, no test-output
  dumps, no phase-by-phase narration, no attribution footer.
- The `### Evidence` section is exempt from the word budget. Spend the words
  there.

**Only two kinds of reference may appear: a git-tracked path, or an uploaded
image URL.** The evidence dir is untracked and lives on one machine, so a path
into it reads as evidence while pointing at a file nobody can open, which is
worse than omitting it. If an artefact matters, **state what it establishes**
("the same object with every signature parameter stripped returned 200"),
never "see `_audit/x.txt`". The same goes for run ids, session ledgers and temp
files. A reader with only the PR page open must be able to act on every line.

Sections, each omitted when empty:

```
## pr-check: PR #<N> · `<short-sha>`
**Verdict: <ship | blocked | needs a human>.** <one clause>

### Blocking merge
One bullet per blocker: what is red, where, the exact action to clear it.

### Needs a human
One bullet each: the risk, `file:line`, the decision or command needed.
Includes any Risk-table row whose "Needs" asks for a human, and every
`FINDINGS.jsonl` row with `"lens": "security"`, with its fix sha, so a person
reviews the fix.

### Fixed & pushed
One bullet per fix: `<short-sha>` what was wrong, what the fix does
(`file:line`), proof as a short parenthetical.

### Verified
One line: what came back clean, plus the executed-test evidence (this run, or
the CI run on this head). Then one line per scenario: surface, provider
branches driven, result. Name the coverage areas declared blocked and why.
If the browser check did not run: "Browser check not run: <reason from
BROWSER.md>." Probe results get one line: cases, base vs head, exit code.
If `security/STATUS` exists in the evidence dir, one line. For `ran`: "Security
diff review: <n> candidates, <p> proven", where <n> is `summary.findings` in
`security/review-result.json` and <p> counts the `"lens": "security"` rows. Any
other status is printed as it stands, never as a clean count.

### Follow-ups
One bullet each, out of this PR's scope: `file:line` and the one-line defect.

### Evidence
One lead-in sentence naming what is held constant across the frames (same
login, same data, one action in between). Then every frame, each with a
visible caption above it.
```

### Captions are visible text, not alt text

GitHub renders `![alt](url)` as a bare image and shows the alt text only when
the image fails to load. A section of `![...]()` lines reaches the reviewer as
unlabelled screenshots, and every word explaining them is invisible. Every
frame gets a bold, numbered caption line above it, and keeps its alt text for
screen readers:

```markdown
**4. Second account, after the renewal. This is the fix.** The warning is gone
here too; without the fix this frame would match frame 3.

![Second account clear after the same renewal](./shot-account2-after.png)
```

Number the frames so the closer can say "frame 2". Say what each proves against
its pair: "before" and "after" are evidence only when the reader can tell which
is which and what changed between them.

A clean run collapses to the header, `### Verified` and `### Evidence`.

## Assemble it once, from the ledger

Do not draft and then cut. Repetition across sections comes from writing prose
out of recall, and you are not doing that: every fact is already a field in
`FINDINGS.jsonl`, written by the phase that proved it, and each field has one
destination:

| field | renders as |
|---|---|
| `was`, `does`, `commit` | one *Fixed & pushed* bullet |
| `proof` | that bullet's parenthetical |
| `sev` | whether it is a *Blocking merge* row instead |
| `file`, `line` | the plain `file:line` reference |
| `surface` | the *Verified* scenario line, or its stated absence |
| `lens: security` | an extra *Needs a human* bullet: the risk and the fix sha |

Apart from a security row, one fact cannot reach two sections, so an echo is
prevented by the shape rather than removed afterwards. Render each row once, in
field order, and stop.

- **Do not re-read the diff, the tests or the source.** A missing or wrong field
  is a defect in the previous phase's ledger: say so in your return and render
  what you have. Reconstruction is what makes this phase expensive; on a
  two-file PR it can cost dozens of turns to write about a few dozen lines.
- **Do not iterate for the word budget.** Over budget means too many rows,
  which means consolidation upstream did not merge by root cause.

The one thing that gets a second look is the posted body, and that is a grep:
no local image path left.

## Consolidate the notebook before presenting it

A list of nine symptoms is not nine bugs, and it wastes the user's decision.
Merge entries that share a **root cause** into one, keeping the symptoms under
it as evidence: they make it reproducible and show its blast radius.

- Same root cause, different symptoms: **merge.** A half-created record and "the
  page posts and then spins forever" are one bug seen from two places.
- Same root cause, several distinct edits: **still merge.** "It would take three
  changes" describes the fix PR, not the issue count.
- Different causes: **keep separate**, even in one file. Note they are
  neighbours so they can be filed together; do not fuse them.
- **Different buckets never merge**, however alike they look: an `env:` bug you
  fix and a `dep:` bug you file have different owners.
- Unsure? Merge and say the row may cover two causes. An extra ticket costs the
  reader more than a slightly wide one.

Name each entry by its cause, not its loudest symptom; that is what makes it
searchable and what its fix will be titled.

**You file nothing.** `env:` entries are fixed or reported; `dep:` and `app:`
entries are presented in the closer, and the user decides.

### One bug, one issue: never propose slices

Propose **plain issues and nothing else.** No slices, epics, parent and child
issues, phased rollouts or "housekeeping" add-ons, and never describe an issue
as splittable. The reader wants to fix a thing in one go.

- **Merge anything that shares a root cause into one issue**, whatever its size.
- Keep two apart **only** when the roots differ, or one needs a decision the
  other does not. Say which in one line.
- Never invent a container issue. Related bugs that cannot share an issue go in
  N issues that cross-reference each other.
- An existing open issue that covers the root is a **comment on that issue**,
  not a new one. Say which issue and what you would add.

### Propose the final grouping, not a menu

Users spend more turns re-grouping a presented list (almost always merging it
further) than on any other part of the report. Do the merge first and present
the issues you would actually open.

- **Cosmetic (`P3`, or the profile's lowest priority) entries are dropped.** Not
  filed, not presented, not listed "for completeness". They stay in the
  notebook.
- `P0`-`P2` stay one per root cause. Severity is the only axis that overrides
  the root-cause rule, and only downward.
- **Dropping is not a way out of a hard call.** When torn between `P2` and
  `P3`, it is `P2`. A defect is not cosmetic because it is pre-existing, outside
  the diff, or cheap to fix; severity follows demonstrated reach.
- **Dup-check every candidate before it reaches the table** (open and closed,
  in the profile's issue repo). An already-filed bug is not a row; it goes in
  the clause beside the count as `already filed #<n>`, plus a comment there if
  this run is a fresh datapoint. Never present a row whose search you skipped.
- Ask **once, for the whole set**: "file these N?". On "yes" or "file them
  all", the orchestrator files every one in one go, following the profile's
  filing rules, and reports the numbers.

The gate stays: nothing is filed before an explicit yes. Users do decline, and a
wrongly filed issue costs more than a wrongly delayed one.
