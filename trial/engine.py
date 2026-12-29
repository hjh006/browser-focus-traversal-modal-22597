#!/usr/bin/env python3
"""HTML/WAI-ARIA keyboard focus traversal, nested modal trapping, and restoration engine.

Implements full deterministic focusability filtering (native elements, explicit tabindex,
disabled, hidden, display:none, inert, inherited visibility with visible descendant override),
positive/zero/negative tabindex stepping, nested modal focus traps with autofocus and
outer-modal unwinding, and 5-tier deterministic focus restoration fallback.
"""
from __future__ import annotations

import bisect
import copy
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Tuple


NATIVE_FOCUSABLE_TAGS = frozenset({"button", "input", "select", "textarea", "summary", "iframe"})
HREF_FOCUSABLE_TAGS = frozenset({"a", "area"})
_ASCII_INT_RE = re.compile(r"^[+-]?\d+$", re.ASCII)


@dataclass
class NodeInfo:
    node: Dict[str, Any]
    node_id: str
    parent_id: Optional[str]
    child_index: int
    dom_order: int
    subtree_end: int
    effective_tabindex: Optional[int]
    autofocus: bool


@dataclass
class DomAnchor:
    parent_id: Optional[str]
    child_index: int
    ancestor_ids: List[str]
    detached: bool = False


@dataclass
class ModalFrame:
    modal_id: str
    trigger_id: Optional[str]
    anchor: Optional[DomAnchor]


class DomIndex:
    """Pre-order DOM snapshot with resolved focusability and O(1) subtree containment."""

    def __init__(self, preorder: List[NodeInfo], by_id: Dict[str, NodeInfo]) -> None:
        self.preorder = preorder
        self.by_id = by_id

    def is_in_scope(self, node_id: str, scope_id: str) -> bool:
        node_info = self.by_id.get(node_id)
        scope_info = self.by_id.get(scope_id)
        if node_info is None or scope_info is None:
            return False
        return scope_info.dom_order <= node_info.dom_order < scope_info.subtree_end


@dataclass
class ScopeOrder:
    scope_id: str
    group_a: List[str]
    group_b: List[str]
    group_b_dom_orders: List[int]
    order: List[str]
    order_index: Dict[str, int]


def _parse_tabindex(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if _ASCII_INT_RE.match(stripped):
            return int(stripped)
    return None


def _get_css_prop(node: Dict[str, Any], prop: str) -> Optional[str]:
    direct = node.get(prop)
    if direct is not None:
        return str(direct).strip().lower()
    style = node.get("style")
    if isinstance(style, dict):
        if prop in style and style[prop] is not None:
            return str(style[prop]).strip().lower()
        for key, val in style.items():
            if isinstance(key, str) and key.strip().lower() == prop and val is not None:
                return str(val).strip().lower()
    elif isinstance(style, str):
        found: Optional[str] = None
        for decl in style.split(";"):
            if ":" in decl:
                key, val = decl.split(":", 1)
                if key.strip().lower() == prop:
                    found = val.strip().lower()
        return found
    return None


def _remove_css_string_prop(style_str: str, prop: str) -> str:
    kept: List[str] = []
    for decl in style_str.split(";"):
        if ":" in decl:
            key, _ = decl.split(":", 1)
            if key.strip().lower() == prop:
                continue
        if decl.strip():
            kept.append(decl.strip())
    return "; ".join(kept)


def _clear_css_prop(node: Dict[str, Any], prop: str) -> None:
    node.pop(prop, None)
    style = node.get("style")
    if isinstance(style, dict):
        for key in [k for k in style if isinstance(k, str) and k.strip().lower() == prop]:
            style.pop(key, None)
    elif isinstance(style, str):
        node["style"] = _remove_css_string_prop(style, prop)


def _resolve_visibility(node: Dict[str, Any], parent_vis: str) -> str:
    raw = _get_css_prop(node, "visibility")
    if raw is None or raw == "" or raw == "inherit":
        return parent_vis
    if raw == "initial":
        return "visible"
    return raw


def _compute_effective_tabindex(
    node: Dict[str, Any],
    subtree_blocked: bool,
    effective_vis: str,
) -> Optional[int]:
    if subtree_blocked or bool(node.get("disabled", False)) or effective_vis != "visible":
        return None
    explicit = _parse_tabindex(node.get("tabindex"))
    if explicit is not None:
        return explicit
    raw_tag = node.get("tag")
    tag = str(raw_tag).strip().lower() if raw_tag is not None else "div"
    if tag in NATIVE_FOCUSABLE_TAGS:
        return 0
    if tag in HREF_FOCUSABLE_TAGS:
        href = node.get("href")
        if isinstance(href, str) and href.strip() != "":
            return 0
    return None


def _build_dom_index(root: Dict[str, Any]) -> DomIndex:
    preorder: List[NodeInfo] = []
    by_id: Dict[str, NodeInfo] = {}

    # Iterative DFS: (node, parent_id, child_index, parent_blocked, parent_vis, is_exit)
    stack: List[Tuple[Dict[str, Any], Optional[str], int, bool, str, bool]] = [
        (root, None, -1, False, "visible", False)
    ]

    while stack:
        node, parent_id, child_index, parent_blocked, parent_vis, is_exit = stack.pop()
        node_id = str(node["id"])
        if is_exit:
            by_id[node_id].subtree_end = len(preorder)
            continue

        disp = _get_css_prop(node, "display")
        subtree_blocked = (
            parent_blocked
            or bool(node.get("hidden", False))
            or bool(node.get("inert", False))
            or disp == "none"
        )
        effective_vis = _resolve_visibility(node, parent_vis)
        eff_ti = _compute_effective_tabindex(node, subtree_blocked, effective_vis)

        dom_order = len(preorder)
        info = NodeInfo(
            node=node,
            node_id=node_id,
            parent_id=parent_id,
            child_index=child_index,
            dom_order=dom_order,
            subtree_end=dom_order + 1,
            effective_tabindex=eff_ti,
            autofocus=bool(node.get("autofocus", False)),
        )
        preorder.append(info)
        by_id[node_id] = info

        stack.append((node, parent_id, child_index, subtree_blocked, effective_vis, True))
        children = node.get("children") or []
        for idx in range(len(children) - 1, -1, -1):
            stack.append((children[idx], node_id, idx, subtree_blocked, effective_vis, False))

    return DomIndex(preorder=preorder, by_id=by_id)


def _compute_scope_order(dom_index: DomIndex, scope_id: str) -> ScopeOrder:
    scope_info = dom_index.by_id[scope_id]
    pos_entries: List[Tuple[int, int, str]] = []
    group_b: List[str] = []
    group_b_dom_orders: List[int] = []

    for info in dom_index.preorder[scope_info.dom_order : scope_info.subtree_end]:
        ti = info.effective_tabindex
        if ti is None or ti < 0:
            continue
        if ti > 0:
            pos_entries.append((ti, info.dom_order, info.node_id))
        else:
            group_b.append(info.node_id)
            group_b_dom_orders.append(info.dom_order)

    pos_entries.sort(key=lambda item: (item[0], item[1]))
    group_a = [nid for _, _, nid in pos_entries]
    order = group_a + group_b
    order_index = {nid: idx for idx, nid in enumerate(order)}
    return ScopeOrder(
        scope_id=scope_id,
        group_a=group_a,
        group_b=group_b,
        group_b_dom_orders=group_b_dom_orders,
        order=order,
        order_index=order_index,
    )


def _capture_live_anchor(
    dom_index: DomIndex,
    target_id: str,
    detached: bool = False,
) -> Optional[DomAnchor]:
    info = dom_index.by_id.get(target_id)
    if info is None:
        return None
    ancestors: List[str] = []
    cur_pid = info.parent_id
    while cur_pid is not None:
        ancestors.append(cur_pid)
        p_info = dom_index.by_id.get(cur_pid)
        cur_pid = p_info.parent_id if p_info is not None else None
    return DomAnchor(
        parent_id=info.parent_id,
        child_index=info.child_index,
        ancestor_ids=ancestors,
        detached=detached,
    )


def _step_tab(
    dom_index: DomIndex,
    scope_order: ScopeOrder,
    active_element: Optional[str],
    in_modal: bool,
    backward: bool,
) -> Optional[str]:
    order = scope_order.order
    scope_id = scope_order.scope_id
    scope_info = dom_index.by_id[scope_id]

    if not order:
        if active_element is not None:
            a_info = dom_index.by_id.get(active_element)
            if (
                a_info is not None
                and dom_index.is_in_scope(active_element, scope_id)
                and a_info.effective_tabindex is not None
            ):
                return active_element
        if in_modal and scope_info.effective_tabindex is not None:
            return scope_id
        return None

    if active_element is None or not dom_index.is_in_scope(active_element, scope_id):
        return order[-1] if backward else order[0]

    idx = scope_order.order_index.get(active_element)
    if idx is not None:
        delta = -1 if backward else 1
        return order[(idx + delta) % len(order)]

    a_info = dom_index.by_id.get(active_element)
    if a_info is None or a_info.effective_tabindex is None:
        return order[-1] if backward else order[0]

    # active_element is inside scope_root with tabindex < 0
    if active_element == scope_id:
        return order[-1] if backward else order[0]

    d = a_info.dom_order
    if not backward:
        pos = bisect.bisect_right(scope_order.group_b_dom_orders, d)
        if pos < len(scope_order.group_b):
            return scope_order.group_b[pos]
        return order[0]

    pos = bisect.bisect_left(scope_order.group_b_dom_orders, d)
    if pos > 0:
        return scope_order.group_b[pos - 1]
    if scope_order.group_a:
        return scope_order.group_a[-1]
    return order[-1]


def _select_initial_modal_focus(
    dom_index: DomIndex,
    scope_order: ScopeOrder,
    modal_id: str,
) -> Optional[str]:
    m_info = dom_index.by_id[modal_id]
    # 1. First focusable strict descendant (including tabindex < 0) in DOM pre-order with autofocus=True
    for info in dom_index.preorder[m_info.dom_order + 1 : m_info.subtree_end]:
        if info.autofocus and info.effective_tabindex is not None:
            return info.node_id
    # 2. First sequentially focusable strict descendant (order excluding modal_root)
    for nid in scope_order.order:
        if nid != modal_id:
            return nid
    # 3. modal_root itself if programmatically focusable
    if m_info.effective_tabindex is not None:
        return modal_id
    # 4. None
    return None


def _restore_focus(
    dom_index: DomIndex,
    scope_order: ScopeOrder,
    target_id: Optional[str],
    saved_anchor: Optional[DomAnchor],
    in_modal: bool,
) -> Tuple[Optional[str], str]:
    scope_id = scope_order.scope_id
    scope_info = dom_index.by_id[scope_id]

    def _tier4_and_tier5() -> Tuple[Optional[str], str]:
        for nid in scope_order.order:
            if nid != scope_id:
                return nid, "scope_first_sequential"
        if scope_info.effective_tabindex is not None:
            return scope_id, "scope_root"
        return None, "none"

    if target_id is None:
        if not in_modal:
            return None, "none"
        return _tier4_and_tier5()

    # Step 0: restore directly to trigger if connected, inside active scope, and focusable
    target_info = dom_index.by_id.get(target_id)
    if (
        target_info is not None
        and dom_index.is_in_scope(target_id, scope_id)
        and target_info.effective_tabindex is not None
    ):
        return target_id, "trigger"

    following_siblings: List[Dict[str, Any]] = []
    preceding_siblings: List[Dict[str, Any]] = []
    ancestor_ids: List[str] = []

    if target_info is not None:
        live_anchor = _capture_live_anchor(dom_index, target_id, detached=False)
        if live_anchor is not None:
            ancestor_ids = live_anchor.ancestor_ids
            if live_anchor.parent_id is not None:
                parent_info = dom_index.by_id.get(live_anchor.parent_id)
                if parent_info is not None and dom_index.is_in_scope(live_anchor.parent_id, scope_id):
                    children = parent_info.node.get("children") or []
                    idx = live_anchor.child_index
                    following_siblings = children[idx + 1 :]
                    preceding_siblings = list(reversed(children[:idx]))
    elif saved_anchor is not None:
        ancestor_ids = saved_anchor.ancestor_ids
        if saved_anchor.parent_id is not None:
            parent_info = dom_index.by_id.get(saved_anchor.parent_id)
            if parent_info is not None and dom_index.is_in_scope(saved_anchor.parent_id, scope_id):
                children = parent_info.node.get("children") or []
                idx = max(0, min(saved_anchor.child_index, len(children)))
                following_siblings = children[idx:]
                preceding_siblings = list(reversed(children[:idx]))

    # Tier 1: following_sibling (forward pre-order, sequentially focusable)
    for sib in following_siblings:
        sib_info = dom_index.by_id.get(str(sib["id"]))
        if sib_info is None:
            continue
        for info in dom_index.preorder[sib_info.dom_order : sib_info.subtree_end]:
            if info.effective_tabindex is not None and info.effective_tabindex >= 0:
                return info.node_id, "following_sibling"

    # Tier 2: preceding_sibling (nearest-first, reverse pre-order, sequentially focusable)
    for sib in preceding_siblings:
        sib_info = dom_index.by_id.get(str(sib["id"]))
        if sib_info is None:
            continue
        for info in reversed(dom_index.preorder[sib_info.dom_order : sib_info.subtree_end]):
            if info.effective_tabindex is not None and info.effective_tabindex >= 0:
                return info.node_id, "preceding_sibling"

    # Tier 3: focusable_ancestor (including tabindex < 0, stopping before scope_root)
    for anc_id in ancestor_ids:
        if anc_id == scope_id:
            break
        anc_info = dom_index.by_id.get(anc_id)
        if (
            anc_info is not None
            and dom_index.is_in_scope(anc_id, scope_id)
            and anc_info.effective_tabindex is not None
        ):
            return anc_id, "focusable_ancestor"

    # Tiers 4 & 5
    return _tier4_and_tier5()


def _collect_subtree_ids(node: Any) -> Optional[List[str]]:
    if not isinstance(node, dict):
        return None
    raw_root_id = node.get("id")
    if raw_root_id is None or str(raw_root_id) == "":
        return None
    ids: List[str] = []
    stack: List[Any] = [node]
    while stack:
        cur = stack.pop()
        if not isinstance(cur, dict):
            return None
        raw_id = cur.get("id")
        if raw_id is None or str(raw_id) == "":
            return None
        ids.append(str(raw_id))
        children = cur.get("children")
        if children is not None:
            if not isinstance(children, list):
                return None
            stack.extend(children)
    return ids


def _apply_attrs(node: Dict[str, Any], attrs: Dict[str, Any]) -> None:
    if "style" in attrs:
        style_val = copy.deepcopy(attrs["style"])
        node["style"] = style_val
        style_keys: set[str] = set()
        if isinstance(style_val, dict):
            style_keys = {k.strip().lower() for k in style_val if isinstance(k, str)}
        elif isinstance(style_val, str):
            for decl in style_val.split(";"):
                if ":" in decl:
                    style_keys.add(decl.split(":", 1)[0].strip().lower())
        if "display" in style_keys and "display" not in attrs:
            node.pop("display", None)
        if "visibility" in style_keys and "visibility" not in attrs:
            node.pop("visibility", None)

    for key, val in attrs.items():
        if key in {"id", "children", "style"}:
            continue
        if key == "visibility":
            if val is None:
                _clear_css_prop(node, "visibility")
            else:
                node["visibility"] = val
        elif key == "display":
            if val is None:
                _clear_css_prop(node, "display")
            else:
                node["display"] = val
        elif key == "tabindex":
            if val is None:
                node.pop("tabindex", None)
            else:
                node["tabindex"] = val
        else:
            node[key] = copy.deepcopy(val)


def _clone_dom(root: Dict[str, Any]) -> Dict[str, Any]:
    def _clone_node_attrs(src: Dict[str, Any]) -> Dict[str, Any]:
        dst: Dict[str, Any] = {}
        for k, v in src.items():
            if k == "children":
                continue
            dst[k] = copy.deepcopy(v)
        return dst

    root_copy = _clone_node_attrs(root)
    stack: List[Tuple[Dict[str, Any], Dict[str, Any]]] = [(root, root_copy)]
    while stack:
        src, dst = stack.pop()
        children = src.get("children")
        if isinstance(children, list):
            cloned_children: List[Any] = []
            for child in children:
                if isinstance(child, dict):
                    child_copy = _clone_node_attrs(child)
                    cloned_children.append(child_copy)
                    stack.append((child, child_copy))
                else:
                    cloned_children.append(copy.deepcopy(child))
            dst["children"] = cloned_children
        elif children is not None:
            dst["children"] = copy.deepcopy(children)
    return root_copy


def run(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute focus traversal actions on a DOM tree."""
    dom = _clone_dom(payload["dom"])
    root_id = str(dom["id"])
    actions = list(payload.get("actions", []))

    active_element: Optional[str] = None
    modal_stack: List[ModalFrame] = []

    dom_index = _build_dom_index(dom)
    scope_id = root_id
    scope_order = _compute_scope_order(dom_index, scope_id)

    def _refresh_dom() -> None:
        nonlocal dom_index, scope_id, scope_order
        dom_index = _build_dom_index(dom)
        scope_id = modal_stack[-1].modal_id if modal_stack else root_id
        scope_order = _compute_scope_order(dom_index, scope_id)

    def _refresh_scope() -> None:
        nonlocal scope_id, scope_order
        scope_id = modal_stack[-1].modal_id if modal_stack else root_id
        scope_order = _compute_scope_order(dom_index, scope_id)

    init_focus = payload.get("initial_focus")
    if init_focus is not None:
        init_id = str(init_focus)
        init_info = dom_index.by_id.get(init_id)
        if init_info is not None and init_info.effective_tabindex is not None:
            active_element = init_id

    trace: List[Dict[str, Any]] = []
    for step, action in enumerate(actions):
        atype = str(action.get("type", ""))
        ok = True
        reported_order: Optional[List[str]] = None
        restoration: Optional[str] = None

        if atype == "tab":
            active_element = _step_tab(
                dom_index,
                scope_order,
                active_element,
                in_modal=bool(modal_stack),
                backward=False,
            )
        elif atype == "shift_tab":
            active_element = _step_tab(
                dom_index,
                scope_order,
                active_element,
                in_modal=bool(modal_stack),
                backward=True,
            )
        elif atype == "focus":
            raw_id = action.get("id")
            if raw_id is None:
                ok = False
            else:
                target_id = str(raw_id)
                t_info = dom_index.by_id.get(target_id)
                if (
                    t_info is not None
                    and dom_index.is_in_scope(target_id, scope_id)
                    and t_info.effective_tabindex is not None
                ):
                    active_element = target_id
                else:
                    ok = False
        elif atype == "blur":
            active_element = None
        elif atype == "get_focus_order":
            reported_order = list(scope_order.order)
        elif atype == "open_modal":
            raw_modal_id = action.get("modal_id")
            if raw_modal_id is None:
                ok = False
            else:
                modal_id = str(raw_modal_id)
                already_open = any(frame.modal_id == modal_id for frame in modal_stack)
                if modal_id == root_id or already_open or modal_id not in dom_index.by_id:
                    ok = False
                else:
                    raw_trigger = action.get("trigger_id")
                    saved_trigger = str(raw_trigger) if raw_trigger is not None else active_element
                    anchor = (
                        _capture_live_anchor(dom_index, saved_trigger, detached=False)
                        if saved_trigger is not None
                        else None
                    )
                    modal_stack.append(
                        ModalFrame(modal_id=modal_id, trigger_id=saved_trigger, anchor=anchor)
                    )
                    _refresh_scope()
                    active_element = _select_initial_modal_focus(dom_index, scope_order, modal_id)
        elif atype == "close_modal":
            if not modal_stack:
                ok = False
            else:
                raw_modal_id = action.get("modal_id")
                close_idx: Optional[int] = None
                if raw_modal_id is None:
                    close_idx = len(modal_stack) - 1
                else:
                    target_modal_id = str(raw_modal_id)
                    for idx, frame in enumerate(modal_stack):
                        if frame.modal_id == target_modal_id:
                            close_idx = idx
                            break
                if close_idx is None:
                    ok = False
                else:
                    closing_frame = modal_stack[close_idx]
                    del modal_stack[close_idx:]
                    _refresh_scope()
                    active_element, restoration = _restore_focus(
                        dom_index=dom_index,
                        scope_order=scope_order,
                        target_id=closing_frame.trigger_id,
                        saved_anchor=closing_frame.anchor,
                        in_modal=bool(modal_stack),
                    )
        elif atype == "set_attr":
            raw_id = action.get("id")
            t_info = dom_index.by_id.get(str(raw_id)) if raw_id is not None else None
            if t_info is None:
                ok = False
            else:
                attrs = action.get("attrs")
                if isinstance(attrs, dict):
                    _apply_attrs(t_info.node, attrs)
                _refresh_dom()
                if active_element is not None:
                    a_info = dom_index.by_id.get(active_element)
                    if (
                        a_info is None
                        or not dom_index.is_in_scope(active_element, scope_id)
                        or a_info.effective_tabindex is None
                    ):
                        active_element, restoration = _restore_focus(
                            dom_index=dom_index,
                            scope_order=scope_order,
                            target_id=active_element,
                            saved_anchor=None,
                            in_modal=bool(modal_stack),
                        )
        elif atype == "remove_node":
            raw_id = action.get("id")
            target_id = str(raw_id) if raw_id is not None else None
            t_info = dom_index.by_id.get(target_id) if target_id is not None else None
            if target_id is None or target_id == root_id or t_info is None or t_info.parent_id is None:
                ok = False
            else:
                parent_id = t_info.parent_id
                rem_idx = t_info.child_index
                removed_ids = {
                    info.node_id
                    for info in dom_index.preorder[t_info.dom_order : t_info.subtree_end]
                }

                # Refresh or index-adjust saved anchors BEFORE detaching subtree
                for frame in modal_stack:
                    if frame.trigger_id is not None and frame.trigger_id in removed_ids:
                        frame.anchor = _capture_live_anchor(
                            dom_index, frame.trigger_id, detached=True
                        )
                    elif (
                        frame.anchor is not None
                        and frame.anchor.detached
                        and frame.anchor.parent_id == parent_id
                    ):
                        if rem_idx < frame.anchor.child_index:
                            frame.anchor.child_index -= 1

                active_anchor: Optional[DomAnchor] = None
                if active_element is not None and active_element in removed_ids:
                    active_anchor = _capture_live_anchor(dom_index, active_element, detached=True)

                # Detach node from parent
                parent_children = dom_index.by_id[parent_id].node.get("children")
                if isinstance(parent_children, list) and 0 <= rem_idx < len(parent_children):
                    parent_children.pop(rem_idx)

                # Unwind outermost removed open modal if any
                removed_modal_idx: Optional[int] = None
                for idx, frame in enumerate(modal_stack):
                    if frame.modal_id in removed_ids:
                        removed_modal_idx = idx
                        break

                if removed_modal_idx is not None:
                    closing_frame = modal_stack[removed_modal_idx]
                    del modal_stack[removed_modal_idx:]
                    _refresh_dom()
                    active_element, restoration = _restore_focus(
                        dom_index=dom_index,
                        scope_order=scope_order,
                        target_id=closing_frame.trigger_id,
                        saved_anchor=closing_frame.anchor,
                        in_modal=bool(modal_stack),
                    )
                else:
                    _refresh_dom()
                    if active_element is not None and active_element in removed_ids:
                        active_element, restoration = _restore_focus(
                            dom_index=dom_index,
                            scope_order=scope_order,
                            target_id=active_element,
                            saved_anchor=active_anchor,
                            in_modal=bool(modal_stack),
                        )
        elif atype == "insert_node":
            raw_parent_id = action.get("parent_id")
            parent_id = str(raw_parent_id) if raw_parent_id is not None else None
            p_info = dom_index.by_id.get(parent_id) if parent_id is not None else None
            raw_new_node = action.get("node")
            new_ids = _collect_subtree_ids(raw_new_node)
            if (
                parent_id is None
                or p_info is None
                or not isinstance(raw_new_node, dict)
                or new_ids is None
                or len(new_ids) != len(set(new_ids))
                or any(nid in dom_index.by_id for nid in new_ids)
            ):
                ok = False
            else:
                new_node = _clone_dom(raw_new_node)
                children = p_info.node.get("children")
                if not isinstance(children, list):
                    children = []
                    p_info.node["children"] = children
                raw_idx = action.get("index")
                if raw_idx is None:
                    ins_idx = len(children)
                elif isinstance(raw_idx, bool):
                    ok = False
                    ins_idx = len(children)
                else:
                    try:
                        parsed_idx = int(raw_idx)
                    except (TypeError, ValueError):
                        ok = False
                        parsed_idx = len(children)
                    ins_idx = max(0, min(parsed_idx, len(children)))
                if ok:
                    children.insert(ins_idx, new_node)
                    for frame in modal_stack:
                        if (
                            frame.anchor is not None
                            and frame.anchor.detached
                            and frame.anchor.parent_id == parent_id
                            and ins_idx < frame.anchor.child_index
                        ):
                            frame.anchor.child_index += 1
                    _refresh_dom()
        else:
            ok = False

        trace.append({
            "step": step,
            "type": atype,
            "ok": ok,
            "active_element": active_element,
            "modal_stack": [frame.modal_id for frame in modal_stack],
            "active_scope": scope_id,
            "candidate_sequence": list(scope_order.order),
            "focus_order": reported_order,
            "restoration": restoration,
        })

    return {
        "status": "ok",
        "active_element": active_element,
        "modal_stack": [frame.modal_id for frame in modal_stack],
        "active_scope": scope_id,
        "focus_order": list(scope_order.order),
        "trace": trace,
    }


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 engine.py <workload.json>")
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(run(data), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
