import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from prepare_traces import verify, PILOT
from reference_model import decide
from pilot_replay import split_segments,find_episodes,deviations,replay

class StarterTests(unittest.TestCase):
    def test_fixture_outcomes(self):
        with (ROOT/'examples'/'cases.csv').open() as f:
            cases=list(csv.DictReader(f))
        self.assertEqual(len(cases),8)
        for r in cases:
            with self.subTest(r['case']):
                at,issue=map(int,(r['execute_s'],r['issue_s']))
                self.assertLessEqual(int(r['grant_s']),issue)
                self.assertLessEqual(issue,at)
                seen=int(r['onboard_receives_s']) if r['onboard_receives_s'] else None
                ground=int(r['ground_withdraw_s']) if r['ground_withdraw_s'] else None
                if ground is not None:
                    self.assertLessEqual(ground, seen)
                same=r['active_incident']==r['granted_incident']
                truth=same and (ground is None or at < ground)
                self.assertEqual(int(truth),int(r['useful_at_execution']))
                result=decide(at=at,issued_grant=int(r['grant_s']),ttl=int(r['grant_ttl_s']),
                    session_until=int(r['session_until_s']),same_incident=same,
                    role_ok=r['role_ok']=='1',withdrawal_seen_at=seen)
                for name,v in result.items():
                    self.assertEqual(int(v),int(r[name]),name)
    def test_trace_manifest(self):
        m=verify(PILOT)
        self.assertEqual([e['rows'] for e in m['windows']],[2013,2016])
    def test_close_and_reopen(self):
        self.assertEqual(find_episodes([(0,4),(1,1),(2,4),(3,3),(4,1),(5,4),(6,1),(7,4)],4,1),[(2,4),(5,6)])
    def test_missing_interval(self):
        segments=split_segments([(0,1),(5,4),(45,1),(50,4),(55,1)],10)
        self.assertEqual([find_episodes(s,4,1) for s in segments],[[],[(50,55)]])
    def test_only_past_samples_enter_baseline(self):
        self.assertEqual(deviations([(0,1),(5,3),(10,5),(200,7)],10,2),[(10,3)])
    def test_empty_cohorts_are_retained(self):
        cfg=json.loads((ROOT/'examples'/'level_sensitivity.json').read_text())
        cfg['open_ppm']=1e10
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            m=replay('RR-1',p,cfg)
            self.assertEqual(m['requests'],0)
            with (p/'summary.csv').open() as f:
                rows=list(csv.DictReader(f))
            self.assertTrue(rows)
            self.assertTrue(all(r['useful_completion_fraction']=='' for r in rows))
            self.assertIn('No rate pair', (p/'tradeoff.svg').read_text())
    def test_replay_pairing_and_repeatability(self):
        cfg=json.loads((ROOT/'examples'/'pilot.json').read_text())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            m=replay('RR-1',p,cfg)
            def digests():
                return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.iterdir() if f.is_file()}
            first=digests()
            self.assertGreater(m['requests'],0)
            self.assertTrue(ET.parse(p/'tradeoff.svg').getroot().tag.endswith('svg'))
            with (p/'summary.csv').open() as f:
                summary=list(csv.DictReader(f))
            self.assertEqual(len(summary),len(cfg['grant_lifetimes_s'])*3)
            for r in summary:
                self.assertEqual(int(r['useful_requests'])+int(r['obsolete_requests']),m['requests'])
            with (p/'decisions.csv').open() as f:
                decisions=list(csv.DictReader(f))
            self.assertEqual(len(decisions),m['requests']*len(cfg['grant_lifetimes_s'])*3)
            replay('RR-1',p,cfg)
            self.assertEqual(first,digests())

if __name__=='__main__':
    unittest.main()
