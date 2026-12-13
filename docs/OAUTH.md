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

Use a private interactive SSH terminal. The [Toolforge environment variable commands](https://wikitech.wikimedia.org/wiki/Help:Toolforge/Envvars) accept hidden input but can print the resulting values. Suppress command output and type each credential only at its own hidden prompt. Stop on any failure. For secret-only rotation, skip the ID step.

```sh
ssh derdakiilias@login.toolforge.org
become wikicontest-manager
test "$(id -un)" = tools.wikicontest-manager || exit 1
test "$HOME" = /data/project/wikicontest-manager || exit 1
test -t 0 || exit 1
printf '%s\n' 'Enter the client ID in the hidden prompt and press Enter'
toolforge envvars create WCM_OAUTH_ID >/dev/null 2>&1 || exit 1
printf '%s\n' 'Enter only the replacement secret in the hidden prompt and press Enter'
toolforge envvars create WCM_OAUTH_SECRET >/dev/null 2>&1 || exit 1
toolforge webservice python3.13 restart
```

Open [sign-in](https://wikicontest-manager.toolforge.org/login/). Check the consent screen, approve only identity, verify the return to My contests, sign out and repeat. Test a denial and a second unrelated account. No role is automatic. The numeric subject appears under My contests. Do not share browser URLs containing codes.

## Handoff of the protected draft

Contest 1 has no owner. A maintainer can bind it once after independent verification of the intended organizer, their current public account name and their numeric OAuth subject. Never assign the first visitor automatically. In the dedicated Python runtime, substitute the verified values.

```sh
cd "$HOME/www/python/src"
../venv/bin/python manage.py assign_draft_owner 1 --subject 'SUBJECT' --name 'EXACT ACCOUNT NAME'
../venv/bin/python manage.py check_deployment
```

This creates one audited owner membership. The simulation hold remains in effect. Organizer confirmation of reservation limits is a separate decision.
