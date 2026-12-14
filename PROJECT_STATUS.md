# WikiContest Manager V2

**14 December 2026 · Running on Toolforge** · Initiated by DERDAKI ILIAS · GPL-3.0-only

[Production](https://wikicontest-manager.toolforge.org/) · [Analyze a contest](https://wikicontest-manager.toolforge.org/analyze/) · [Guided demo](https://wikicontest-manager.toolforge.org/demo/) · [Health](https://wikicontest-manager.toolforge.org/health/) · [العربية](docs/AR.md) · [English](docs/EN.md)

## Current release · Advanced completion rules

The dedicated Python 3.13 webservice runs [f5d9ab1](https://github.com/Derdaki/WikiContest-Manager/commit/f5d9ab15b095fb720420b5aee1edbc528c3be59e). The [organizer guide](docs/COMPLETION.md) includes scope precedence, examples, approval steps, evidence limits and scoring. [Français](docs/FR.md) · [Field and deployment checks](docs/VALIDATION.md)

- The builder supports contest, type, section and article plans. Independent caps and section pools track simultaneous unfinished reservations. Expiry and manual release are configurable. The original protected simulations retain their separate behavior.
- Histories use a strict predecessor and subsequent revisions. Profiles show current progress, qualifying evidence, actor deltas, unresolved periods and proposal ranges. Human acceptance and quality assessment remain separate from completion.
- **267 tests passed**, including all 207 earlier tests. Dependency, lint, Django, migration, rollback and isolated MariaDB security checks passed. Both published static assets matched the tested files. HTTPS, health, the exact OAuth authorization redirect and two browser sizes passed after restarting only this webservice.
- The encrypted pre-release archive restored 10,255 rows in SQLite and a separate MariaDB schema. The post-release capture restored 10,255 rows in SQLite. The database needed no schema change. All three scheduled jobs remain in place. The hosting CLI deprecation warning remains open.
- Four contests remain drafts. There are no approved policies or materialized episodes. The original fixed cutoff is unchanged. The other requested analysis finished **870 of 870** title checks before deployment and remains partial at its original 14 December 2026, 12:36:45 UTC cutoff. Both held snapshots passed both simulations inside the live container. The deployment preserved 1,713 source revisions and 1,616 article evidence rows.
- Attribution measures signed changes, with missing bot flags and uncertain reversals flagged for review. Word counts and direct reference fingerprints are estimates. Complex transclusions, hidden or moved histories, custom scoring systems and retained-text authorship can require manual adjudication. Testing used synthetic authenticated sessions and public read-only checks. No personal OAuth consent was initiated, no participant findings were published and no Wikimedia edits were made.

## Earlier concurrent reservations update

The private simulation now displays unfinished assignments, completions, remaining slot ranges, uncertain cases, and historical potential violations separately. The protected preset uses the first verified participant revision at 4,000 eligible bytes, excludes bot additions and checks development by separate task markers. Other contests can configure the minimum and calculation basis. The shared and separate scenarios remain private. See [counting rules](docs/RULES.md) and [validation](docs/VALIDATION.md).

207 tests passed, including 27 concurrency regression cases. The original fixed snapshot remained unchanged. Both scenarios passed read-only replay inside the running web pod. The existing organizer-requested private analysis advanced from 300 to 400 of 870 checks after rollout without resetting its cutoff. No migration or schedule change was needed. An encrypted pre-update backup passed isolated restore. All four contests remained drafts without approved policies.

## Organizer workflow

Sign in with Wikimedia, enter a contest URL and limits, and choose Analyze contest. A private request goes to the existing Toolforge schedule. The organizer can review detected sources, watch progress, pause, resume, cancel, retry, refresh, inspect evidence and export reports in the browser. Technical settings remain available for unfamiliar formats. Existing drafts require an explicit request.

| Area | V2 behavior |
|---|---|
| Overview | Last snapshot, coverage, phase, source and article progress, failures, unresolved evidence and next eligible update. Actual start depends on worker availability |
| Participants | Search, sorting, active work, peaks, completions, profiles, review history and contribution links |
| Reservations | Filtered assignments, history, source revisions and completion evidence |
| Potential violations | Private scenarios, before and peak counts, excess, observed duration, source and diff links, interactive timelines and independent episodes. No automatic confirmation or penalty |
| Reports | Private CSV, XLSX, JSON, print and provisional scores. Scenario exports carry simulation metadata |
| Settings | Suggested rules with citations, source previews, bulk classification, advanced adapters, roles, audit history and reusable validated configuration |

## Production verification and initial V2 rollout

- The preceding release ran application revision [bf92904](https://github.com/Derdaki/WikiContest-Manager/commit/bf9290479527b9f84e577a86f3dbf88c694cff2f). The original pre-V2 revision was [31ba9cc](https://github.com/Derdaki/WikiContest-Manager/commit/31ba9ccf0fd3cc0f22140e4e4438c37bf7fa9233). The uWSGI buffer remains 16,384 bytes and request logging stays disabled.
- Before rollout, an encrypted capture was restored to a temporary ToolsDB schema. Migration 0003, rollback to 0002 and reapplication passed. The production migration added two tables and all pre-existing model counts matched the fresh 9,660-row backup. After deployment a new encrypted capture passed isolated SQLite and MariaDB restore checks. Temporary schemas were removed.
- At the initial V2 rollout all four existing contests remained drafts. One identity, three memberships, 1,660 source revisions and 1,346 article evidence rows were preserved. No live analysis requests, policy approvals or materialized episodes were introduced during deployment.
- The five-minute sync completed at 12:25 UTC after deployment without advancing the held snapshot. Existing schedules remain in place for encrypted backup at 02:17 UTC and expired sessions at 02:40 UTC. Backup rotation is seven days after successful creation. Independent offsite recovery remains open.
- The running web container, Django and a fresh non-followed HTTP redirect matched the registered public OAuth client and exact callback. An earlier field swap is now blocked before redirect. An account login is recorded from before the V2 rollout. Callback success, replay, expiry, CSRF and logout were exercised with simulated provider responses in isolation. The live checks covered the redirect, denial, unauthenticated boundaries and secure cookies. They did not perform a new personal consent exchange or independently audit the provider's secret rotation.
- The production homepage, health, guide, demo variants and assets returned HTTP 200. Anonymous access to private forms, progress, configuration, reports and data redirected to login. Chrome passed Arabic RTL, theme, calculator, demo evidence, language changes and cookie checks at 390×844 and 1280×800.

## Protected Arabic Great Contest

The [published reservation text](https://ar.wikipedia.org/w/index.php?oldid=78516987) distinguishes three new articles and two development tasks. A combined cap of three remains a second private simulation. Neither has been approved. The application blocks approval, activation, appeals and periodic monitoring for the protected contest pending independent organizer confirmation and a deliberate change to the hold. Only explicit private history requests are allowed.

The original unowned validation draft stays at 13 December 2026, 20:45 UTC. Its 815 checked source revision IDs and 746 title checks still leave eight historical flags and 48 uncertain completions. The updated simulation also holds 81 pre-assignment observations and one additional uncertain bot adjustment for review. Do not infer compliance, publish participant claims or treat missing evidence as proof. Use a separate draft for new observations. See [field validation](docs/VALIDATION.md).

## Test coverage and limits

- The original 180 tests passed locally, including desktop and mobile browser journeys through the simplified workflow. Checks covered approval gates, access separation, simulated OAuth, interrupted workers, retry and backoff, failed article checks, classification, imports, simulation evidence and exports. Ruff, dependency, Django and migration checks passed.
- Isolated MariaDB tests checked owner, organizer, reviewer, viewer and outsider access, CSRF and self-review. A synthetic organizer launched a private draft through the web interface. Replays, source previews and linked candidate rules were checked using the restored Great Contest tree and read-only public pages. No real participant findings were published.
- The Environment and Cedar samples validate registration structures only. Numeric acceptance codes, unusual layouts and unrecognized templates need confirmation. General template expansion, complete move/deletion and identity histories, and reliable development attribution beyond explicit evidence remain open.
- Each worker slice processes up to 100 eligible titles and yields across scheduler passes. A title check can finish without establishing completion. Replays rebuild from compact deltas. Large campaigns still need load tests and shared throttling. A separate security review, account lifecycle checks, retention policy and key recovery plan remain operational priorities.
- The current Toolforge webservice CLI warns about future deprecation. Plan a separate transition after validating its replacement.

[Deployment](DEPLOYMENT.md) · [Operations](docs/OPERATIONS.md) · [OAuth](docs/OAUTH.md) · [Privacy](PRIVACY.md) · [Security](SECURITY.md)
