# Rule engine

The rule editor submits bounded numbers, booleans and section names. The server constructs a closed dictionary. Unknown keys or unbounded values fail validation. There is no expression evaluator.

- global counts distinct active participant and article pairs across every monitored reservation page. Blank or zero disables the limit. Each page contributes to one aggregate.
- new and development are independent task caps. sections maps logical section names to positive limits. Multiple pages may share one section. The engine evaluates every enabled cap. The same participant can have simultaneous cases on independent caps.
- expires is the default number of UTC hours since first observation. Optional expires_new and expires_development override that duration for each task. A blank override inherits the default and zero disables expiry for that kind. A new policy recomputes deadlines for existing assignments. Expired assignments still count unless release is true. Explicit completed, released, cancelled, invalid, pending and ambiguous states do not count. Missing evidence can make the observed total too low. No zero is a definitive finding with incomplete coverage.
- registration adds a verification task for unidentified registration. repeat triggers an internal review reminder. points_new and points_development default to zero. Human acceptance on a completed reservation freezes the policy version and points. Ranking is provisional. No bonuses, attribution-based formulas, winner publication or automatic sanctions.
- Each policy has a contest, version, effective instant, creator, method fixed in code and human evidence note. Initial approval explicitly applies from the contest start. Later saves use the current time. Changing the parser requires re-extraction. Simulations replace the policy in memory for the full period. They never persist adjudication.

## Protected simulations

For the Arabic Great Contest, the worker skips scheduled monitoring and the server blocks queuing, activation, policy approval and enabling appeals. The two rule shortcuts simulate a shared three or separate three new and two development. They use the same fixed evidence and keep deadlines and auto-release off. To explore time rules separately, simulate 48 hours for new articles and 96 for development. Time limits need a separate decision about whether a slot is freed only after an explicit removal. Rule extraction offers candidates only.

## Replay

Use revision time for chronological order. User-entered signatures are separate. Subtract replaced rows before calculating a timestamp's net result. A move between sources at the same second leaves one assignment. When different revisions add and remove work in the same second an order-dependent temporary excess is not counted. Ambiguity can be queued for review. Reverts are ordinary subsequent changes and never erase a previous episode.

A crossing from 3 to 4 under a cap of 3 creates a pending episode. The subsequent path 5, 4, 3 closes it with peak 5 and maximum excess 2. An initial baseline over the cap has only an observed start, not proof of when the excess began. An open episode has a null end. Continuous excess across policy changes records the encountered versions. Events retain the applicable policy version.

## Great Contest

The [reservation instructions](https://ar.wikipedia.org/w/index.php?oldid=78516987) describe separate capacities of three and two. The new article section discusses 48 hours and warnings, while special tasks have four days and different completion criteria. The general rules discuss a 4,000-byte threshold, a 20,000-byte ceiling for new article points, development-specific targets, exclusions and qualitative review. These are not one generic deadline or scoring formula. The importer enables none of them. Compare uses only the two capacity interpretations and the same extracted states. No expiry, warnings, eligibility or scoring is implied.

To add a rule, extend checked(), the typed form, translations, evidence schema and replay evaluation together. Include version-boundary, disabled, missing-evidence and non-mutating simulation tests.
