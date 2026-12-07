#!/usr/bin/env python3
"""Decide an e2e run's verdict from its files, not from the agent's prose.

A browser agent cannot fabricate a tool result, but it can report selectively:
skip a scenario, drop a frame, never look at the console, widen the plan after
seeing what passed, and still say PASS. This checker holds the run to a plan
that was declared, and frozen, before the first browser action.

Usage:
  e2e-check.py EVIDENCE_DIR --freeze [--refreeze]   record the plan before driving
  e2e-check.py EVIDENCE_DIR                        check the run, write CHECK.txt
  e2e-check.py EVIDENCE_DIR --blocked "REASON"      record that the run could not happen

Files in EVIDENCE_DIR:
  plan.json      declared before driving (see the e2e skill's PLAN.md)
  results.json   one result per scenario, written while driving
  shot-<scenario>-<frame>.png   the frames
  _audit/plan-freeze.json       written by --freeze
  CHECK.txt      written by this script: verdict on line 1, then one line per
                 scenario, then run-level check lines

Exit codes: 0 PASS, 1 FAIL, 2 BLOCKED (argparse usage errors also exit 2).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

# Lenses every plan must dispose of: covered by named scenarios, or n/a or
# blocked with a reason. Chosen from what browser runs actually skip: they
# cover the happy path and stop, and the bugs live in the rest.
REQUIRED_LENSES = (
    "happy-path",
    "error-state",
    "empty-state",
    "permission-denied",
    "second-actor",
    "multi-consumer",
    "parallel-surface",
)
STATUSES = ("pass", "fail", "blocked")
SCENARIO_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
FREEZE_FILE = Path("_audit") / "plan-freeze.json"
# Filesystems with coarse timestamps can round a frame's mtime down; a frame
# this close to the freeze is not treated as older than it.
MTIME_SLACK_S = 2.0


class Run:
    """Collect per-scenario outcomes and run-level checks, then render them."""

    def __init__(self) -> None:
        self.scenario_lines: dict[str, list[str]] = {}
        self.scenario_state: dict[str, str] = {}
        self.order: list[str] = []
        self.failures: list[str] = []
        self.notes: list[str] = []

    def scenario(self, sid: str, state: str, detail: str = "") -> None:
        """Set a scenario's state; FAIL is sticky over PASS and BLOCKED."""
        if sid not in self.scenario_state:
            self.order.append(sid)
            self.scenario_lines[sid] = []
        current = self.scenario_state.get(sid)
        if current != "FAIL":
            self.scenario_state[sid] = state
        if detail:
            self.scenario_lines[sid].append(detail)

    def fail_scenario(self, sid: str, detail: str) -> None:
        self.scenario(sid, "FAIL", detail)

    def fail(self, msg: str) -> None:
        self.failures.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)

    def verdict(self) -> str:
        if self.failures or "FAIL" in self.scenario_state.values():
            return "FAIL"
        if "BLOCKED" in self.scenario_state.values():
            return "BLOCKED"
        return "PASS"

    def render(self) -> str:
        lines = [self.verdict()]
        for sid in self.order:
            detail = "; ".join(self.scenario_lines[sid])
            lines.append(f"scenario {sid}: {self.scenario_state[sid]}"
                         + (f" - {detail}" if detail else ""))
        lines += [f"check: FAIL - {m}" for m in self.failures]
        lines += [f"check: ok - {m}" for m in self.notes]
        return "\n".join(lines) + "\n"


def exit_code(verdict: str) -> int:
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[verdict]


def load_json(path: Path) -> tuple[object | None, str | None]:
    """Return (data, error). Missing files and bad JSON are errors, not crashes."""
    if not path.is_file():
        return None, f"{path.name} not found"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return None, f"{path.name} is not valid JSON: {exc}"


def plan_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frame_names(scenario: dict) -> list[str]:
    """Frames are names, or objects {"name": ..., "shows": ...}."""
    names = []
    for f in scenario.get("frames") or []:
        name = f.get("name") if isinstance(f, dict) else f
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
    return names


def frame_path(evidence: Path, sid: str, name: str) -> Path:
    return evidence / f"shot-{sid}-{name}.png"


def noise_patterns(profile: Path | None) -> list[str]:
    """Backticked patterns on the profile's 'Standing console noise' bullet."""
    if profile is None or not profile.is_file():
        return []
    text = profile.read_text(encoding="utf-8", errors="replace")
    patterns: list[str] = []
    capturing = False
    for line in text.splitlines():
        stripped = line.strip()
        if capturing and (stripped.startswith("- ") or stripped.startswith("#")
                          or not stripped):
            capturing = False
        if stripped.startswith("- ") and "console noise" in stripped.lower():
            capturing = True
        if capturing:
            patterns += re.findall(r"`([^`]+)`", stripped)
    return [p for p in patterns if not p.startswith("<")]


def find_profile(start: Path) -> Path | None:
    for d in [start.resolve(), *start.resolve().parents]:
        candidate = d / ".claude" / "pr-review.md"
        if candidate.is_file():
            return candidate
    return None


def is_noise(message: str, patterns: list[str]) -> bool:
    """Substring match; a pattern written as /regex/ is a regular expression."""
    for p in patterns:
        if len(p) > 2 and p.startswith("/") and p.endswith("/"):
            try:
                if re.search(p[1:-1], message):
                    return True
            except re.error:
                continue
        elif p in message:
            return True
    return False


def validate_plan(plan: object, run: Run) -> list[dict]:
    """Check the plan's shape. Return its scenarios (possibly empty)."""
    if not isinstance(plan, dict):
        run.fail("plan.json must be a JSON object")
        return []
    scenarios = plan.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        run.fail("plan declares no scenarios")
        return []
    valid: list[dict] = []
    seen: set[str] = set()
    for i, sc in enumerate(scenarios):
        if not isinstance(sc, dict):
            run.fail(f"plan scenario #{i} is not an object")
            continue
        sid = sc.get("id")
        if not isinstance(sid, str) or not SCENARIO_ID.match(sid):
            run.fail(f"plan scenario #{i}: id must match {SCENARIO_ID.pattern}")
            continue
        if sid in seen:
            run.fail(f"plan declares scenario {sid} twice")
            continue
        seen.add(sid)
        missing = [k for k in ("proves", "expected")
                   if not (isinstance(sc.get(k), str) and sc[k].strip())]
        if not (isinstance(sc.get("steps"), list) and sc["steps"]):
            missing.append("steps")
        if not frame_names(sc):
            missing.append("frames")
        if missing:
            run.fail(f"plan scenario {sid} lacks: {', '.join(missing)}")
        valid.append(sc)

    ids = {sc["id"] for sc in valid}
    coverage = plan.get("coverage")
    if not isinstance(coverage, dict):
        run.fail("plan has no coverage block")
        coverage = {}
    extra = [x for x in plan.get("required_lenses") or [] if isinstance(x, str)]
    required = list(REQUIRED_LENSES) + [x for x in extra if x not in REQUIRED_LENSES]
    absent = [lens for lens in required if lens not in coverage]
    if absent:
        run.fail(f"coverage has no disposition for: {', '.join(absent)}")
    counts: dict[str, int] = {}
    for lens, disp in sorted(coverage.items()):
        disp = disp if isinstance(disp, dict) else {}
        status = disp.get("status")
        counts[str(status)] = counts.get(str(status), 0) + 1
        if status == "covered":
            named = [x for x in disp.get("scenarios") or [] if isinstance(x, str)]
            unknown = [x for x in named if x not in ids]
            if not named:
                run.fail(f"coverage {lens}: covered but names no scenario")
            elif unknown:
                run.fail(f"coverage {lens}: names undeclared scenarios {unknown}")
        elif status in ("n/a", "blocked"):
            if not str(disp.get("reason") or "").strip():
                run.fail(f"coverage {lens}: {status} needs a reason")
        else:
            run.fail(f"coverage {lens}: status must be covered, n/a or blocked")
    if coverage:
        run.note("coverage " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))

    seed = plan.get("seed")
    if not isinstance(seed, list):
        run.fail("plan has no seed list (use [] when the run creates nothing)")
    else:
        for i, entry in enumerate(seed):
            entry = entry if isinstance(entry, dict) else {}
            what = str(entry.get("what") or "").strip()
            via = str(entry.get("via") or "").strip()
            if not what or not via:
                run.fail(f"seed #{i}: needs what and via")
            elif via != "profile" and not str(entry.get("reason") or "").strip():
                run.fail(f"seed #{i} ({what}): via {via} needs a reason "
                         "(only the profile's seed steps need none)")
    return valid


def scenario_digest(sc: dict) -> str:
    return hashlib.sha256(json.dumps(sc, sort_keys=True).encode()).hexdigest()


def rest_digest(plan: object) -> str:
    """Digest of everything in the plan except the scenarios."""
    rest = {k: v for k, v in plan.items() if k != "scenarios"} \
        if isinstance(plan, dict) else {}
    return hashlib.sha256(json.dumps(rest, sort_keys=True).encode()).hexdigest()


def plan_scenarios(plan: object) -> dict[str, dict]:
    if not isinstance(plan, dict):
        return {}
    return {sc["id"]: sc for sc in plan.get("scenarios") or []
            if isinstance(sc, dict) and isinstance(sc.get("id"), str)}


def check_freeze(evidence: Path, plan_path: Path, run: Run) -> dict[str, float]:
    """Compare the plan now with its last freeze.

    Return each scenario's freeze time: a frame older than it does not count.
    A re-freeze keeps the time of every scenario it did not change, so a
    re-drive of some scenarios on a new head leaves the others' frames valid.
    """
    data, err = load_json(evidence / FREEZE_FILE)
    if err or not isinstance(data, dict):
        run.fail("plan was never frozen (run --freeze before the first "
                 "browser action)")
        return {}
    frozen = data.get("scenarios") or {}
    if data.get("sha256") != plan_digest(plan_path):
        plan, _ = load_json(plan_path)
        now = plan_scenarios(plan)
        added = sorted(set(now) - set(frozen))
        removed = sorted(set(frozen) - set(now))
        edited = sorted(i for i in set(now) & set(frozen)
                        if scenario_digest(now[i]) != frozen[i].get("sha256"))
        detail = []
        if added:
            detail.append(f"added after driving started: {added}")
        if removed:
            detail.append(f"removed after driving started: {removed}")
        if edited:
            detail.append(f"edited after driving started: {edited}")
        if data.get("rest_sha256") != rest_digest(plan):
            detail.append("coverage, seed or console_noise edited")
        run.fail("plan.json changed after it was frozen ("
                 + ("; ".join(detail) or "formatting only; re-freeze") + ")")
    for entry in data.get("history") or []:
        run.note(f"plan re-frozen: {entry}")
    return {sid: float(v["frozen_at"]) for sid, v in frozen.items()
            if isinstance(v, dict) and isinstance(v.get("frozen_at"), (int, float))}


def check_console(results: dict, by_id: dict[str, dict], noise: list[str],
                  run: Run) -> None:
    if results.get("console_checked") is not True:
        run.fail("results.json does not record console_checked: true; "
                 "'no console errors' is unsupported")
    unwaived_total = 0
    for sid, res in by_id.items():
        errors = res.get("console_errors") or []
        if not isinstance(errors, list):
            run.fail_scenario(sid, "console_errors must be a list")
            continue
        bad = [str(e) for e in errors if not is_noise(str(e), noise)]
        unwaived_total += len(bad)
        for msg in bad[:3]:
            run.fail_scenario(sid, f"console error: {msg[:160]}")
    stray = results.get("console_errors") or []
    for msg in [str(e) for e in stray if not is_noise(str(e), noise)][:5]:
        unwaived_total += 1
        run.fail(f"console error: {msg[:160]}")
    if unwaived_total == 0 and results.get("console_checked") is True:
        run.note(f"console: no errors outside {len(noise)} noise pattern(s)")


def check(evidence: Path, profile: Path | None) -> Run:
    run = Run()
    plan_path = evidence / "plan.json"
    plan, err = load_json(plan_path)
    if err:
        run.fail(f"{err}; the plan must be declared before driving")
        return run
    scenarios = validate_plan(plan, run)
    if not isinstance(plan, dict):
        return run
    frozen_at = check_freeze(evidence, plan_path, run)

    results, err = load_json(evidence / "results.json")
    if err or not isinstance(results, dict):
        run.fail(err or "results.json must be a JSON object")
        results = {}

    by_id: dict[str, dict] = {}
    for res in results.get("scenarios") or []:
        sid = res.get("id") if isinstance(res, dict) else None
        if not isinstance(sid, str):
            run.fail("a result has no id")
        elif sid in by_id:
            run.fail(f"two results for scenario {sid}")
        else:
            by_id[sid] = res
    declared = {sc["id"] for sc in scenarios}
    for sid in sorted(set(by_id) - declared):
        run.fail(f"result for undeclared scenario {sid}: added after the plan")

    digests: dict[str, str] = {}
    for sc in scenarios:
        sid = sc["id"]
        res = by_id.get(sid)
        if res is None:
            run.fail_scenario(sid, "declared but no result recorded")
            continue
        status = res.get("status")
        if status not in STATUSES:
            run.fail_scenario(sid, f"status must be one of {STATUSES}")
            continue
        if status == "blocked":
            if not str(res.get("reason") or "").strip():
                run.fail_scenario(sid, "blocked without a reason")
            else:
                run.scenario(sid, "BLOCKED", str(res["reason"]).strip()[:160])
            continue
        if not str(res.get("observed") or "").strip():
            run.fail_scenario(sid, "no observed text quoted from the page")
        present = 0
        for name in frame_names(sc):
            p = frame_path(evidence, sid, name)
            if not p.is_file():
                run.fail_scenario(sid, f"required frame missing: {p.name}")
                continue
            if p.stat().st_size == 0:
                run.fail_scenario(sid, f"frame is empty (0 bytes): {p.name}")
                continue
            since = frozen_at.get(sid)
            if since is not None and p.stat().st_mtime < since - MTIME_SLACK_S:
                run.fail_scenario(sid, f"frame predates the frozen plan: {p.name}")
                continue
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if digest in digests:
                run.fail_scenario(sid, f"{p.name} is byte-identical to "
                                       f"{digests[digest]}: same view twice")
                continue
            digests[digest] = p.name
            present += 1
        if status == "fail":
            run.fail_scenario(sid, "observed: " + str(res.get("observed") or "")[:160])
        else:
            head = str(res.get("head_sha") or "")[:10]
            run.scenario(sid, "PASS", f"{present} frame(s)"
                         + (f", driven on {head}" if head else ""))

    required = {frame_path(evidence, sc["id"], n).name
                for sc in scenarios for n in frame_names(sc)}
    for p in sorted(evidence.glob("shot-*.png")):
        if p.stat().st_size == 0 and p.name not in required:
            run.fail(f"empty frame on disk: {p.name}")

    if profile is None:
        profile = find_profile(evidence)
    noise = noise_patterns(profile)
    noise += [x for x in plan.get("console_noise") or [] if isinstance(x, str)]
    check_console(results, by_id, noise, run)
    return run


def freeze(evidence: Path, refreeze: bool) -> int:
    plan_path = evidence / "plan.json"
    plan, err = load_json(plan_path)
    if err or not plan_scenarios(plan):
        print(f"cannot freeze: {err or 'plan declares no scenarios'}", file=sys.stderr)
        return 1
    lock = evidence / FREEZE_FILE
    now = time.time()
    old: dict = {}
    if lock.is_file():
        if not refreeze:
            print("plan already frozen. To change it, edit plan.json, run "
                  "--freeze --refreeze, and re-drive every scenario you added "
                  "or changed.", file=sys.stderr)
            return 1
        loaded, _ = load_json(lock)
        old = loaded if isinstance(loaded, dict) else {}
    before = old.get("scenarios") or {}
    entries = {}
    for sid, sc in plan_scenarios(plan).items():
        digest = scenario_digest(sc)
        prev = before.get(sid) or {}
        kept = prev.get("sha256") == digest and "frozen_at" in prev
        entries[sid] = {"sha256": digest,
                        "frozen_at": prev["frozen_at"] if kept else now}
    history = list(old.get("history") or [])
    if old:
        changed = sorted(i for i in entries if entries[i]["frozen_at"] == now)
        removed = sorted(set(before) - set(entries))
        other = old.get("rest_sha256") != rest_digest(plan)
        parts = []
        if changed:
            parts.append(f"added or changed {changed}")
        if removed:
            parts.append(f"removed {removed}")
        if other:
            parts.append("coverage, seed or console_noise changed")
        history.append(", ".join(parts) or "no change")
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({
        "sha256": plan_digest(plan_path),
        "rest_sha256": rest_digest(plan),
        "frozen_at": now,
        "scenarios": entries,
        "history": history,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"frozen {len(entries)} scenario(s) at {lock}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("evidence", type=Path, help="the run's evidence directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--freeze", action="store_true",
                      help="record plan.json's hash before the first browser action")
    mode.add_argument("--blocked", metavar="REASON",
                      help="write a BLOCKED verdict with this reason and stop")
    parser.add_argument("--refreeze", action="store_true",
                        help="with --freeze: replace an existing freeze (logged)")
    parser.add_argument("--profile", type=Path,
                        help="project profile for console noise patterns "
                             "(default: nearest .claude/pr-review.md above EVIDENCE)")
    args = parser.parse_args(argv)
    evidence: Path = args.evidence

    if args.freeze:
        return freeze(evidence, args.refreeze)

    evidence.mkdir(parents=True, exist_ok=True)
    if args.blocked is not None:
        reason = args.blocked.strip() or "no reason given"
        text = f"BLOCKED\nreason: {reason}\n"
        verdict = "BLOCKED"
    else:
        run = check(evidence, args.profile)
        text = run.render()
        verdict = run.verdict()
    (evidence / "CHECK.txt").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return exit_code(verdict)


if __name__ == "__main__":
    sys.exit(main())
