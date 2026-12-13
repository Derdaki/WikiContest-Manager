# Wikimedia OAuth registration

The public [application](https://wikicontest-manager.toolforge.org/) is available. Sign-in is disabled until the maintainer registers a consumer and provisions both credentials. No Wikimedia password, client secret or token belongs in chat, Git, a ticket, a URL or an email.

## Form prepared for the maintainer

Sign in to Meta with the account responsible for the application. Open [Propose an OAuth 2.0 consumer](https://meta.wikimedia.org/wiki/Special:OAuthConsumerRegistration/propose/oauth2). Follow the [Wikimedia authentication guide](https://www.mediawiki.org/wiki/Wikimedia_APIs/Authentication) and the [Toolforge OAuth guide](https://wikitech.wikimedia.org/wiki/Help:Toolforge/My_first_Django_OAuth_tool).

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

Use an interactive SSH terminal. Each create command prompts privately for its value. These are first-time instructions for this tool alone.

```sh
ssh derdakiilias@login.toolforge.org
become wikicontest-manager
test "$(id -un)" = tools.wikicontest-manager || exit 1
test "$HOME" = /data/project/wikicontest-manager || exit 1
toolforge envvars create WCM_OAUTH_ID
toolforge envvars create WCM_OAUTH_SECRET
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
