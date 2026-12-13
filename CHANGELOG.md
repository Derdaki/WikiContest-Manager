# Changelog

## 0.2.0 Toolforge public preview · 13 December 2026

- Deployed the existing application on the dedicated Toolforge account. Fixed the WSGI callable, configured MariaDB and scheduled sync, encrypted backups and expired-session cleanup.
- Added automated isolated SQLite restoration, a separate MariaDB recovery drill, HTTPS and browser checks and a one-time OAuth owner handoff for unowned drafts.
- Added a server-side hold and two simulation shortcuts for the Arabic Great Contest, task-specific deadlines, scoped rule suggestions and provisional score exports.
- Distinguished uncreated titles from unavailable histories, preserved historical review links, coalesced matching registration states and required public identity evidence for stray slot markers.
- Configured the registered Wikimedia OAuth consumer through private Toolforge prompts. Added live redirect and cookie checks plus isolated callback, organizer, Arabic setup and logout tests. The Great Contest has no active policy.

## 0.1.0 development preview · 13 December 2026

- Introduced independent contests, bounded discovery, source adapters, revision checkpoints and capacity replay.
- Added Arabic-first pages, English and French message catalogs, simulation, private reviews, appeals, exports and preliminary points.
- Added a Great Contest draft preset, historical visibility checks and aggregate comparison reports.
- Fixed baseline pagination, namespace whitespace handling, later-edit completion regression, repeated hidden revisions and browser form origin handling.
- No production release or live monitoring.
