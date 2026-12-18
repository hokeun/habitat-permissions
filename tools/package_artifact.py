"""Assemble a deterministic offline research artifact and test the exact archive."""

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from eda_records import ROOT

NAME = "habitat-authorization"
# Only these inputs are eligible for redistribution. Never walk the working tree,
# development captures, dependency checkout, build logs or private study notes.
PUBLIC = {
    "": ".gitattributes .gitignore ARTIFACT.md CITATION.cff LICENSE Makefile Makefile.space README.md",
    "docs": "HABITAT_POLICIES.md PILOT.md SOURCES.md STUDY_PROTOCOL.md",
    "data": "design-lock.json",
    "data/pilot": "manifest.json RR-1_cabin_co2.csv RR-3_cabin_co2.csv",
    "data/eda": "manifest.json",
    "data/eda/raw": "data_tables_co2.json.gz RR-1.json RR-3.json RR-5.json RR-6.json RR-7.json RR-9.json",
    "data/isaac": (
        "manifest.json LICENSE vent_bay4_aft_inspection.txt "
        "vent_bay5_aft_inspection.txt vent_bay5_fwd_inspection.txt"
    ),
    "examples": "cases.csv extension.json level_sensitivity.json pilot.json study.json",
    "evidence": "selected-run.json upstream.json",
    "service": "driver.js recorder.js server.js sst.js",
    "tests": "test_starter.py test_recorder.js test_study.py test_habitat.py",
    "tools": (
        "audit_eda_tables.py check_results.py eda_records.py export_paper.py fetch_eda.py "
        "habitat.py live_study.py local-env.sh package_artifact.py pilot_replay.py plot_tradeoff.py prepare_traces.py "
        "reference_model.py sst_smoke.sh summarize.py table_replay.js timeline.tex tradeoff.tex "
        "vents.tex workload.py"
    ),
}
CAPTURE = (
    "run.json decisions.jsonl.gz environment.json latency.csv lifecycle.json "
    "schedules.json topology.json"
)


def sources():
    selected = json.loads((ROOT / "evidence/selected-run.json").read_text())["run_id"]
    if not re.fullmatch(r"sst-\d{8}T\d{12}Z", selected):
        raise ValueError("Invalid capture identifier")
    entries = {}
    for folder, names in {**PUBLIC, f"evidence/{selected}": CAPTURE}.items():
        for name in names.split():
            path = ROOT / folder / name
            entries[path.relative_to(ROOT).as_posix()] = path
    for path in entries.values():
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f"Expected an ordinary input file: {path}")
    return entries


def write_archive(path):
    sums = []
    with ZipFile(path, "w") as archive:

        def add(name, data):
            info = ZipInfo(f"{NAME}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)

        for name, source in sorted(sources().items()):
            payload = source.read_bytes()
            add(name, payload)
            sums.append(f"{sha256(payload).hexdigest()}  {name}\n")
        add("SHA256SUMS", "".join(sums).encode())


def test_archive(path, work):
    with ZipFile(path) as archive:
        names = {f"{NAME}/{name}" for name in [*sources(), "SHA256SUMS"]}
        if names != set(archive.namelist()) or len(archive.namelist()) != len(names):
            raise ValueError("Unexpected or duplicate archive member")
        archive.extractall(work)
    extracted = work / NAME
    checksums = "".join(
        f"{sha256((extracted / name).read_bytes()).hexdigest()}  {name}\n"
        for name in sorted(sources())
    )
    if (extracted / "SHA256SUMS").read_text() != checksums:
        raise ValueError("Extracted input checksums differ from SHA256SUMS")
    replay = subprocess.run(
        ["make", "reproduce"], cwd=extracted, capture_output=True, text=True, errors="replace"
    )
    if replay.returncode:
        raise RuntimeError(
            f"Standalone replay failed\n{replay.stdout[-2000:]}\n{replay.stderr[-2000:]}"
        )
    if (work / "ieee-space-paper").exists():
        raise ValueError("Standalone replay attempted to create a sibling paper")
    results = Path("outputs/results/paper")
    expected = ROOT / results / "manifest.json"
    if (extracted / results / "manifest.json").read_bytes() != expected.read_bytes():
        raise ValueError("Rebuilt manifest differs from the local study")
    for name in json.loads(expected.read_text())["products_sha256"]:
        if (extracted / results / name).read_bytes() != (ROOT / results / name).read_bytes():
            raise ValueError(f"Rebuilt exhibit differs: {name}")


def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as tmp:
        archive = Path(tmp) / (NAME + ".zip")
        write_archive(archive)
        test_archive(archive, Path(tmp) / "check")
        digest = sha256(archive.read_bytes()).hexdigest()
        archive.replace(dist / archive.name)
        (dist / (archive.name + ".sha256")).write_text(f"{digest}  {archive.name}\n")
    print(f"Reproduced exhibits from dist/{archive.name}  SHA-256 {digest}")


if __name__ == "__main__":
    main()
