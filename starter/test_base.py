#!/usr/bin/env python3
"""Baseline smoke tests (8 cases) that both starter and reference solutions must pass."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

import engine


class TestBaselineFocusSmoke(unittest.TestCase):
    def test_01_cli_sample_invocation(self) -> None:
        sample = Path(__file__).resolve().parent / "sample.json"
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parent / "engine.py"), str(sample)],
            capture_output=True,
            text=True,
            check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["trace"][0]["focus_order"], ["nav_home", "search_box", "submit_btn"])
        self.assertEqual(out["active_element"], "submit_btn")

    def test_02_flat_dom_tab_order_and_wrap(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "inp", "tag": "input"},
                    {"id": "b2", "tag": "button"},
                ],
            },
            "actions": [{"type": "tab"}, {"type": "tab"}, {"type": "tab"}, {"type": "tab"}],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["b1", "inp", "b2", "b1"])

    def test_03_shift_tab_reverse_and_wrap(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "sel", "tag": "select"},
                    {"id": "ta", "tag": "textarea"},
                ],
            },
            "actions": [
                {"type": "shift_tab"},
                {"type": "shift_tab"},
                {"type": "shift_tab"},
                {"type": "shift_tab"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["ta", "sel", "b1", "ta"])

    def test_04_programmatic_focus_and_blur(self) -> None:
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
            "actions": [
                {"type": "focus", "id": "b2"},
                {"type": "tab"},
                {"type": "blur"},
                {"type": "tab"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["active_element"] for t in out["trace"]], ["b2", "b3", None, "b1"])

    def test_05_focus_rejects_non_focusable_and_missing(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "box", "tag": "div"},
                    {"id": "b1", "tag": "button"},
                ],
            },
            "initial_focus": "b1",
            "actions": [
                {"type": "focus", "id": "box"},
                {"type": "focus", "id": "does_not_exist"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual([t["ok"] for t in out["trace"]], [False, False])
        self.assertEqual(out["active_element"], "b1")

    def test_06_link_requires_non_empty_href(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "a_no_href", "tag": "a"},
                    {"id": "a_empty", "tag": "a", "href": ""},
                    {"id": "a_valid", "tag": "a", "href": "/docs"},
                    {"id": "b1", "tag": "button"},
                ],
            },
            "actions": [{"type": "get_focus_order"}],
        }
        out = engine.run(wl)
        self.assertEqual(out["focus_order"], ["a_valid", "b1"])

    def test_07_insert_node_updates_focus_order(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "b1", "tag": "button"},
                    {"id": "b3", "tag": "button"},
                ],
            },
            "actions": [
                {"type": "insert_node", "parent_id": "doc", "node": {"id": "b2", "tag": "button"}, "index": 1},
                {"type": "get_focus_order"},
                {"type": "tab"},
                {"type": "tab"},
            ],
        }
        out = engine.run(wl)
        self.assertEqual(out["trace"][1]["focus_order"], ["b1", "b2", "b3"])
        self.assertEqual(out["active_element"], "b2")

    def test_08_empty_dom_no_focusables(self) -> None:
        wl = {
            "dom": {
                "id": "doc",
                "tag": "body",
                "children": [
                    {"id": "hdr", "tag": "div"},
                    {"id": "p1", "tag": "p"},
                ],
            },
            "actions": [{"type": "get_focus_order"}, {"type": "tab"}, {"type": "shift_tab"}],
        }
        out = engine.run(wl)
        self.assertEqual(out["focus_order"], [])
        self.assertIsNone(out["active_element"])


if __name__ == "__main__":
    unittest.main()
