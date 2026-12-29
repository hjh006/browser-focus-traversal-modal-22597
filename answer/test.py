#!/usr/bin/env python3
"""22 self-verification tests for Order #22597 / Bid #86437 keyboard focus & modal engine."""
from __future__ import annotations

import copy
import unittest

import engine


class TestFocusTraversalModalReference(unittest.TestCase):
    def test_01_positive_tabindex_before_zero_with_dom_ties(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "z1", "tag": "button"},
                    {"id": "p2_a", "tag": "button", "tabindex": 2},
                    {"id": "p1_a", "tag": "input", "tabindex": 1},
                    {"id": "p2_b", "tag": "div", "tabindex": 2},
                    {"id": "z2", "tag": "a", "href": "/x"},
                    {"id": "p1_b", "tag": "span", "tabindex": 1},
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
                {"type": "tab"},
                {"type": "shift_tab"},
            ],
        }
        out = engine.run(wl)
        expected_order = ["p1_a", "p1_b", "p2_a", "p2_b", "z1", "z2"]
        self.assertEqual(out["trace"][0]["focus_order"], expected_order)
        self.assertEqual(
            [t["active_element"] for t in out["trace"][1:]],
            ["p1_a", "p1_b", "p2_a", "p2_b", "z1", "z2", "p1_a", "z2"],
        )

    def test_02_tabindex_neg1_programmatic_only_and_tab_exit(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "heading", "tag": "h2", "tabindex": -1},
                    {"id": "b2", "tag": "button"},
                    {"id": "skip_btn", "tag": "button", "tabindex": -1},
                    {"id": "b3", "tag": "button"},
                ],
            },
            "actions": [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "heading"},
                {"type": "tab"},
                {"type": "focus", "id": "heading"},
                {"type": "shift_tab"},
                {"type": "focus", "id": "skip_btn"},
                {"type": "tab"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][0]["focus_order"], ["b1", "b2", "b3"])
        self.assertEqual([t["active_element"] for t in out["trace"][1:]], ["heading", "b2", "heading", "b1", "skip_btn", "b3"])

    def test_03_tabindex_neg1_exit_with_positive_tabindex(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "h_first", "tag": "div", "tabindex": -1},
                    {"id": "z1", "tag": "button"},
                    {"id": "p1", "tag": "button", "tabindex": 1},
                    {"id": "h_last", "tag": "div", "tabindex": -1},
                ],
            },
            "actions": [
                {"type": "focus", "id": "h_first"},
                {"type": "shift_tab"},
                {"type": "focus", "id": "h_last"},
                {"type": "tab"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["h_first", "p1", "h_last", "p1"])

    def test_04_disabled_hidden_display_none_inert_filtering(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "ok1", "tag": "button"},
                    {"id": "dis", "tag": "button", "disabled": True, "tabindex": 1},
                    {"id": "hid_box", "tag": "div", "hidden": True, "children": [{"id": "hid_btn", "tag": "button"}]},
                    {"id": "none_box", "tag": "div", "display": "none", "children": [{"id": "none_btn", "tag": "button"}]},
                    {"id": "inert_box", "tag": "div", "inert": True, "children": [{"id": "inert_btn", "tag": "button"}]},
                    {"id": "ok2", "tag": "input"},
                ],
            },
            "actions": [
                {"type": "get_focus_order"},
                {"type": "focus", "id": "dis"},
                {"type": "focus", "id": "hid_btn"},
                {"type": "focus", "id": "none_btn"},
                {"type": "focus", "id": "inert_btn"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["focus_order"], ["ok1", "ok2"])
        self.assertEqual([t["ok"] for t in out["trace"][1:]], [False, False, False, False])
        self.assertIsNone(out["active_element"])

    def test_05_visibility_hidden_with_visible_descendant_override(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "v_hid",
                        "tag": "div",
                        "visibility": "hidden",
                        "children": [
                            {"id": "inh_hid", "tag": "button"},
                            {
                                "id": "v_vis",
                                "tag": "div",
                                "visibility": "visible",
                                "children": [
                                    {"id": "vis_btn", "tag": "button"},
                                    {"id": "re_hid", "tag": "button", "visibility": "hidden"},
                                    {"id": "vis_dis", "tag": "button", "disabled": True},
                                ],
                            },
                        ],
                    },
                    {
                        "id": "inert_anc",
                        "tag": "div",
                        "inert": True,
                        "children": [{"id": "vis_under_inert", "tag": "button", "visibility": "visible"}],
                    },
                    {
                        "id": "disp_anc",
                        "tag": "div",
                        "display": "none",
                        "children": [{"id": "vis_under_none", "tag": "button", "visibility": "visible"}],
                    },
                ],
            },
            "actions": [{"type": "get_focus_order"}, {"type": "focus", "id": "vis_btn"}],
        }
        out = engine.run(wl)
        self.assertEqual(out["focus_order"], ["vis_btn"])
        self.assertEqual(out["active_element"], "vis_btn")

    def test_06_single_modal_trap_wrap_and_restore(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "bg1", "tag": "button"},
                    {"id": "open_m1", "tag": "button"},
                    {
                        "id": "m1",
                        "tag": "div",
                        "tabindex": -1,
                        "children": [
                            {"id": "m1_a", "tag": "input"},
                            {"id": "m1_b", "tag": "button"},
                        ],
                    },
                ],
            },
            "initial_focus": "open_m1",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "focus", "id": "bg1"},
                {"type": "tab"},
                {"type": "tab"},
                {"type": "shift_tab"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][0]["active_element"], "m1_a")
        self.assertFalse(out["trace"][1]["ok"])
        self.assertEqual(out["trace"][2]["active_element"], "m1_b")
        self.assertEqual(out["trace"][3]["active_element"], "m1_a")
        self.assertEqual(out["trace"][4]["active_element"], "m1_b")
        self.assertEqual(out["trace"][5]["active_element"], "open_m1")
        self.assertEqual(out["trace"][5]["restoration"], "trigger")

    def test_07_modal_autofocus_skips_disabled_and_supports_neg1(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "trig", "tag": "button"},
                    {
                        "id": "m1",
                        "tag": "div",
                        "tabindex": -1,
                        "children": [
                            {"id": "b1", "tag": "button"},
                            {"id": "af_dis", "tag": "input", "autofocus": True, "disabled": True},
                            {"id": "af_h", "tag": "h2", "tabindex": -1, "autofocus": True},
                            {"id": "b2", "tag": "button"},
                        ],
                    },
                ],
            },
            "initial_focus": "trig",
            "actions": [{"type": "open_modal", "modal_id": "m1"}, {"type": "tab"}],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][0]["active_element"], "af_h")
        self.assertEqual(out["trace"][1]["active_element"], "b2")

    def test_08_empty_modal_falls_back_to_tabindex_neg1_root(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "trig", "tag": "button"},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "txt", "tag": "p"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "tab"},
                {"type": "shift_tab"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["m1", "m1", "m1", "trig"])

    def test_09_empty_modal_unfocusable_root_stays_none_and_trapped(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "trig", "tag": "button"},
                    {"id": "m1", "tag": "div", "children": [{"id": "txt", "tag": "p"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "tab"},
                {"type": "focus", "id": "trig"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], [None, None, None, "trig"])
        self.assertFalse(out["trace"][2]["ok"])

    def test_10_nested_three_level_modals_lifo(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "open1", "tag": "button"},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "open2", "tag": "button"}]},
                    {"id": "m2", "tag": "div", "tabindex": -1, "children": [{"id": "open3", "tag": "button"}]},
                    {"id": "m3", "tag": "div", "tabindex": -1, "children": [{"id": "m3_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "open1",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "open_modal", "modal_id": "m3"},
                {"type": "close_modal"},
                {"type": "close_modal"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["open2", "open3", "m3_ok", "open3", "open2", "open1"])
        self.assertEqual(out["modal_stack"], [])

    def test_11_force_close_outer_modal_unwinds_children(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "open1", "tag": "button"},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "open2", "tag": "button"}]},
                    {"id": "m2", "tag": "div", "tabindex": -1, "children": [{"id": "open3", "tag": "button"}]},
                    {"id": "m3", "tag": "div", "tabindex": -1, "children": [{"id": "m3_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "open1",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "open_modal", "modal_id": "m3"},
                {"type": "close_modal", "modal_id": "m1"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["modal_stack"], [])
        self.assertEqual(out["active_element"], "open1")
        self.assertEqual(out["trace"][3]["restoration"], "trigger")

    def test_12_fallback_tier1_following_sibling_on_trigger_removal(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "bar",
                        "tag": "div",
                        "children": [
                            {"id": "prev", "tag": "button"},
                            {"id": "trig", "tag": "button"},
                            {"id": "status", "tag": "div", "tabindex": -1},
                            {"id": "next", "tag": "button"},
                        ],
                    },
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "ok", "tag": "button"}]},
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
        self.assertEqual(out["active_element"], "next")
        self.assertEqual(out["trace"][2]["restoration"], "following_sibling")

    def test_13_fallback_tier2_preceding_sibling(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "bar",
                        "tag": "div",
                        "children": [
                            {"id": "prev1", "tag": "button"},
                            {"id": "prev2", "tag": "button"},
                            {"id": "trig", "tag": "button"},
                            {"id": "next_dis", "tag": "button", "disabled": True},
                        ],
                    },
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "ok", "tag": "button"}]},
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
        self.assertEqual(out["active_element"], "prev2")
        self.assertEqual(out["trace"][2]["restoration"], "preceding_sibling")

    def test_14_fallback_tier3_focusable_ancestor_tabindex_neg1(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "nav", "tag": "button"},
                    {
                        "id": "panel",
                        "tag": "section",
                        "tabindex": -1,
                        "children": [{"id": "trig", "tag": "button"}],
                    },
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "ok", "tag": "button"}]},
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
        self.assertEqual(out["active_element"], "panel")
        self.assertEqual(out["trace"][2]["restoration"], "focusable_ancestor")

    def test_15_fallback_tier4_scope_first_sequential_honors_positive_tabindex(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b_zero", "tag": "button"},
                    {"id": "b_pos", "tag": "button", "tabindex": 1},
                    {"id": "wrap", "tag": "div", "children": [{"id": "trig", "tag": "button"}]},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "ok", "tag": "button"}]},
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
        self.assertEqual(out["active_element"], "b_pos")
        self.assertEqual(out["trace"][2]["restoration"], "scope_first_sequential")

    def test_16_fallback_tier5_scope_root_neg1_and_none(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "tabindex": -1,
                "children": [
                    {"id": "trig", "tag": "button"},
                    {"id": "m1", "tag": "div", "hidden": True, "tabindex": -1, "children": [{"id": "ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": False}},
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "trig"},
                {"type": "set_attr", "id": "m1", "attrs": {"hidden": True}},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["active_element"], "doc")
        self.assertEqual(out["trace"][4]["restoration"], "scope_root")

    def test_17_live_remove_currently_focused_node(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "b2", "tag": "button"},
                    {"id": "b3", "tag": "button"},
                ],
            },
            "initial_focus": "b2",
            "actions": [
                {"type": "remove_node", "id": "b2"},
                {"type": "remove_node", "id": "b3"},
                {"type": "remove_node", "id": "b1"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["b3", "b1", None])
        self.assertEqual([t["restoration"] for t in out["trace"]], ["following_sibling", "preceding_sibling", "none"])

    def test_18_live_set_attr_disables_or_hides_active_node(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "b2", "tag": "button"},
                    {"id": "b3", "tag": "button"},
                ],
            },
            "initial_focus": "b1",
            "actions": [
                {"type": "set_attr", "id": "b1", "attrs": {"disabled": True}},
                {"type": "set_attr", "id": "b2", "attrs": {"hidden": True}},
                {"type": "set_attr", "id": "b3", "attrs": {"inert": True}},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["b2", "b3", None])

    def test_19_removing_outer_modal_node_unwinds_stack_and_restores(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "open1", "tag": "button"},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "open2", "tag": "button"}]},
                    {"id": "m2", "tag": "div", "tabindex": -1, "children": [{"id": "m2_btn", "tag": "button"}]},
                ],
            },
            "initial_focus": "open1",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "open_modal", "modal_id": "m2"},
                {"type": "remove_node", "id": "m1"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["modal_stack"], [])
        self.assertEqual(out["active_element"], "open1")
        self.assertEqual(out["trace"][2]["restoration"], "trigger")

    def test_20_sibling_wrappers_nearest_descendant_search(self) -> None:
        wl1 = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "w_prev", "tag": "div", "children": [{"id": "p_a", "tag": "button"}, {"id": "p_b", "tag": "button"}]},
                    {"id": "trig", "tag": "button"},
                    {"id": "w_next", "tag": "div", "children": [{"id": "n_a", "tag": "button"}, {"id": "n_b", "tag": "button"}]},
                ],
            },
            "initial_focus": "trig",
            "actions": [{"type": "remove_node", "id": "trig"}],
        }
        out1 = engine.run(wl1)
        self.assertEqual(out1["active_element"], "n_a")
        self.assertEqual(out1["trace"][0]["restoration"], "following_sibling")

        wl2 = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "w_prev", "tag": "div", "children": [{"id": "p_a", "tag": "button"}, {"id": "p_b", "tag": "button"}]},
                    {"id": "trig", "tag": "button"},
                ],
            },
            "initial_focus": "trig",
            "actions": [{"type": "remove_node", "id": "trig"}],
        }
        out2 = engine.run(wl2)
        self.assertEqual(out2["active_element"], "p_b")
        self.assertEqual(out2["trace"][0]["restoration"], "preceding_sibling")

    def test_21_trigger_disabled_and_sibling_mutated_before_close(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {
                        "id": "list",
                        "tag": "div",
                        "children": [
                            {"id": "i0", "tag": "button"},
                            {"id": "i1", "tag": "button"},
                            {"id": "i2", "tag": "button"},
                            {"id": "i3", "tag": "button"},
                        ],
                    },
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "m_ok", "tag": "button"}]},
                ],
            },
            "initial_focus": "i1",
            "actions": [
                {"type": "open_modal", "modal_id": "m1"},
                {"type": "remove_node", "id": "i1"},
                {"type": "remove_node", "id": "i0"},
                {"type": "remove_node", "id": "i2"},
                {"type": "close_modal"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["active_element"], "i3")
        self.assertEqual(out["trace"][4]["restoration"], "following_sibling")

    def test_22_determinism_on_deep_copy(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button", "tabindex": 2},
                    {"id": "b2", "tag": "button", "tabindex": 1},
                    {"id": "m1", "tag": "div", "tabindex": -1, "children": [{"id": "ok", "tag": "button"}]},
                ],
            },
            "actions": [{"type": "tab"}, {"type": "open_modal", "modal_id": "m1"}, {"type": "close_modal"}],
        }
        self.assertEqual(engine.run(copy.deepcopy(wl)), engine.run(copy.deepcopy(wl)))


if __name__ == "__main__":
    unittest.main()
