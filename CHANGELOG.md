# Changelog

## Configurable completion rules · 14 December 2026

- Added a localized visual builder, private simulations, evidence notes and explicit approval for contest, category, section and article rules. A plan combines up to six distinct criteria using All or Any.
- Added strict historical baselines, bounded revision checkpoints, participant and bot deltas, word estimates and reference fingerprints. Profiles link to the original, observed and qualifying evidence.
- Added selected-section pools, manual confirmation, held slots, release decisions, rule-specific expiry and provisional scoring with a byte range, article maximum and human quality input.
- Extended read-only rule discovery in Arabic, English and French. Kept both Arabic Great Contest scenarios protected. No production schema or schedule changes.
- Added 60 tests, including Arabic browser checks. All 267 passed. See [validation](docs/VALIDATION.md) and [measurement limits](docs/COMPLETION.md).

## Concurrent reservation audit · 14 December 2026

- Bound completion to the first qualifying historical revision. Added public edit-flag checks, separate size and signed author evidence, and conservative treatment of unresolved cases.
- Added configurable thresholds and calculation modes for other contests. Kept development independent of creation size.
- Added scenario-specific slot ranges, historical evidence and private exports. Preserved both simulations and all approval safeguards.

## V2 organizer workflow · 14 December 2026

- Added one-click analysis, source detection, private templates, validated setup import, bulk actions and an Arabic-first six-area dashboard.
- Added a per-contest queue, resumable verification batches, explicit waiting and review counts, and approved refreshes on the existing scheduler.
- Added private comparisons with evidence, profiles, timelines, exports, human review and a public synthetic guide.
- Bound production OAuth redirects to the registered public consumer. Added regression tests for exchanged fields and live redirect verification.
- Added migration 0003 with two new tables and support for older encrypted archives. Preserved the protected draft hold.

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
