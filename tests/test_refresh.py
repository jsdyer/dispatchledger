import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from refresh import BASE, INDEX, EDITION, GROUPS, discover, pairs, district_rates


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

    def test_rates_keep_their_own_numerators(self):
        reports = {r['id']:r for r in json.loads(EDITION.read_text())['reports']}
        self.assertNotIn('rates',reports['2025-H1'])
        self.assertEqual(reports['2025-H2']['rates']['rows']['RCMP']['Musquodoboit Harbour']['rate'],'15')
        r=reports['2026-H1']
        self.assertEqual(r['rates']['reference'],'February 2026')
        self.assertEqual(r['rates']['rows']['RCMP']['Sheet Harbour'],dict(population=3408,count=42,rate='12.3'))
        self.assertEqual(r['districts']['RCMP']['Sheet Harbour'][3],53)
        self.assertEqual(r['detail_pages']['RCMP']['Traffic'],20)

    def test_population_parser_rejects_bad_denominator_and_missing_district(self):
        block = """Rate per 1,000 Population February 2026
        HRP Central 1,000 11 11.0
        HRP East 1,000 4 4.0
        HRP West 1,000 3 3.0
        HRD Sackville 1,000 2 2.0
        HRD Cole Harbour 1,000 1 1.0
        HRD Tantallon 1,000 5 5.0
        HRD Musquodoboit
             1,000 8 8.0
            Harbour
        HRD North Central 1,000 1 1.0
        HRD Sheet Harbour 1,000 3 3.0"""
        self.assertEqual(district_rates(block)['rows']['RCMP']['Lower Sackville']['count'],2)
        for bad in [block.replace('11.0','91.0'), block.replace('1,000','0'),block.split('HRD Sheet')[0]]:
            with self.assertRaises(ValueError): district_rates(bad)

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
