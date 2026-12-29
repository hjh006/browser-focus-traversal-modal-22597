# 键盘焦点遍历与恢复：tabindex、隐藏/禁用元素、嵌套 modal、触发器移除时回退（Order #22597 / Bid #86437）

## Overview

You are given a baseline Python 3.12 keyboard focus traversal engine (`starter/engine.py`) that passes all 8 flat-DOM smoke tests in `starter/test_base.py`, but lacks HTML/WAI-ARIA focusability filtering, `tabindex` ordering and `tabindex=-1` programmatic focus, nested modal focus traps, and deterministic focus restoration when a modal trigger or active element is removed, hidden, disabled, or made inert.

Implement the complete deterministic engine in **`engine.py`** (Python 3.12 standard library only) while preserving the `run(payload)` API, CLI interface, output schema, and all 8 baseline tests.

---

## Input / Output Contract

`run(payload: dict) -> dict` accepts:
- `dom`: root DOM node dictionary `{id, tag, children?, tabindex?, href?, disabled?, hidden?, inert?, display?, visibility?, autofocus?, style?}`:
  - `id` (`str`): unique node identifier.
  - `tag` (`str`, case-insensitive, default `"div"`).
  - `children` (`list[dict]`, optional, default `[]`).
  - `tabindex` (`int | str | None`, optional): explicit integer (`bool` ignored; numeric strings like `"0"`, `"-1"`, `"2"` parsed as `int`; invalid/unset treated as `None`).
  - `href` (`str | None`, optional): used for native focusability of `<a>` and `<area>` (must be a non-empty, non-whitespace string).
  - `disabled` (`bool`, default `False`), `hidden` (`bool`, default `False`), `inert` (`bool`, default `False`), `autofocus` (`bool`, default `False`).
  - `display` (`str | None`, optional; also falls back to `style.display` if absent) and `visibility` (`str | None`, optional; also falls back to `style.visibility` if absent), matched case-insensitively.
- `initial_focus` (`str | None`, optional, default `None`): if provided and programmatically focusable in document scope, sets initial `active_element` before running `actions`; otherwise `None`.
- `actions`: ordered list of action dicts:
  - `{"type": "tab"}` — advance sequential focus within active scope.
  - `{"type": "shift_tab"}` — step sequential focus backwards within active scope.
  - `{"type": "focus", "id": "<node_id>"}` — programmatically focus `<node_id>` if it exists, lies in active scope, and is focusable (including `tabindex < 0`); otherwise rejected (`ok: false`, state unchanged).
  - `{"type": "blur"}` — set `active_element = None` (`ok: true`).
  - `{"type": "open_modal", "modal_id": "<id>", "trigger_id": "<id>|null"}` — push modal frame onto `modal_stack` and move focus into modal. Rejected (`ok: false`) if `modal_id` does not exist, equals document root, or is already open.
  - `{"type": "close_modal", "modal_id": "<id>|null"}` — close top modal (when `modal_id` is omitted/`None`) or force-close modal `<id>` and unwind all nested modals above it, restoring focus to that modal's trigger/fallback. Rejected (`ok: false`) if stack is empty or `modal_id` is not open.
  - `{"type": "set_attr", "id": "<node_id>", "attrs": {...}}` — mutate node attributes (`tabindex`, `href`, `disabled`, `hidden`, `inert`, `display`, `visibility`, `autofocus`, `tag`, `style`). Setting `visibility: None` or `tabindex: None` clears the explicit attribute. If the current `active_element` becomes unfocusable, immediately executes the 5-tier restoration fallback within the active scope. Rejected (`ok: false`) if `<node_id>` is missing.
  - `{"type": "remove_node", "id": "<node_id>"}` — detach `<node_id>` and its subtree. Rejected (`ok: false`) if missing or equal to document root. Unwinds any open modal contained in the removed subtree (restoring outermost removed modal's trigger/fallback) or recovers focus if `active_element` was inside the removed subtree.
  - `{"type": "insert_node", "parent_id": "<id>", "node": {...}, "index": int|null}` — insert new subtree under `parent_id` (`index: None` appends; otherwise clamped to `[0, len(children)]`). Rejected (`ok: false`) if `parent_id` is missing or any ID in the inserted subtree duplicates an existing or sibling ID.
  - `{"type": "get_focus_order"}` — compute sequential focus order of active scope and record it in `trace[step]["focus_order"]`.

Returns JSON dict:
```json
{
  "status": "ok",
  "active_element": "btn2",
  "modal_stack": ["m1"],
  "active_scope": "m1",
  "focus_order": ["m1_input", "m1_ok"],
  "trace": [
    {
      "step": 0,
      "type": "tab",
      "ok": true,
      "active_element": "m1_ok",
      "modal_stack": ["m1"],
      "active_scope": "m1",
      "candidate_sequence": ["m1_input", "m1_ok"],
      "focus_order": null,
      "restoration": null
    }
  ]
}
```
- `active_scope` is `modal_stack[-1]` if `modal_stack` is non-empty, else the document root `id`.
- `candidate_sequence` is the active scope's post-action sequential focus order at EVERY step (matching `focus_path.json` tracing).
- `focus_order` inside a trace step is populated ONLY for `type == "get_focus_order"`, else `None`.
- `restoration` inside a trace step is populated ONLY when focus restoration/recovery executes (`close_modal`, open-modal removal, or live invalidation/removal of `active_element`), taking one of: `"trigger"`, `"following_sibling"`, `"preceding_sibling"`, `"focusable_ancestor"`, `"scope_first_sequential"`, `"scope_root"`, `"none"`; otherwise `None`.

---

## Exact Behavioral Specification

### 1. Focusability, Disabled, Hidden, Display, Inert & Visibility Rules
A node is **not focusable** (neither sequentially nor programmatically) if ANY of the following holds:
1. `disabled == True` on the node itself (`disabled` does **not** automatically disable descendants of a container).
2. `hidden == True`, `display == "none"`, or `inert == True` on the node itself **or any ancestor** (non-overridable subtree blocking).
3. Effective CSS `visibility != "visible"`. Effective `visibility` inherits top-down from the document root (default `"visible"`):
   - An ancestor with `visibility == "hidden"` or `"collapse"` blocks inheriting descendants.
   - A descendant with explicit `visibility == "visible"` overrides an ancestor's `visibility == "hidden"` / `"collapse"` (and its own inheriting children inherit `"visible"`), **unless** blocked by `disabled` (self) or `hidden` / `display == "none"` / `inert` (self or ancestor).

For nodes passing checks 1–3, effective `tabindex` is:
- Explicit integer `tabindex` if set;
- Else `0` if natively focusable: `tag in {"button", "input", "select", "textarea", "summary", "iframe"}` OR `(tag in {"a", "area"} and isinstance(href, str) and href.strip() != "")`;
- Else `None` (not focusable).

Classification:
- `effective_tabindex >= 0`: **sequentially AND programmatically focusable**.
- `effective_tabindex < 0` (e.g. `-1`): **programmatically focusable (`focus(id)`) ONLY**; excluded from sequential `candidate_sequence` / `focus_order` / `tab` / `shift_tab` loops.

### 2. Sequential Focus Order & `tabindex < 0` Stepping
Within `scope_root`, perform pre-order depth-first traversal (`dom_order = 0, 1, 2, ...`):
- **Group A (`tabindex > 0`)**: sorted ascending by `(effective_tabindex, dom_order)`.
- **Group B (`tabindex == 0`)**: ordered ascending by `dom_order`.
- `order = Group A + Group B`.

Stepping rules for `tab` / `shift_tab`:
1. **Empty `order`**:
   - If `active_element` is already connected, in `scope_root`, and programmatically focusable (e.g. `tabindex = -1` modal container), keep `active_element` unchanged.
   - Else if inside an open modal and `scope_root` is programmatically focusable, focus `scope_root`.
   - Else `None`.
2. **`active_element` is `None` or outside `scope_root`**:
   - `tab -> order[0]`; `shift_tab -> order[-1]`.
3. **`active_element` is in `order` at index `idx`**:
   - `tab -> order[(idx + 1) % len(order)]`; `shift_tab -> order[(idx - 1) % len(order)]`.
4. **`active_element` is inside `scope_root` with `tabindex < 0` (not in `order`)**:
   - If `active_element` IS `scope_root`: `tab -> order[0]`, `shift_tab -> order[-1]`.
   - If `active_element` is an interior node at `dom_order = d`:
     - `tab`: first node in Group B (`tabindex == 0`) with `dom_order > d`; if none, wrap to `order[0]`.
     - `shift_tab`: last node in Group B (`tabindex == 0`) with `dom_order < d`; if none, go to `Group A[-1]` if Group A is non-empty, else wrap to `order[-1]`.

### 3. Nested Modal Focus Traps (`open_modal` / `close_modal`)
- `open_modal(modal_id, trigger_id=None)`:
  - Resolves `saved_trigger = trigger_id if trigger_id is not None else active_element`, and captures its DOM position anchor `(parent_id, child_index, ancestor_ids)` if currently in the DOM.
  - Pushes frame onto `modal_stack`; both portal-sibling modals and DOM-nested modals are supported identically.
  - Initial modal focus selection priority:
    1. First focusable descendant (strict descendant, including `tabindex < 0`) in DOM pre-order with `autofocus == True`.
    2. First sequentially focusable strict descendant (`order` excluding `modal_root`).
    3. `modal_root` itself if programmatically focusable (e.g. `tabindex = -1` or `0`).
    4. `None`.
- While `modal_stack` is non-empty, `tab`, `shift_tab`, `focus`, and `get_focus_order` operate strictly inside `scope_root = modal_stack[-1]`. Programmatic `focus()` on any node outside `scope_root` returns `ok: false`.
- `close_modal(modal_id=None)`:
  - Pops top frame (if `modal_id is None`) or finds `modal_id` at index `k` and unwinds `modal_stack[k:]` (all nested child modals opened above it).
  - Restores focus using `modal_stack[k]`'s saved trigger & anchor within the newly active scope (`modal_stack[k-1]` if `k > 0`, else document root).
- `remove_node` detaching a subtree containing one or more open modals finds the outermost (lowest-index) removed modal `k`, unwinds `modal_stack[k:]`, and restores focus using `modal_stack[k]`'s saved trigger & anchor.

### 4. Deterministic 5-Tier Restoration Fallback
Triggered on `close_modal`, open-modal removal, or live `remove_node` / `set_attr` that makes `active_element` disconnected, outside active scope, or unfocusable:
- If `target_id is None`:
  - Returning to document scope (`modal_stack` empty): focus `None` (`restoration = "none"`).
  - Returning to an outer modal (`modal_stack` non-empty): execute Tier 4 -> Tier 5 within the outer modal.
- **Step 0 (`"trigger"`)**: If `target_id` is connected, inside `scope_root`, and focusable (sequentially or programmatically), focus `target_id`.
- Otherwise resolve `target_id`'s container `P`, following siblings, preceding siblings (nearest first), and ancestor chain `[P, P.parent, ...]` from its live DOM position (if still connected) or its saved removal anchor (refreshed at detachment time and index-adjusted for subsequent sibling insertions/removals in `P`):
  - **Tier 1 (`"following_sibling"`)**: If `P` is connected and inside `scope_root`, scan following siblings in DOM order and return the first **sequentially focusable** node in forward pre-order of each sibling's subtree.
  - **Tier 2 (`"preceding_sibling"`)**: If `P` is connected and inside `scope_root`, scan preceding siblings nearest-first and return the first **sequentially focusable** node in **reverse** pre-order of each sibling's subtree.
  - **Tier 3 (`"focusable_ancestor"`)**: Walk original ancestors `[P, P.parent, ...]` stopping **before** `scope_root`; return the first ancestor that is connected, inside `scope_root`, and **focusable** (including `tabindex < 0`, e.g., `<section tabindex="-1">`).
  - **Tier 4 (`"scope_first_sequential"`)**: Return the first sequentially focusable **strict descendant** in `scope_root` (honoring positive `tabindex` order).
  - **Tier 5 (`"scope_root"` / `"none"`)**: If `scope_root` itself is programmatically focusable (e.g., `tabindex = -1`), return `scope_root` (`"scope_root"`); otherwise return `None` (`"none"`).

---

## Constraints
- Python 3.12 standard library only (`from __future__ import annotations`, zero third-party packages).
- Edit only `engine.py`; do not tamper with verifier or test files.
- 100% deterministic across repeated invocations.
