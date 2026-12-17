# Context-Based Authorization for Embodied Agents in Deep-Space Habitats

This package reproduces the quantitative exhibits of the IEEE SPACE study. Run the following in the extracted directory on Linux.

~~~sh
sha256sum --check SHA256SUMS
make reproduce
~~~

Use GNU Make, Bash, Python 3.9 or later with its standard library, Node.js 22 and pdfLaTeX with TikZ, PGFPlots, standalone and Times fonts. The archived run used Python 3.14.4, Node 22.16.0 and TeX Live 2026 for analysis. The replay is offline. It requires neither a second repository nor credentials, a Java server, robot, camera or connection to the ISS.

## What the command does

1. Run the starter, recorder, study and physical policy tests, then the RR-1 pilot.
2. Verify the selected run, source files and telemetry. Reconstruct 54 schedules and compare 13,269 recorded releases with the events actually visible to the recorder. Check the alternative NASA table projection separately.
3. Evaluate the 27 constructed camera cases, generate three result figures and five tables and verify the main contrasts. The introductory habitat schematic is an illustration outside the experiment.

| Manuscript item | Reproduction output under `outputs/results/` |
| --- | --- |
| Fig. 2 and Tables I–II | `paper/tradeoff.pdf`, `paper/primary.tex`, `paper/lifetimes.tex`, `counts.csv`, `cutoff-comparison.json` |
| Fig. 3 and Table III | `paper/timeline.pdf`, the witness ID in `paper/manifest.json`, `paper/sensitivity.tex` and `by-queue.csv` |
| Table IV | `latency.csv` and `paper/latency.tex`, computed from saved wall-clock samples |
| Fig. 4 and Table V | `paper/vents.pdf`, `paper/pose.tex` and `pose-decisions.json`, including local observations and evaluator-only reference states |

`paper/manifest.json` links these products to code, inputs and raw evidence. Compare numerical outputs when using another TeX distribution because font and PDF bytes may differ.

## Evidence and expected checks

**Service experiment.** The selected [SST](https://github.com/iotauth/iotauth/tree/3c3c7f71b42cc21138427ff92c8132f891a31273) run is `sst-20261209T073400307144Z`. It used one real Auth, a scripted client and a separate recorder. Simulated events advanced a logical clock. Each permitted action appended an in-memory record. Under `evidence/` the selected capture includes the environment, lifecycle, timing samples and compressed decisions. Character *i* of each policy string corresponds to index *i* of the ordered lifetimes in the matching regenerated `outputs/study/<mission>/<scenario>/schedule.json`. A one means the service logged the effect. `reference-events.json` and `requests.csv` contain the separate evaluation history and labels.

At 3,901 s on RR-3 the fixed, any-alarm and named-incident checks retained 256/280 useful requests and admitted 42, 0 and 0 of 95 obsolete requests. At the shortest hindsight lifetime retaining all useful requests (6,601 s) they admitted 84, 6 and 0. On RR-6, fixed lifetimes of 3,001–3,600 s separated the two classes. A delayed withdrawal remained invisible until delivery.

**Physical model.** The measured latency excludes this independent offline calculation. The added motion margin reduces out-of-scope permits from 3/18 to 0/18 and in-scope permits from 6/9 to 3/9. All poses, approvals and privacy states are modeled. [Policy and geometry notes](docs/HABITAT_POLICIES.md) explain the assumptions and limitations.

## Inputs and attribution

The historical cabin measurements come from the [NASA OSDR Environmental Data App](https://visualization.osdr.nasa.gov/eda/api_reference) and [Samhita Vasu's visualization prototype](https://github.com/SamhitaVasu/NASAGenelabEnvironmentalDataApp). `data/eda/manifest.json` and `data/pilot/manifest.json` give the source URLs, hashes, time conventions, dropped nulls and sampling windows. The alternate RR-7 table disagrees with 1,385 of 2,003 shared numeric API samples. `eda-table-check.json` reports the sensitivity run. `data/isaac/manifest.json` cites NASA ISAAC and Astrobee planning inputs. The three ISAAC targets are included unchanged with the upstream Apache 2.0 license. No NASA endorsement is implied.

## Optional new SST measurement

This separate path needs network access to the pinned public SST repository and its build dependencies, Java 21, Maven, Git, Node.js 22, npm, OpenSSL and lsof. Use a disposable local environment with ports 23110 and 23190–23193 available. The upstream test can print temporary test credentials. Keep its logs private.

~~~sh
source tools/local-env.sh
bash tools/sst_smoke.sh
make live
~~~

This builds the pinned SST baseline beside the working directory, creates temporary identities and writes a new capture under `evidence/`. The archived selection remains unchanged. New timings will depend on the host. `make reproduce` always uses the selected capture.
