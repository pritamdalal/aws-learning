"""Offline regression checks for the dashboard merge."""
import unittest
from copy import deepcopy

import dashboard


class DashboardTests(unittest.TestCase):
    def test_empty_and_repeat(self):
        body = {"widgets": []}
        self.assertTrue(dashboard.extend(body))
        self.assertEqual(len(body["widgets"]), 7)
        saved = deepcopy(body)
        self.assertFalse(dashboard.extend(body))
        self.assertEqual(body, saved)

    def test_add_silver_rows_to_existing_six(self):
        body = {"widgets": []}
        dashboard.extend(body)
        body["widgets"].pop()
        original = deepcopy(body["widgets"])
        self.assertEqual(len(original), 6)
        self.assertTrue(dashboard.extend(body))
        self.assertEqual(body["widgets"][:-1], original)
        widget = body["widgets"][-1]
        self.assertEqual((widget["x"], widget["y"], widget["width"]), (0, 24, 24))
        props = widget["properties"]
        self.assertEqual(props["metrics"], [["FredDataLake", "SilverRows"]])
        self.assertEqual((props["stat"], props["period"]), ("Maximum", 60))
        self.assertFalse(dashboard.extend(body))

    def test_console_layout(self):
        graph = dashboard.graph("Invocations", "Sum", "My label")
        graph.update(x=0, y=3, width=24, height=7)
        rows = graph["properties"]["metrics"]
        for row in rows[1:]:
            row[:3] = [".", ".", "."]
            row.append({"visible": True})
        banner = {"type": "text", "properties": {"markdown": "Notes"},
                  "x": 0, "y": 0, "width": 24, "height": 3}
        body = {"widgets": [banner, graph], "start": "-P3D"}
        original = deepcopy(body)
        dashboard.extend(body)
        self.assertEqual(body["widgets"][:2], original["widgets"])
        self.assertEqual(body["start"], "-P3D")
        self.assertEqual(len(body["widgets"]), 8)
        self.assertTrue(all(w["y"] >= 10 for w in body["widgets"][2:]))
        self.assertFalse(dashboard.extend(body))

    def test_update_query_only(self):
        body = {"widgets": []}
        dashboard.extend(body)
        expected = deepcopy(body)
        props = body["widgets"][4]["properties"]
        props["query"] = (
            "SOURCE '/aws/lambda/fred-transform-layer-test'\n"
            '| filter event = "transformation_completed" and is_sample = false\n'
            '| fields @timestamp, latest_observation, rows_in, rows_out, blank_yields, '
            'bytes_out, duration_ms\n| sort @timestamp desc\n| limit 10'
        )
        self.assertTrue(dashboard.extend(body))
        self.assertEqual(body, expected)
        self.assertFalse(dashboard.extend(body))
        props["query"] = "custom"
        self.assertFalse(dashboard.extend(body))
        self.assertEqual(props["query"], "custom")

    def test_partial_dashboard(self):
        graph = dashboard.graph("Errors", "Sum", "Existing errors")
        body = {"widgets": [graph]}
        dashboard.extend(body)
        self.assertEqual(len(body["widgets"]), 7)
        self.assertIs(body["widgets"][0], graph)
        self.assertFalse(dashboard.extend(body))


if __name__ == "__main__":
    unittest.main()
