"""Independent, offline authorization examples. No robot, sensor, or SST calls."""
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from math import acos, asin, cos, degrees, dist, hypot, isclose, isfinite, radians, sin
from pathlib import Path
from typing import Optional

from eda_records import ROOT, save, sha

DATA = ROOT / "data/isaac"
MANIFEST = DATA / "manifest.json"
NOW = 30  # seconds since issue, simulated
MAX_AGE = 1
REPORT_AGE = 0.25
PLANNING = json.loads(MANIFEST.read_text())["planning_inputs"]
INSPECTION = PLANNING["inspection"]["values"]
MOTION = PLANNING["motion"]["values"]
RANGE_M = (INSPECTION["min_distance_m"], INSPECTION["max_distance_m"])
NOMINAL_M = INSPECTION["target_distance_m"]
HALF_ANGLE_DEG = INSPECTION["max_angle_deg"]
TURN_DEG = 30


@dataclass(frozen=True)
class Vent:
    name: str
    bay: str
    xyz: tuple
    pitch: float
    yaw: float


def targets(folder=DATA):
    """Verify all bytes before parsing the three ISAAC14 target frames."""
    vents = []
    for f in json.loads((folder / "manifest.json").read_text())["files"]:
        p = folder / Path(f["path"]).name
        if sha(p) != f["sha256"]:
            raise ValueError(f"ISAAC input hash mismatch for {p.name}")
        if p.name == "LICENSE":
            continue
        _, bay, side, _ = p.stem.split("_")
        header, row = p.read_text().splitlines()
        if header != "# x y z roll pitch yaw":
            raise ValueError(f"Unknown pose format for {p.name}")
        x, y, z, _, pitch, yaw = map(float, row.split())
        vents.append(Vent(bay + "-" + side, bay, (x, y, z), pitch, yaw))
    if {v.name for v in vents} != {"bay4-aft", "bay5-aft", "bay5-fwd"} or len(vents) != 3:
        raise ValueError("Unexpected ISAAC14 vent set")
    return vents


@dataclass(frozen=True)
class Pose:
    bay: str
    xyz: tuple
    axis: tuple
    observed_s: Optional[float]
    source: str = "localizer"


def viewpoint(vent, observed_s=NOW, turn_deg=0):
    # Our idealization uses the rotated local +x axis. Roll leaves this axis fixed.
    pitch, yaw = radians(vent.pitch), radians(vent.yaw)
    direction = (cos(pitch)*cos(yaw), cos(pitch)*sin(yaw), -sin(pitch))
    center = tuple(x - NOMINAL_M*d for x, d in zip(vent.xyz, direction))
    # Turn in the plane of the viewing direction and the transverse unit vector.
    transverse = (-sin(yaw), cos(yaw), 0.)
    a = radians(turn_deg)
    axis = tuple(cos(a)*d + sin(a)*s for d, s in zip(direction, transverse))
    return Pose(vent.bay, center, axis, observed_s)


def geometry(vent, pose):
    if (len(pose.xyz) != 3 or len(pose.axis) != 3
            or not all(isfinite(x) for x in (*pose.xyz, *pose.axis))):
        return None, None
    toward = tuple(x - p for x, p in zip(vent.xyz, pose.xyz))
    distance = dist(vent.xyz, pose.xyz)
    norm = hypot(*pose.axis)
    if not distance or not norm or not isfinite(norm*distance):
        return distance, None
    dot = sum(a*b for a, b in zip(toward, pose.axis)) / (norm*distance)
    return distance, degrees(acos(max(-1., min(1., dot))))


def at_most(value, limit):
    # Resolve numerical roundoff at inclusive geometric boundaries (metres or degrees).
    return value <= limit or isclose(value, limit, rel_tol=0, abs_tol=1e-12)


def motion_margin(distance, angle_deg, age):
    """Sufficient for a static point target, exact pose and bounded camera motion."""
    if age < 0 or not isfinite(age):
        return False
    drift = MOTION["hard_limit_vel_m_s"] * age
    if not (at_most(RANGE_M[0], distance - drift) and at_most(distance + drift, RANGE_M[1])):
        return False
    # A ball of possible centers subtends this half angle at the target.
    sweep = asin(drift/distance) + MOTION["hard_limit_omega_rad_s"] * age
    return at_most(angle_deg + degrees(sweep), HALF_ANGLE_DEG)


@dataclass(frozen=True)
class Grant:
    principal: str
    operation: str
    resource: str
    incident: str = "A"
    issued_s: int = 0
    expires_s: int = 60


@dataclass(frozen=True)
class State:
    """Local snapshot. Only the simulated recorder sees pose and privacy readings."""
    now: int = NOW
    open_incident: str = "A"
    human_enabled: bool = True
    stopped: bool = False
    withdrawn: bool = False
    pose: Optional[Pose] = None
    view_clear: Optional[bool] = None
    privacy_time: Optional[float] = None
    privacy_source: str = "privacy-monitor"


# These Boolean facts model current, trusted assertions for the named resource.
# A missing, stale or indeterminate assertion is represented by an absent fact.
REQUIRED = {
    "cross": ("hatch-open", "path-clear", "outside-keep-out"),
    "release": ("reviewed-for-recipient",),
    "contact": ("supervised", "operator-confirmed", "worksite-clear", "interlock-ready"),
}


def authorized(grant, principal, operation, resource, state):
    return (state.human_enabled is True and state.stopped is False and state.withdrawn is False
            and grant.issued_s <= state.now < grant.expires_s
            and bool(grant.incident) and state.open_incident == grant.incident
            and (principal, operation, resource) == (grant.principal, grant.operation, grant.resource))


def other_action(grant, principal, operation, resource, state, facts):
    return (operation in REQUIRED and authorized(grant, principal, operation, resource, state)
            and all(facts.get(key) is True for key in REQUIRED[operation]))


def recording_checks(grant, principal, vent, state, max_age=MAX_AGE):
    """Cumulative policies. Inputs exclude the evaluator's actual pose and scenario labels."""
    active = authorized(grant, principal, "record", vent.name, state)
    p = state.pose
    bay = active and p is not None and p.source == "localizer" and p.bay == vent.bay
    distance, angle = geometry(vent, p) if bay else (None, None)
    near = (bay and distance is not None and at_most(RANGE_M[0], distance)
            and at_most(distance, RANGE_M[1]))
    aimed = near and angle is not None and at_most(angle, HALF_ANGLE_DEG)
    private = aimed and state.privacy_source == "privacy-monitor" and state.view_clear is True
    fresh = (private and state.privacy_time is not None and p.observed_s is not None
             and 0 <= state.now - p.observed_s <= max_age
             and 0 <= state.now - state.privacy_time <= max_age)
    margin = fresh and motion_margin(distance, angle, state.now - p.observed_s)
    return dict(incident=active, bay=bay, range=near, aim=aimed, privacy=private,
                fresh=fresh, margin=margin)


def cases(vents):
    # For each authorized vent use all nominal positions, then change one condition
    # at a time. Ground truth is assigned by construction, outside the decision path.
    for v in vents:
        grant = Grant("inspector", "record", v.name)
        current = viewpoint(v)
        report = NOW - REPORT_AGE
        ok = State(pose=viewpoint(v, report), view_clear=True, privacy_time=NOW)
        yield "on target", True, grant, v, ok, current
        for other in vents:
            if v != other:
                actual = viewpoint(other)
                yield "other vent", False, grant, v, replace(ok, pose=viewpoint(other, report)), actual
        turned = viewpoint(v, turn_deg=TURN_DEG)
        yield "turned", False, grant, v, replace(ok, pose=viewpoint(v, report, TURN_DEG)), turned
        yield "crew in view", False, grant, v, replace(ok, view_clear=False), current
        stale = replace(ok, pose=viewpoint(v, observed_s=0))
        yield "old, unchanged", True, grant, v, stale, current
        yield "old, turned", False, grant, v, stale, turned
        edge = replace(ok, pose=viewpoint(v, report, 14))
        yield "edge, unchanged", True, grant, v, edge, viewpoint(v, turn_deg=14)
        yield "edge, turned", False, grant, v, edge, viewpoint(v, turn_deg=16)


def evaluate(vents):
    rows = []
    for label, in_scope, grant, vent, state, actual in cases(vents):
        result = recording_checks(grant, "inspector", vent, state)
        r, angle = geometry(vent, actual)
        rows.append(dict(case=label, grant=asdict(grant), local=asdict(state), decisions=result,
                         reference=dict(in_scope=in_scope, pose=asdict(actual),
                                        distance_m=round(r, 6), angle_deg=round(angle, 6))))
    return rows


def export(report):
    vents = targets()
    hashes = {str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__), MANIFEST)}
    tag = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:10]
    rows = evaluate(vents)
    groups = {}
    for r in rows:
        group = groups.setdefault(r["case"], dict(n=0, **dict.fromkeys(r["decisions"], 0)))
        group["n"] += 1
        for policy, permitted in r["decisions"].items():
            group[policy] += permitted
    parameters = dict(execute_s=NOW, max_age_s=MAX_AGE, recent_age_s=REPORT_AGE, range_m=RANGE_M,
                      nominal_m=NOMINAL_M, half_angle_deg=HALF_ANGLE_DEG, turn_deg=TURN_DEG)
    meta = dict(id="pose-"+tag, evidence="offline model only", sha256=hashes,
                isaac=json.loads(MANIFEST.read_text()), parameters=parameters, permitted=groups)
    save(report / "pose-decisions.json", dict(**meta, cases=rows))
    return meta, vents


if __name__ == "__main__":
    print(json.dumps(export(ROOT / "outputs/results")[0]["permitted"], indent=2))
