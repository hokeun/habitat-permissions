"""Verify the archived service run and export the two independent experiments."""

import argparse
import csv
import gzip
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from eda_records import sha, save
from audit_eda_tables import audit
import habitat
import summarize
from summarize import FROZEN, MISSIONS, REPORT, ROOT, read

LABEL = dict(
    session="Session",
    fixed="Fixed lifetime",
    any="Any alarm",
    incident="Named incident",
    cancel="Grant cancellation",
)
SUMMARIES = (
    "by-incident.csv",
    "by-queue.csv",
    "counts.csv",
    "cutoff-comparison.json",
    "eda-table-check.json",
    "latency.csv",
    "periods.csv",
    "pose-decisions.json",
)


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def tex_table(caption, label, columns, head, rows, tag=r"\runTag"):
    row_end = r" \\"
    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            r"\caption{" + caption + ". Run " + tag + ".}",
            r"\label{tab:" + label + "}",
            r"\small",
            r"\setlength{\tabcolsep}{3pt}",
            r"\begin{tabular}{" + columns + "}",
            r"\hline",
            head + row_end,
            r"\hline",
            *[" & ".join(str(x) for x in row) + row_end for row in rows],
            r"\hline",
            r"\end{tabular}",
            r"\end{table}",
            "",
        ]
    )


def render(work, name, env):
    """Render one standalone figure, retaining useful diagnostics on failure."""
    source = name + ".tex"
    shutil.copyfile(ROOT / "tools" / source, work / source)
    process = subprocess.run(
        ["pdflatex", "-halt-on-error", "-interaction=batchmode", source],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
    )
    if process.returncode:
        log = work / (name + ".log")
        message = (
            log.read_text(errors="replace") if log.exists() else process.stdout + process.stderr
        )
        raise RuntimeError(f"Could not render {name}\n{message[-2600:]}")


def physical_exhibits(work, model, vents, env):
    labels = {
        "on target": "On target",
        "other vent": "Other vent",
        "turned": "Turned",
        "crew in view": "Crew in view",
        "old, unchanged": "Old pose, still",
        "old, turned": "Old pose, turned",
        "edge, unchanged": r"$14^\circ$ to $14^\circ$",
        "edge, turned": r"$14^\circ$ to $16^\circ$",
    }
    keys = ("n", "incident", "bay", "range", "aim", "privacy", "fresh", "margin")
    body = [[label, *(model["permitted"][case][k] for k in keys)] for case, label in labels.items()]
    table = tex_table(
        "Permits in the offline vent model. From left to right each check adds one "
        "condition. $I$ checks the incident, $B$ the bay, $R$ range, $A$ aim, $P$ privacy, "
        "$F$ freshness and $M$ a motion margin. $n$ counts constructed cases",
        "pose",
        "lrrrrrrrr",
        r"Case & $n$ & $I$ & $B$ & $R$ & $A$ & $P$ & $F$ & $M$",
        body,
        model["id"],
    )
    locations = {v.name: v for v in vents}
    origin = locations["bay5-aft"].xyz

    def xy(point):
        return f"({point[0] - origin[0]:.6f},{point[1] - origin[1]:.6f})"

    coords = [r"\pdfinfo{/Subject (Offline vent model " + model["id"] + ")}"]
    for name, key in [("bay4-aft", "four"), ("bay5-aft", "aft"), ("bay5-fwd", "forward")]:
        v = locations[name]
        coords += [
            r"\coordinate (" + key + ") at " + xy(v.xyz) + ";",
            r"\coordinate (" + key + "cam) at " + xy(habitat.viewpoint(v).xyz) + ";",
        ]
    coords.append(r"\def\deltaX{" + f"{locations['bay5-fwd'].xyz[0] - origin[0]:.2f}" + "}")
    coords.append(r"\def\deltaY{" + f"{locations['bay4-aft'].xyz[1] - origin[1]:.2f}" + "}")
    (work / "vent-coordinates.tex").write_text("\n".join(coords) + "\n")
    render(work, "vents", env)
    return table


def tradeoff(work, rows, env):
    for policy in ["fixed", "any", "incident"]:
        data = ["u o"]
        for r in rows:
            if (r["mission"], r["scenario"], r["policy"]) != ("RR-3", "primary", policy):
                continue
            pair = f"{100 * int(r['useful_fulfilled']) / int(r['useful']):.7f} {100 * int(r['obsolete_fulfilled']) / int(r['obsolete']):.7f}"
            if pair != data[-1]:
                data.append(pair)
            if policy == "fixed" and int(r["ttl_s"]) == FROZEN:
                (work / "frozen.dat").write_text("u o\n" + pair + "\n")
        (work / (policy + ".dat")).write_text("\n".join(data) + "\n")
    render(work, "tradeoff", env)


def timeline(work, cap, ttl, env):
    """Locate an actual recorded disagreement and recover its reference timeline."""
    path = ROOT / "outputs/study/RR-3/primary"
    schedule = read(path / "schedule.json")
    index = schedule["meta"]["ttls"].index(ttl)
    with gzip.open(cap / "decisions.jsonl.gz", "rt") as stream:
        witness = next(
            r
            for r in map(json.loads, stream)
            if r["mission"] == "RR-3"
            and r["scenario"] == "primary"
            and r["result"]["any"][index] == "1"
            and r["result"]["incident"][index] == "0"
        )
    req = next(r for r in read_csv(path / "requests.csv") if r["id"] == witness["id"])
    origin, end = int(req["grant_s"]), int(req["execute_s"])
    history = read(path / "reference-events.json")
    closed = next(
        e["t"] for e in history if e["kind"] == "close" and e["incident"] == req["incident"]
    )
    reopened = max(e["t"] for e in history if e["kind"] == "open" and closed <= e["t"] <= end)
    values = dict(issueAt=int(req["issue_s"]), closeAt=closed, reopenAt=reopened, releaseAt=end)
    macros = [
        r"\def" + chr(92) + k + "{" + format((v - origin) / 60, "g") + "}"
        for k, v in values.items()
    ]
    (work / "timeline-values.tex").write_text("\n".join(macros) + "\n")
    render(work, "timeline", env)
    return dict(
        mission="RR-3",
        scenario="primary",
        request_id=req["id"],
        ttl_s=ttl,
        grant_s=origin,
        **values,
    )


def primary_table(subset, episodes):
    body = []
    for m in MISSIONS:
        f = subset[m, "primary", "fixed"]
        body.append(
            [
                m,
                episodes[m, "primary"],
                f["useful"],
                f["closed"],
                f["useful_fulfilled"],
                f["closed_fulfilled"],
                subset[m, "primary", "any"]["closed_fulfilled"],
                subset[m, "primary", "incident"]["closed_fulfilled"],
            ]
        )
    return tex_table(
        "Primary replay at the RR-1 lifetime. $U$ and $O$ count useful and obsolete requests. "
        "$U^+$ is common to the three application checks. The last columns give obsolete effects for fixed (F), any (A), and named (I)",
        "primary",
        "lrrrrrrr",
        r"Week & Inc. & $U$ & $O$ & $U^+$ & F & A & I",
        body,
    )


def lifetime_table(cuts):
    body = []
    for m in MISSIONS:
        c = cuts[m]
        if c["full"]:
            best = c["full"]
            hits = best["obsolete_by_policy"]
            body.append(
                [
                    m,
                    best["ttl_s"],
                    hits["fixed"],
                    hits["any"],
                    hits["incident"],
                    f"{c['useful_with_zero_obsolete']}/{best['useful']}",
                ]
            )
        else:
            body.append([m, "--", "--", "--", "--", "--"])
    return tex_table(
        "Shortest fixed lifetime retaining every useful request, selected per week in hindsight. "
        "F, A and I count obsolete effects at that lifetime. The last column gives the most useful work a fixed lifetime can retain with zero obsolete effects",
        "oracle",
        "lrrrrr",
        r"Week & Lifetime (s) & F & A & I & Useful at zero",
        body,
    )


def sensitivity_table(subset, episodes):
    scenarios = {
        "primary": "Primary",
        "shorter": r"Close at $+75$ ppm",
        "longer": r"Close at $-75$ ppm",
        "level": "Absolute levels",
        "local300": "Local lag 300 s",
        "local900": "Local lag 900 s",
        "ground0": "Ground lag 0 s",
        "ground300": "Ground lag 300 s",
        "ground1800": "Ground lag 1800 s",
    }
    body = []
    for s, title in scenarios.items():
        r = subset["RR-3", s, "incident"]

        def cell(k):
            return f"{r[k + '_fulfilled']}/{r[k]}" if int(r[k]) else "--"

        body.append([title, episodes["RR-3", s], cell("useful"), cell("closed"), cell("ground")])
    return tex_table(
        "RR-3 sensitivity at the frozen lifetime. Each fraction gives named-incident effects per eligible cohort. "
        "Ground counts withdrawals while the incident is still open. A dash denotes an empty cohort",
        "sensitivity",
        "lrrrr",
        r"Scenario & Inc. & Useful & Closed & Ground",
        body,
    )


def latency_table(rows):
    body = [
        [
            LABEL[r["policy"]],
            *(
                f"{float(r[k]):.2f}"
                for k in ("decision_median_us", "decision_p95_us", "rtt_median_us", "rtt_p95_us")
            ),
        ]
        for r in rows
    ]
    return tex_table(
        "Local wall-clock latency in microseconds. Decision includes the in-memory recording effect. "
        "Round trip includes the authenticated request and receipt",
        "latency",
        "lrrrr",
        r"Policy & Decision $p_{50}$ & $p_{95}$ & RTT $p_{50}$ & $p_{95}$",
        body,
    )


def export(paper_dir=None):
    """Rebuild from archived evidence before rendering into a temporary directory."""
    summarize.main()
    model, vents = habitat.export(REPORT)
    table_check = audit()
    table_rr7 = table_check["mission_comparisons"]["RR-7"]
    table_fixed = next(
        r for r in table_check["rr7_alternative"]["frozen_rows"] if r["policy"] == "fixed"
    )
    rows = read_csv(REPORT / "counts.csv")
    periods = read_csv(REPORT / "periods.csv")
    lat = read_csv(REPORT / "latency.csv")
    cuts = read(REPORT / "cutoff-comparison.json")["missions"]
    run = read(ROOT / "evidence/selected-run.json")["run_id"]
    cap = ROOT / "evidence" / run
    record = read(cap / "run.json")
    stamp = datetime.strptime(run, "sst-%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)
    tag = stamp.strftime("%H%M%SZ")
    subset = {
        (r["mission"], r["scenario"], r["policy"]): r for r in rows if int(r["ttl_s"]) == FROZEN
    }
    episodes = {(r["mission"], r["scenario"]): r["complete"] for r in periods}
    total = sum(int(r["requests"]) for r in periods)
    primary_total = sum(int(r["requests"]) for r in periods if r["scenario"] == "primary")
    rr3 = subset["RR-3", "primary", "fixed"]
    optimum = cuts["RR-3"]["full"]
    named_timing = next(r for r in lat if r["policy"] == "incident")
    vals = {
        "poseTag": model["id"],
        "tableMismatches": f"{table_rr7['different']:,}",
        "tableMaxDiff": format(table_rr7["max_difference_ppm"], "g"),
        "priorMatches": f"{table_rr7['array_alignment']['by_reading_offset']['-1']['exact']:,}",
        "altTotal": table_fixed["requests"],
        "altFixedClosed": table_fixed["closed_fulfilled"],
        "altClosed": table_fixed["closed"],
        "captureID": run,
        "namedDecisionP": format(float(named_timing["decision_p95_us"]), ".2f"),
        "namedRoundP": format(float(named_timing["rtt_p95_us"]), ".2f"),
        "runTag": tag,
        "fixedTTL": FROZEN,
        "rrUseful": rr3["useful"],
        "rrClosed": rr3["closed"],
        "rrFixedUseful": rr3["useful_fulfilled"],
        "rrFixedClosed": rr3["closed_fulfilled"],
        "rrFullTTL": optimum["ttl_s"],
        "rrFullFixed": optimum["obsolete_by_policy"]["fixed"],
        "rrFullAny": optimum["obsolete_by_policy"]["any"],
        "runReleases": f"{total:,}",
        "primaryN": f"{primary_total:,}",
    }
    values = "".join(
        "\\newcommand{\\" + key + "}{" + str(value) + "}\n" for key, value in vals.items()
    )
    changed = sum(
        1
        for r in read_csv(REPORT / "by-incident.csv")
        if (r["mission"], r["scenario"], r["policy"]) == ("RR-3", "primary", "fixed")
        and int(r["closed_fulfilled"]) > 0
    )
    result = (
        r"At the development lifetime of \fixedTTL{} s, all three application policies completed "
        r"\rrFixedUseful{} of \rrUseful{} still-useful RR-3 requests. Fixed expiration also fulfilled "
        r"\rrFixedClosed{} of \rrClosed{} obsolete requests across "
        + str(changed)
        + f" of {episodes['RR-3', 'primary']} incidents. "
        r"Both alarm checks excluded all of them. Useful effects accounted for "
        + str(rr3["useful_fulfilled"])
        + "/"
        + str(rr3["requests"])
        + " of originally authorized requests."
    )
    env = {
        **os.environ,
        "SOURCE_DATE_EPOCH": str(int(stamp.timestamp())),
        "FORCE_SOURCE_DATE": "1",
        "TZ": "UTC",
    }
    exports = {
        "space_values.tex": values,
        "primary.tex": primary_table(subset, episodes),
        "lifetimes.tex": lifetime_table(cuts),
        "sensitivity.tex": sensitivity_table(subset, episodes),
        "latency.tex": latency_table(lat),
        "space_results.tex": result + "\n",
    }
    with tempfile.TemporaryDirectory(dir=REPORT) as temp:
        work = Path(temp)
        (work / "capture-id.tex").write_text(r"\pdfinfo{/Subject (SST capture " + run + ")}")
        tradeoff(work, rows, env)
        witness = timeline(work, cap, optimum["ttl_s"], env)
        exports["pose.tex"] = physical_exhibits(work, model, vents, env)
        for name, content in exports.items():
            (work / name).write_text(content)
        products = [*exports, "tradeoff.pdf", "timeline.pdf", "vents.pdf"]
        source_files = [
            ROOT / "tools" / name
            for name in (
                "export_paper.py",
                "summarize.py",
                "tradeoff.tex",
                "timeline.tex",
                "audit_eda_tables.py",
                "table_replay.js",
                "habitat.py",
                "vents.tex",
                "check_results.py",
            )
        ]
        manifest = dict(
            run_id=run,
            timeline_witness=witness,
            offline_vent_model=model,
            official_table_check={
                "url": table_check["source"],
                "page_sha256": table_check["page_sha256"],
                "extract": table_check["input"],
                "extract_sha256": table_check["input_sha256"],
                "gzip_sha256": table_check["gzip_sha256"],
                "RR-7": table_rr7,
                "alternative_schedule_sha256": table_check["rr7_alternative"]["schedule_sha256"],
            },
            short_caption_id=tag,
            design=read(ROOT / "data/design-lock.json"),
            extension=read(ROOT / "examples/extension.json"),
            upstream_sst=record["upstream"],
            code_sha256={
                **record["code"],
                **{str(p.relative_to(ROOT)): sha(p) for p in source_files},
            },
            data_manifests={
                str(p.relative_to(ROOT)): sha(p)
                for p in [ROOT / "data/pilot/manifest.json", ROOT / "data/eda/manifest.json"]
            },
            inputs=[
                {
                    k: v
                    for k, v in x.items()
                    if k in ["mission", "normalized_sha256", "raw_sha256", "url", "utc_interval"]
                }
                for x in read(ROOT / "data/eda/manifest.json")["windows"]
            ],
            raw_capture={"manifest_sha256": sha(cap / "run.json"), **record["files"]},
            summary_sha256={name: sha(REPORT / name) for name in SUMMARIES},
            products_sha256={p: sha(work / p) for p in products},
        )
        save(work / "manifest.json", manifest)
        destinations = [REPORT / "paper"]
        if paper_dir is not None:
            destinations.append(paper_dir)
        for dest in destinations:
            dest.mkdir(parents=True, exist_ok=True)
            for name in [*products, "manifest.json"]:
                shutil.copyfile(work / name, dest / name)
            print(f"Exported {run} and {model['id']} to {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--paper-dir", type=Path, help="Also copy exhibits into this manuscript directory"
    )
    export(parser.parse_args().paper_dir)
