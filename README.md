# WikiContest Manager

An independent open-source Wikimedia community project initiated by **DERDAKI ILIAS**. No Wikimedia Foundation endorsement is implied.

An Arabic-first Django application for reviewing reservations across Wikipedia contest pages. It records public revision changes, replays assignments chronologically and groups continuous excess into reviewable episodes. No Wikimedia edits, automated warnings, penalties or winner announcements.

**[Open WikiContest Manager](https://wikicontest-manager.toolforge.org/)** · [Database health](https://wikicontest-manager.toolforge.org/health/) · [Release status](PROJECT_STATUS.md)

The public preview is deployed on Toolforge. The [Wikimedia OAuth consumer](docs/OAUTH.md) is registered and configured. The production sign-in button redirects to Meta. Each contest uses its own member roles. The [Arabic Great Contest rules](https://ar.wikipedia.org/w/index.php?oldid=78516987) distinguish new articles from special development. The supplied importer creates an unmonitored draft with **no** policy. The comparison commands are simulations only.

## Start locally

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python manage.py migrate
python manage.py collectstatic --noinput
python -m pytest -q
python manage.py runserver 127.0.0.1:8000
```

Open [the local landing page](http://localhost:8000/). The public calculator works without authentication. Protected pages require Wikimedia sign-in. The default login response without credentials is HTTP 503. Tests use isolated fixtures, never a production login shortcut.

## Documentation

- [Installation, commands and backups](INSTALL.md) · [Toolforge deployment](DEPLOYMENT.md) · [Administrator troubleshooting](docs/OPERATIONS.md)
- [دليل المنظّمين](docs/AR.md) · [Organizer guide](docs/EN.md)
- [Architecture](ARCHITECTURE.md) · [Rule semantics](docs/RULES.md) · [Parser adapters](docs/PARSERS.md) · [API](docs/API.md)
- [Research and validation](docs/VALIDATION.md) · [Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changes](CHANGELOG.md)

Licensed under [GPL-3.0-only](LICENSE). Vendored Wikimedia Codex 2.9.0 bidirectional CSS is GPL-2.0-or-later. IBM Plex Sans Arabic from Fontsource 5.3.1 is licensed under SIL OFL 1.1. Their notices are in contests/static. Public wiki content remains under its respective source licenses. Do not commit participant records.
