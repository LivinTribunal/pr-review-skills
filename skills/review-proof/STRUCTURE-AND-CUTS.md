# review-proof: the structure and cuts passes

Phases 3 and 4. Both launch at Phase 0, read the diff and the code around it
(never a correctness finding), and apply nothing. They reconcile at the end:
Phase 3 overrules any Phase 4 cut that would break a local convention.

## Phase 3: structure (the grain pass)

One question: **does this code go with the grain of what already exists, or
does it invent a second way to do something already done?** The best outcome
is not a shorter diff; it is a diff indistinguishable from the code already
in those files.

Sources, in order: the profile's Architecture section (layer rules,
conventions docs, exemplars to mirror, legacy areas not to extend), the
repo's instruction files, then the code itself. Layer findings cite the
profile's layer rule, and the architecture lint the profile names if there
is one.

For each finding, name the **existing exemplar** the code should have
followed. A finding without a "here is the pattern you already have" pointer
is an opinion: do not emit it. The exemplar does not have to be in another
file. The most-missed findings are intra-module: the diff adds a second way
to do something the same file, or the callee itself, already owns. Scan the
surrounding module and the called collaborator before concluding there is no
exemplar. The private-helper sweep routes `duplicate:` candidates here as
they arrive.

Tags:

- `diverge:` does the same kind of thing as a sibling, shaped differently
  (naming, injection style, file layout, error or response type). Name the
  dominant sibling pattern and an exemplar path.
- `duplicate:` re-implements a helper, component, service or util that
  already exists. Name the one to call instead. Before concluding there is no
  duplicate, grep the whole tree for the diff's distinctive expressions (the
  exact transformation, not the concept). The copy often lives in another
  bounded context the diff never touches, for example a client-side
  derivation duplicating a server-side check. Parallel surfaces from the
  profile's Contracts are the richest seam: a helper added to one usually
  already exists in the other, and a third copy is always a finding (hoist it
  to a module both already import).
- `layer:` an import crosses a boundary the profile's layer rules forbid.
  Name the layer it should route through.
- `misplaced:` right code, wrong folder for its kind or its bounded context.
  Say where it belongs.
- `reach-in:` touches another bounded context's internals instead of going
  through that context's public service. Name the service.
- `inconsistent:` introduces a second convention for an operation the module
  already does one way (two hand-off styles, two ways to build the same DTO).
  Name the dominant one. **Second-entrance variant:** a new optional
  parameter (`seed_x`, `override_y`, `raw_z`) that makes a function bypass
  construction logic an existing builder in the same module owns is a second
  entrance to the same operation. Extend the builder, or add a sibling
  builder, instead of tunnelling past it.
- `own:` a call site branches on the kind of a collaborator
  (`if is_kind_a(cfg): build_a(...) else: build_b(...)`) when the callee, its
  factory or its registry already dispatches on that distinction, or is the
  information expert that should. Responsibility belongs with whoever owns the
  data the decision reads. This is the one tag that needs no pre-existing
  pattern pointer for first-of-its-kind code: "who should own this decision"
  is answerable from the dependency direction alone.
- `chain:` skips a hop the canonical request path uses, for example a route
  that pulls a service directly instead of going route, controller, service,
  repository. Name the canonical chain and its exemplar. A whole slice doing
  this uniformly is still a divergence (see Altitude), not a second style.

Format: `<file>:L<line>: <tag> <what diverges>. follows: <existing pattern @ exemplar path>.`

Examples:

- `orders.py:L40: layer: controller imports infrastructure.orders.repository directly. follows: inject OrdersService like controllers/invoices.py:L13.`
- `useFooBar.ts:L8: duplicate: hand-rolled date formatter. follows: src/components/DatePicker.tsx already wraps Intl; reuse its helper.`
- `routes/runners.py:L61: chain: route pulls the runner service from the factory, no controller. follows: route -> RunnerController -> service, like routes/settings.py:L23. All 6 runner routes skip the controller, so the slice is uniformly diverged.`

### Altitude: compare to the canonical exemplar, not only the neighbours

The trap: you check the changed code against the other functions in the same
file, see they match, and call it clean. A whole slice can be uniformly
diverged; "matches its 5 sibling routes" can hide "all 6 skip the layer the
canonical feature uses." Before any "goes with the grain" verdict:

1. Identify the **canonical exemplar** for this kind of slice (the profile's
   Architecture exemplars, or the most complete, most recently reviewed
   feature of the same kind) and its full call chain.
2. Check the changed code against that, not only against file-local
   neighbours.
3. If the slice diverges as a whole, say so. Distinguish **local grain**
   (matches its siblings) from **repo grain** (the siblings themselves
   diverge). A new line that conforms to a diverged slice is `local-ok` but
   inherits the slice's `chain:` or `diverge:` debt; name it.

Code in the profile's legacy areas is not an exemplar, however many siblings
it has.

### Consistency beats cuts

The two passes can disagree on purpose. Cuts says: thin wrapper with one
caller, inline it, minus 13 lines. Structure says: if that wrapper matches a
row of sibling wrappers in the same module, it is the grain; inlining it
creates an inconsistency. For shared or convention-bearing code, consistency
wins over brevity: overrule the cut with
`keep: matches <N> siblings @ <path>`. For genuinely novel one-off code with
no sibling, minimalism wins.

### In-code justification does not exempt structure

"Issues silenced on purpose in code are false positives" applies to
correctness findings only. A comment arguing for a placement ("single source
of the rule", "kept here so the two cannot drift") explains intent; it does
not settle where the responsibility belongs. Judge `own:`, `misplaced:` and
`reach-in:` on dependency direction and the information-expert test, then
cite the justification in the finding so the resolution addresses it. An
escape hatch nothing uses (an optional parameter no caller passes, an
injection seam no test exercises) next to such a comment is evidence the
placement is unsettled: flag it.

### Verdict

End the pass with the structural metric, never a line count:

- Clean: `Goes with the grain. Checked against the canonical exemplar (<path>), not just file-local siblings. <N> changes, all match. Ship.`
- Findings: `<N> divergences from house style (<M> introduced by this PR, the rest pre-existing; <K> slice-wide against the canonical chain).`

Only divergences this PR introduces should block. Never emit "matches its
siblings, ship" without first comparing the siblings to the canonical
exemplar.

## Phase 4: cuts (the over-engineering pass)

Report-only. One line per finding: location, what to cut, what replaces it.

Tags:

- `delete:` dead code, unused flexibility, speculative feature. Replacement:
  nothing.
- `stdlib:` a hand-rolled thing the standard library ships. Name the function.
- `native:` a dependency or code doing what the platform already does. Name
  the feature.
- `yagni:` an abstraction with one implementation, config nobody sets, a layer
  with one caller.
- `shrink:` the same logic in fewer lines. Show the shorter form.

Format: `L<line>: <tag> <what>. <replacement>.`, or
`<file>:L<line>: ...` for multi-file diffs.

Examples:

- `L12-38: stdlib: 27-line email validator class. "@" in email, 1 line; the real validation is the confirmation mail.`
- `repo.py:L88: yagni: AbstractRepository with one implementation. Inline it until a second one exists.`
- `L30-44: shrink: manual loop builds a dict. dict(zip(keys, values)), 1 line.`

End with `net: -<N> lines possible.` If there is nothing to cut, say
`Lean already. Ship.` and stop.

### Repo-wide audit (`--cuts repo-wide`)

Same tags and format, pointed at the whole tree. Rank biggest cut first and
add dependencies to the score: `net: -<N> lines, -<M> deps possible.` Hunt
list: dependencies the standard library or platform already ships,
single-implementation interfaces, factories with one product, wrappers that
only delegate, files exporting one thing, dead flags and config, hand-rolled
standard library.

### Scope limits

Over-engineering and complexity only. Correctness bugs, security holes and
performance belong to Phase 1. A single smoke test or `assert`-based
self-check is the minimum, not bloat; never flag it for deletion. Check every
proposed cut against Phase 3 before reporting (*consistency beats cuts*).
