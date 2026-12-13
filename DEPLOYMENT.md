# WikiContest Manager on Toolforge

[Production](https://wikicontest-manager.toolforge.org/) · [Health](https://wikicontest-manager.toolforge.org/health/) · [Dedicated account](https://toolsadmin.wikimedia.org/tools/id/wikicontest-manager) · Toolinfo 4110 · GPL-3.0-only

The dedicated deployment uses Python 3.13, Django, WhiteNoise, MariaDB on ToolsDB and the Jobs Framework. The checkout is at /data/project/wikicontest-manager/www/python/src. The maintainer has registered the [Wikimedia OAuth consumer](docs/OAUTH.md). Public pages work without it. Keep credentials out of source and logs.

## Inspect before any change

```sh
ssh derdakiilias@login.toolforge.org
id -Gn
become wikicontest-manager
test "$(id -un)" = tools.wikicontest-manager || exit 1
test "$HOME" = /data/project/wikicontest-manager || exit 1
cd "$HOME"
umask 077
git -C www/python/src status -sb
git -C www/python/src rev-parse HEAD
toolforge webservice status
toolforge jobs list
```

Never run a service-wide cleanup or use a different tool account. Check [Toolforge accounts](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Tool_Accounts) and [Python hosting](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Web/Python) before provisioning.

## Existing installation

The initial clone used https://github.com/Derdaki/WikiContest-Manager.git and branch main. These one-time commands assume a fresh dedicated home and stop if a checkout already exists.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
test "$HOME" = /data/project/wikicontest-manager || exit 1
cd "$HOME"
umask 077
test ! -e www/python/src || exit 1
mkdir -p www/python private/backups
git clone https://github.com/Derdaki/WikiContest-Manager.git www/python/src
printf '[uwsgi]\ndisable-logging = true\nlog-5xx = false\n' > www/python/uwsgi.ini
toolforge envvars create WCM_HOST wikicontest-manager.toolforge.org
toolforge envvars create WCM_PRODUCTION 1
printf '%s\n' 'Enter the signing key at the hidden prompt'
toolforge envvars create WCM_SECRET >/dev/null 2>&1 || exit 1
printf '%s\n' 'Enter the independent backup key at the hidden prompt'
toolforge envvars create WCM_BACKUP_KEY >/dev/null 2>&1 || exit 1
```

Toolforge provides the database credentials. The database name is the dedicated ToolsDB user plus two underscores and wikicontest. The [ToolsDB guide](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Database) describes the account prefix. The database uses utf8mb4 and utf8mb4_bin. For a fresh account only, the following creates an empty database and refuses an existing name.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
cfg="$HOME/replica.my.cnf"
host=tools.db.svc.wikimedia.cloud
prefix=$(mariadb --defaults-file="$cfg" -h "$host" -Nse "SELECT SUBSTRING_INDEX(USER(),'@',1)")
printf '%s' "$prefix" | grep -Eq '^s[0-9]+$' || exit 1
mariadb --defaults-file="$cfg" -h "$host" -e "CREATE DATABASE ${prefix}__wikicontest CHARACTER SET utf8mb4 COLLATE utf8mb4_bin"
```

The current environment has WCM_HOST set to wikicontest-manager.toolforge.org, WCM_PRODUCTION set to 1, a random WCM_SECRET signing key and a separate WCM_BACKUP_KEY for authenticated encryption. A new installation needs at least 64 random bytes for signing, encoded for text, and a URL-safe base64-encoded 32-byte Fernet key. Provision privately with the interactive toolforge envvars create command. Preserve the backup key separately before rotation. Never print values to a shared console. The optional OAuth variables are described in [the handoff](docs/OAUTH.md).

## Runtime and updates

Back up before an upgrade. Check for running workers and review migrations in a separate database. Pull only a reviewed revision into the dedicated clean checkout. For a new clone create the virtual environment inside the Python image. Run the following runtime commands in the python3.13 webservice shell or a one-off python3.13 job. The selected image has mariadb_config and lacks pkg-config.

```sh
set -eu
test "$(id -un)" = tools.wikicontest-manager
cd "$HOME/www/python"
umask 077
test -d venv || python3 -m venv venv
. venv/bin/activate
cd src
export MYSQLCLIENT_CFLAGS="$(mariadb_config --cflags)"
export MYSQLCLIENT_LDFLAGS="$(mariadb_config --libs)"
python -m pip install -r requirements.txt mysqlclient==2.3.2
python -m pip check
python manage.py check --deploy
python manage.py migrate --plan
python manage.py migrate
python manage.py migrate --check
python manage.py collectstatic --noinput
python manage.py check_deployment
```

To enter the runtime for these commands, use the following from the bastion. Review the incoming commits first and require a clean checkout. Exit the runtime when finished.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
test -z "$(git -C "$HOME/www/python/src" status --porcelain)" || exit 1
git -C "$HOME/www/python/src" fetch origin main
git -C "$HOME/www/python/src" log --oneline HEAD..origin/main
git -C "$HOME/www/python/src" merge --ff-only origin/main
toolforge webservice python3.13 shell
```

The runtime imports app from src/app.py. The uWSGI configuration in www/python/uwsgi.ini disables request logging to reduce callback exposure. The service was started with toolforge webservice python3.13 start. For an update use only the dedicated account and run the following from the bastion.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
toolforge webservice python3.13 restart
toolforge webservice status
curl -fsS https://wikicontest-manager.toolforge.org/health/
toolforge jobs show wcm-sync
toolforge jobs show wcm-backup
toolforge jobs show wcm-sessions
```

The webservice CLI emitted a deprecation warning. The working deployment remains on that CLI. Plan a separate migration to the Jobs webservice interface before retirement. No second webservice is required.

## Existing schedules

The [Jobs Framework](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Jobs_framework) runs the following commands. These are recreation instructions only if the named schedule is absent.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
run="www/python/venv/bin/python www/python/src/manage.py"
toolforge jobs run wcm-sync --image python3.13 --command "$run sync" --schedule "*/5 * * * *" --timeout 1200 --retry 1
toolforge jobs run wcm-backup --image python3.13 --command "$run archive_db" --schedule "17 2 * * *" --timeout 1800 --mem 1Gi --retry 1
toolforge jobs run wcm-sessions --image python3.13 --command "$run clearsessions" --schedule "40 2 * * *" --timeout 300 --retry 1
```

The worker skips drafts. The Arabic contest is held for simulations and has no active policy. The private import contains only the fixed-cutoff contest, source, normalized revision and article evidence. Derived records were rebuilt in MariaDB. No authentication records or decisions were imported. Do not schedule explicit backfills for this contest.

From the development environment run python ops/https_check.py and python ops/browser_check.py. The browser check uses Playwright and WCM_BROWSER or its installed Chromium. Recheck the database counts after restart and inspect only private, redacted logs. See [recovery and troubleshooting](docs/OPERATIONS.md).
