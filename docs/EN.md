# Organizer guide

[Try the guided demo](https://wikicontest-manager.toolforge.org/demo/) · [My contests](https://wikicontest-manager.toolforge.org/contests/) · [العربية](AR.md)

## First analysis

1. Sign in with Wikimedia. Open an existing draft and choose **Analyze contest** or **Refresh analysis** on Overview. For a new contest choose [Analyze contest](https://wikicontest-manager.toolforge.org/analyze/) in My contests. There is no terminal step.
2. Paste the HTTPS contest project page, for example a Wikipedia project page under /wiki/. Enter a combined limit or separate new and development limits. Blank limits let you inspect suggested rules later. Optional fields include dates, a separate rules URL and the required new article size in bytes. The Great Contest preset supplies its own size criterion.
3. Choose **Analyze contest**. The tool saves a private draft, discovers sources and queues history. The first pickup can take five minutes or longer under load. Overview polls while the tab is visible. Closing the browser leaves the job running.
4. Open **Sources** to check detection and sample rows. Only uncertain pages need classification. Search, show hidden pages if needed, select visible results and change their role together. Check the selection before excluding. Use the source link to verify unfamiliar acceptance codes. Save and resume or refresh. Advanced settings contain manual adapters for unsupported layouts.
5. Review **Overview** for the last snapshot and its coverage. The worker continues article batches automatically. Pause preserves progress. Resume continues at the same cutoff. Cancel ends the request. Refresh starts a new cutoff. Retry failed checks after fixing the cause. Previously saved snapshots can be stale while processing. A checked title may still need human review.

For a new contest without dates, the proposed UTC window starts 29 days before today and includes the day 30 days from now. The Great Contest uses 10 December 2026 through 30 January 2027 inclusive. The dashboard shows the exclusive end boundary. Use advanced setup for more roots, local dates and a time zone. Review dates before approval.

## Review the evidence

Select **Separate limits** on a Great Contest profile to see the new-article and development capacities independently. With three unfinished new articles, a qualifying completion frees one slot. A subsequent fourth unfinished booking creates a historical interval even if it finishes later. A range such as 0–1 means one unresolved booking may occupy the last slot. Verify the snapshot time and evidence before deciding.

In other contests, choose the byte threshold and calculation under optional setup. The choices are article length, length excluding bot growth, and the creator’s signed net byte changes. Leave the threshold blank for marker-based lists. [Counting details](RULES.md) explain mixed authorship and bot evidence.

- **Participants** supports search and sorting by active count, peak, potential episodes or latest review. A profile includes reservations, contribution links, an event history and review decisions.
- **Reservations** lets you narrow records by article, participant, date and source. Check the linked revisions and any uncertain completion evidence.
- **Potential violations** opens a private comparison for organizers. Expand an interval and its timeline to inspect sources, counts, duration, peak and outcomes. A continuous excess counts once until the count returns within the limit. An open interval runs through the observed cutoff. Incomplete histories can understate counts. A simulation cannot confirm a case.
- **Reports** provides filtered exports and printable views. Use the simulation links to export private scenario evidence. Regular episode exports contain only policy records. Keep all downloads private.
- **Settings** holds source review, rules, invitations by numeric Wikimedia ID, saved templates and the audit history. Export a validated setup as JSON and import it from Analyze contest. This creates a fresh draft using selected sources, parser settings, dates and proposed limits. Memberships, decisions, records, credentials and approvals never transfer. Check dates before reusing a setup.

## Approval is separate

Inspect each suggestion against its linked revision. In the simple rule form a blank task-specific deadline inherits its default and zero disables it. The Great Contest stays protected. Compare a shared cap of three against three new and two development slots. Neither interpretation is approved. Leave the fixed validation snapshot untouched when exploring a newer cutoff in a separate draft.

For other contests, an independent organizer records authorization evidence and confirms the policy. Refresh history, check gaps and classifications, then explicitly activate in Data quality. Approved sources refresh when due. Read notifications for changed rules and uncertain discoveries. Reviewers cannot adjudicate their own evidence. Warnings require prior confirmation. Appeals are private when enabled. No action edits Wikipedia or sends sanctions.

## Build completion rules

Open **Settings → Completion rules** on an idle, unprotected draft. Choose the scope, measurement, threshold, deadline, release behavior and evidence. Use **Additional conditions** for All or Any. Article overrides section, section overrides category and category overrides contest. A plan with a blank deadline has no expiry. Independent caps still apply together. Use pools to share one cap across named sections.

Save the draft, refresh analysis and inspect the progress and diffs in a profile. A 5,000-byte increase in page size might include just 3,000 participant bytes. Check whether the rule measures the entire page or the participant's edits. Estimated words and references require inspection. Reviewers record a reason for manual completion or release and refresh to apply it. Scoring proposals remain provisional until an independent review. See [worked examples, versioning, limitations and scoring](COMPLETION.md).
