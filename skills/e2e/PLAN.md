# e2e: the plan and the results

`plan.json` is written and frozen before the first browser action.
`results.json` is written while driving, one entry per scenario as it
finishes. `scripts/e2e-check.py` reads both and the frames.

## plan.json

```json
{
  "pr": 123,
  "head_sha": "<sha the app was booted from>",
  "base_url": "http://localhost:3000",
  "console_noise": [],
  "required_lenses": [],
  "seed": [
    {"what": "a project with two members", "via": "profile"},
    {"what": "an archived project", "via": "api", "reason": "the profile's seed creates no archived state; POST /projects then PATCH status"}
  ],
  "coverage": {
    "happy-path":        {"status": "covered", "scenarios": ["rename-saves"]},
    "error-state":       {"status": "covered", "scenarios": ["rename-too-long"]},
    "empty-state":       {"status": "n/a",     "reason": "diff adds no list surface"},
    "permission-denied": {"status": "blocked", "reason": "the profile's login has one role; a read-only account is not available"},
    "second-actor":      {"status": "n/a",     "reason": "rename is not per-user state"},
    "multi-consumer":    {"status": "covered", "scenarios": ["rename-saves", "rename-shows-in-sidebar"]},
    "parallel-surface":  {"status": "n/a",     "reason": "profile lists no parallel surface for projects"}
  },
  "scenarios": [
    {
      "id": "rename-saves",
      "proves": "renaming a project persists after reload (the bug in the linked issue)",
      "steps": ["open /projects/<id>/settings", "change the name", "save", "reload"],
      "expected": "the header shows the new name after reload",
      "frames": [
        {"name": "before", "shows": "settings form with the old name"},
        {"name": "after",  "shows": "header with the new name after reload"}
      ]
    }
  ]
}
```

Fields the checker enforces:

- `scenarios[]`: unique `id` (letters, digits, `.`, `_`, `-`), `proves`,
  `steps` (non-empty), `expected`, and `frames` (names, or
  `{"name", "shows"}`). Each frame is the file
  `shot-<id>-<name>.png` in the evidence dir.
- `coverage`: every lens below, plus any in `required_lenses`, gets
  `covered` with scenario ids that exist in the plan, or `n/a` / `blocked`
  with a reason.
- `seed`: a list (`[]` when the run creates nothing). Each entry has `what`
  and `via`; any `via` other than `profile` (the profile's own Seed data
  steps) needs a `reason`. A dashboard action that no seed route can do is
  itself worth reporting.
- `console_noise`: extra substrings (or `/regex/`) for console messages this
  run may ignore, on top of the profile's standing noise. Frozen with the
  plan, so a waiver cannot be added after seeing the failure without a
  visible re-freeze. Keep it empty unless you know before driving.
- `head_sha`: the head the plan was written for. Informational; each result
  records the head it was actually driven on.

`required_lenses` holds lenses the profile's `### e2e` notes add (for example
a provider matrix when the repo branches on model provider).

## results.json

```json
{
  "head_sha": "<the latest head driven>",
  "console_checked": true,
  "scenarios": [
    {
      "id": "rename-saves",
      "status": "pass",
      "observed": "heading \"Quarterly plan v2\" (snapshot after reload)",
      "console_errors": [],
      "head_sha": "<sha this scenario was driven on>"
    },
    {
      "id": "rename-too-long",
      "status": "fail",
      "observed": "form saved silently; header shows the 300-character name, no error text",
      "console_errors": ["Error: 422 Unprocessable Entity"]
    }
  ]
}
```

- `status`: `pass`, `fail` or `blocked`. `blocked` needs `reason`; `pass` and
  `fail` need `observed`, quoted from the page (a snapshot line, a visible
  string), not a paraphrase.
- `console_checked: true` only after you called `browser_console_messages` in
  every scenario. Without it the checker fails the run: "no console errors"
  is unsupported if nobody looked.
- `console_errors`: every error-level message seen in that scenario, verbatim.
  The checker drops those that match the profile's standing noise or the
  plan's `console_noise`; any left fails the scenario.

- `head_sha` per scenario: after a re-drive on a new head, the scenarios
  that were re-driven carry the new SHA and the rest keep theirs. The
  checker prints it on each scenario's line.

Verdict: FAIL if any check or scenario fails; else BLOCKED if any scenario is
blocked; else PASS. Things you know up front cannot be staged belong in a
`blocked` coverage lens, not in a scenario, so the run can still pass on what
it did drive.

## The coverage lenses

**Do not derive the scenario list and hope it was complete.** Runs told to
"cover error and empty states" still ship happy-path-plus-one, and nobody
notices, because a scenario never declared leaves no trace. Enumeration
works: every lens gets an explicit disposition, and the checker refuses
silence.

| Lens | What it means | Why it is on the list |
|---|---|---|
| `happy-path` | the changed behaviour working | the baseline |
| `error-state` | denial, failure, terminal states | a denial that re-prompts forever looks like success |
| `empty-state` | nothing-yet, no-results rendering | first-run and zero-row paths are rarely exercised |
| `permission-denied` | a lower role on new or changed endpoints | a low role reaching a new endpoint is a recurring finding |
| `second-actor` | another user or tenant is unaffected | per-user features claim isolation; nobody checks it |
| `multi-consumer` | every renderer or poller of a changed event or field | a new event mapped in one consumer and not the other |
| `parallel-surface` | the profile's parallel surfaces | two code paths for one feature; one gets the change |

**`blocked` is an honourable outcome.** Some things cannot be driven
unattended: a second logged-in user, a role the profile provides no account
for, a third-party consent screen, anything in the profile's "Cannot be
staged locally". Say so, say what you tried, move on. Not acceptable: quietly
dropping a lens, or marking it covered by a scenario that only grazes it.

`n/a` means the diff cannot reach that lens; `blocked` means it can and you
could not. Never use `n/a` to make a `blocked` disappear.

## Deriving scenarios from the diff

**Every touched surface gets driven.** Map each changed path to the screen
that shows its effect. The profile's `### e2e` notes may carry that map; the
Architecture and Contracts sections help otherwise. If you cannot find the
surface for a change, say where you looked; never downgrade it to "backend
only, no UI".

**Walk the backend-to-frontend contract both ways.** It is the best scenario
generator there is, because every unmatched item is either a missing scenario
or a bug, and CI catches neither direction: backend tests assert the
response, frontend tests mock it.

- **Backend to frontend, does it surface?** For every route, response field,
  enum value, event type and terminal error state the diff adds or changes,
  find the consumer (client service, query hook, component, server-side
  handler; the profile's Contracts says where they live). That consumer's
  screen is a scenario. An endpoint with no caller anywhere is dead on
  arrival: report it as a finding, do not skip it.
- **Frontend to backend, is it connected?** For every new control, trace the
  click to a real endpoint, then drive it and watch the network
  (`browser_network_requests`). This catches what a frame alone cannot:
  handlers that only set local state, forms that omit a field the backend
  gates on, success paths that ignore error, empty and loading states,
  optimistic updates never reconciled.

**Drive the non-happy states.** Error, empty and loading are where the
hand-off breaks, and they are cheap to force: an empty workspace, a revoked
permission, an invalid input, a stopped backend mid-request.

**Two multipliers:**

- A new enum or union variant obliges every branch site: dropdown, badge,
  form, validator, translation, event map. Each is a scenario; one falling
  through to a default or rendering blank is a bug you can photograph.
- Several independent consumers of one stream each map events separately.
  Grep for all of them and drive each; do not assume the list is complete.

Where a review (`review-proof`, `pr-check`) already named a consumer by
enumeration, drive that consumer: static review proves it by listing, this
skill proves it empirically.

**Parallel surfaces.** If the profile lists surfaces that must change
together and the diff touches either, drive both and frame each. State per
changed behaviour whether the counterpart already shares the code, needs the
same change, or does not apply, with the reason. Watch for the silent
failure: a surface that drops the feature without raising. Nothing errors;
the frame just lacks the thing, which is why you compare the two side by
side.

**Keep the matrix sane.** When two axes multiply (surfaces times variants),
split them by what each proves: run the full variant set on the surface the
diff touches most, and one run on each other surface to prove the feature
arrives there. Cut by surface, never by variant, and say in the report what
you cut.

**Output that varies run to run** (a model's answer, anything
nondeterministic) is scored k of N, never one draw. Declare N (3 unless a run
costs real money) and the pass condition in the scenario's `expected` before
driving, one frame per draw (`draw1`, `draw2`, `draw3`), and record `k/N` in
`observed`. A re-drive for a harness reason adds draws; it does not replace
one.

**Model-backed paths** (if the repo has them): use the cheapest model tier
that exercises the same code branch; this is a wiring test, not a quality
test. A missing provider key is a `blocked` gap, never a silently dropped
variant.
