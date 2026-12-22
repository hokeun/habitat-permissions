"""Verify the captured responses and join them to independently labelled requests."""

from collections import Counter, defaultdict
import csv
import gzip
import json
import math
import statistics

from eda_records import normalize, save, sha
from live_study import code_hashes
from workload import LOCK, MISSIONS, OUT, ROOT, STUDY, materialize

POLICIES = ("session", "fixed", "any", "incident", "cancel")
CAUSES = ("useful", "closed", "ground")
FROZEN = json.loads(LOCK.read_text())["ttl_s"]
REPORT = ROOT / "outputs/results"


def read(path):
    return json.loads(path.read_text())


def table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def verify(ok, message):
    if not ok:
        raise ValueError(message)


def verify_decisions(schedule, raw):
    """Cross-check the live outcomes with the delivered service inputs alone."""
    current = None
    grants, withdrawn, requests = {}, set(), {}
    ttls = schedule["meta"]["ttls"]
    effects = 0
    for e in schedule["events"]:
        kind = e["kind"]
        if kind == "open":
            current = e["incident"]
        elif kind == "reset_alarm" or (kind == "close" and e["incident"] == current):
            current = None
        elif kind == "grant":
            grants[e["grant"]] = e
        elif kind == "withdraw":
            withdrawn.add(e["grant"])
        elif kind == "submit":
            requests[e["request"]["id"]] = (e["request"], e["session_until"])
        elif kind == "execute":
            rid, at = e["id"], e["t"]
            req, until = requests.pop(rid)
            grant = grants[req["grant"]]
            same = current == grant["incident"]
            valid = (
                at < until
                and req["grant"] not in withdrawn
                and req["incident"] == grant["incident"]
                and req["operation"] == grant["operation"]
                and grant["principal"] == "net1.node1"
            )
            fixed = "".join("1" if valid and at < grant["t"] + ttl else "0" for ttl in ttls)
            no = "0" * len(ttls)
            expected = dict(
                session=str(int(at < until)) * len(ttls),
                fixed=fixed,
                any=fixed if current is not None else no,
                incident=fixed if same else no,
                cancel=fixed if same else no,
            )
            verify(raw[rid] == expected, f"Live decision differs at {rid}")
            effects += sum(bits.count("1") for bits in raw[rid].values())
    verify(not requests, "Pending requests at end of replay")
    return effects


def fraction(num, den):
    return round(num / den, 9) if den else ""


def count_row(labels, accepted):
    u, c, g = (labels[k] for k in CAUSES)
    a, b, d = (accepted[k] for k in CAUSES)
    return dict(
        requests=u + c + g,
        useful=u,
        useful_fulfilled=a,
        closed=c,
        closed_fulfilled=b,
        ground=g,
        ground_fulfilled=d,
        obsolete=c + g,
        obsolete_fulfilled=b + d,
        useful_fraction=fraction(a, u),
        obsolete_fraction=fraction(b + d, c + g),
        overall_useful_fraction=fraction(a, u + c + g),
    )


def matched_cutoffs(rows, requests):
    fixed = [x for x in rows if x["policy"] == "fixed"]
    frozen = next(x for x in fixed if x["ttl_s"] == FROZEN)
    useful = sorted((int(r["age_s"]), r["id"]) for r in requests if r["cause"] == "useful")
    obsolete = sorted((int(r["age_s"]), r["id"]) for r in requests if r["cause"] != "useful")
    all_pairs = len(useful) * len(obsolete)
    pairs = sum(o[0] <= u[0] for o in obsolete for u in useful)
    info = dict(
        age_overlap_pairs=pairs,
        all_pairs=all_pairs,
        equal_age_pairs=sum(o[0] == u[0] for o in obsolete for u in useful),
        shortest_obsolete=obsolete[0] if obsolete else None,
        longest_useful=useful[-1] if useful else None,
    )
    if not useful:
        return {**info, "full": None, "matched": None, "useful_with_zero_obsolete": None}
    for key, target in (("full", len(useful)), ("matched", frozen["useful_fulfilled"])):
        candidates = [x for x in fixed if x["useful_fulfilled"] >= target]
        if not candidates:
            info[key] = None
            continue
        best = min(candidates, key=lambda x: (x["obsolete_fulfilled"], x["ttl_s"]))
        at_ttl = {x["policy"]: x["obsolete_fulfilled"] for x in rows if x["ttl_s"] == best["ttl_s"]}
        info[key] = dict(
            ttl_s=best["ttl_s"], useful=best["useful_fulfilled"], obsolete_by_policy=at_ttl
        )
    info["useful_with_zero_obsolete"] = max(
        (x["useful_fulfilled"] for x in fixed if not x["obsolete_fulfilled"]), default=None
    )
    return info


def summarize_latency(path):
    with path.open() as f:
        raw = list(csv.DictReader(f))
    design = STUDY["benchmark"]
    out = []
    for p in POLICIES:
        group = [r for r in raw if r["policy"] == p]
        warm = sum(int(r["warmup"]) for r in group)
        n = len(group) - warm
        verify(
            n == design["batches"] * design["samples_per_arm_per_batch"]
            and warm == design["batches"] * design["warmup_per_arm_per_batch"],
            "Missing timing samples",
        )
        row = dict(policy=p, n=n, warmup=warm)
        for name in ["decision", "rtt"]:
            samples = sorted(int(r[name + "_ns"]) / 1000 for r in group if r["warmup"] == "0")
            row[name + "_median_us"] = round(statistics.median(samples), 4)
            row[name + "_p95_us"] = samples[math.ceil(0.95 * n) - 1]
        out.append(row)
    return out


def main():
    selected = read(ROOT / "evidence/selected-run.json")
    run_id = selected["run_id"]
    cap = ROOT / "evidence" / selected["directory"]
    record = read(cap / "run.json")
    verify(
        record["run_id"] == run_id and record["code"] == code_hashes(), "Capture source mismatch"
    )
    verify(
        all(sha(cap / name) == digest for name, digest in record["files"].items()),
        "Raw capture hash mismatch",
    )
    verify(
        read(ROOT / "data/eda/manifest.json") == normalize(), "Official source/projection mismatch"
    )
    for mission in MISSIONS:
        materialize(mission)
    raw = defaultdict(dict)
    with gzip.open(cap / "decisions.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            group = raw[r["mission"], r["scenario"]]
            verify(r["id"] not in group, "Duplicate live decision")
            group[r["id"]] = r["result"]
    scheduled = {(r["mission"], r["scenario"]): r for r in read(cap / "schedules.json")}
    expected = {(m, s) for m in MISSIONS for s in STUDY["scenarios"]}
    verify(set(scheduled) == expected and raw.keys() <= expected, "Unexpected or missing schedules")
    REPORT.mkdir(parents=True, exist_ok=True)
    counts, strata, queues, comparisons, metadata = [], [], [], {}, []
    for m in MISSIONS:
        for s in STUDY["scenarios"]:
            folder = OUT / m / s
            sc = read(folder / "schedule.json")
            meta = sc["meta"]
            receipt = scheduled[m, s]
            verify(
                sha(folder / "schedule.json") == receipt["schedule_sha256"],
                "Delivered schedule differs",
            )
            with (folder / "requests.csv").open() as f:
                req = list(csv.DictReader(f))
            decisions = raw[m, s]
            verify(
                len(req) == len(decisions) == receipt["requests"] == meta["requests"]
                and {r["id"] for r in req} == set(decisions),
                "Missing request or decision",
            )
            verify(verify_decisions(sc, decisions) == receipt["effects"], "Effect journal mismatch")
            labels = Counter(r["cause"] for r in req)
            base = dict(run_id=run_id, mission=m, scenario=s)
            metadata.append(
                {
                    **base,
                    **{
                        k: meta[k]
                        for k in ["complete", "segments", "omitted", "requests", "trace_sha256"]
                    },
                }
            )
            sweep = []
            for policy in POLICIES:
                by_ttl = [Counter() for _ in meta["ttls"]]
                for r in req:
                    for i, bit in enumerate(decisions[r["id"]][policy]):
                        if bit == "1":
                            by_ttl[i][r["cause"]] += 1
                for ttl, accepted in zip(meta["ttls"], by_ttl):
                    sweep.append(
                        {**base, "ttl_s": ttl, "policy": policy, **count_row(labels, accepted)}
                    )
            counts.extend(sweep)
            i = meta["ttls"].index(FROZEN)
            for field, output in [("incident", strata), ("queue_s", queues)]:
                groups = defaultdict(list)
                for r in req:
                    groups[r[field]].append(r)
                values = (
                    sorted(groups) if field == "incident" else [str(q) for q in STUDY["queue_s"]]
                )
                for v in values:
                    cases = groups[v]
                    group_labels = Counter(r["cause"] for r in cases)
                    for policy in POLICIES:
                        accepted = Counter(
                            r["cause"] for r in cases if decisions[r["id"]][policy][i] == "1"
                        )
                        output.append(
                            {
                                **base,
                                field: v,
                                "ttl_s": FROZEN,
                                "policy": policy,
                                **count_row(group_labels, accepted),
                            }
                        )
            if s == "primary":
                comparisons[m] = matched_cutoffs(sweep, req)
    table(REPORT / "counts.csv", counts)
    table(REPORT / "by-incident.csv", strata)
    table(REPORT / "by-queue.csv", queues)
    table(REPORT / "periods.csv", metadata)
    table(
        REPORT / "latency.csv",
        [{"run_id": run_id, **r} for r in summarize_latency(cap / "latency.csv")],
    )
    save(REPORT / "cutoff-comparison.json", {"run_id": run_id, "missions": comparisons})
    print(
        "Verified",
        sum(len(g) for g in raw.values()),
        "captured request releases in",
        len(scheduled),
        "schedules",
    )
    return cap, record


if __name__ == "__main__":
    main()
