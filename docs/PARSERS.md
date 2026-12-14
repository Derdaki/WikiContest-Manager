# Parser adapters

## Automatic setup

Start with Analyze contest. The detector applies recognized Arabic source roles, separates participant reports and hides support pages by default. It checks titles, headings, templates, table headers and linked list rows. It can map common Arabic, English and French article, participant, date and status labels. It recognizes familiar markers and excludes explicitly marked example rows from detected registration tables. It does not expand Lua or infer every custom template.

A source preview explains the match and shows up to two example articles with states. Classification uncertainty leaves the source pending. Check an unfamiliar registration status against the public page before saving the acceptance marker. Use bulk exclusion for irrelevant material. Manual settings remain available under Advanced. Rule text is a proposal for review and cannot activate a policy. Article-history checks require a size criterion. Other formats use explicit status evidence where available.

The registry in contests/parsing.py maps a mode to a function of source text, validated settings and a registration flag. Yield records with user, article, state, optional signed timestamp and diagnostics. A vacant slot is explicitly skipped only in open-slot mode. Invalid rows must surface as issues. Confidence 1 means structurally recognized and 0 requires inspection. These values are not probabilities.

- Table uses mwparserfromhell row and cell tags. Choose a 1-based table and 1-based article, user, status and timestamp columns. Header rows are ignored. Development uses table 1, columns 2, 7 and 8. Blank status requires review.
- Template matches a configured template and parameter names. Cached parsing handles repeated lines. Multi-line nesting falls back to parsing a page. Great Contest new lists use تقدم تطوير مقالة مشروع ويكي/صف and المقالة and المستخدم. Question-mark placeholders explicitly mean open slots for this preset. A nonempty malformed name requires review unless it passes the narrow account check described below. The participants preset uses the مشارك subpage template and the مقبول marker.
- List accepts bullet, numbered and nested entries with a single article and one participant. It recognizes localized talk, contribution and user links, selected signature templates and localized dates. Unzoned signatures are interpreted as UTC for display only.

Raw Wikitext in previews is escaped. No template execution or general expansion occurs. Monitor underlying leaf pages directly. Comments are stripped. Ambiguous template fragments, atypical markup split across lines, plain prose, partial rows, transclusions outside discovered roots, multiple headings in a table and custom signatures still require manual sampling. An empty match on nonempty text raises a diagnostic. Mixed-format pages can still hide unrecognized work.

Normalize whitespace, underscores, Unicode NFC, direction controls and the first character only. Identity helpers accept stable IDs when available. OAuth records renamed identities seen at login. Historical participant links generally yield names only. No automatic fuzzy account linking occurs. Article page IDs can coalesce known aliases. Red links, unresolved redirects, missing/deleted pages and uncertain histories stay pending when a size check is required. Separate released and later re-reserved attempts remain timeline events. Ambiguous duplicate representations are flagged.

## Evidence checks

Repeated registration entries with the same normalized participant and registration state are coalesced with a repetition count. Conflicting states stay in review. On a templated new-work list with open slots, a single stray Arabic question mark before a name is a candidate for a narrow correction. The literal name must be absent, the corrected account must exist and the same numeric account ID must appear on both the introducing source edit and the subsequent root article revision. The source row must be unique for its title. Uncorroborated input remains ambiguous. The proof follows the continuous assignment only. The raw preview stays conservative.

Article checks reject invalid and multi-title input, non-article namespaces, hidden evidence and broken chains. A clear assignment to an uncreated title with no observed public log activity since the start counts as awaiting creation only through its evidence cutoff. Public log absence cannot rule out hidden history. Prior creation, title log activity, redirects and conflicting authorship are flagged separately. The quality page links to the first revision for each historical row diagnostic. A pre-assignment threshold crossing is marked separately from eligibility.

Size completion requires a creation attributed to the participant and an observed qualifying revision by that participant. The qualifying revision link is retained even if a later edit is by another contributor. This heuristic cannot establish net authorship, bot-adjusted byte totals, originality or editorial quality. Development completion uses explicit source markers. Existence alone never closes a reservation.

To add an adapter, add a registered callable, form mode, translated instructions, fixtures for missing and malformed cases and an independently labeled sample. Test returning to a previous snapshot and reprocessing the same revision.
