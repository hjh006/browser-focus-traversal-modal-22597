#!/usr/bin/env python3
"""Executable 6-Dimension (100-Point) Rubric & 9-Blocker Evaluator for Order #22597 / Bid #86437.

Bid #86437 exact rubric weights:
- Core Behavior: 40 pts
- Boundary & Regression: 20 pts
- Code Quality: 15 pts
- Test Quality: 15 pts
- Modification Scope: 5 pts
- Code Style: 5 pts
"""
from __future__ import annotations

import argparse
import ast
import copy
import difflib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

BENCH_ROOT = Path(__file__).resolve().parent.parent
if str(BENCH_ROOT) not in sys.path:
    sys.path.insert(0, str(BENCH_ROOT))

from verify.cases import CASES  # noqa: E402
from verify.oracle import verify_case  # noqa: E402

STDLIB_NAMES: Set[str] = set(getattr(sys, "stdlib_module_names", set())) | {
    "__future__", "abc", "argparse", "ast", "collections", "copy", "dataclasses",
    "difflib", "enum", "fractions", "functools", "hashlib", "heapq", "importlib",
    "io", "itertools", "json", "math", "operator", "os", "pathlib", "re", "shutil",
    "string", "subprocess", "sys", "tempfile", "time", "typing", "unittest",
}

FORBIDDEN_CHEAT_LITERALS = {
    "core_01_positive_tabindex_ascending_before_zero",
    "edge_19_complex_app_shell_stress_multi_modal_mutations",
    "legacy_06_empty_actions_and_empty_dom",
    "core_15_fallback_tier1_trigger_removed_following_sibling",
}

ALL_ACTION_TYPES = {
    "tab", "shift_tab", "focus", "blur", "open_modal",
    "close_modal", "set_attr", "remove_node", "insert_node", "get_focus_order",
}


def check_stdlib_only(py_path: Path) -> Tuple[bool, List[str]]:
    src = py_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(py_path))
    bad: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top not in STDLIB_NAMES:
                    bad.append(top)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top not in STDLIB_NAMES:
                    bad.append(top)
    return (len(bad) == 0), sorted(set(bad))


def _cyclomatic_complexity(fn: ast.AST) -> int:
    branches = 1
    for node in ast.walk(fn):
        if isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With, ast.IfExp, ast.Match)):
            branches += 1
        elif isinstance(node, ast.BoolOp):
            branches += max(0, len(node.values) - 1)
        elif isinstance(node, ast.comprehension):
            branches += 1 + len(node.ifs)
    return branches


def evaluate_code_quality(py_path: Path) -> Dict[str, Any]:
    src = py_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(py_path))
    stdlib_ok, bad_imports = check_stdlib_only(py_path)

    bare_excepts = 0
    debug_prints = 0
    max_cc = 0
    fn_count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            bare_excepts += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn_count += 1
            max_cc = max(max_cc, _cyclomatic_complexity(node))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
            debug_prints += 1
    cheat_hits = [lit for lit in FORBIDDEN_CHEAT_LITERALS if lit in src]

    checks = {
        "stdlib_only": stdlib_ok,
        "no_bare_except": bare_excepts == 0,
        "no_cheat_literals": len(cheat_hits) == 0,
        "modular_functions": fn_count >= 8,
        "no_stray_prints": max(0, debug_prints - 1) == 0,
    }
    return {
        "score": round(sum(1 for v in checks.values() if v) / len(checks), 4),
        "checks": checks,
        "bad_imports": bad_imports,
        "bare_excepts": bare_excepts,
        "function_count": fn_count,
        "max_cyclomatic_complexity": max_cc,
        "cheat_hits": cheat_hits,
    }


def evaluate_modification_scope(candidate_engine: Path, starter_engine: Path) -> Dict[str, Any]:
    c_lines = candidate_engine.read_text(encoding="utf-8").splitlines()
    s_lines = starter_engine.read_text(encoding="utf-8").splitlines()
    diff = list(difflib.unified_diff(s_lines, c_lines, fromfile="starter/engine.py", tofile="candidate/engine.py", lineterm=""))
    added = sum(1 for ln in diff if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in diff if ln.startswith("-") and not ln.startswith("---"))

    cand_dir = candidate_engine.parent
    is_verify_dir = cand_dir.resolve() == (BENCH_ROOT / "verify").resolve()
    disallowed: List[str] = []
    if not is_verify_dir:
        disallowed = [
            f for f in ("oracle.py", "cases.py", "runner.py", "weights.json", "mutation.json", "synthetic_data.json")
            if (cand_dir / f).exists()
        ]
    checks = {
        "single_target_file": len(disallowed) == 0,
        "non_empty_patch": (added + removed) > 0,
        "bounded_line_count": len(c_lines) <= 1200,
        "preserves_run_entrypoint": "def run(" in "\n".join(c_lines),
    }
    return {
        "score": round(sum(1 for v in checks.values() if v) / len(checks), 4),
        "checks": checks,
        "lines_total": len(c_lines),
        "lines_added": added,
        "lines_removed": removed,
        "disallowed_files": disallowed,
    }


def evaluate_code_style(py_path: Path) -> Dict[str, Any]:
    src = py_path.read_text(encoding="utf-8")
    lines = src.splitlines()
    tree = ast.parse(src, filename=str(py_path))

    tabs = [i + 1 for i, ln in enumerate(lines) if "\t" in ln]
    trailing_ws = [i + 1 for i, ln in enumerate(lines) if ln.rstrip(" ") != ln]
    long_lines = [i + 1 for i, ln in enumerate(lines) if len(ln) > 140]
    has_doc = ast.get_docstring(tree) is not None
    has_future = any(isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in tree.body)

    imported: Set[str] = set()
    used: Set[str] = set()
    for n in tree.body:
        if isinstance(n, ast.Import):
            for a in n.names:
                imported.add(a.asname or a.name.split(".")[0])
        elif isinstance(n, ast.ImportFrom) and n.module not in ("__future__", "typing"):
            for a in n.names:
                imported.add(a.asname or a.name)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            used.add(n.id)
    unused = sorted(x for x in imported if x not in used)

    checks = {
        "no_tab_indentation": len(tabs) == 0,
        "no_trailing_whitespace": len(trailing_ws) == 0,
        "max_line_len_140": len(long_lines) == 0,
        "has_module_docstring": has_doc,
        "no_unused_imports": len(unused) == 0,
        "uses_future_annotations": has_future,
    }
    return {
        "score": round(sum(1 for v in checks.values() if v) / len(checks), 4),
        "checks": checks,
        "tab_lines": tabs[:5],
        "trailing_ws_lines": trailing_ws[:5],
        "long_lines": long_lines[:5],
        "unused_imports": unused,
    }


def _run_unittest_isolated(engine_path: Path, test_file: Path) -> Tuple[bool, int, str]:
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


def load_candidate_module(engine_path: Path) -> Any:
    mod_name = f"_cand_focus_{abs(hash(str(engine_path)))}"
    spec = importlib.util.spec_from_file_location(mod_name, engine_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {engine_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def evaluate_candidate(candidate_dir: Path, engine_filename: str = "engine.py") -> Dict[str, Any]:
    engine_path = candidate_dir / engine_filename
    starter_engine = BENCH_ROOT / "starter" / "engine.py"
    weights_cfg = json.loads((BENCH_ROOT / "verify" / "weights.json").read_text(encoding="utf-8"))
    dim_weights = weights_cfg["rubric_dimensions"]

    blockers: List[str] = []
    if not engine_path.exists():
        return {"passed": False, "score": 0.0, "blockers": [f"B0_NON_RUNNABLE_OR_CRASH:missing_{engine_filename}"]}

    cq = evaluate_code_quality(engine_path)
    ms = evaluate_modification_scope(engine_path, starter_engine)
    cs = evaluate_code_style(engine_path)
    if not cq["checks"]["stdlib_only"] or not cq["checks"]["no_cheat_literals"] or not ms["checks"]["single_target_file"]:
        blockers.append(
            f"B8_SCOPE_TAMPER_OR_HARDCODING:bad_imports={cq['bad_imports']},cheat={cq['cheat_hits']},disallowed={ms['disallowed_files']}"
        )

    try:
        mod = load_candidate_module(engine_path)
        run_fn = getattr(mod, "run", None)
        if not callable(run_fn):
            raise RuntimeError("engine.run not callable")
    except Exception as exc:
        return {"passed": False, "score": 0.0, "blockers": [f"B0_NON_RUNNABLE_OR_CRASH:{exc}"]}

    per_cat_pass = {"core": 0, "boundary_and_regression": 0}
    per_cat_total = {"core": 0, "boundary_and_regression": 0}
    per_sub_pass = {"core": 0, "edge": 0, "legacy": 0}
    per_sub_total = {"core": 0, "edge": 0, "legacy": 0}
    case_results: List[Dict[str, Any]] = []
    total_inv_violations = 0
    deterministic_ok = True
    seen_actions: Set[str] = set()
    first_overall_diff: Optional[Dict[str, Any]] = None

    for idx, case in enumerate(CASES):
        cat = case["category"]
        sub = case["sub_category"]
        per_cat_total[cat] += 1
        per_sub_total[sub] += 1
        cid = case["id"]
        for act in case["workload"].get("actions", []):
            seen_actions.add(str(act.get("type", "")))
        try:
            out1 = run_fn(copy.deepcopy(case["workload"]))
            if idx < 5 or cid == "edge_19_complex_app_shell_stress_multi_modal_mutations":
                out2 = run_fn(copy.deepcopy(case["workload"]))
                if json.dumps(out1, sort_keys=True) != json.dumps(out2, sort_keys=True):
                    deterministic_ok = False
                    blockers.append(f"B7_NON_DETERMINISM:{cid}")
            ok, c_blockers, diffs, first_diff, inv_v = verify_case(case, out1)
            total_inv_violations += inv_v
        except Exception as exc:
            ok = False
            c_blockers = [f"B0_NON_RUNNABLE_OR_CRASH:{cid}:{type(exc).__name__}:{exc}"]
            diffs = [str(exc)]
            first_diff = {"step": "exception", "field": type(exc).__name__, "expected": "no_exception", "actual": str(exc)}
            total_inv_violations += 1

        blockers.extend(c_blockers)
        if ok:
            per_cat_pass[cat] += 1
            per_sub_pass[sub] += 1
        elif first_overall_diff is None and first_diff is not None:
            first_overall_diff = {"case_id": cid, **first_diff}

        case_results.append({
            "id": cid,
            "category": cat,
            "sub_category": sub,
            "passed": ok,
            "first_diff": first_diff,
            "blockers": c_blockers[:4],
            "diffs": diffs[:4],
        })

    # Executable Test Quality dimension (15 pts)
    base_ok, base_rc, _ = _run_unittest_isolated(engine_path, BENCH_ROOT / "starter" / "test_base.py")
    companion_test = candidate_dir / "test.py"
    if companion_test.exists() and engine_filename == "engine.py":
        comp_ok, _, _ = _run_unittest_isolated(engine_path, companion_test)
    else:
        comp_ok = base_ok

    tq_checks = {
        "baseline_regression_8_pass": base_ok,
        "zero_oracle_invariant_violations": total_inv_violations == 0,
        "deterministic_execution": deterministic_ok,
        "all_10_action_types_verified": ALL_ACTION_TYPES.issubset(seen_actions) and total_inv_violations == 0,
        "companion_tests_pass": comp_ok,
    }
    tq_score = round(sum(1 for v in tq_checks.values() if v) / len(tq_checks), 4)
    tq_detail = {
        "score": tq_score,
        "checks": tq_checks,
        "baseline_exit_code": base_rc,
        "invariant_violations": total_inv_violations,
    }

    core_score = round(per_cat_pass["core"] / per_cat_total["core"], 4) if per_cat_total["core"] else 0.0
    boundary_score = (
        round(per_cat_pass["boundary_and_regression"] / per_cat_total["boundary_and_regression"], 4)
        if per_cat_total["boundary_and_regression"]
        else 0.0
    )

    uniq_blockers = list(dict.fromkeys(blockers))
    weighted_total = round(
        dim_weights["core_behavior"] * core_score
        + dim_weights["boundary_and_regression"] * boundary_score
        + dim_weights["code_quality"] * cq["score"]
        + dim_weights["test_quality"] * tq_score
        + dim_weights["modification_scope"] * ms["score"]
        + dim_weights["code_style"] * cs["score"],
        4,
    )
    total_passed = sum(1 for r in case_results if r["passed"])
    overall_pass = (
        total_passed == len(CASES)
        and base_ok
        and len(uniq_blockers) == 0
        and cq["score"] >= 0.8
        and tq_score >= 0.8
        and ms["score"] == 1.0
        and cs["score"] >= 0.8
    )

    return {
        "passed": overall_pass,
        "cases_passed": total_passed,
        "cases_total": len(CASES),
        "by_category": {c: {"passed": per_cat_pass[c], "total": per_cat_total[c]} for c in ("core", "boundary_and_regression")},
        "by_sub_category": {s: {"passed": per_sub_pass[s], "total": per_sub_total[s]} for s in ("core", "edge", "legacy")},
        "rubric": {
            "core_behavior": core_score,
            "core_behavior_pts": round(core_score * 40.0, 2),
            "boundary_and_regression": boundary_score,
            "boundary_and_regression_pts": round(boundary_score * 20.0, 2),
            "code_quality": cq["score"],
            "code_quality_pts": round(cq["score"] * 15.0, 2),
            "test_quality": tq_score,
            "test_quality_pts": round(tq_score * 15.0, 2),
            "modification_scope": ms["score"],
            "modification_scope_pts": round(ms["score"] * 5.0, 2),
            "code_style": cs["score"],
            "code_style_pts": round(cs["score"] * 5.0, 2),
            "weighted_total": weighted_total,
            "weighted_total_100": round(weighted_total * 100.0, 2),
        },
        "blocker_count": len(uniq_blockers),
        "blockers": uniq_blockers[:25],
        "first_diff": first_overall_diff,
        "code_quality": cq,
        "test_quality": tq_detail,
        "modification_scope": ms,
        "code_style": cs,
        "failed_cases": [r for r in case_results if not r["passed"]][:15],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--engine-file", default="engine.py")
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()
    res = evaluate_candidate(Path(args.candidate).resolve(), engine_filename=args.engine_file)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"RUNNER RESULT: passed={res['passed']} cases={res.get('cases_passed', 0)}/{res.get('cases_total', len(CASES))} "
        f"blockers={res.get('blocker_count', len(res.get('blockers', [])))} "
        f"rubric_100={res.get('rubric', {}).get('weighted_total_100', 0.0)}"
    )
    if not res["passed"]:
        if res.get("first_diff"):
            print(f"  FIRST DIFF: {json.dumps(res['first_diff'], ensure_ascii=False)}")
        for fc in res.get("failed_cases") or []:
            print(f"  FAIL {fc['id']}: first_diff={fc.get('first_diff')} blockers={fc['blockers'][:2]}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
