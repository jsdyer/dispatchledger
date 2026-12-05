import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from refresh import BASE, INDEX, EDITION, GROUPS, discover, pairs


class ReportsTests(unittest.TestCase):
    def test_discovery_filters_presentations_and_external_urls(self):
        pages = {
            INDEX: '<a href="/board-police-commissioners">Agenda</a>',
            BASE + '/board-police-commissioners': '''
                <a href="/media/1"><strong>Item</strong> Crime and Traffic Statistics</a>
                <a href="/media/2">Crime and Traffic Statistics Presentation</a>
                <a href="https://example.org/">Crime and Traffic Statistics</a>'''
        }
        self.assertEqual(list(discover(pages.__getitem__)), [BASE + '/media/1'])
        with self.assertRaises(ValueError):
            list(discover(lambda url: "unavailable"))

    def test_printed_changes_and_zero_baseline(self):
        self.assertEqual(pairs("Attempted Homicide 3 0 3 -", ["Attempted homicide"]), [[0, 3]])
        for row in ["HRP 1,234 987 -2 25%", "RCMP 10 9 1 11%", ""]:
            with self.assertRaises(ValueError):
                pairs(row, ["HRP"])

    def test_complete_reports_keep_distinct_baselines(self):
        data = json.loads(EDITION.read_text())
        reports = {r["id"]: r for r in data["reports"]}
        for r in reports.values():
            for agency in ["Combined", "HRP", "RCMP"]:
                self.assertEqual(set(r["values"][agency]), set(sum(GROUPS.values(), [])))
            self.assertEqual(sum(map(len, r["districts"].values())), 9)
        self.assertEqual(reports["2026-H1"]["values"]["Combined"]["Public-generated calls"], [90992, 99125])
        self.assertEqual(reports["2025-H1"]["values"]["Combined"]["Public-generated calls"], [85074, 89905])
        self.assertEqual(reports["2025-H2"]["values"]["RCMP"]["Online reports"], [586, 128])
