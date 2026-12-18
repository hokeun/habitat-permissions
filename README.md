# Context-Based Authorization for Embodied Agents in Deep-Space Habitats

**Hokeun Kim · Arizona State University · [hokeun@asu.edu](mailto:hokeun@asu.edu)**

A crew member permits a free-flyer to record the aft vent during incident A. By the time the recorder handles the request, incident B may have replaced A, or the camera may face another vent in the same bay. The experiments test which facts the recorder needs at that instant.

- **Temporal replay.** A Java [Secure Swarm Toolkit (SST) Auth](https://github.com/iotauth/iotauth/tree/3c3c7f71b42cc21138427ff92c8132f891a31273), a Node.js client and a separate Node.js recorder ran on one Linux host. Six weeks of measured ISS cabin CO₂ drove simulated incidents, grants, queue delays and withdrawals. A permitted action appended an in-memory recording-start record. The replay checks the archived decisions and uses the measured timing samples.
- **Camera model.** An independent [offline experiment](docs/HABITAT_POLICIES.md) uses three NASA ISAAC vent targets. All poses, motions, privacy reports and crew decisions are simulated. No robot or camera was connected. The SST timing measurements exclude this model.

## Reproduce the results

From the repository root or the extracted archive, run

```sh
make reproduce
```

This runs offline on **macOS or Linux**. It needs no other repository, credentials, Java service or hardware. Install the following tools on your path before running it.

| Tool | Requirements |
| --- | --- |
| GNU Make and Bash | The system versions on macOS work. |
| Python | Python 3.9 or later, standard library only. Override with `make reproduce PYTHON=/path/to/python3` if needed. |
| Node.js | The recorder tests and alternate-source replay use built-in modules. Tested with Node.js 22 on Linux and 26 on macOS. |
| TeX | pdfLaTeX with standalone, TikZ, PGFPlots 1.18 and Times fonts. A full MacTeX or TeX Live installation provides these. |

The command runs the tests and both pilot configurations. It verifies the recorded inputs, reconstructs 54 schedules, checks all 13,269 releases against the events delivered to the recorder and evaluates 27 camera cases. It then regenerates **Figures 2–4, Tables I–V and the numeric results** under `outputs/results/`. Figure 1 is a separate illustration. See the [exhibit guide](ARTIFACT.md) for filenames, checksums and expected results.

## What to check

In the RR-3 primary replay, all three application policies completed the same useful requests at a given lifetime. The last three columns count **obsolete requests admitted out of 95**.

| Grant lifetime | Useful completed | Fixed expiration | Any open alarm | Named incident |
| --- | ---: | ---: | ---: | ---: |
| 3,901 s, chosen on RR-1 | 256/280 | 42 | 0 | 0 |
| 6,601 s, chosen in hindsight on RR-3 | 280/280 | 84 | 6 | 0 |

The six disagreements occur when an alarm for another incident is open. On RR-6, fixed expiration alone separated all 15 useful requests from all five obsolete ones for lifetimes of 3,001–3,600 s. On RR-3, delaying delivery of a withdrawal by 1,800 s let the named check admit 13/15 requests whose authority had ended on the ground. These comparisons depend on the simulated workflow.

In the camera model, a bay check admitted two of six wrong-vent views. Adding a motion margin to the freshness and privacy checks reduced out-of-scope permits from 3/18 to 0/18 and in-scope permits from 6/9 to 3/9. The constructed cases carry no estimate of flight failure rates.

## Follow the evidence

| Question | Starting point |
| --- | --- |
| How were the weeks, delays and lifetimes chosen? | [Study protocol](docs/STUDY_PROTOCOL.md), [pilot](docs/PILOT.md), [frozen lifetime](data/design-lock.json), [study](examples/study.json) and [exploratory extension](examples/extension.json) |
| Where did the measurements and target coordinates come from? | [Sources and terms](docs/SOURCES.md), [archived excerpts](data/pilot/manifest.json), [NASA telemetry](data/eda/manifest.json) and [ISAAC targets](data/isaac/manifest.json) |
| Which implementation and run were used? | [Selected run](evidence/selected-run.json), [environment](evidence/sst-20261209T073400307144Z/environment.json), [code and evidence hashes](evidence/sst-20261209T073400307144Z/run.json) and [recorder](service/recorder.js) |
| What happened when authority was withdrawn? | [Observed key and session lifecycle](evidence/sst-20261209T073400307144Z/lifecycle.json), [schedule receipts](evidence/sst-20261209T073400307144Z/schedules.json) and [compressed decisions](evidence/sst-20261209T073400307144Z/decisions.jsonl.gz) |

The exploratory RR-7 week has two source versions. Of 2,003 shared timestamps, 1,385 have different CO₂ readings. A one-entry offset in the table arrays explains the numerical pattern. We retain the original API replay and the separate unshifted table replay. The [source notes](docs/SOURCES.md#rr-7-array-order) describe the diagnostic and what it cannot establish.

## Other commands

- `make check-study` runs the tests without typesetting the figures.
- `make results PAPER_DIR=/path/to/generated` exports the exhibits to a manuscript. With no override, this target also exports to a sibling `ieee-space-paper/generated/` if the companion Makefile is present. `make reproduce` and `make artifact` stay in the experiment tree.
- `make artifact` builds `dist/habitat-authorization.zip` and its SHA-256 file. It unpacks the archive in a clean directory, reruns the study and compares the exhibits and manifest. The [packager](tools/package_artifact.py) includes only named files and the selected capture.
- The [optional live measurement](ARTIFACT.md#optional-new-sst-measurement) requires a separate Linux setup and network access. A new measurement leaves the selected run unchanged.

## Citation and licensing

Use [CITATION.cff](CITATION.cff) to cite the software. Record the Git revision or archive checksum and the run identifiers `sst-20261209T073400307144Z` and `pose-470552c5ef`.

The original experiment code is distributed under the [BSD 2-Clause License](LICENSE). The [third-party materials](docs/SOURCES.md) retain their own terms, including the [Apache 2.0 license](data/isaac/LICENSE) for the three ISAAC target files. The measurements are courtesy of NASA’s Open Science Data Repository. No NASA endorsement is implied.
