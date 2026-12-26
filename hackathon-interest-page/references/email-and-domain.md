# Email and domain

Every message goes into the `emails` table first; a cron every minute sends what is due. Nothing is lost if Resend is down, the allowance runs out, or the domain isn't verified.

## Outbox rules

- One address gets at most one message per ten minutes and three a day, whoever types it in.
- Up to 10 per run, about 130 ms apart. Resend's default limit is 10 requests a second **per team**, shared
  by every key and project on the account (Resend docs, checked 2026-12-01). Widen the gap if the team is shared.
- Send with an `idempotency-key` of `<project>-<row>-<attempt>`.
- Retries: 2 minutes, doubling to at most 6 hours, 8 tries, then `failed`.
- A 429 (rate limit or `daily_quota_exceeded`), 401, or 403 pushes that row back (an hour for quota and auth)
  and stops the run; the next minute carries on. Quota and auth rows never reach `failed`.
  Any other 4xx fails at once. A 2xx with no `id` counts as a failure.
- Each send claims its row for 10 minutes. A row left in `sending` goes back to `queued` after that, or to `failed` after 8 tries.
- The email-link token is made when the mail is sent, not when it is queued, so a welcome held in the sandbox still gets its full 14 days.
  A queued "here is your ticket again" mail expires after 1 hour.
- Skip suppressed addresses. Skip unsubscribed ones, except for a ticket link they just asked for.
- `EMAIL_DAILY_MAX` is a brake (90 when unset). Set it below the plan's limit if the account is shared.
- Without `LINK_SECRET` nothing sends. A daily digest goes to the owner when there were new signups.

## Sandbox until verified

While `EMAIL_FROM` is `onboarding@resend.dev`, Resend only delivers to the account owner.
The Worker sends only the owner's mail and holds the rest in the queue until the domain is verified.

## Steps

The clipboard commands below are macOS (`pbpaste`, `pbcopy`).

1. **Key.** The owner creates a key and copies it. Check it without printing it:
   `pbpaste | grep -q '^re_' && echo ok`, then `pbpaste | npx wrangler secret put RESEND_API_KEY`.
   Narrow the key to sending only. Lock it to the domain once that is verified; Resend only allows that afterwards.
2. **Domain.** Add the domain in Resend. Find the real DNS host with `dig NS <domain>`;
   it may not be where the site is hosted. In the first run the domain's DNS was at
   Squarespace, which asked for a Google sign-in before any change. That sign-in is the owner's step.
3. **Records.** Add what Resend shows: TXT `resend._domainkey` (DKIM), the `send`
   records (SPF and bounce), and TXT `_dmarc` with `v=DMARC1; p=none;`. Confirm against the
   authoritative nameserver with `dig @<ns> TXT resend._domainkey.<domain>`, then press Verify.
4. **Sender.** Set `EMAIL_FROM` to `"<Event> <hackathon@<domain>>"`, then build and deploy.
5. **Webhook.** In Resend, add `<APP_URL>/api/resend` for delivered, bounced, complained,
   failed, and suppressed. Copy the signing secret, run `pbpaste | grep -q '^whsec_' && echo ok`,
   pipe it to `wrangler secret put RESEND_WEBHOOK_SECRET`, then `pbcopy < /dev/null`.
6. **Bots.** `npx wrangler turnstile widget create <name> --domain <host> --mode managed` (an alpha command in wrangler 4).
   Put the site key in `vars`, the secret through `secret put`. Test locally with Cloudflare's
   always-pass and always-fail test keys first.
7. **Postal address.** Canada's anti-spam law (CASL) and the US CAN-SPAM Act ask for a mailing
   address in the footer. Ask the owner, and put it in `EMAIL_POSTAL`. It stays on the dashboard's checklist until it is filled.
8. **Test.** Press "Send me a test" in the dashboard, then sign up with a real address.
   Both must show `delivered`.

**Consent.** Follow [hackathon-website](../../hackathon-website/SKILL.md) for consent wording, CASL and GDPR. Here the form says what people get and that they can unsubscribe; `created_at` and `source` are the record, and the CSV export includes both.

## Clipboard hygiene

- Check a secret's prefix before any `secret put` from the clipboard, without printing it.
- Never let the organizer key sit on the clipboard while pasting something else.
- Clear the clipboard after every secret: `pbcopy < /dev/null`.
- To give the owner the organizer key: `! sed -n 's/^ADMIN_TOKEN=//p' .prod.vars | tr -d '\n' | pbcopy`.

## Messages

Keep them short: a dark layout matching the site, a plain-text part, one button.

| Kind | Subject | Link |
|---|---|---|
| welcome | Confirm your spot at `<Event>` | `#open=<token>`, valid 14 days, single use |
| again | Your `<Event>` ticket | `#open=<token>`, valid 1 hour |
| digest | `<n>` new on the list | dashboard |
| test | Email is working | dashboard |

The footer says why they got it and that ignoring it stops further mail. It includes the postal address and an unsubscribe link.
Tokens are 32 random bytes in base64url (43 characters).
