# Context-Based Authorization for Embodied Agents in Deep-Space Habitats

**Hokeun Kim**

The crew suspects a blockage and authorizes a free-flying robot to record the aft vent in bay 5 during incident A. By the time the recorder handles the request, incident B may have replaced A, or the camera may face the forward vent in the same bay. The experiments test which facts the recorder needs at that instant.

- **Recording service experiments.** The [Secure Swarm Toolkit (SST)](https://github.com/iotauth/iotauth/tree/3c3c7f71b42cc21138427ff92c8132f891a31273) provides open-source authorization services. A Java Auth server, a Node.js client and a separate Node.js recording service ran on one Linux host. The client sent requests over an authenticated channel. Six weeks of ISS cabin measurements supplied the timing for simulated incidents. The controller scheduled grants, delays and withdrawals. The recording service evaluated 13,269 requests and logged each approved start in memory. A separate benchmark measured latency. The [experiment records](evidence/sst-recorder-experiments/) contain the decisions and timing samples.
- **Camera model.** An independent [offline experiment](docs/HABITAT_POLICIES.md) uses three NASA ISAAC vent targets. All poses, motions, privacy reports and crew decisions are simulated. No robot or camera was connected. The SST timing measurements exclude this model.

## Reproduce the results

Clone the repository and run the study from its root. Record the commit printed by `git rev-parse HEAD` with your results.

```sh
git clone https://github.com/hokeun/habitat-permissions.git
cd habitat-permissions
git rev-parse HEAD
make reproduce
```

After cloning, the analysis runs offline on **macOS or Linux**. It needs no other repository, credentials, Java service or hardware. Install the following tools on your path before running it.

| Tool | Requirements |
| --- | --- |
| GNU Make and Bash | The system versions on macOS work. |
| Python | Python 3.9 or later, standard library only. Override with `make reproduce PYTHON=/path/to/python3` if needed. |
| Node.js | The recorder tests and alternate-source replay use built-in modules. Tested with Node.js 22 on Linux and 26 on macOS. |
| TeX | pdfLaTeX with standalone, TikZ, PGFPlots 1.18 and Times fonts. A full MacTeX or TeX Live installation provides these. |

The command runs the tests and both pilot configurations. It verifies the recorded inputs, reconstructs 54 schedules, checks all 13,269 releases against the events delivered to the recorder and evaluates 27 camera cases. It then regenerates **Figures 2–4, Tables I–V and the numeric results** under `outputs/results/`. Figure 1 is a separate illustration. See the [exhibit guide](ARTIFACT.md) for filenames, checksums and expected results.

## What to check

In the primary RR-3 experiment, all three application policies completed the same useful requests for a given grant validity period. The last three columns count **obsolete requests admitted out of 95**.

| Grant validity period | Useful completed | Fixed expiration | Any open alarm | Named incident |
| --- | ---: | ---: | ---: | ---: |
| 3,901 s, chosen on RR-1 | 256/280 | 42 | 0 | 0 |
| 6,601 s, chosen in hindsight on RR-3 | 280/280 | 84 | 6 | 0 |

The six disagreements occur when an alarm for another incident is open. On RR-6, fixed expiration alone separated all 15 useful requests from all five obsolete ones for grant validity periods of 3,001–3,600 s. On RR-3, delaying delivery of a withdrawal by 1,800 s let the named-incident policy admit 13/15 requests whose authority had ended on the ground. These comparisons depend on the simulated workflow.

In the camera model, a bay check admitted two of six wrong-vent views. Adding a motion margin to the freshness and privacy checks reduced out-of-scope permits from 3/18 to 0/18 and in-scope permits from 6/9 to 3/9. The constructed cases carry no estimate of flight failure rates.

## Follow the evidence

| Question | Starting point |
| --- | --- |
| How were the weeks, delays and grant validity periods determined? | [Study protocol](docs/STUDY_PROTOCOL.md), [pilot](docs/PILOT.md), [RR-1 validity period](data/design-lock.json), [study](examples/study.json) and [exploratory extension](examples/extension.json) |
| Where did the measurements and target coordinates come from? | [Sources and terms](docs/SOURCES.md), [archived excerpts](data/pilot/manifest.json), [NASA telemetry](data/eda/manifest.json) and [ISAAC targets](data/isaac/manifest.json) |
| Which implementation and run were used? | [Selected run](evidence/selected-run.json), [environment](evidence/sst-recorder-experiments/environment.json), [code and evidence hashes](evidence/sst-recorder-experiments/run.json) and [recorder](service/recorder.js) |
| What happened when authority was withdrawn? | [Observed key and session lifecycle](evidence/sst-recorder-experiments/lifecycle.json), [schedule receipts](evidence/sst-recorder-experiments/schedules.json) and [compressed decisions](evidence/sst-recorder-experiments/decisions.jsonl.gz) |

The exploratory RR-7 week has two source versions. Of 2,003 shared timestamps, 1,385 have different CO₂ readings. A one-entry offset in the table arrays explains the numerical pattern. We retain the original API replay and the separate unshifted table replay. The [source notes](docs/SOURCES.md#rr-7-array-order) describe the diagnostic and what it cannot establish.

## Other commands

- `make check-study` runs the tests without typesetting the figures.
- `make results PAPER_DIR=/path/to/generated` exports the exhibits to a manuscript. With no override, this target also exports to the companion paper if its Makefile is present. `make reproduce` always keeps the results in the experiment tree.
- The [optional live measurement](ARTIFACT.md#optional-new-sst-measurement) requires a separate Linux setup and network access. A new measurement leaves the selected run unchanged.

## Citation and licensing

Use [CITATION.cff](CITATION.cff) to cite the software. Include the Git commit, the [SST experiment ID](evidence/selected-run.json) and the camera model ID `pose-470552c5ef`.

The original experiment code is distributed under the [BSD 2-Clause License](LICENSE). The [third-party materials](docs/SOURCES.md) retain their own terms, including the [Apache 2.0 license](data/isaac/LICENSE) for the three ISAAC target files. The measurements are courtesy of NASA’s Open Science Data Repository. No NASA endorsement is implied.
