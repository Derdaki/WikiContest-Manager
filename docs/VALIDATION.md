# Research and field validation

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

The snapshot contains 181 accepted registered names and 188 distinct normalized names across registration and reservation history. There are 810 current assignment rows (700 new and 110 development), including completed and uncertain work. Twenty-one names span both kinds. There are 108 pending completion checks and two current structural diagnostics, one duplicate registration and one uncertain user. A further 16 historical source/row/diagnostic combinations were observed. Source lists include placeholder slots. These totals do not measure active violations. Findings by participant, simulations and working snapshots are excluded from Git.

## Measurement

Manually read rows 1, 2, middle and last of each source. The initial 36-row development comparison missed a film title after namespace whitespace normalization removed a meaningful space after a colon. After narrowing the normalization, all 30 occupied and six vacant rows agreed. Held out rows 3, 4 and 5 of the same nine sources. The second comparison found 25 occupied matches, two correctly ignored vacancies, zero false positives and zero false negatives. Observed assignment/registration presence precision and recall were both 25/25. This is a small positional sample labeled in the same development session, without an independent community reviewer. It is not an estimate of full-history accuracy. No measured accuracy is available for completion, attributed growth, violations or cancellations.

The replay yielded histories with observed peaks zero, one, three and above three, as well as removals, mixed sections and completions. A disappeared row is recorded as released. No reliable real-world cancellation labels were established. Tests exercise explicit cancellations, expiry and return to a prior state separately. Compare and snapshot run the two scenarios against identical evidence. Neither changes the policy or publishes a finding.

## Additional formats

The [2026 environment contest](https://ar.wikipedia.org/w/index.php?oldid=78147747) returned 24 participant rows using table 1, user column 2 and an example exclusion. Multiple submission links in another column are not separate bookings. The [Cedar contest](https://ar.wikipedia.org/w/index.php?oldid=65792726) returned 52 rows using a separate مشترك template with مستخدم and حالة. A provisional numeric marker 1 matched 51 rows. Its meaning requires organizer confirmation. These are registration smoke tests only. Neither contest has a validated end-to-end scoring or reservation policy here.
