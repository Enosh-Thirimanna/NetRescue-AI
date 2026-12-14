# NetRescue AI | Planning review
Read docs/Scope.md first. This package contains proposed requirements and blank evidence forms. Run py -3.12 storage.py for an offline storage check. No GUI build yet.

## Architecture decision
|Criterion|A • Electron + React + Tailwind + Recharts + FastAPI|B • Python + PySide6 + PyQtGraph + SQLite|
|---|---|---|
|Time and maintenance|Two languages and API contracts|One language and direct module calls|
|Windows packaging|Electron Builder plus packaged Python service, startup and shutdown coordination. MySQL adds provisioning.|PyInstaller folder build, then installer with shortcuts. Verify Qt plugins on Windows.|
|Experience|Flexible web styling|Native controls, keyboard navigation and custom status cards|
|Performance risk|Browser processes and local API overhead|Worker scheduling and chart redraws need testing|
|Tests|Frontend, API, integration and installer|Pytest, Qt interaction, database and installer|
|Academic fit|Closer to proposal §10. Electron is additional.|Simpler individual delivery. Student confirmed lecturer agreement.|

Selected B for the nine-day interval. Use a rule engine with a documented decision table. Defer scikit-learn until there is adequate independent labelled data and approval. Keep Python, Pytest and Git. Use a single local database writer. SQLite assumes one workstation. Neither option has been benchmarked here.

## Windows CMD
Run the included read-only inventory first. Keep local paths private.
    
    check-windows.cmd

If Python 3.12 x64 is installed, open CMD in this folder. Otherwise install Python 3.12 x64 with the launcher or agree on another compatible interpreter.

    py -3.12 -m venv .venv
    .venv\Scripts\activate
    python -m pip install --upgrade pip
    python -m pip install PySide6 pyqtgraph pytest pytest-qt pyinstaller
    python -m pip check
    python -c "import PySide6, pyqtgraph, sqlite3; print('Imports OK')"
    python -m pip freeze > requirements-lock.txt

If py is missing, check the launcher installation. If no wheel matches, check interpreter version and architecture before changing dependencies. No Node or database server is planned for B.

For a new empty project only, after review and approval, run the following. For an existing repository, copy these files into its working tree after checking for conflicts and skip git init.

    git init -b main
    git status
    git add README.md docs .gitignore check-windows.cmd storage.py schema.sql
    git diff --cached
    git commit -m "docs: define monitoring scope and guided diagnosis evaluation"
    git remote -v

Only after confirming the intended remote and authorizing publication, use git push -u origin main. Review personal details before publishing. Keep raw evidence outside Git.
