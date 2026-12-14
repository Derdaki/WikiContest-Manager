# Research and field validation

## V2 regression checks on 14 December 2026

### Concurrent slot audit

The pre-change engine already grouped simultaneous work. It could accept an article’s full size on an edit by its creator even when bot growth was included. A revision reaching the threshold before a recorded reservation was classed as complete with a caveat. Both cases now have explicit evidence checks.

The private comparison used the unmodified 13 December 20:45 UTC cutoff and a read-only database connection. Public recent changes matched 4,730 of 4,748 stored revision points by page, revision, parent, timestamp and length. Unmatched points stayed unknown. An independent chronological scan matched the first qualifying revision for each of 511 supported new-article completions. Replays at one second before and exactly at each of 28 observed new-article completion boundaries preserved the earlier interval and closed it at the qualifying time. Both private limit interpretations were checked on Toolforge. These checks establish reproducibility on this sample, without adjudicating any participant.

The updated replay sends 81 pre-assignment crossings and one additional uncertain bot adjustment to review alongside the original 48 uncertainties. The earlier totals below document the stored snapshot. The site does not rewrite historical review decisions.

### Initial V2 checks

The deployment rehearsal restored a 9,660-row encrypted snapshot into a new isolated ToolsDB database. Forward, reverse and forward migrations preserved original counts and foreign keys. Existing histories replayed under both reservation limits without writing policy findings. A synthetic organizer submitted the simplified web form and paused and resumed the request. Attempts to activate the protected contest and save policy were rejected.

The later 147-entry tree contained 123 participant subpages, seven new-article lists, one development list, a registry, two rule pages and 13 other pages. The worker recognized all nine tracked sources. It used public read-only previews and extracted rule suggestions. This test reused the stored discovery tree. It did not collect a new complete Great Contest history. Existing snapshots were not advanced.

The Environment registration table returned 24 rows after excluding the explicit example. The Cedar template and fields were detected and the numeric acceptance code was held for confirmation. Both checks used the public revisions linked below. These samples do not establish compatibility with arbitrary contests.

## Reuse

[Fountain](https://meta.wikimedia.org/wiki/Fountain_tool) provides campaign submission and jury review. [Programs & Events Dashboard](https://meta.wikimedia.org/wiki/Programs_%26_Events_Dashboard) tracks participants and program activity. [Event Metrics](https://meta.wikimedia.org/wiki/Event_Metrics) addresses impact reporting. [WLX Jury Tool](https://commons.wikimedia.org/wiki/Commons:WLX_Jury_Tool) addresses image judging, roles and rounds. [CampaignEvents](https://www.mediawiki.org/wiki/Extension:CampaignEvents) supports event registration. These workflows are useful complements. This implementation focuses on the changing state of reservations spread across independent revision streams. It relies on the public Action API, mwparserfromhell, Wikimedia identity and Codex CSS. It does not bundle or claim integrations with the other applications.

## Arabic Wikipedia Great Contest

The [homepage revision](https://ar.wikipedia.org/w/index.php?oldid=78510033) gives 10 December 2026 through 30 January 2027 UTC. New articles can be created outside the suggestions. Special development work is restricted to specified tasks. Participants submit separate reports. Individual report pages and example rows are not booking sources. A report deadline after the contest, byte caps and jury quality scores should not be treated as reservation expiry.

The [reservation page](https://ar.wikipedia.org/w/index.php?oldid=78516987) distinguishes three new articles and two special tasks. It describes 48 hours for new work, four days for development, and organizer responses to repeated excess. The requested combined cap of three is a counterfactual. Neither interpretation was activated. Consult [the list wrapper](https://ar.wikipedia.org/w/index.php?oldid=78518293) and [progress row template](https://ar.wikipedia.org/w/index.php?oldid=68704642). New lists use a user parameter and calculated page-size progress. Development uses a wikitable, مس links and نفذ, تم or ينفذ markers. The former politics title redirects. Registration uses a separate participant template. The settings preset reflects these sources at the time of testing.

| Source revision | Kind | Baseline and subsequent revisions |
|---|---|---:|
| [Registration](https://ar.wikipedia.org/w/index.php?oldid=78568049) | participant template | 134 |
| [Education](https://ar.wikipedia.org/w/index.php?oldid=78567899) | new | 49 |
| [Cinema](https://ar.wikipedia.org/w/index.php?oldid=78568106) | new | 39 |
| [Technology](https://ar.wikipedia.org/w/index.php?oldid=78567926) | new | 88 |
| [Politics and economy](https://ar.wikipedia.org/w/index.php?oldid=78567410) | new | 66 |
| [Medicine](https://ar.wikipedia.org/w/index.php?oldid=78567016) | new | 74 |
| [Football](https://ar.wikipedia.org/w/index.php?oldid=78568094) | new | 63 |
| [Miscellaneous](https://ar.wikipedia.org/w/index.php?oldid=78568051) | new | 126 |
| [Special tasks](https://ar.wikipedia.org/w/index.php?oldid=78566941) | development | 176 |

At the fixed cutoff of 13 December 2026, 20:45 UTC, prefix discovery found 143 pages. Resolving redirects and adding related candidates yielded 146 distinct entries. Nine sources were selected for validation, all processed, with 815 public revision IDs verified against a separate metadata query. This is technical source selection, not organizer approval. Eight pages had a prior baseline. Cinema was created after the start. No parent chain gap was detected. Deleted or suppressed evidence cannot be ruled out.

The first pass had 810 assignments, 108 uncertain completions, two current structural diagnostics and 16 historical flags. The second pass kept the cutoff fixed, rechecked public revision sequences, reprocessed affected sources and refreshed 746 article evidence records. One repeated registration was coalesced and one malformed assignment corroborated through independent public IDs. See [parser safeguards](PARSERS.md).

The revised snapshot has 181 accepted registration names and 188 normalized names across history. There are 811 assignment rows (701 new and 110 development), no current structural diagnostics and eight historical flags. Sixty explicit assignments to uncreated titles had no observed title log activity and count as awaiting creation. The 48 unresolved checks comprise 34 pre-contest histories, seven titles with log activity, four author mismatches and three redirects. A further 81 size thresholds predate the observed assignment. These are eligibility caveats. No eligibility or quality decision follows automatically.

A private production draft was populated with contest configuration, normalized source and article evidence only. The replay matched local counts in MariaDB. Names, per-person findings, simulation outcomes, working databases and raw wiki text are excluded from the repository.

## Measurement

Manually read rows 1, 2, middle and last of each source. The initial 36-row development comparison missed a film title after namespace whitespace normalization removed a meaningful space after a colon. After narrowing the normalization, all 30 occupied and six vacant rows agreed. Held out rows 3, 4 and 5 of the same nine sources. The second comparison found 25 occupied matches, two correctly ignored vacancies, zero false positives and zero false negatives. Observed assignment/registration presence precision and recall were both 25/25. This is a small positional sample labeled in the same development session, without an independent community reviewer. It is not an estimate of full-history accuracy. No measured accuracy is available for completion, attributed growth, violations or cancellations.

The replay yielded histories with observed peaks zero, one, three and above three, as well as removals, mixed sections and completions. A disappeared row is recorded as released. No reliable real-world cancellation labels were established. Tests exercise explicit cancellations, expiry and return to a prior state separately. Compare and snapshot run the two scenarios against identical evidence. Neither changes the policy or publishes a finding.

## Additional formats

The [2026 environment contest](https://ar.wikipedia.org/w/index.php?oldid=78147747) returned 24 participant rows using table 1, user column 2 and an example exclusion. Multiple submission links in another column are not separate bookings. The [Cedar contest](https://ar.wikipedia.org/w/index.php?oldid=65792726) returned 52 rows using a separate مشترك template with مستخدم and حالة. A provisional numeric marker 1 matched 51 rows. Its meaning requires organizer confirmation. These are registration smoke tests only. Neither contest has a validated end-to-end scoring or reservation policy here.

## Advanced completion release · 14 December 2026

All 267 tests passed with Chromium enabled. The 207 pre-existing tests remain unchanged. The 60 additions cover measurement thresholds, growth, contributions by several actors, ambiguity, version boundaries, section pools, cancellation, expiry, release, private queue isolation, scoring, permissions and responsive Arabic controls. The per-test cache isolates the rate-limit counter across synthetic accounts with reused database IDs. Another test verifies that request 91 within one minute is rejected.

### Public data, private simulation

- Compared the strict predecessor and five subsequent public revisions for each of [Earth](https://en.wikipedia.org/wiki/Earth), [Paris](https://fr.wikipedia.org/wiki/Paris) and [المغرب](https://ar.wikipedia.org/wiki/المغرب). All three predecessors and fifteen subsequent observations matched. The reader obtained word estimates for fifteen and matched public edit flags for thirteen. Two absent flags remained unknown. These samples do not validate retained authorship or language-wide word accuracy.
- On Earth, a text run resumed after ten revisions, matched a direct twelve-revision query and extended the cached history to thirteen. The first qualifying whole-page growth timestamp for a synthetic booking matched an independent calculation from the public lengths. No official policy or participant finding was created.
- The [English WikiCup scoring page](https://en.wikipedia.org/w/index.php?oldid=1365087562) yielded size and duration candidates. The [French Wikiconcours page](https://fr.wikipedia.org/w/index.php?oldid=225425241) yielded a duration candidate. These pages illustrate why an elapsed time in a rule page cannot automatically become a reservation deadline. The [Arabic reservation instructions](https://ar.wikipedia.org/w/index.php?oldid=78516987) yielded separate caps, durations and a size threshold. The two registration samples above yielded no rule proposals. None of these candidate sets was adopted.

### Operational verification

The pre-release encrypted archive restored 10,255 rows in isolated SQLite and MariaDB. A separate temporary MariaDB schema passed migration, rollback to 0002 and migration forward to 0003. The rehearsal exercised five roles, private exports, CSRF rejection, self-review denial and saving an Arabic draft without adopting a policy. Production required no migration. Both protected drafts passed both capacity replays with read-only database access in the running webservice. A synthetic development replay inside that runtime held the slot at 25,000 bytes and released it at 27,000.

Public HTTPS checks covered health, protected redirects, the authorization endpoint, exact registered public client and callback, PKCE, and rejection of an incomplete callback. Browser checks covered Arabic RTL, English, French, cookies and both demo scenarios at mobile and desktop widths. Authenticated UI tests used isolated synthetic sessions. No new personal OAuth consent exchange or provider-side secret rotation was performed.
