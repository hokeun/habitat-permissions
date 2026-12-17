# Context-based authorization for embodied agents in deep-space habitats

The selected run is **sst-20261209T073400307144Z**. A real Java SST Auth, a scripted Node.js diagnostic client and a separate Node.js recording service ran on one machine. Six disjoint ISS cabin CO₂ weeks supplied the background signal. The agent queued requests against simulated grants and incident histories. A successful decision appended an in-memory recording-start record.

A separate [offline model of a robot inspecting a vent](docs/HABITAT_POLICIES.md) uses three published NASA ISAAC targets and planning parameters. It checks location, range, pointing, crew privacy, evidence age and a conservative allowance for camera motion. All poses and crew states are simulated. [The 27 cases](outputs/results/pose-decisions.json) have a distinct model identifier. The historical SST timings cover only the recorder. No robot or camera was connected.

## Reproduce the paper exhibits

From the directory containing both repositories, run the following command.

~~~sh
make -C ieee-space-experiments -f Makefile.space results
~~~

This offline target verifies the telemetry, rebuilds 54 schedules, checks all 13,269 captured releases against local event deliveries, verifies the vent coordinates and evaluates the physical cases. It regenerates three figures, five tables, result text and the hash manifest. It uses the selected timing samples so the reported values are repeatable. Output goes to `outputs/results/` and the paper's `generated/` directory. The software needs Python 3.9 or newer, Node.js for the alternate-source replay, and pdfLaTeX with PGFPlots, standalone, and Times fonts. The workspace-local tools are detected automatically. A normal TeX Live installation also works.

Build the full paper from the exported exhibits with `make -C ieee-space-paper -f Makefile.space paper`. The paper build uses latexmk, pdfLaTeX, BibTeX and IEEEtran. After export the paper can be built in isolation.

## Standalone reproduction and local packaging

From this repository, `make reproduce` runs the tests, RR-1 pilot and offline analysis without modifying a sibling paper directory. `make results PAPER_DIR=/path/to/generated` also copies the exhibits to a chosen destination. Fig. 1 is an editable illustration in the paper repository. The analysis regenerates Figs. 2–4 and Tables I–V.

`make artifact` builds [the local archive](dist/habitat-authorization.zip) and its [SHA-256 digest](dist/habitat-authorization.zip.sha256). The [packaging script](tools/package_artifact.py) selects the inputs, scripts, tests and archived measurement by name, installs the [standalone instructions](ARTIFACT.md) as README.md, then runs the replay from a fresh extraction and compares the resulting exhibits. This command does not publish anything. Review input redistribution rights, code licensing and the frozen evidence before assigning a public URL.

## Evidence and method

| Local file or directory | What it contains |
| --- | --- |
| [Development lock](data/design-lock.json) and [study design](examples/study.json) | RR-1-only selection of 3,901 s and all original workload settings. |
| [Exploratory extension](examples/extension.json) | Selection rule and dates for RR-7 and RR-9, specified after the original four windows. |
| [Archival manifest](data/pilot/manifest.json) and [NASA manifest](data/eda/manifest.json) | Source URLs, raw and projection hashes, GMT/UTC convention, missing values, cadence, gaps and full-window comparisons. |
| [Upstream test](evidence/upstream.json) and [live capture](evidence/sst-20261209T073400307144Z/run.json) | Smoke-test result, artifacts, source hashes and exact SST revision. |
| [Lifecycle](evidence/sst-20261209T073400307144Z/lifecycle.json) and [deployment](evidence/sst-20261209T073400307144Z/topology.json) | Auth acknowledgments, issued key duration, response to a fresh key request and the original session. |
| [Raw decisions](evidence/sst-20261209T073400307144Z/decisions.jsonl.gz), [schedule receipts](evidence/sst-20261209T073400307144Z/schedules.json) and [raw timings](evidence/sst-20261209T073400307144Z/latency.csv) | Network-submitted request IDs, decisions for every policy/lifetime, counts of journal effects and monotonic clock samples including warm-ups. |
| [Receiver and evaluator inputs](outputs/study) | Per period/scenario, `schedule.json` contains local deliveries and the work queue, `reference-events.json` contains original scenario events, and `requests.csv` contains the independent labels. |
| [Counts](outputs/results/counts.csv), [per incident](outputs/results/by-incident.csv), [per queue delay](outputs/results/by-queue.csv), [age comparison](outputs/results/cutoff-comparison.json) | Denominators, accepted counts and paired comparisons. A blank fraction denotes an empty cohort. |
| [Pilot summary](docs/PILOT.md) and [export manifest](outputs/results/paper/manifest.json) | RR-1 starter findings, manuscript outline and links from paper products to input and code hashes. |
| [NASA configuration and targets](data/isaac/manifest.json), [offline decisions](outputs/results/pose-decisions.json) and [policy tests](tests/test_habitat.py) | Pinned input versions, simulated pose and privacy reports, separate reference states, and checks for crossing, recording, release and contact permissions. |

Each line in the compressed decision record gives a mission, scenario, request ID and five policy strings. Character *i* is the actual effect decision at index *i* of that schedule's ascending `meta.ttls` array. A `1` means one simulated recording started for that comparison. The service verifies that the number of `1` values equals its count of journal appends. Duplicate submissions are refused. Empty schedules have a recorded count of zero in `schedules.json`.

All primary issue times are during an open incident. Paired delays are 0, 30, 300, 900 and 3,600 s. A request remains useful until original closure or ground withdrawal. We label a closed incident first when closure and withdrawal both apply. For other requests already withdrawn while the original incident remains open, the cause is ground-only. Useful completion divides useful effects by still-useful requests. Obsolete fulfillment divides obsolete effects by obsolete requests. Overall useful completion divides useful effects by all originally authorized requests. Request pairs and incidents share the same measured series.

The role/expiry, any-alarm, named-incident and cancellation implementations share the authenticated principal, operation and grant binding. The application knows only its local clock and delivered events. A trusted local controller advances time, delivers an optional modeled session deadline per request and dequeues work. The real SST peer must still pass its local session check. The 24-hour modeled horizon is separate from the measured 20-minute key. The live client never supplies a clock, reference label or incident state. The Node recorder's non-yielding check and append cover an in-memory effect only.

The fresh key request uses SST's normal Auth interface. A grant and withdrawal use SST delegation privileges. The positive grant response reported string limits of 20 minutes and zero in its two numeric validity fields. The returned key had a relative lifetime of 1,200,000 ms and an absolute deadline approximately 20 minutes away. Upstream Node computes the active socket deadline from relative validity at connection establishment. Both configured key durations were equal in this run.

## Official table cross-check

The EDA Data Tables input agreed with the ISS-only API at every numeric timestamp in five weeks. On RR-7 the timestamps matched, but 1,385 of 2,003 concentrations differed, by as much as 285 ppm. The selected SST capture uses the API. A separate in-process run using the browser table produced 365 primary requests, 247/276 useful effects, and 37/89 obsolete effects under fixed expiration at 3,901 s. The named and any-alarm checks admitted zero obsolete requests in both versions. The source of the discrepancy is unresolved. The audit retains representative ground values only to establish column identity. [Source comparison](outputs/results/eda-table-check.json), [alternate schedule and decisions](outputs/table-check), and [original Data Tables payload](data/eda/raw/data_tables.html.gz).

## Run commands and prerequisites

The first commands run in the experiments repository were the supplied tests and pilot, followed by the fixed-level sensitivity. The upstream integration test needed a workspace-local JDK, Maven and Node before its successful run. The second command block captures the study sequence. `make live` via `Makefile.space` runs the three-identity study and writes a new unique evidence directory. Repeated measurements naturally change with local scheduling. The checked-in [selection](evidence/selected-run.json) identifies the run used by the paper.

~~~sh
make -f Makefile.space verify-data check pilot
python3 -B tools/pilot_replay.py --config examples/level_sensitivity.json --out outputs/pilot-level/RR-1
source tools/local-env.sh
bash tools/sst_smoke.sh
~~~

~~~sh
python3 -B tools/eda_records.py
python3 -B tools/workload.py freeze
python3 -B tools/workload.py prepare
make -f Makefile.space check-study
make -f Makefile.space live
make -f Makefile.space results
~~~

For a fresh live run, execute the smoke test first from this repository with Git, Java 21, Maven, Node 22, npm, OpenSSL and lsof on the path. Source `tools/local-env.sh` when using the tools beside these repositories. The first build needs access to the public SST repository, Maven Central and npm. The smoke helper builds the pinned upstream code in its disposable `.space-deps` checkout. Its verbose upstream logs can contain test credentials. In this workspace its output was redirected to a private log outside both repositories. `live_study.py` builds a separate temporary topology with loopback addresses, fresh test identities and an ephemeral application signing key. Ports 23110 and 23190–23193 must be available. The runner records the one-line loopback listener change in its environment manifest.

The machine and resolved jar components are in [the environment record](evidence/sst-20261209T073400307144Z/environment.json). The development machine used Node 22.16.0, OpenJDK 21.0.13.1, Maven 3.9.11 and Python 3.14.4. The paper was built with TeX Live 2026 and IEEEtran 1.8b.

The original API responses are retained byte-for-byte. To restore or audit them against the public portal, run `python3 -B tools/fetch_eda.py --out /tmp/space-eda-restore`. `tools/prepare_traces.py --download --out PATH` independently restores the two archival excerpts from their pinned source.
