# Inputs, attribution and terms

The [BSD 2-Clause License](../LICENSE) covers the original experiment software. Third-party data, software and documentation retain their respective terms. No endorsement by NASA or the upstream projects is implied.

## ISS cabin measurements

The environmental measurements are courtesy of the **NASA Open Science Data Repository (OSDR)**. The [Environmental Data App](https://visualization.osdr.nasa.gov/eda/) provides ISS cabin and ground-control telemetry for the Rodent Research missions. Only ISS CO₂ in parts per million drives the workload. Grants, incidents, link conditions, human decisions and poses come from the experiment. The measurements carry no fault or authorization labels.

See the [OSDR terms and data citation guidance](https://science.nasa.gov/reference/osdr-help-terms-and-conditions/), [NASA science data licenses](https://science.data.nasa.gov/about/license) and [OSDR citation recommendations](https://science.nasa.gov/reference/osdr-faq/). Cite the source, mission windows and input versions when reusing the measurements.

| Input | Origin and transformation |
| --- | --- |
| [Pilot excerpts](../data/pilot/manifest.json) | Samhita Vasu's [2020 NASA GeneLab visualization project](https://github.com/SamhitaVasu/NASAGenelabEnvironmentalDataApp/tree/cec613aeae217a516214a052e2fe9a11a16053d1) supplied the initial RR-1 and RR-3 files. The excerpts retain only UTC times and numeric ISS CO₂. All 4,029 time/value pairs agree exactly with the NASA API. No R application code is bundled. |
| [EDA API captures](../data/eda/manifest.json) | The [NASA EDA API](https://visualization.osdr.nasa.gov/eda/api_reference) supplied six ISS-only responses on December 9, 2026. Each raw JSON response is preserved. The manifest records the queries, hashes, rows, exclusions, cadence and gaps. |
| [Data Tables extract](../data/eda/raw/data_tables_co2.json.gz) | The [EDA Data Tables](https://visualization.osdr.nasa.gov/eda/data_tables) supplied an independent view on the same date. The extract retains the original time, ISS CO₂ and ground CO₂ arrays for the six missions in their original order. It omits website scripts, other missions, radiation data and unrelated sensor fields. Ground readings are used only to check column identity. |

The [OSDR repository paper](https://doi.org/10.1093/nar/gkae1116) describes the underlying data service. The [NASA download guide](https://github.com/nasa/OSDR_Tutorials/blob/main/source/pages/guides/environmental_data_application.md) describes the table interface.

### RR-7 array order

The [source audit](../tools/audit_eda_tables.py) pairs table time and reading at index *i*, following the portal's row construction. For the selected RR-7 week it finds 2,003 shared numeric timestamps. The complete mission arrays have 21,949 timestamps and 21,948 readings in each CO₂ column. As a diagnostic, we also compared each API value at time *i* with the neighboring ISS entries in the original table order, before sorting by time.

| Table reading index for time *i* | Equal to API | Compared |
| --- | ---: | ---: |
| *i* − 1 | 2,003 | 2,003 |
| *i* | 618 | 2,003 |
| *i* + 1 | 446 | 2,003 |

The largest same-index difference is 285 ppm. The offset accounts for the disagreement numerically. The evidence cannot identify its upstream cause or establish the correct acquisition times. The primary recorder run uses the API. The separate in-process replay uses the original table rows at index *i*. Neither replay adjusts the alignment.

See `outputs/results/eda-table-check.json` for the comparison, source hashes and alternative counts. The extract can be checked against an independently retained copy of the December 9 page with `python3 -B tools/audit_eda_tables.py --verify-page /path/to/data_tables.html.gz`. The command verifies the original uncompressed page hash and compares all 18 extracted arrays. The page is optional for reproduction.

### Optional source checks

These commands download the two original pilot sources and six API responses to separate destinations. They check the upstream bytes against the archived hashes. A changed response fails verification and leaves the study inputs intact.

```sh
python3 -B tools/prepare_traces.py --download --out outputs/restored-pilot
python3 -B tools/fetch_eda.py --out outputs/restored-eda
```

To check local pilot files, substitute `--source-dir PATH` for `--download`. The pilot source fields are `Controller_Time_GMT` and `CO2_ppm_ISS`.

## Inspection geometry

The three unmodified [NASA ISAAC14 targets](https://github.com/nasa/isaac/tree/3578a0dfa178e7fad357a02a87d83018209c150b/astrobee/behaviors/inspection/resources/isaac14) are distributed with their [Apache 2.0 license](../data/isaac/LICENSE). The [configuration manifest](../data/isaac/manifest.json) identifies the ISAAC and Astrobee revisions and the planning parameters used for the camera model. The original pose examples and [policy interpretation](HABITAT_POLICIES.md) are research assumptions.

## Secure Swarm Toolkit

The recorded implementation used [SST revision 3c3c7f71](https://github.com/iotauth/iotauth/tree/3c3c7f71b42cc21138427ff92c8132f891a31273). The archive includes the study client, recorder, driver and measurements. The [optional new measurement](../ARTIFACT.md#optional-new-sst-measurement) fetches the upstream code into a separate checkout. See the [integration instructions](https://github.com/iotauth/iotauth/blob/3c3c7f71b42cc21138427ff92c8132f891a31273/examples/scripts/README.md) and [delegation and revocation guide](https://iotauth.github.io/docs/dynamic-access-control/).
