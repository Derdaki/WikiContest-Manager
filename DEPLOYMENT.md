# Toolforge deployment runbook

This procedure has not been run on production. The [preferred name](https://toolsadmin.wikimedia.org/tools/id/wikicontest) belongs to another team. Use the following only for a new dedicated tool. Never modify an existing bot account.

## Account and OAuth

1. Sign into [Toolforge admin](https://toolsadmin.wikimedia.org/) with the existing developer account. Under Tools select Create a new tool. Check and request wikicontest-manager if still available. Describe the independent read-only monitor and link the [repository](https://github.com/Derdaki/WikiContest-Manager). Check your membership after reconnecting to SSH. Follow [Toolforge accounts](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Tool_Accounts). If the name changes, adjust all commands and the callback.
2. Register a confidential, multi-user OAuth 2 client using [Meta consumer registration](https://meta.wikimedia.org/wiki/Special:OAuthConsumerRegistration/propose). Choose authorization code and refresh token as specified in the [authentication guide](https://www.mediawiki.org/wiki/Wikimedia_APIs/Authentication). Request basic identification only, without email, private information, edit or admin grants. Set the exact callback to https://wikicontest-manager.toolforge.org/oauth/callback/ after tool allocation. Await approval. The client uses state, PKCE S256 and [Meta's profile endpoint](https://www.mediawiki.org/wiki/Extension:OAuth). Tokens are discarded after sign-in.
3. Keep client values private. Use interactive envvar prompts. Omit OAuth prompts until approved. Login fails closed without them.

## Install

Based on the [Django guide](https://wikitech.wikimedia.org/wiki/Help:Toolforge/My_first_Django_OAuth_tool), [ToolsDB guide](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Database) and [Jobs Framework](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Jobs_framework). Verify image availability before installing.

```sh
ssh derdakiilias@login.toolforge.org
id -Gn
become wikicontest-manager
test "$(id -un)" = tools.wikicontest-manager || exit 1
cd "$HOME"
umask 077
toolforge jobs list
toolforge jobs images
webservice --backend=kubernetes python3.13 status
test ! -e www/python/src || exit 1
mkdir -p www/python
git clone https://github.com/Derdaki/WikiContest-Manager.git www/python/src
toolforge envvars create WCM_PRODUCTION 1
toolforge envvars create WCM_HOST wikicontest-manager.toolforge.org
toolforge envvars create WCM_SECRET
toolforge envvars create WCM_OAUTH_ID
toolforge envvars create WCM_OAUTH_SECRET
```

Use a password-manager-generated signing key with at least 64 random characters. Do not overwrite any existing service. Expected project directory is /data/project/wikicontest-manager/www/python/src.

Create a private database using the assigned prefix. Determine the numeric account ID with SELECT USER() in sql local. Replace s12345 below with the returned database username, preserving the two underscores. Never display credential files.

```sh
sql local
```

```sql
SELECT USER();
CREATE DATABASE s12345__wikicontest CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
exit
```

```sh
webservice --backend=kubernetes python3.13 shell
cd "$HOME/www/python"
python3 -m venv venv
. venv/bin/activate
cd src
python -m pip install -r requirements.txt mysqlclient==2.3.2
python -m pip check
python manage.py check --deploy
python manage.py migrate --plan
python manage.py migrate
python manage.py showmigrations
python manage.py collectstatic --noinput
python manage.py sync
exit
```

The WSGI module is src/app.py. WhiteNoise serves collected files only. Keep sources, home, logs and backups out of static directories.

## Web and jobs

Run only as the dedicated account. The periodic command skips drafts. Keep the real integration in draft. The example manual backfill and verification use contest ID 1. Replace with the selected contest ID.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
webservice --backend=kubernetes python3.13 start
webservice --backend=kubernetes python3.13 status
toolforge jobs run wcm-sync --image python3.13 --command "www/python/venv/bin/python www/python/src/manage.py sync" --schedule "*/5 * * * *" --timeout 1200
toolforge jobs list
toolforge jobs show wcm-sync
toolforge jobs logs wcm-sync
tail -n 80 "$HOME/uwsgi.log"
curl -fsS https://wikicontest-manager.toolforge.org/health/
curl -sSI https://wikicontest-manager.toolforge.org/contests/
curl -sSI https://wikicontest-manager.toolforge.org/api/v1/1/people/
```

Expect JSON status ok and login redirects for anonymous protected requests. Check real HTTPS, the OAuth callback, role isolation, CSRF forms, RTL rendering, downloads and worker execution. Never share logs containing OAuth callback codes or participant details.

```sh
toolforge jobs run wcm-backfill --image python3.13 --command "www/python/venv/bin/python www/python/src/manage.py sync --contest 1 --articles 100" --wait 1800
toolforge jobs run wcm-visibility --image python3.13 --command "www/python/venv/bin/python www/python/src/manage.py verify_history 1" --schedule "17 2 * * *" --timeout 1800
toolforge jobs logs wcm-backfill
toolforge jobs show wcm-visibility
```

Use these maintenance commands individually. Restarting a cron job may trigger it immediately. Delete only the named schedule when deliberately disabling it. Do not flush the namespace.

```sh
toolforge jobs restart wcm-sync
toolforge jobs delete wcm-sync
webservice --backend=kubernetes python3.13 restart
webservice --backend=kubernetes python3.13 status
curl -fsS https://wikicontest-manager.toolforge.org/health/
```

Verify that data survives restart and the next job advances checkpoints without duplicates. See [rollback and backup](docs/OPERATIONS.md).
