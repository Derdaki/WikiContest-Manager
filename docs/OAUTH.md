# Wikimedia OAuth operation

The maintainer has registered the consumer for the [application](https://wikicontest-manager.toolforge.org/). Use the existing client. Sign-in requires both credentials and a successful profile exchange. No Wikimedia password, client secret or token belongs in chat, Git, a ticket, a URL or an email.

## Registration settings

Sign in to Meta with the account responsible for the application. Open [registered consumers](https://meta.wikimedia.org/wiki/Special:OAuthConsumerRegistration/list) and select WikiContest Manager. Check the existing consumer against these settings. Follow the [Wikimedia authentication guide](https://www.mediawiki.org/wiki/Wikimedia_APIs/Authentication) and the [Toolforge OAuth guide](https://wikitech.wikimedia.org/wiki/Help:Toolforge/My_first_Django_OAuth_tool).

| Field | Value |
|---|---|
| Application | WikiContest Manager |
| Version if requested | 0.2.0 |
| Home | https://wikicontest-manager.toolforge.org/ |
| Source | https://github.com/Derdaki/WikiContest-Manager |
| License | GPL-3.0-only |
| Privacy policy | https://wikicontest-manager.toolforge.org/info/privacy/ |
| Callback, exact match including final slash | https://wikicontest-manager.toolforge.org/oauth/callback/ |
| Client | Confidential, server-side, multiple users. Leave owner-only and callback prefix matching off |
| OAuth 2 grant types | Authorization code and Refresh token |
| Access | User identity verification only. No email, private data, editing, administrative or client credentials grants |
| Description | Independent read-only contest dashboard for Wikimedia organizers. Sign-in identifies the account for contest-specific permissions and private appeals. Public revision metadata is fetched separately without user tokens. The application never edits wikis or posts warnings. |

The maintainer must accept any applicable terms personally. Store both returned credentials in a private password manager immediately. Complete any consumer review required by Wikimedia. The application uses state, a ten-minute limit, S256 PKCE and the [profile endpoint](https://www.mediawiki.org/wiki/Extension:OAuth). It discards tokens after the profile exchange.

## Provision the approved client

For any exposed secret, use the existing consumer's management page on Meta to reset the key before deployment. Save the newly issued secret privately. Never test or deploy the previous value. Consumer registration, approval for other accounts and successful authentication are separate milestones.

The production client has already been registered and its public identifier verified against Meta. A SHA-256 digest of that public ID is pinned to the dedicated hostname in manager/oauth_registration.py. A mismatched identifier, exchanged fields, duplicate values or wrong callback disables login before redirection. The callback checks configuration again. No client secret is hashed into the repository.

Use a private interactive SSH terminal for rotation. Keep the verified ID in place. The [Toolforge environment variable commands](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Envvars) can display the resulting value. Disable tracing and suppress output. Enter only a newly issued secret after invalidating the exposed value on Meta.

```sh
ssh derdakiilias@login.toolforge.org
become wikicontest-manager
test "$(id -un)" = tools.wikicontest-manager || exit 1
test "$HOME" = /data/project/wikicontest-manager || exit 1
test -t 0 || exit 1
set +x
printf '%s\n' 'Enter the newly issued secret at the hidden prompt'
toolforge envvars create WCM_OAUTH_SECRET >/dev/null 2>&1 || exit 1
toolforge webservice python3.13 restart
```

For a new consumer only, verify its public ID and exact callback against the registration first. Update the public binding and its tests through review. Provision WCM_OAUTH_ID separately at a hidden prompt. Never put either credential on a command line. Do not append a newline to a value provided through stdin. Preserve the 16,384-byte uWSGI buffer and request logging suppression.

Run python manage.py check_deployment inside the Python runtime. Then run python ops/https_check.py from the development checkout. It parses a fresh redirect without following it, checks the public registration binding, endpoint, callback and PKCE, and checks a denied callback. Never log Location headers, raw requests, process environments, cookies or query strings. A correct redirect alone cannot verify that Meta invalidated the previous secret.

Open [sign-in](https://wikicontest-manager.toolforge.org/login/). Check the consent screen, approve only identity, verify the return to My contests, sign out and repeat. Test a denial and a second unrelated account. No role is automatic. The numeric subject appears under My contests. Do not share browser URLs containing codes.

## Handoff of the protected draft

Contest 1 has no owner. A maintainer can bind it once after independent verification of the intended organizer, their current public account name and their numeric OAuth subject. Never assign the first visitor automatically. In the dedicated Python runtime, substitute the verified values.

```sh
cd "$HOME/www/python/src"
../venv/bin/python manage.py assign_draft_owner 1 --subject 'SUBJECT' --name 'EXACT ACCOUNT NAME'
../venv/bin/python manage.py check_deployment
```

This creates one audited owner membership. The simulation hold remains in effect. Organizer confirmation of reservation limits is a separate decision.
