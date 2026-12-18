# Reproducing the paper exhibits

Use the [software requirements and quick start](README.md#reproduce-the-results) in the project README. The archive contains the source, tests, inputs and selected evidence. To verify an extracted archive before running the analysis, use one command from the archive root.

```sh
# macOS
shasum -a 256 -c SHA256SUMS
# Linux
sha256sum --check SHA256SUMS
```

Run `make reproduce`. The checksums file is specific to the packaged ZIP. A Git checkout can run the same analysis directly. The build verifies the archived run, inputs and schedules before exporting the tables and plots.

## Reading the results

All paths in the table are relative to `outputs/results/`. The export manifest `paper/manifest.json` records SHA-256 hashes, source versions, the selected run and the request used for the timeline.

| Manuscript item | Output | Cross-check |
| --- | --- | --- |
| Fig. 2 and Tables I–II | `paper/tradeoff.pdf`, `paper/primary.tex`, `paper/lifetimes.tex` | `counts.csv` and `cutoff-comparison.json` give the denominators, the RR-1 lifetime and each week's hindsight optimum. |
| Fig. 3 and Table III | `paper/timeline.pdf`, `paper/sensitivity.tex` | The timeline witness in `paper/manifest.json` has issue, closure, reopening and execution at 30, 45, 80 and 90 minutes after the grant. Compare `by-incident.csv` and `by-queue.csv`. |
| Table IV | `paper/latency.tex`, `latency.csv` | The named-incident check has decision and round-trip 95th percentiles of 1.09 and 74.12 microseconds over 600 measured requests. |
| Fig. 4 and Table V | `paper/vents.pdf`, `paper/pose.tex` | `pose-decisions.json` separates the monitor’s reports from the evaluator’s physical states for all 27 cases. |
| Numerical text and macros | `paper/space_results.tex`, `paper/space_values.tex` | `periods.csv` lists all schedules. `eda-table-check.json` compares sources and records the separate RR-7 sensitivity run. |

The recorder run is `sst-20261209T073400307144Z`, abbreviated as `073400Z` in captions. Its [timing samples](evidence/sst-20261209T073400307144Z/latency.csv) came from the Linux host in the [environment record](evidence/sst-20261209T073400307144Z/environment.json). The independent camera calculation is `pose-470552c5ef`. Another TeX installation may produce different PDF bytes. Compare the numeric tables, plotted values and run identifiers across machines.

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
