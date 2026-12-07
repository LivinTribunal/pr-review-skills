"""Tests for e2e-check.py. Run: python3 -m pytest skills/e2e/scripts -q"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "e2e_check", Path(__file__).with_name("e2e-check.py"))
e2e_check = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(e2e_check)

PNG = b"\x89PNG\r\n\x1a\n"


def make_plan(extra_scenarios: list[dict] | None = None) -> dict:
    scenarios = [{
        "id": "rename-saves",
        "proves": "renaming a project persists after reload",
        "steps": ["open settings", "rename", "save", "reload"],
        "expected": "the new name in the header after reload",
        "frames": ["before", {"name": "after", "shows": "new name in header"}],
    }] + (extra_scenarios or [])
    coverage = {lens: {"status": "n/a", "reason": "not reachable from this diff"}
                for lens in e2e_check.REQUIRED_LENSES}
    coverage["happy-path"] = {"status": "covered", "scenarios": ["rename-saves"]}
    return {"pr": 1, "head_sha": "abc", "seed": [], "coverage": coverage,
            "scenarios": scenarios}


def make_results(**overrides) -> dict:
    result = {"id": "rename-saves", "status": "pass",
              "observed": 'heading "Renamed project"', "console_errors": []}
    result.update(overrides)
    return {"head_sha": "abc", "console_checked": True, "scenarios": [result]}


def write(evidence: Path, name: str, data: dict) -> None:
    (evidence / name).write_text(json.dumps(data))


def shoot(evidence: Path, sid: str, frame: str, payload: bytes | None = None) -> None:
    (evidence / f"shot-{sid}-{frame}.png").write_bytes(
        PNG + (payload if payload is not None else frame.encode()))


def backdate(evidence: Path, seconds: float) -> None:
    """Move the freeze and every frame into the past, as a real earlier drive."""
    lock = evidence / e2e_check.FREEZE_FILE
    data = json.loads(lock.read_text())
    for entry in data["scenarios"].values():
        entry["frozen_at"] -= seconds
    lock.write_text(json.dumps(data))
    for p in evidence.glob("shot-*.png"):
        t = p.stat().st_mtime - seconds
        os.utime(p, (t, t))


def run(evidence: Path, *args: str) -> tuple[int, list[str]]:
    code = e2e_check.main([str(evidence), *args])
    return code, (evidence / "CHECK.txt").read_text().splitlines()


@pytest.fixture
def evidence(tmp_path: Path) -> Path:
    """A complete, passing run: plan, freeze, frames, results."""
    d = tmp_path / "pr-1"
    d.mkdir()
    write(d, "plan.json", make_plan())
    assert e2e_check.main([str(d), "--freeze"]) == 0
    shoot(d, "rename-saves", "before")
    shoot(d, "rename-saves", "after")
    write(d, "results.json", make_results())
    return d


def test_complete_run_passes(evidence: Path) -> None:
    code, lines = run(evidence)
    assert code == 0
    assert lines[0] == "PASS"
    assert lines[1].startswith("scenario rename-saves: PASS")


def test_declared_scenario_without_result_fails(evidence: Path) -> None:
    write(evidence, "results.json", {"console_checked": True, "scenarios": []})
    code, lines = run(evidence)
    assert code == 1
    assert "declared but no result recorded" in lines[1]


def test_missing_required_frame_fails_a_pass(evidence: Path) -> None:
    (evidence / "shot-rename-saves-after.png").unlink()
    code, lines = run(evidence)
    assert (code, lines[0]) == (1, "FAIL")
    assert "required frame missing: shot-rename-saves-after.png" in lines[1]


def test_zero_byte_frame_fails(evidence: Path) -> None:
    (evidence / "shot-rename-saves-after.png").write_bytes(b"")
    code, lines = run(evidence)
    assert code == 1
    assert "0 bytes" in lines[1]


def test_identical_frames_fail(evidence: Path) -> None:
    shoot(evidence, "rename-saves", "after", payload=b"before")
    code, lines = run(evidence)
    assert code == 1
    assert "byte-identical" in lines[1]


def test_scenario_added_after_freeze_fails(evidence: Path) -> None:
    extra = {"id": "late", "proves": "x", "steps": ["y"], "expected": "z",
             "frames": ["only"]}
    write(evidence, "plan.json", make_plan([extra]))
    shoot(evidence, "late", "only")
    results = make_results()
    results["scenarios"].append({"id": "late", "status": "pass", "observed": "z"})
    write(evidence, "results.json", results)
    code, lines = run(evidence)
    assert code == 1
    assert any("added after driving started: ['late']" in ln for ln in lines)


def test_unfrozen_plan_fails(evidence: Path) -> None:
    (evidence / e2e_check.FREEZE_FILE).unlink()
    code, lines = run(evidence)
    assert code == 1
    assert any("never frozen" in ln for ln in lines)


def test_frame_older_than_freeze_fails(evidence: Path) -> None:
    old = (evidence / "shot-rename-saves-before.png")
    os.utime(old, (1, 1))
    code, lines = run(evidence)
    assert code == 1
    assert "predates the frozen plan" in lines[1]


def test_result_for_undeclared_scenario_fails(evidence: Path) -> None:
    results = make_results()
    results["scenarios"].append({"id": "ghost", "status": "pass", "observed": "x"})
    write(evidence, "results.json", results)
    code, lines = run(evidence)
    assert code == 1
    assert any("undeclared scenario ghost" in ln for ln in lines)


def test_console_error_fails_unless_it_is_profile_noise(evidence: Path) -> None:
    write(evidence, "results.json",
          make_results(console_errors=["Warning: hydration mismatch in <Nav>"]))
    code, lines = run(evidence)
    assert code == 1
    assert "console error" in lines[1]

    profile = evidence / "pr-review.md"
    profile.write_text("## App\n\n- Standing console noise to ignore:\n"
                       "  `hydration mismatch`, `/^Download the React/`\n"
                       "- Seed data: none\n")
    code, lines = run(evidence, "--profile", str(profile))
    assert (code, lines[0]) == (0, "PASS")


def test_console_never_checked_fails(evidence: Path) -> None:
    results = make_results()
    del results["console_checked"]
    write(evidence, "results.json", results)
    code, lines = run(evidence)
    assert code == 1
    assert any("console_checked" in ln for ln in lines)


def test_blocked_scenario_gives_blocked(evidence: Path) -> None:
    write(evidence, "results.json",
          make_results(status="blocked", reason="needs a live payment account"))
    code, lines = run(evidence)
    assert (code, lines[0]) == (2, "BLOCKED")


def test_blocked_flag_writes_reason(tmp_path: Path) -> None:
    code, lines = run(tmp_path / "pr-2", "--blocked", "profile has no App section")
    assert code == 2
    assert lines == ["BLOCKED", "reason: profile has no App section"]


def test_missing_lens_and_missing_plan_fail(evidence: Path, tmp_path: Path) -> None:
    plan = make_plan()
    del plan["coverage"]["second-actor"]
    write(evidence, "plan.json", plan)
    e2e_check.main([str(evidence), "--freeze", "--refreeze"])
    shoot(evidence, "rename-saves", "before", payload=b"b2")
    shoot(evidence, "rename-saves", "after", payload=b"a2")
    code, lines = run(evidence)
    assert code == 1
    assert any("second-actor" in ln for ln in lines)

    code, lines = run(tmp_path / "empty")
    assert code == 1
    assert "plan.json not found" in lines[1]


def test_second_freeze_needs_refreeze(evidence: Path) -> None:
    assert e2e_check.main([str(evidence), "--freeze"]) == 1


def test_refreeze_adds_a_scenario_without_invalidating_the_rest(evidence: Path) -> None:
    extra = {"id": "fix-surface", "proves": "the pushed fix renders", "steps": ["y"],
             "expected": "z", "frames": ["after"]}
    write(evidence, "plan.json", make_plan([extra]))
    backdate(evidence, 60)
    assert e2e_check.main([str(evidence), "--freeze", "--refreeze"]) == 0
    shoot(evidence, "fix-surface", "after", payload=b"fixed")
    results = make_results()
    results["scenarios"].append({"id": "fix-surface", "status": "pass",
                                 "observed": "z", "head_sha": "def"})
    write(evidence, "results.json", results)
    code, lines = run(evidence)
    assert (code, lines[0]) == (0, "PASS")
    assert any("re-frozen: added or changed ['fix-surface']" in ln for ln in lines)


def test_refrozen_edit_needs_a_redrive(evidence: Path) -> None:
    plan = make_plan()
    plan["scenarios"][0]["expected"] = "something else"
    plan["console_noise"] = ["late waiver"]
    write(evidence, "plan.json", plan)
    backdate(evidence, 60)
    assert e2e_check.main([str(evidence), "--freeze", "--refreeze"]) == 0
    code, lines = run(evidence)
    assert code == 1
    assert "predates the frozen plan: shot-rename-saves-before.png" in lines[1]
    assert any("console_noise changed" in ln for ln in lines)
