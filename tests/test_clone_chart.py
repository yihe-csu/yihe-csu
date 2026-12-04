"""The table and chart must use the same seven repositories and clone metric."""
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import render_analytics as renderer
from test_analytics import NOW


class CloneChartTests(unittest.TestCase):
    def test_table_and_chart_share_clone_top_seven_even_when_views_disagree(self):
        history = {"repositories": {f"Repo{i}": {
            "windows": {"clones": {"count": i}, "views": {"count": 100-i}},
            "daily": {"2026-12-03": {"clones": i+1, "views": 999, "clones_observed_at": "2026-12-04T10:00:00Z"}}}
            for i in range(8)}}
        expected = ["Repo7", "Repo6", "Repo5", "Repo4", "Repo3", "Repo2", "Repo1"]
        table = re.findall(r"^\| \[([^]]+)\]", renderer.render_block(history, NOW), re.M)
        self.assertEqual(table, expected)
        series = renderer.repository_series(history, NOW)
        self.assertEqual(list(series), expected)
        self.assertEqual(series["Repo7"][-1], 8)
        root = ET.fromstring(renderer.render_chart(history, NOW))
        groups = [g.get("aria-label") for g in root.findall("{http://www.w3.org/2000/svg}g") if g.get("aria-label")]
        self.assertEqual(groups, expected)
        titles = [t.text for t in root.findall(".//{http://www.w3.org/2000/svg}circle/{http://www.w3.org/2000/svg}title")]
        self.assertIn("2026-12-03: 8 clones", titles)
        self.assertNotIn("2026-12-03: 999 clones", titles)

    def test_clone_day_requires_its_own_later_observation(self):
        row = {"clones": 7, "clones_observed_at": "2026-12-03T10:00:00Z", "views_observed_at": "2026-12-04T10:00:00Z"}
        history = {"repositories": {"One": {"daily": {"2026-12-03": row}}}}
        self.assertIsNone(renderer.repository_series(history, NOW)["One"][-1])
        row["clones_observed_at"] = "2026-12-04T10:00:00Z"
        self.assertEqual(renderer.repository_series(history, NOW)["One"][-1], 7)

    def test_comparison_uses_current_top_seven_and_ignores_off_chart_spikes(self):
        import datetime as dt
        dates = [(NOW.date()-dt.timedelta(days=n)).isoformat() for n in range(1,29)]
        history = {"repositories": {}}
        for i in range(8):
            history["repositories"][f"Repo{i}"] = {"windows": {"clones": {"count": 100-i}},
                "daily": {date: {"clones": (999999 if i == 7 else (2 if j<14 else 1)),
                                  "clones_observed_at": "2026-12-04T10:00:00Z"} for j,date in enumerate(dates)}}
        self.assertEqual(renderer.clone_change(history, NOW), 100.0)

    def test_wide_legend_labels_are_clipped_inside_their_slots_with_full_titles(self):
        names = ["W"*21+str(i) for i in range(7)]
        history = {"repositories": {name: {"windows": {"clones": {"count": i}}} for i,name in enumerate(names)}}
        root = ET.fromstring(renderer.render_chart(history, NOW))
        ns = {"s": "http://www.w3.org/2000/svg"}
        legends = [g for g in root.findall(".//s:g", ns) if g.find("s:title", ns) is not None]
        self.assertEqual({g.find("s:title", ns).text for g in legends}, set(names))
        for index,g in enumerate(legends):
            text = g.find("s:text", ns)
            clip = text.get("clip-path", "")
            self.assertRegex(clip, r"^url\(#[^)]+\)$", "Wide labels need an actual SVG clipping boundary")
            ident = clip[5:-1]
            rectangle = root.find(f".//s:clipPath[@id='{ident}']/s:rect", ns)
            self.assertIsNotNone(rectangle)
            right = float(rectangle.get("x"))+float(rectangle.get("width"))
            if index % 4 != 3 and index+1 < len(legends):
                next_x = float(legends[index+1].find("s:text", ns).get("x"))-30
                self.assertLessEqual(right, next_x-8)
            else:
                self.assertLessEqual(right, 740)


if __name__ == "__main__":
    unittest.main()
