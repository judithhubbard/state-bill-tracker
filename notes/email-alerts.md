# Email alerts (2026-12-10). Public since 2026-12-15 (the owner: yes): ALLOW is "*", lists_pages/emails.js shows the
links in every browser, Resend's webhook (bounced, complained, suppressed) and its secret RESEND_WEBHOOK are in, and the
About page's "How can you use this tracker" says "or get an email when they do" (the owner's yes). Resend's free plan
is listed at 100 emails a day and 3,000 a month: a failed send is tried again the next morning; move to the paid plan
when sign-ups near 80.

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
- **Built 2026-12-11 (still hidden the same way):**
  - **In an opened bill:** "Email me updates" last in a starred bill's quiet row (tracker.html's logBlock(), the bill
    panel only, not the watchlist's cards); the address field opens under the row. Once the starred bills' emails are on,
    the panel says nothing (`BillEmails.link("", true)`): every bill would repeat it. It covers all the starred bills.
  - **The email's button** ("Write to the governor") goes to the bill's page with `?contact`: the bill opens with
    "Contact lawmakers about this bill" open (openFromHash(), TA_STATE's fold). The address bar then drops it.
  - **A meeting moved or gone:** the Worker remembers the meetings it took in. One that's no longer in the bill's agendas
    before its day: the same committee on another day says "It's now on the Senate Health Committee agenda for Thursday,
    Dec 17, not Dec 15." (to everyone following); else "It's no longer on the Senate Health Committee agenda for Tuesday,
    Dec 15." (only to those told of the meeting). **The data can't say "canceled":** a canceled meeting drops out of the
    agendas, and so does a bill taken off one (or a meeting moved to another committee), and moves.json can't tell them
    apart, so the email says only what's known. Ten or more of a state's meetings gone at once, over half of those known,
    is taken for a failed agenda download and not said.
  - **Signing in on another browser:** signing up with an address already signed up sends "Sign in to your bill emails"
    in place of the confirming email; its click adds that browser's stars and stars the emails' bills there. The
    settings page has "Sign in on this browser" (its private link is the proof), hidden where the browser is signed in.
    The sign-up's answer is the same either way, so it doesn't tell anyone whether an address is signed up.
  - **Bounces and complaints:** `/emails/resend`, Resend's webhook, checked by its signature (Svix's scheme, five
    minutes' leeway). A hard bounce ("Permanent"), a spam complaint or a suppressed address is deleted at once as
    unsubscribing does, and a hash of it (table `blocked`, never the address) keeps sign-ups from emailing it again.
    **Needs the owner:** in Resend's dashboard, Webhooks, add `https://statebilltracker.org/emails/resend` with the events
    email.bounced, email.complained and email.suppressed; then from alerts_worker/, `npx -y wrangler@4.152.0 secret put
    RESEND_WEBHOOK` and paste its signing secret (whsec_...). Until then every call to it is refused (the sending key
    can't make webhooks).
  - **Died when the session ended:** "Died when the session ended, Dec 31." once, by the site's own reading (billfacts.js's
    factsOf(): no longer alive; not ended before it, carried over, passed inside another bill or a special session's;
    stage 2 or less), within 45 days of the end: once billsDied() says so, at its sessionEnds() or else its last floor
    vote (Texas: June 2, 2025); a session no longer current whose bills were still alive on December 31 of its last year,
    that day (New York's 2025-26, January 2027) (lists_pages/billlabels.js's endOn, moves.js's ended(); checked with a
    made-up today for both). Bills whose only news is this are only numbers in moves.json ("e": [day, "S1 S2 ..."]: a whole
    session's titles would be megabytes), so the email has the title only where the Worker already had it.
- **Legislators followed (2026-12-12, the owner: yes; docs/features.md, "Following a legislator"):** a signed-up browser
  whose starred bills' emails are on sends the members it follows with its stars (lists_pages/emails.js's sync(): `madd`,
  `mremove`, "st|house|slug|name"; sign-up sends them too; kept in step as `msent`), into the table `members`. Each morning,
  11:00-11:45 UTC, before the states' news, the Worker reads each followed member's bills (`readMember()`: the state's
  data/status.json and the member's piece in each live session, found as the page finds them) into `member_bills`
  (bills theirs at the first read aren't "added"); the `follows` view takes them in, so their steps come as any bill's,
  with "By Sen. Zellnor Myrie" under a bill that isn't starred, and a bill newly theirs is one line, "New bills by Sen.
  Zellnor Myrie: NY S 120, NY S 121" (as a list's added bills). Introducing a bill still isn't a step. Settings lists each
  ("Bills by Sen. ...") with a Stop. At most 50 a person; 12 members read a run. **Needs a manual step to go live**
  (the Worker isn't deployed by workers.yml): from alerts_worker/, `npx -y wrangler@4.152.0 d1 execute state-alerts
  --remote --file=schema.sql` (new tables; the `follows` view is made again), then `npx -y wrangler@4.152.0 deploy`.
  Until then the site's syncs carry the extra fields and the old Worker ignores them.
- **Counts for the owner (2026-12-18, not uploaded yet):** `GET /emails/stats` with `Authorization: Bearer <STATS_KEY>`
  answers counts only (subscribers, sign-ups a day, waiting, what they follow, emails a day, bounces, unsubscribes) for
  tools/readership.py; 404 until the secret STATS_KEY is set. The hits table now keeps `sent<day>`, `mail<day>`
  (confirming and sign-in emails) and `unsub<day>` for 400 days (sent was kept two). docs/hosting.md, "Readership page".
- **Not built yet:** the privacy section's text (proposed below, for the owner).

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
- A test by the owner alone (2026-12-11: no other testers for now), then everyone, when she says so.
- Later, maybe: followed issues in the same email (lists and legislators are in it); text messages (they cost money for each one).

## Privacy wording (the owner approved 2026-12-11, with "everything on it is public"; live on about.html and tracker.html)
About page, "Your privacy" (about.html), in place of its paragraph; her own words kept where they still hold:

> Your watchlist and settings stay in your own browser. If you share a list, its bills, its title and any notes you add
> are stored so others can see them. If you sign up for emails, we keep your email address and which bills and lists you
> get emails about, and nothing else: not your sides, notes or actions, and the emails have no tracking. They're sent
> through Resend, which handles your address only to deliver them. Unsubscribing deletes your address at once; an
> address that isn't confirmed is deleted after a week, and one that bounces or marks an email as spam is deleted too.
> The site doesn't sell or share anything about you. We do count visits with GoatCounter, which doesn't track
> individuals.

(Dropped from hers: "The site doesn't ask for your name or email", no longer true once emails are open.)

tracker.html's line under each state's page (line "Privacy: this site counts visits ..."):

> Privacy: this site counts visits and which features get used, without cookies and without tracking anyone. Your
> watchlist stays in your browser unless you publish it or sign up for emails about it.
