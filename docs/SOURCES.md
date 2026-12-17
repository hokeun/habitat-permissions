# Sources and downloads

For the embodied-agent study, see [Habitat inspection policies](HABITAT_POLICIES.md). It maps the Gateway baseline, human-system standard, Astrobee publications and ISAAC demonstration to candidate permissions and identifies the relevant pages, sections and requirement numbers. The separate [physical model manifest](../data/isaac/manifest.json) records the exact public revisions, three ISAAC targets, planning parameter values, URLs and source hashes used for Fig. 4 and Table V.

## What is already in the kit

| Input | Use |
| --- | --- |
| Two one-week CSVs in data/pilot | The measured ISS cabin CO₂ series, in ppm with GMT normalized to UTC. RR-1 covers October 5–11, 2014. RR-3 covers April 20–26, 2016. No time points were interpolated. |
| data/pilot/manifest.json | Source URLs, Git revision, SHA-256 of complete upstream files and of each excerpt, dates, cadence and gaps. |
| examples/cases.csv and examples/pilot.json | Hand-written test expectations and illustrative workload settings. |
| docs/ORIGINAL_BRIEF.md | Unmodified copy of the research brief supplied by the author. |

The CSVs are projections of files from [Samhita Vasu's original GeneLab visualization prototype](https://github.com/SamhitaVasu/NASAGenelabEnvironmentalDataApp/tree/cec613aeae217a516214a052e2fe9a11a16053d1). The repository identifies it as a 2020 NASA GeneLab internship project. Attribute this copy separately from NASA's current portal. To rebuild both excerpts from pinned upstream files, run the following in the experiments repository. Nothing is downloaded during the offline checks.

```sh
python3 -B tools/prepare_traces.py --download --out outputs/restored-pilot
```

If using files already downloaded, replace `--download` with `--source-dir PATH`. The script checks the original file bytes before projection. Files use `CO2_ppm_ISS`, with `Controller_Time_GMT` as time. Keep ground-control values in a separate series if ever used.

## NASA and the scientific literature

- [Official Environmental Data App](https://visualization.osdr.nasa.gov/eda/) and [NASA's download guide](https://github.com/nasa/OSDR_Tutorials/blob/main/source/pages/guides/environmental_data_application.md). Open **Data Tables**, select a mission, and export the time-point **Telemetry** table using CSV. The summary table and ground-control column cannot substitute for time-point ISS values. Keep the raw export intact, record the exact timestamp convention, units, and any conversion, then compare overlapping timestamps with the archived excerpts. Use the browser download workflow locally if a stable programmatic export is unavailable.
- [Public DASHARA award, NASA STTR Phase I](https://www.sbir.gov/awards/220269). Supports the Paragon–ASU habitat diagnostic motivation and the CO₂ removal application. It does not document this proposed interaction or permission policy.
- [Mirfarah et al., habitat communication delays and agent interruption](https://ntrs.nasa.gov/citations/20260005281). The NASA Technical Reports Server lists a downloadable accepted manuscript. Read the prior experiment before claiming novelty. [Publisher DOI](https://doi.org/10.1016/j.eswa.2026.133138).
- [Kim et al., resilient edge authentication and authorization](https://doi.org/10.1145/3375837) and [Kim and Kim, delegated critical tasks for a web agent](https://arxiv.org/abs/2603.18197). These establish the group's prior authentication and agent-delegation work. The latter has a [public PDF](https://arxiv.org/pdf/2603.18197).
- [Hokeun Kim's publication list](https://hokeun.github.io/). Check the Big Data 2026 delegation and revocation paper by Sunyoung Kim et al. and the LAMPS 2026 embodied-agent paper before characterizing the new contribution. Search by title for the version of record.
- [Park and Sandhu, the usage control model](https://doi.org/10.1145/984334.984339). Ongoing authorization is established prior work. Compare the habitat-specific decision and the evidence the experiment adds.
- [RFC 9396](https://www.rfc-editor.org/rfc/rfc9396), a standard example of representing fine-grained authorization details. It does not supply the habitat's incident policy.
- Optional author material, if already supplied locally, includes the earlier habitat human–AI interface manuscript. Use it for scope and overlap. The present study concerns the decision at execution. An unpublished human-factors draft or private partner telemetry is unnecessary for the experiments.

## SST sources for the integration run

Use the [pinned SST repository](https://github.com/iotauth/iotauth/tree/3c3c7f71b42cc21138427ff92c8132f891a31273), its [integration runner instructions](https://github.com/iotauth/iotauth/blob/3c3c7f71b42cc21138427ff92c8132f891a31273/examples/scripts/README.md), and the [SST delegation and revocation guide](https://iotauth.github.io/docs/dynamic-access-control/). Check actual behavior in this revision. A normal run needs Git and the upstream build prerequisites, including Java, Maven, Node.js, npm, and OpenSSL. Use local test identities. Write down versions and record a sanitized success/failure summary. Do not publish generated keys or raw test credentials.

```sh
bash tools/sst_smoke.sh
```

The helper runs the documented single-Auth baseline with a Node client and server. The application-level service, grant lifecycle measurements, and real timing experiments are work for the local agent. A second Auth is optional if it answers a stated research question.

## Submission information

The [call for papers](https://ieeespace.org/call-for-papers/) includes a Space Stations special session. The [author instructions](https://ieeespace.org/submission-guidelines/) specify IEEE A4, two columns, 3–6 pages including references, no page numbers, and an abstract of up to 100 words in EDAS. The [important dates](https://ieeespace.org/important-dates/) list January 31, 2027 for the paper. Recheck the official instructions when preparing the authors' review copy.
