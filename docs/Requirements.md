# Initial SRS and traceability • draft
Small authorized networks, one Windows workstation. Administrators manage accounts, settings and targets. Technicians run approved checks, inspect evidence and record outcomes. Team leads review exported reports. Validate permissions with users. An endpoint is a named host with an optional service port. An incident is a persisted episode of abnormal measurements.

|Proposal|Component|Acceptance test • all pending|
|---|---|---|
|FR1|Accounts|T01 Create first admin, verify salted password hash, sign out, reject invalid login and block technician account changes.|
|FR2|Devices|T02 Add name, host, category, port and interval. Reject duplicate host/port and invalid ports. Search, edit, pause and remove with confirmation. Preserve history.|
|FR3|Worker|T03 Compare five timed probes with independent observations. Show successful mean RTT, last success, loss and TCP result. Distinguish paused, unknown, degraded, reachable and unreachable.|
|FR4|History|T04 Restart and compare latency, loss and availability charts and table with stored timestamps.|
|FR5|Thresholds|T05 Test below, equal and above configured limits, repeated timeouts, service failure and intermittent loss. Log skipped probes separately.|
|FR6|Incidents|T06 Two consecutive abnormal windows open one ID with time and severity. Further identical failures update it. Two healthy windows record observed recovery.|
|FR7|Checks|T07 Run bounded adapter, gateway, ping, DNS, configured TCP and authorized external checks. Show time, result and explanation. Test offline and timeout paths.|
|FR8|Evidence|T08 Reopen an incident and match each check to its endpoint, time and measured value.|
|FR9|Reasoning|T09 Compare ordered explanations with predeclared cases. Withhold unsupported causes and return inconclusive on conflicting evidence.|
|FR10|Guidance|T10 Display a reason and next step. Confirm or reject and record the technician's conclusion separately.|
|FR11|Timeline|T11 Acknowledge, add notes, close and retrieve the original evidence, status and resolution time after restart.|
|FR12|Reports|T12 Compare filtered summary and CSV with stored problem, evidence, recommendations and final outcome.|

## Proposed quality checks
- Performance T13. With five registered endpoints, navigate and pause during timeouts. Target visible feedback within one second. Time each check and enforce its configured deadline.
- Reliability T14. Restart after a committed write. Simulate storage failure and show a health warning without inventing measurements. Log errors without credentials.
- Usability T15. Test status text without colour, keyboard navigation, accessible labels, first-run help and plain-language guidance with volunteers.
- Security and safety T16. Validate targets, restrict operations by role, use parameterized storage and fixed subprocess argument lists. No scanning, arbitrary commands or network changes.
- Explainability T17. Trace each suggestion to observed facts and show unavailable evidence. Do not display probability estimates.
- Deployment T18. Install, launch via shortcut without a terminal, verify local data creation, close workers, restart and uninstall on Windows.

## Proposed activity diagram
```mermaid
flowchart TD
 A[Sign in and select registered endpoint] --> B[Collect and validate checks]
 B --> C{Valid observations?}
 C -->|No| D[Show unknown and log reason]
 C -->|Yes| E[Save measurements]
 E --> F{Persistent breach?}
 F -->|No| G[Refresh history and recovery state]
 F -->|Yes| H[Open or update incident]
 H --> I[Run relevant read-only checks]
 I --> J{Consistent evidence?}
 J -->|Yes| K[Explain ranked possibilities]
 J -->|No| L[Explain uncertainty]
 K --> M[Suggest next check]
 L --> M
 M --> N[Technician records outcome]
 N --> O[Save timeline and report]
```

Proposed interfaces include a desktop dashboard, local database, OS adapter and probe interfaces, and CSV export. Separate UI, configuration, access control, collection, diagnosis, incident storage and reporting. A missing measurement stays unknown. Loss is unanswered probes divided by probes actually sent. Exclude paused periods from availability and report unknown periods separately.
