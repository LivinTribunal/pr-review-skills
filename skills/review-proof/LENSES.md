# review-proof: the correctness lenses

Phase 1 detail. `SKILL.md` says when each lens runs and how its findings are
dispatched; this file says what each lens looks for.

Two kinds of lens:

- **Proof lenses** (a, b, c and the addenda) produce findings that go to
  Phase 2 and must reproduce as a failing test or runnable repro.
- **Enumeration lenses** produce findings proven by listing what is missing:
  the consumer, the locale file, the counterpart line. They join the proven
  set directly and never go to a worktree agent.

## a. Bug scan

Read only the diff and shallow-scan for real bugs. Large bugs only; skip
nitpicks and likely false positives.

## b. Context lens

Read the surroundings of the modified code and flag changes that contradict
them:

- the `git blame` and log of the modified lines: bugs that only show up
  against that history (a guard someone added on purpose, now removed);
- earlier PRs that touched these files: review comments there that still
  apply;
- comments and docstrings in the modified files: changes that contradict
  documented guidance.

## c. Integration contract

For every new or changed call into a collaborator the diff does not itself
define (a backend, repository, service, queue, external client), open the
**callee** and check the new code's assumptions hold. Two questions:

1. **Is this the right collaborator?** Trace the real wiring (the factory,
   selector, dependency-injection binding or registry that decides which
   implementation runs on this path) and confirm the code integrates against
   the one the system actually uses, not a plausible-looking sibling.
2. **Does the callee behave as assumed?** Read its lifecycle and side
   effects. Does it delete, overwrite, expire, require registration, sync,
   dedupe? Flag code that works locally but whose result the callee will
   silently drop, relocate, or never surface to the real consumer.

This is the lens for bugs that do not crash: wrong collaborator and broken
integration assumption.

### Shared-state addendum

Mandatory whenever the diff introduces or touches a cache, singleton,
memoized accessor, module-level client, or any state meant to outlive one
request. Lens c answers two questions explicitly, with the wiring open in
front of it, never from the code's comments:

1. **Lifetime.** Trace the constructor, factory or injection chain that builds
   the owner, and confirm the state actually survives across requests. If the
   framework rebuilds the owning object per request, an instance attribute on
   it is per-request state, whatever the comment claims.
2. **Concurrency.** Walk the cold, expired and first-use path under N
   concurrent callers. Is there a lock or single-flight guard? Can a herd
   stampede the backing endpoint, interleave a check-then-act, or publish
   partial state?

Both failure modes are cheap to prove (a counting fake, a local server), so
never drop them as "minor" before the proof step.

### Async-boundary addendum

Mandatory whenever the diff adds or changes a call that offloads a function
to a thread or executor from async code (`asyncio.to_thread(fn, ...)`,
`loop.run_in_executor(None, fn)`, or the language's equivalent). Open the
definition of `fn`. If it is itself async (a coroutine function), this is a
live bug, not a nitpick: the body never runs on the loop and is never
awaited, and the caller gets an unawaited coroutine where it expected the
result. Flag it at bug-scan severity. The same family: an async function
called without `await`, a sync blocking call inside an async handler on a hot
path.

## Enumeration lenses

### i18n parity

Runs when the repo has translation files (the profile's `### review-proof`
notes may name the directory and locales; otherwise find them). If the diff
adds, renames or changes a user-facing translation key, or adds a
translation call bound to a key not yet present everywhere, the key must
exist in **every** locale, not just the source one. Enumerate the locale
directories that actually exist; never trust a hard-coded list. A key missing
from any locale is a defect: the UI silently falls back to the source
language for every user of that locale.

Proven by enumeration: list each locale file that lacks the key. The fix is
to backfill every locale with the repo's own translation tooling, never to
ship a source-only key. Code paths the profile exempts (for example an
embedded bundle that must not load the i18n library) are skipped.

### Contract: does the backend reach a user?

A feature is not shipped when the API returns it; it is shipped when a person
can reach it. Run this in both directions. Neither is caught by tests:
backend tests assert the response and frontend tests mock it. The profile's
Contracts section names where producers and consumers live.

**Backend to frontend: does it surface?** For every route, response field,
enum value, event type and terminal error state the diff adds or changes,
name the **consumer** (`file:line`): the client service, query hook,
component or server-side handler that reads it. Search the whole client tree,
including bare `fetch(` calls and server-side route handlers. An endpoint with
no caller anywhere is dead on arrival; report it even when the PR body calls
it required. A field declared in a client type but read by no component is
the same defect one layer in.

**Frontend to backend: is it connected?** For every new UI affordance, trace
the click to a real endpoint. Flag handlers that only set local state; forms
that omit a field the backend gates behaviour on (a capability flag the UI
never sends is a feature silently off); success paths that ignore the
backend's error, empty and loading states; optimistic updates with no
reconciliation.

Two multipliers:

- **Enum and union additions.** A new variant obliges every place that
  branches on that type (dropdown, badge or label, form, validator,
  translation key, event map) to handle it. Enumerate the branch sites; one
  falling through to a default or rendering blank is a finding.
- **Multiple independent consumers.** Where several pollers or renderers
  consume the same stream, a new event must be mapped in each. Grep for all
  of them; do not assume the profile's list is complete.

Cite the missing consumer, or the branch site that ignores the new variant.

### Parallel surfaces

Runs when the profile's Contracts section lists parallel surfaces that must
change together (two runtimes for one feature, a web and a mobile client, a
REST and an RPC entry point, an API and the tool layer that wraps it). A
change landing on only one is a common way a feature ships half-working, and
it passes CI because the untouched surface has its own passing tests.

If the diff changes runtime behaviour, an event contract, an identity or
permission input, or rendering on **either** side, open the counterpart and
state per changed behaviour whether it (a) already shares the code, (b) needs
the same change and does not have it, or (c) legitimately does not apply,
with the reason. "The PR only mentions one" is not reason (c); neither is
"the tests pass". Name the counterpart file and the line that would have to
change. A surface that silently drops the feature (a broad `except`, an empty
list, an event its consumer does not map) is a real defect even though
nothing raises.

### Security and access rules

Runs when the profile's Architecture section lists security rules a reviewer
must check (permission checks on every new endpoint, tenant isolation in
queries, ownership checks on client-supplied ids, credit or quota checks on
creates, escaping of untrusted content). For each new or changed entry point
in the diff, check each listed rule and cite the line that satisfies it or
the place it is missing. A missing check that can be shown with a request is
a behavioural finding for Phase 2 (a test that calls as the wrong role or the
wrong tenant and gets data back); a missing check that is purely "the call is
not there" is proven by enumeration.

## Private-helper sweep (mandatory)

Enumerate **every** function the diff adds or changes whose name marks it
private (`_`-prefixed in Python, module-local in JS/TS, unexported in Go,
`private` elsewhere) and account for each by name in the Phase 1 output.
Nothing else covers them: no test calls them directly, no sibling contract
constrains their shape because the diff invented them, and they are where
the quiet failure modes live. Four questions each:

- **Reachable?** Who calls it, on which path? No caller: dead on arrival, a
  `delete:` for Phase 4.
- **One trivial caller?** A single call site plus a body that only forwards
  or renames is `yagni:` or `shrink:` for Phase 4. Phase 3 overrules when it
  matches a row of sibling helpers.
- **Swallows or flattens?** A bare `except`, an `or {}`, a `return None`
  standing for several distinct outcomes: does every caller tell those
  outcomes apart, or does one failure read as another? Highest yield of the
  four.
- **Already exists?** Grep for the transformation, not the concept. A private
  reimplementation of a public helper is a `duplicate:` for Phase 3.

Behavioural findings go to Phase 2; the rest route to Phases 3 and 4. The
enumeration is itself the deliverable: a Phase 1 that does not list the
diff's private helpers by name has not run this lens.

## Scope note against the linked issue

A judgement lens: it flags, never blocks, and never becomes a proven finding.
Read the diff back against the issue:

- **Out of scope.** Refactors, renames, reformatting, "while I'm here" fixes
  on files the issue did not require. A fix folded in from another root cause
  is fine when the PR body names it and says why it rode along; unannounced
  is the finding.
- **Under scope.** An acceptance criterion with no corresponding change, or
  one met at the API but not in the product (the contract lens is how this
  usually shows up).
- **Deviation.** The diff deliberately does something other than what the
  issue says. Say so, and check the PR body records it as deliberate.

Issues vary in quality, and a vague one is not a specification. Where the
issue is vague, or a deviation looks deliberate and sensible, say that and
leave the call to the human.
