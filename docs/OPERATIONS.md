# Administration

## Daily checks

The worker stores verified bot flags with new revision evidence. For an older protected snapshot only, python manage.py check_edit_flags ID can match public recent-change metadata without writing to MariaDB. It stores a private, rebuildable edit-flags cache under the application data directory. Entries contain an evidence fingerprint and a boolean. No raw page content or identity is stored there. Preserve this supplemental cache privately for reproducibility while the evidence is retained. It is outside the encrypted database snapshot. Remove the applicable cache during erasure. If the cache or public metadata is unavailable, affected conclusions can become uncertain. Never interpret an absent edit as a non-bot edit.

Use the [dedicated account and runtime](../DEPLOYMENT.md). Confirm the website, health endpoint, expected git commit, scheduled job status, recent output and encrypted backup timestamps. HTTP 200 on health verifies a database query only. In the Python runtime run the following.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
cd "$HOME/www/python/src"
. ../venv/bin/activate
python manage.py check --deploy
python manage.py migrate --check
python manage.py check_deployment
```

Every five minutes wcm-sync picks up organizer-requested private analyses and due approved contests. Idle drafts, paused requests and cancelled requests receive no automatic refresh. A protected Great Contest draft accepts explicit private analysis only. Keep the original fixed-cutoff copy untouched. For fresh evidence, create a separate draft. Inspect job logs privately. Unrelated services must remain untouched.

In Overview, check discovery, classification, revision progress, total titles, successful checks, waiting checks, failed checks and separate human review counts. A run uses one cutoff. Pause and resume preserve it. Cancel ends the request and leaves durable checkpoints. Retry reopens failed work. Refresh requests a new cutoff. Backoff retries happen at most four times with increasing waits and respect a longer Retry-After. Persistent issues require review. An HTTP 200 on health does not certify completion.

## Inspect or trigger a job

Use a private bastion terminal after becoming the dedicated tool. Never paste raw logs into GitHub or chat. Check job status before triggering work. A scheduled job restart runs it immediately. Run only the individual command needed.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
cd "$HOME"
toolforge jobs list
toolforge jobs show wcm-sync
toolforge jobs show wcm-backup
toolforge jobs show wcm-sessions
tail -n 30 wcm-sync.out wcm-sync.err
tail -n 30 wcm-backup.out wcm-backup.err
tail -n 30 wcm-sessions.err
tail -n 30 uwsgi.log
```

```sh
toolforge jobs restart wcm-sync
toolforge jobs restart wcm-backup
toolforge jobs restart wcm-sessions
```

During planned maintenance only, toolforge jobs delete wcm-sync removes just that schedule. Restore it with the exact schedule in [deployment](../DEPLOYMENT.md). Avoid namespace-wide changes.

## Backups and restoration

The daily 02:17 UTC job uses a repeatable-read transaction on MariaDB. It saves Django users, groups and contest models, including all evidence and decisions. It excludes sessions, environment keys, static assets and source code. The command compresses and encrypts with a dedicated Fernet key. Each snapshot must pass an isolated SQLite migration, restore, integrity check, foreign-key check and model counts before promotion. Only matching archive names older than seven days are removed, after a successful replacement. The process uses memory proportional to the serialized data. Reassess its memory limit as the database grows.

The private directory is outside the web tree and files are mode 0600. Encrypted backups are on the tool filesystem. There is no independent offsite recovery guarantee. Secure the backup key in an approved separate credential store before rotating it. Without the original key the data cannot be recovered. No secrets belong in Git, terminal output or chat.

Run from the dedicated Python runtime. Replace ARCHIVE with a selected filename from the listing.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
cd "$HOME/www/python/src"
. ../venv/bin/activate
umask 077
python manage.py archive_db
ls -lt "$HOME/private/backups"
file="$HOME/private/backups/ARCHIVE"
python manage.py archive_db --check "$file"
python manage.py archive_db --check "$file" --mariadb
```

The MariaDB rehearsal creates a randomly named, previously nonexistent schema under the dedicated ToolsDB prefix. It migrates, restores the archive, checks constraints and compares model counts. It removes only its own temporary database. The V2 drill restored 9,660 application rows. Check for orphaned rehearsal schemas after any interruption.

For a real recovery, run the following only after confirming the desired backup and sufficient storage. It retains the newly created database and prints its name. The service continues using the original database.

```sh
python manage.py archive_db --check "$file" --mariadb --retain-recovery
```

Before any cutover, freeze application writes, make a current backup, review recovery data and reconcile newer decisions and visibility changes. A maintainer must plan a separate database switch. No restoration command overwrites production. Sessions must be re-established. For local databases see [SQLite recovery](../INSTALL.md).

## Rollback

Record git rev-parse HEAD and showmigrations before upgrading. Coordinate a maintenance window, pause relevant contests and wait for in-flight workers. Back up and test the reverse plan in isolation. With a compatible schema, select the previously verified revision in the dedicated checkout, install matching runtime dependencies, collect static assets and restart only this service. For incompatible changes, rehearse recovery in a new database first. Check health, membership, record counts and job state before re-enabling work.

## Troubleshooting

- Login 503 means the OAuth client is unavailable. Follow [registration](OAUTH.md). Check callback, proxy and clock without printing credentials or authorization codes.
- HTTP 403 can indicate CSRF failure, missing permissions, a conflict of interest, draft hold, an active lease or incomplete evidence. Technical administration grants no contest role.
- A V2 worker has an eight-minute renewable contest lease and a request generation. After interruption the scheduler can reclaim expired work. The legacy explicit maintenance command has a separate 30-minute lease. Do not run competing explicit backfills. The scheduler checks state at checkpoints.
- Monitor stale evidence, visibility and failed verification. The verify_history command checks public source revision IDs. It can purge hidden checkpoints and invalidate derived records. Recheck article evidence separately. Expire stale exports and affected backups after legitimate deletion requests.
- The 02:40 UTC session job clears expired sessions. Define contest-specific evidence and appeal retention before accepting participants. Archive status retains history. No scheduled removal of old appeals or contest history is enabled.

## Advanced history checkpoints

A completion plan can request histories even without a simple article-size threshold. An incomplete title slice stores a continuation cursor in article facts. Keep the original cutoff and resume the existing request. Never mark a building slice complete or use the current page size to repair missing history. Inspect the public chain, the title log, the source rule version and the oldest bot flag available before interpreting low coverage. Refresh after a new rule requests word or reference measurements. Back up before any manual intervention.

Version f5d9ab1 uses the existing schema through contests migration 0003. For code rollback, pause new advanced work through the organizer controls, preserve the encrypted database and checkpoints, and verify compatibility of saved policy JSON before selecting an older checkout. Older code rejects the new policy keys. Rehearse recovery on a separate schema if any advanced policies have been saved. Do not unapply 0003 in production. It owns the working analysis queue.
