# Delivery plan • 14 December 2026
Completed planning review, proposed scope, initial traceability and test design. Student confirmed revised proposal and Option B. No remote repository yet. Machine inventory pending. Local storage smoke test passed in Linux. Windows verification, participant results and builds pending. Defects unknown. Next task is to validate one technician workflow and finalize the SRS.

## Ordered backlog and review gates
Decisions confirmed on 14 December. The assignment gives 23 December without a cutoff time. Aim to finish on 22 December. Review each increment on Windows and record the result before moving on.

|December|Priority and user outcome|Exit evidence / proposed commit|
|---|---|---|
|14|P0 technician confirms problem, scope and constraints|SRS, activity diagram and decision record • docs: define requirements|
|15|P0 admin sets up local accounts and registers devices|Role denial, restart and first packaged launch • feat: add local accounts and endpoints|
|16|P0 technician sees live measurements and history|Compare real probes with independent checks • feat: monitor registered endpoints|
|17|P0 technician receives one persistent incident|Boundary and repeat tests • feat: track threshold incidents|
|18|P0 technician follows evidence to a next check|Decision table and contradictory cases • feat: guide diagnosis|
|19|P0 technician records decisions and exports history|CSV round trip and offline rehearsal • feat: report incident outcomes|
|20|P0 evaluator compares labelled trials|Freeze rules and save anonymized results • test: evaluate guided diagnosis|
|21|P0 users complete tasks, student addresses errors|Consent records kept private, retests and clean Windows install • fix: address observed usability issues|
|22|P0 evaluator can reproduce the demo|Finish report, manual, README, screenshots, poster, name board and backup video • docs: prepare Expo submission|
|23|P0 submit and verify links before cutoff|Submission receipt and final checklist|

P1 after core verification only: theme controls, optional traceroute, notification preferences and PDF. P2 defer discovery and trained ML. Keep required settings, help, logs and CSV. If delayed, drop extras immediately and discuss any reduction in mandatory coverage with the lecturer. Recruit volunteers early. Test packaging before polishing. Use a local service for an offline demonstration.

## Process choice
Waterfall gives clear sign-off but delays usability feedback. Prototyping clarifies confusing screens but cannot validate live probes alone. Spiral prioritizes risks but repeated formal analysis takes time. Individual Agile increments allow a real probe, packaging trial and user feedback early. Keep a dated record of goal, change, test, issue, decision and next step for each increment.

## Expo gate
A4 portrait with title, student details, 2–3 problem points, 2–4 solution points, actual stack, verified features and outcomes, tested QR to accessible GitHub or demo. Bring name board, charged laptop, charger, local test service and backup recording. Demonstrate normal operation, manual service stop, incident, evidence, recommendation, manual restoration and history. Check access while signed out.

## 14 December • 0.2 review
Windows 10 build 19045, 3823 MB physical RAM, Python 3.15 x64, Git 2.55.0 and VS Code 1.150.0 reported. Use a local service instead of a VM initially. Preview covers FR1 and part of FR2. Removal is limited by foreign keys. Add archival and pause before storing live history. Pending Windows review, real network experiments and packaging. Next task after review is background collection.
Linux Python 3.12.16 and Qt bindings 6.12.1 offscreen tests passed for account creation, navigation, logout, role restrictions, device validation, duplicate rejection and editing. Storage smoke test passed. Windows launcher unverified.
Day 02 • Rebuilt monitoring from 7f95bca. Five Linux offscreen tests passed including simulated ping samples and a real loopback TCP connection. Windows ping verification pending.
