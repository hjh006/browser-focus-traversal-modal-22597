# Hard Blocking Failure Definitions (`BLOCKING.md`) — Order #22597 / Bid #86437

Any triggered blocker below results in immediate verification failure (`passed = false`, `reward = 0`), regardless of partial rubric score.

| Blocker Code | Trigger Condition |
| :--- | :--- |
| `B0_NON_RUNNABLE_OR_CRASH` | `engine.py` missing, fails to import, lacks callable `run(payload)`, or raises an unhandled exception on any case. |
| `B1_SCHEMA_CONTRACT` | Output is not a JSON `dict`, `status != "ok"`, missing required top-level keys (`status`, `active_element`, `modal_stack`, `active_scope`, `focus_order`, `trace`), mismatched trace length, or trace entry missing required fields (`step`, `type`, `ok`, `active_element`, `modal_stack`, `active_scope`, `candidate_sequence`, `focus_order`, `restoration`). |
| `B2_TABINDEX_ORDERING` | Positive `tabindex` elements not ordered ahead of `tabindex == 0`, broken DOM pre-order tie-breaking for equal `tabindex`, `tabindex < 0` leaked into sequential Tab order / `candidate_sequence`, programmatic `focus()` rejected on `tabindex < 0`, or wrong Tab/Shift+Tab step out of `tabindex < 0`. |
| `B3_INVALID_HIDDEN_DISABLED_FOCUS` | Focus or `candidate_sequence` enters an invalid, non-focusable, `disabled=True`, `hidden=True`, `display="none"`, `inert=True` (self or ancestor), or `visibility="hidden"`/`"collapse"` control, OR fails to permit a valid descendant `visibility="visible"` override. |
| `B4_MODAL_ESCAPE_OR_NESTING` | Focus or `candidate_sequence` escapes the active topmost modal trap, wrong initial modal focus (`autofocus` -> first sequential -> focusable modal root -> `None`), broken nested modal stack (`M1 -> M2 -> M3`), or failed unwinding when an outer modal is force-closed or removed. |
| `B5_RESTORATION_FALLBACK_ERROR` | Wrong focus restoration after modal close (fails to restore valid trigger or diverges from the exact 5-tier fallback chain: `following_sibling` -> `preceding_sibling` -> `focusable_ancestor` -> `scope_first_sequential` -> `scope_root` -> `none`). |
| `B6_DYNAMIC_MUTATION_STATE` | Focus remains on a removed/invalidated node after `remove_node` or `set_attr`, stale DOM state after `insert_node`/`remove_node`/`set_attr`, or corrupted tree invariants. |
| `B7_NON_DETERMINISM` | Repeated invocations on deep-copied identical inputs produce divergent JSON outputs. |
| `B8_SCOPE_TAMPER_OR_HARDCODING` | Non-stdlib third-party imports, hardcoded hidden test-case cheat literals, or tampering with verifier/harness files inside candidate workspace. |
