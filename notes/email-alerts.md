# Email alerts (2026-12-10). Being built, hidden: not to be put out until the owner says so.

## Built so far
- `alerts_worker/` (Worker `state-alerts`, at statebilltracker.org/emails/*, its data in the D1 database `state-alerts`):
  sign-up, confirming, settings, stopping, unsubscribing, and the morning's send. Uploaded by hand from that folder
  (`npx -y wrangler@4.152.0 deploy`), not by workers.yml. Its secrets: RESEND_KEY (also ~/.resend_key; it can only send),
  LINK_SECRET, and **ALLOW**, the test's addresses: anyone else's sign-up is answered but not stored or written to. "*"
  opens it to everyone: only when the owner says so. Test: `node test/alerts_check.mjs` (in check.sh; nothing is sent).
- `lists_pages/moves.js` says which steps count, in the build; build_data.py's write_moves() writes each state's
  data/moves.json (the last two weeks' steps, meetings to come, what's next; nothing about anyone).
- `lists_pages/emails.js`: the link on /your-bills/ and keeping stars in step. Hidden unless the browser has opened
  /your-bills/?emails=test.
- Where it differs from the plan below: the "Next:" words are worked out more simply than the bill's own panel (billfacts.js's
  stepNow()), and left out where that can't say.
- **Lists** (2026-12-10, the owner: yes): each list's tab on Your bills, made or followed, has its own "Email me updates";
  following alone sends nothing. One email still; a list's bill says "On Earth list", a bill its author adds gets one
  line, a bill taken off stops. No sides in the email; the author can't see who gets emails. Read each morning from the lists
  Worker. Settings shows each list with a Stop. Signing up from a list covers that list, not the stars. Issues: not now.
- **Not built yet:** the link in an opened bill; opening the bill's contact box from the email's button; meetings moved
  or canceled; a sign-in link for a new device (signing up again with the same address does it now); stopping an address
  that bounces; bills that die when a session ends; text of the privacy section.

The owner, 2026-12-10: yes to the site holding people's emails and the bills they follow; "let's design it but not put it
out yet." The screens: claude.ai/artifact/NqZckttWvbTaA4VaRxASHX (private to the owner).

## What people see
1. **Sign up:** one small text link, "Email me updates", in /your-bills/'s count line and last in a starred bill's quiet row.
   The email field opens only when it's clicked. No box, no prompt after starring (the owner, 2026-12-10, of a colored
   box: "pretty obtrusive"). No account.
2. **Confirm:** an email with one button. Nothing else is sent until it's clicked; unconfirmed addresses go after 7 days.
3. **The email:** at most one a day, only when a bill moved. Bills a person can act on first, one button each, to the bill
   with its contact box open. Subject: the biggest news ("S120B is on the governor's desk, and 1 more").
   Each bill says what changed and, while it can still move, what's next (the owner, 2026-12-10): "What changed: It was sent
   to the governor Dec 8. Next: The governor signs or vetoes it, by about Dec 19." The next step is the bill panel's own
   (tracker.html's nextHead()), which has to run in the build for this; where the site doesn't know it, nothing is said.
4. **Settings,** from a private link in each email: daily or weekly, unsubscribe and delete.

**What counts as moving** (proposed to the owner 2026-12-10; narrower than the site's "New"): put on a committee agenda, or
that meeting moved or canceled; a committee or floor vote, pass or fail; its text changed (an amendment adopted, not one only
filed, nor a new print number alone); sent to the governor; signed, vetoed or law without a signature; a veto overridden;
the voters' decision; died. Not: introduction, referral, readings and calendars, the other house receiving it, sponsors,
fiscal notes, law numbers. One day's steps are one email, the most important first. (Agendas are in `agenda`, not the
history: a sent meeting is remembered by committee and day.)

**One list per address** (proposed 2026-12-10). Every starred bill is in it, from any state and any device; a bill twice is
one bill. The same browser adds later stars without confirming again (it keeps a token); another device's bills join after
a click in a confirming email, so a stranger can't add bills to someone's list. Unstarring takes a bill out. Clearing a
browser's data doesn't.
**Stopping:** "Stop emails about this bill" under each bill; "Unsubscribe" at the bottom, to a page with one button (mail
scanners open links, so opening it alone does nothing), and the mail app's own Unsubscribe button (List-Unsubscribe-Post).
Unsubscribing deletes the address and its list at once; the stars in the browser stay.

## How it would be built
- **No personal data on GitHub** (the repo and its logs are public). publish.yml writes one public file of the day's bill
  changes; a Worker, once a morning, matches it to the subscribers and sends.
- **Storage:** Cloudflare D1 (KV's free plan allows 1,000 writes a day): email, confirmed or not, daily or weekly, bills, the
  last step sent for each. Not stored: sides, actions logged, county, opens or clicks (no tracking pixels).
- **Starred bills live in each browser,** so a signed-up browser sends its stars as they change. ("One list per address", above.)
- **A bad data day:** hold a state's emails when unusually many of its bills change at once, or when a bill's news goes
  backward; tell the owner. (Kansas's wrong votes of 2026-12-10 are the kind.) Never send the same step twice.
- **Abuse:** limit sign-ups by address and by visitor; every send carries one-click unsubscribe; bounces and complaints
  stop an address at once.
- **The sending service:** Resend's free plan (listed at 3,000 a month, 100 a day) or Cloudflare's Email Service (beta, paid
  plan). Check both prices and terms first. The service handles the addresses: name it in the privacy section.

## Before it goes out
- No mailing address in the footer (2026-12-10): the federal rule is for advertising email, which these aren't (no ads, no
  donation asks in them). Check the sending service's own rules.
- The owner: an account with the sending service, and the About page's
  privacy section (their own text: propose, don't rewrite). tracker.html's privacy line ("Your watchlist stays in your
  browser unless you publish it") also needs changing.
- A test with the owner and a few people they choose, then everyone.
- Later, maybe: followed lists and issues in the same email; text messages (they cost money for each one).
