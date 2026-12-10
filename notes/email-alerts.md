# Email alerts: the design (2026-12-10). Not built, not to be put out yet.

The owner, 2026-12-10: yes to the site holding people's emails and the bills they follow; "let's design it but not put it
out yet." The screens: claude.ai/artifact/NqZckttWvbTaA4VaRxASHX (private to the owner).

## What people see
1. **Sign up:** one small text link, "Email me updates", in /your-bills/'s count line and last in a starred bill's quiet row.
   The email field opens only when it's clicked. No box, no prompt after starring (the owner, 2026-12-10, of a colored
   box: "pretty obtrusive"). No account.
2. **Confirm:** an email with one button. Nothing else is sent until it's clicked; unconfirmed addresses go after 7 days.
3. **The email:** at most one a day, only when a bill moved. Bills a person can act on first, one button each, to the bill
   with its contact box open. Subject: the biggest news ("S120B is on the governor's desk, and 1 more").
4. **Settings,** from a private link in each email: daily or weekly, unsubscribe and delete.

Sent for: a hearing scheduled, a committee or floor vote, sent to the governor, signed or vetoed, sent to the voters, dead
for the session. Not sent for: paperwork (referrals, readings, new sponsors). The words are the Watchlist tab's "New:" words.

## How it would be built
- **No personal data on GitHub** (the repo and its logs are public). publish.yml writes one public file of the day's bill
  changes; a Worker, once a morning, matches it to the subscribers and sends.
- **Storage:** Cloudflare D1 (KV's free plan allows 1,000 writes a day): email, confirmed or not, daily or weekly, bills, the
  last step sent for each. Not stored: sides, actions logged, county, opens or clicks (no tracking pixels).
- **Starred bills live in each browser,** so a signed-up browser sends its stars as they change. Signing up with the same
  email on a second device adds its bills, once confirmed.
- **A bad data day:** hold a state's emails when unusually many of its bills change at once, or when a bill's news goes
  backward; tell the owner. (Kansas's wrong votes of 2026-12-10 are the kind.) Never send the same step twice.
- **Abuse:** limit sign-ups by address and by visitor; every send carries one-click unsubscribe; bounces and complaints
  stop an address at once.
- **The sending service:** Resend's free plan (listed at 3,000 a month, 100 a day) or Cloudflare's Email Service (beta, paid
  plan). Check both prices and terms first. The service handles the addresses: name it in the privacy section.

## Before it goes out
- The owner: a mailing address for the footer (a P.O. box), an account with the sending service, and the About page's
  privacy section (their own text: propose, don't rewrite). tracker.html's privacy line ("Your watchlist stays in your
  browser unless you publish it") also needs changing.
- A test with the owner and a few people they choose, then everyone.
- Later, maybe: followed lists and issues in the same email; text messages (they cost money for each one).
