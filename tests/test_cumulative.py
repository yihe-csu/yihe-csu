"""Recorded totals must outlive API windows without counting a date twice."""
import copy
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import render_analytics as renderer
from update_analytics import merge_traffic
from test_analytics import NOW, traffic


class CumulativeTests(unittest.TestCase):
    def test_totals_and_ranking_use_all_saved_days_instead_of_window_snapshots(self):
        history={'repositories':{
            'Older':{'daily':{'2026-10-01':{'clones':100,'views':30},'2026-12-03':{'clones':7,'views':2}},'windows':{'clones':{'count':7}}},
            'Recent':{'daily':{'2026-12-03':{'clones':50}},'windows':{'clones':{'count':999}}}}}
        before=copy.deepcopy(history)
        self.assertEqual(renderer.get_metric(history['repositories']['Older'],'clones'),107)
        self.assertEqual(renderer.get_metric(history['repositories']['Older'],'views'),32)
        self.assertEqual([n for n,_ in renderer.selected_projects(history)],['Older','Recent'])
        self.assertEqual(history,before)

    def test_missing_dates_and_metrics_are_not_invented_as_zeros(self):
        self.assertIsNone(renderer.get_metric({'windows':{'clones':{'count':0}}},'clones'))
        self.assertIsNone(renderer.get_metric({'daily':{'2026-12-03':{'views':2}}},'clones'))
        self.assertEqual(renderer.get_metric({'daily':{'2026-12-03':{'clones':0}}},'clones'),0)

    def test_repeated_collection_and_revisions_replace_the_same_date(self):
        record={'daily':{'2026-10-01':{'clones':100}}}
        merge_traffic(record,'clones',traffic(12,5,'clones'),NOW)
        merge_traffic(record,'clones',traffic(12,5,'clones'),NOW)
        self.assertEqual(renderer.get_metric(record,'clones'),112)
        merge_traffic(record,'clones',traffic(9,4,'clones'),NOW)
        self.assertEqual(renderer.get_metric(record,'clones'),109)

    def test_table_identifies_recorded_period_and_left_aligns_bar_cell(self):
        history={'repositories':{'One':{'daily':{'2026-10-01':{'clones':111,'views':35,'clone_uniques':999,'view_uniques':888}},'metadata':{'stars':1,'downloads':2}}}}
        block=renderer.render_block(history,NOW)
        self.assertIn('Recorded traffic totals · since 2026-10-01',block)
        self.assertIn('| Repository | Clones | Views | Stars | Downloads |',block)
        self.assertIn('| --- | :--- | ---: | ---: | ---: |',block)
        self.assertIn('**111**',block)
        self.assertNotRegex(block,r'~14d|cloners|visitors|999|888')
        self.assertEqual(len(re.findall(r'^\| \[',block,re.M)),1)

    def test_empty_history_does_not_claim_a_start_date_or_zero_totals(self):
        block=renderer.render_block({'repositories':{'Unknown':{}}},NOW)
        self.assertNotIn('since ',block)
        self.assertIn('Recorded traffic totals',block)
        self.assertIn(' | — | — | — |',block)
