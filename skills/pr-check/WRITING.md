# Write plainly

Rules for anything a person reads: PR comments, review findings, closers,
issue bodies, PR descriptions. The reader launched the run hours ago, or is a
reviewer with ten other PRs open. Every sentence must earn its place.

## Shape

Short comes from structure, never from deleting facts. A `file:line`, a
number, a blocking finding or a question the reader must answer is never cut
for length.

- Answer first. Line one is the verdict, the result, or the decision the
  reader must make. No preamble ("I reviewed...", "Here is..."), no restating
  the question or the task.
- The last line is the one thing waiting on the reader: a decision, a "go", a
  command to run. If nothing waits on them, stop when the answer stops. No
  closing summary of what you just said.
- Test: someone who reads only the first and last line knows what happened
  and what to do next. If not, rewrite those two lines.
- One sentence per idea. Short sentences; split any that need a semicolon.
- One bullet, one fact. No nested bullets. A paragraph that carries two
  findings becomes two lines.
- Numbered steps only for things the reader does. One action each, the fewest
  steps that work.
- At most 5 visible items per list, most important first. Blockers always
  show. The rest become one line ("4 minor findings left, ask to see them"),
  and they stay in the analysis.
- Side issues go in one "Separately:" line near the end, never mid-answer and
  never as the last line.
- A question for the reader never hides inside a bullet meant for someone
  else. A question that doesn't block the next step becomes a default they can
  override ("I'll rank by code reading unless you get the billing numbers").
- Work that spans several turns opens with one status line ("3 of 5 done.
  Next is the backfill."). Never on a one-turn answer, and never a recap.
- Cut a section rather than pad it. An empty section is omitted, not filled
  with "none".
- A template a skill prescribes decides which sections exist. These rules
  decide their order and what goes on the first and last line.

The answer-first, last-line, 5-item, side-issue and status-line rules adapt
[i-have-adhd](https://github.com/ayghri/i-have-adhd) (MIT).

## Content

- Concrete over general: `path/file.ext:line`, the test name, the exact
  error, the number. "Some edge cases" is not a finding; the edge case is.
- State the finding, do not gesture at it. "The retry loop never resets
  `attempt`, so the third call fails" beats "there may be an issue with
  retries".
- Say what was checked and how. "Tests pass" and "looks fine" are not
  evidence; name what ran.
- Say what was not checked, plainly. An unmentioned gap reads as covered.
- Name a cause by its mechanism, not its loudest symptom. Never name a cause
  the evidence doesn't show: say it is unsettled and name the check that would
  settle it. Keep a hedge that carries real uncertainty, and put a caveat next
  to the claim it qualifies.
- Grade on what you demonstrated. "Unproven reachability" is a fine phrase;
  an inflated severity is not.

## Words

- No hype or filler: robust, seamless, comprehensive, crucial, leverage,
  delve, ensure, notably, essentially, it's worth noting, a testament to.
- No hedging stacks ("it might potentially perhaps"). Pick one: it does, it
  does not, or it is unsettled and here is why.
- No praise and no apology. Not "great PR", not "sorry for the noise".
- No em dashes; use a colon, a comma or a full stop.
- No emoji.
- Plain verbs: "fixes", "moves", "drops", not "addresses", "facilitates".
- Write for a reader with only the PR page open: no local paths, run ids or
  private jargon they cannot resolve.

## Exempt

Evidence stays exactly as it is: `file:line`, scenario ids, test names, CI
run URLs, commit shas, command lines and quoted error text. Do not reword
them to fit these rules.

## Check before posting

Read it once as the reviewer. Delete every sentence they would skip. If the
ask (the decision, the command, the filing question) is not obvious in one
pass, move it up.
