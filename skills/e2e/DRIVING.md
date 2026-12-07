# e2e: driving the browser and handing over frames

## Frames are the deliverable

Frames are what a human looks at before approving. Snapshots, results and
console records corroborate them and keep the run honest. A run that ends
without a frame of the changed behaviour has not produced its output.

- **A frame must visibly contain what it proves.** Before saving, ask: could
  a reviewer who reads only the caption find the claim in this image? A full
  page where the change is a 200-pixel dialog proves nothing at a glance.
  Prefer one close-up per claim: an element screenshot (`element` plus its
  ref or selector) of the control, row or message.
- **Before and after** where the change is a transition: the state before the
  interaction, the state after it, and a close-up of the thing the PR
  changed. Declare both in the plan.
- **Captions.** Each declared frame has a `shows` line in the plan; the PR
  comment uses it as the image's alt text and caption. Write it as what is
  visible ("header with the new name after reload"), not what was done.
- **Absolute paths only**, `<evidence>/shot-<scenario>-<frame>.png`. A bare
  filename resolves against the MCP server's working directory, litters the
  repo, and the checker will not find it. If the screenshot tool refuses the
  path, the MCP server limits where it may write (its output dir or allowed
  roots): point that at the evidence dir rather than copying files around.
- **Pick the final name up front.** Never rename or edit a frame afterwards.
- **Distinct views.** Two byte-identical frames fail the check: the same
  view captured twice proves one thing, not two.
- **Below the fold.** A full-page capture can silently return only the
  viewport. To capture a section further down, take an element screenshot,
  which scrolls it into view. If the element crop is too tight to read, take
  the element shot as a scroll anchor (save it under `_audit/`) and then a
  viewport shot.
- **Prove disabled states in text.** A disabled control looks ambiguous in a
  frame. Quote the snapshot line that marks it disabled in `observed`.

## Corroboration

- `browser_snapshot` (the accessibility tree) is cheap text. Quote the actual
  rendered value you claim in `observed`.
- `browser_console_messages` once per scenario, at least. Record errors
  verbatim in `console_errors`.
- `browser_network_requests` when the scenario is about a control reaching
  an endpoint: quote the method, path and status.
- Read state back through the API or CLI when a frame alone is ambiguous (a
  saved value, a row count).
- Navigate only to the profile's App URL and the origins the change really
  uses. A page from somewhere else is not evidence about this app.

Corroboration files the MCP writes on its own (snapshots, logs, traces) go in
`<evidence>/_audit/`, never the top level.

## Gotchas that cost a run

- **Tool parameter names differ between Playwright MCP versions** (a click
  may take `ref`, `target` or `element` plus one of them). Read the loaded
  tool schema before the first call instead of guessing.
- **A disabled control has no ref** in the snapshot. If you cannot find a ref
  for something you expect to click, save a frame and quote the disabled
  line rather than assuming a selector problem.
- **Stale refs.** Refs from one snapshot are invalid after navigation or a
  re-render. Take a fresh snapshot before acting.
- **Gates before the real page.** Onboarding screens, cookie banners and
  "what's new" dialogs redirect or cover the surface under test. Clear them
  first, then navigate again; the profile's `### e2e` notes list known ones.
- **Plan, role and feature-flag state gate whole surfaces.** A test account
  with every permission renders upgrade or add-on controls disabled; one
  with none hides features. Set the state the scenario needs with the
  profile's seed steps before driving, and say which state you used.
- **Expired session.** Landing on the sign-in page mid-run means the session
  aged out. Log in again the way Phase 1 did and re-drive the scenario.
- **Slow first render.** Wait for the specific text or element the scenario
  needs (`browser_wait_for`), not a fixed sleep.
- **Wrong browser.** If the registered Playwright MCP points at another app
  or another worktree's port, do not drive it; it will test the wrong code.
  Check the first snapshot's URL against the profile's App URL.

## PR-COMMENT.md

Write it after the checker has run and the lock is released.

```markdown
**E2E: PASS** (checked on `<short sha>`, `CHECK.txt` below)

### rename-saves: renaming a project persists after reload

![before: settings form with the old name](./shot-rename-saves-before.png)
![after: header with the new name after reload](./shot-rename-saves-after.png)

Observed: heading "Quarterly plan v2" after reload.

### Not covered

- permission-denied: blocked, the profile's login has one role.

<details><summary>CHECK.txt</summary>

    <verbatim>

</details>
```

- Reference each frame by its local name, `./shot-<id>-<frame>.png`, exactly
  as it sits in the evidence dir. Upload tools that rewrite local references
  to uploaded URLs resolve them against the current directory, so run the
  post from inside the evidence dir.
- Every `blocked` lens and scenario appears under "Not covered". Gaps are
  stated, not omitted.
- Write plainly: the verdict first, no preamble, no hype, quoted evidence
  verbatim. If `../pr-check/WRITING.md` exists, follow it.
- After posting, read the posted body back and confirm every local frame
  reference became an uploaded URL. Without an upload method, the comment
  lists the frame paths instead, and says where they are.
