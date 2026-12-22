# Recorder study protocol

A crew member authorizes a diagnostic agent to record a specified vent during one incident. A request may still be queued when that incident ends. The study asks whether the recorder can distinguish a useful request from an obsolete one with the information available at execution.

## Workload and evaluation split

1. **Development.** The [pilot](PILOT.md) used RR-1. The oldest grant for a useful RR-1 request was 3,900 s old at execution. The minimum grant validity period that retained every useful request was therefore 3,901 s. The [design lock](../data/design-lock.json) and [workload](../examples/study.json) fix the original validity criterion, alarm, request intervals, delays and sensitivities. Reproduction checks the lock against the pilot.
2. **Evaluation.** RR-3 was held out. The additional RR-5 and RR-6 periods start on the first full UTC day after each mission's initial table observation. RR-4 had no time array. RR-5 supplied one constant value and no complete incident. We retain the empty cohort.
3. **Exploration.** After inspecting the original four weeks, we selected the next two missions with time arrays, RR-7 and RR-9. The [extension](../examples/extension.json) starts each window 15 calendar days after the first recorded date. The [source notes](SOURCES.md#rr-7-array-order) document the alternative RR-7 table replay.

The window includes the start and excludes the end. We omit null readings, split at gaps over ten minutes and never interpolate. At each observation the generator computes the deviation from the mean of at least nine preceding samples in the last hour. A nonpositive deviation arms the alarm. A deviation of at least 150 ppm opens an incident and a nonpositive deviation closes it. Only complete incidents produce grants. A final incomplete incident can still change the alarm visible to a pending request.

## Events and authority

[The workload generator](../tools/workload.py) issues requests at opening and every 900 s while authority persists. Each issue produces delays of 0, 30, 300, 900 and 3,600 s. Executions outside a segment are omitted. The paired delays share their underlying incident. They are dependent observations.

The nine scenarios per week cover the primary rule, closing at +75 or −75 ppm, absolute opening and closing levels of 3,200 and 2,900 ppm, local delays of 300 and 900 s, and withdrawal delays of 0, 300 and 1,800 s. In withdrawal scenarios, ground control withdraws authority 60 s after every third complete incident opens if it remains open then. New requests stop at withdrawal. The recorder learns of the change only on delivery.

A trusted controller advances simulated time and delivers local events before executions at the same instant. Opening B replaces A. A late closure naming A leaves B open. A separate evaluator uses the original event times. Neither its labels nor its clock come from the requesting client.

## Policy comparison

The [recorder](../service/recorder.js) rejects duplicates, retains the authenticated peer on enqueue and checks the session at release. A permit appends one in-memory record tagged with request, policy, grant validity period and execution time. Each arm sees the same delivery history and requests.

| Policy | Decision at execution |
| --- | --- |
| Session | Require an active authenticated channel and a valid modeled session. |
| Fixed expiration | Require a matching agent, operation and incident, no delivered withdrawal, and grant age strictly less than the validity period. |
| Any alarm | Apply fixed expiration and require an open incident. |
| Named incident | Apply fixed expiration and require an open incident matching the grant. |
| Grant cancellation | Apply fixed expiration and invalidate the grant at closure or replacement. |

The grant validity period `T` is recorded in seconds as `ttl_s`. A grant issued at `g` expires at `g + T`. For integer grant ages, evaluating `T = 1` and one second above each distinct age covers every expiration outcome. The main comparison applies the RR-1 value to all weeks. A separate analysis derives the minimum period retrospectively for each week with useful requests.

Each incident has a distinct grant. Under identical deliveries, the named-incident and grant cancellation policies agreed.

## Recorded and reconstructed evidence

The [selected SST capture](../evidence/sst-recorder-experiments/run.json) identifies the implementation and archived files. [The lifecycle record](../evidence/sst-recorder-experiments/lifecycle.json) shows a one-hour delegation and a 20-minute key. The grant response contained 20-minute validity strings and zero numeric validity fields. The returned key had a relative duration of 1,200,000 ms and an absolute deadline about 20 minutes away. A fresh key request failed after withdrawal while the original channel answered a ping. The simulated 24-hour session horizon is separate from those observations.

The client submitted requests over authenticated loopback. A separate benchmark rotated the five policies across three batches of immediately useful requests. Each batch discarded 50 warm-ups and kept 200 samples per policy. Server time covers the decision and append after dequeue. Client time covers serialization through the reply. No modeled delay, handshake, image processing or persistence contributes to those intervals.

For every mission and scenario, `make reproduce` writes the following files under `outputs/study/<mission>/<scenario>/`.

| File | Role |
| --- | --- |
| `schedule.json` | Local events, submissions, execution times and grant validity periods in `meta.ttls`. |
| `reference-events.json` | Original scenario events, including changes still in transit. |
| `requests.csv` | Per-request labels computed from the original history. |

Each line of [decisions.jsonl.gz](../evidence/sst-recorder-experiments/decisions.jsonl.gz) gives a mission, scenario, request ID and five policy strings. Character *i* records the decision for the validity period at index *i* in `meta.ttls`. A one means one simulated recording started. [The verifier](../tools/summarize.py) reconstructs every decision from delivered events, compares schedule hashes and checks the journal counts against [recorded receipts](../evidence/sst-recorder-experiments/schedules.json).

## Denominators

- **Useful completion** divides useful effects by all requests whose incident and authority persist at execution.
- **Obsolete fulfillment** divides obsolete effects by all requests whose incident has closed or whose authority has been withdrawn. Closure takes precedence when both apply. The ground-only cohort contains withdrawals during an open incident.
- **Overall useful completion** divides useful effects by all requests originally authorized and retained for evaluation.

Empty rates remain blank. The [exhibit guide](../ARTIFACT.md) maps the result files to the paper. The [camera model](HABITAT_POLICIES.md) has a separate identifier and no temporal alignment with the CO₂ weeks.
