# Completion rules and historical evidence

[العربية](AR.md) · [English](EN.md) · [Français](FR.md) · [Release checks](VALIDATION.md)

## Configure a private draft

An independent owner or organizer opens **Settings → Completion rules** in an idle draft. Review source classifications and section names first. Read the suggested rules and their linked revisions under **Rules**. Enter supporting evidence, such as the relevant public revision and clause, on each rule. Never include secrets or personal disputes.

The editor saves one complete plan per scope. The most specific match wins in this order.

1. Individual article title, using the same normalized title as the reservation.
2. Source section, shared by all sources assigned that section name.
3. Task category, one of new, development and custom.
4. Contest default.

Saving another plan for the same scope replaces all its conditions, deadline and release settings. A title override covers that title within this contest. The source adapter or explicit list state supplies the fallback for unmatched rows. The existing simple new-article settings still work. The protected Arabic Great Contest continues to use its own preset and both private scenarios.

Capacity limits apply together even when a more specific completion plan wins. A blank limit keeps its previous value, zero clears it. Removing a completion plan leaves independent caps in place. Add a named pool to combine two or more sections. Distinct titles are counted once within each scope, using known page identities where available. Overlapping caps are independent. Never add their remaining capacities together.

## Worked example

These are examples for a hypothetical contest. None is installed as an official threshold.

| Scope | Condition | Concurrent cap |
|---|---|---|
| New articles | Total size at least 4,000 bytes | 3 |
| Short section | Total size at least 1,000 bytes | Inherits the new article cap |
| Advanced section | Total size at least 10,000 bytes | 1 within this section |
| Development | Participant net growth at least 5,000 bytes | 2 |
| Expansion section | Article growth at least 50% | Development cap still applies |
| Reference section | Two additional measured sources AND manual confirmation | As configured |
| Individual title | Completion marker OR independent confirmation | Existing caps still apply |

A participant reserves a 20,000-byte article, adds 3,000 bytes, another editor adds 2,000 and the participant adds another 2,000. Whole-page growth reaches 5,000 at 25,000 bytes. Participant net growth reaches 5,000 at 27,000 bytes. A 50% growth plan needs 30,000. These three conditions answer different questions.

## Measurements

Use one to six different conditions. **All** requires every condition. **Any** requires one proved condition. A missing measurement stays unknown unless a proved outcome already determines the result. No arithmetic expression, code or wiki template is executed as a rule.

| Measurement | Meaning and boundary |
|---|---|
| Total bytes | Public revision length. For existing pages this may already meet the threshold at reservation. For growth use a difference metric. |
| Added bytes | Observed size minus the strict baseline. This is net whole-page growth, including other editors and bots. It can decrease. |
| Participant net bytes | Sum of signed length changes on matching public participant edits with known non-bot flags. Removals by this participant subtract bytes. Other editors, flagged edits and unknown changes are reported separately. |
| Percentage growth | Integer floor of 100 × page growth / baseline. A zero or missing baseline cannot establish a percentage. |
| Words and added words | Estimated word count from stripped source prose, or change in that count. No template expansion or reliable segmentation for every language. Unsupported scripts, inaccessible text and oversized revisions can leave the measurement unknown. |
| Additional references | Count distinct recognized URL or DOI fingerprints present now and absent at baseline. Only direct ref tags with identifiable sources qualify. Nested or malformed references and unresolved named reuse can make the measurement unknown. An edited URL may look new. Inspect the diff for citation quality. |
| Marker | A recognized completed state on the monitored reservation list. Check the adapter and accepted markers first. |
| Manual | A reviewer, organizer or owner independent of the participant records a reason using the reservation review action. Refresh to apply it. Decisions bind to the booking, policy version and rule. A draft decision cannot authorize the adopted version. |

The counter estimates signed size deltas. It cannot prove who wrote surviving prose, the originality of a source, or the quality of an edit. Unknown bot flags are common for older edits. A detected undo, rollback, repeated content hash or another editor's removal after participant growth can make attribution uncertain. Whole-page metrics still describe observed lengths when the chain is sound. Inspect warnings before judging.

## Chronology and release

The source revision UTC timestamp starts the observed reservation. Signature text is supplementary. An assignment already present at the opening snapshot or after a source gap can have an unknown start. The history reader seeks the last revision strictly before the booking, then processes the subsequent parent chain up to the analysis cutoff. A later booking gets its own preceding revision. The reader checks title logs and page identity. Hidden or missing revisions, observed redirects, moves, deletion evidence, same-second ambiguity, an unproven creation or a missing development baseline can require review. Historical redirect detection is limited on metadata-only reads. Public records cannot reconstruct all deletions or identity changes.

With automatic release, the first qualifying instant frees the slot. A later threshold crossing closes a historical over-limit interval at that time. A later revert can flag the completion for review. The earlier interval is retained. Without automatic release, a qualified task shows **Complete, slot held** until an independent reviewer records a release and analysis runs again. An explicit cancellation or removal ends the assignment. The deadline is elapsed UTC hours from observed reservation. A blank plan deadline disables expiry. Expiry keeps an unfinished slot occupied unless release at expiry is selected. Uncertain history does not prove an on-time completion.

Open a participant's reservations to see the applied plan, observed and required values, remaining progress, original revision, latest observation, first qualification and up to 12 recent edit differences. Historical potential violations show triggering and closing evidence, affected articles, rule details and a timeline. An uncertain end marks a loss of evidence. It does not establish that an excess was resolved. A slot range reflects unresolved reservations at the cutoff. Missing sources can further reduce coverage.

## Review and scoring

1. Save a private plan. Refresh analysis to fetch any newly needed measurements. Wait for the checkpoint to finish and inspect partial coverage. Use the configured simulation and compare its evidence before approval.
2. An independent organizer confirms the version with an authorization reference. Approval alone keeps the contest in draft. Refresh, inspect coverage and explicitly activate from **Data quality** when authorized. First approval applies from contest start. Later versions apply at their effective time. A later rule cannot reopen an already released completion. Return to draft before editing. Simulations run the selected interpretation across the full snapshot.
3. Optional provisional scoring adds a fixed amount by category, full byte steps and a human quality assessment. The step count is the nonnegative whole part of (eligible bytes capped at the upper boundary minus the lower boundary) divided by the step size. Zero disables the upper cap. Eligible bytes use the participant's signed change at qualification. Apply the article maximum after adding quality. For example, 5,000 eligible bytes, a 1,000 lower boundary, 4,500 upper boundary and two points per 1,000 give six byte points. Four fixed points plus three quality points with a cap of twelve give twelve points.
4. Completion alone earns no points. Acceptance requires an active contest, sufficient coverage, eligible evidence, an independent decision and a reason. A configured quality maximum requires an explicit value, including zero. Changed evidence can invalidate an earlier acceptance. Rankings are provisional. The tool sends no external messages, sanctions or wiki edits.

## Operational limits

The cache is per contest and title. It stores identifiers, compact measurements and continuation checkpoints. A single pass reads up to ten revisions with text or one hundred metadata revisions per title. A history over 5,000 follow-up revisions needs review. Text measurements skip inputs over 750,000 characters. The reader rechecks the predecessor, page identity, log boundaries and the last cached revision before extension. It cannot detect every later suppression inside a cached chain. Use the [visibility and recovery procedures](OPERATIONS.md) for changes to public visibility.

Rule discovery is heuristic in Arabic, English and French. Durations in a scoring example may have no connection to reservation expiry. An unsupported template can hide a rule entirely. Confirm every interpretation against its source revision. Nested Boolean expressions, custom programming, general retained-text attribution, arbitrary bonus systems and automatic winner selection are outside this release.
