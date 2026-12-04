"""Regression cases for counts, missing data and bounded README updates."""
import copy
import datetime as dt
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from update_activity import REPOS as BASE_REPOS
NOW = dt.datetime(2026, 12, 4, 10, 17, tzinfo=dt.timezone.utc)


def traffic(count=9, uniques=4, metric="views"):
    return {"count": count, "uniques": uniques, metric: [
        {"timestamp": "2026-12-03T00:00:00Z", "count": count, "uniques": uniques}]}


class FixtureAPI:
    """Only the remote API boundary is replaced; collection/storage remain real."""
    def __init__(self, failures=None, private=False):
        self.failures = failures or {}
        self.private = private

    def get(self, path, *, traffic=False):
        if path in self.failures:
            raise RuntimeError(self.failures[path])
        if path.startswith("/users/yihe-csu/repos?"):
            return [{"name": name, "owner": {"login": "yihe-csu"}, "private": self.private, "fork": False}
                    for name, _ in BASE_REPOS]
        if path.endswith("/traffic/views?per=day"):
            return globals()["traffic"]()
        if path.endswith("/traffic/clones?per=day"):
            return globals()["traffic"](3, 2, "clones")
        if "/releases?" in path:
            if "page=2" in path:
                return []
            return [{"id": i, "draft": False} for i in range(100)]
        if "/releases/" in path and "/assets?" in path:
            if "page=2" in path:
                return [{"download_count": 11}]
            return [{"download_count": 2} for _ in range(100)]
        if path.count("/") == 3:
            return {"id": 1, "private": self.private, "fork": False, "owner": {"login": "yihe-csu"}, "stargazers_count": 5, "forks_count": 2}
        raise AssertionError(f"Unexpected remote path: {path}")


class AnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.a = importlib.import_module("update_analytics")
            cls.r = importlib.import_module("render_analytics")
        except ModuleNotFoundError:
            cls.a = cls.r = None

    def setUp(self):
        self.assertIsNotNone(self.a, "Analytics collector has not been implemented")
        self.assertIsNotNone(self.r, "Analytics renderer has not been implemented")

    def test_overlap_replaces_counts_and_keeps_other_metric(self):
        record = {"daily": {"2026-12-03": {"views": 4, "clones": 2}}, "windows": {}}
        self.a.merge_traffic(record, "views", traffic(), NOW)
        self.a.merge_traffic(record, "views", traffic(), NOW)
        self.assertEqual(record["daily"]["2026-12-03"]["views"], 9)
        self.assertEqual(record["daily"]["2026-12-03"]["view_uniques"], 4)
        self.assertEqual(record["daily"]["2026-12-03"]["clones"], 2)
        self.assertEqual(record["windows"]["views"]["uniques"], 4)

    def test_successful_empty_window_does_not_invent_dates(self):
        record = {"daily": {"2026-10-01": {"views": 19}}, "windows": {}}
        self.a.merge_traffic(record, "views", {"count": 0, "uniques": 0, "views": []}, NOW)
        self.assertNotIn("2026-12-03", record["daily"])
        self.assertEqual(record["windows"]["views"]["count"], 0)
        self.assertEqual(record["daily"]["2026-10-01"]["views"], 19)

    def test_delayed_api_window_preserves_actual_bounds_without_filling_recent_dates(self):
        record = {"daily": {}, "windows": {}}
        payload = {"count": 6, "uniques": 4, "views": [
            {"timestamp": "2026-11-19T00:00:00Z", "count": 3, "uniques": 3},
            {"timestamp": "2026-12-02T00:00:00Z", "count": 3, "uniques": 1}]}
        self.a.merge_traffic(record, "views", payload, NOW)
        self.assertEqual(record["windows"]["views"]["start_date"], "2026-11-19")
        self.assertEqual(record["windows"]["views"]["end_date"], "2026-12-02")
        self.assertNotIn("2026-12-03", record["daily"])
        self.assertNotIn("2026-12-04", record["daily"])

    def test_different_repository_windows_do_not_produce_a_shared_period_total(self):
        history = self.a.collect({"schema_version": 1, "repositories": {}}, FixtureAPI(), NOW)
        window = history["repositories"]["SAGE"]["windows"]["views"]
        window.update(start_date="2026-11-19", end_date="2026-12-02")
        block = self.r.render_block(history, NOW)
        self.assertIn("**— views / 21 clones**", block)
        self.assertIn("windows differ", block)

    def test_invalid_payload_does_not_partially_modify_history(self):
        record = {"daily": {"2026-12-03": {"views": 8}}, "windows": {}}
        before = copy.deepcopy(record)
        broken = traffic()
        broken["views"].append({"timestamp": "2026-12-04T00:00:00Z", "count": -1, "uniques": 0})
        with self.assertRaises(ValueError):
            self.a.merge_traffic(record, "views", broken, NOW)
        self.assertEqual(record, before)

    def test_private_repo_never_collects_or_publishes_private_counts(self):
        result = self.a.collect({"schema_version": 1, "repositories": {}}, FixtureAPI(private=True), NOW)
        for record in result["repositories"].values():
            self.assertNotIn("metadata", record)
            self.assertFalse(record.get("windows"))
            self.assertTrue(record["errors"])

    def test_downloads_include_every_release_and_asset_page(self):
        self.assertEqual(self.a.release_downloads(FixtureAPI(), "SAGE"), 21100)

    def test_no_releases_has_zero_asset_downloads(self):
        class Empty(FixtureAPI):
            def get(self, path, *, traffic=False):
                if "/releases?" in path:
                    return []
                return super().get(path, traffic=traffic)
        self.assertEqual(self.a.release_downloads(Empty(), "SAGE"), 0)

    def test_failed_downloads_preserve_previous_value_but_mark_stale(self):
        history = {"schema_version": 1, "repositories": {"SAGE": {"metadata": {
            "stars": 1, "forks": 0, "downloads": 42, "observed_at": "2026-12-03T10:00:00Z"}}}}
        api = FixtureAPI({"/repos/yihe-csu/SAGE/releases?per_page=100&page=1": "HTTP 503"})
        result = self.a.collect(history, api, NOW)
        self.assertEqual(result["repositories"]["SAGE"]["metadata"]["downloads"], 42)
        self.assertIn("downloads", " ".join(result["repositories"]["SAGE"]["errors"]))

    def test_permission_failure_keeps_old_traffic_without_pretending_fresh(self):
        record = {"daily": {"2026-12-03": {"views": 7}}, "windows": {"views": {
            "count": 7, "uniques": 3, "observed_at": "2026-12-03T10:00:00Z"}}}
        failures = {"/repos/yihe-csu/SAGE/traffic/views?per=day": "HTTP 403"}
        result = self.a.collect({"schema_version": 1, "repositories": {"SAGE": record}}, FixtureAPI(failures), NOW)
        self.assertEqual(result["repositories"]["SAGE"]["daily"]["2026-12-03"]["views"], 7)
        self.assertEqual(result["repositories"]["SAGE"]["windows"]["views"]["observed_at"], "2026-12-03T10:00:00Z")
        self.assertIn("views", " ".join(result["repositories"]["SAGE"]["errors"]))

    def test_collection_is_idempotent_and_does_not_mutate_input(self):
        original = {"schema_version": 1, "repositories": {}}
        first = self.a.collect(original, FixtureAPI(), NOW)
        second = self.a.collect(first, FixtureAPI(), NOW)
        self.assertEqual(original, {"schema_version": 1, "repositories": {}})
        self.assertEqual(first, second)
        self.assertEqual(len(first["repositories"]), 7)

    def test_unknown_data_renders_dash_instead_of_zero(self):
        history = {"schema_version": 1, "repositories": {}}
        block = self.r.render_block(history, NOW)
        self.assertIn("—", block)
        self.assertNotIn("| 0 / 0 |", block)
        self.assertIn("awaiting", block.lower())

    def test_window_unique_count_is_not_sum_of_daily_uniques(self):
        history = self.a.collect({"schema_version": 1, "repositories": {}}, FixtureAPI(), NOW)
        record = history["repositories"]["SAGE"]
        record["daily"].setdefault("2026-12-02", {})["view_uniques"] = 4
        block = self.r.render_block(history, NOW)
        self.assertIn("9 / 4", block)

    def test_missing_days_are_chart_gaps_not_zero(self):
        history = {"repositories": {name: {"category": cat, "daily": {"2026-12-03": {"views": 2, "views_observed_at": "2026-12-04T10:00:00Z"}}}
                                    for name, cat in BASE_REPOS}}
        series = self.r.category_series(history, NOW)
        self.assertEqual(series["Research software"][-1], 6)
        self.assertIsNone(series["Research software"][-2])
        del history["repositories"]["SAGE"]["daily"]["2026-12-03"]
        self.assertIsNone(self.r.category_series(history, NOW)["Research software"][-1])

    def test_comparison_requires_28_complete_utc_days(self):
        history = self.a.collect({"schema_version": 1, "repositories": {}}, FixtureAPI(), NOW)
        self.assertIsNone(self.r.view_change(history, NOW))
        dates = [(NOW.date() - dt.timedelta(days=n)).isoformat() for n in range(1, 29)]
        for record in history["repositories"].values():
            record["daily"] = {date: {"views": 2 if i < 14 else 1, "views_observed_at": "2026-12-04T10:00:00Z"} for i, date in enumerate(dates)}
            record["daily"][NOW.date().isoformat()] = {"views": 999999}
        self.assertEqual(self.r.view_change(history, NOW), 100.0)

    def test_svg_is_parseable_and_has_no_script_or_network_resources(self):
        import xml.etree.ElementTree as ET
        for dark in [False, True]:
            svg = self.r.render_chart({"repositories": {}}, NOW, dark=dark)
            ET.fromstring(svg)
            self.assertNotIn("<script", svg)
            self.assertNotIn("href=", svg)
            self.assertIn("Awaiting traffic", svg)

    def test_filesystem_run_changes_only_analytics_block_and_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = "Academic content\n<!-- ANALYTICS:START -->\nold\n<!-- ANALYTICS:END -->\nPapers unchanged\n"
            (root / "README.md").write_text(source, encoding="utf-8")
            self.a.run(root, FixtureAPI(), NOW)
            updated = (root / "README.md").read_text(encoding="utf-8")
            self.assertTrue(updated.startswith("Academic content\n<!-- ANALYTICS:START -->"))
            self.assertTrue(updated.endswith("<!-- ANALYTICS:END -->\nPapers unchanged\n"))
            self.assertTrue((root / "assets/analytics/traffic-light.svg").is_file())
            history = json.loads((root / "data/traffic_history.json").read_text())
            self.assertEqual(len(history["repositories"]), 7)
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.a.run(root, FixtureAPI(), NOW)
            after = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)

    def test_missing_markers_leave_files_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "README.md").write_text("No markers", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.a.run(root, FixtureAPI(), NOW)
            self.assertEqual(list(root.iterdir()), [root / "README.md"])

    def test_traffic_token_is_isolated_from_public_requests(self):
        from unittest.mock import patch
        import io
        requests = []
        def reply(request, timeout):
            requests.append(request)
            return io.BytesIO(b'{}')
        api = self.a.GitHubAPI("public-only-example", "traffic-only-example")
        with patch("urllib.request.urlopen", reply):
            api.get("/repos/yihe-csu/SAGE")
            api.get("/repos/yihe-csu/SAGE/traffic/views?per=day", traffic=True)
        self.assertEqual(requests[0].get_header("Authorization"), "Bearer public-only-example")
        self.assertEqual(requests[1].get_header("Authorization"), "Bearer traffic-only-example")

    def test_missing_traffic_token_cannot_fall_back_to_writer_token(self):
        api = self.a.GitHubAPI("public-only-example", "")
        with self.assertRaisesRegex(self.a.APIError, "not configured"):
            api.get("/repos/yihe-csu/SAGE/traffic/views?per=day", traffic=True)

    def test_stale_traffic_is_labeled_and_excluded_from_overview(self):
        history = self.a.collect({"schema_version": 1, "repositories": {}}, FixtureAPI(), NOW)
        record = history["repositories"]["SAGE"]
        record["errors"]["views"] = "HTTP 403"
        block = self.r.render_block(history, NOW)
        self.assertIn("9 / 4 †", block)
        self.assertIn("**— views / 21 clones**", block)

    def test_overnight_failure_does_not_finalize_yesterdays_partial_data(self):
        history = self.a.collect({"schema_version": 1, "repositories": {}}, FixtureAPI(), NOW)
        partial = traffic(5, 3)
        partial["views"][0]["timestamp"] = "2026-12-04T00:00:00Z"
        for record in history["repositories"].values():
            self.a.merge_traffic(record, "views", partial, NOW)
        tomorrow = NOW + dt.timedelta(days=1)
        failures = {f"/repos/yihe-csu/{name}/traffic/views?per=day": "HTTP 403" for name, _ in BASE_REPOS}
        updated = self.a.collect(history, FixtureAPI(failures), tomorrow)
        series = self.r.category_series(updated, tomorrow)
        self.assertIsNone(series["Research software"][-1])
        self.assertIsNone(series["AI developer tool"][-1])
        self.assertEqual(series["Research software"][-2], 27)

    def test_later_success_confirms_and_replaces_prior_partial_day(self):
        record = {"daily": {}, "windows": {}}
        partial = traffic()
        partial["views"][0]["timestamp"] = "2026-12-04T00:00:00Z"
        self.a.merge_traffic(record, "views", partial, NOW)
        payload = traffic(11, 5)
        payload["views"][0]["timestamp"] = "2026-12-04T00:00:00Z"
        self.a.merge_traffic(record, "views", payload, NOW + dt.timedelta(days=1))
        self.assertEqual(record["daily"]["2026-12-04"]["views"], 11)
        self.assertEqual(record["daily"]["2026-12-04"]["views_observed_at"], "2026-12-05T10:00:00Z")

    def test_null_traffic_timestamp_does_not_block_other_repositories(self):
        class Malformed(FixtureAPI):
            def get(self, path, *, traffic=False):
                result = super().get(path, traffic=traffic)
                if path == "/repos/yihe-csu/SAGE/traffic/views?per=day":
                    result["views"][0]["timestamp"] = None
                return result
        result = self.a.collect({"schema_version": 1, "repositories": {}}, Malformed(), NOW)
        self.assertIn("views", result["repositories"]["SAGE"]["errors"])
        self.assertEqual(result["repositories"]["CodexHUD"]["windows"]["views"]["count"], 9)

    def test_interrupted_response_body_is_sanitized_at_api_boundary(self):
        import http.client
        from unittest.mock import patch
        class Interrupted:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): raise http.client.IncompleteRead(b'private response fragment')
        with patch("urllib.request.urlopen", return_value=Interrupted()), patch("time.sleep"):
            with self.assertRaisesRegex(self.a.APIError, "network unavailable"):
                self.a.GitHubAPI().get("/repos/yihe-csu/SAGE")

    def test_zero_baseline_is_not_misreported_as_missing_history(self):
        dates = [(NOW.date() - dt.timedelta(days=n)).isoformat() for n in range(1, 29)]
        history = {"repositories": {name: {"daily": {date: {"views": 0, "views_observed_at": "2026-12-04T10:00:00Z"} for date in dates}}
                                    for name, _ in BASE_REPOS}}
        block = self.r.render_block(history, NOW)
        self.assertIn("zero views", block)
        self.assertNotIn("awaits 28", block)

    def test_rows_sorted_by_views_with_missing_last_and_names_breaking_ties(self):
        history = {"repositories": {
            "SAGE": {"windows": {"views": {"count": 10}}},
            "stEDGE": {"windows": {"views": {"count": 10}}},
            "GravityHUD": {"windows": {"views": {"count": 25}}},
            "AgentBar": {"windows": {"views": {"count": 0}}},
            "CoProjNet": {"windows": {"views": {"count": 10}}},
            "AgentNotifier": {}, "CodexHUD": {}}}
        block = self.r.render_block(history, NOW)
        import re
        names = re.findall(r"^\| \[([^]]+)\]", block, re.M)
        self.assertEqual(names, ["GravityHUD", "CoProjNet", "SAGE", "stEDGE", "AgentBar", "AgentNotifier", "CodexHUD"])

    def test_stale_views_keep_the_last_successful_value_for_sorting(self):
        history = {"repositories": {
            "SAGE": {"windows": {"views": {"count": 99}}, "errors": {"views": "HTTP 403"}},
            "GravityHUD": {"windows": {"views": {"count": 3}}}}}
        import re
        block = self.r.render_block(history, NOW)
        self.assertEqual(re.findall(r"^\| \[([^]]+)\]", block, re.M)[:2], ["SAGE", "GravityHUD"])
        self.assertIn("99 / — †", block)

    def test_chart_does_not_connect_across_missing_dates(self):
        import xml.etree.ElementTree as ET
        dates = {"2026-11-30": 2, "2026-12-01": 3, "2026-12-03": 0}
        history = {"repositories": {name: {"daily": {date: {"views": value, "views_observed_at": "2026-12-04T10:00:00Z"} for date, value in dates.items()}}
                                    for name, category in BASE_REPOS if category == "Research software"}}
        root = ET.fromstring(self.r.render_chart(history, NOW))
        namespace = {"s": "http://www.w3.org/2000/svg"}
        group = next((g for g in root.findall("s:g", namespace) if g.get("aria-label") == "Research software"), None)
        self.assertIsNotNone(group, "Chart needs an accessible group for each category")
        paths = [p for p in group.findall("s:path", namespace) if p.get("fill") == "none"]
        self.assertEqual(len(paths), 2, "Missing December 2 must split the line into separate segments")
        titles = [t.text for t in group.findall("s:circle/s:title", namespace)]
        self.assertIn("2026-12-03: 0 views", titles)

    def test_single_view_has_singular_accessible_point_label(self):
        import xml.etree.ElementTree as ET
        history = {"repositories": {name: {"daily": {"2026-12-03": {"views": int(name == "SAGE"), "views_observed_at": "2026-12-04T10:00:00Z"}}}
                                    for name, category in BASE_REPOS if category == "Research software"}}
        root = ET.fromstring(self.r.render_chart(history, NOW))
        titles = [t.text for t in root.findall(".//{http://www.w3.org/2000/svg}circle/{http://www.w3.org/2000/svg}title")]
        self.assertIn("2026-12-03: 1 view", titles)


if __name__ == "__main__":
    unittest.main()
