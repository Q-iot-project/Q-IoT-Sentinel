# Native Windows dashboard lab

Use a normal PowerShell session in a fresh checkout. No Docker, WSL,
database credentials or global service changes are required. Use Python
3.13 (the API image uses 3.13.5), Node 24 with npm, PostgreSQL 16 with
initdb and pg_ctl, and Mosquitto 2 with mosquitto_passwd. The launcher
checks PATH and standard Program Files directories. Keep ports 8000 and
5174 free. The first run needs internet access for packages.

    python frontend/windows_lab.py --preflight
    python frontend/test_windows_lab.py
    python frontend/windows_lab.py

Use --check on the launcher for a bounded demo that exits after verification.
The launcher creates a temporary virtual environment, a frontend copy, a
password-protected PostgreSQL cluster and a loopback Mosquitto broker with
the repository ACL. It runs the PQC and frontend tests before seeding,
starts the existing API, bridge, three publishers and Vite, and submits
offline network references. It sets the MQTT port in each publisher process
only. No shared schema or project environment file changes are needed.

Open http://127.0.0.1:5174, choose API, enable Auto refresh and check
AI Intelligence. PASS requires the three device IDs in devices, readings
and sensor predictions plus a network prediction through the UI proxy.
Allow 20 consecutive samples for the first sensor window. PQC runs as a
separate local experiment. ML/QML comparisons and PQC tables are saved
measurements. This does not create a live alert feed or encrypt MQTT with PQC.

Press Ctrl+C in the original console for cleanup. Data in the temporary
cluster is discarded on normal exit. Avoid force-closing the console as
it can leave processes or private temporary files behind. Never share
password files or environment variables. A failed check is not a pass.
Three offline launcher tests mock native tools and check readiness and
cleanup. They do not establish Windows end-to-end compatibility.
