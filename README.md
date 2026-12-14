# WikiContest Manager

An independent open-source Wikimedia community project initiated by **DERDAKI ILIAS**. No Wikimedia Foundation endorsement is implied.

An Arabic-first Django application for reviewing reservations across Wikipedia contest pages. It records public revision changes, replays assignments chronologically and groups continuous excess into reviewable episodes. No Wikimedia edits, automated warnings, penalties or winner announcements.

**[Open WikiContest Manager](https://wikicontest-manager.toolforge.org/)** · [Database health](https://wikicontest-manager.toolforge.org/health/) · [Release status](PROJECT_STATUS.md)

[Try the synthetic demo](https://wikicontest-manager.toolforge.org/demo/) · [Analyze a contest](https://wikicontest-manager.toolforge.org/analyze/) · [دليل المنظّمين](docs/AR.md)

V2 lets an organizer sign in with Wikimedia, enter a contest page and limits, and follow private historical analysis in the browser. The existing Toolforge worker discovers pages, recognizes common templates, tables and lists, and works through eligible article checks. Review uncertain sources, inspect interactive episodes and download private reports. New formats need validation.

[Wikimedia OAuth](docs/OAUTH.md) identifies the account. Roles are per contest. The [published Arabic Great Contest rules](https://ar.wikipedia.org/w/index.php?oldid=78516987) distinguish new articles from development. This contest remains protected in draft. A shared limit of three and separate limits of three and two are private simulations pending independent confirmation.

## Configure completion

Open **Settings → Completion rules** in an idle, unprotected draft. Choose a contest default, category, section or individual article. Combine size, whole-page growth, participant net bytes, percentage growth, words, added sources, a list marker or independent confirmation. Inspect the historical baseline and progress before approving a version. Capacity limits, expiry, manual release and provisional scoring are separate controls.

[Worked examples and limitations](docs/COMPLETION.md) · [العربية](docs/AR.md) · [English](docs/EN.md) · [Français](docs/FR.md) · [Verification report](docs/VALIDATION.md)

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
