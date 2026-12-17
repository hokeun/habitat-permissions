# Experiment plan

## The decision to study

A crew member authorizes one onboard diagnostic agent to request a detailed recording for a specific simulated cabin CO₂ incident. The service may dequeue the request later. At the point where it would start recording, is that request still authorized and useful? The effect in the prototype is a logged recording request. No physical system is connected, and a higher-rate signal cannot be reconstructed from the cabin records.

Link the authenticated agent, allowed operation, and incident identifier to the grant at the service. The service owns the incident state. An agent-supplied identifier alone is insufficient. Start with one grant per incident. Use a scripted diagnostic agent so policy comparisons see identical work. A language model is unnecessary for this research question.

## What is ready

Run the following commands from the experiments repository. Python 3.9 or newer and its standard library suffice for these commands.

```sh
make -f Makefile.space verify-data
make -f Makefile.space check
make -f Makefile.space pilot
```

Equivalent standalone commands are `python3 -B tools/prepare_traces.py`, `python3 -B -m unittest discover -s tests -p test_starter.py -v`, and `python3 -B tools/pilot_replay.py`. Outputs are written to `outputs/pilot-model/RR-1/`. They include each issued request, one decision per policy and grant lifetime, summary counts, a labeled SVG tradeoff plot, and the input/configuration record. Repeating the same issue time at different queue delays creates paired scenarios. These are not independent observations of crew behavior. This initial program uses a Python model of the three policies. It does not exercise SST or measure decision latency.

The two trace excerpts are measured ISS cabin CO₂. The episode boundaries, requests, grants, and any crew or ground decisions are simulated. `data/pilot/manifest.json` identifies the original archived CSVs, their checksums, the exact UTC windows, the ISS column, the nominal sampling interval and observed gaps. RR-1 is for development. RR-3 is the first held-out window. Extra periods from the official Environmental Data App improve the final study.

The starter generates a workload from deviations above the preceding hour's mean. Its example opens an incident at a deviation of 150 ppm and closes it when the deviation falls to zero, using at least nine prior samples. It never uses future measurements in that mean. It splits the time series across gaps over ten minutes and discards incidents censored at a boundary. These are software workload settings with no medical or flight-operational meaning. An initial fixed-level example (3,200/2,900 ppm) produced zero complete incidents on the chosen RR-1 week. Reproduce it with `python3 -B tools/pilot_replay.py --config examples/level_sensitivity.json --out outputs/pilot-level/RR-1`. Retain zero-event periods with denominators and blank fractions. Choose and document a rule on development data before evaluating held-out periods.

## Implement and measure

1. **Establish the real SST baseline.** Read the pinned integration instructions in `SOURCES.md`. The helper `bash tools/sst_smoke.sh` fetches that revision into a disposable sibling dependencies folder and runs its documented single-Auth, Node-to-Node test. A successful upstream example establishes basic connectivity. Extend a local test application to carry the diagnostic request over SST. Observe a fresh grant, a successful authorized request, a routine withdrawal at Auth, the decision for a fresh key request, and the documented behavior of an existing session. Use a local test configuration and record the actual policy expiry, session-key lifetime, and endpoint behavior. If the pinned version behaves differently from the model, update the model and paper and keep the original test evidence.
2. **Implement all three service policies.** Compare authenticated-session behavior, role plus expiration at execution, and role plus the same expiration and the current incident. Keep roles, operations, messages, workload, and underlying session the same for the latter two. Both should account for locally known withdrawals. Use half-open lifetimes so an operation executed exactly at expiration is denied. Give simultaneous local closure and execution a declared ordering. Keep the check and simulated effect together. Store a request ID so duplicate entries can be distinguished from distinct requests.
3. **Keep intended authority separate from onboard knowledge.** The test harness records when the crew closes an incident and when a ground withdrawal is issued. The service receives only locally observed events and updates actually delivered to it. Exercise timely execution, closure in the queue, a request for incident A during incident B, and a ground withdrawal delayed until connectivity returns. Test arrival on both sides of an update. Include a case with local event-processing delay. The checked-in CSV gives expected outcomes for eight boundary cases. For the final runs, derive reference labels independently from the scenario event log. The offline replay assumes immediate onboard closure and cannot validate an implementation guarantee.
4. **Use a credible comparison.** Sweep grant lifetime from issuance, and use the best fixed-expiration results at comparable useful completion. Include an inexpensive control that checks whether *any* alarm is open. It helps isolate the value of identifying the specific incident. If an onboard per-incident cancellation already matches the proposed check, report where the mechanisms are equivalent and compare cost. Never credit SST with the application-level incident check.
5. **Run the actual study.** Start with RR-1, then the held-out RR-3 window. Compare representative timestamps, units, and the distinction between cabin and ground-control values with the official EDA export when available. Archive the official inputs and their own checksums if used. Add additional disjoint periods where feasible. Freeze workloads and tuning choices on development data. Save the same request/event stream for every policy. Vary onboard queue delay and ground communication interruption separately. Justify ranges or label them as sensitivity tests. Save random seeds for stochastic workloads. Compare checks in the same process for local overhead and across an actual local SST connection for end-to-end timing. Include warm-up, repetitions, and machine details. Simulate long communication delays using an experiment clock.
6. **Export evidence to the paper.** Write one command in this repo to regenerate plots, tables, the result text fragment, and a small manifest linking each output to input hashes, code version and run IDs. Copy those small products into the paper repo under `generated/`. The paper should build independently after export. Keep raw data, dependencies, credentials, scratch logs, and experiment code out of the manuscript repo.

## Outcomes to report

| Quantity | Denominator or interpretation |
| --- | --- |
| Useful completion | Requests that were originally authorized and remain useful at the scheduled effect time. Show how many of these are actually fulfilled. |
| Obsolete fulfillment | Requests initially authorized whose incident is closed or whose authority was withdrawn before the scheduled effect. Show how many are fulfilled. Separate local closures from ground withdrawals. |
| Overall completion | Also report originally authorized requests fulfilled while still useful divided by all originally authorized requests. This shows what queue delays alone cost. |
| Local overhead | Report median and 95th-percentile measured latency and sample count. Separate the application decision, the authenticated local exchange, and any modeled delay. |
| Generalization | Give counts and paired differences by mission window and incident. Replaying one trace with multiple seeds does not create independent space missions. |

A useful first figure plots obsolete fulfillment against useful completion over fixed lifetimes, with per-period counts available. A second figure or table can show how delay in receiving local or ground updates changes the result. State when fixed expiration suffices, when preserving the incident identity helps, and how far these findings depend on the chosen workload. A zero difference can be an informative result.

## Deliverables for the local agent

Keep runnable code, tests, source pins, normalized inputs, provenance, and run manifests in this repository. Provide a one-page pilot summary and a reproducibility command. Update the manuscript with only findings supported by recorded runs. If SST setup or an external download fails, diagnose it and continue the independent replay, data checks, and manuscript work. Clearly label any evidence that could not be obtained.
