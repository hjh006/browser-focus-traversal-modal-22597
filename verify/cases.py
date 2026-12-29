#!/usr/bin/env python3
"""45 hidden synthetic test cases for Order #22597 / Bid #86437.

Categories aligned with Bid #86437 rubric:
- core (20 cases -> 40 pts Core Behavior)
- boundary_and_regression (25 cases: 19 edge + 6 legacy -> 20 pts Boundary & Regression)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


def _n(nid: str, tag: str = "button", children: List[Dict[str, Any]] | None = None, **kw: Any) -> Dict[str, Any]:
    node: Dict[str, Any] = {"id": nid, "tag": tag}
    if children is not None:
        node["children"] = children
    node.update(kw)
    return node


def _doc(*children: Dict[str, Any], **kw: Any) -> Dict[str, Any]:
    return _n("doc", "body", list(children), **kw)


def _case(
    cid: str,
    category: str,
    sub_category: str,
    feature_class: str,
    dom: Dict[str, Any],
    actions: List[Dict[str, Any]],
    initial_focus: str | None = None,
) -> Dict[str, Any]:
    return {
        "id": cid,
        "category": category,
        "sub_category": sub_category,
        "feature_class": feature_class,
        "workload": {
            "dom": dom,
            "initial_focus": initial_focus,
            "actions": actions,
        },
    }


def _build_stress_dom() -> Dict[str, Any]:
    return _doc(
        _n("hdr", "header", [
            _n("logo_link", "a", href="/"),
            _n("skip_nav", "a", href="#main", tabindex=1),
            _n("nav_btn_1", "button"),
            _n("nav_btn_dis", "button", disabled=True),
            _n("nav_btn_2", "button", tabindex=2),
        ]),
        _n("bg_drawer", "aside", [
            _n("drawer_search", "input", tabindex=1),
            _n("drawer_close", "button"),
        ], inert=True),
        _n("main", "main", [
            _n("sec_status", "h2", tabindex=-1),
            _n("toolbar", "div", [
                _n("tb_prev", "button"),
                _n("tb_open_m1", "button"),
                _n("tb_badge", "span", tabindex=-1),
                _n("tb_next", "button"),
            ]),
            _n("float_host", "div", [
                _n("float_hidden_btn", "button"),
                _n("float_visible_box", "div", [
                    _n("float_ok", "button"),
                    _n("float_rehidden", "button", visibility="hidden"),
                ], visibility="visible"),
            ], visibility="hidden"),
            _n("ghost_box", "div", [
                _n("ghost_btn", "button", visibility="visible"),
            ], display="none"),
            _n("form_sec", "section", [
                _n("inp_name", "input"),
                _n("sel_role", "select"),
                _n("ta_bio", "textarea"),
                _n("sum_adv", "summary"),
                _n("frame_prev", "iframe"),
                _n("area_map", "area", href="#m"),
            ], tabindex=-1),
        ], tabindex=-1),
        _n("m1", "div", [
            _n("m1_title", "h3", tabindex=-1),
            _n("m1_cancel", "button"),
            _n("m1_open_m2", "button", autofocus=True),
            _n("m1_save", "button", tabindex=1),
        ], tabindex=-1, hidden=True),
        _n("m2", "div", [
            _n("m2_grp", "div", [
                _n("m2_open_m3", "button"),
            ]),
            _n("m2_alt", "button"),
        ], tabindex=-1, hidden=True),
        _n("m3", "div", [
            _n("m3_note", "p"),
        ], tabindex=-1, hidden=True),
    )


def build_cases() -> List[Dict[str, Any]]:
    return [
        # =====================================================================
        # CORE BEHAVIOR (20 cases -> 40 pts)
        # =====================================================================
        _case(
            "core_01_positive_tabindex_ascending_before_zero",
            "core", "core", "tabindex",
            _doc(
                _n("z1", "button"),
                _n("p3", "button", tabindex=3),
                _n("p1", "input", tabindex=1),
                _n("z2", "a", href="/about"),
                _n("p2", "div", tabindex=2),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
                {"type": "shift_tab"}, {"type": "shift_tab"},
            ],
        ),
        _case(
            "core_02_positive_tabindex_tie_breaks_by_dom_order",
            "core", "core", "tabindex",
            _doc(
                _n("c1", "div", [
                    _n("t2_first", "button", tabindex=2),
                    _n("t1_first", "button", tabindex=1),
                ]),
                _n("t2_second", "input", tabindex=2),
                _n("c2", "div", [
                    _n("t1_second", "div", tabindex=1),
                    _n("t2_third", "button", tabindex=2),
                ]),
                _n("z0", "button"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
                {"type": "shift_tab"},
            ],
        ),
        _case(
            "core_03_tabindex_neg1_programmatic_only",
            "core", "core", "tabindex",
            _doc(
                _n("b1", "button"),
                _n("h_neg", "h2", tabindex=-1),
                _n("b2", "button"),
                _n("btn_neg", "button", tabindex=-1),
                _n("b3", "button"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
                {"type": "focus", "id": "h_neg"},
                {"type": "tab"},
                {"type": "focus", "id": "h_neg"},
                {"type": "shift_tab"},
                {"type": "focus", "id": "btn_neg"},
                {"type": "tab"},
                {"type": "focus", "id": "btn_neg"},
                {"type": "shift_tab"},
            ],
        ),
        _case(
            "core_04_tabindex_neg1_interior_with_positive_tabindex",
            "core", "core", "tabindex",
            _doc(
                _n("neg_before", "div", tabindex=-1),
                _n("z1", "button"),
                _n("neg_mid", "div", tabindex=-1),
                _n("p1", "button", tabindex=1),
                _n("z2", "button"),
                _n("p2", "button", tabindex=2),
                _n("neg_after", "div", tabindex=-1),
            ),
            [
                {"type": "focus", "id": "neg_before"}, {"type": "tab"},
                {"type": "focus", "id": "neg_before"}, {"type": "shift_tab"},
                {"type": "focus", "id": "neg_mid"}, {"type": "tab"},
                {"type": "focus", "id": "neg_mid"}, {"type": "shift_tab"},
                {"type": "focus", "id": "neg_after"}, {"type": "tab"},
                {"type": "focus", "id": "neg_after"}, {"type": "shift_tab"},
            ],
        ),
        _case(
            "core_05_disabled_controls_excluded",
            "core", "core", "visibility",
            _doc(
                _n("b_ok1", "button"),
                _n("b_dis_nat", "button", disabled=True),
                _n("b_dis_pos", "input", disabled=True, tabindex=1),
                _n("b_dis_neg", "div", disabled=True, tabindex=-1),
                _n("dis_wrap", "div", [
                    _n("child_inside_dis_wrap", "button"),
                ], disabled=True),
                _n("b_ok2", "select"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "b_dis_nat"},
                {"type": "focus", "id": "b_dis_pos"},
                {"type": "focus", "id": "b_dis_neg"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
            ],
        ),
        _case(
            "core_06_hidden_and_display_none_subtree_masking",
            "core", "core", "visibility",
            _doc(
                _n("b1", "button"),
                _n("hid_anc", "div", [
                    _n("hid_child", "button", tabindex=1),
                    _n("hid_deep", "div", [_n("hid_neg", "div", tabindex=-1)]),
                ], hidden=True),
                _n("none_anc", "section", [
                    _n("none_child", "input"),
                    _n("none_link", "a", href="/x", tabindex=2),
                ], display="none"),
                _n("self_hid", "button", hidden=True),
                _n("self_none", "button", display="none"),
                _n("b2", "button"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "hid_child"},
                {"type": "focus", "id": "hid_neg"},
                {"type": "focus", "id": "none_child"},
                {"type": "focus", "id": "self_hid"},
                {"type": "focus", "id": "self_none"},
                {"type": "tab"}, {"type": "tab"},
            ],
        ),
        _case(
            "core_07_inert_subtree_masking",
            "core", "core", "visibility",
            _doc(
                _n("b1", "button"),
                _n("inert_anc", "div", [
                    _n("inert_pos", "button", tabindex=1),
                    _n("inert_neg", "div", tabindex=-1),
                    _n("inert_vis_override", "button", visibility="visible"),
                ], inert=True),
                _n("self_inert", "button", inert=True),
                _n("b2", "button"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "inert_pos"},
                {"type": "focus", "id": "inert_neg"},
                {"type": "focus", "id": "inert_vis_override"},
                {"type": "focus", "id": "self_inert"},
                {"type": "tab"}, {"type": "tab"}, {"type": "shift_tab"},
            ],
        ),
        _case(
            "core_08_visibility_hidden_with_visible_override",
            "core", "core", "visibility",
            _doc(
                _n("b0", "button"),
                _n("v_hid", "div", [
                    _n("v_inh_hid", "button"),
                    _n("v_vis_wrap", "div", [
                        _n("v_vis_btn", "button"),
                        _n("v_vis_nested", "span", [_n("v_inh_vis", "input")]),
                        _n("v_re_hid", "div", [_n("v_re_hid_btn", "button")], visibility="hidden"),
                    ], visibility="visible"),
                ], visibility="hidden"),
                _n("b_end", "button"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "v_inh_hid"},
                {"type": "focus", "id": "v_re_hid_btn"},
                {"type": "focus", "id": "v_vis_btn"},
                {"type": "tab"}, {"type": "tab"}, {"type": "shift_tab"},
            ],
        ),
        _case(
            "core_09_visibility_override_blocked_by_hidden_display_inert_disabled",
            "core", "core", "visibility",
            _doc(
                _n("ok_btn", "button"),
                _n("a_hid", "div", [_n("v1", "button", visibility="visible")], hidden=True),
                _n("a_none", "div", [_n("v2", "button", visibility="visible")], display="none"),
                _n("a_inert", "div", [_n("v3", "button", visibility="visible")], inert=True),
                _n("a_vhid", "div", [_n("v4_dis", "button", visibility="visible", disabled=True)], visibility="hidden"),
                _n("a_vhid2", "div", [_n("v5_ok", "button", visibility="visible")], visibility="hidden"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "v1"},
                {"type": "focus", "id": "v2"},
                {"type": "focus", "id": "v3"},
                {"type": "focus", "id": "v4_dis"},
                {"type": "focus", "id": "v5_ok"},
            ],
        ),
        _case(
            "core_10_single_modal_trap_and_wrap",
            "core", "core", "modal",
            _doc(
                _n("bg1", "button"),
                _n("open_btn", "button"),
                _n("bg2", "button"),
                _n("modal1", "div", [
                    _n("m_in", "input"),
                    _n("m_ok", "button"),
                    _n("m_cancel", "button"),
                ], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "modal1"},
                {"type": "get_focus_order"},
                {"type": "focus", "id": "bg1"},
                {"type": "focus", "id": "open_btn"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
                {"type": "shift_tab"}, {"type": "shift_tab"},
                {"type": "close_modal"},
                {"type": "tab"},
            ],
            initial_focus="open_btn",
        ),
        _case(
            "core_11_modal_initial_focus_autofocus_priority",
            "core", "core", "modal",
            _doc(
                _n("trig", "button"),
                _n("m1", "div", [
                    _n("first_btn", "button", tabindex=1),
                    _n("af_disabled", "input", autofocus=True, disabled=True),
                    _n("af_hidden_box", "div", [_n("af_hidden", "input", autofocus=True)], hidden=True),
                    _n("af_winner", "h2", tabindex=-1, autofocus=True),
                    _n("after_af", "button"),
                    _n("af_second", "input", autofocus=True),
                ], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "tab"},
                {"type": "close_modal"},
            ],
            initial_focus="trig",
        ),
        _case(
            "core_12_modal_initial_focus_positive_tabindex_and_root_fallback",
            "core", "core", "modal",
            _doc(
                _n("trig", "button"),
                _n("m_pos", "div", [
                    _n("m_z1", "button"),
                    _n("m_p1", "input", tabindex=1),
                ], tabindex=-1),
                _n("m_empty", "div", [
                    _n("m_txt", "p"),
                    _n("m_dis", "button", disabled=True),
                ], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m_pos"},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m_empty"},
                {"type": "tab"},
                {"type": "shift_tab"},
                {"type": "focus", "id": "trig"},
                {"type": "close_modal"},
            ],
            initial_focus="trig",
        ),
        _case(
            "core_13_nested_three_level_modals_lifo",
            "core", "core", "modal",
            _doc(
                _n("doc_open", "button"),
                _n("m1", "div", [
                    _n("m1_a", "button"),
                    _n("m1_open2", "button"),
                ], tabindex=-1),
                _n("m2", "div", [
                    _n("m2_open3", "button"),
                    _n("m2_b", "button"),
                ], tabindex=-1),
                _n("m3", "div", [
                    _n("m3_x", "input"),
                    _n("m3_y", "button"),
                ], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "tab"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "focus", "id": "m1_a"},
                {"type": "open_modal", "modal_id": "m3"},
                {"type": "focus", "id": "m2_b"},
                {"type": "tab"}, {"type": "tab"},
                {"type": "close_modal"},
                {"type": "tab"},
                {"type": "close_modal"},
                {"type": "close_modal"},
            ],
            initial_focus="doc_open",
        ),
        _case(
            "core_14_nested_modal_force_close_outer_unwinds_children",
            "core", "core", "modal",
            _doc(
                _n("doc_trig", "button"),
                _n("m1", "div", [_n("m1_trig", "button")], tabindex=-1),
                _n("m2", "div", [_n("m2_trig", "button")], tabindex=-1),
                _n("m3", "div", [_n("m3_btn", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "open_modal", "modal_id": "m3"},
                {"type": "close_modal", "modal_id": "m2"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "open_modal", "modal_id": "m3"},
                {"type": "close_modal", "modal_id": "m1"},
            ],
            initial_focus="doc_trig",
        ),
        _case(
            "core_15_fallback_tier1_trigger_removed_following_sibling",
            "core", "core", "restoration",
            _doc(
                _n("toolbar", "div", [
                    _n("b_prev", "button"),
                    _n("b_trig", "button"),
                    _n("b_neg", "div", tabindex=-1),
                    _n("b_dis", "button", disabled=True),
                    _n("b_next", "button"),
                    _n("b_next2", "button"),
                ]),
                _n("m1", "div", [_n("m_ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "b_trig"},
                {"type": "close_modal"},
            ],
            initial_focus="b_trig",
        ),
        _case(
            "core_16_fallback_tier2_trigger_removed_preceding_sibling",
            "core", "core", "restoration",
            _doc(
                _n("toolbar", "div", [
                    _n("b_p1", "button"),
                    _n("b_p2", "button"),
                    _n("b_p_neg", "div", tabindex=-1),
                    _n("b_trig", "button"),
                    _n("b_f_hid", "button", hidden=True),
                ]),
                _n("m1", "div", [_n("m_ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "b_trig"},
                {"type": "close_modal"},
            ],
            initial_focus="b_trig",
        ),
        _case(
            "core_17_fallback_tier3_focusable_ancestor_tabindex_neg1",
            "core", "core", "restoration",
            _doc(
                _n("top_btn", "button"),
                _n("card", "section", [
                    _n("inner", "div", [
                        _n("b_trig", "button"),
                    ]),
                ], tabindex=-1),
                _n("after_btn", "button"),
                _n("m1", "div", [_n("m_ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "b_trig"},
                {"type": "close_modal"},
                {"type": "tab"},
            ],
            initial_focus="b_trig",
        ),
        _case(
            "core_18_fallback_tier4_scope_first_sequential",
            "core", "core", "restoration",
            _doc(
                _n("doc_z", "button"),
                _n("doc_p", "button", tabindex=1),
                _n("box", "div", [_n("trig1", "button")]),
                _n("m1", "div", [
                    _n("m1_z", "button"),
                    _n("m1_p", "button", tabindex=1),
                    _n("m1_box", "div", [_n("trig2", "button")]),
                ], tabindex=-1),
                _n("m2", "div", [_n("m2_ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "focus", "id": "trig2"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "remove_node", "id": "trig2"},
                {"type": "close_modal"},
                {"type": "remove_node", "id": "trig1"},
                {"type": "close_modal"},
            ],
            initial_focus="trig1",
        ),
        _case(
            "core_19_fallback_tier5_scope_root_neg1_and_none",
            "core", "core", "restoration",
            _doc(
                _n("trig", "button"),
                _n("m1", "div", [_n("m1_trig", "button")], tabindex=-1),
                _n("m2", "div", [_n("m2_ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "remove_node", "id": "m1_trig"},
                {"type": "close_modal"},
                {"type": "remove_node", "id": "trig"},
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": True}},
                {"type": "set_attr", "id": "m2", "attrs": {"hidden": True}},
                {"type": "close_modal"},
            ],
            initial_focus="trig",
        ),
        _case(
            "core_20_live_remove_and_set_attr_on_active_element",
            "core", "core", "mutation",
            _doc(
                _n("sec", "section", [
                    _n("b1", "button"),
                    _n("b2", "button"),
                    _n("b3", "button"),
                    _n("b4", "button"),
                ], tabindex=-1),
                _n("tail", "button"),
            ),
            [
                {"type": "remove_node", "id": "b2"},
                {"type": "set_attr", "id": "b3", "attrs": {"disabled": True}},
                {"type": "set_attr", "id": "b4", "attrs": {"hidden": True}},
                {"type": "set_attr", "id": "b1", "attrs": {"visibility": "hidden"}},
                {"type": "set_attr", "id": "sec", "attrs": {"inert": True}},
                {"type": "set_attr", "id": "tail", "attrs": {"display": "none"}},
            ],
            initial_focus="b2",
        ),

        # =====================================================================
        # BOUNDARY & REGRESSION (25 cases = 19 edge + 6 legacy -> 20 pts)
        # =====================================================================
        _case(
            "edge_01_trigger_disabled_hidden_inert_while_modal_open",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("grp", "div", [
                    _n("t1", "button"),
                    _n("t2", "button"),
                    _n("t3", "button"),
                ]),
                _n("m1", "div", [_n("ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "t1", "attrs": {"disabled": True}},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "t2", "attrs": {"hidden": True}},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "t3", "attrs": {"inert": True}},
                {"type": "close_modal"},
            ],
            initial_focus="t1",
        ),
        _case(
            "edge_02_trigger_ancestor_hidden_while_modal_open",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("outer", "section", [
                    _n("panel", "div", [
                        _n("p_trig", "button"),
                        _n("p_sib", "button"),
                    ], tabindex=-1),
                ], tabindex=-1),
                _n("other", "button"),
                _n("m1", "div", [_n("ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "panel", "attrs": {"hidden": True}},
                {"type": "close_modal"},
            ],
            initial_focus="p_trig",
        ),
        _case(
            "edge_03_trigger_parent_removed_while_modal_open",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("outer", "section", [
                    _n("panel", "div", [
                        _n("p_trig", "button"),
                        _n("p_sib", "button"),
                    ]),
                ], tabindex=-1),
                _n("m1", "div", [_n("ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "panel"},
                {"type": "close_modal"},
            ],
            initial_focus="p_trig",
        ),
        _case(
            "edge_04_siblings_mutated_after_trigger_removed",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("list", "div", [
                    _n("s0", "button"),
                    _n("s1", "button"),
                    _n("trig", "button"),
                    _n("s2", "button"),
                    _n("s3", "button"),
                ]),
                _n("m1", "div", [_n("ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "trig"},
                {"type": "remove_node", "id": "s0"},
                {"type": "insert_node", "parent_id": "list", "node": _n("s_new_before", "button"), "index": 0},
                {"type": "remove_node", "id": "s2"},
                {"type": "close_modal"},
            ],
            initial_focus="trig",
        ),
        _case(
            "edge_05_sibling_wrapper_descendant_nearest_search",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("bar", "div", [
                    _n("w_prev", "div", [_n("p1", "button"), _n("p2", "button")]),
                    _n("trig1", "button"),
                    _n("w_next", "div", [_n("n1", "button"), _n("n2", "button")]),
                ]),
                _n("bar2", "div", [
                    _n("w_prev2", "div", [_n("q1", "button"), _n("q2", "button")]),
                    _n("trig2", "button"),
                ]),
                _n("m1", "div", [_n("ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1", "trigger_id": "trig1"},
                {"type": "remove_node", "id": "trig1"},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m1", "trigger_id": "trig2"},
                {"type": "remove_node", "id": "trig2"},
                {"type": "close_modal"},
            ],
            initial_focus="trig1",
        ),
        _case(
            "edge_06_modal_node_itself_removed_while_open",
            "boundary_and_regression", "edge", "modal",
            _doc(
                _n("open1", "button"),
                _n("after1", "button"),
                _n("m1", "div", [
                    _n("m1_btn", "button"),
                    _n("m2", "div", [_n("m2_btn", "button")], tabindex=-1),
                ], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "remove_node", "id": "m1"},
            ],
            initial_focus="open1",
        ),
        _case(
            "edge_07_portal_sibling_modals_vs_dom_nested_modals",
            "boundary_and_regression", "edge", "modal",
            _doc(
                _n("doc_btn", "button"),
                _n("m1", "div", [
                    _n("m1_open", "button"),
                    _n("m2_nested", "div", [_n("m2_n_btn", "button")], tabindex=-1, hidden=True),
                ], tabindex=-1),
                _n("m2_portal", "div", [_n("m2_p_btn", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "m2_nested", "attrs": {"hidden": False}},
                {"type": "open_modal", "modal_id": "m2_nested"},
                {"type": "focus", "id": "m1_open"},
                {"type": "close_modal"},
                {"type": "set_attr", "id": "m2_nested", "attrs": {"hidden": True}},
                {"type": "open_modal", "modal_id": "m2_portal"},
                {"type": "focus", "id": "m1_open"},
                {"type": "close_modal"},
                {"type": "close_modal"},
            ],
            initial_focus="doc_btn",
        ),
        _case(
            "edge_08_modal_trigger_outside_outer_modal_scope",
            "boundary_and_regression", "edge", "modal",
            _doc(
                _n("doc_btn", "button"),
                _n("m1", "div", [_n("m1_first", "button"), _n("m1_second", "button")], tabindex=-1),
                _n("m2", "div", [_n("m2_ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2", "trigger_id": "doc_btn"},
                {"type": "close_modal"},
            ],
            initial_focus="doc_btn",
        ),
        _case(
            "edge_09_modal_opened_with_no_trigger_doc_vs_outer_modal",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("doc_btn", "button"),
                _n("m1", "div", [_n("m1_btn", "button")], tabindex=-1),
                _n("m2", "div", [_n("m2_btn", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "blur"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "close_modal"},
                {"type": "close_modal"},
            ],
            initial_focus=None,
        ),
        _case(
            "edge_10_modal_zero_focusables_unfocusable_root",
            "boundary_and_regression", "edge", "modal",
            _doc(
                _n("doc_btn", "button"),
                _n("m_plain", "div", [_n("txt", "span")]),
            ),
            [
                {"type": "open_modal", "modal_id": "m_plain"},
                {"type": "tab"},
                {"type": "shift_tab"},
                {"type": "focus", "id": "doc_btn"},
                {"type": "focus", "id": "m_plain"},
                {"type": "close_modal"},
            ],
            initial_focus="doc_btn",
        ),
        _case(
            "edge_11_modal_tabindex_neg1_root_tab_into_positive_tabindex",
            "boundary_and_regression", "edge", "tabindex",
            _doc(
                _n("doc_btn", "button"),
                _n("m1", "div", [
                    _n("m_z1", "button"),
                    _n("m_p2", "button", tabindex=2),
                    _n("m_z2", "button"),
                ], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "focus", "id": "m1"},
                {"type": "tab"},
                {"type": "focus", "id": "m1"},
                {"type": "shift_tab"},
            ],
            initial_focus="doc_btn",
        ),
        _case(
            "edge_12_visibility_collapse_and_re_hide_chain",
            "boundary_and_regression", "edge", "visibility",
            _doc(
                _n("l1", "div", [
                    _n("b_l1", "button"),
                    _n("l2", "div", [
                        _n("b_l2", "button"),
                        _n("l3", "div", [
                            _n("b_l3", "button"),
                            _n("l4", "div", [_n("b_l4", "button")], visibility="visible"),
                        ], visibility="collapse"),
                    ], visibility="visible"),
                ], visibility="hidden"),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "set_attr", "id": "l4", "attrs": {"visibility": None}},
                {"type": "get_focus_order"},
                {"type": "set_attr", "id": "l3", "attrs": {"visibility": None}},
                {"type": "get_focus_order"},
            ],
        ),
        _case(
            "edge_13_set_attr_tabindex_transitions",
            "boundary_and_regression", "edge", "mutation",
            _doc(
                _n("d1", "div"),
                _n("b1", "button"),
                _n("b2", "button"),
            ),
            [
                {"type": "set_attr", "id": "d1", "attrs": {"tabindex": 0}},
                {"type": "focus", "id": "d1"},
                {"type": "set_attr", "id": "d1", "attrs": {"tabindex": -1}},
                {"type": "get_focus_order"},
                {"type": "set_attr", "id": "d1", "attrs": {"tabindex": None}},
                {"type": "set_attr", "id": "b2", "attrs": {"tabindex": "1"}},
                {"type": "get_focus_order"},
            ],
        ),
        _case(
            "edge_14_native_tags_full_coverage_and_area_href",
            "boundary_and_regression", "edge", "tabindex",
            _doc(
                _n("t_btn", "button"),
                _n("t_inp", "input"),
                _n("t_sel", "select"),
                _n("t_ta", "textarea"),
                _n("t_sum", "summary"),
                _n("t_ifr", "iframe"),
                _n("t_a_ok", "a", href="https://example.org"),
                _n("t_a_ws", "a", href="   "),
                _n("t_area_ok", "area", href="#sec"),
                _n("t_area_no", "area"),
                _n("t_str_pos", "div", tabindex="2"),
                _n("t_str_zero", "span", tabindex="0"),
                _n("t_str_neg", "span", tabindex="-1"),
                _n("t_bool_bad", "div", tabindex=True),
            ),
            [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "t_str_neg"},
                {"type": "focus", "id": "t_a_ws"},
                {"type": "focus", "id": "t_area_no"},
                {"type": "focus", "id": "t_bool_bad"},
            ],
        ),
        _case(
            "edge_15_invalid_and_noop_actions_preserve_state",
            "boundary_and_regression", "edge", "mutation",
            _doc(
                _n("b1", "button"),
                _n("m1", "div", [_n("m1_b", "button")], tabindex=-1),
            ),
            [
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "missing"},
                {"type": "open_modal", "modal_id": "doc"},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "close_modal", "modal_id": "missing"},
                {"type": "remove_node", "id": "doc"},
                {"type": "remove_node", "id": "missing"},
                {"type": "set_attr", "id": "missing", "attrs": {"disabled": True}},
                {"type": "insert_node", "parent_id": "missing", "node": _n("x", "button")},
                {"type": "insert_node", "parent_id": "doc", "node": _n("b1", "button")},
                {"type": "close_modal"},
            ],
            initial_focus="b1",
        ),
        _case(
            "edge_16_live_ancestor_set_attr_invalidates_focus_inside_modal",
            "boundary_and_regression", "edge", "modal",
            _doc(
                _n("bg", "button"),
                _n("m1", "div", [
                    _n("m1_grp", "div", [_n("m1_a", "button"), _n("m1_b", "button")]),
                    _n("m1_fallback", "button"),
                ], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "m1_grp", "attrs": {"inert": True}},
                {"type": "set_attr", "id": "m1_fallback", "attrs": {"display": "none"}},
                {"type": "tab"},
                {"type": "close_modal"},
            ],
            initial_focus="bg",
        ),
        _case(
            "edge_17_tier3_never_prematurely_hits_scope_root_before_tier4",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("doc_trig", "button"),
                _n("m1", "div", [
                    _n("m1_other", "button"),
                    _n("m1_wrap", "div", [_n("m1_trig", "button")]),
                ], tabindex=-1),
                _n("m2", "div", [_n("m2_ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "focus", "id": "m1_trig"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "remove_node", "id": "m1_trig"},
                {"type": "close_modal"},
            ],
            initial_focus="doc_trig",
        ),
        _case(
            "edge_18_re_inserted_trigger_direct_restoration",
            "boundary_and_regression", "edge", "restoration",
            _doc(
                _n("bar", "div", [_n("trig", "button"), _n("sib", "button")]),
                _n("other", "div", []),
                _n("m1", "div", [_n("ok", "button")], tabindex=-1),
            ),
            [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "trig"},
                {"type": "insert_node", "parent_id": "other", "node": _n("trig", "button")},
                {"type": "close_modal"},
            ],
            initial_focus="trig",
        ),
        _case(
            "edge_19_complex_app_shell_stress_multi_modal_mutations",
            "boundary_and_regression", "edge", "modal",
            _build_stress_dom(),
            [
                {"type": "get_focus_order"},
                {"type": "tab"}, {"type": "tab"}, {"type": "tab"},
                {"type": "focus", "id": "drawer_search"},
                {"type": "focus", "id": "ghost_btn"},
                {"type": "focus", "id": "float_ok"},
                {"type": "tab"},
                {"type": "focus", "id": "sec_status"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": False}},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "get_focus_order"},
                {"type": "tab"}, {"type": "tab"}, {"type": "shift_tab"},
                {"type": "set_attr", "id": "m2", "attrs": {"hidden": False}},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "set_attr", "id": "m3", "attrs": {"hidden": False}},
                {"type": "open_modal", "modal_id": "m3"},
                {"type": "tab"},
                {"type": "remove_node", "id": "m2_open_m3"},
                {"type": "close_modal"},
                {"type": "remove_node", "id": "tb_open_m1"},
                {"type": "close_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": True}},
                {"type": "set_attr", "id": "m2", "attrs": {"hidden": True}},
                {"type": "set_attr", "id": "m3", "attrs": {"hidden": True}},
                {"type": "shift_tab"},
                {"type": "remove_node", "id": "tb_prev"},
                {"type": "insert_node", "parent_id": "toolbar", "node": _n("tb_inserted", "button"), "index": 0},
                {"type": "get_focus_order"},
            ],
        ),

        # =====================================================================
        # LEGACY REGRESSION (6 cases -> included in Boundary & Regression 20 pts)
        # =====================================================================
        _case(
            "legacy_01_simple_flat_buttons_tab_cycle",
            "boundary_and_regression", "legacy", "general",
            _doc(_n("b1", "button"), _n("b2", "button"), _n("b3", "button")),
            [{"type": "tab"}, {"type": "tab"}, {"type": "tab"}, {"type": "tab"}],
        ),
        _case(
            "legacy_02_simple_flat_shift_tab_cycle",
            "boundary_and_regression", "legacy", "general",
            _doc(_n("i1", "input"), _n("b1", "button"), _n("s1", "select")),
            [{"type": "shift_tab"}, {"type": "shift_tab"}, {"type": "shift_tab"}, {"type": "shift_tab"}],
        ),
        _case(
            "legacy_03_focus_and_blur_basic",
            "boundary_and_regression", "legacy", "general",
            _doc(_n("b1", "button"), _n("b2", "button"), _n("b3", "button")),
            [{"type": "focus", "id": "b2"}, {"type": "tab"}, {"type": "blur"}, {"type": "shift_tab"}],
        ),
        _case(
            "legacy_04_dynamic_insert_and_order",
            "boundary_and_regression", "legacy", "general",
            _doc(_n("b1", "button"), _n("b3", "button")),
            [
                {"type": "insert_node", "parent_id": "doc", "node": _n("b0", "button"), "index": 0},
                {"type": "insert_node", "parent_id": "doc", "node": _n("b2", "button"), "index": 2},
                {"type": "insert_node", "parent_id": "doc", "node": _n("b4", "button")},
                {"type": "get_focus_order"},
            ],
        ),
        _case(
            "legacy_05_initial_focus_valid_and_invalid",
            "boundary_and_regression", "legacy", "general",
            _doc(_n("d", "div"), _n("b1", "button"), _n("b2", "button")),
            [{"type": "tab"}],
            initial_focus="b1",
        ),
        _case(
            "legacy_06_empty_actions_and_empty_dom",
            "boundary_and_regression", "legacy", "general",
            _doc(_n("d1", "div"), _n("p1", "p")),
            [],
        ),
    ]


_SYNTHETIC_PATH = Path(__file__).resolve().parent / "synthetic_data.json"


def export_synthetic_data() -> Path:
    data = build_cases()
    _SYNTHETIC_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return _SYNTHETIC_PATH


def load_cases() -> List[Dict[str, Any]]:
    if _SYNTHETIC_PATH.exists():
        return json.loads(_SYNTHETIC_PATH.read_text(encoding="utf-8"))
    return build_cases()


CASES: List[Dict[str, Any]] = load_cases()


if __name__ == "__main__":
    p = export_synthetic_data()
    print(f"Exported {len(build_cases())} synthetic cases to {p}")
