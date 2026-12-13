# WikiContest Manager · 13 December 2026

Independent project initiated by **DERDAKI ILIAS**. Development preview. Local testing complete for the implemented subset. **Production acceptance remains open**. No automatic monitoring of the Great Contest has been authorized. Do not activate a policy on that contest.

## Delivery

| Area | Status | Evidence or remaining gate |
|---|---|---|
| Repository | GPL-3.0 source | [Derdaki/WikiContest-Manager](https://github.com/Derdaki/WikiContest-Manager) |
| Stack | Working locally | Python 3.13, Django 5.2, SQLite, two application migrations, WhiteNoise, Codex CSS |
| Discovery | Implemented with limits | Same-project roots, prefix continuation, bounded project links and templates, redirects, page IDs, classification, hierarchy and manual inclusion. General graph traversal and arbitrary namespaces remain incomplete |
| Extraction | Implemented for selected formats | Configurable template, wikitable and list adapters, previews, selected Arabic and multilingual signatures, deterministic diagnostics. No general template expansion or universal parser |
| Identity | Partial | Authenticated Wikimedia subjects and prior login names, normalized participant names and limited article aliases. Need full historical account and move reconciliation |
| Replay | Implemented | Baseline, inclusive incremental resume, UTC deltas, evidence, releases, ownership changes, reverts, deadline events and simultaneous edits. Missing-source and visibility checks included |
| Rules | Partial | Aggregate, task, section, time, registration and threshold rules. Versioned approvals and in-memory simulations. Need independent per-task expiry, participant groups, arbitrary logical combinations and richer eligibility |
| Organizer UI | Implemented subset | Arabic RTL, English and French catalogs, light/dark, keyboard forms, dashboard, timelines, data quality, filters, administration, appeals. Some technical labels, errors and statuses remain English |
| Human review | Implemented subset | Scoped roles, self-review denial, immutable decision entries, manual warnings, private appeals. No automatic edits. Direct adjudicated corrections to historical source facts and independent orphan-record resolution still needed |
| Scoring and article checks | Partial | Size, creation/author evidence, developed status markers, points per accepted task, provisional ranking. No net growth attribution, word/reference/link or Wikidata checks, manual score adjustments, bonuses or final approval |
| Notifications | Partial | Internal deduplication of new sources, rule changes, episodes, failures, some quality flags, expiry, repeats and appeals. Need user preferences, stale alerts, daily and weekly summaries |
| Reports and API | Partial | Authenticated JSON v1 with paging, CSV, XLSX, Wikitext and current-view printing. Settings duplication and config export. Need schema-validated import, dedicated score reports and shared throttling |
| Other projects | Pending | Tested registration variants on two additional Arabic contests. No end-to-end Commons, Wikidata, Wikisource, Wiktionary, hashtag, category or contribution-feed adapter |
| Workers and storage | Local only | Per-contest lease, resumable checkpoints, job command, targeted visibility check, backup and clean-restore test. Need runtime benchmarks, stronger multi-worker fencing, production retention and offsite backup drills |
| Deployment | Blocked | SSH maintainer login verified. Preferred tool allocated to another team. Dedicated account and OAuth approval pending. Production URL and project directory unverified |

## Real validation

See [revision sources and methodology](docs/VALIDATION.md). At 20:45 UTC on 13 December 2026, 146 distinct candidates, nine selected sources, nine processed, 815 public source revisions, 181 accepted registration names, 188 names across history, 810 current assignment rows, 108 uncertain completions and two current parser diagnostics. The draft is a historical snapshot. No active policy. No findings about identifiable participants have been published.

## Verification

- 133 automated tests passed with a locally installed Chrome executable, including two isolated headless browser runs at 390×844 and 1280×800. Zero failed or skipped in the final run. Includes role isolation, self-decision refusal, appeal confidentiality, CSRF, formula handling, OAuth state and mocked token flow, browser forms, parser samples, chronological replay, retries and interrupted workers.
- Repaired initial baseline pagination, URI length, template whitespace, visibility rechecks, later article edits and CSRF origin handling. Full regressions pass. No manual Wikimedia password collection or wiki edit requests.
- Ruff, pip check, migration drift, Django checks and offline production settings checks passed. The latter used temporary settings and did not contact MariaDB.
- Real read-only discovery, incremental boundary and source revision ID audit succeeded. SQLite backups and restored copies passed integrity and foreign key checks, with matching revision, person, record, article and policy counts.
- Local live HTTP probes returned 200 for landing, CSS and health, 302 for private routes and 503 for login without OAuth. No production web, job, OAuth, database, backup or restart verification.

## Remaining release work in order

1. Obtain a dedicated tool, verify the account and register identity-only OAuth. Follow [deployment](DEPLOYMENT.md) and [operations](docs/OPERATIONS.md). Keep the existing bot entirely separate.
2. Test against real MariaDB and approved OAuth, including account rename conflicts and session expiry. Rehearse backup, rollback, source deletion and crash recovery. Establish a retention period and independent security review.
3. Have organizers independently label a stratified sample of vacant, active, cancelled, completed and transferred work. Resolve ambiguous identities, missing histories and completion criteria. Confirm attribution and time limits separately. Keep the two policy interpretations as simulations only.
4. Close the partial items above before claiming wider support. No date for production acceptance has been set.
