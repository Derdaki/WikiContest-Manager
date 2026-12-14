# Rule engine

See [completion plans, measurement definitions, examples and exception handling](COMPLETION.md). A matching advanced plan supplies its own complete release criteria and duration. Its capacity limits remain cumulative with all other applicable scopes. The simple options below remain available for other assignments.

The rule editor submits bounded numbers, booleans and section names. The server constructs a closed dictionary. Unknown keys or unbounded values fail validation. There is no expression evaluator.

- global counts distinct active participant and article pairs across every monitored reservation page. Blank or zero disables the limit. Each page contributes to one aggregate.
- new and development are independent task caps. sections maps logical section names to positive limits. Multiple pages may share one section. The engine evaluates every enabled cap. The same participant can have simultaneous cases on independent caps.
- expires is the default number of UTC hours since first observation. Optional expires_new and expires_development override that duration for each task. A blank override inherits the default and zero disables expiry for that kind. A new policy recomputes deadlines for existing assignments. Expired assignments still count unless release is true. Explicit completed, released, cancelled, invalid, pending and ambiguous states do not count. Missing evidence can make the observed total too low. No zero is a definitive finding with incomplete coverage.
- registration adds a verification task for unidentified registration. repeat triggers an internal review reminder. points_new and points_development default to zero. Human acceptance on a completed reservation freezes the policy version and points. Ranking is provisional. The advanced scoring proposal supports signed-byte steps and an independent quality assessment. Winner publication and automatic sanctions are disabled.
- Each policy has a contest, version, effective instant, creator, method fixed in code and human evidence note. Initial approval explicitly applies from the contest start. Later saves use the current time. Changing the parser requires re-extraction. Simulations replace the policy in memory for the full period. They never persist adjudication.

## Protected simulations

The Arabic Great Contest allows organizer-requested private history in draft. Automatic monitoring, approval, activation and appeals remain blocked. Compare a shared three against three new and two development slots on the same snapshot. Both shortcuts omit automatic release and deadlines. Simulate 48 and 96 hours separately if needed. The organizer must determine when slots are released. Each suggestion includes a public revision link. No suggestion authorizes enforcement.

## Replay

Use revision time for chronological order. User-entered signatures are separate. Subtract replaced rows before calculating a timestamp's net result. A move between sources at the same second leaves one assignment. When different revisions add and remove work in the same second an order-dependent temporary excess is not counted. Ambiguity can be queued for review. Reverts are ordinary subsequent changes and never erase a previous episode.

A crossing from 3 to 4 under a cap of 3 creates a pending episode. The subsequent path 5, 4, 3 closes it with peak 5 and maximum excess 2. An initial baseline over the cap has only an observed start, not proof of when the excess began. An open episode has a null end. Continuous excess across policy changes records the encountered versions. Events retain the applicable policy version.

## Great Contest

### Simultaneous unfinished work

The [published limits](https://ar.wikipedia.org/w/index.php?oldid=78516987) allow up to three new articles simultaneously and two independent development tasks. The [general conditions](https://ar.wikipedia.org/w/index.php?oldid=78510033) exclude bot edits from the 4,000-byte article minimum. They distinguish that requirement from additional bytes contributed by a participant for scoring. The dashboard retains both the separate and combined private scenarios. Neither one is official.

A source reservation with a supported vacant title occupies one slot. A creation by the participant at 3,999 eligible bytes continues to occupy it. The first qualifying participant revision at 4,000 or more releases it. If the fourth unfinished article arrives first, its interval opens immediately and stays in the replay until the count falls back to three. Later growth or shrinkage cannot change the timestamp of the first proven crossing. A completion and replacement in the same second are evaluated together and order uncertainty is flagged. Each article counts once within a scope across lists. Development uses explicit status markers independently of article size.

The private profile displays unfinished work, completed assignments, unresolved evidence, historical periods, peak and capacity at the cutoff. If two new articles are active and one is uncertain, availability is 0–1 of 3. Missing source coverage can make even this range incomplete. The interval end is marked uncertain if an involved assignment loses verification. Eligibility, warning and scoring decisions still require independent review.

### Byte evidence

For other contests choose the new-article threshold under optional setup or override it on a source. Total uses page length at a qualifying creator revision. Nonbot subtracts positive flagged additions and treats missing evidence conservatively. Participant mode sums signed changes on the creator’s revisions and also requires the page to meet the threshold. The last measure cannot establish which text survives later editing. None of these measures awards points.

In the protected simulation, the root revision must match the reserving account and the qualifying revision must be a non-bot edit with the same numeric author ID. Another editor’s growth alone is insufficient. Proof before the observed reservation, unresolved edit flags near a threshold, broken histories, moves and conflicting authorship require review. If later removals make retained bot bytes unknowable, the calculation uses conservative bounds. No text attribution or automated quality assessment is implied.

The [reservation instructions](https://ar.wikipedia.org/w/index.php?oldid=78516987) describe separate capacities of three and two. The new article section discusses 48 hours and warnings, while special tasks have four days and different completion criteria. The general rules discuss a 4,000-byte threshold, a 20,000-byte ceiling for new article points, development-specific targets, exclusions and qualitative review. These are not one generic deadline or scoring formula. The importer enables none of them. Compare uses only the two capacity interpretations and the same extracted states. No expiry, warnings, eligibility or scoring is implied.

To implement a new measurement beyond the built-in choices, extend checked(), the typed form, translations, evidence schema and replay evaluation together. Include version-boundary, disabled, missing-evidence and non-mutating simulation tests.
