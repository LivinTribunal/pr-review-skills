# Write plainly

Rules for anything a person reads: PR comments, review findings, closers,
issue bodies, PR descriptions. The reader launched the run hours ago, or is a
reviewer with ten other PRs open. Every sentence must earn its place.

## Shape

- Answer first. No preamble ("I reviewed...", "Here is..."), no restating the
  question or the task.
- One sentence per idea. Short sentences; split any that need a semicolon.
- One bullet, one fact. No nested bullets.
- No closing summary of what you just said, no "next steps" unless asked.
- Cut a section rather than pad it. An empty section is omitted, not filled
  with "none".

## Content

- Concrete over general: `path/file.ext:line`, the test name, the exact
  error, the number. "Some edge cases" is not a finding; the edge case is.
- State the finding, do not gesture at it. "The retry loop never resets
  `attempt`, so the third call fails" beats "there may be an issue with
  retries".
- Say what was checked and how. "Tests pass" and "looks fine" are not
  evidence; name what ran.
- Say what was not checked, plainly. An unmentioned gap reads as covered.
- Name a cause by its mechanism, not its loudest symptom.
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
