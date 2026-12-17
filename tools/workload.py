"""Construct paired request schedules. Only delivered local events enter the service."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path

from eda_records import DESIGN, EXTENSION, save, sha
from pilot_replay import deviations, split_segments
from prepare_traces import ROOT

STUDY = json.loads(DESIGN.read_text())
MISSIONS = [STUDY["development"], *STUDY["holdout"], *json.loads(EXTENSION.read_text())["windows"]]
LOCK = ROOT / "data/design-lock.json"
OUT = ROOT / "outputs/study"
PRINCIPAL = "net1.node1"
OP = "start-recording"
ORDER = {name:i for i, name in enumerate(("reset_alarm", "close", "open", "grant", "withdraw", "submit", "execute"))}


def trace(mission):
    folder = "pilot" if mission in ("RR-1", "RR-3") else "eda"
    return ROOT / "data" / folder / (mission + "_cabin_co2.csv")


def intervals(points, high, low):
    # Include the last opening in local state, even when no closing sample follows.
    armed = False
    start = None
    for t, value in points:
        if value <= low:
            if start is not None:
                yield start, t
            armed, start = True, None
        elif armed and start is None and value >= high:
            start = t
    if start is not None:
        yield start, None


def events(mission, scenario):
    config = STUDY["scenarios"][scenario]
    alarm = {**STUDY["alarm"], **config}
    with trace(mission).open() as stream:
        samples = [(int(datetime.fromisoformat(r["timestamp_utc"].replace("Z", "+00:00")).timestamp()),
                    float(r["cabin_co2_ppm"])) for r in csv.DictReader(stream)]
    origin = samples[0][0]
    segments = split_segments([(t-origin, v) for t,v in samples], alarm["max_gap_s"])
    history, local, requests = [], [], []
    complete = omitted = 0
    for si, seg in enumerate(segments):
        local.append(dict(t=seg[0][0], kind="reset_alarm"))
        points = seg if alarm.get("level") else deviations(seg, alarm["history_s"], alarm["min_history_samples"])
        for ei, (start,end) in enumerate(intervals(points, alarm["open_ppm"], alarm["close_ppm"])):
            inc = f"{mission}/{si}/{ei}"
            gid = "g/" + inc
            opened = dict(t=start, kind="open", incident=inc)
            history.append(opened)
            local.append(opened)
            if end is None:
                continue
            complete += 1
            history.append(dict(t=end, kind="close", incident=inc))
            local.append(dict(t=end+config.get("local_lag",0), kind="close", incident=inc))
            local.append(dict(t=start, kind="grant", incident=inc, grant=gid, principal=PRINCIPAL, operation=OP))
            stop_issuing = end
            ground = STUDY["ground"]
            if ("ground_lag" in config and complete % ground["every_nth_incident"] == 0
                    and start + ground["issue_offset_s"] < end):
                stop_issuing = start + ground["issue_offset_s"]
                history.append(dict(t=stop_issuing, kind="withdraw", incident=inc))
                local.append(dict(t=stop_issuing+config["ground_lag"], kind="withdraw", grant=gid))
            for issued in range(start, stop_issuing, STUDY["issue_every_s"]):
                for delay in STUDY["queue_s"]:
                    at = issued + delay
                    if at > seg[-1][0]:
                        omitted += 1
                        continue
                    request = dict(id=f"{inc}/{issued}/{delay}", grant=gid, incident=inc, operation=OP)
                    local.append(dict(t=issued, kind="submit", request=request, session_until=start+STUDY["session_horizon_s"]))
                    local.append(dict(t=at, kind="execute", id=request["id"]))
                    requests.append(dict(id=request["id"], incident=inc, grant_s=start, issue_s=issued,
                                         execute_s=at, queue_s=delay, age_s=at-start))
    local.sort(key=lambda ev:(ev["t"], ORDER[ev["kind"]]))
    history.sort(key=lambda ev:(ev["t"], ORDER[ev["kind"]]))
    meta = dict(mission=mission, scenario=scenario, origin_unix_s=origin, segments=len(segments),
                complete=complete, omitted=omitted, requests=len(requests), trace_sha256=sha(trace(mission)))
    return meta, local, history, requests


def label(history, requests):
    """Retrospective reference derived from original event times, independent of receiver state and decisions."""
    by_incident = {}
    for event in history:
        by_incident.setdefault(event["incident"], {})[event["kind"]] = event["t"]
    for request in requests:
        facts = by_incident[request["incident"]]
        at = request["execute_s"]
        if not facts["open"] <= request["issue_s"] < min(facts["close"], facts.get("withdraw", float("inf"))):
            raise ValueError("Request outside original authority")
        # Disjoint categories. Local closure takes precedence once both events have happened.
        cause = ("closed" if at >= facts["close"] else
                 "ground" if "withdraw" in facts and at >= facts["withdraw"] else "useful")
        yield {**request, "cause":cause}


def development_lock():
    _, _, hist, reqs = events(STUDY["development"], "primary")
    labelled = list(label(hist, reqs))
    ttl = 1 + max(r["age_s"] for r in labelled if r["cause"] == "useful")
    return dict(design_sha256=sha(DESIGN), development="RR-1", input_sha256=sha(trace("RR-1")),
                criterion=STUDY["selection"], ttl_s=ttl, requests=len(reqs),
                held_out=STUDY["holdout"], randomization="none")


def materialize(mission):
    frozen = json.loads(LOCK.read_text())
    if frozen != development_lock():
        raise ValueError("Development lock differs from RR-1 inputs or method")
    for scenario in STUDY["scenarios"]:
        meta, local, history, reqs = events(mission, scenario)
        folder = OUT / mission / scenario
        ages = {r["age_s"] for r in reqs}
        # Threshold 1 and each observed integer age + 1 exhaust all admission sets for positive TTL.
        meta["ttls"] = sorted({1, frozen["ttl_s"], STUDY["session_horizon_s"], *STUDY["reported_lifetimes_s"],
                               *(age+1 for age in ages if age < STUDY["session_horizon_s"])})
        save(folder / "schedule.json", {"meta":meta, "events":local})
        save(folder / "reference-events.json", history)
        with (folder / "requests.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["id","incident","grant_s","issue_s","execute_s","queue_s","age_s","cause"],lineterminator="\n")
            w.writeheader()
            w.writerows(label(history, reqs))
    print(mission, "workloads ready")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["freeze", "prepare"])
    ap.add_argument("missions", nargs="*")
    args = ap.parse_args()
    if args.stage == "freeze":
        frozen = development_lock()
        if LOCK.exists() and json.loads(LOCK.read_text()) != frozen:
            raise SystemExit("Existing design lock differs")
        save(LOCK, frozen)
        print(json.dumps(frozen))
    else:
        for name in args.missions or MISSIONS:
            materialize(name)
