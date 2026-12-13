from __future__ import annotations

import asyncio
import unittest
from datetime import datetime

from phoon import Axis, Coord, Phoon, Temporal


class AxisTests(unittest.TestCase):
    def test_resolve_names_and_negative_indices(self):
        axis = Axis("era", ["past", "present", "future"])

        self.assertEqual(axis.resolve("past"), 0)
        self.assertEqual(axis.resolve("future"), 2)
        self.assertEqual(axis.resolve(-1), 2)
        self.assertEqual(axis.resolve(-3), 0)

    def test_duplicate_and_empty_values(self):
        with self.assertRaises(ValueError):
            Axis("bad", ["a", "a"])

        with self.assertRaises(ValueError):
            Axis("empty", [])

    def test_out_of_range_and_unknown_name(self):
        axis = Axis("era", ["past", "present"])

        with self.assertRaises(IndexError):
            axis.resolve(2)
        with self.assertRaises(IndexError):
            axis.resolve(-3)
        with self.assertRaises(KeyError):
            axis.resolve("unknown")


class CoordTests(unittest.TestCase):
    def test_as_dict_and_str(self):
        when = datetime(2026, 1, 2, 3, 4, 5)
        coord = Coord("past", "late", "event", "B", when)

        self.assertEqual(
            coord.as_dict(),
            {
                "era": "past",
                "moment": "late",
                "category": "event",
                "entity": "B",
                "when": "2026-01-02T03:04:05",
            },
        )
        self.assertIn("past.late.event.B", str(coord))
        self.assertIn("2026-01-02 03:04:05", str(coord))


class TemporalTests(unittest.TestCase):
    def test_call_returns_coord_payload_and_count(self):
        coord = Coord("past", "late", "event", "B", datetime(2026, 1, 1))
        cell = Temporal(coord, payload={"value": 42})

        first = cell()
        second = cell()

        self.assertEqual(first["coord"]["entity"], "B")
        self.assertEqual(first["payload"], {"value": 42})
        self.assertEqual(first["calls"], 1)
        self.assertEqual(second["calls"], 2)

    def test_handlers_can_merge_result(self):
        coord = Coord("future", "early", "data", "A", datetime(2026, 1, 1))
        cell = Temporal(coord)

        @cell.on
        def add_extra(target, *args, **kwargs):
            self.assertIs(target, cell)
            return {"extra": "ok", "args": args}

        result = cell("x", option=True)
        self.assertEqual(result["extra"], "ok")
        self.assertEqual(result["args"], ("x",))

    def test_invalid_handler_return(self):
        cell = Temporal(
            Coord("past", "early", "data", "A", datetime(2026, 1, 1))
        )
        cell.on(lambda *_: "not-a-dict")

        with self.assertRaises(TypeError):
            cell()


class PhoonTests(unittest.TestCase):
    def setUp(self):
        self.phoon = Phoon(now=datetime(2026, 1, 1, 12, 0, 0))

    def test_default_shape_and_cell_count(self):
        self.assertEqual(len(self.phoon), 3 * 3 * 2 * 2)
        self.assertEqual(len(list(self.phoon.cells())), 36)

    def test_nested_tuple_and_negative_index_access(self):
        by_name = self.phoon["past"]["late"]["event"]["B"]
        by_tuple = self.phoon[("past", "late", "event", "B")]
        by_negative = self.phoon[-3][-1][-1][-1]
        by_at = self.phoon.at("past", "late", "event", "B")

        self.assertIs(by_name, by_tuple)
        self.assertIs(by_name, by_negative)
        self.assertIs(by_name, by_at)
        self.assertEqual(by_name.coord.era, "past")
        self.assertEqual(by_name.coord.entity, "B")

    def test_call_all_returns_all_cells(self):
        results = self.phoon.call_all()

        self.assertEqual(len(results), 36)
        self.assertEqual(results[0]["calls"], 1)
        self.assertTrue(all("coord" in item for item in results))

    def test_call_all_async(self):
        results = asyncio.run(self.phoon.call_all_async())
        self.assertEqual(len(results), 36)

    def test_timeline_sorts_by_when(self):
        timeline = self.phoon.timeline()
        whens = [item["coord"]["when"] for item in timeline]
        self.assertEqual(whens, sorted(whens))

    def test_snapshot_does_not_increment_calls(self):
        before = self.phoon.at("present", "mid", "data", "A").calls
        snapshot = self.phoon.snapshot()

        self.assertEqual(len(snapshot), 36)
        self.assertEqual(
            self.phoon.at("present", "mid", "data", "A").calls, before
        )

    def test_register_decorator(self):
        @self.phoon.register("future", "early", "event", "A")
        def handler(cell):
            return {"registered": True}

        result = self.phoon.at("future", "early", "event", "A")()
        self.assertTrue(result["registered"])

    def test_custom_axes_and_when_function(self):
        phoon = Phoon(
            eras=["yesterday", "today", "tomorrow"],
            moments=["am", "pm"],
            categories=["metric"],
            entities=["x"],
            now=datetime(2026, 1, 1),
            when=lambda era, moment, category, entity, now: now,
            payload_fn=lambda coord: coord.era,
        )

        cell = phoon.at("today", "pm", "metric", "x")
        result = cell()

        self.assertEqual(result["coord"]["when"], "2026-01-01T00:00:00")
        self.assertEqual(result["payload"], "today")


if __name__ == "__main__":
    unittest.main()
