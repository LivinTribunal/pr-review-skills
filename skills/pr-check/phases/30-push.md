# Phase 3 brief: push, record, and make the worktree match the PR

**Read `_contract.md` in this directory first, then `RUN.md` in the evidence
dir, then the profile's `### pr-check` notes.** Profile sections you use here:
PR workflow (commit style, PR body requirements).

The orchestrator runs this phase itself. It is short on purpose.

## Push

**Always push. A run that ends with fixes sitting in a local worktree has
delivered nothing.** One commit per coherent fix, in the profile's commit style
(default: match the base branch's last 20 commits). Use the push command in
`RUN.md`; a plain push, never a force push to a branch someone else owns.

If a push is rejected because the author pushed meanwhile, fetch, merge their
head into yours, re-run the scoped checks on any file both of you touched, and
push again. If their change and a fix collide in a way that needs a judgement
call, that is rule 2.

If the PR body no longer matches what the branch does, update it (`gh pr edit
<n> --body-file <file>`) to describe **the change**, keeping anything the
profile says the body must contain. Verdicts, findings and evidence go in the
Phase 5 comment, never in the body.

Write `PUSHED.md`: the pushed head sha, the commits with one line each, and
`CI: deferred to Phase 6`. Do not watch CI and do not fix a red check here.

## Make the worktree match the pushed head

**Do this before any browser work, every time the run changed code.**

```bash
git -C <worktree> fetch origin
git -C <worktree> status --porcelain        # must be empty
git -C <worktree> rev-parse HEAD            # must equal the PR head on GitHub:
gh pr view <n> --json headRefOid --jq .headRefOid
```

Then make sure nothing the run started earlier is still serving an old tree:
no dev server from a review repro, no watcher holding a stale build. Stop
anything you started.

Why this is not optional: after Phase 2 the tree has been edited,
mutation-tested and restored by several agents. Screenshots taken against that
state prove something about a mixture that exists on no branch. **Evidence
comes from the code actually on the PR**: push, confirm the worktree is that
commit and nothing else, then let the browser phase boot it clean.

This also catches a class of self-deception: a fix that only works because of
an uncommitted edit, a hot-reload process still serving pre-fix code, a seeded
row a reviewer removed. If the surface still behaves after a cold boot from the
pushed commit, it works.

If Phase 2 produced no code changes, the worktree is already the PR head; say
so in `PUSHED.md` and skip the checks.
