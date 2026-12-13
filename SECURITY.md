# Security

Use a private vulnerability report when available or contact the [maintainer](https://meta.wikimedia.org/wiki/User:DERDAKI_ILIAS) privately. Do not publish working credentials, participant cases, dumps or session cookies. Rotate compromised secrets and sessions through the appropriate provider.

Use a dedicated Toolforge account with a minimal maintainer set. Keep DEBUG disabled. The OAuth consumer requires only identity. Requests use a fixed HTTPS host list, safe query action, no external redirects and bounded responses. Contest permissions are checked on the server. Data-changing forms require CSRF tokens. Source markup is escaped and never executed. Decisions targeting the actor's normalized current or observed historical username are denied.

Coverage limits remain. Per-process rate limits do not provide shared quotas. A trusted proxy must overwrite forwarding headers. Historical name resolution is incomplete. Visibility changes between checks, long worker leases, local filesystem access, private logs, appeal retention and operator-level database access require operational controls. Do not use these results for automatic penalties. No independent penetration test or live production security certification has been performed.
