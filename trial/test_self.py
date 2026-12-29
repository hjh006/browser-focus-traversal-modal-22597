#!/usr/bin/env python3
"""Comprehensive self-test suite for browser-focus-traversal-modal-22597."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "starter"))
import engine


class TestFocusabilityAndFiltering(unittest.TestCase):
    def test_native_tags_and_href_rules(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "BODY",
                "children": [
                    {"id": "btn", "tag": "BUTTON"},
                    {"id": "inp", "tag": "input"},
                    {"id": "sel", "tag": "Select"},
                    {"id": "ta", "tag": "textarea"},
                    {"id": "sum", "tag": "summary"},
                    {"id": "ifr", "tag": "IFRAME"},
                    {"id": "a_ok", "tag": "A", "href": " /ok "},
                    {"id": "area_ok", "tag": "Area", "href": "#sec"},
                    {"id": "a_none", "tag": "a"},
                    {"id": "a_empty", "tag": "a", "href": ""},
                    {"id": "a_ws", "tag": "a", "href": "   \t\n"},
                    {"id": "a_non_str", "tag": "a", "href": 42},
                    {"id": "area_ws", "tag": "area", "href": "  "},
                    {"id": "a_ti0", "tag": "a", "tabindex": 0},
                    {"id": "div_plain", "tag": "div"},
                    {"id": "div_ti0", "tag": "div", "tabindex": "0"},
                ],
            },
            "actions": [{"type": "get_focus_order"}],
        }
        out = engine.run(wl)
        self.assertEqual(
            out["focus_order"],
            ["btn", "inp", "sel", "ta", "sum", "ifr", "a_ok", "area_ok", "a_ti0", "div_ti0"],
        )

    def test_tabindex_parsing_edge_cases(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "d_true", "tag": "div", "tabindex": True},
                    {"id": "d_false", "tag": "div", "tabindex": False},
                    {"id": "b_true", "tag": "button", "tabindex": True},
                    {"id": "b_bad_str", "tag": "button", "tabindex": "abc"},
                    {"id": "d_bad_str", "tag": "div", "tabindex": "1.5"},
                    {"id": "d_underscore", "tag": "div", "tabindex": "1_0"},
                    {"id": "d_float", "tag": "div", "tabindex": 2.0},
                    {"id": "d_str_pos", "tag": "div", "tabindex": " +2 "},
                    {"id": "d_str_neg0", "tag": "div", "tabindex": "-0"},
                    {"id": "d_str_neg", "tag": "div", "tabindex": " -3 "},
                ],
            },
            "actions": [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "d_str_neg"},
                {"type": "focus", "id": "d_true"},
                {"type": "focus", "id": "d_false"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["focus_order"], ["d_str_pos", "b_true", "b_bad_str", "d_str_neg0"])
        self.assertEqual([t["ok"] for t in out["trace"][1:]], [True, False, False])
        self.assertEqual(out["active_element"], "d_str_neg")

    def test_disabled_does_not_propagate_to_descendants(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "grp",
                        "tag": "div",
                        "tabindex": 0,
                        "disabled": True,
                        "children": [
                            {"id": "b_child", "tag": "button"},
                            {"id": "b_dis", "tag": "button", "disabled": True, "tabindex": 0},
                            {"id": "b_dis_neg", "tag": "button", "disabled": True, "tabindex": -1},
                        ],
                    }
                ],
            },
            "actions": [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "grp"},
                {"type": "focus", "id": "b_dis"},
                {"type": "focus", "id": "b_dis_neg"},
                {"type": "focus", "id": "b_child"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["focus_order"], ["b_child"])
        self.assertEqual([t["ok"] for t in out["trace"][1:]], [False, False, False, True])

    def test_hidden_display_none_inert_non_overridable(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "h_box",
                        "tag": "div",
                        "hidden": True,
                        "children": [
                            {"id": "b_in_h", "tag": "button", "hidden": False, "visibility": "visible"}
                        ],
                    },
                    {
                        "id": "d_box",
                        "tag": "div",
                        "style": {"display": "NONE"},
                        "children": [
                            {"id": "b_in_d", "tag": "button", "display": "block", "visibility": "visible"}
                        ],
                    },
                    {
                        "id": "i_box",
                        "tag": "div",
                        "inert": True,
                        "children": [
                            {"id": "b_in_i", "tag": "button", "inert": False, "visibility": "visible"}
                        ],
                    },
                    {"id": "ok_btn", "tag": "button", "display": "block", "style": {"display": "none"}},
                ],
            },
            "actions": [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "b_in_h"},
                {"type": "focus", "id": "b_in_d"},
                {"type": "focus", "id": "b_in_i"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["focus_order"], ["ok_btn"])
        self.assertEqual([t["ok"] for t in out["trace"][1:]], [False, False, False])

    def test_visibility_inheritance_and_visible_override(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "vh",
                        "tag": "div",
                        "visibility": "HIDDEN",
                        "children": [
                            {"id": "inh_hidden", "tag": "button"},
                            {
                                "id": "override",
                                "tag": "div",
                                "style": {"visibility": "Visible"},
                                "children": [
                                    {"id": "inh_vis", "tag": "button"},
                                    {"id": "dis_vis", "tag": "button", "disabled": True},
                                    {
                                        "id": "re_col",
                                        "tag": "div",
                                        "visibility": "collapse",
                                        "children": [
                                            {"id": "inh_col", "tag": "button"},
                                            {"id": "col_override", "tag": "button", "visibility": "visible"},
                                        ],
                                    },
                                ],
                            },
                        ],
                    }
                ],
            },
            "initial_focus": "inh_vis",
            "actions": [
                {"type": "get_focus_order"},
                # Clearing override's visibility restores inheritance from vh -> hidden, invalidating inh_vis!
                {"type": "set_attr", "id": "override", "attrs": {"visibility": None}},
                {"type": "get_focus_order"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][0]["focus_order"], ["inh_vis", "col_override"])
        # After clearing override's visibility, inh_vis becomes hidden; col_override still has explicit visibility:visible!
        self.assertEqual(out["trace"][1]["active_element"], "col_override")
        self.assertEqual(out["trace"][1]["restoration"], "following_sibling")
        self.assertEqual(out["trace"][2]["focus_order"], ["col_override"])

    def test_initial_focus_allows_negative_tabindex_and_rejects_blocked(self) -> None:
        dom = {
            "id": "doc",
            "tag": "body",
            "children": [
                {"id": "neg", "tag": "div", "tabindex": -1},
                {"id": "dis", "tag": "button", "disabled": True},
                {"id": "hid", "tag": "button", "hidden": True},
            ],
        }
        self.assertEqual(engine.run({"dom": dom, "initial_focus": "neg", "actions": []})["active_element"], "neg")
        self.assertIsNone(engine.run({"dom": dom, "initial_focus": "dis", "actions": []})["active_element"])
        self.assertIsNone(engine.run({"dom": dom, "initial_focus": "hid", "actions": []})["active_element"])
        self.assertIsNone(engine.run({"dom": dom, "initial_focus": "missing", "actions": []})["active_element"])


class TestTabindexOrderingAndNegativeStepping(unittest.TestCase):
    def test_positive_tabindex_order_ties_and_wrap(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "z1", "tag": "button"},
                    {"id": "p2a", "tag": "button", "tabindex": 2},
                    {"id": "p1", "tag": "div", "tabindex": "1"},
                    {"id": "neg", "tag": "div", "tabindex": -1},
                    {"id": "p2b", "tag": "input", "tabindex": 2},
                    {"id": "z2", "tag": "a", "href": "/x"},
                ],
            },
            "actions": [
                {"type": "get_focus_order"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "shift_tab"},
            ],
        }
        out = engine.run(wl)
        expected_order = ["p1", "p2a", "p2b", "z1", "z2"]
        self.assertEqual(out["focus_order"], expected_order)
        self.assertEqual(
            [t["active_element"] for t in out["trace"][1:]],
            ["p1", "p2a", "p2b", "z1", "z2", "p1", "z2"],
        )

    def test_negative_tabindex_interior_forward_and_backward(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "neg_first", "tag": "div", "tabindex": -1},
                    {"id": "p2", "tag": "button", "tabindex": 2},
                    {"id": "z1", "tag": "button"},
                    {"id": "neg_mid", "tag": "div", "tabindex": -1},
                    {"id": "p1", "tag": "button", "tabindex": 1},
                    {"id": "z2", "tag": "button"},
                    {"id": "neg_last", "tag": "div", "tabindex": -1},
                ],
            },
            # Group A = [p1, p2], Group B = [z1, z2], order = [p1, p2, z1, z2]
            "actions": [
                # From neg_mid: tab skips p1 (positive) and goes to z2
                {"type": "focus", "id": "neg_mid"},
                {"type": "tab"},
                # From neg_mid: shift_tab goes to z1
                {"type": "focus", "id": "neg_mid"},
                {"type": "shift_tab"},
                # From neg_first: tab goes to z1 (first Group B after neg_first)
                {"type": "focus", "id": "neg_first"},
                {"type": "tab"},
                # From neg_first: shift_tab has no Group B before it -> Group A[-1] = p2
                {"type": "focus", "id": "neg_first"},
                {"type": "shift_tab"},
                # From neg_last: tab has no Group B after it -> wrap to order[0] = p1
                {"type": "focus", "id": "neg_last"},
                {"type": "tab"},
                # From neg_last: shift_tab goes to z2
                {"type": "focus", "id": "neg_last"},
                {"type": "shift_tab"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(
            [out["trace"][i]["active_element"] for i in (1, 3, 5, 7, 9, 11)],
            ["z2", "z1", "z1", "p2", "p1", "z2"],
        )

    def test_negative_tabindex_no_group_a_and_no_group_b(self) -> None:
        # No Group A: shift_tab from neg_first wraps to order[-1]
        wl1 = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "neg", "tag": "div", "tabindex": -1},
                    {"id": "z1", "tag": "button"},
                    {"id": "z2", "tag": "button"},
                ],
            },
            "initial_focus": "neg",
            "actions": [{"type": "shift_tab"}],
        }
        self.assertEqual(engine.run(wl1)["active_element"], "z2")

        # No Group B (only Group A): tab -> order[0], shift_tab -> Group A[-1] == order[-1]
        wl2 = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "p2", "tag": "button", "tabindex": 2},
                    {"id": "neg", "tag": "div", "tabindex": -1},
                    {"id": "p1", "tag": "button", "tabindex": 1},
                ],
            },
            "actions": [
                {"type": "focus", "id": "neg"},
                {"type": "tab"},
                {"type": "focus", "id": "neg"},
                {"type": "shift_tab"},
            ],
        }
        out2 = engine.run(wl2)
        self.assertEqual(out2["trace"][1]["active_element"], "p1")
        self.assertEqual(out2["trace"][3]["active_element"], "p2")

    def test_scope_root_negative_tabindex_and_empty_order_rules(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "tabindex": -1,
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "b2", "tag": "button"},
                    {"id": "m_empty", "tag": "div", "tabindex": -1, "children": [{"id": "txt", "tag": "p"}]},
                ],
            },
            "actions": [
                {"type": "focus", "id": "doc"},
                {"type": "tab"},
                {"type": "focus", "id": "doc"},
                {"type": "shift_tab"},
                {"type": "open_modal", "modal_id": "m_empty"},
                {"type": "tab"},
                {"type": "shift_tab"},
                {"type": "blur"},
                {"type": "tab"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(
            [t["active_element"] for t in out["trace"]],
            ["doc", "b1", "doc", "b2", "m_empty", "m_empty", "m_empty", None, "m_empty", "b2"],
        )
        self.assertEqual(out["trace"][-1]["restoration"], "trigger")

    def test_empty_order_in_doc_scope_keeps_focused_neg_but_blur_tab_is_none(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "tabindex": -1,
                "children": [{"id": "neg", "tag": "div", "tabindex": -1}],
            },
            "initial_focus": "neg",
            "actions": [
                {"type": "tab"},
                {"type": "shift_tab"},
                {"type": "blur"},
                {"type": "tab"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["neg", "neg", None, None])


class TestNestedModalsAndUnwinding(unittest.TestCase):
    def test_initial_modal_focus_priority(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "trig", "tag": "button"},
                    {
                        "id": "m_auto",
                        "tag": "div",
                        "tabindex": -1,
                        "autofocus": True,
                        "children": [
                            {"id": "m_pos", "tag": "button", "tabindex": 1},
                            {"id": "m_auto_dis", "tag": "button", "disabled": True, "autofocus": True},
                            {"id": "m_auto_div", "tag": "div", "autofocus": True},
                            {"id": "m_auto_neg", "tag": "div", "tabindex": -1, "autofocus": True},
                            {"id": "m_auto_btn", "tag": "button", "autofocus": True},
                        ],
                    },
                    {
                        "id": "m_seq",
                        "tag": "div",
                        "tabindex": 0,
                        "children": [
                            {"id": "ms_z", "tag": "button"},
                            {"id": "ms_p", "tag": "button", "tabindex": 1},
                        ],
                    },
                    {
                        "id": "m_root_only",
                        "tag": "div",
                        "tabindex": -1,
                        "children": [{"id": "mr_neg", "tag": "div", "tabindex": -1}],
                    },
                    {
                        "id": "m_none",
                        "tag": "div",
                        "children": [{"id": "mn_neg", "tag": "div", "tabindex": -1}],
                    },
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "open_modal", "modal_id": "m_auto"},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m_seq"},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m_root_only"},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m_none"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][0]["active_element"], "m_auto_neg")
        self.assertEqual(out["trace"][2]["active_element"], "ms_p")
        self.assertEqual(out["trace"][4]["active_element"], "m_root_only")
        self.assertIsNone(out["trace"][6]["active_element"])
        for i in (1, 3, 5, 7):
            self.assertEqual(out["trace"][i]["active_element"], "trig")
            self.assertEqual(out["trace"][i]["restoration"], "trigger")

    def test_modal_focus_trapping_and_rejections(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "outside", "tag": "button"},
                    {
                        "id": "m1",
                        "tag": "div",
                        "tabindex": -1,
                        "children": [
                            {"id": "m1_a", "tag": "button"},
                            {"id": "m1_b", "tag": "button"},
                        ],
                    },
                ],
            },
            "initial_focus": "outside",
            "actions": [
                {"type": "open_modal", "modal_id": "doc"},
                {"type": "open_modal", "modal_id": "missing"},
                {"type": "close_modal"},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "focus", "id": "outside"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "get_focus_order"},
                {"type": "close_modal", "modal_id": "not_open"},
                {"type": "close_modal", "modal_id": "m1"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["ok"] for t in out["trace"]], [False, False, False, True, False, False, True, True, True, False, True])
        self.assertEqual(out["trace"][3]["active_element"], "m1_a")
        self.assertEqual(out["trace"][6]["active_element"], "m1_b")
        self.assertEqual(out["trace"][7]["active_element"], "m1_a")
        self.assertEqual(out["trace"][8]["focus_order"], ["m1_a", "m1_b"])
        self.assertEqual(out["trace"][10]["active_element"], "outside")
        self.assertEqual(out["trace"][10]["restoration"], "trigger")

    def test_three_level_nested_portal_modals_and_outer_force_close(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "app_btn", "tag": "button"},
                    {"id": "m1", "tag": "div", "children": [{"id": "m1_btn", "tag": "button"}]},
                    {"id": "m2", "tag": "div", "children": [{"id": "m2_btn", "tag": "button"}]},
                    {"id": "m3", "tag": "div", "children": [{"id": "m3_btn", "tag": "button"}]},
                ],
            },
            "initial_focus": "app_btn",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "open_modal", "modal_id": "m3"},
                # Force close m2 unwinds m3 too, restores m2's trigger (m1_btn) inside m1
                {"type": "close_modal", "modal_id": "m2"},
                # Re-open m2 and m3, then force close m1 -> unwinds all and restores app_btn
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "open_modal", "modal_id": "m3"},
                {"type": "close_modal", "modal_id": "m1"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][2]["modal_stack"], ["m1", "m2", "m3"])
        self.assertEqual(out["trace"][3]["modal_stack"], ["m1"])
        self.assertEqual(out["trace"][3]["active_scope"], "m1")
        self.assertEqual(out["trace"][3]["active_element"], "m1_btn")
        self.assertEqual(out["trace"][3]["restoration"], "trigger")
        self.assertEqual(out["trace"][6]["modal_stack"], [])
        self.assertEqual(out["trace"][6]["active_scope"], "doc")
        self.assertEqual(out["trace"][6]["active_element"], "app_btn")
        self.assertEqual(out["trace"][6]["restoration"], "trigger")

    def test_remove_node_unwinds_outer_modal_and_restores_fallback(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "toolbar",
                        "tag": "div",
                        "children": [
                            {"id": "t1", "tag": "button"},
                            {"id": "t2", "tag": "button"},
                        ],
                    },
                    {
                        "id": "m1_wrap",
                        "tag": "div",
                        "children": [
                            {
                                "id": "m1",
                                "tag": "div",
                                "children": [
                                    {"id": "m1_b", "tag": "button"},
                                    {"id": "m2", "tag": "div", "children": [{"id": "m2_b", "tag": "button"}]},
                                ],
                            }
                        ],
                    },
                ],
            },
            "initial_focus": "t1",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "remove_node", "id": "t1"},
                {"type": "remove_node", "id": "m1_wrap"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][2]["modal_stack"], ["m1", "m2"])
        self.assertIsNone(out["trace"][2]["restoration"])
        self.assertEqual(out["trace"][3]["modal_stack"], [])
        self.assertEqual(out["trace"][3]["active_scope"], "doc")
        self.assertEqual(out["trace"][3]["active_element"], "t2")
        self.assertEqual(out["trace"][3]["restoration"], "following_sibling")

    def test_null_trigger_doc_vs_outer_modal(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "m1_b", "tag": "button"}]},
                    {"id": "m2", "tag": "div", "children": [{"id": "m2_b", "tag": "button"}]},
                ],
            },
            "actions": [
                # Open m1 with active_element=None, trigger_id=None
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "blur"},
                # Open m2 with active_element=None -> closing returns to m1 -> Tier 4!
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "close_modal"},
                # Close m1 returning to doc with trigger=None -> None / "none"
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][3]["active_element"], "m1_b")
        self.assertEqual(out["trace"][3]["restoration"], "scope_first_sequential")
        self.assertIsNone(out["trace"][4]["active_element"])
        self.assertEqual(out["trace"][4]["restoration"], "none")


class TestFiveTierRestorationFallback(unittest.TestCase):
    def test_tier1_following_sibling_preorder_skips_negative_and_ignores_positive_sort(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "list",
                        "tag": "div",
                        "children": [
                            {"id": "trig", "tag": "button"},
                            {"id": "s_neg", "tag": "div", "tabindex": -1},
                            {
                                "id": "s_wrap",
                                "tag": "div",
                                "children": [
                                    {"id": "s_zero", "tag": "button"},
                                    {"id": "s_pos", "tag": "button", "tabindex": 1},
                                ],
                            },
                        ],
                    },
                    {"id": "m1", "tag": "div", "children": [{"id": "m1_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "trig"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        # Forward pre-order of s_wrap picks s_zero BEFORE s_pos!
        self.assertEqual(out["active_element"], "s_zero")
        self.assertEqual(out["trace"][-1]["restoration"], "following_sibling")

    def test_tier2_preceding_sibling_nearest_first_reverse_preorder(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "list",
                        "tag": "div",
                        "children": [
                            {"id": "p_far", "tag": "button"},
                            {
                                "id": "p_near",
                                "tag": "div",
                                "tabindex": 0,
                                "children": [
                                    {"id": "pn_1", "tag": "button"},
                                    {"id": "pn_2", "tag": "button"},
                                    {"id": "pn_neg", "tag": "div", "tabindex": -1},
                                ],
                            },
                            {"id": "trig", "tag": "button"},
                            {"id": "f_dis", "tag": "button", "disabled": True},
                        ],
                    },
                    {"id": "m1", "tag": "div", "children": [{"id": "m1_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "set_attr", "id": "trig", "attrs": {"disabled": True}},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        # Reverse pre-order of p_near is [pn_neg(skip), pn_2, pn_1, p_near] -> pn_2!
        self.assertEqual(out["active_element"], "pn_2")
        self.assertEqual(out["trace"][-1]["restoration"], "preceding_sibling")

    def test_tier3_focusable_ancestor_when_parent_disconnected_vs_empty(self) -> None:
        # Case A: ancestor container G removed -> P disconnected -> Tier 1/2 skipped -> Tier 3 finds sec
        wl_a = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "sec",
                        "tag": "section",
                        "tabindex": -1,
                        "children": [
                            {"id": "row1", "tag": "div", "children": [{"id": "r1_btn", "tag": "button"}]},
                            {"id": "row2", "tag": "div", "children": [{"id": "r2_btn", "tag": "button"}]},
                            {"id": "row3", "tag": "div", "children": [{"id": "r3_btn", "tag": "button"}]},
                        ],
                    },
                    {"id": "m1", "tag": "div", "children": [{"id": "m1_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "r2_btn",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "row2"},
                {"type": "close_modal"},
            ],
        }
        out_a = engine.run(wl_a)
        self.assertEqual(out_a["active_element"], "sec")
        self.assertEqual(out_a["trace"][-1]["restoration"], "focusable_ancestor")

        # Case B: live remove_node of active button with no siblings -> Tier 3 finds focusable parent
        wl_b = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "other", "tag": "button"},
                    {"id": "panel", "tag": "section", "tabindex": -1, "children": [{"id": "del_me", "tag": "button"}]},
                ],
            },
            "initial_focus": "del_me",
            "actions": [{"type": "remove_node", "id": "del_me"}],
        }
        out_b = engine.run(wl_b)
        self.assertEqual(out_b["active_element"], "panel")
        self.assertEqual(out_b["trace"][0]["restoration"], "focusable_ancestor")

    def test_tier4_scope_first_sequential_honors_positive_tabindex_and_excludes_scope_root(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "tabindex": 0,
                "children": [
                    {"id": "sec1", "tag": "div", "children": [{"id": "z1", "tag": "button"}, {"id": "p1", "tag": "button", "tabindex": 1}]},
                    {"id": "sec2", "tag": "div", "children": [{"id": "act", "tag": "button"}]},
                ],
            },
            "initial_focus": "act",
            "actions": [{"type": "remove_node", "id": "act"}],
        }
        out = engine.run(wl)
        self.assertEqual(out["active_element"], "p1")
        self.assertEqual(out["trace"][0]["restoration"], "scope_first_sequential")

    def test_tier5_scope_root_and_none(self) -> None:
        wl_root = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "only_btn", "tag": "button"}]},
                ],
            },
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "only_btn"},
            ],
        }
        out_root = engine.run(wl_root)
        self.assertEqual(out_root["active_element"], "m1")
        self.assertEqual(out_root["trace"][1]["restoration"], "scope_root")

        wl_none = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "m1", "tag": "div", "children": [{"id": "only_btn", "tag": "button"}]},
                ],
            },
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "only_btn"},
            ],
        }
        out_none = engine.run(wl_none)
        self.assertIsNone(out_none["active_element"])
        self.assertEqual(out_none["trace"][1]["restoration"], "none")

    def test_tier3_does_not_escape_modal_scope(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "outer_focusable",
                        "tag": "section",
                        "tabindex": -1,
                        "children": [
                            {"id": "m1", "tag": "div", "children": [{"id": "wrap", "tag": "div", "children": [{"id": "mb", "tag": "button"}]}]}
                        ],
                    }
                ],
            },
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "mb"},
            ],
        }
        out = engine.run(wl)
        self.assertIsNone(out["active_element"])
        self.assertEqual(out["trace"][1]["restoration"], "none")

    def test_anchor_index_adjustment_on_subsequent_inserts_and_removes(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "row",
                        "tag": "div",
                        "children": [
                            {"id": "a", "tag": "button"},
                            {"id": "b", "tag": "button"},
                            {"id": "trig", "tag": "button"},
                            {"id": "c", "tag": "button"},
                        ],
                    },
                    {"id": "m1", "tag": "div", "hidden": True, "children": [{"id": "m1_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": False}},
                {"type": "open_modal", "modal_id": "m1"},
                # Insert before live trig -> live trig shifts from idx 2 to idx 3
                {"type": "insert_node", "parent_id": "row", "node": {"id": "pre0", "tag": "button"}, "index": 0},
                # Remove trig -> anchor refreshed at idx 3 (children now: [pre0, a, b, c])
                {"type": "remove_node", "id": "trig"},
                # Insert before gap at idx 0 -> gap shifts to 4 ([pre1, pre0, a, b, c])
                {"type": "insert_node", "parent_id": "row", "node": {"id": "pre1", "tag": "button"}, "index": 0},
                # Remove 'a' at idx 2 (< 4) -> gap shifts to 3 ([pre1, pre0, b, c])
                {"type": "remove_node", "id": "a"},
                # Remove 'c' at idx 3 (>= 3) -> gap stays 3 ([pre1, pre0, b])
                {"type": "remove_node", "id": "c"},
                # Hide m1 before closing so m1_ok isn't in doc's focusables
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": True}},
                # Close m1: following is [], preceding nearest is 'b'!
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["active_element"], "b")
        self.assertEqual(out["trace"][-1]["restoration"], "preceding_sibling")

    def test_anchor_insert_at_exact_vacated_index_becomes_following_sibling(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "row",
                        "tag": "div",
                        "children": [
                            {"id": "a", "tag": "button"},
                            {"id": "trig", "tag": "button"},
                            {"id": "b", "tag": "button"},
                        ],
                    },
                    {"id": "m1", "tag": "div", "children": [{"id": "m1_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "trig"},
                {"type": "insert_node", "parent_id": "row", "node": {"id": "replacement", "tag": "button"}, "index": 1},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["active_element"], "replacement")
        self.assertEqual(out["trace"][-1]["restoration"], "following_sibling")

    def test_set_attr_invalidation_and_non_invalidation(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "a1", "tag": "a", "href": "/go"},
                    {"id": "b1", "tag": "button"},
                    {"id": "d1", "tag": "div", "tabindex": 0},
                    {"id": "b2", "tag": "button"},
                ],
            },
            "initial_focus": "a1",
            "actions": [
                # Changing tabindex to -1 keeps a1 programmatically focusable -> NO restoration!
                {"type": "set_attr", "id": "a1", "attrs": {"tabindex": -1}},
                # Clearing tabindex AND clearing href makes a1 unfocusable -> restores to b1
                {"type": "set_attr", "id": "a1", "attrs": {"tabindex": None, "href": "  "}},
                # Changing tag of b1 to div makes it unfocusable -> restores to d1
                {"type": "set_attr", "id": "b1", "attrs": {"tag": "div"}},
                # Clearing tabindex of d1 makes it unfocusable -> restores to b2
                {"type": "set_attr", "id": "d1", "attrs": {"tabindex": None}},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][0]["active_element"], "a1")
        self.assertIsNone(out["trace"][0]["restoration"])
        self.assertEqual(out["trace"][1]["active_element"], "b1")
        self.assertEqual(out["trace"][1]["restoration"], "following_sibling")
        self.assertEqual(out["trace"][2]["active_element"], "d1")
        self.assertEqual(out["trace"][2]["restoration"], "following_sibling")
        self.assertEqual(out["trace"][3]["active_element"], "b2")
        self.assertEqual(out["trace"][3]["restoration"], "following_sibling")

    def test_set_attr_invalidating_modal_root_does_not_escape_modal(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "before_m1", "tag": "button"},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "inside_m1", "tag": "button"}]},
                    {"id": "after_m1", "tag": "button"},
                ],
            },
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "focus", "id": "m1"},
                # Clearing m1's tabindex must stay inside m1 (Tier 4 -> inside_m1), NOT jump to after_m1!
                {"type": "set_attr", "id": "m1", "attrs": {"tabindex": None}},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][2]["active_element"], "inside_m1")
        self.assertEqual(out["trace"][2]["restoration"], "scope_first_sequential")


class TestMutationsValidationAndDeterminism(unittest.TestCase):
    def test_insert_and_remove_rejections_and_clamping(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [{"id": "b1", "tag": "button"}],
            },
            "actions": [
                # Reject duplicate with existing
                {"type": "insert_node", "parent_id": "doc", "node": {"id": "b1", "tag": "button"}, "index": 0},
                # Reject internal duplicate inside inserted subtree
                {
                    "type": "insert_node",
                    "parent_id": "doc",
                    "node": {
                        "id": "wrap",
                        "tag": "div",
                        "children": [
                            {"id": "dup", "tag": "button"},
                            {"id": "dup", "tag": "button"},
                        ],
                    },
                    "index": 0,
                },
                # Reject missing parent
                {"type": "insert_node", "parent_id": "nope", "node": {"id": "x", "tag": "button"}, "index": 0},
                # Negative index clamps to 0
                {"type": "insert_node", "parent_id": "doc", "node": {"id": "b0", "tag": "button"}, "index": -10},
                # Huge index clamps to end
                {"type": "insert_node", "parent_id": "doc", "node": {"id": "b2", "tag": "button"}, "index": 999},
                # Reject removing root
                {"type": "remove_node", "id": "doc"},
                # Reject removing missing
                {"type": "remove_node", "id": "missing"},
                # Reject set_attr on missing
                {"type": "set_attr", "id": "missing", "attrs": {"disabled": True}},
                # Reject unknown action
                {"type": "unknown_op"},
                {"type": "get_focus_order"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(
            [t["ok"] for t in out["trace"]],
            [False, False, False, True, True, False, False, False, False, True],
        )
        self.assertEqual(out["focus_order"], ["b0", "b1", "b2"])

    def test_deep_dom_no_recursion_error_and_input_immutability_and_determinism(self) -> None:
        # Build a 1,500-level deep DOM tree (exceeds Python default recursion limit 1000)
        leaf = {"id": "deep_btn", "tag": "button"}
        cur = leaf
        for i in range(1500, 0, -1):
            cur = {"id": f"n{i}", "tag": "div", "children": [cur]}
        wl = {
            "dom": {"id": "doc", "tag": "body", "children": [cur, {"id": "top_btn", "tag": "button"}]},
            "actions": [
                {"type": "get_focus_order"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "remove_node", "id": "deep_btn"},
            ],
        }
        out1 = engine.run(wl)
        out2 = engine.run(wl)
        # Running twice yields identical results (proves input DOM was NOT mutated by remove_node!)
        self.assertEqual(out1, out2)
        self.assertEqual(out1["trace"][0]["focus_order"], ["deep_btn", "top_btn"])
        self.assertEqual(out1["active_element"], "top_btn")
        self.assertIsNone(out1["trace"][3]["restoration"])
        self.assertEqual(out1["focus_order"], ["top_btn"])

    def test_input_payload_immutability_on_all_mutations(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button", "style": {"visibility": "visible"}},
                    {"id": "b2", "tag": "button"},
                ],
            },
            "actions": [
                {"type": "set_attr", "id": "b1", "attrs": {"disabled": True, "visibility": None}},
                {"type": "insert_node", "parent_id": "doc", "node": {"id": "b3", "tag": "button"}, "index": 1},
                {"type": "remove_node", "id": "b2"},
            ],
        }
        snapshot = copy.deepcopy(wl)
        engine.run(wl)
        self.assertEqual(wl, snapshot)

    def test_explicit_trigger_and_visibility_override_in_tier1_and_tier2(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b_active", "tag": "button"},
                    {
                        "id": "panel",
                        "tag": "div",
                        "children": [
                            {
                                "id": "prev_vh",
                                "tag": "div",
                                "visibility": "hidden",
                                "children": [
                                    {"id": "prev_vis_btn", "tag": "button", "visibility": "visible"}
                                ],
                            },
                            {"id": "explicit_trig", "tag": "div", "tabindex": -1},
                            {
                                "id": "next_vh",
                                "tag": "div",
                                "visibility": "collapse",
                                "children": [
                                    {"id": "next_vis_btn", "tag": "button", "visibility": "visible"}
                                ],
                            },
                        ],
                    },
                    {"id": "m1", "tag": "div", "children": [{"id": "m1_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "b_active",
            "actions": [
                # Explicit trigger_id overrides active_element; negative tabindex trigger restores directly!
                {"type": "open_modal", "modal_id": "m1", "trigger_id": "explicit_trig"},
                {"type": "close_modal"},
                # Now disable explicit_trig -> Tier 1 finds next_vis_btn inside collapse sibling!
                {"type": "open_modal", "modal_id": "m1", "trigger_id": "explicit_trig"},
                {"type": "set_attr", "id": "explicit_trig", "attrs": {"disabled": True}},
                {"type": "close_modal"},
                # Now also disable next_vis_btn -> Tier 2 finds prev_vis_btn inside hidden sibling!
                {"type": "open_modal", "modal_id": "m1", "trigger_id": "explicit_trig"},
                {"type": "set_attr", "id": "next_vis_btn", "attrs": {"disabled": True}},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][1]["active_element"], "explicit_trig")
        self.assertEqual(out["trace"][1]["restoration"], "trigger")
        self.assertEqual(out["trace"][4]["active_element"], "next_vis_btn")
        self.assertEqual(out["trace"][4]["restoration"], "following_sibling")
        self.assertEqual(out["trace"][7]["active_element"], "prev_vis_btn")
        self.assertEqual(out["trace"][7]["restoration"], "preceding_sibling")

    def test_negative_container_stepping_and_disabled_container_trigger(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "before", "tag": "button"},
                    {
                        "id": "card",
                        "tag": "div",
                        "tabindex": -1,
                        "children": [{"id": "inside_card", "tag": "button"}],
                    },
                    {"id": "after", "tag": "button"},
                    {"id": "m1", "tag": "div", "children": [{"id": "m1_ok", "tag": "button"}]},
                ],
            },
            "actions": [
                {"type": "focus", "id": "card"},
                {"type": "tab"},
                {"type": "focus", "id": "card"},
                {"type": "shift_tab"},
                # Open modal with container 'card' as trigger, then disable 'card':
                # Tier 1 must scan card's following sibling ('after'), NOT card's descendant ('inside_card')!
                {"type": "open_modal", "modal_id": "m1", "trigger_id": "card"},
                {"type": "set_attr", "id": "card", "attrs": {"disabled": True}},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][1]["active_element"], "inside_card")
        self.assertEqual(out["trace"][3]["active_element"], "before")
        self.assertEqual(out["trace"][6]["active_element"], "after")
        self.assertEqual(out["trace"][6]["restoration"], "following_sibling")

    def test_ancestor_visibility_hidden_does_not_invalidate_visible_override_active(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "box",
                        "tag": "div",
                        "children": [
                            {"id": "b_vis", "tag": "button", "visibility": "visible"},
                            {"id": "b_other", "tag": "button"},
                        ],
                    }
                ],
            },
            "initial_focus": "b_vis",
            "actions": [
                {"type": "set_attr", "id": "box", "attrs": {"visibility": "hidden"}},
                {"type": "set_attr", "id": "box", "attrs": {"style": {"display": "none"}}},
                {"type": "set_attr", "id": "box", "attrs": {"style": {"display": "block"}, "visibility": None}},
            ],
        }
        out = engine.run(wl)
        # Step 0: b_vis stays focusable via explicit visibility:visible -> no restoration
        self.assertEqual(out["trace"][0]["active_element"], "b_vis")
        self.assertIsNone(out["trace"][0]["restoration"])
        self.assertEqual(out["trace"][0]["candidate_sequence"], ["b_vis"])
        # Step 1: display:none on ancestor overrides visibility:visible -> invalidated, none left
        self.assertIsNone(out["trace"][1]["active_element"])
        self.assertEqual(out["trace"][1]["restoration"], "none")
        self.assertEqual(out["trace"][1]["candidate_sequence"], [])
        # Step 2: restored display:block and cleared visibility -> both back in candidate_sequence
        self.assertEqual(out["trace"][2]["candidate_sequence"], ["b_vis", "b_other"])

    def test_hidden_outer_modal_return_and_trace_schema_invariants(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "m1_btn", "tag": "button"}]},
                    {"id": "m2", "tag": "div", "children": [{"id": "m2_btn", "tag": "button"}]},
                ],
            },
            "initial_focus": "b1",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": True}},
                {"type": "close_modal"},
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": False}},
                {"type": "tab"},
                {"type": "get_focus_order"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(
            set(out.keys()),
            {"status", "active_element", "modal_stack", "active_scope", "focus_order", "trace"},
        )
        self.assertEqual(out["status"], "ok")
        self.assertIsNone(out["trace"][3]["active_element"])
        self.assertEqual(out["trace"][3]["restoration"], "none")
        self.assertEqual(out["trace"][5]["active_element"], "m1_btn")
        self.assertEqual(out["trace"][6]["focus_order"], ["m1_btn"])

        expected_trace_keys = {
            "step",
            "type",
            "ok",
            "active_element",
            "modal_stack",
            "active_scope",
            "candidate_sequence",
            "focus_order",
            "restoration",
        }
        valid_restorations = {
            None,
            "trigger",
            "following_sibling",
            "preceding_sibling",
            "focusable_ancestor",
            "scope_first_sequential",
            "scope_root",
            "none",
        }
        for idx, entry in enumerate(out["trace"]):
            self.assertEqual(set(entry.keys()), expected_trace_keys)
            self.assertEqual(entry["step"], idx)
            self.assertIn(entry["restoration"], valid_restorations)
            if entry["type"] == "get_focus_order":
                self.assertEqual(entry["focus_order"], entry["candidate_sequence"])
            else:
                self.assertIsNone(entry["focus_order"])


if __name__ == "__main__":
    unittest.main()
