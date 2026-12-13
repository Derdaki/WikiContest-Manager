# WikiContest Manager · 13 December 2026

[Production preview](https://wikicontest-manager.toolforge.org/) · [Health](https://wikicontest-manager.toolforge.org/health/) · [Toolinfo 4110](https://toolsadmin.wikimedia.org/tools/id/wikicontest-manager) · [GitHub](https://github.com/Derdaki/WikiContest-Manager)

Independent GPL-3.0-only project initiated by **DERDAKI ILIAS**. The public application is online. The [Wikimedia OAuth consumer](docs/OAUTH.md) is registered and configured. Authentication does not confer organizer rights. The Arabic Wikipedia Great Contest is a protected, private draft with no members, policies, stored episodes or decisions. Both cap interpretations are simulations. No participant findings have been published and no wiki edits have been made.

## Deployment evidence

| Component | Verified outcome |
|---|---|
| Account and checkout | SSH, membership and effective identity verified for tools.wikicontest-manager. Cloned the existing repository into /data/project/wikicontest-manager/www/python/src |
| Runtime | Toolforge python3.13 image, virtual environment, Django 5.2, mysqlclient 2.3.2, WhiteNoise and collected static files. Fixed the WSGI callable required by the image |
| Data | MariaDB 10.6.22, utf8mb4_bin and 17 migrations including both application migrations. Verified fixed-cutoff rows and zero policies before and after a dedicated service restart |
| Transport | Public HTTPS, database health, guide, privacy and static files returned 200. Anonymous dashboard, API and export requests redirected to login. An empty OAuth callback returned 400. Login redirected to the Meta authorization endpoint with HTTP 302, S256 PKCE and the exact production callback. Meta redirected an anonymous browser to Wikimedia login. A simulated denial left the private route inaccessible |
| Protection | Production middleware checks, secure cookies, CSRF rejection, HTTPS redirect, CSP, framing and caching headers. Signing and backup keys are separate. Source and backup directories are private. No independent security certification |
| Workers | wcm-sync every five minutes. Successful runs skipped the held draft, preserving its cutoff and empty run history. wcm-backup at 02:17 UTC and wcm-sessions at 02:40 UTC are configured. Manual triggers of both daily schedules succeeded at 22:34 UTC, including another 4,413-row restore. Their first automatic daily executions are due on 14 December |
| Recovery | Encrypted backup created in the production runtime. The 4,413-row application snapshot passed isolated SQLite and MariaDB restorations with matching model counts. Temporary ToolsDB schemas were removed. Seven-day local rotation after successful backup. Separate offsite recovery remains open |

See [deployment](DEPLOYMENT.md), [operations](docs/OPERATIONS.md), [privacy](PRIVACY.md) and [security](SECURITY.md). The running webservice CLI issued a future deprecation warning. Plan a separate migration before retirement.

## Great Contest evidence

The [published reservation page](https://ar.wikipedia.org/w/index.php?oldid=78516987) distinguishes three new articles and two development tasks. The organizer-requested shared cap of three remains an alternative. Neither is enabled. The web controls reject policy approval, activation and queuing for this contest. The scheduled worker also skips it. A verified owner assignment will not remove this hold.

[Validation](docs/VALIDATION.md) uses a fixed cutoff of **13 December 2026, 20:45 UTC**. This snapshot is intentionally stale. There are 146 discovered candidates, nine selected sources, 815 public revision IDs checked, 746 article histories or title checks, 181 accepted registrations, 188 normalized names and 811 current assignments. The two current structural diagnostics were resolved with evidence. Eight historical flags and 48 uncertain completions remain visible. Another 81 size thresholds predate the recorded assignment. The two private replay outputs matched between SQLite and MariaDB. No official results or participant-level claims can be inferred.

## Implementation and remaining scope

| Priority and area | Delivered | Open work |
|---|---|---|
| P0 discovery and extraction | Bounded recursive prefixes, selected project and template links, redirects, page IDs, manual classification, table, template and list adapters, Arabic presets and preview | Arbitrary namespace graphs, general template expansion and independent validation of additional formats |
| P0 evidence and replay | UTC baselines, incremental checkpoints, parent gaps, visibility checks, combined counting across pages, deadlines, reverts, transfers, independent episodes, peak totals and revision links | Full historical identity, deletion and move chains, stronger long-worker fencing and larger workload tests |
| P0 rules and organizer workflow | Arabic RTL, setup, approval evidence, combined, task and section caps, separate task expiry, registration and release behavior, versioned policies and quality dashboard | Participant groups, richer eligibility, independently adjudicated unknowns and historical correction workflow |
| P0 access | Contest roles, conflict checks, private records, OAuth state and PKCE, no password fallback | Confirm consumer availability for additional accounts, rename handling and real session expiry. The existing draft is deliberately unowned |
| P1 discovery and simulation | Source-linked candidate rules, Arabic split-limit and deadline clues, two protected shortcuts, editable private simulations | General multilingual scope extraction and broader rule combinations |
| P1 review and reporting | Manual warnings, private appeals, deduplicated notices, filterable JSON, CSV, XLSX, Wikitext, printing, score exports and English and French catalogs | Preferences, digests, shared throttling, validated config import, full localization and operational alerting |
| P1 scoring | Creation and size evidence, explicit development markers, frozen points per accepted task and provisional ranking | Net-growth attribution, quality and reference measures, adjustments, bonuses and final approval |
| P2 additional projects | Two other Arabic registration samples | Other project types, category and contribution feeds and end-to-end community validation |

## Tests and release gates

- 157 local tests passed, including isolated Chrome at 390×844 and 1280×800. The mobile Arabic form test created a disposable contest, configured a list source, ran both queue passes, saved a policy, activated the fixture and logged out. Ruff, dependency checks, Django checks and migration drift checks passed.
- The live browser tests verified RTL rendering, calculator updates, language transitions, dark mode, no horizontal overflow and secure session cookies on both viewport sizes.
- In the production image, an isolated MariaDB exercise checked five role and membership scenarios, private API and export access, CSRF and self-review denial with synthetic identities. No synthetic accounts were added to the production database. Three further tests passed in a new, disposable ToolsDB schema using simulated provider and wiki responses. They covered callback denial and expiry, replay rejection, session rotation, CSRF and logout invalidation, plus an Arabic contest from setup through discovery, classification, parser preview, queue, rules, activation, delegation, pause and archive. The temporary schema was removed.
- The dedicated service was restarted after the maintainer supplied the client values through hidden SSH prompts. The production configuration check passed. A successful user-authorized profile exchange remains to be confirmed.
- Preserve the draft and comparison evidence. Independent organizers must confirm the actual rules and review disputed histories and completion criteria before any monitoring decision. A future release must intentionally remove the hold after that confirmation.
- Establish an approved retention and key recovery plan, independent security review and larger-scale operational checks before broader rollout.
