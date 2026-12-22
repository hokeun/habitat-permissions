# RR-1 development pilot

The seven pilot tests passed before integration. They cover the eight hand-written cases, past-only baseline, closure and reopening, gaps, empty cohorts and repeatability. The RR-1 input has 2,013 measured cabin CO₂ values from October 5–11, 2014, a five-minute median cadence and one gap longer than ten minutes.

## Modeled pilot

Against the preceding hour's mean, the 150 ppm opening and zero-deviation closure rule generated 24 complete model incidents. There were 363 paired request scenarios, of which 263 were still useful and 100 had become obsolete when scheduled to execute. Two additional executions were outside their observed segment and omitted. The first replay used the Python reference model.

| Grant validity period in seconds | Useful effects, fixed and named (of 263) | Obsolete effects, fixed (of 100) | Obsolete effects, named (of 100) |
| ---: | ---: | ---: | ---: |
| 120 | 48 | 0 | 0 |
| 600 | 72 | 0 | 0 |
| 1,800 | 154 | 5 | 0 |
| 7,200 | 263 | 98 | 0 |
| 43,200 | 263 | 100 | 0 |

The modeled session fulfilled all 363 requests. The separate fixed-level rule, 3,200 ppm to open and 2,900 ppm to close, yielded zero complete incidents. Both useful and obsolete denominators were zero. The replay writes blank rates for this case. Run `make pilot` to regenerate both `outputs/pilot-model/RR-1/summary.csv` and `outputs/pilot-level/RR-1/summary.csv`.

## From development to evaluation

Restricting fixed expiration to those five pilot values would overstate its cost. The RR-1 schedule used whole seconds. The minimum grant validity period that retained all useful requests was 3,901 s. At that value, fixed expiration admitted 50 obsolete requests, the any-alarm policy admitted two and the named-incident policy admitted none. The workload and validity period were fixed before testing on RR-3. The same recorder handled the additional weeks. A separate retrospective comparison derives the minimum period for each week with useful requests.

The two archived weeks matched all 4,029 overlapping official ISS timestamps and values. The source records contain environmental telemetry. The experiments supply the incident boundaries, queue delays and changes to authority. A local SST client and recorder supplied the implementation evidence and timing reported in the paper. [Full study and raw evidence](../README.md).
