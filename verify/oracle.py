#!/usr/bin/env python3
"""Independent flattened-order oracle & universal invariant checker for Order #22597 / Bid #86437.

Uses an independent flat-table DOM representation (separate from answer/engine.py's
tree-object architecture) to compute flattened pre-order candidate tables, verify full
keystroke traces, audit universal focus/modal/visibility invariants on every step, and
report exact first-diff positions (step, field, expected, actual).
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Set, Tuple


NATIVE_TAGS = {"button", "input", "select", "textarea", "summary", "iframe"}


def _parse_ti(raw: Any) -> Optional[int]:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str):
        s = raw.strip()
        if s and (s.isdigit() or (s.startswith("-") and s[1:].isdigit()) or (s.startswith("+") and s[1:].isdigit())):
            return int(s)
    return None


def _norm_str(raw: Any) -> Optional[str]:
    if isinstance(raw, str):
        s = raw.strip().lower()
        return s if s else None
    return None


class FlattenedDomOracle:
    """Independent flat-table DOM simulator & flattened-order focus oracle."""

    def __init__(self, dom_dict: Dict[str, Any]) -> None:
        self.attrs: Dict[str, Dict[str, Any]] = {}
        self.parent: Dict[str, Optional[str]] = {}
        self.children: Dict[str, List[str]] = {}
        self.root_id = self._ingest(dom_dict, None)
        self.modal_stack: List[Dict[str, Any]] = []
        self.active: Optional[str] = None

    def _extract_props(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        style = raw.get("style") if isinstance(raw.get("style"), dict) else {}
        disp = raw["display"] if "display" in raw else style.get("display")
        vis = raw["visibility"] if "visibility" in raw else style.get("visibility")
        href = raw.get("href")
        return {
            "tag": str(raw.get("tag", "div")).lower(),
            "tabindex": _parse_ti(raw.get("tabindex")),
            "href": href if isinstance(href, str) else None,
            "disabled": bool(raw.get("disabled", False)),
            "hidden": bool(raw.get("hidden", False)),
            "inert": bool(raw.get("inert", False)),
            "display": _norm_str(disp),
            "visibility": _norm_str(vis),
            "autofocus": bool(raw.get("autofocus", False)),
        }

    def _ingest(self, raw: Dict[str, Any], parent_id: Optional[str]) -> str:
        nid = str(raw["id"])
        self.attrs[nid] = self._extract_props(raw)
        self.parent[nid] = parent_id
        ch_ids: List[str] = []
        for ch in raw.get("children", []):
            ch_ids.append(self._ingest(ch, nid))
        self.children[nid] = ch_ids
        return nid

    def scope_id(self) -> str:
        return self.modal_stack[-1]["modal_id"] if self.modal_stack else self.root_id

    def subtree_ids(self, root_id: str) -> List[str]:
        out: List[str] = []
        stack = [root_id]
        while stack:
            cur = stack.pop()
            out.append(cur)
            for ch in reversed(self.children[cur]):
                stack.append(ch)
        return out

    def ancestors_of(self, nid: str) -> List[str]:
        ancs: List[str] = []
        cur = self.parent.get(nid)
        while cur is not None:
            ancs.append(cur)
            cur = self.parent.get(cur)
        return ancs

    def in_scope(self, nid: str, scope_root: str) -> bool:
        if nid not in self.attrs:
            return False
        cur: Optional[str] = nid
        while cur is not None:
            if cur == scope_root:
                return True
            cur = self.parent.get(cur)
        return False

    def flatten_table(self) -> Dict[str, Dict[str, Any]]:
        """Top-down pass computing effective visibility, subtree block, and focusability for all DOM nodes."""
        table: Dict[str, Dict[str, Any]] = {}

        def _walk(nid: str, anc_blocked: bool, inherited_vis: str) -> None:
            p = self.attrs[nid]
            blocked = anc_blocked or p["hidden"] or p["inert"] or (p["display"] == "none")
            eff_vis = p["visibility"] if p["visibility"] is not None else inherited_vis
            if p["tabindex"] is not None:
                eff_ti: Optional[int] = p["tabindex"]
            elif p["tag"] in NATIVE_TAGS:
                eff_ti = 0
            elif p["tag"] in {"a", "area"} and isinstance(p["href"], str) and p["href"].strip() != "":
                eff_ti = 0
            else:
                eff_ti = None

            prog_focusable = (not blocked) and (not p["disabled"]) and (eff_vis == "visible") and (eff_ti is not None)
            seq_focusable = prog_focusable and (eff_ti is not None and eff_ti >= 0)
            table[nid] = {
                "blocked": blocked,
                "eff_vis": eff_vis,
                "eff_ti": eff_ti,
                "prog": prog_focusable,
                "seq": seq_focusable,
                "autofocus": p["autofocus"],
            }
            for ch in self.children[nid]:
                _walk(ch, blocked, eff_vis)

        _walk(self.root_id, False, "visible")
        return table

    def sequential_order(self, scope_root: str, table: Dict[str, Dict[str, Any]]) -> Tuple[List[str], List[str], List[Tuple[int, str]], Dict[str, int]]:
        pre = self.subtree_ids(scope_root)
        dom_pos = {nid: i for i, nid in enumerate(pre)}
        pos_items: List[Tuple[int, int, str]] = []
        zero_items: List[Tuple[int, str]] = []
        for idx, nid in enumerate(pre):
            info = table[nid]
            if not info["seq"]:
                continue
            ti = info["eff_ti"]
            if ti > 0:
                pos_items.append((ti, idx, nid))
            elif ti == 0:
                zero_items.append((idx, nid))
        pos_items.sort(key=lambda x: (x[0], x[1]))
        pos_ids = [nid for _, _, nid in pos_items]
        order = pos_ids + [nid for _, nid in zero_items]
        return order, pos_ids, zero_items, dom_pos

    def capture_anchor(self, nid: str) -> Dict[str, Any]:
        par = self.parent[nid]
        idx = self.children[par].index(nid) if par is not None else 0
        return {"parent_id": par, "index": idx, "ancestors": self.ancestors_of(nid)}

    def restore(self, scope_root: str, target_id: Optional[str], anchor: Optional[Dict[str, Any]], in_modal: bool) -> Tuple[Optional[str], str]:
        table = self.flatten_table()
        if target_id is None:
            if not in_modal:
                return None, "none"
            order, _, _, _ = self.sequential_order(scope_root, table)
            desc = [nid for nid in order if nid != scope_root]
            if desc:
                return desc[0], "scope_first_sequential"
            if table[scope_root]["prog"]:
                return scope_root, "scope_root"
            return None, "none"

        if target_id in self.attrs and self.in_scope(target_id, scope_root) and table[target_id]["prog"]:
            return target_id, "trigger"

        if target_id in self.attrs:
            par = self.parent[target_id]
            if par is not None:
                pos = self.children[par].index(target_id)
                foll = self.children[par][pos + 1 :]
                prec = list(reversed(self.children[par][:pos]))
            else:
                foll, prec = [], []
            ancs = self.ancestors_of(target_id)
        elif anchor is not None:
            par = anchor["parent_id"] if anchor["parent_id"] in self.attrs else None
            if par is not None:
                c = max(0, min(anchor["index"], len(self.children[par])))
                foll = self.children[par][c:]
                prec = list(reversed(self.children[par][:c]))
            else:
                foll, prec = [], []
            ancs = list(anchor["ancestors"])
        else:
            par, foll, prec, ancs = None, [], [], []

        if par is not None and self.in_scope(par, scope_root):
            for sib in foll:
                for cand in self.subtree_ids(sib):
                    if table[cand]["seq"]:
                        return cand, "following_sibling"
            for sib in prec:
                for cand in reversed(self.subtree_ids(sib)):
                    if table[cand]["seq"]:
                        return cand, "preceding_sibling"

        for aid in ancs:
            if aid not in self.attrs:
                continue
            if aid == scope_root:
                break
            if self.in_scope(aid, scope_root) and table[aid]["prog"]:
                return aid, "focusable_ancestor"

        order, _, _, _ = self.sequential_order(scope_root, table)
        desc = [nid for nid in order if nid != scope_root]
        if desc:
            return desc[0], "scope_first_sequential"
        if table[scope_root]["prog"]:
            return scope_root, "scope_root"
        return None, "none"

    def step_action(self, action: Dict[str, Any]) -> Tuple[bool, Optional[List[str]], Optional[str]]:
        atype = str(action.get("type", ""))
        scope = self.scope_id()
        table = self.flatten_table()

        if atype in ("tab", "shift_tab"):
            backward = atype == "shift_tab"
            order, pos_ids, zero_items, dom_pos = self.sequential_order(scope, table)
            if not order:
                if self.active is not None and self.in_scope(self.active, scope) and table[self.active]["prog"]:
                    pass
                elif self.modal_stack and table[scope]["prog"]:
                    self.active = scope
                else:
                    self.active = None
                return True, None, None
            if self.active is None or not self.in_scope(self.active, scope):
                self.active = order[-1] if backward else order[0]
                return True, None, None
            if self.active in order:
                i = order.index(self.active)
                self.active = order[(i - 1) % len(order)] if backward else order[(i + 1) % len(order)]
                return True, None, None
            if self.active == scope:
                self.active = order[-1] if backward else order[0]
                return True, None, None
            cur_dom = dom_pos[self.active]
            if not backward:
                for z_dom, z_id in zero_items:
                    if z_dom > cur_dom:
                        self.active = z_id
                        return True, None, None
                self.active = order[0]
                return True, None, None
            for z_dom, z_id in reversed(zero_items):
                if z_dom < cur_dom:
                    self.active = z_id
                    return True, None, None
            self.active = pos_ids[-1] if pos_ids else order[-1]
            return True, None, None

        if atype == "focus":
            tid = str(action.get("id", ""))
            if tid in self.attrs and self.in_scope(tid, scope) and table[tid]["prog"]:
                self.active = tid
                return True, None, None
            return False, None, None

        if atype == "blur":
            self.active = None
            return True, None, None

        if atype == "get_focus_order":
            return True, self.sequential_order(scope, table)[0], None

        if atype == "open_modal":
            mid = str(action.get("modal_id", ""))
            if mid not in self.attrs or mid == self.root_id or any(m["modal_id"] == mid for m in self.modal_stack):
                return False, None, None
            trig = str(action["trigger_id"]) if action.get("trigger_id") is not None else self.active
            anch = self.capture_anchor(trig) if (trig is not None and trig in self.attrs) else None
            self.modal_stack.append({"modal_id": mid, "trigger_id": trig, "anchor": anch})
            # Pick initial modal focus
            pre = self.subtree_ids(mid)
            picked: Optional[str] = None
            for nid in pre[1:]:
                if table[nid]["autofocus"] and table[nid]["prog"]:
                    picked = nid
                    break
            if picked is None:
                order, _, _, _ = self.sequential_order(mid, table)
                for nid in order:
                    if nid != mid:
                        picked = nid
                        break
            if picked is None and table[mid]["prog"]:
                picked = mid
            self.active = picked
            return True, None, None

        if atype == "close_modal":
            if not self.modal_stack:
                return False, None, None
            req = action.get("modal_id")
            if req is None:
                idx = len(self.modal_stack) - 1
            else:
                hits = [i for i, m in enumerate(self.modal_stack) if m["modal_id"] == str(req)]
                if not hits:
                    return False, None, None
                idx = hits[0]
            frame = self.modal_stack[idx]
            del self.modal_stack[idx:]
            self.active, reason = self.restore(self.scope_id(), frame["trigger_id"], frame["anchor"], bool(self.modal_stack))
            return True, None, reason

        if atype == "set_attr":
            tid = str(action.get("id", ""))
            if tid not in self.attrs:
                return False, None, None
            raw_a = dict(action.get("attrs", {}))
            p = self.attrs[tid]
            if isinstance(raw_a.get("style"), dict):
                st = raw_a["style"]
                if "display" in st:
                    p["display"] = _norm_str(st["display"])
                if "visibility" in st:
                    p["visibility"] = _norm_str(st["visibility"])
            for k, v in raw_a.items():
                if k == "tabindex":
                    p["tabindex"] = _parse_ti(v)
                elif k == "href":
                    p["href"] = v if isinstance(v, str) else None
                elif k in ("disabled", "hidden", "inert", "autofocus"):
                    p[k] = bool(v)
                elif k in ("display", "visibility"):
                    p[k] = _norm_str(v)
                elif k == "tag":
                    p["tag"] = str(v).lower()
            new_table = self.flatten_table()
            if self.active is not None:
                if self.active not in self.attrs or not self.in_scope(self.active, scope) or not new_table[self.active]["prog"]:
                    self.active, reason = self.restore(scope, self.active, None, bool(self.modal_stack))
                    return True, None, reason
            return True, None, None

        if atype == "remove_node":
            tid = str(action.get("id", ""))
            if tid == self.root_id or tid not in self.attrs:
                return False, None, None
            par = self.parent[tid]
            if par is None:
                return False, None, None
            ridx = self.children[par].index(tid)
            rem_set = set(self.subtree_ids(tid))

            for m in self.modal_stack:
                if m["trigger_id"] is not None and m["trigger_id"] in rem_set:
                    m["anchor"] = self.capture_anchor(m["trigger_id"])
            for m in self.modal_stack:
                if (
                    m["trigger_id"] is not None
                    and m["trigger_id"] not in self.attrs
                    and m["anchor"] is not None
                    and m["anchor"]["parent_id"] == par
                    and ridx < m["anchor"]["index"]
                ):
                    m["anchor"]["index"] -= 1

            act_anchor = self.capture_anchor(self.active) if (self.active is not None and self.active in rem_set) else None

            del self.children[par][ridx]
            for rid in rem_set:
                self.attrs.pop(rid, None)
                self.parent.pop(rid, None)
                self.children.pop(rid, None)

            rem_modals = [i for i, m in enumerate(self.modal_stack) if m["modal_id"] in rem_set]
            if rem_modals:
                oidx = rem_modals[0]
                frame = self.modal_stack[oidx]
                del self.modal_stack[oidx:]
                self.active, reason = self.restore(self.scope_id(), frame["trigger_id"], frame["anchor"], bool(self.modal_stack))
                return True, None, reason
            if self.active is not None and self.active in rem_set:
                self.active, reason = self.restore(self.scope_id(), self.active, act_anchor, bool(self.modal_stack))
                return True, None, reason
            return True, None, None

        if atype == "insert_node":
            pid = str(action.get("parent_id", ""))
            raw_n = action.get("node")
            if pid not in self.attrs or not isinstance(raw_n, dict) or "id" not in raw_n:
                return False, None, None
            # Check for duplicate IDs inside new subtree or existing DOM
            seen: List[str] = []

            def _collect_raw(r: Dict[str, Any]) -> None:
                seen.append(str(r["id"]))
                for c in r.get("children", []):
                    _collect_raw(c)

            _collect_raw(raw_n)
            if len(seen) != len(set(seen)) or any(x in self.attrs for x in seen):
                return False, None, None
            new_id = self._ingest(raw_n, pid)
            ridx_raw = action.get("index")
            ins_idx = len(self.children[pid]) if ridx_raw is None else max(0, min(int(ridx_raw), len(self.children[pid])))
            self.children[pid].insert(ins_idx, new_id)
            for m in self.modal_stack:
                if (
                    m["trigger_id"] is not None
                    and m["trigger_id"] not in self.attrs
                    and m["anchor"] is not None
                    and m["anchor"]["parent_id"] == pid
                    and ins_idx < m["anchor"]["index"]
                ):
                    m["anchor"]["index"] += 1
            return True, None, None

        return False, None, None


def run_oracle(workload: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Run independent flattened-order oracle and return (expected_output, per_step_tables)."""
    sim = FlattenedDomOracle(copy.deepcopy(workload["dom"]))
    init_f = workload.get("initial_focus")
    if init_f is not None:
        t0 = sim.flatten_table()
        fid = str(init_f)
        if fid in sim.attrs and t0[fid]["prog"]:
            sim.active = fid

    trace: List[Dict[str, Any]] = []
    step_snapshots: List[Dict[str, Any]] = []
    for step, act in enumerate(workload.get("actions", [])):
        ok, rep_order, reason = sim.step_action(act)
        post_table = sim.flatten_table()
        post_scope = sim.scope_id()
        post_cands = sim.sequential_order(post_scope, post_table)[0]
        trace.append({
            "step": step,
            "type": str(act.get("type", "")),
            "ok": ok,
            "active_element": sim.active,
            "modal_stack": [m["modal_id"] for m in sim.modal_stack],
            "active_scope": post_scope,
            "candidate_sequence": post_cands,
            "focus_order": rep_order,
            "restoration": reason,
        })
        step_snapshots.append({
            "table": post_table,
            "scope_nodes": set(sim.subtree_ids(post_scope)),
            "modal_stack": [m["modal_id"] for m in sim.modal_stack],
            "scope": post_scope,
        })

    final_table = sim.flatten_table()
    final_scope = sim.scope_id()
    expected = {
        "status": "ok",
        "active_element": sim.active,
        "modal_stack": [m["modal_id"] for m in sim.modal_stack],
        "active_scope": final_scope,
        "focus_order": sim.sequential_order(final_scope, final_table)[0],
        "trace": trace,
    }
    return expected, step_snapshots


def _check_schema(out: Any, expected_steps: int) -> List[str]:
    if not isinstance(out, dict):
        return ["B1_SCHEMA_CONTRACT:output_not_dict"]
    req = ("status", "active_element", "modal_stack", "active_scope", "focus_order", "trace")
    miss = [k for k in req if k not in out]
    if miss:
        return [f"B1_SCHEMA_CONTRACT:missing_keys={miss}"]
    if out["status"] != "ok":
        return [f"B1_SCHEMA_CONTRACT:status={out['status']}"]
    if not isinstance(out["trace"], list) or len(out["trace"]) != expected_steps:
        return [f"B1_SCHEMA_CONTRACT:trace_len={len(out['trace']) if isinstance(out['trace'], list) else -1}!=exp={expected_steps}"]
    req_t = ("step", "type", "ok", "active_element", "modal_stack", "active_scope", "candidate_sequence", "focus_order", "restoration")
    for idx, entry in enumerate(out["trace"]):
        if not isinstance(entry, dict):
            return [f"B1_SCHEMA_CONTRACT:trace[{idx}]_not_dict"]
        tmiss = [k for k in req_t if k not in entry]
        if tmiss:
            return [f"B1_SCHEMA_CONTRACT:trace[{idx}]_missing={tmiss}"]
    return []


def verify_case(
    case_spec: Dict[str, Any],
    candidate_output: Any,
) -> Tuple[bool, List[str], List[str], Optional[Dict[str, Any]], int]:
    """Verify candidate output against independent oracle + universal runtime invariants.

    Returns: (passed, blockers, diffs, first_diff, invariant_violation_count)
    """
    wl = case_spec["workload"]
    expected, snapshots = run_oracle(wl)
    schema_err = _check_schema(candidate_output, len(wl.get("actions", [])))
    if schema_err:
        first_diff = {"step": "schema", "field": "schema", "expected": "valid_schema", "actual": schema_err[0]}
        return False, schema_err, schema_err, first_diff, 1

    blockers: List[str] = []
    diffs: List[str] = []
    first_diff: Optional[Dict[str, Any]] = None
    inv_violations = 0
    feature_cls = case_spec.get("feature_class", "general")

    def _record_diff(step: Any, field: str, exp_v: Any, act_v: Any) -> None:
        nonlocal first_diff
        diffs.append(f"step={step}.{field}: got={act_v!r} exp={exp_v!r}")
        if first_diff is None:
            first_diff = {"step": step, "field": field, "expected": exp_v, "actual": act_v}

    def _tag_feature(detail: str) -> None:
        if feature_cls == "tabindex":
            blockers.append(f"B2_TABINDEX_ORDERING:{detail}")
        elif feature_cls == "visibility":
            blockers.append(f"B3_INVALID_HIDDEN_DISABLED_FOCUS:{detail}")
        elif feature_cls == "modal":
            blockers.append(f"B4_MODAL_ESCAPE_OR_NESTING:{detail}")
        elif feature_cls == "restoration":
            blockers.append(f"B5_RESTORATION_FALLBACK_ERROR:{detail}")
        elif feature_cls == "mutation":
            blockers.append(f"B6_DYNAMIC_MUTATION_STATE:{detail}")

    # 1. Universal invariants checked independently on every trace step
    for idx, (cand_step, exp_step, snap) in enumerate(zip(candidate_output["trace"], expected["trace"], snapshots)):
        table: Dict[str, Dict[str, Any]] = snap["table"]
        scope_nodes: Set[str] = snap["scope_nodes"]
        c_act = cand_step["active_element"]

        # Invariant A: Active element must exist and be focusable (never disabled/hidden/display:none/inert/vis:hidden)
        if c_act is not None:
            if c_act not in table:
                blockers.append(f"B6_DYNAMIC_MUTATION_STATE:step_{idx}_focused_removed_node({c_act})")
                inv_violations += 1
            elif not table[c_act]["prog"]:
                blockers.append(f"B3_INVALID_HIDDEN_DISABLED_FOCUS:step_{idx}_invalid_focus({c_act})")
                inv_violations += 1

        # Invariant B: Active element must never escape the active modal trap
        if snap["modal_stack"] and c_act is not None and c_act not in scope_nodes:
            blockers.append(f"B4_MODAL_ESCAPE_OR_NESTING:step_{idx}_escaped_modal({c_act}_not_in_{snap['scope']})")
            inv_violations += 1

        # Invariant C: candidate_sequence must never contain tabindex<0, invalid nodes, or out-of-modal nodes
        c_cands = cand_step["candidate_sequence"]
        if isinstance(c_cands, list):
            for cid in c_cands:
                if cid not in table or not table[cid]["seq"]:
                    if cid in table and table[cid]["prog"] and (table[cid]["eff_ti"] or 0) < 0:
                        blockers.append(f"B2_TABINDEX_ORDERING:step_{idx}_neg1_in_sequence({cid})")
                    else:
                        blockers.append(f"B3_INVALID_HIDDEN_DISABLED_FOCUS:step_{idx}_invalid_in_sequence({cid})")
                    inv_violations += 1
                    break
                if snap["modal_stack"] and cid not in scope_nodes:
                    blockers.append(f"B4_MODAL_ESCAPE_OR_NESTING:step_{idx}_candidate_escaped_modal({cid})")
                    inv_violations += 1
                    break

        # 2. Exact trace step comparison against independent oracle
        for fld in ("ok", "active_element", "modal_stack", "active_scope", "candidate_sequence", "focus_order", "restoration"):
            if cand_step[fld] != exp_step[fld]:
                _record_diff(idx, fld, exp_step[fld], cand_step[fld])
                if fld == "restoration" or (exp_step["type"] == "close_modal" and fld == "active_element"):
                    blockers.append(f"B5_RESTORATION_FALLBACK_ERROR:step_{idx}_{fld}")
                elif fld in ("modal_stack", "active_scope"):
                    blockers.append(f"B4_MODAL_ESCAPE_OR_NESTING:step_{idx}_{fld}")
                else:
                    _tag_feature(f"step_{idx}_{fld}")

    # 3. Final top-level state check
    for fld in ("active_element", "modal_stack", "active_scope", "focus_order"):
        if candidate_output[fld] != expected[fld]:
            _record_diff("final", fld, expected[fld], candidate_output[fld])
            _tag_feature(f"final_{fld}")

    uniq_blockers = list(dict.fromkeys(blockers))
    passed = len(diffs) == 0 and len(uniq_blockers) == 0
    return passed, uniq_blockers, diffs, first_diff, inv_violations
