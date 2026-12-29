# Scoring Rubric — `browser-focus-traversal-modal-22597` (Order #22597 / Bid #86437)

100% executable via `verify/runner.py` and `check.py` (with `verify.py` alias), implementing the exact 6-dimension 100-point rubric from Bid #86437 plus 9 hard blocking gates (`BLOCKING.md`).

| Dimension | Weight | Points | Executable Check (`verify/runner.py`) | Pass Threshold |
| :--- | ---: | ---: | :--- | :--- |
| **1. Core Behavior (核心行为)** | **40%** | **40** | **20/20** `core` hidden scenarios covering positive `tabindex` ordering & DOM ties, `tabindex=-1` programmatic-only focus & exit, `disabled`/`hidden`/`display:none`/`inert` subtree filtering, `visibility:hidden` + `visibility:visible` override, modal trapping & `autofocus`, 3-level nested modal LIFO & outer unwind, all 5 trigger-removed fallback tiers, and live active-element removal/invalidation | 20/20 PASS |
| **2. Boundary & Regression (边界与回归)** | **20%** | **20** | **25/25** `boundary_and_regression` scenarios (`19` edge cases: empty modal, parent removed, interleaved sibling mutations, sibling wrapper search, modal node removed while open, portal vs DOM-nested modals, trigger outside outer modal scope, `visibility:collapse`, live `tabindex` transitions, invalid/noop actions, 40-node app-shell stress + `6` legacy flat-DOM regression cases) | 25/25 PASS |
| **3. Code Quality (代码质量)** | **15%** | **15** | AST audit (`evaluate_code_quality`): stdlib-only imports, zero bare `except:`, zero hardcoded test cheat literals, modular decomposition (`>= 8` functions), zero stray debug prints | `>= 0.80` (reference: `1.00` = 15/15) |
| **4. Test Quality (测试质量)** | **15%** | **15** | Executable test verification (`tq_checks`): 8/8 `starter/test_base.py` baseline pass, zero independent oracle invariant violations across all 45 cases, bit-identical determinism on deep-copied inputs, all 10 action types verified, companion self-tests (`answer/test.py` 22/22) pass; plus `check.py --all` 10/10 mutation kill gate & negative control rejection | `>= 0.80` (reference: `1.00` = 15/15; 10/10 mutants killed) |
| **5. Modification Scope (修改范围)** | **5%** | **5** | Unified diff & workspace scope check (`evaluate_modification_scope`): single target `engine.py`, zero verifier tampering, non-empty patch vs `starter/engine.py`, bounded line count (`<= 1200`), preserved `run(payload)` entrypoint | `1.00` required (5/5) |
| **6. Code Style (代码规范)** | **5%** | **5** | AST + lexical PEP 8 audit (`evaluate_code_style`): zero tabs, zero trailing whitespace, max line length `<= 140`, module docstring, zero unused imports, `from __future__ import annotations` | `>= 0.80` (reference: `1.00` = 5/5) |
| **Total** | **100%** | **100** | Zero blockers (`BLOCKING.md`) + 45/45 hidden cases + 8/8 baseline + 10/10 semantic mutants killed | **100.0 / 100** |

```bash
python3 check.py --all --report-out evidence/report.json
bash tests/test.sh answer
```
