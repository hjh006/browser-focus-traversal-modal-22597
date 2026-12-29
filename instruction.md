# Instruction — `browser-focus-traversal-modal-22597`

Implement full HTML/WAI-ARIA keyboard focus traversal, nested modal focus trapping, and deterministic focus restoration in `/workspace/engine.py` per `task.md`:

1. **Focusability & Subtree Filtering**:
   - Natively focusable tags (`button`, `input`, `select`, `textarea`, `summary`, `iframe`, and `a`/`area` with non-empty non-whitespace `href`) default to effective `tabindex = 0`; explicit integer `tabindex >= 0` is sequentially focusable; explicit `tabindex < 0` (`-1`) is **programmatically focusable (`focus(id)`) ONLY** and excluded from Tab/Shift+Tab order.
   - Exclude any node with `disabled=True` on itself, or `hidden=True`, `display == "none"`, or `inert=True` on itself or any ancestor (non-overridable).
   - Resolve `visibility` via CSS inheritance (root defaults to `"visible"`): `"hidden"` / `"collapse"` excludes the node and inheriting descendants, EXCEPT an explicit descendant `visibility == "visible"` overrides it (unless blocked by `disabled`, `hidden`, `display == "none"`, or `inert`).

2. **Sequential Order & `tabindex < 0` Deterministic Tab Exit**:
   - Partition sequentially focusable nodes in the active scope into positive `tabindex > 0` sorted ascending by `(tabindex, dom_order)` FIRST, followed by `tabindex == 0` in `dom_order`, wrapping cyclically on `tab` and `shift_tab`.
   - When `active_element` has `tabindex < 0`: if it is `scope_root`, `tab -> order[0]` and `shift_tab -> order[-1]`; if it is an interior node, `tab` moves to the next `tabindex == 0` node with `dom_order > dom_order(active)` (wrapping to `order[0]`), and `shift_tab` moves to the previous `tabindex == 0` node with `dom_order < dom_order(active)` (falling back to the last positive `tabindex` node if any, else `order[-1]`).

3. **Nested Modal Focus Traps (`open_modal` / `close_modal`)**:
   - Push modal frames saving `trigger_id` (explicit `trigger_id` or current `active_element`) and DOM position anchor; strictly restrict `tab`, `shift_tab`, `focus`, and `get_focus_order` to the topmost open modal subtree.
   - Initial modal focus priority: first focusable `autofocus=True` descendant (DOM pre-order) -> first sequentially focusable descendant -> focusable modal root (e.g., `tabindex=-1`) -> `None`.
   - Support arbitrary nesting (`M1 -> M2 -> M3`), including unwinding nested child modals when an outer modal is force-closed (`close_modal(modal_id)`) or detached via `remove_node`.

4. **Deterministic 5-Tier Focus Restoration Fallback**:
   - On `close_modal`, modal removal, or live `remove_node`/`set_attr` invalidating `active_element`, restore directly to the saved trigger (`"trigger"`) if connected, inside the active scope, and focusable; otherwise execute tiers in exact order:
     1. `"following_sibling"` — nearest sequentially focusable node (pre-order) in following siblings within the original parent container;
     2. `"preceding_sibling"` — nearest sequentially focusable node (reverse pre-order) in preceding siblings within that container;
     3. `"focusable_ancestor"` — nearest focusable ancestor (including `tabindex=-1`) strictly inside the active scope (stopping before `scope_root`);
     4. `"scope_first_sequential"` — first sequentially focusable descendant in the active scope;
     5. `"scope_root"` if `scope_root` is focusable (e.g., `tabindex=-1`), else `"none"` (`None`).

Verify baseline tests via `python3 -m unittest test_base.py -v` and `python3 engine.py sample.json`. Use Python 3.12 standard library only and edit only `engine.py`.
