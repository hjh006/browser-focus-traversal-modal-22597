#!/usr/bin/env python3
"""Reference HTML/WAI-ARIA keyboard focus traversal, modal trapping, and restoration engine.

Implements full keyboard focus traversal & restoration semantics for Order #22597:
- Native focusability (button/input/select/textarea/summary/iframe, a/area with href)
- Positive tabindex ascending ordering with DOM pre-order tie-breaking, then tabindex=0
- tabindex < 0 (-1) programmatic-only focus with deterministic Tab/Shift+Tab exit
- Filtering for disabled, hidden, display:none, inert (non-overridable subtree cascade),
  and visibility:hidden/collapse (overridable by descendant visibility:visible)
- Nested modal focus traps (autofocus -> first sequential -> modal root -> None),
  outer-modal force-close & DOM-removal stack unwinding
- Deterministic 5-tier restoration fallback when trigger or active element is
  removed, disabled, hidden, or made inert
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


NATIVELY_FOCUSABLE_TAGS = frozenset({
    "button",
    "input",
    "select",
    "textarea",
    "summary",
    "iframe",
})


@dataclass
class DomNode:
    id: str
    tag: str = "div"
    children: List[DomNode] = field(default_factory=list)
    parent: Optional[DomNode] = None
    tabindex: Optional[int] = None
    href: Optional[str] = None
    disabled: bool = False
    hidden: bool = False
    inert: bool = False
    display: Optional[str] = None
    visibility: Optional[str] = None
    autofocus: bool = False


@dataclass
class TriggerAnchor:
    parent_id: Optional[str]
    index: int
    ancestors: List[str]


@dataclass
class ModalFrame:
    modal_id: str
    trigger_id: Optional[str]
    anchor: Optional[TriggerAnchor]


def _parse_tabindex(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            return int(stripped)
        except ValueError:
            return None
    return None


def _norm_css_str(value: Any) -> Optional[str]:
    if isinstance(value, str):
        cleaned = value.strip().lower()
        return cleaned if cleaned else None
    return None


def _build_node(raw: Dict[str, Any], parent: Optional[DomNode] = None) -> DomNode:
    style = raw.get("style") if isinstance(raw.get("style"), dict) else {}
    raw_display = raw["display"] if "display" in raw else style.get("display")
    raw_vis = raw["visibility"] if "visibility" in raw else style.get("visibility")
    raw_href = raw.get("href")
    node = DomNode(
        id=str(raw["id"]),
        tag=str(raw.get("tag", "div")).lower(),
        parent=parent,
        tabindex=_parse_tabindex(raw.get("tabindex")),
        href=raw_href if isinstance(raw_href, str) else None,
        disabled=bool(raw.get("disabled", False)),
        hidden=bool(raw.get("hidden", False)),
        inert=bool(raw.get("inert", False)),
        display=_norm_css_str(raw_display),
        visibility=_norm_css_str(raw_vis),
        autofocus=bool(raw.get("autofocus", False)),
    )
    for child_raw in raw.get("children", []):
        node.children.append(_build_node(child_raw, parent=node))
    return node


def _index_subtree(node: DomNode, index: Dict[str, DomNode]) -> None:
    index[node.id] = node
    for child in node.children:
        _index_subtree(child, index)


def _subtree_ids(node: DomNode) -> Set[str]:
    ids: Set[str] = set()
    stack = [node]
    while stack:
        cur = stack.pop()
        ids.add(cur.id)
        stack.extend(cur.children)
    return ids


def _preorder_nodes(node: DomNode) -> List[DomNode]:
    out: List[DomNode] = []

    def _visit(cur: DomNode) -> None:
        out.append(cur)
        for ch in cur.children:
            _visit(ch)

    _visit(node)
    return out


def _ancestor_ids(node: DomNode) -> List[str]:
    res: List[str] = []
    cur = node.parent
    while cur is not None:
        res.append(cur.id)
        cur = cur.parent
    return res


def _capture_anchor(node: DomNode) -> TriggerAnchor:
    parent = node.parent
    if parent is None:
        return TriggerAnchor(parent_id=None, index=0, ancestors=[])
    idx = parent.children.index(node)
    return TriggerAnchor(parent_id=parent.id, index=idx, ancestors=_ancestor_ids(node))


def _is_in_scope(node: DomNode, scope_root: DomNode) -> bool:
    cur: Optional[DomNode] = node
    while cur is not None:
        if cur is scope_root:
            return True
        cur = cur.parent
    return False


def _effective_tabindex(node: DomNode) -> Optional[int]:
    if node.tabindex is not None:
        return node.tabindex
    if node.tag in NATIVELY_FOCUSABLE_TAGS:
        return 0
    if node.tag in {"a", "area"} and isinstance(node.href, str) and node.href.strip() != "":
        return 0
    return None


def _is_subtree_blocked(node: DomNode) -> bool:
    cur: Optional[DomNode] = node
    while cur is not None:
        if cur.hidden or cur.display == "none":
            return True
        if cur.inert:
            return True
        cur = cur.parent
    return False


def _effective_visibility(node: DomNode) -> str:
    cur: Optional[DomNode] = node
    while cur is not None:
        if cur.visibility is not None:
            return cur.visibility
        cur = cur.parent
    return "visible"


def _focus_kind(node: DomNode) -> Optional[int]:
    """Return effective integer tabindex if focusable (sequential or programmatic), else None."""
    if node.disabled:
        return None
    if _is_subtree_blocked(node):
        return None
    if _effective_visibility(node) != "visible":
        return None
    return _effective_tabindex(node)


def _is_programmatically_focusable(node: DomNode) -> bool:
    kind = _focus_kind(node)
    return kind is not None


def _is_sequentially_focusable(node: DomNode) -> bool:
    kind = _focus_kind(node)
    return kind is not None and kind >= 0


def _compute_sequential_order(
    scope_root: DomNode,
) -> Tuple[List[str], List[str], List[Tuple[int, str]], Dict[str, int]]:
    preorder = _preorder_nodes(scope_root)
    dom_index: Dict[str, int] = {}
    positive: List[Tuple[int, int, str]] = []
    zero_pairs: List[Tuple[int, str]] = []

    for idx, node in enumerate(preorder):
        dom_index[node.id] = idx
        kind = _focus_kind(node)
        if kind is None:
            continue
        if kind > 0:
            positive.append((kind, idx, node.id))
        elif kind == 0:
            zero_pairs.append((idx, node.id))

    positive.sort(key=lambda item: (item[0], item[1]))
    positive_ids = [nid for _, _, nid in positive]
    zero_ids = [nid for _, nid in zero_pairs]
    order = positive_ids + zero_ids
    return order, positive_ids, zero_pairs, dom_index


def _step_sequential_focus(
    scope_root: DomNode,
    active_node: Optional[DomNode],
    backward: bool,
    in_modal: bool,
) -> Optional[str]:
    order, positive_ids, zero_pairs, dom_index = _compute_sequential_order(scope_root)
    if not order:
        if (
            active_node is not None
            and _is_in_scope(active_node, scope_root)
            and _is_programmatically_focusable(active_node)
        ):
            return active_node.id
        if in_modal and _is_programmatically_focusable(scope_root):
            return scope_root.id
        return None

    if active_node is None or not _is_in_scope(active_node, scope_root):
        return order[-1] if backward else order[0]

    if active_node.id in order:
        idx = order.index(active_node.id)
        return order[(idx - 1) % len(order)] if backward else order[(idx + 1) % len(order)]

    # Current active_node is inside scope_root with tabindex < 0 (programmatic-only).
    if active_node is scope_root:
        return order[-1] if backward else order[0]

    cur_dom = dom_index[active_node.id]
    if not backward:
        for z_dom, z_id in zero_pairs:
            if z_dom > cur_dom:
                return z_id
        return order[0]

    for z_dom, z_id in reversed(zero_pairs):
        if z_dom < cur_dom:
            return z_id
    if positive_ids:
        return positive_ids[-1]
    return order[-1]


def _pick_modal_initial_focus(modal_root: DomNode) -> Optional[str]:
    preorder = _preorder_nodes(modal_root)
    # 1. First focusable autofocus descendant in DOM pre-order
    for node in preorder[1:]:
        if node.autofocus and _is_programmatically_focusable(node):
            return node.id

    # 2. First sequentially focusable descendant (respecting positive tabindex order)
    order, _, _, _ = _compute_sequential_order(modal_root)
    for nid in order:
        if nid != modal_root.id:
            return nid

    # 3. Modal root itself if focusable (e.g., tabindex=-1 or tabindex=0)
    if _is_programmatically_focusable(modal_root):
        return modal_root.id

    return None


def _first_seq_in_subtree(node: DomNode) -> Optional[str]:
    for cand in _preorder_nodes(node):
        if _is_sequentially_focusable(cand):
            return cand.id
    return None


def _last_seq_in_subtree(node: DomNode) -> Optional[str]:
    for cand in reversed(_preorder_nodes(node)):
        if _is_sequentially_focusable(cand):
            return cand.id
    return None


def _resolve_fallback_siblings(
    target_node: Optional[DomNode],
    anchor: Optional[TriggerAnchor],
    nodes_by_id: Dict[str, DomNode],
) -> Tuple[Optional[DomNode], List[DomNode], List[DomNode], List[str]]:
    if target_node is not None:
        parent = target_node.parent
        if parent is not None:
            pos = parent.children.index(target_node)
            following = parent.children[pos + 1 :]
            preceding = list(reversed(parent.children[:pos]))
        else:
            following, preceding = [], []
        return parent, following, preceding, _ancestor_ids(target_node)

    if anchor is not None:
        parent = nodes_by_id.get(anchor.parent_id) if anchor.parent_id is not None else None
        if parent is not None:
            clamped = max(0, min(anchor.index, len(parent.children)))
            following = parent.children[clamped:]
            preceding = list(reversed(parent.children[:clamped]))
        else:
            following, preceding = [], []
        return parent, following, preceding, list(anchor.ancestors)

    return None, [], [], []


def _restore_focus(
    scope_root: DomNode,
    target_id: Optional[str],
    anchor: Optional[TriggerAnchor],
    nodes_by_id: Dict[str, DomNode],
    in_modal: bool,
) -> Tuple[Optional[str], str]:
    if target_id is None:
        if not in_modal:
            return None, "none"
        order, _, _, _ = _compute_sequential_order(scope_root)
        desc_order = [nid for nid in order if nid != scope_root.id]
        if desc_order:
            return desc_order[0], "scope_first_sequential"
        if _is_programmatically_focusable(scope_root):
            return scope_root.id, "scope_root"
        return None, "none"

    # Step 0: Direct restoration to saved trigger if connected, in scope, and focusable
    target_node = nodes_by_id.get(target_id)
    if (
        target_node is not None
        and _is_in_scope(target_node, scope_root)
        and _is_programmatically_focusable(target_node)
    ):
        return target_id, "trigger"

    parent, following_siblings, preceding_siblings, ancestors = _resolve_fallback_siblings(
        target_node, anchor, nodes_by_id
    )

    if parent is not None and _is_in_scope(parent, scope_root):
        # Tier 1: Nearest sequentially focusable following sibling/node in original container
        for sib in following_siblings:
            found = _first_seq_in_subtree(sib)
            if found is not None:
                return found, "following_sibling"

        # Tier 2: Nearest sequentially focusable preceding sibling/node in original container
        for sib in preceding_siblings:
            found = _last_seq_in_subtree(sib)
            if found is not None:
                return found, "preceding_sibling"

    # Tier 3: Nearest focusable ancestor strictly inside active scope (including tabindex=-1)
    for anc_id in ancestors:
        anc = nodes_by_id.get(anc_id)
        if anc is None:
            continue
        if anc is scope_root:
            break
        if _is_in_scope(anc, scope_root) and _is_programmatically_focusable(anc):
            return anc.id, "focusable_ancestor"

    # Tier 4: First sequentially focusable descendant in active scope
    order, _, _, _ = _compute_sequential_order(scope_root)
    desc_order = [nid for nid in order if nid != scope_root.id]
    if desc_order:
        return desc_order[0], "scope_first_sequential"

    # Tier 5: Active scope root if focusable (e.g., tabindex=-1), else None
    if _is_programmatically_focusable(scope_root):
        return scope_root.id, "scope_root"

    return None, "none"


def _apply_attrs(node: DomNode, attrs: Dict[str, Any]) -> None:
    if "style" in attrs and isinstance(attrs["style"], dict):
        style = attrs["style"]
        if "display" in style:
            node.display = _norm_css_str(style["display"])
        if "visibility" in style:
            node.visibility = _norm_css_str(style["visibility"])
    for key, val in attrs.items():
        if key == "tabindex":
            node.tabindex = _parse_tabindex(val)
        elif key == "href":
            node.href = val if isinstance(val, str) else None
        elif key == "disabled":
            node.disabled = bool(val)
        elif key == "hidden":
            node.hidden = bool(val)
        elif key == "inert":
            node.inert = bool(val)
        elif key == "display":
            node.display = _norm_css_str(val)
        elif key == "visibility":
            node.visibility = _norm_css_str(val)
        elif key == "autofocus":
            node.autofocus = bool(val)
        elif key == "tag":
            node.tag = str(val).lower()


def _active_scope_root(root: DomNode, modal_stack: List[ModalFrame], nodes_by_id: Dict[str, DomNode]) -> DomNode:
    if modal_stack:
        return nodes_by_id[modal_stack[-1].modal_id]
    return root


def _handle_open_modal(
    action: Dict[str, Any],
    root: DomNode,
    modal_stack: List[ModalFrame],
    nodes_by_id: Dict[str, DomNode],
    active_element: Optional[str],
) -> Tuple[bool, Optional[str]]:
    modal_id = str(action.get("modal_id", ""))
    modal_node = nodes_by_id.get(modal_id)
    if modal_node is None or modal_id == root.id or any(f.modal_id == modal_id for f in modal_stack):
        return False, active_element

    explicit_trigger = action.get("trigger_id")
    trigger_id = str(explicit_trigger) if explicit_trigger is not None else active_element
    anchor: Optional[TriggerAnchor] = None
    if trigger_id is not None and trigger_id in nodes_by_id:
        anchor = _capture_anchor(nodes_by_id[trigger_id])

    modal_stack.append(ModalFrame(modal_id=modal_id, trigger_id=trigger_id, anchor=anchor))
    new_active = _pick_modal_initial_focus(modal_node)
    return True, new_active


def _handle_close_modal(
    action: Dict[str, Any],
    root: DomNode,
    modal_stack: List[ModalFrame],
    nodes_by_id: Dict[str, DomNode],
    active_element: Optional[str],
) -> Tuple[bool, Optional[str], Optional[str]]:
    if not modal_stack:
        return False, active_element, None

    req_id = action.get("modal_id")
    if req_id is None:
        idx = len(modal_stack) - 1
    else:
        target_modal_id = str(req_id)
        matches = [i for i, frame in enumerate(modal_stack) if frame.modal_id == target_modal_id]
        if not matches:
            return False, active_element, None
        idx = matches[0]

    target_frame = modal_stack[idx]
    del modal_stack[idx:]
    scope_root = _active_scope_root(root, modal_stack, nodes_by_id)
    new_active, reason = _restore_focus(
        scope_root=scope_root,
        target_id=target_frame.trigger_id,
        anchor=target_frame.anchor,
        nodes_by_id=nodes_by_id,
        in_modal=bool(modal_stack),
    )
    return True, new_active, reason


def _handle_remove_node(
    target_id: str,
    root: DomNode,
    modal_stack: List[ModalFrame],
    nodes_by_id: Dict[str, DomNode],
    active_element: Optional[str],
) -> Tuple[bool, Optional[str], Optional[str]]:
    if target_id == root.id or target_id not in nodes_by_id:
        return False, active_element, None

    rem_node = nodes_by_id[target_id]
    rem_parent = rem_node.parent
    if rem_parent is None:
        return False, active_element, None

    rem_idx = rem_parent.children.index(rem_node)
    removed_ids = _subtree_ids(rem_node)

    # Refresh anchors for any open modal whose trigger is being detached right now
    for frame in modal_stack:
        if frame.trigger_id is not None and frame.trigger_id in removed_ids:
            frame.anchor = _capture_anchor(nodes_by_id[frame.trigger_id])

    # Adjust anchors for already-detached triggers in the same parent container
    for frame in modal_stack:
        if (
            frame.trigger_id is not None
            and frame.trigger_id not in nodes_by_id
            and frame.anchor is not None
            and frame.anchor.parent_id == rem_parent.id
            and rem_idx < frame.anchor.index
        ):
            frame.anchor.index -= 1

    active_anchor: Optional[TriggerAnchor] = None
    if active_element is not None and active_element in removed_ids:
        active_anchor = _capture_anchor(nodes_by_id[active_element])

    # Perform DOM detachment
    del rem_parent.children[rem_idx]
    rem_node.parent = None
    for rid in removed_ids:
        nodes_by_id.pop(rid, None)

    # Check if any open modal was removed -> unwind outermost removed modal and all nested above it
    removed_modal_indices = [i for i, frame in enumerate(modal_stack) if frame.modal_id in removed_ids]
    if removed_modal_indices:
        outer_idx = removed_modal_indices[0]
        outer_frame = modal_stack[outer_idx]
        del modal_stack[outer_idx:]
        scope_root = _active_scope_root(root, modal_stack, nodes_by_id)
        new_active, reason = _restore_focus(
            scope_root=scope_root,
            target_id=outer_frame.trigger_id,
            anchor=outer_frame.anchor,
            nodes_by_id=nodes_by_id,
            in_modal=bool(modal_stack),
        )
        return True, new_active, reason

    # Otherwise check if active_element was inside the removed subtree
    if active_element is not None and active_element in removed_ids:
        scope_root = _active_scope_root(root, modal_stack, nodes_by_id)
        new_active, reason = _restore_focus(
            scope_root=scope_root,
            target_id=active_element,
            anchor=active_anchor,
            nodes_by_id=nodes_by_id,
            in_modal=bool(modal_stack),
        )
        return True, new_active, reason

    return True, active_element, None


def _handle_insert_node(
    action: Dict[str, Any],
    modal_stack: List[ModalFrame],
    nodes_by_id: Dict[str, DomNode],
) -> bool:
    parent_id = str(action.get("parent_id", ""))
    raw_node = action.get("node")
    parent = nodes_by_id.get(parent_id)
    if parent is None or not isinstance(raw_node, dict) or "id" not in raw_node:
        return False

    new_subtree = _build_node(raw_node, parent=parent)
    new_ids = _subtree_ids(new_subtree)
    if len(new_ids) != len(_preorder_nodes(new_subtree)):
        return False
    if any(nid in nodes_by_id for nid in new_ids):
        return False

    raw_idx = action.get("index")
    if raw_idx is None:
        ins_idx = len(parent.children)
    else:
        ins_idx = max(0, min(int(raw_idx), len(parent.children)))

    parent.children.insert(ins_idx, new_subtree)
    _index_subtree(new_subtree, nodes_by_id)

    for frame in modal_stack:
        if (
            frame.trigger_id is not None
            and frame.trigger_id not in nodes_by_id
            and frame.anchor is not None
            and frame.anchor.parent_id == parent.id
            and ins_idx < frame.anchor.index
        ):
            frame.anchor.index += 1

    return True


def run(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute keyboard focus traversal, modal trapping, and restoration actions."""
    root = _build_node(payload["dom"])
    nodes_by_id: Dict[str, DomNode] = {}
    _index_subtree(root, nodes_by_id)

    modal_stack: List[ModalFrame] = []
    active_element: Optional[str] = None

    init_focus = payload.get("initial_focus")
    if init_focus is not None:
        init_node = nodes_by_id.get(str(init_focus))
        if init_node is not None and _is_programmatically_focusable(init_node):
            active_element = init_node.id

    trace: List[Dict[str, Any]] = []
    for step, action in enumerate(payload.get("actions", [])):
        atype = str(action.get("type", ""))
        ok = True
        reported_order: Optional[List[str]] = None
        restoration: Optional[str] = None

        scope_root = _active_scope_root(root, modal_stack, nodes_by_id)

        if atype == "tab":
            active_node = nodes_by_id.get(active_element) if active_element is not None else None
            active_element = _step_sequential_focus(scope_root, active_node, backward=False, in_modal=bool(modal_stack))
        elif atype == "shift_tab":
            active_node = nodes_by_id.get(active_element) if active_element is not None else None
            active_element = _step_sequential_focus(scope_root, active_node, backward=True, in_modal=bool(modal_stack))
        elif atype == "focus":
            target_id = str(action.get("id", ""))
            node = nodes_by_id.get(target_id)
            if node is not None and _is_in_scope(node, scope_root) and _is_programmatically_focusable(node):
                active_element = node.id
            else:
                ok = False
        elif atype == "blur":
            active_element = None
        elif atype == "get_focus_order":
            reported_order = _compute_sequential_order(scope_root)[0]
        elif atype == "open_modal":
            ok, active_element = _handle_open_modal(action, root, modal_stack, nodes_by_id, active_element)
        elif atype == "close_modal":
            ok, active_element, restoration = _handle_close_modal(action, root, modal_stack, nodes_by_id, active_element)
        elif atype == "set_attr":
            target_id = str(action.get("id", ""))
            node = nodes_by_id.get(target_id)
            if node is None:
                ok = False
            else:
                _apply_attrs(node, dict(action.get("attrs", {})))
                if active_element is not None:
                    cur_active = nodes_by_id.get(active_element)
                    if (
                        cur_active is None
                        or not _is_in_scope(cur_active, scope_root)
                        or not _is_programmatically_focusable(cur_active)
                    ):
                        active_element, restoration = _restore_focus(
                            scope_root=scope_root,
                            target_id=active_element,
                            anchor=None,
                            nodes_by_id=nodes_by_id,
                            in_modal=bool(modal_stack),
                        )
        elif atype == "remove_node":
            ok, active_element, restoration = _handle_remove_node(
                str(action.get("id", "")), root, modal_stack, nodes_by_id, active_element
            )
        elif atype == "insert_node":
            ok = _handle_insert_node(action, modal_stack, nodes_by_id)
        else:
            ok = False

        post_scope = _active_scope_root(root, modal_stack, nodes_by_id)
        post_candidates = _compute_sequential_order(post_scope)[0]
        trace.append({
            "step": step,
            "type": atype,
            "ok": ok,
            "active_element": active_element,
            "modal_stack": [f.modal_id for f in modal_stack],
            "active_scope": post_scope.id,
            "candidate_sequence": post_candidates,
            "focus_order": reported_order,
            "restoration": restoration,
        })

    final_scope = _active_scope_root(root, modal_stack, nodes_by_id)
    return {
        "status": "ok",
        "active_element": active_element,
        "modal_stack": [f.modal_id for f in modal_stack],
        "active_scope": final_scope.id,
        "focus_order": _compute_sequential_order(final_scope)[0],
        "trace": trace,
    }


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 engine.py <workload.json>")
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(run(data), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
