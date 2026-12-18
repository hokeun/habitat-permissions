import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from eda_records import DATA, normalize
from audit_eda_tables import source_comparison
from summarize import verify_decisions
from workload import LOCK, events, development_lock, intervals, label


class StudyTests(unittest.TestCase):
    def test_lock_and_pairing(self):
        self.assertEqual(development_lock(), json.loads(LOCK.read_text()))
        meta, schedule, hist, reqs = events("RR-1","primary")
        self.assertEqual((meta["complete"],len(reqs),meta["omitted"]), (24,363,2))
        rows=list(label(hist,reqs))
        self.assertEqual(sum(r["cause"]=="useful" for r in rows),263)
        issued={e["request"]["id"] for e in schedule if e["kind"]=="submit"}
        self.assertEqual(issued,{e["id"] for e in schedule if e["kind"]=="execute"})
        self.assertTrue(all("cause" not in e and "closed_s" not in e for e in schedule))

    def test_reference_does_not_follow_delivery_time(self):
        _,now,truth,reqs=events("RR-3","ground0")
        _,later,truth2,reqs2=events("RR-3","ground1800")
        self.assertEqual((truth,reqs),(truth2,reqs2))
        self.assertEqual(sum(r["cause"]=="ground" for r in label(truth,reqs)),15)
        times=lambda stream: [e["t"] for e in stream if e["kind"]=="withdraw"]
        self.assertEqual([t+1800 for t in times(now)],times(later))

    def test_right_censored_alarm_is_visible_without_issuing_a_grant(self):
        self.assertEqual(list(intervals([(0,0),(5,151),(10,0),(15,160)],150,0)),[(5,10),(15,None)])

    def test_source_agreement_and_missing_values(self):
        data=normalize()
        self.assertEqual(data,json.loads((DATA/"manifest.json").read_text()))
        d={x["mission"]:x for x in data["windows"]}
        for mission,n in (("RR-1",2013),("RR-3",2016)):
            comparison=d[mission]["archival_comparison"]
            self.assertEqual((comparison["common"],comparison["exact_ppm"],comparison["archive_only"],comparison["official_only"]),(n,n,0,0))
        self.assertEqual(d["RR-7"]["missing"],2003)
        periods=sorted(tuple(x["utc_interval"]) for x in d.values())
        self.assertTrue(all(a[1] <= b[0] for a,b in zip(periods,periods[1:])))

    def test_official_table_and_api_are_distinct_sources(self):
        pairs=source_comparison()
        self.assertEqual((pairs["RR-7"]["common"],pairs["RR-7"]["different"],pairs["RR-7"]["max_difference_ppm"]),(2003,1385,285))
        alignment = pairs["RR-7"]["array_alignment"]
        self.assertEqual((alignment["timestamp_count"], alignment["iss_count"], alignment["ground_count"]),
                         (21949, 21948, 21948))
        self.assertEqual(alignment["by_reading_offset"], {
            "-1": {"compared": 2003, "exact": 2003},
            "0": {"compared": 2003, "exact": 618},
            "1": {"compared": 2003, "exact": 446},
        })
        self.assertTrue(all(not v["different"] and not v["api_only"] and not v["table_only"]
                            for m,v in pairs.items() if m!="RR-7"))

    def test_recorded_outcomes_must_match_visible_events(self):
        req=dict(id="q",grant="g",incident="A",operation="start-recording")
        schedule={"meta":{"ttls":[2]},"events":[
            dict(t=0,kind="open",incident="A"),
            dict(t=0,kind="grant",grant="g",principal="net1.node1",incident="A",operation="start-recording"),
            dict(t=0,kind="submit",request=req,session_until=10),dict(t=1,kind="close",incident="A"),
            dict(t=1,kind="execute",id="q")]}
        raw={"q":dict(session="1",fixed="1",any="0",incident="0",cancel="0")}
        self.assertEqual(verify_decisions(schedule,raw),2)
        wrong=copy.deepcopy(raw)
        wrong["q"]["incident"]="1"
        with self.assertRaises(ValueError): verify_decisions(schedule,wrong)


if __name__=="__main__":
    unittest.main()
