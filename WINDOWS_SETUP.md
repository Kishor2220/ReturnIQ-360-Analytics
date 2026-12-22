# Installation and upgrades

## First installation

On Windows, install [Python 3.11 or later](https://www.python.org/downloads/windows/) and [PostgreSQL 17](https://www.postgresql.org/download/windows/) including the command-line tools. The launcher can try WinGet for missing tools. If an installer requires administrator access, approve only the software you intend to install. Open a new PowerShell window after installation. Power BI Desktop is optional for Flask and required for the PBIP report.

Extract to a local folder you can write to. In PowerShell, open the folder containing the scripts and run the following command.

```powershell
.\start.ps1
```

If local policy blocks the script, review the downloaded files and follow your computer's policy for trusted local scripts. The launcher creates a virtual environment, prepares a private PostgreSQL cluster and prints the dashboard URL and report path.

On Linux or in Codespaces, run `bash start.sh` as a regular user. On Debian or Ubuntu install `python3-venv` if needed. The helper may request sudo to install PostgreSQL 17. Use private port forwarding for the web dashboard only. A Windows Desktop report needs a PostgreSQL server it can reach. A Codespaces loopback address points to the remote machine.

## Existing Windows installation

1. Stop the old version with its own stop script. Close Power BI and DBeaver. Keep a separate backup of the old folder and a logical dump.
2. For a Git checkout with no local changes, update from main with `git pull --ff-only origin main`. For a standalone folder, keep it intact and restore a trusted dump in a new checkout.
3. Existing project clusters without a generated credentials file use the old role `32kis` and the existing PostgreSQL password file. For another owner, set `$env:RETURNIQ_DB_USER` before starting. Preserve the original password file. A missing credentials file for a previously managed install must be recovered from your private backup.
4. Run `.\start.ps1`. Before upgrading an older schema, the launcher creates a private dump in `data/backups/`, checks its archive listing and applies the reporting changes in a transaction. No historical case or event is deleted. The earliest case per item contributes to active totals.
5. Check active requests plus excluded repeats against the original case count. Run the [verification commands](DATABASE_GUIDE.md).

## Power BI and database access

New setups create a private `data/.returniq-credentials.json`. Use the value named `bi_password` only for the `returniq_bi` login. The application uses its separate owner account. Existing installations retain their existing BI password. Never share the private file or include it in a screenshot.

Use database authentication, server `localhost:55432` by default and database `returniq_demo`. Open the PBIP path printed at startup. The sample or a custom database port uses a generated report under `data/powerbi/`. Save design edits in the root template because startup regenerates the local copy.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| PostgreSQL tools missing | Set `$env:RETURNIQ_PG_BIN = 'C:\Program Files\PostgreSQL\17\bin'` or the actual version 17 bin folder. |
| Database port busy | Check which project is running. To start a separate copy, set `$env:RETURNIQ_PORT = '55439'` before launch. The project remembers the selected port. Use the printed report path. |
| Web port busy | Use the printed URL, or set `$env:RETURNIQ_WEB_PORT = '8085'` before starting. |
| Authentication failed | Confirm the folder, role and port. Legacy Windows installations use `%APPDATA%\postgresql\pgpass.conf` with a matching localhost entry. |
| Missing Olist input | Supply all nine filenames from [the importer](returniq/scripts/import_olist.py). A partial CSV folder stops setup. |
| Unfinished restore | Keep the pending database for inspection. Correct the source and retry in a clean checkout on a free port. |
| Dashboard error | Check `logs/dashboard.log`, `logs/portable-dashboard.log` and `logs/postgresql-runtime.log`. Confirm the last committed run before retrying. |

On Linux, use `export NAME=value` for the same environment settings.
