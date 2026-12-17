# RR-1 pilot and paper outline

The supplied seven tests passed before integration. They cover the eight hand-written cases, past-only baseline, closure and reopening, gaps, empty cohorts and repeatability. The RR-1 input has 2,013 measured cabin CO₂ values from October 5–11, 2014, a five-minute median cadence and one gap longer than ten minutes.

## Modeled pilot

Against the preceding hour's mean, the 150 ppm opening and zero-deviation closure rule generated 24 complete model incidents. There were 363 paired request scenarios, of which 263 were still useful and 100 had become obsolete when scheduled to execute. Two additional executions were outside their observed segment and omitted. The first replay used the Python reference model.

| Grant lifetime in seconds | Useful effects, fixed and named (of 263) | Obsolete effects, fixed (of 100) | Obsolete effects, named (of 100) |
| ---: | ---: | ---: | ---: |
| 120 | 48 | 0 | 0 |
| 600 | 72 | 0 | 0 |
| 1,800 | 154 | 5 | 0 |
| 7,200 | 263 | 98 | 0 |
| 43,200 | 263 | 100 | 0 |

The modeled session fulfilled all 363 requests. The separate fixed-level rule, 3,200 ppm to open and 2,900 ppm to close, yielded zero complete incidents. Both useful and obsolete denominators were zero. The starter writes blank rates for this case. [Deviation run](../outputs/pilot-model/RR-1/summary.csv) and [fixed-level run](../outputs/pilot-level/RR-1/summary.csv).

## From development to evaluation

Restricting fixed expiration to those five pilot lifetimes would overstate its cost. On the second-resolution RR-1 schedule, 3,901 s was the shortest lifetime retaining all useful requests. At that lifetime fixed expiration admitted 50 obsolete requests, any-alarm checking admitted two, and named-incident checking admitted zero. The study froze its workload and this lifetime before RR-3. It later used the same recorder on the additional official weeks. The strongest fixed-lifetime comparison gives each week its own retrospective optimum.

The two archived weeks matched all 4,029 overlapping official ISS timestamps and values. The source records contain environmental telemetry. The experiments supply the incident boundaries, queue delays and changes to authority. A local SST client and recorder supplied the implementation evidence and timing reported in the paper. [Full study and raw evidence](../README.md).

## Paper outline

1. Introduce a delayed vent inspection using NASA ISAAC and the DASHARA diagnostic motivation.
2. Position the study against IEEE SPACE, NASA and prior work on robot authorization, usage control, SST and delegation.
3. Distinguish permissions for movement, recording, release and contact. Specify SST delegation, the recorder's local knowledge and the simulated effect.
4. Describe the measurements, simulated workflow, held-out periods and exact fixed-lifetime comparison.
5. Show per-week outcomes, a request from A that executes during B, delayed updates and measured local latency.
6. Isolate physical context in a separate offline model with three ISAAC vent targets. Compare evidence age and a motion margin.
7. Identify when fixed expiry or per-incident cancellation gives the same outcome and what remains to test on a robot.
