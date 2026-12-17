# NetRescue AI • Windows desktop preview 0.6
T.H.D Enosh Kavishka • 2022/ICTS/33 • University of Vavuniya • TICT3153

## 0.6 • Reports and resolution history

Close NetRescue and back up %LOCALAPPDATA%\NetRescueAI\network.sqlite outside the Git repository.
For a 0.5 upgrade copy README.md, app.py, schema.sql, reports.py and test_reports.py into the project root.
Run .venv\Scripts\python -m unittest, then Start.cmd. New tables and indexes are added on launch.

Open Reports. Set the local date range (inclusive, initially one month through today), device and state.
Each incident occupies one row with its linked runs and reviews. Independent device checks have their own rows.
The date filter uses incident opening or manual run time. Later notes and reviews stay with that row.
Select a row to read the initial sample, diagnosis, guidance, reviews and technician timeline.
Use Refresh to take a fresh snapshot before export. Save draft notes before changing rows or filters.

Administrators and technicians can acknowledge once, add notes and close a recovered incident with a resolution.
Only close after reviewing the evidence. Closure is final in this preview. Acknowledged incidents remain active.
Monitoring still labels technical status Open or Recovered in Incidents. Reports shows the workflow state,
including Closed. Seconds to recovery and closure are measured separately from incident opening.

Export filtered CSV writes the displayed snapshot to a new UTF-8 file. Use a new filename for each export.
Potential spreadsheet formulas are prefixed with an apostrophe. The file includes private addresses and notes.
Keep it outside Git and anonymize before sharing. Large histories may take time to load.

## Previous release 0.5 • Guided diagnosis

This Windows source preview uses explicit rules. It does not train a model, change network settings or restart services.
For an existing 0.4 install, close the app and copy network.sqlite from %LOCALAPPDATA%\NetRescueAI to a private backup folder.
Copy only README.md, app.py, checks.py, diagnosis.py, incidents.py, monitor.py, schema.sql and test_diagnosis.py from the archive into the repository.
Keep .git and .venv. Start.cmd adds the diagnosis and review tables on launch. Run .venv\Scripts\python -m unittest to test with temporary data.

1. Select a row in Incidents (including Recovered) or Live monitoring. Open Guided diagnosis.
2. Leave comparisons empty for the first check. Optional reference checks connect only to an explicitly selected registered service.
   For a hostname with a port, select a known IP only if it is the same authorized service, registered separately on the same port.
3. Run checks. A separate Python process has a 30-second deadline. Adapter and first active IPv4 gateway context use Windows PowerShell.
   Loopback skips these checks. Name lookup uses the first resolved address. A single ping is not a loss estimate.
   A reference is supporting context and may use a different route. A missing check cannot prove failure.
4. Compare the original incident and fresh observations. Review hypotheses in suggested check order. Confirm, reject or mark unsure and record your own observation.
   Review history is local. Device history includes all checks for the device. Incident history filters by ID.
   Monitoring alone changes recovery status. A diagnosis is a separate snapshot. Paused devices allow history only.
5. For the local experiment, select the recovered Test Server on 127.0.0.1 port 8765. With the demo listener stopped, run checks.
   A refusal suggests checking the listener first. Start the server using the manual test below and run checks again.
   Expect a successful connection. Close and reopen the app to confirm both runs remain. Do not expose private evidence in public commits.

Known limits: English ping parsing, no route-specific gateway selection, no definitive cause inferred from a timeout alone.
Checks are for authorized machines only. Rule tests are separate from the seven-condition field evaluation in docs/Evaluation.md.


Open Live monitoring and start checks on authorized devices. Two workers measure five ping attempts and an optional TCP connection. Loss uses valid attempts only. RTT averages replies, counting Windows <1 ms as 1 ms. English ping output expected. Unknown or blocked ICMP does not prove device failure. Stop or sign out to end sampling. History shows the latest 100 stored samples. Reopen Overview to update counts.

## Windows 10 x64 development launch
Extract the whole ZIP. In the NetRescue folder double-click Start.cmd. The first run uses the installed Python 3.15 launcher, creates a private virtual environment and downloads Qt Essentials from PyPI. Leave the console open. Subsequent launches reuse this environment. No VM, external database or admin rights required. This is a source preview, not an installer.

If pip reports no matching distribution, retain the exact error. A fallback is to install Python 3.12 x64 alongside 3.15 and run these commands in this directory using CMD.

    py -3.12 -m venv .venv312
    .venv312\Scripts\python -m pip install -r requirements.txt
    .venv312\Scripts\python app.py

## Review checklist
1. Create a local administrator with a unique password of 12 or more characters. Do not share it. No reset function yet.
2. Add My laptop with address 127.0.0.1, no port and interval 30. Confirm a duplicate is rejected. Search for laptop, edit its name and restart.
3. Sign in again. Check that the device is still listed. Create a technician, sign out and verify that this technician can search but cannot edit.
4. Sign back in as admin. Remove the test row using the confirmation dialog. Record any issues in docs/tests.csv.

Database location is %LOCALAPPDATA%\NetRescueAI\network.sqlite. App roles restrict the interface. Anyone with direct database write access can bypass them. Use a trusted Windows profile. Passwords use PBKDF2-HMAC-SHA256 with individual salts. Keep the database and screenshots containing personal information private.

## Files and tests
app.py renders the Qt views. accounts.py validates local accounts and device input. storage.py loads schema.sql. Settings are stored locally. Run these after setup in CMD.

    .venv\Scripts\python test_preview.py
    .venv\Scripts\python storage.py

## Monitoring verification
Run .venv\Scripts\python -m unittest test_preview test_monitor. Compare loopback with ping -n 5 127.0.0.1 and check saved history after restart. Pause devices with history instead of removing them. Charts remain pending.

## Previous release 0.4 • Incident dashboard

Close the application and back up %LOCALAPPDATA%\NetRescueAI\network.sqlite before upgrading.
Copy app.py, monitor.py, incidents.py, schema.sql, test_incidents.py and README.md into the existing repository.
Start.cmd adds tables on launch. Existing history stays intact. Only new samples trigger incidents.
Run .venv\Scripts\python -m unittest after setup.

Start monitoring. The navigation count shows open incidents. Open Incidents and choose Open, Recovered or All.
Select a row for first failure and latest supporting evidence in local time. Failures counts abnormal samples.
Two consecutive abnormal samples open one incident per device and condition. Two healthy samples for that
condition mark observed recovery. Monitoring does not repair devices. Pausing or stopping adds no samples.
Incomplete ping samples interrupt ping streaks. Missing TCP results interrupt TCP streaks.
Skipped checks are logged separately in SQLite. No ping reply is a critical symptom, not proof of an outage.
No replies suspend latency and partial-loss evaluation. TCP is evaluated independently when configured.
Admin defaults are 150 ms and 20% loss, inclusive. Five pings give partial loss steps of 20% up to 80%.
Edits apply to new incidents. Open incidents retain original limits. Technicians can inspect results.

### Manual Windows test on your laptop
Use a free local port such as 8765. Add 127.0.0.1 with TCP port 8765 and interval 30 seconds.
Leave the service stopped. After two failed samples check for one TCP failure.
In a second CMD run the following from an empty temporary directory.

    mkdir "%TEMP%\NetRescueDemo"
    cd /d "%TEMP%\NetRescueDemo"
    py -m http.server 8765 --bind 127.0.0.1

After two successful samples check Recovered. Stop monitoring, then press Ctrl+C in the server window.
Restart the app and confirm the recovered incident is still listed. This test uses real local monitoring history.
