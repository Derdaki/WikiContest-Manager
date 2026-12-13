# Administration

## ToolsDB backup and restore drill

Use the dedicated account. Check disk quota and access restrictions. Retain encrypted copies only in approved storage. No automated offsite backup has been verified. The example derives the dedicated prefix from MariaDB and uses a new drill database.

```sh
test "$(id -un)" = tools.wikicontest-manager || exit 1
umask 077
mkdir -p "$HOME/private-backups"
cfg="$HOME/replica.my.cnf"
host=tools.db.svc.wikimedia.cloud
prefix=$(mariadb --defaults-file="$cfg" -h "$host" -Nse "SELECT SUBSTRING_INDEX(USER(),'@',1)")
printf '%s' "$prefix" | grep -Eq '^s[0-9]+$' || exit 1
db="${prefix}__wikicontest"
stamp=$(date -u +%Y%m%dT%H%M%SZ)
dump="$HOME/private-backups/$stamp.sql"
mariadb-dump --defaults-file="$cfg" -h "$host" --single-transaction --quick --skip-lock-tables "$db" > "$dump" || exit 1
test -s "$dump" || exit 1
sha256sum "$dump" > "$dump.sha256"
sha256sum -c "$dump.sha256" || exit 1
restore="${prefix}__wcmtest${stamp}"
mariadb --defaults-file="$cfg" -h "$host" -e "CREATE DATABASE $restore CHARACTER SET utf8mb4 COLLATE utf8mb4_bin" || exit 1
mariadb --defaults-file="$cfg" -h "$host" "$restore" < "$dump" || exit 1
for name in "$db" "$restore"; do
  mariadb --defaults-file="$cfg" -h "$host" "$name" -e 'SELECT COUNT(*) FROM contests_revision; SELECT COUNT(*) FROM contests_decision; SELECT COUNT(*) FROM contests_audit; CHECK TABLE contests_record, contests_revision;'
done
```

Compare counts at a stable cutoff. Test the recovered database separately before cutover. Production replacement requires explicit approval, a write freeze, a new backup and reconciliation of decisions since the snapshot. Remove disposable copies under your approved retention schedule. See [SQLite recovery](../INSTALL.md).

## Rollback

Record git rev-parse HEAD and showmigrations before upgrading. Pause contests, allow the worker to finish and temporarily remove only wcm-sync. Back up first. Test migrate --plan against a copy. For a compatible schema use git switch --detach PREVIOUS_COMMIT in the dedicated checkout, reinstall the corresponding requirements inside the Python runtime, collectstatic and restart this service. For incompatible schemas restore to a new database and rehearse reverse migrations first. Recheck health, access, counts and job logs before rescheduling.

## Troubleshooting

- Login 503 means missing consumer values. Check registration, origin, clock, proxy and environment variable names without displaying the values.
- HTTP 403 can indicate missing membership rights, CSRF failure, participant conflict, incomplete evidence or an active lease. Never grant technical admin rights to bypass review.
- Worker interruption leaves per-page checkpoints. Retry after 30 minutes if a lease is abandoned. Check Run and logs. The periodic command skips drafts. Select a draft explicitly only for a requested backfill.
- Partial coverage requires checking missing sources and adapter settings. Monitor redirect targets by stable ID. Pause before changing the parser. A change invalidates its checkpoint and requires backfill.
- Run verify_history for each monitored contest after visibility changes. On a mismatch, restrict adjudication, inspect checkpoints and article facts, remove affected exports and stale backups and rebuild only from public revisions. Between checks visibility may change.
- Run clearsessions regularly. Get community approval for a retention schedule before launch. Automatic expiry of old appeals, snapshots, runs and backups remains outstanding.
