# Read API v1

Owners and organizers can request the people, reservation and episode resources with a private scenario parameter. The separate scenario applies independent limits of three new and two development tasks. The combined scenario uses a shared three. These read-only responses have private_simulation metadata. A people row includes counts.unfinished, counts.completed, counts.uncertain and counts.slots. Each slot entry includes scope, limit, used, uncertain, minimum and maximum remaining. Article evidence includes completion_at, completion_rid, completion_size, eligible_bytes and participant_net when available. An uncertain_end denotes a loss of verification. Standard exports without a scenario use stored snapshots.

Use a Wikimedia-authenticated same-origin browser session. Anonymous requests redirect to login. Unrelated accounts receive 404. Insufficient roles receive 403. An in-process budget of 90 protected API or POST requests per minute per identity applies. There is no bearer-token endpoint.

GET /api/v1/1/people/ returns meta, total, page, pages and rows. Replace 1 with the contest ID. Pages hold 100 rows. Other resources include reservation, event, episode, issue, quality, scores, config and decisions. Viewers have dashboard access only. Reviewers can export regular reports. Config, decisions and private simulated episodes require owner or organizer membership.

GET /c/1/progress/ returns state, phase, next eligible run, source progress and article counts to members. CSRF-protected POST /c/1/analysis/ accepts only start, pause, resume, cancel and retry. No command text or arbitrary endpoints are accepted.

GET /c/1/configuration/ exports a schema 2 setup. POST to the same path saves a private template. Import via /analyze/ validates allowed fields, project URLs, dates, source scope, adapters and limit ranges, then queues a new private draft. Legacy /api/v1/1/config/ is a reference report.

GET /api/v1/1/episode/?scenario=combined and GET /export/1/episode.xlsx?scenario=separate use private, transient scenarios when available. The configured scenario uses proposed limits. Filtering supports person and q. No review decision or notice is created. Spreadsheet and JSON metadata label simulations. The standard episode resource contains materialized policy records only.

GET /api/v1/1/scores/ returns provisional totals for accepted work. The metadata indicates whether scoring is enabled. Each decision retains the policy points at approval. GET /export/1/scores.xlsx and /export/1/scores.csv require reviewer, organizer or owner membership. Evidence fields on reservations include a reason for pending checks, the qualifying revision and size when available, and the prior root revision for pre-contest history. The quality dashboard links to historical anomalies separately.

Supported query fields include q, page, person, state, kind, source (page ID), from and to (ISO calendar dates in UTC). People support min and sort by name, -active, -episodes or -peak. Records support sort by participant, article, at, -at or state.

GET /export/1/reservation.xlsx uses the same filters. Suffixes include csv, xlsx, json and wiki. JSON remains paginated. Other exports require at most 10,000 rows. Printable HTML uses the current browser view. Spreadsheet values are protected against formula prefixes. Rule evidence notes may be sensitive. Keep exports private.

GET /health/ runs a database probe and returns status ok or HTTP 503. It does not certify current synchronization, source coverage or OAuth availability.

## Completion evidence

The private reservation data object may carry rule, rule_version, checks, original_size, baseline_rid, baseline_at, observed_size, size_rid, participant_net, other_bytes, bot_bytes, unattributed_bytes, recent_edits, qualification_checks, completion_at, uncertain_periods and score_range. An unknown observation or remaining amount is null. A held task still occupies capacity. The proof_key binds a decision to an assignment and rule. It grants no permissions.

Organizer-only scenario=configured applies the private saved plan to the current snapshot in memory. JSON, CSV and XLSX scenario metadata include the configuration and cutoff. The authenticated HTML builder at /c/&lt;id&gt;/builder/ requires a CSRF-protected POST, current configuration revision and independent organizer privileges to change a rule. There is no public write API.
