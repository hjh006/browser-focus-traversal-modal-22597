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
| `starter/engine.py`, `starter/test_base.py`, `starter/sample.json`, `starter/SEED.txt`, `starter/README.md` | Original synthetic starter workspace & 8 baseline smoke tests | Original work (final license & AI training grant pending confirmation; see Section 3) |
| `answer/engine.py`, `answer/test.py`, `answer/answer.patch`, `answer/solve.sh`, `answer/notes.md` (mirrored identically in `solution/` for Harbor compatibility) | Original synthetic reference implementation, 22 self-tests, unified patch, apply script & engineering notes | Original work (pending final confirmation; see Section 3) |
| `verify/oracle.py`, `verify/cases.py`, `verify/synthetic_data.json`, `verify/faulty_engine.py`, `verify/runner.py`, `verify/weights.json`, `verify/mutation.json`, `verify/__init__.py` | Original independent flattened-order oracle, 45 synthetic test fixtures, deliberate faulty negative control, 6-dim 100-pt rubric evaluator, and 10 semantic mutants | Original work (pending final confirmation; see Section 3) |
| `check.py`, `verify.py`, `tests/test.sh`, `focus_path.json`, `evidence/*` | Original offline verification CLI, Harbor verifier entrypoint, generated focus path trace, and real host/Docker execution logs | Original work (pending final confirmation; see Section 3) |
| `task.toml`, `instruction.md`, `task.md`, `README.md`, `ENVIRONMENT.md`, `RUBRIC.md`, `BLOCKING.md`, `SOURCES.md`, `SHA256SUMS`, `environment/Dockerfile` | Original benchmark specification, documentation, integrity manifest & container definition | Original work (pending final confirmation; see Section 3) |
| `trial/` (Blind Model Trial) | **Not included / not fabricated** — no synthetic or fabricated blind-trial artifacts are present in this deliverable | N/A (`NOT_INCLUDED`) |
| Python 3.12 Standard Library (`ast`, `copy`, `dataclasses`, `difflib`, `hashlib`, `importlib`, `json`, `pathlib`, `shutil`, `subprocess`, `sys`, `tempfile`, `typing`, `unittest`) | Runtime dependency (`stdlib_only = true`, zero third-party pip packages) | Python Software Foundation License Version 2 (PSF-2.0) |
| `python:3.12-slim` Docker Base Image | Offline container runtime (`network = false`) | Official Docker Library / Debian + PSF-2.0 base layers |

## 3. Licensing, Public Visibility & AI Training/Evaluation/Modification Authorization Status

- **AUTHORIZATION_STATUS**: `PENDING_RIGHTSHOLDER_CONFIRMATION`
- **Confirmation Note**: Final license terms, explicit authorization for AI model training / evaluation / derivative modification, and public repository visibility for this deliverable remain **pending formal confirmation by Simon & PhoenAIx_Codex** before any public release or downstream training distribution.
