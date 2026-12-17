"""Project NASA EDA time-point API responses. Compare the entire shared pilot windows."""
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import statistics

from prepare_traces import ROOT

DATA = ROOT / "data/eda"
DESIGN = ROOT / "examples/study.json"
EXTENSION = ROOT / "examples/extension.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def normalize():
    manifest = {"provider": "NASA OSDR Environmental Data App", "reference": "https://visualization.osdr.nasa.gov/eda/api_reference",
                "units": "ppm; ISS CO2 only", "timestamp": "API ISO 8601 UTC; Data Tables Controller_Time_GMT",
                "selection": "RR-1 and RR-3 match the kit windows. RR-5 and RR-6 use the first seven full UTC dates after the first table observation. RR-4 had no time array in the Data Tables payload.",
                "retrieved_utc_date": "2026-12-09", "windows": []}
    extension = json.loads(EXTENSION.read_text())
    manifest["extension_selection"] = extension["selection"]
    windows = {**json.loads(DESIGN.read_text())["windows"], **extension["windows"]}
    for mission, (start, end) in windows.items():
        start += "T00:00:00Z"
        end += "T00:00:00Z"
        url = f"https://visualization.osdr.nasa.gov/eda/api/missions/{mission}/co2/iss/?start={start}&end={end}"
        raw = DATA / "raw" / (mission + ".json")
        records = json.loads(raw.read_bytes())
        selected = [r for r in records if start <= r["time"] < end]
        pairs = [(r["time"], r["co2_iss"]) for r in selected if r["co2_iss"] is not None]
        times = [datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() for t, _ in pairs]
        gaps = [b-a for a, b in zip(times, times[1:])]
        if not gaps or min(gaps) <= 0:
            raise ValueError(f"Insufficient or unordered timestamps in {mission}")
        out = DATA / (mission + "_cabin_co2.csv")
        with out.open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["timestamp_utc", "cabin_co2_ppm"])
            writer.writerows(pairs)
        item = dict(mission=mission, url=url, raw=str(raw.relative_to(ROOT)), raw_sha256=sha(raw),
                    normalized=str(out.relative_to(ROOT)), normalized_sha256=sha(out),
                    utc_interval=[start, end], first=pairs[0][0], last=pairs[-1][0], rows=len(pairs),
                    missing=len(selected)-len(pairs), outside_half_open=len(records)-len(selected),
                    median_interval_s=statistics.median(gaps), max_interval_s=max(gaps),
                    gaps_over_600_s=sum(d > 600 for d in gaps), unique_ppm=len(set(v for _, v in pairs)))
        archived = ROOT / "data/pilot" / out.name
        if archived.exists():
            with archived.open() as f:
                old = {r["timestamp_utc"]:float(r["cabin_co2_ppm"]) for r in csv.DictReader(f)}
            new = dict(pairs)
            common = sorted(old.keys() & new.keys())
            diffs = [abs(old[t]-new[t]) for t in common]
            item["archival_comparison"] = dict(common=len(common), archive_only=len(old)-len(common),
                official_only=len(new)-len(common), exact_ppm=sum(d == 0 for d in diffs), max_abs_diff_ppm=max(diffs),
                examples=[[t, old[t], new[t]] for t in (common[0], common[len(common)//2], common[-1])])
        manifest["windows"].append(item)
    return manifest


if __name__ == "__main__":
    save(DATA / "manifest.json", normalize())
