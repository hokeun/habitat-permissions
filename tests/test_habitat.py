"""Contract tests for the independent physical-context examples."""
from dataclasses import replace
from math import radians
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import habitat as h


class HabitatTests(unittest.TestCase):
    def setUp(self):
        self.vents = h.targets()
        self.vent = self.vents[1]
        self.grant = h.Grant("inspector", "record", self.vent.name)
        self.state = h.State(pose=h.viewpoint(self.vent), view_clear=True, privacy_time=h.NOW)

    def record(self, **changes):
        return h.recording_checks(self.grant, "inspector", self.vent, replace(self.state, **changes))

    def test_offline_sources_and_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "isaac"
            shutil.copytree(h.DATA, folder)
            next(folder.glob("vent*.txt")).write_text("modified")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                h.targets(folder)
        aft, fwd = self.vents[1:]
        self.assertEqual(aft.bay, fwd.bay)
        self.assertAlmostEqual(fwd.xyz[0] - aft.xyz[0], 2.13)
        self.assertAlmostEqual(h.viewpoint(aft).xyz[0], 10.109807621)
        self.assertAlmostEqual(h.viewpoint(fwd).xyz[2], 5.73)
        for v in self.vents:
            for turn in (0, 14, 30):
                r, angle = h.geometry(v, h.viewpoint(v, turn_deg=turn))
                self.assertAlmostEqual(r, 0.30)
                self.assertAlmostEqual(angle, turn, places=5)

    def test_live_snapshot_is_required(self):
        self.assertTrue(self.record()["fresh"])
        for changes in [dict(pose=None), dict(view_clear=None), dict(privacy_time=None),
                        dict(privacy_time=h.NOW+1), dict(privacy_time=0),
                        dict(privacy_source="planner"), dict(view_clear=False),
                        dict(pose=replace(self.state.pose, source="agent")),
                        dict(pose=replace(self.state.pose, observed_s=None)),
                        dict(pose=replace(self.state.pose, xyz=(float("nan"),0,0))),
                        dict(pose=replace(self.state.pose, axis=(0, 0, 0))),
                        dict(pose=replace(self.state.pose, xyz=self.vent.xyz)),
                        dict(pose=h.viewpoint(self.vent, h.NOW+1))]:
            self.assertFalse(self.record(**changes)["fresh"], changes)
        self.assertTrue(self.record(pose=h.viewpoint(self.vent, h.NOW-1))["fresh"])
        self.assertFalse(self.record(pose=h.viewpoint(self.vent, h.NOW-2))["fresh"])

    def test_geometry_boundaries(self):
        self.assertTrue(self.record(pose=h.viewpoint(self.vent, turn_deg=15))["margin"])
        self.assertFalse(self.record(pose=h.viewpoint(self.vent, turn_deg=15.0001))["aim"])
        for r, allowed in [(0.1999, False), (0.2, True), (0.4, True), (0.4001, False)]:
            camera = h.viewpoint(self.vent)
            loc = tuple(x - r*u for x,u in zip(self.vent.xyz, camera.axis))
            self.assertEqual(self.record(pose=replace(camera, xyz=loc))["margin"], allowed)

    def test_scope_and_stop_override(self):
        for changes in [dict(open_incident="B"), dict(open_incident=""), dict(human_enabled=False),
                        dict(stopped=True), dict(withdrawn=True), dict(now=-1), dict(now=60)]:
            self.assertFalse(any(self.record(**changes).values()), changes)
        for g in (replace(self.grant, principal="other"), replace(self.grant, operation="cross"),
                  replace(self.grant, resource=self.vents[2].name)):
            self.assertFalse(any(h.recording_checks(g, "inspector", self.vent, self.state).values()))

    def test_local_equivalence_for_stale_readings(self):
        rows = h.evaluate(self.vents)
        for v in self.vents:
            same, moved = [r for r in rows if r["case"].startswith("old") and r["grant"]["resource"] == v.name]
            self.assertEqual(same["local"], moved["local"])
            self.assertEqual(same["decisions"], moved["decisions"])
            self.assertNotEqual(same["reference"]["in_scope"], moved["reference"]["in_scope"])
            self.assertTrue(same["decisions"]["privacy"])
            self.assertFalse(same["decisions"]["fresh"])
            old = replace(self.state, pose=h.viewpoint(v, 0))
            grant = replace(self.grant, resource=v.name)
            self.assertTrue(h.recording_checks(grant, "inspector", v, old, max_age=30)["fresh"])

    def test_ablation_counts_and_reference(self):
        rows = h.evaluate(self.vents)
        self.assertEqual(len(rows), 27)
        self.assertEqual(sum(r["reference"]["in_scope"] for r in rows), 9)
        expected = dict(incident=27, bay=23, range=21, aim=18, privacy=15, fresh=9, margin=3)
        for k, n in expected.items():
            self.assertEqual(sum(r["decisions"][k] for r in rows), n)
        wrong = [r for r in rows if r["case"] == "other vent"]
        self.assertEqual(len(wrong), 6)
        self.assertEqual(sum(r["decisions"]["bay"] for r in wrong), 2)
        self.assertFalse(any(r["decisions"]["range"] for r in wrong))
        outside = [r for r in rows if not r["reference"]["in_scope"]]
        self.assertEqual(sum(r["decisions"]["fresh"] for r in outside), 3)
        self.assertFalse(any(r["decisions"]["margin"] for r in outside))

    def test_recent_reports_at_different_angles(self):
        rows = h.evaluate(self.vents)
        self.assertLess(radians(2) / h.REPORT_AGE, h.MOTION["hard_limit_omega_rad_s"])
        for v in self.vents:
            aligned, still, moved = [r for r in rows if r["case"] in
                                     ("on target", "edge, unchanged", "edge, turned")
                                     and r["grant"]["resource"] == v.name]
            self.assertEqual(still["local"], moved["local"])
            self.assertEqual(aligned["local"]["pose"]["observed_s"], moved["local"]["pose"]["observed_s"])
            self.assertTrue(aligned["decisions"]["margin"])
            self.assertEqual(still["reference"]["angle_deg"], 14)
            self.assertEqual(moved["reference"]["angle_deg"], 16)
            for r in (still, moved):
                self.assertTrue(r["decisions"]["fresh"])
                self.assertFalse(r["decisions"]["margin"])
        self.assertTrue(h.motion_margin(0.30, 14, 0))
        self.assertTrue(h.motion_margin(0.30, 2, 0.25))
        self.assertFalse(h.motion_margin(0.30, 3, 0.25))
        self.assertFalse(h.motion_margin(0.39, 0, 0.25))
        self.assertFalse(h.motion_margin(0.21, 0, 0.25))
        self.assertFalse(h.motion_margin(0.30, 0, -1))
        self.assertFalse(h.motion_margin(0.30, 0, 1))

    def test_distinct_operations_and_local_interlocks(self):
        for op, obj, keys in [
            ("cross", "hatch-1", ["hatch-open", "path-clear", "outside-keep-out"]),
            ("contact", "bay5-aft", ["supervised", "operator-confirmed", "worksite-clear", "interlock-ready"]),
            ("release", "frame-1/team-A", ["reviewed-for-recipient"])]:
            grant = h.Grant("operator-agent", op, obj)
            facts = dict.fromkeys(keys, True)
            def check(g=grant, state=self.state, facts=facts):
                return h.other_action(g, "operator-agent", op, obj, state, facts)
            self.assertTrue(check())
            self.assertFalse(check(g=replace(grant, operation="record")))
            self.assertFalse(check(g=replace(grant, resource="different")))
            self.assertFalse(check(state=replace(self.state, stopped=True)))
            for k in keys:
                self.assertFalse(check(facts={**facts, k:False}))
                self.assertFalse(check(facts={a:b for a, b in facts.items() if a != k}))
        self.assertFalse(h.other_action(h.Grant("a","other","o"), "a", "other", "o", self.state, {}))
