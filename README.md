# NetRescue AI • Windows desktop preview 0.2
T.H.D Enosh Kavishka • 2022/ICTS/33 • University of Vavuniya • TICT3153

This milestone lets a technician review a small authorized device inventory. It does not send network probes. Monitoring, diagnosis, incidents, exports, packaging and field evaluation are pending.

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

## Keep the incremental Git history
Before editing files, run from the extracted NetRescue directory in CMD. This creates a sibling working copy. Use it for subsequent changes. Do not run git init or commit the bundle.

    git clone -b main history.bundle ..\NetRescue-work
    cd ..\NetRescue-work
    git remote remove origin
    git log --oneline
    git status
    Start.cmd

The local commits identify Codex as author. No GitHub repository was created. After creating an empty repository and checking the URL, replace YOUR_USER with your GitHub username.

    git remote add origin https://github.com/YOUR_USER/netrescue-ai.git
    git push -u origin main

Review the scope, dated plan, evaluation protocol and initial SRS in docs. PySide6 Essentials and its shiboken6 dependency are used for development. Review Qt licensing and include applicable third-party notices before distribution.
