import sys
from pathlib import Path
import unittest
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from surrey import parse, merge, TARGET

class Surrey(unittest.TestCase):
    def test_archive(self):
        records=json.loads(TARGET.read_text())['history']
        first=next(x for x in records if x['end']=='2026-12-13')
        self.assertEqual([first[k]for k in ['reports','shots','arsons','victims','repeat']],[163,21,5,88,43])
        self.assertIsNone(next(r for r in records if r['year']==2024)['repeat'])

    def test_rollover_and_corrections(self):
        html="""<h4>Extortion Stats for Surrey - 2027</h4><p>2027 YTD, as of Jan. 3, 2027:</p>
        <ul><li>2 reported extortions</li><li>0 related shots fired</li><li>0 arsons</li><li>1 victim (1 repeat)</li></ul>
        <ul><li>10 media responses</li></ul>
        <h4>Historical Stats - 2026</h4><ul><li>Reported Extortions: 166</li><li>Extortion-related Shots Fired: 21</li></ul>"""
        rows=parse(html)
        self.assertEqual([r['end'] for r in rows],['2026-12-31','2027-01-03'])
        book=merge({'history':[]},rows,'first','hash')
        merge(book,rows,'second','hash')
        self.assertEqual(len(book['history']),2)
        rows[-1]['reports']=3
        merge(book,rows,'third','hash2')
        self.assertEqual(book['history'][1]['reports'],2)
        self.assertEqual(book['history'][-1]['reports'],3)
        with self.assertRaises(ValueError):
            merge(book,rows[:1],'fourth','hash3')
        with self.assertRaises(ValueError):
            parse(html.replace('1 repeat','3 repeat'))
