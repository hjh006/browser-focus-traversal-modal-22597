# Starter Workspace — `browser-focus-traversal-modal-22597`

Baseline Python 3.12 keyboard focus traversal engine (`engine.py`) passing 8 flat-DOM smoke tests (`test_base.py`).

Advanced HTML/WAI-ARIA focus semantics are not yet implemented:
- positive `tabindex` ordering and `tabindex=-1` programmatic-only focus
- `disabled`, `hidden`, `display:none`, `inert`, and `visibility:hidden` (with `visibility:visible` descendant override)
- nested modal focus traps (`open_modal` / `close_modal`, `autofocus`, outer-modal unwinding)
- deterministic 5-tier focus restoration fallback when a modal trigger or active element is removed, hidden, disabled, or made inert

```bash
python3 -m unittest test_base.py -v
python3 engine.py sample.json
```

See `../task.md` and `../instruction.md` for the full specification. Use Python 3.12 standard library only.
