"""Check the reported contrasts independently of TeX and the table formatter."""

import csv
import json
from pathlib import Path

from eda_records import sha

RESULTS = Path(__file__).resolve().parents[1] / "outputs/results"


def expect(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: found {actual!r}, expected {expected!r}")


def check(results=RESULTS):
    exhibits = results / "paper"
    manifest = json.loads((exhibits / "manifest.json").read_text())
    for key, folder in (("summary_sha256", results), ("products_sha256", exhibits)):
        for name, digest in manifest[key].items():
            expect(name, sha(folder / name), digest)

    with (results / "counts.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    primary = [
        row
        for row in rows
        if row["scenario"] == "primary" and row["policy"] == "fixed" and row["ttl_s"] == "3901"
    ]
    expect("primary weeks", len(primary), 6)
    expect("primary requests", sum(int(r["requests"]) for r in primary), 1393)
    rr3 = [row for row in rows if row["mission"] == "RR-3" and row["scenario"] == "primary"]
    best = min(
        int(r["ttl_s"])
        for r in rr3
        if r["policy"] == "fixed" and r["useful_fulfilled"] == r["useful"]
    )
    expect("RR-3 minimum lifetime at full completion", best, 6601)
    for ttl, useful, obsolete in [(3901, 256, [42, 0, 0]), (best, 280, [84, 6, 0])]:
        cells = {r["policy"]: r for r in rr3 if int(r["ttl_s"]) == ttl}
        for policy, count in zip(("fixed", "any", "incident"), obsolete):
            row = cells[policy]
            fields = ("useful_fulfilled", "useful", "obsolete_fulfilled", "obsolete")
            expect(f"RR-3 {policy} {ttl}", [int(row[k]) for k in fields], [useful, 280, count, 95])
    rr6 = [
        int(r["ttl_s"])
        for r in rows
        if (r["mission"], r["scenario"], r["policy"]) == ("RR-6", "primary", "fixed")
        and r["useful_fulfilled"] == "15"
        and r["obsolete_fulfilled"] == "0"
    ]
    expect("RR-6 shortest separating lifetime", min(rr6), 3001)
    ground = [
        r
        for r in rows
        if (r["mission"], r["scenario"], r["ttl_s"]) == ("RR-3", "ground1800", "3901")
        and r["policy"] in ("fixed", "any", "incident")
    ]
    expect(
        "ground-only withdrawals",
        [(r["ground_fulfilled"], r["ground"]) for r in ground],
        [("13", "15")] * 3,
    )

    model = json.loads((results / "pose-decisions.json").read_text())
    expect("model ID", model["id"], manifest["offline_vent_model"]["id"])
    cases = model["cases"]
    for scope, totals in [(True, (9, 6, 3)), (False, (18, 3, 0))]:
        group = [r for r in cases if r["reference"]["in_scope"] is scope]
        permits = tuple(sum(r["decisions"][p] for r in group) for p in ("fresh", "margin"))
        expect(f"camera in scope={scope}", (len(group), *permits), totals)
    print("Verified exhibit hashes, RR-3 contrasts, RR-6 separation, withdrawals and camera cases.")


if __name__ == "__main__":
    check()
