# Sources, Provenance, Per-File Inventory & Licensing (`SOURCES.md`) — Order #22597 / Bid #86437

## 1. Provenance & Originality

- **Order & Bid Reference**: Built specifically for ClawHunt **Order #22597** (`Bid #86437` · B6 Feature Implementation · 浏览器引擎 · 专家 · `#13584` · "键盘焦点遍历与恢复，tabindex、隐藏/禁用元素、嵌套 modal、触发器移除时回退").
- **100% Original Synthetic Engineering**: Every source file, synthetic DOM/action fixture, independent flattened-order oracle, deliberate negative control, mutation test suite, and documentation file in this deliverable was authored from scratch specifically for Order #22597 / Bid #86437.
- **Conceptual Standards Reference Only (Zero Copied Code)**:
  - WHATWG HTML Living Standard — Focus (§6.6 Focus, Sequential Focus Navigation Order, `tabindex`, `autofocus`, `inert`, `hidden`).
  - W3C CSS Basic Box / Display & Visibility inheritance (`display: none` non-overridable subtree suppression vs `visibility: hidden`/`collapse` with descendant `visibility: visible` override).
  - W3C WAI-ARIA Authoring Practices Guide (APG) — Dialog (Modal) Pattern (focus containment, nested dialogs, focus restoration on close).
- **Zero Restricted Data or External Packages**: Contains zero copied third-party source code, external datasets, credentials, secrets, or PII.

## 2. Per-File Code, Synthetic Data, Trial & Dependency Manifest

| Path / Component | Origin & Type | License / Status |
| :--- | :--- | :--- |
| `starter/engine.py`, `starter/test_base.py`, `starter/sample.json`, `starter/SEED.txt`, `starter/README.md` | Original synthetic starter workspace & 8 baseline smoke tests | Original work (MIT; see Section 3) |
| `answer/engine.py`, `answer/test.py`, `answer/answer.patch`, `answer/solve.sh`, `answer/notes.md` (mirrored identically in `solution/` for Harbor compatibility) | Original synthetic reference implementation, 22 self-tests, unified patch, apply script & engineering notes | Original work (MIT; see Section 3) |
| `verify/oracle.py`, `verify/cases.py`, `verify/synthetic_data.json`, `verify/faulty_engine.py`, `verify/runner.py`, `verify/weights.json`, `verify/mutation.json`, `verify/__init__.py` | Original independent flattened-order oracle, 45 synthetic test fixtures, deliberate faulty negative control, 6-dim 100-pt rubric evaluator, and 10 semantic mutants | Original work (MIT; see Section 3) |
| `check.py`, `verify.py`, `tests/test.sh`, `focus_path.json`, `evidence/*` | Original offline verification CLI, Harbor verifier entrypoint, generated focus path trace, and real host/Docker execution logs | Original work (MIT; see Section 3) |
| `task.toml`, `instruction.md`, `task.md`, `README.md`, `ENVIRONMENT.md`, `RUBRIC.md`, `BLOCKING.md`, `SOURCES.md`, `SHA256SUMS`, `environment/Dockerfile` | Original benchmark specification, documentation, integrity manifest & container definition | Original work (MIT; see Section 3) |
| `trial/` (Blind Model Trial) | Independently generated candidate and original replay evidence; 45/45 cases, 100.0/100, 0 blockers | Original materials within confirmed scope |
| Python 3.12 Standard Library (`ast`, `copy`, `dataclasses`, `difflib`, `hashlib`, `importlib`, `json`, `pathlib`, `shutil`, `subprocess`, `sys`, `tempfile`, `typing`, `unittest`) | Runtime dependency (`stdlib_only = true`, zero third-party pip packages) | Python Software Foundation License Version 2 (PSF-2.0) |
| `python:3.12-slim` Docker Base Image | Offline container runtime (`network = false`) | Official Docker Library / Debian + PSF-2.0 base layers |

## 3. Licensing, Public Visibility & AI Training/Evaluation/Modification Authorization Status

- **AUTHORIZATION_STATUS**: `CONFIRMED`
- **Rightsholder confirmation (2026-12-29)**: Simon Huang / PhoenAIx Studio explicitly confirmed publication of this repository and authorized MIT licensing of the original materials they own or have authority to license, including AI training, evaluation, benchmarking and derivative modification. The MIT license is recorded in `LICENSE`. This grant applies only to the independently produced original materials covered by that authority; it does not relicense third-party components or override upstream contractual restrictions. Python 3.12 stdlib and the base container retain their respective original licenses.
- **Blind trial evidence**: The independently produced candidate and its original replay evidence are preserved under `trial/` (see `trial/ATTEMPT.md`, `trial/engine.py`, and `trial/review.json`). The recorded blind-trial result is 45/45 cases, rubric 100.0/100, 0 blockers; this is distinct from the reference solution and is not a new rerun by the submitting agent.


The complete immutable file inventory and current SHA-256 digests are in `SHA256SUMS`; original trial records are retained without editing.
