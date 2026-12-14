# NetRescue AI — Intelligent Network Monitoring and Guided Diagnosis Platform
**T.H.D Enosh Kavishka · 2022/ICTS/33 · University of Vavuniya · TICT3153 · ICT Expo 5.0**

## Approved scope and implementation notes | 14 December 2026
The original proposal remains unchanged. The student confirmed that the major changes decision applied to the original proposal and that the revision and native Python architecture were approved.

### Problem and intended outcome
A laboratory technician sees a failed service check. Is the computer unreachable, did the name lookup fail, or is only the application unavailable? The technician currently has to compare results from separate tools. A single incident should show what happened, why a particular explanation fits and which check would reduce uncertainty.

### Interpretation of objectives 3–8
Monitor manually registered devices and selected services. Use configurable thresholds and consecutive failures to open one incident per ongoing condition. Guide the technician through read-only checks, order supported explanations by the evidence, recommend the next check and record the technician’s decision. Evaluate whether these additional checks improve the first suggestion compared with an alert alone.

Guided diagnosis is the sole advanced feature. Thresholds belong to monitoring. Grouping repeated alerts is simple duplicate prevention. Ranking is a step inside diagnosis. No separate correlation model, fault prediction, automatic recovery or network changes are included. No trained model is claimed.

**Example.** A service fails by name. The same service responds at its known IP address and the configured name fails to resolve. Show “Name lookup failed”, show both results and ask the technician to verify the name and resolver. A failed ping alone cannot establish that a device is off. Conflicting observations should produce an inconclusive outcome.

### Data and evaluation
Collect measurements on the student's Windows laptop, own router and consenting test device. Use a private host-only Ubuntu VM for repeatable service and resolver tests if available. Otherwise use local test services and a second owned device on an isolated network. No campus production experiments. Record normal use separately from controlled trials. Keep generated fixtures in a separate dataset.

For proposal §9, retain labelled threshold checks as software verification. Report accuracy, precision, recall, F1 and false positive and negative rates where defined. Devote the main experiment to diagnosis. Record a known intervention before each test, compare both methods on the same cases and include failures. See Evaluation.md.

### Decision record
14 December 2026 • Student confirmed Option B. Preserve all twelve functional requirements and both quantitative evaluations. Any future removal of an evaluation or mandatory feature requires review.
