# Five-minute Windows demonstration

## Before the audience arrives

Open PowerShell in the configured project folder containing `start.ps1`. For a new installation, complete [Windows setup](WINDOWS_SETUP.md) first.

~~~powershell
$env:DATABASE_URL = "postgresql://32kis@localhost:55432/returniq_demo"
& 'C:\Program Files\PostgreSQL\17\bin\pg_isready.exe' -h 127.0.0.1 -p 55432 -d returniq_demo
Get-NetTCPConnection -LocalPort 8081 -State Listen -ErrorAction SilentlyContinue
~~~

If the project dashboard is already running, reload it. If port 8081 is free, start the existing cluster and dashboard with `.\start.ps1`. Do not launch a second instance or stop an unknown listener.

~~~powershell
Start-Process 'http://127.0.0.1:8081'
Start-Process '.\ReturnIQ-360.pbip'
~~~

Skip the second line if Desktop is already open. Connect DBeaver to returniq_demo on 127.0.0.1 port 55432. Open [the live SQL script](demo/RETURNIQ_LIVE_DEMO.sql) and use Ctrl+Enter inside one section at a time. Clear report slicers and refresh.

## The demonstration

- **0:00–0:45** Explain that Olist provides historical orders. Every return and refund is generated. Start on Executive Overview using Ctrl+Click.
- **0:45–1:30** Run section A in DBeaver. Point out the fixed historical item count and current return count.
- **1:30–2:15** For a read-only rehearsal use the latest existing batch. For a deliberate live write click Simulate 10 once, wait for success, and run A again. Expect ten more cases and the same historical count. Never use Reset as part of this walkthrough.
- **2:15–3:15** Run B and C to show new case IDs and decisions. D shows the money. E follows the events of one case. If the browser times out, check A before trying again.
- **3:15–4:30** In Desktop choose Home → Refresh and wait. Compare the all-runs totals with Risk and Finance. Explain the lifecycle and refund hours.
- **4:30–5:00** Select 10% and 20% on What-if. Explain that these are hypothetical savings. Finish with the Quality checks and clear the selection.

Afterward close Desktop without saving temporary selections. Use `.\stop.ps1 -DashboardOnly` to stop Flask alone. Use `.\stop.ps1` only when all database clients are finished and the cluster can stop. Do not run setup, import or migrations during the presentation.
