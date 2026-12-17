# Local agent brief for IEEE SPACE 2027

## Research question

Build a reproducible software experiment for a prospective paper, **Authorizing Delayed Diagnostic Requests in a Space Habitat**. When a crew member authorizes a diagnostic agent to request a detailed recording during one simulated cabin CO₂ incident, can the habitat complete useful requests on time and prevent a queued request from starting a recording after that incident closes?

Start from the public Paragon–ASU DASHARA project description for the operational motivation. Use the public Secure Swarm Toolkit (SST) for authenticated communication and delegation. The proposed integration is a research prototype. The study requires no flight hardware, nonpublic grant material, crew participants, or paid model API. A scripted diagnostic agent gives all policies the same workload. The local coding agent can automate the entire computational evaluation.

## Start with a pilot

1. Read the references below. Inspect SST's current end-to-end examples in a separate checkout, record the commit, and run one existing client/server test. Confirm the behavior of new key requests and of an already-open authenticated session following a grant withdrawal.
2. Use NASA's Environmental Data App to export raw time-point tables for two nonoverlapping mission periods with usable **ISS cabin** CO₂ values. Record the mission IDs, units, timestamps, sampling cadence, missing values, source URLs, and checksums. Keep ground-control readings separate. If the app needs a browser for CSV export, use its Data Tables interface. A labeled synthetic fixture is sufficient for unit tests while working on data import.
3. Build a local service that accepts an authenticated request to start a **simulated** high-rate recording. Record the decision and simulated effect. For the pilot, implement three cases with known expected behavior. A timely request arrives while the incident is open. A pending request arrives after local closure. A request from the first incident arrives during a second incident. A new incident must have its own identifier. Then test a fourth case in which a ground-issued withdrawal has not yet reached the habitat.
4. Demonstrate a real SST session and one exported cabin trace before expanding the experiment. Record which events and timings were observed, scripted, or modeled. If an input or integration is unavailable, report exactly which claims can still be tested with the remaining inputs.

## Compare policies on identical requests

| Policy | Decision made by the habitat service |
| --- | --- |
| Existing SST session | Use SST's implementation and its normal key validity checks. Verify behavior from the pinned source and tests. |
| Role and expiration | Check the permitted operation and a fixed grant expiration at execution. Sweep grant lifetimes, and retain the best fixed-expiration results. |
| Role, expiration, and incident | Apply the same checks, then verify that the incident named in the request is still open according to the habitat's latest information. |

Keep the underlying authenticated channel, ordinary role privileges, and workload identical for the last two policies. The incident check is application logic. Attribute its effect separately from SST's authentication and key management. Run the check with and without SST locally if needed to isolate its cost. Model the ground link separately from the onboard queue. In the ground-only withdrawal case, all local policies receive the update at the same modeled time. A system cannot act on an undisclosed change.

## Generate evidence

- Specify an alarm rule for constructing **simulated incidents** from cabin measurements. Fix it before the main comparison. Use multiple disjoint periods, with one or more held out for the final evaluation. Report sensitivity to incident duration, onboard queue delay, grant lifetime, and ground-link outage. Ground-link and crew events are scenario inputs. Use wall-clock measurements only for actual implementation costs.
- Compare the proportion of obsolete requests fulfilled and the proportion of originally valid requests completed while still useful. Define denominators, label local closures separately from ground-only withdrawals, and report counts per period and variation across periods. Show the tradeoff across expiration settings and report local decision latency, including its 95th percentile.
- Look for two results. Determine when fixed expiration performs just as well. Then test whether short-lived but obsolete requests and longer-lived but still-useful requests overlap enough that no fixed expiration serves both groups well. Quantify how often this occurs in the tested workloads. Include counterexamples and neutral results. A hand-built sequence can establish that a case is possible, but cannot estimate its frequency in spaceflight.
- Preserve one-command reproduction, dependency versions, raw run records, generated figures, and a short methods report. Have the reproduction command regenerate tables and figures from the recorded inputs. Keep measured, modeled, and assumed values distinct. No experiment should require a person to respond to a prompt after setup.

## Paper handoff

Write a one-page summary of the pilot and a draft outline. Identify which conclusions survive the strongest expiration baseline and which depend on an assumed crew workflow. State that public ISS environmental telemetry supplies a realistic background signal. It contains no labeled Paragon scrubber failures, authorizations, or crew actions used in this study. Ask the authors to review the operational example, novelty against their existing work, and interpretation. No submission or external communication is part of this task.

## Starting sources

- [NASA STTR Phase I public award for DASHARA](https://www.sbir.gov/awards/220269)
- [NASA Environmental Data App](https://visualization.osdr.nasa.gov/eda/) and [NASA's instructions for downloading time-point tables](https://github.com/nasa/OSDR_Tutorials/blob/main/source/pages/guides/environmental_data_application.md)
- [SST source and existing end-to-end tests](https://github.com/iotauth/iotauth) and [documented delegation, revocation, and key validity](https://iotauth.github.io/docs/dynamic-access-control/)
- [Mirfarah et al., 2026, experimental study of communication delay and agent interruption in a deep-space habitat testbed](https://ntrs.nasa.gov/citations/20260005281)
- [IETF RFC 9396, OAuth 2.0 Rich Authorization Requests](https://datatracker.ietf.org/doc/rfc9396/), for prior art on expressing operation-specific permissions
- [IEEE SPACE 2027 call](https://ieeespace.org/call-for-papers/), [dates](https://ieeespace.org/important-dates/), and [author instructions](https://ieeespace.org/submission-guidelines/). The paper deadline is January 31, 2027. The limit is six pages including references.
