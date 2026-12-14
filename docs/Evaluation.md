# Field protocol
Ask a consenting technician which fault happened most recently, which checks they ran in order, what took longest, what evidence they needed and who may change device settings. Record anonymized answers and translate each confirmed need into a requirement. No interviews have been conducted here.

## Trial design
1. Obtain permission. Record a normal session on an owned laptop and router. Check whether the phone responds when awake before selecting it. Use device aliases. Keep IPs, raw logs and participant records in private/.
2. If available create one Ubuntu VM with a host-only adapter. Use the host as observer. Verify a known test name, IP and local service before each trial. Use an isolated virtual gateway for gateway experiments. Never alter the production router. If resources are insufficient, use a local service and spare device, documenting unavailable scenarios.
3. Pilot separately. Freeze thresholds, baseline, rules and labels before evaluation. Target three separate restored runs for each of seven conditions below. Randomize order and record actual counts. One run is one case. Do not count repeated pings as independent trials.
4. Before viewing the diagnosis, record the intervention and verify it independently through the VM console, service log or controlled impairment settings. Restore manually and verify the normal state after each case. If intervention fails record invalid with reason. Keep missed alerts in the denominator.
5. Store normal observations as real, induced sessions as controlled and offline fixture copies as synthetic. For fixtures vary delay and dropped replies in copies only. Report synthetic checks separately. A future trained model would require independent held-out sessions.

|Condition|Independent evidence|Expected safe interpretation|
|---|---|---|
|Normal|Reference service running and responding|No alert|
|Endpoint disconnected|Test guest adapter manually disconnected, gateway available|Endpoint path unavailable, power unknown|
|Local path lost|Isolated observer link disabled, peer verified healthy|Local connectivity issue|
|Delay|Known added delay on isolated test link|High latency, cause unresolved|
|Loss|Known drop setting on isolated link|Packet loss, cause unresolved|
|DNS failure|Test resolver stopped, direct service works|Name resolution issue|
|TCP failure|Test listener stopped, name and host checks pass|Service unavailable|

Add an intermittent trial alternating impaired and normal windows and a conflicting-evidence fixture. Verify duplicate suppression and inconclusive handling separately.

## Scoring
The baseline uses only the first alert. Map ping timeout to endpoint path, name error to DNS, failed connection to service, and delay or loss to the matching symptom. No alert means normal. The proposed method compares adapter, gateway, peer, direct service and name results. Prioritize a failed local link over downstream symptoms. Prefer a DNS explanation only when direct access works. Record ties as inconclusive unless a check resolves them.

For binary alerts count TP, FP, TN and FN per valid labelled run. Accuracy = (TP+TN)/N, precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN), FPR = FP/(FP+TN), FNR = FN/(TP+FN). Mark zero denominators undefined.

Compare first-choice hits on the four known fault classes (endpoint, local path, DNS and service) using the same trials for both methods. Report top-three hits for guidance using only supported candidates. Count missing or inconclusive suggestions as misses and disclose their rate. Report delay and loss separately as symptom recognition. Record median elapsed time from starting checks to displayed guidance, timeouts and step count. Show raw counts beside percentages. Small controlled trials cannot establish enterprise performance.

## Usability
Invite 3–5 consenting volunteers. Ask each to add a device, read status, identify a problem, run checks, explain the next step, reopen the incident and export a report. Record unaided success, seconds, errors and help per task. Ask for ease, clarity and satisfaction from 1 (poor) to 5 (excellent), then ask what confused them. Document a change and repeat the affected task.
