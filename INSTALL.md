# Installation

Use Python 3.13. Windows PowerShell from a new checkout follows. On Linux see the [README](README.md).

```powershell
py -3.13 -m venv .venv
$env:PATH="$PWD\.venv\Scripts;$env:PATH"
python -m pip install -r requirements-dev.txt
python -m pip check
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check
$env:WCM_BROWSER="C:\Program Files\Google\Chrome\Application\chrome.exe"
python -m pytest -q
python manage.py runserver 127.0.0.1:8000
```

WCM_BROWSER enables both headless Chrome tests. Without it they are skipped. For development SQLite data and the persistent signing secret go to an excluded local directory. Set WCM_DATA to a private writable absolute directory to change it. Keep one stable value across web, worker and maintenance processes. Run the server on loopback. Django's development server must never be used in production.

Use the [OAuth instructions](DEPLOYMENT.md) with a separate approved development consumer and a callback exactly matching http://localhost:8000/oauth/callback/ if permitted by the issuer. Otherwise use a dedicated HTTPS development deployment. Set WCM_OAUTH_ID and WCM_OAUTH_SECRET through the process environment. The example file is documentation. No local password login exists.

After signing in, find the numeric Wikimedia subject under My contests. Use it as the owner argument. The following commands use example contest ID 1.

```sh
python manage.py great_contest --owner SUBJECT
python manage.py sync --contest 1 --articles 100
python manage.py verify_history 1
python manage.py compare 1
python manage.py snapshot 1 comparison.html
```

Review discovered pages, registration and templates before applying rules. Repeat bounded article passes as needed. A pass processes the oldest checked titles first. Public evidence can be missing or change. These commands never send Wikimedia edits. The comparison output is private. Save the HTML outside the repository. The recurring worker runs with python manage.py sync and skips drafts, archived and paused contests. Use a different owner or an independent organizer for decisions involving participants.

## SQLite recovery

Use fresh private destinations. Both commands perform SQLite integrity and foreign-key checks. Restore never overwrites a working database.

```sh
python manage.py backup /private/wcm/backup-01.sqlite3
python manage.py backup /private/wcm/recovered/contest.sqlite3 --restore-from /private/wcm/backup-01.sqlite3
```

Stop this application's local worker and web process, point WCM_DATA at the recovered directory, then run migrate, check and verify_history. A fresh signing secret invalidates prior signatures. Keep the former directory until verification. Restrict access and remove obsolete backups under the retention procedure.
