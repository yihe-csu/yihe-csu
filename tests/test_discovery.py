"""Behavior of discovery, full retention and limited presentation."""
import copy
import json
import re
from pathlib import Path
import sys
import unittest
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_analytics as collector
import render_analytics as renderer
from test_analytics import NOW, FixtureAPI, traffic


def repository(name, *, owner="yihe-csu", private=False, fork=False):
    return {"name": name, "owner": {"login": owner}, "private": private, "fork": fork}


class CatalogAPI(FixtureAPI):
    def __init__(self, items, views=None, discovery_error=False, clones=None):
        super().__init__()
        self.items = items
        self.views = views or {}
        self.clones = clones or {}
        self.discovery_error = discovery_error

    def get(self, path, *, traffic=False):
        if path.startswith("/users/yihe-csu/repos?"):
            if self.discovery_error:
                raise RuntimeError("HTTP 503")
            page = int(parse_qs(urlsplit(path).query)["page"][0])
            return self.items[(page-1)*100:page*100]
        if "/releases?" in path:
            return []
        if path.endswith("/traffic/views?per=day"):
            name = path.split("/")[3]
            value = self.views.get(name, 9)
            return globals()["traffic"](value, min(value, 4))
        if path.endswith("/traffic/clones?per=day"):
            value = self.clones.get(path.split("/")[3], 3)
            return globals()["traffic"](value, min(value, 2), "clones")
        return super().get(path, traffic=traffic)


class DiscoveryTests(unittest.TestCase):
    def collect(self, api, history=None):
        return collector.collect(history or {"schema_version": 1, "repositories": {}}, api, NOW)

    def test_discovery_paginates_all_owned_public_sources(self):
        items = [repository(f"Project{i:03}") for i in range(100)] + [repository("NewProject"),
                repository("PrivateProject", private=True), repository("ForkProject", fork=True),
                repository("ForeignProject", owner="another-owner")]
        result = self.collect(CatalogAPI(items))
        self.assertEqual(len(result["tracked_repositories"]), 101)
        self.assertIn("NewProject", result["repositories"])
        for name in ["PrivateProject", "ForkProject", "ForeignProject"]:
            self.assertNotIn(name, result["repositories"])

    def test_collects_13_but_only_shows_seven_highest_clones(self):
        items = [repository(f"Project{i:02}") for i in range(13)]
        clones = {f"Project{i:02}": i for i in range(13)}
        history = self.collect(CatalogAPI(items, clones=clones))
        self.assertEqual(len(history["repositories"]), 13)
        names = re.findall(r"^\| \[([^]]+)\]", renderer.render_block(history, NOW), re.M)
        self.assertEqual(names, [f"Project{i:02}" for i in range(12, 5, -1)])
        self.assertIn("13 projects tracked", renderer.render_block(history, NOW))
        self.assertIn("top 7", renderer.render_block(history, NOW).lower())

    def test_new_project_can_enter_ranking_without_a_source_edit(self):
        items = [repository(f"Project{i:02}") for i in range(8)]
        first = self.collect(CatalogAPI(items))
        second = self.collect(CatalogAPI(items + [repository("FutureWinner")], clones={"FutureWinner": 100}), first)
        names = re.findall(r"^\| \[([^]]+)\]", renderer.render_block(second, NOW), re.M)
        self.assertEqual(names[0], "FutureWinner")
        self.assertEqual(len(second["repositories"]), 9)
        self.assertIn("Project07", second["repositories"])

    def test_below_top_seven_keeps_older_history(self):
        old = {"schema_version": 1, "repositories": {"LowRank": {"category": "Other projects", "daily": {"2026-09-01": {"views": 123}}}}}
        items = [repository("LowRank")] + [repository(f"Popular{i}") for i in range(8)]
        clones = {f"Popular{i}": 20 for i in range(8)}
        clones["LowRank"] = 0
        result = self.collect(CatalogAPI(items, clones=clones), old)
        self.assertEqual(result["repositories"]["LowRank"]["daily"]["2026-09-01"]["views"], 123)
        self.assertNotIn("[LowRank]", renderer.render_block(result, NOW))

    def test_disappearing_public_project_is_archived_without_erasing_history(self):
        first = self.collect(CatalogAPI([repository("OldProject"), repository("CurrentProject")]))
        saved = copy.deepcopy(first["repositories"]["OldProject"]["daily"])
        second = self.collect(CatalogAPI([repository("CurrentProject")]), first)
        self.assertEqual(second["repositories"]["OldProject"]["daily"], saved)
        self.assertNotIn("OldProject", second["tracked_repositories"])
        self.assertNotIn("[OldProject]", renderer.render_block(second, NOW))

    def test_discovery_failure_reuses_last_cohort_and_keeps_history(self):
        first = self.collect(CatalogAPI([repository("Existing")]))
        second = self.collect(CatalogAPI([], discovery_error=True), first)
        self.assertEqual(second["tracked_repositories"], ["Existing"])
        self.assertEqual(second["repositories"]["Existing"]["daily"], first["repositories"]["Existing"]["daily"])
        self.assertTrue(second["discovery"]["error"])
        self.assertIn("discovery", renderer.render_block(second, NOW).lower())

    def test_initial_discovery_failure_aborts_instead_of_saving_empty_result(self):
        with self.assertRaises(RuntimeError):
            self.collect(CatalogAPI([], discovery_error=True))

    def test_successful_empty_discovery_keeps_archives_outside_current_cohort(self):
        first = self.collect(CatalogAPI([repository("Existing")]))
        second = self.collect(CatalogAPI([]), first)
        self.assertEqual(second["tracked_repositories"], [])
        self.assertIn("Existing", second["repositories"])
        self.assertEqual(re.findall(r"^\| \[([^]]+)\]", renderer.render_block(second, NOW), re.M), [])
        self.assertNotIn("zero clones", renderer.render_block(second, NOW))

    def test_outage_after_confirmed_empty_cohort_preserves_known_empty_state(self):
        first = self.collect(CatalogAPI([repository("Existing")]))
        empty = self.collect(CatalogAPI([]), first)
        failed = self.collect(CatalogAPI([], discovery_error=True), empty)
        self.assertEqual(failed["tracked_repositories"], [])
        self.assertEqual(failed["repositories"]["Existing"]["daily"], first["repositories"]["Existing"]["daily"])
        self.assertTrue(failed["discovery"]["error"])

    def test_three_categories_include_known_tutorials_and_unknown_projects(self):
        names = ["NicheMap", "CoProjNet_Tutorials", "AgentBar", "UnclassifiedFutureProject"]
        history = self.collect(CatalogAPI([repository(n) for n in names]))
        self.assertEqual(history["repositories"]["CoProjNet_Tutorials"]["category"], "Research software")
        self.assertEqual(history["repositories"]["UnclassifiedFutureProject"]["category"], "Other projects")
        self.assertEqual({row["category"] for row in history["repositories"].values()}, {"Research software", "AI developer tool", "Other projects"})
        svg = renderer.render_chart(history, NOW)
        self.assertIn('aria-label="UnclassifiedFutureProject"', svg)

    def test_public_listing_uses_public_token_only(self):
        from unittest.mock import patch
        import io
        requests = []
        def reply(request, timeout):
            requests.append(request)
            return io.BytesIO(b'[]')
        with patch("urllib.request.urlopen", reply):
            result = collector.GitHubAPI("public-example", "traffic-example").get("/users/yihe-csu/repos?per_page=100&page=1")
        self.assertEqual(result, [])
        self.assertEqual(requests[0].get_header("Authorization"), "Bearer public-example")

    def test_private_and_foreign_listing_endpoints_are_rejected(self):
        for path in ["/user/repos", "/users/another-owner/repos?per_page=100&page=1"]:
            with self.assertRaises(ValueError):
                collector.GitHubAPI().get(path)

    def test_project_transferred_after_discovery_is_not_collected(self):
        class Transferred(CatalogAPI):
            def get(self, path, *, traffic=False):
                if path == "/repos/yihe-csu/Transferred":
                    return {"private": False, "fork": False, "owner": {"login": "another-owner"}, "stargazers_count": 99, "forks_count": 1}
                if path.startswith("/repos/yihe-csu/Transferred/"):
                    raise AssertionError("Must not fetch transferred repository metrics")
                return super().get(path, traffic=traffic)
        result = self.collect(Transferred([repository("Transferred")]))
        self.assertEqual(result["tracked_repositories"], [])
        self.assertNotIn("metadata", result["repositories"]["Transferred"])

    def test_private_flip_during_collection_discards_new_metrics(self):
        first = self.collect(CatalogAPI([repository("Changing")]))
        class Changes(CatalogAPI):
            reads = 0
            def get(self, path, *, traffic=False):
                if path == "/repos/yihe-csu/Changing":
                    self.reads += 1
                    return {"id": 1, "private": self.reads > 1, "fork": False, "owner": {"login": "yihe-csu"}, "stargazers_count": 99, "forks_count": 2}
                return super().get(path, traffic=traffic)
        result = self.collect(Changes([repository("Changing")], {"Changing": 100}), first)
        self.assertEqual(result["tracked_repositories"], [])
        self.assertEqual(result["repositories"]["Changing"]["daily"], first["repositories"]["Changing"]["daily"])
        self.assertEqual(result["repositories"]["Changing"]["metadata"]["stars"], 5)

    def test_repository_identity_change_discards_observations(self):
        class Changes(CatalogAPI):
            reads = 0
            def get(self, path, *, traffic=False):
                if path == "/repos/yihe-csu/Changing":
                    self.reads += 1
                    return {"id": self.reads, "private": False, "fork": False, "owner": {"login": "yihe-csu"}, "stargazers_count": 99, "forks_count": 2}
                return super().get(path, traffic=traffic)
        result = self.collect(Changes([repository("Changing")]))
        self.assertEqual(result["tracked_repositories"], [])
        self.assertNotIn("metadata", result["repositories"]["Changing"])
        self.assertNotIn("windows", result["repositories"]["Changing"])

    def test_failed_final_public_recheck_keeps_only_previous_public_data(self):
        first = self.collect(CatalogAPI([repository("Changing")]))
        class RecheckFails(CatalogAPI):
            reads = 0
            def get(self, path, *, traffic=False):
                if path == "/repos/yihe-csu/Changing":
                    self.reads += 1
                    if self.reads == 2:
                        raise RuntimeError("HTTP 503")
                return super().get(path, traffic=traffic)
        result = self.collect(RecheckFails([repository("Changing")], {"Changing": 100}), first)
        self.assertEqual(result["tracked_repositories"], [])
        self.assertEqual(result["repositories"]["Changing"]["windows"], first["repositories"]["Changing"]["windows"])


if __name__ == "__main__":
    unittest.main()
