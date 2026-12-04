"""The table and chart must use the same seven repositories and clone metric."""
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import render_analytics as renderer
from test_analytics import NOW
import datetime as dt


class CloneChartTests(unittest.TestCase):
    def test_visible_range_is_seven_complete_dates_without_limiting_totals(self):
        daily={(NOW.date()-dt.timedelta(days=i)).isoformat():{'clones':i,'clones_observed_at':NOW.isoformat()} for i in range(9)}
        history={'repositories':{'One':{'daily':daily}}}
        self.assertEqual(renderer.repository_series(history,NOW)['One'],[7,6,5,4,3,2,1])
        self.assertEqual(renderer.get_metric(history['repositories']['One'],'clones'),sum(range(9)))
        chart=renderer.render_chart(history,NOW)
        self.assertIn('27 Nov – 03 Dec 2026',chart)
        self.assertNotIn('2026-12-04:',chart)
        self.assertNotIn('2026-11-26:',chart)

    def test_legend_latest_day_values_distinguish_zero_and_missing(self):
        history={'repositories':{
            'Zero':{'daily':{'2026-12-03':{'clones':0,'clones_observed_at':NOW.isoformat()}}},
            'Gap':{'daily':{'2026-12-02':{'clones':39,'clones_observed_at':NOW.isoformat()}}}}}
        ns={'s':'http://www.w3.org/2000/svg'}
        root=ET.fromstring(renderer.render_chart(history,NOW))
        legends={g.find('s:title',ns).text:g for g in root.findall('.//s:g',ns) if g.find('s:title',ns) is not None}
        for name,value in [('Zero','0'),('Gap','—')]:
            self.assertEqual(legends[name].find('s:text[@text-anchor="end"]',ns).text,value)
        self.assertIn('Latest day · Dec 03',' '.join(root.itertext()))

    def test_daily_title_visible_samples_and_larger_plot_area(self):
        history={'repositories':{'One':{'daily':{'2026-12-03':{'clones':1,'clones_observed_at':NOW.isoformat()}}}}}
        root=ET.fromstring(renderer.render_chart(history,NOW))
        ns={'s':'http://www.w3.org/2000/svg'}
        self.assertIn('Daily clones',' '.join(root.itertext()))
        ys=[float(m[1]) for p in root.findall('.//s:path',ns) if (m:=re.match(r'M[\d.]+ ([\d.]+)H',p.get('d','')))]
        self.assertGreater((max(ys)-min(ys))/float(root.get('height')),.58)
        samples=[c for c in root.findall('.//s:circle',ns) if c.find('s:title',ns) is not None]
        self.assertTrue(samples)
        self.assertTrue(all(float(c.get('r'))>=2.5 for c in samples))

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
