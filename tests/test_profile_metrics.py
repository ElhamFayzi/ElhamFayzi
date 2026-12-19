from datetime import date, timedelta
from unittest import TestCase
from unittest.mock import patch
from xml.etree.ElementTree import fromstring, tostring

from commitcity import Day
from profile_metrics import calendar_metrics, collect_metrics, language_segments, render_metrics
from render_profile import load_config


class ProfileMetricsTests(TestCase):
    def test_calendar_caps_at_365_days(self):
        start = date(2025, 1, 1)
        result = calendar_metrics([
            Day(start, 100),
            Day(start + timedelta(days=361), 2),
            Day(start + timedelta(days=362), 1),
            Day(start + timedelta(days=364), 5),
            Day(start + timedelta(days=365), 0),
            Day(start + timedelta(days=366), 3),
        ])
        self.assertEqual(result["days"], 365)
        self.assertEqual(result["contributions"], 11)

    def test_public_source_repos_exclude_forks_private_repos_and_profile(self):
        repos = [
            {"name": "ElhamFayzi", "fork": False, "private": False},
            {"name": "Petty_Court", "fork": False, "private": False},
            {"name": "example-fork", "fork": True, "private": False},
            {"name": "example-private", "fork": False, "private": True},
        ]
        responses = [repos, {"Python": 1}, {"Python": 3},
                     {"incomplete_results": False, "total_count": 2}]
        with patch("profile_metrics.github_get", side_effect=responses):
            metrics = collect_metrics("elhamfayzi", [Day(date(2025, 1, 1), 5)], None)
        self.assertEqual(metrics["public_source_repos"], 1)
        self.assertEqual(metrics["language_bytes"], {"Python": 4})

    def test_language_segments_group_small_languages_by_bytes(self):
        self.assertEqual(language_segments({
            "Python": 50, "Java": 18, "HTML": 15, "C": 10, "R": 5, "Shell": 2,
        }), [("Python", 50), ("Java", 18), ("HTML", 15), ("C", 10), ("Other languages", 7)])

    def test_empty_languages_render_without_division(self):
        data = {"contributions": 0, "days": 365, "public_source_repos": 0,
                "public_pull_requests": 0, "language_bytes": {}}
        root = fromstring(tostring(render_metrics(data, load_config()["palette"])))
        labels = [node.text for node in root.findall("{*}text")]
        self.assertIn("Public source repos", labels)
        self.assertIn("No detected languages", labels)
