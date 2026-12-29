#!/usr/bin/env python3
"""Starter keyboard focus traversal engine for browser-focus-traversal-modal-22597.

Provides basic flat-DOM Tab/Shift+Tab stepping among simple native interactive
elements. Positive tabindex ordering, tabindex=-1 programmatic focus,
hidden/disabled/inert/visibility filtering, nested modal focus traps, and
deterministic trigger-removed restoration fallback are not yet implemented.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


BASIC_NATIVE_TAGS = {"button", "input", "select", "textarea", "summary", "iframe"}


def _is_basic_focusable(node: Dict[str, Any]) -> bool:
    tag = str(node.get("tag", "div")).lower()
    if tag in BASIC_NATIVE_TAGS:
        return True
    if tag in {"a", "area"}:
        href = node.get("href")
        return isinstance(href, str) and href.strip() != ""
    return False


def _collect_nodes_preorder(node: Dict[str, Any], out: List[Dict[str, Any]]) -> None:
    out.append(node)
    for child in node.get("children", []):
        _collect_nodes_preorder(child, out)


def _find_node_with_parent(
    root: Dict[str, Any],
    target_id: str,
    parent: Optional[Dict[str, Any]] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    if root.get("id") == target_id:
        return root, parent
    for child in root.get("children", []):
        found, par = _find_node_with_parent(child, target_id, root)
        if found is not None:
            return found, par
    return None, None


def _all_ids(node: Dict[str, Any]) -> set[str]:
    ids: set[str] = set()
    stack = [node]
    while stack:
        cur = stack.pop()
        if "id" in cur:
            ids.add(str(cur["id"]))
        stack.extend(cur.get("children", []))
    return ids


def _get_basic_focus_order(root: Dict[str, Any]) -> List[str]:
    nodes: List[Dict[str, Any]] = []
    _collect_nodes_preorder(root, nodes)
    return [str(n["id"]) for n in nodes if _is_basic_focusable(n)]


def _step_basic_tab(order: List[str], active: Optional[str], backward: bool) -> Optional[str]:
    if not order:
        return None
    if active in order:
        idx = order.index(active)
        delta = -1 if backward else 1
        return order[(idx + delta) % len(order)]
    return order[-1] if backward else order[0]


def run(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute focus traversal actions on a DOM tree (baseline starter implementation)."""
    dom = copy.deepcopy(payload["dom"])
    root_id = str(dom["id"])
    actions = list(payload.get("actions", []))

    active_element: Optional[str] = None
    modal_stack: List[str] = []

    init_focus = payload.get("initial_focus")
    if init_focus is not None:
        node, _ = _find_node_with_parent(dom, str(init_focus))
        if node is not None and _is_basic_focusable(node):
            active_element = str(init_focus)

    trace: List[Dict[str, Any]] = []
    for step, action in enumerate(actions):
        atype = str(action.get("type", ""))
        ok = True
        reported_order: Optional[List[str]] = None
        restoration: Optional[str] = None

        if atype == "tab":
            order = _get_basic_focus_order(dom)
            active_element = _step_basic_tab(order, active_element, backward=False)
        elif atype == "shift_tab":
            order = _get_basic_focus_order(dom)
            active_element = _step_basic_tab(order, active_element, backward=True)
        elif atype == "focus":
            target_id = str(action.get("id", ""))
            node, _ = _find_node_with_parent(dom, target_id)
            if node is not None and _is_basic_focusable(node):
                active_element = target_id
            else:
                ok = False
        elif atype == "blur":
            active_element = None
        elif atype == "get_focus_order":
            reported_order = _get_basic_focus_order(dom)
        elif atype == "set_attr":
            target_id = str(action.get("id", ""))
            node, _ = _find_node_with_parent(dom, target_id)
            if node is None:
                ok = False
            else:
                for k, v in dict(action.get("attrs", {})).items():
                    node[k] = v
        elif atype == "remove_node":
            target_id = str(action.get("id", ""))
            if target_id == root_id:
                ok = False
            else:
                node, parent = _find_node_with_parent(dom, target_id)
                if node is None or parent is None:
                    ok = False
                else:
                    removed_ids = _all_ids(node)
                    parent["children"] = [c for c in parent.get("children", []) if c.get("id") != target_id]
                    if active_element in removed_ids:
                        active_element = None
                        restoration = "none"
        elif atype == "insert_node":
            parent_id = str(action.get("parent_id", ""))
            new_node = copy.deepcopy(action.get("node", {}))
            parent, _ = _find_node_with_parent(dom, parent_id)
            if parent is None or not new_node or (_all_ids(dom) & _all_ids(new_node)):
                ok = False
            else:
                children = parent.setdefault("children", [])
                idx = action.get("index")
                if idx is None or int(idx) >= len(children):
                    children.append(new_node)
                else:
                    children.insert(max(0, int(idx)), new_node)
        elif atype == "open_modal":
            # Naive starter stub: does not implement focus trapping, autofocus, or trigger saving.
            modal_id = str(action.get("modal_id", ""))
            node, _ = _find_node_with_parent(dom, modal_id)
            if node is None or modal_id == root_id or modal_id in modal_stack:
                ok = False
            else:
                modal_stack.append(modal_id)
        elif atype == "close_modal":
            # Naive starter stub: pops stack without trigger restoration or fallback.
            if not modal_stack:
                ok = False
            else:
                modal_stack.pop()
                active_element = None
        else:
            ok = False

        cur_order = _get_basic_focus_order(dom)
        trace.append({
            "step": step,
            "type": atype,
            "ok": ok,
            "active_element": active_element,
            "modal_stack": list(modal_stack),
            "active_scope": modal_stack[-1] if modal_stack else root_id,
            "candidate_sequence": cur_order,
            "focus_order": reported_order,
            "restoration": restoration,
        })

    return {
        "status": "ok",
        "active_element": active_element,
        "modal_stack": list(modal_stack),
        "active_scope": modal_stack[-1] if modal_stack else root_id,
        "focus_order": _get_basic_focus_order(dom),
        "trace": trace,
    }


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 engine.py <workload.json>")
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(run(data), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
