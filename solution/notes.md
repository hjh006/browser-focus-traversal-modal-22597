# Reference Implementation Notes — Order #22597 / Bid #86437 (`browser-focus-traversal-modal-22597`)

## Architecture & Engineering Rationale

1. **DOM Focusability & Visibility Resolution (`_focus_kind`, `_is_subtree_blocked`, `_effective_visibility`)**:
   - Natively focusable elements (`button`, `input`, `select`, `textarea`, `summary`, `iframe`, and `a`/`area` with non-empty non-whitespace `href`) receive default effective `tabindex = 0`; explicit integer `tabindex` (including parsed integer strings, excluding `bool`) overrides the default.
   - `disabled=True` blocks the element itself; `hidden=True`, `display == "none"`, and `inert=True` cascade non-overridably across the entire descendant subtree.
   - `visibility` resolves via CSS inheritance (walking up to the nearest explicit `visibility`, defaulting to `"visible"` at the document root), so a descendant with `visibility == "visible"` overrides an ancestor's `visibility == "hidden"` / `"collapse"` unless blocked by `disabled`, `hidden`, `display:none`, or `inert`.

2. **Sequential Focus Order & `tabindex=-1` Programmatic Exit (`_compute_sequential_order`, `_step_sequential_focus`)**:
   - Within the active scope root, sequentially focusable nodes (`effective_tabindex >= 0`) are partitioned into positive `tabindex > 0` sorted by `(tabindex, dom_order)` followed by `tabindex == 0` in `dom_order`, with cyclic wrapping for both `tab` and `shift_tab`.
   - Elements with `tabindex < 0` are excluded from `candidate_sequence` and `focus_order`, allowed via programmatic `focus(id)`, and step deterministically on `tab`/`shift_tab`: from the `scope_root` itself to `order[0]`/`order[-1]`, and from an interior `tabindex < 0` element to the next/previous `tabindex == 0` element by DOM order (wrapping cleanly through positive `tabindex` when crossing boundaries).

3. **Nested Modal Focus Traps & Unwinding (`_handle_open_modal`, `_handle_close_modal`, `_handle_remove_node`)**:
   - Each open modal frame stores `(modal_id, trigger_id, anchor)`. Both sequential stepping and programmatic `focus(id)` are strictly bounded to the topmost modal's subtree (`_is_in_scope`).
   - Initial modal focus prioritizes: focusable `autofocus` descendant (DOM pre-order) -> first sequentially focusable descendant -> modal root if focusable (`tabindex=-1` or `0`) -> `None`.
   - Closing or DOM-removing an outer modal `M_k` unwinds `modal_stack[k:]` cleanly and restores focus using `M_k`'s saved trigger/anchor inside the newly active parent scope.

4. **Deterministic 5-Tier Restoration Fallback (`_restore_focus`)**:
   - Triggered on `close_modal`, modal removal, or live `remove_node`/`set_attr` invalidating `active_element`.
   - Attempts Step 0 direct trigger restoration if connected, in scope, and focusable; otherwise executes the exact 5-tier chain: (1) nearest sequentially focusable following sibling/descendant in original parent container, (2) nearest sequentially focusable preceding sibling/descendant, (3) nearest focusable ancestor strictly inside active scope (including `tabindex=-1`), (4) first sequentially focusable descendant in active scope, (5) focusable `scope_root` (`tabindex=-1`), else `None`.
   - Trigger anchors track live sibling index shifts on `insert_node` and `remove_node` after detachment so fallback remains exact even under interleaved DOM mutations.
