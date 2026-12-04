"""Rendering behavior of honest smooth curves and compact metric cards."""
import importlib
import math
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import render_analytics as renderer
from test_analytics import NOW


class CurveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try: cls.curve=importlib.import_module("smooth_curve")
        except ModuleNotFoundError: cls.curve=None

    def setUp(self):self.assertIsNotNone(self.curve,"PCHIP renderer not implemented")

    def test_peak_slopes_preserve_extremum_and_endpoints(self):
        self.assertEqual(self.curve.pchip_slopes([(0,0),(1,100),(2,0)]),[200.0,0.0,-200.0])
        path=self.curve.pchip_path([(0,0),(1,100),(2,0)])
        self.assertTrue(path.startswith("M0.000,0.000"))
        self.assertEqual(path.count("C"),2)

    def test_flat_regions_remain_flat_and_do_not_dip_below_zero(self):
        points=[(0,0),(1,0),(2,100),(3,0),(4,0)]
        slopes=self.curve.pchip_slopes(points)
        self.assertEqual(slopes,[0.0,0.0,0.0,0.0,0.0])
        self.assert_curve_bounds(points,slopes)

    def test_irregular_spacing_and_turning_points_stay_within_neighbor_bounds(self):
        points=[(0,2),(.25,3),(2,9),(3,4),(8,4),(9,6)]
        self.assert_curve_bounds(points,self.curve.pchip_slopes(points))

    def assert_curve_bounds(self,points,slopes):
        for i,((x0,y0),(x1,y1)) in enumerate(zip(points,points[1:])):
            h=x1-x0
            for n in range(101):
                t=n/100
                value=(2*t**3-3*t**2+1)*y0+(t**3-2*t**2+t)*h*slopes[i]+(-2*t**3+3*t**2)*y1+(t**3-t**2)*h*slopes[i+1]
                self.assertGreaterEqual(value,min(y0,y1)-1e-9)
                self.assertLessEqual(value,max(y0,y1)+1e-9)

    def test_two_points_are_exactly_linear_and_singleton_is_a_point(self):
        self.assertEqual(self.curve.pchip_slopes([(0,2),(2,8)]),[3.0,3.0])
        self.assertEqual(self.curve.pchip_path([(3,7)]),"M3.000,7.000")
        self.assertEqual(self.curve.pchip_path([]),"")

    def test_duplicate_or_nonfinite_coordinates_are_rejected(self):
        for points in [[(0,1),(0,2)],[(1,1),(0,2)],[(0,math.nan)],[(math.inf,1)]]:
            with self.assertRaises(ValueError):self.curve.pchip_path(points)


class CardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try: cls.cards=importlib.import_module("render_metric_cards");cls.style=importlib.import_module("analytics_style")
        except ModuleNotFoundError:cls.cards=cls.style=None

    def setUp(self):self.assertIsNotNone(self.cards,"Metric cards not implemented")

    def test_card_zero_is_distinct_from_missing_and_stale_is_visible(self):
        data={"clones":0,"cloners":0,"views":None,"visitors":None,"stars":1,"forks":0,"downloads":None,"status":"stale"}
        for mobile in [False,True]:
            root=ET.fromstring(self.cards.render_metric_card(data,0,max_clones=10,mobile=mobile))
            texts=[t.text for t in root.findall('.//{http://www.w3.org/2000/svg}text')]
            self.assertIn("0",texts)
            self.assertIn("—",texts)
            self.assertIn("stale",texts)

    def test_palette_is_fixed_distinct_and_contrasts_with_each_background(self):
        def luminance(value):
            rgb=[int(value[i:i+2],16)/255 for i in (1,3,5)]
            lin=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
            return sum(c*w for c,w in zip(lin,[.2126,.7152,.0722]))
        for dark in [False,True]:
            colors=self.style.colors(dark)
            self.assertEqual(len(set(colors)),7)
            bg=luminance("#0d1117" if dark else "#ffffff")
            for color in colors:
                fg=luminance(color)
                self.assertGreaterEqual((max(bg,fg)+.05)/(min(bg,fg)+.05),3.0)

    def test_card_bar_length_represents_clone_ratio_without_false_minimum(self):
        data={"clones":25,"cloners":2,"views":4,"visitors":1,"stars":0,"forks":0,"downloads":0,"status":None}
        root=ET.fromstring(self.cards.render_metric_card(data,0,max_clones=100))
        track=root.find('.//*[@id="clone-track"]');bar=root.find('.//*[@id="clone-bar"]')
        self.assertAlmostEqual(float(bar.get("width"))/float(track.get("width")),.25)
        data['clones']=0
        root=ET.fromstring(self.cards.render_metric_card(data,0,max_clones=100))
        self.assertEqual(float(root.find('.//*[@id="clone-bar"]').get('width')),0)

    def test_card_and_chart_use_same_color_and_chart_curves_are_solid(self):
        history={"repositories":{"One":{"windows":{"clones":{"count":2}},"daily":{
            "2026-12-01":{"clones":0,"clones_observed_at":"2026-12-04T10:00:00Z"},
            "2026-12-02":{"clones":10,"clones_observed_at":"2026-12-04T10:00:00Z"},
            "2026-12-03":{"clones":2,"clones_observed_at":"2026-12-04T10:00:00Z"}}}}}
        for dark in [False,True]:
            chart=ET.fromstring(renderer.render_chart(history,NOW,dark=dark))
            group=chart.find('.//{http://www.w3.org/2000/svg}g[@aria-label="One"]')
            line=group.find('{http://www.w3.org/2000/svg}path')
            self.assertEqual(line.get('stroke'),self.style.colors(dark)[0])
            self.assertIsNone(line.get('stroke-dasharray'))
            self.assertIn('C',line.get('d'))

    def test_all_rank_assets_are_refreshed_when_the_display_cohort_shrinks(self):
        history={"repositories": {f"Repo{i}":{"windows":{"clones":{"count":i+1}}} for i in range(7)}}
        first=renderer.render_card_assets(history,NOW)
        self.assertEqual(len(first),28)
        second=renderer.render_card_assets({"repositories":{"OnlyOne":{}}},NOW)
        self.assertEqual(set(first),set(second))
        text=' '.join(ET.fromstring(second['assets/analytics/card-7-light.svg']).itertext())
        self.assertIn('unavailable',text)
        self.assertNotIn('Clones 7 /',text)
