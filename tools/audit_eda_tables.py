"""Compare official Data Tables to the API and replay the alternate RR-7 cabin series."""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from eda_records import DATA, save, sha
from summarize import (
    FROZEN,
    POLICIES,
    REPORT,
    ROOT,
    read,
    verify_decisions,
    matched_cutoffs,
    count_row,
)
from collections import Counter

TABLES = DATA / "raw/data_tables_co2.json.gz"
TABLES_HASH = "89e975804711f5b472932479294c28e39ceda6eaa6e0c9659828c77ff63636a4"
PAGE_HASH = "eb5c102fd54f37a124fe166b34f7805301162550780b7c4589bea043c8428a1d"
FIELDS = ("time_", "co2_iss_", "co2_ground_")


def value(cell):
    # EDA's render_table uses two decimal places and shows blank for false or absent cells.
    if cell in (None, "", 0, "NA"):
        return None
    return round(float(cell), 2)


def verify_page(path):
    """Check the public numeric extract against an optional original page capture."""
    page = gzip.decompress(path.read_bytes())
    if hashlib.sha256(page).hexdigest() != PAGE_HASH:
        raise ValueError("Data Tables snapshot differs")
    script = re.search(
        rb'<script id="data" type="application/json">(.*?)</script>', page, re.DOTALL
    )
    arrays = json.loads(json.loads(script.group(1))["telemetry_data"])
    keys = [k + w["mission"] for w in read(DATA / "manifest.json")["windows"] for k in FIELDS]
    payload = json.dumps({k: arrays[k] for k in keys}, separators=(",", ":"), sort_keys=True,
                         allow_nan=False).encode()
    if payload != gzip.decompress(TABLES.read_bytes()):
        raise ValueError("Data Tables extract differs from the archived arrays")


def source_comparison():
    payload = gzip.decompress(TABLES.read_bytes())
    if hashlib.sha256(payload).hexdigest() != TABLES_HASH:
        raise ValueError("Data Tables extract differs")
    arrays = json.loads(payload)
    report = {}
    for w in read(DATA / "manifest.json")["windows"]:
        m = w["mission"]
        start, end = w["utc_interval"]
        times, readings, controls = (arrays[k + m] for k in FIELDS)
        cabin, ground, indices = {}, {}, {}
        # The portal displays values by array index. Preserve its order during the check.
        for i, timestamp in enumerate(times):
            utc = timestamp.replace(" ", "T") + ":00Z"
            if start <= utc < end:
                iss = readings[i]
                if value(iss) is not None:
                    if utc in cabin:
                        raise ValueError("Duplicate table cabin timestamp")
                    cabin[utc] = value(iss)
                    indices[utc] = i
                ground[utc] = value(controls[i])
        api = {
            r["time"]: r["co2_iss"]
            for r in read(ROOT / w["raw"])
            if start <= r["time"] < end and r["co2_iss"] is not None
        }
        common = sorted(api.keys() & cabin.keys())
        differing = [t for t in common if api[t] != cabin[t]]
        examples = [common[0], differing[0] if differing else common[len(common) // 2], common[-1]]
        report[m] = dict(
            common=len(common),
            api_only=len(api) - len(common),
            table_only=len(cabin) - len(common),
            exact=len(common) - len(differing),
            different=len(differing),
            max_difference_ppm=max(abs(api[t] - cabin[t]) for t in common),
            examples=[
                dict(utc=t, api_iss=api[t], table_iss=cabin[t], table_ground=ground[t])
                for t in examples
            ],
        )
        if m == "RR-7":
            # Diagnostic only. Neither replay uses shifted readings. Index before sorting,
            # since array order can differ from chronological order across a day boundary.
            offsets = {}
            for delta in (-1, 0, 1):
                pairs = [(api[t], value(readings[indices[t] + delta])) for t in common
                         if 0 <= indices[t] + delta < len(readings)]
                offsets[str(delta)] = dict(compared=len(pairs), exact=sum(a == b for a, b in pairs))
            report[m]["array_alignment"] = dict(
                timestamp_count=len(times), iss_count=len(readings), ground_count=len(controls),
                by_reading_offset=offsets,
            )
            with (DATA / "RR-7_table_cabin_co2.csv").open("w", newline="") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(["timestamp_utc", "cabin_co2_ppm"])
                writer.writerows(sorted(cabin.items()))
    return report


def alternative():
    # Run the unmodified, frozen workload generator in isolation with only the RR-7 input replaced.
    with tempfile.TemporaryDirectory() as temp:
        clone = Path(temp)
        for d in ("tools", "examples", "data/pilot", "data/eda"):
            (clone / d).mkdir(parents=True)
        files = [
            "examples/study.json",
            "examples/extension.json",
            "data/design-lock.json",
            "data/pilot/RR-1_cabin_co2.csv",
        ]
        for mod in (
            "workload",
            "eda_records",
            "pilot_replay",
            "plot_tradeoff",
            "reference_model",
            "prepare_traces",
        ):
            files.append("tools/" + mod + ".py")
        for file in files:
            shutil.copyfile(ROOT / file, clone / file)
        source = DATA / "RR-7_table_cabin_co2.csv"
        shutil.copyfile(source, clone / "data/eda/RR-7_cabin_co2.csv")
        subprocess.run(
            [sys.executable, "-B", str(clone / "tools/workload.py"), "prepare", "RR-7"],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        alt = clone / "outputs/study/RR-7/primary"
        delivered = alt / "schedule.json"
        schedule = read(delivered)
        process = subprocess.run(
            ["node", str(ROOT / "tools/table_replay.js"), str(delivered)],
            check=True,
            capture_output=True,
        )
        raw = {r["id"]: r["result"] for r in map(json.loads, process.stdout.splitlines())}
        effects = verify_decisions(schedule, raw)
        with (alt / "requests.csv").open() as f:
            reqs = list(csv.DictReader(f))
        if len(raw) != len(reqs):
            raise ValueError("Incomplete alternative capture")
        labels = Counter(r["cause"] for r in reqs)
        rows = []
        for p in POLICIES:
            for i, ttl in enumerate(schedule["meta"]["ttls"]):
                hits = Counter(r["cause"] for r in reqs if raw[r["id"]][p][i] == "1")
                rows.append(dict(policy=p, ttl_s=ttl, **count_row(labels, hits)))
        out = ROOT / "outputs/table-check"
        out.mkdir(parents=True, exist_ok=True)
        for f in alt.iterdir():
            shutil.copyfile(f, out / f.name)
        with (out / "decisions.jsonl.gz").open("wb") as f:
            with gzip.GzipFile(fileobj=f, mode="wb", filename="", mtime=0) as stream:
                stream.write(process.stdout)
        return dict(
            mechanism="Node in-process recording service, primary RR-7 nominal schedule, no SST or timing",
            projection_sha256=sha(source),
            schedule_sha256=sha(delivered),
            decisions_sha256=sha(out / "decisions.jsonl.gz"),
            effects=effects,
            incidents=schedule["meta"]["complete"],
            frozen_rows=[x for x in rows if x["ttl_s"] == FROZEN],
            cutoffs=matched_cutoffs(rows, reqs),
        )


def audit():
    report = dict(
        source="https://visualization.osdr.nasa.gov/eda/data_tables",
        date="2026-12-09",
        page_sha256=PAGE_HASH,
        input=str(TABLES.relative_to(ROOT)),
        input_sha256=TABLES_HASH,
        gzip_sha256=sha(TABLES),
        mission_comparisons=source_comparison(),
        rr7_alternative=alternative(),
    )
    REPORT.mkdir(parents=True, exist_ok=True)
    save(REPORT / "eda-table-check.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-page", type=Path, help="Also compare with the original gzipped HTML")
    args = parser.parse_args()
    if args.verify_page:
        verify_page(args.verify_page)
        print("Verified the Data Tables extract against the original page.")
    comparison = audit()
    print("RR-7 table source", comparison["mission_comparisons"]["RR-7"])
    print("RR-7 alternative", comparison["rr7_alternative"]["frozen_rows"])
