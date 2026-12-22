# Reproducing the paper exhibits

Follow the [installation and clone instructions](README.md#reproduce-the-results). The repository contains the source, tests, input data and selected measurements. To revisit a particular revision, use a fresh clone and substitute the full Git commit for `COMMIT` below.

```sh
git switch --detach COMMIT
make reproduce
git status --short
```

The build reads the directory and original run ID from the [experiment selection](evidence/selected-run.json). It verifies the archived responses, inputs and schedules before exporting the tables and plots. In a clean clone, `git status --short` should remain empty after the replay. The generated results are local to the checkout.

## Reading the results

All paths in the table are relative to `outputs/results/`. The export manifest `paper/manifest.json` records SHA-256 hashes, source versions, the selected run and the request used for the timeline.

| Manuscript item | Output | Cross-check |
| --- | --- | --- |
| Fig. 2 and Tables I–II | `paper/tradeoff.pdf`, `paper/primary.tex`, `paper/lifetimes.tex` | `counts.csv` and `cutoff-comparison.json` give the denominators, the RR-1 grant validity period and the retrospective minimum for each week with useful requests. |
| Fig. 3 and Table III | `paper/timeline.pdf`, `paper/sensitivity.tex` | The timeline witness in `paper/manifest.json` has issue, closure, reopening and execution at 30, 45, 80 and 90 minutes after the grant. Compare `by-incident.csv` and `by-queue.csv`. |
| Table IV | `paper/latency.tex`, `latency.csv` | The named-incident check has decision and round-trip 95th percentiles of 1.09 and 74.12 microseconds over 600 measured requests. |
| Fig. 4 and Table V | `paper/vents.pdf`, `paper/pose.tex` | `pose-decisions.json` separates the monitor’s reports from the evaluator’s physical states for all 27 cases. |
| Numerical text and macros | `paper/space_results.tex`, `paper/space_values.tex` | `periods.csv` lists all schedules. `eda-table-check.json` compares sources and records the separate RR-7 sensitivity run. |

Figures 2 and 3 and Tables I–IV report the [recording service experiments with SST](evidence/sst-recorder-experiments/). The [timing samples](evidence/sst-recorder-experiments/latency.csv) came from the Linux host in the [environment record](evidence/sst-recorder-experiments/environment.json). Figure 4 and Table V describe the independent offline camera model. The export manifest links each result to the archived experiment (`run_id`) or camera model (`offline_vent_model.id`). If TeX versions produce different PDF bytes, compare the numeric tables, plotted values and manifest entries.

## Optional new SST measurement

The pinned measurement driver records CPU details from Linux `/proc/cpuinfo`. Use a disposable Linux environment with Git, Java 21, Maven, Node.js 22, npm, OpenSSL and lsof. The initial build downloads the [pinned SST revision](https://github.com/iotauth/iotauth/tree/3c3c7f71b42cc21138427ff92c8132f891a31273) and dependencies from Maven Central and npm. Allow a writable parent directory for `.space-deps/`, free ports for the [upstream integration test](https://github.com/iotauth/iotauth/blob/3c3c7f71b42cc21138427ff92c8132f891a31273/examples/scripts/README.md) and ports 23110 and 23190–23193 for the study. Use Bash for these commands.

```bash
make reproduce
(
    set -e
    umask 077
    source tools/local-env.sh
    mkdir -p "$space_deps"
    bash tools/sst_smoke.sh > "$space_deps/smoke.private.log" 2>&1
    make live
)
```

The upstream test can log temporary credentials. Keep the dependency checkout, keys and logs private. The live study uses fresh test identities and a temporary application key. It produces a new directory under `evidence/`. The [selected evidence](evidence/selected-run.json) stays fixed, and `make reproduce` always uses it. Local timings depend on the host and its load.
