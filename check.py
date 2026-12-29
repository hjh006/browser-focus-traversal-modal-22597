#!/usr/bin/env python3
"""Root offline verifier & focus-path generator for browser-focus-traversal-modal-22597.

Order #22597 / Bid #86437 primary entrypoint (`python3 check.py --all`), also invoked by
`verify.py`. Runs:
  1. Starter baseline control (`starter/engine.py`) -> baseline PASS, hidden FAIL
  2. Deliberate faulty negative control (`verify/faulty_engine.py`) -> baseline PASS, hidden FAIL
  3. Reference control (`answer/engine.py` + parity check vs `solution/engine.py`) -> 45/45 PASS, 100/100
  4. 10-mutant semantic mutation gate (`verify/mutation.json`) -> 10/10 killed
  5. Writes `focus_path.json` and `evidence/focus_path.json` tracing active_layer,
     candidate_sequence, actual_focus, and fallback_reason for every action step.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

BENCH_ROOT = Path(__file__).resolve().parent
if str(BENCH_ROOT) not in sys.path:
    sys.path.insert(0, str(BENCH_ROOT))

from verify.cases import CASES, export_synthetic_data  # noqa: E402
from verify.runner import evaluate_candidate, load_candidate_module  # noqa: E402


FOCUS_PATH_CASE_IDS = [
    "core_02_positive_tabindex_tie_breaks_by_dom_order",
    "core_08_visibility_hidden_with_visible_override",
    "core_12_modal_initial_focus_positive_tabindex_and_root_fallback",
    "core_14_nested_modal_force_close_outer_unwinds_children",
    "core_15_fallback_tier1_trigger_removed_following_sibling",
    "core_17_fallback_tier3_focusable_ancestor_tabindex_neg1",
    "core_20_live_remove_and_set_attr_on_active_element",
    "edge_19_complex_app_shell_stress_multi_modal_mutations",
]


def run_unittest(engine_path: Path, test_file: Path) -> Tuple[bool, int, str]:
    with tempfile.TemporaryDirectory(prefix="v22597_ut_") as td:
        tmp = Path(td)
        shutil.copy2(engine_path, tmp / "engine.py")
        shutil.copy2(BENCH_ROOT / "starter" / "sample.json", tmp / "sample.json")
        shutil.copy2(test_file, tmp / test_file.name)
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", test_file.name, "-v"],
            cwd=str(tmp),
            capture_output=True,
            text=True,
        )
        return proc.returncode == 0, proc.returncode, proc.stdout + proc.stderr


def run_runner_cli(candidate_dir: Path, engine_file: str = "engine.py") -> Tuple[int, str, str]:
    cmd = [
        sys.executable,
        str(BENCH_ROOT / "verify" / "runner.py"),
        "--candidate",
        str(candidate_dir),
        "--engine-file",
        engine_file,
    ]
    proc = subprocess.run(cmd, cwd=str(BENCH_ROOT), capture_output=True, text=True)
    return proc.returncode, " ".join(cmd), (proc.stdout + proc.stderr).strip()


def run_mutations() -> Dict[str, Any]:
    spec = json.loads((BENCH_ROOT / "verify" / "mutation.json").read_text(encoding="utf-8"))
    ref_src = (BENCH_ROOT / "answer" / "engine.py").read_text(encoding="utf-8")
    killed = 0
    results: List[Dict[str, Any]] = []
    for m in spec["mutants"]:
        mid = m["id"]
        assert m["find"] in ref_src, f"Mutant pattern missing in answer/engine.py: {mid}"
        mutated = ref_src.replace(m["find"], m["replace"], 1)
        with tempfile.TemporaryDirectory(prefix=f"mut_{mid}_") as td:
            tdp = Path(td)
            (tdp / "engine.py").write_text(mutated, encoding="utf-8")
            ev = evaluate_candidate(tdp)
            is_killed = not ev["passed"]
            if is_killed:
                killed += 1
            results.append({
                "id": mid,
                "killed": is_killed,
                "cases_passed": ev.get("cases_passed"),
                "blocker_count": ev.get("blocker_count"),
                "first_diff": ev.get("first_diff"),
            })
    total = len(spec["mutants"])
    return {"killed": killed, "total": total, "kill_rate": round(killed / total, 4), "mutants": results}


def build_focus_path_artifact() -> Dict[str, Any]:
    ref_mod = load_candidate_module(BENCH_ROOT / "answer" / "engine.py")
    case_map = {c["id"]: c for c in CASES}
    scenarios: List[Dict[str, Any]] = []
    for cid in FOCUS_PATH_CASE_IDS:
        c = case_map[cid]
        wl = copy.deepcopy(c["workload"])
        out = ref_mod.run(wl)
        actions = wl.get("actions", [])
        steps: List[Dict[str, Any]] = []
        for idx, t in enumerate(out["trace"]):
            steps.append({
                "step": t["step"],
                "action": actions[idx] if idx < len(actions) else {"type": t["type"]},
                "ok": t["ok"],
                "active_layer": t["active_scope"],
                "modal_stack": t["modal_stack"],
                "candidate_sequence": t["candidate_sequence"],
                "actual_focus": t["active_element"],
                "fallback_reason": t["restoration"],
            })
        scenarios.append({
            "case_id": cid,
            "category": c["category"],
            "sub_category": c["sub_category"],
            "initial_focus": wl.get("initial_focus"),
            "final_active_layer": out["active_scope"],
            "final_modal_stack": out["modal_stack"],
            "final_candidate_sequence": out["focus_order"],
            "final_actual_focus": out["active_element"],
            "steps": steps,
        })
    return {
        "task_id": "browser-focus-traversal-modal-22597",
        "order_id": 22597,
        "bid_id": 86437,
        "schema_fields": {
            "active_layer": "Active scope layer (document root id or topmost open modal id)",
            "candidate_sequence": "Ordered sequential focus candidates (positive tabindex then tabindex=0) in active layer",
            "actual_focus": "Focused element id after action (or null)",
            "fallback_reason": "Restoration tier when focus was restored/recovered (or null)",
        },
        "scenarios": scenarios,
    }


def write_sha256sums() -> int:
    entries: List[str] = []
    for p in sorted(BENCH_ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(BENCH_ROOT).as_posix()
        if rel == "SHA256SUMS" or "/__pycache__/" in f"/{rel}" or rel.startswith(".git/"):
            continue
        entries.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
    (BENCH_ROOT / "SHA256SUMS").write_text("\n".join(entries) + "\n", encoding="utf-8")
    return len(entries)


def main(argv: List[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--candidate", default="")
    ap.add_argument("--write-sums", action="store_true")
    ap.add_argument("--report-out", default="")
    ap.add_argument("--focus-path-out", default="")
    args = ap.parse_args(argv)

    if args.candidate:
        cand_dir = Path(args.candidate).resolve()
        base_ok, base_rc, _ = run_unittest(cand_dir / "engine.py", BENCH_ROOT / "starter" / "test_base.py")
        ev = evaluate_candidate(cand_dir)
        print(json.dumps({
            "candidate": str(cand_dir),
            "baseline_passed": base_ok,
            "baseline_exit_code": base_rc,
            "evaluation": ev,
        }, indent=2, ensure_ascii=False))
        raise SystemExit(0 if (base_ok and ev["passed"]) else 1)

    if args.all or not args.write_sums:
        if not (BENCH_ROOT / "verify" / "synthetic_data.json").exists():
            export_synthetic_data()

        # 1. Starter baseline control
        st_base_ok, st_base_rc, _ = run_unittest(BENCH_ROOT / "starter" / "engine.py", BENCH_ROOT / "starter" / "test_base.py")
        st_ev = evaluate_candidate(BENCH_ROOT / "starter")
        st_cli_rc, st_cli_cmd, _ = run_runner_cli(BENCH_ROOT / "starter")

        # 2. Deliberate faulty negative control
        neg_base_ok, neg_base_rc, _ = run_unittest(BENCH_ROOT / "verify" / "faulty_engine.py", BENCH_ROOT / "starter" / "test_base.py")
        neg_ev = evaluate_candidate(BENCH_ROOT / "verify", engine_filename="faulty_engine.py")
        neg_cli_rc, neg_cli_cmd, _ = run_runner_cli(BENCH_ROOT / "verify", engine_file="faulty_engine.py")

        # 3. Reference control (answer/engine.py + parity check against solution/engine.py)
        ans_engine = BENCH_ROOT / "answer" / "engine.py"
        sol_engine = BENCH_ROOT / "solution" / "engine.py"
        mirror_parity_ok = sol_engine.exists() and (ans_engine.read_bytes() == sol_engine.read_bytes())

        ref_base_ok, ref_base_rc, _ = run_unittest(ans_engine, BENCH_ROOT / "starter" / "test_base.py")
        ref_self_ok, ref_self_rc, ref_self_log = run_unittest(ans_engine, BENCH_ROOT / "answer" / "test.py")
        ref_ev = evaluate_candidate(BENCH_ROOT / "answer")
        ref_cli_rc, ref_cli_cmd, _ = run_runner_cli(BENCH_ROOT / "answer")

        # 4. 10-mutant mutation kill gate
        mut_res = run_mutations()

        # 5. Generate focus_path.json (root + evidence/focus_path.json)
        focus_path_data = build_focus_path_artifact()
        fp_json = json.dumps(focus_path_data, indent=2, ensure_ascii=False) + "\n"
        (BENCH_ROOT / "focus_path.json").write_text(fp_json, encoding="utf-8")
        ev_fp = BENCH_ROOT / "evidence" / "focus_path.json"
        ev_fp.parent.mkdir(parents=True, exist_ok=True)
        ev_fp.write_text(fp_json, encoding="utf-8")
        if args.focus_path_out:
            out_fp = Path(args.focus_path_out)
            out_fp.parent.mkdir(parents=True, exist_ok=True)
            out_fp.write_text(fp_json, encoding="utf-8")

        overall = (
            st_base_ok
            and (not st_ev["passed"])
            and st_cli_rc != 0
            and neg_base_ok
            and (not neg_ev["passed"])
            and neg_cli_rc != 0
            and mirror_parity_ok
            and ref_base_ok
            and ref_self_ok
            and ref_ev["passed"]
            and ref_cli_rc == 0
            and (mut_res["killed"] == mut_res["total"])
        )

        report = {
            "task_id": "browser-focus-traversal-modal-22597",
            "order_id": 22597,
            "bid_id": 86437,
            "python_version": sys.version.split()[0],
            "overall_passed": overall,
            "focus_path_artifact": "focus_path.json",
            "answer_solution_parity": mirror_parity_ok,
            "starter_control": {
                "command": st_cli_cmd,
                "exit_code": st_cli_rc,
                "baseline_8_passed": st_base_ok,
                "baseline_exit_code": st_base_rc,
                "hidden_passed": st_ev["passed"],
                "cases_passed": st_ev["cases_passed"],
                "cases_total": st_ev["cases_total"],
                "blocker_count": st_ev["blocker_count"],
                "rubric_100": st_ev["rubric"]["weighted_total_100"],
                "first_diff": st_ev["first_diff"],
            },
            "negative_control": {
                "engine": "verify/faulty_engine.py",
                "command": neg_cli_cmd,
                "exit_code": neg_cli_rc,
                "baseline_8_passed": neg_base_ok,
                "baseline_exit_code": neg_base_rc,
                "hidden_passed": neg_ev["passed"],
                "cases_passed": neg_ev["cases_passed"],
                "cases_total": neg_ev["cases_total"],
                "blocker_count": neg_ev["blocker_count"],
                "rubric_100": neg_ev["rubric"]["weighted_total_100"],
                "first_diff": neg_ev["first_diff"],
            },
            "reference_control": {
                "command": ref_cli_cmd,
                "exit_code": ref_cli_rc,
                "baseline_8_passed": ref_base_ok,
                "baseline_exit_code": ref_base_rc,
                "solution_self_tests_passed": ref_self_ok,
                "solution_self_tests_exit_code": ref_self_rc,
                "hidden_passed": ref_ev["passed"],
                "cases_passed": ref_ev["cases_passed"],
                "cases_total": ref_ev["cases_total"],
                "by_category": ref_ev["by_category"],
                "by_sub_category": ref_ev["by_sub_category"],
                "blocker_count": ref_ev["blocker_count"],
                "rubric": ref_ev["rubric"],
            },
            "mutation_testing": mut_res,
        }
        if args.report_out:
            Path(args.report_out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.report_out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not overall:
            if not ref_self_ok:
                print("SELF TEST FAILURE:\n", ref_self_log, file=sys.stderr)
            raise SystemExit(1)

    if args.write_sums:
        n = write_sha256sums()
        print(f"Wrote SHA256SUMS with {n} entries.")


if __name__ == "__main__":
    main()
