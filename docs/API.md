# Read API v1

Use a Wikimedia-authenticated same-origin browser session. Anonymous requests redirect to login. Unrelated accounts receive 404. Insufficient roles receive 403. An in-process budget of 90 protected API or POST requests per minute per identity applies. There is no bearer-token endpoint.

GET /api/v1/1/people/ returns meta, total, page, pages and rows. The numeric segment is the contest ID. The page length is 100. Other resources are reservation, event, episode, issue, quality, scores, config and decisions. Viewer membership allows dashboards only. Reviewers can export contest data. Only organizers and owners may export config or decisions. The config export contains reviewed source titles and parser settings. Review it for identifying material before sharing. No automatic JSON import is supported.

GET /api/v1/1/scores/ returns provisional totals for accepted work. The metadata indicates whether scoring is enabled. Each decision retains the policy points at approval. GET /export/1/scores.xlsx and /export/1/scores.csv require reviewer, organizer or owner membership. Evidence fields on reservations include a reason for pending checks, the qualifying revision and size when available, and the prior root revision for pre-contest history. The quality dashboard links to historical anomalies separately.

Supported query fields include q, page, person, state, kind, source (page ID), from and to (ISO calendar dates in UTC). People support min and sort by name, -active, -episodes or -peak. Records support sort by participant, article, at, -at or state.

GET /export/1/reservation.xlsx uses the same filters. Suffixes include csv, xlsx, json and wiki. JSON remains paginated. Other exports require at most 10,000 rows. Printable HTML uses the current browser view. Spreadsheet values are protected against formula prefixes. Rule evidence notes may be sensitive. Keep exports private.

GET /health/ runs a database probe and returns status ok or HTTP 503. It does not certify current synchronization, source coverage or OAuth availability.
