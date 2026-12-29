# Isolated Blind Model Trial — Order #22597 / Bid #86437

- **Model / Runner**: Antigravity Isolated Blind Subagent (Gemini series, `TypeName=self`, `Model=inherit`)
- **Subagent Session ID**: `5c2accf6d314f7d6fb6386970d8c63ac`
- **Isolation Boundary**: Executed exclusively inside `/tmp/blind_trial_22597` containing ONLY `instruction.md`, `task.md`, and `starter/*` (zero access to `solution/`, `answer/`, `tests/`, `verify/`, `RUBRIC.md`, or `verify.py`).
- **Scoring Integrity**: Unedited candidate `trial/engine.py` evaluated verbatim via offline `--network=none` Docker image `b6-22597:latest` and host verifier.

---

# Engineering Notes — Order #22597 (`browser-focus-traversal-modal-22597`)

## Implementation Summary (`starter/engine.py`)

Implemented the full HTML/WAI-ARIA keyboard focus traversal, nested modal focus trapping, and deterministic 5-tier focus restoration engine using only the Python 3.12 standard library.

### Key Architectural Choices

1. **Iterative Pre-order DOM Indexing (`DomIndex` & `_build_dom_index`)**:
   - Performs an iterative DFS from the document root (avoiding Python recursion limits on deep DOM trees; paired with iterative `_clone_dom` for input immutability).
   - Assigns each node `[dom_order, subtree_end)` so subtree containment (`is_in_scope`) runs in O(1), forward pre-order of any subtree is a contiguous slice `preorder[dom_order:subtree_end]`, and reverse pre-order is `reversed(...)`.
   - Computes inherited CSS `visibility` (default `"visible"`, overridable by explicit `"visible"` descendant), non-overridable subtree blocking (`hidden`, `display == "none"`, `inert`, with `style` dict/string fallback), self-only `disabled`, and `effective_tabindex` (parsing ASCII integer strings while ignoring `bool`).
   - Rebuilds `DomIndex` only on DOM mutations (`set_attr`, `remove_node`, `insert_node`) and refreshes `ScopeOrder` only on DOM or `modal_stack` changes.

2. **Sequential Order & `tabindex < 0` Stepping (`ScopeOrder` & `_step_tab`)**:
   - Partitions sequentially focusable nodes in `scope_root` into Group A (`tabindex > 0`, sorted by `(tabindex, dom_order)`) followed by Group B (`tabindex == 0`, in `dom_order`), tracking parallel `group_b_dom_orders` for `bisect` O(log N) interior `tabindex < 0` exit (`tab` -> next Group B after `d` else `order[0]`; `shift_tab` -> previous Group B before `d` else `Group A[-1]` else `order[-1]`).
   - Handles `scope_root` with `tabindex < 0` (`tab -> order[0]`, `shift_tab -> order[-1]`) and empty `order` rules (preserving an already-focused in-scope programmatic node, or focusing focusable `modal_root` when inside a modal).

3. **Nested Modal Stack & Unwinding (`ModalFrame`)**:
   - Supports arbitrary nesting for both portal-sibling and DOM-nested modals.
   - Initial modal focus strictly enforces: (1) first focusable strict descendant in DOM pre-order with `autofocus=True` (including `tabindex < 0`), (2) first sequentially focusable strict descendant (`order` excluding `modal_root`), (3) focusable `modal_root`, (4) `None`.
   - `close_modal(modal_id)` and `remove_node` detaching an open modal subtree unwind `modal_stack[k:]` from the outermost affected modal `k` and restore using `modal_stack[k]`'s saved trigger and anchor.

4. **Anchor Maintenance & 5-Tier Restoration (`DomAnchor` & `_restore_focus`)**:
   - Captures `(parent_id, child_index, ancestor_ids)` on `open_modal`. While the trigger remains connected, live DOM position is always authoritative (and refreshed into `DomAnchor(..., detached=True)` right before detachment if the trigger or an ancestor is removed).
   - Once detached, subsequent `insert_node` and `remove_node` operations in `anchor.parent_id` adjust `anchor.child_index` (`+1` / `-1` when the mutated index is `< anchor.child_index`), preserving exact following/preceding sibling boundaries.
   - Executes Step 0 (`"trigger"`) followed by Tiers 1–5 (`"following_sibling"`, `"preceding_sibling"`, `"focusable_ancestor"` stopping before `scope_root`, `"scope_first_sequential"` honoring positive `tabindex` and excluding `scope_root`, and `"scope_root"` / `"none"`), including the `target_id is None` distinction between document scope (`"none"`) and outer modal scope (Tier 4 -> Tier 5).

## Verification
- Baseline smoke suite: `python3 -m unittest test_base.py -v` (8/8 passed) and `python3 engine.py sample.json`.
- Comprehensive self-test suite: `test_self.py` (33/33 passed) covering native tags, `href`/`tabindex` parsing, `disabled`/`hidden`/`display:none`/`inert`/`visibility` inheritance & overrides, positive/negative `tabindex` stepping, empty-order semantics, nested modal trapping & unwinding, all 5 restoration tiers, anchor index adjustments, live `set_attr`/`remove_node` recovery, deep DOM (1,500 levels), payload immutability, determinism, and trace schema invariants.
