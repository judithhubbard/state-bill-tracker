# From the Albany Bill Tracker session, November 12, 2026

Things the owner ran into on albanybilltracker.org this month that the new site should get right. None of these is
fixed on the NY site yet, so they won't turn up when you compare `git log`.

## 1. Bills that can't move still look like they're moving

In November the owner filtered to Tompkins County and saw bills marked "Amended by the sponsor · Nov 9, 2026" and
"Referred to the Rules Committee · Nov 9, 2026". They asked what that meant when the Legislature isn't meeting.

It means nothing. Lawmakers can amend bills and file new ones at any time without a meeting. A new Senate bill
filed in the interim goes to Rules, and the 2025–26 bills all die December 31. The fall amendments are usually
preparation for refiling in January, and the November bills are statements. One example is S10734 (Liu), filed a
month after Governor Hochul opted New York into the federal scholarship tax credit. It would give that decision to
the Regents starting in 2028.

Your `floorVotesOver()` already puts these bills under "Out of time". But each bill's row status, and the newest
line in the panel, still read like progress. When `floorVotesOver()` is true and a bill is at stage 0–2:
- Don't lead the row with an interim amendment or referral as the latest news, or
- add a short line such as "The Legislature isn't meeting. This bill can't move until it's refiled in January."

Check what this means for other states' calendars, such as states with interim committees or year-round
legislatures. `STATE.floorVotesEnd === false` already covers the year-round case.

## 2. The second-year return reads as a defeat

The owner couldn't follow the biosolids moratorium: A6192D (Kelles) and S5759C (Harckham). What happened:

- **June 12, 2025:** the Senate passed S5759C.
- **June 13, 2025:** the Assembly substituted it for A6192D and put it on the floor calendar, but never voted on it.
- **Jan 7, 2026:** S5759C showed "DIED IN ASSEMBLY" and "RETURNED TO SENATE", then went back to Senate committee. It
  stalled in Finance.
- **Jan 7, 2026:** A6192D, set aside in June, reappeared on the Assembly calendar (CAL.154) and was never voted on.

Two lines confuse readers:
- **"Died in the Assembly"** (your `tracker.html` plainAction, `/^died in (Senate|Assembly|House)$/`) sounds like it
  was voted down. When it's on the first day of the second year next to "returned to", word it as the reset it is.
  Something like "Sent back to the Senate at the start of the second year; the Assembly hadn't voted. It has to
  pass the Senate again."
- **The replaced bill coming back.** "Replaced by the other house's version" followed by "Placed on the floor
  calendar" months later needs a word of explanation, for example "Back on the Assembly calendar after the
  Senate's version was sent back."

The owner's question afterward was "So it passed one house in 2025 but neither in 2026?" The answer is yes, and
the panel should make that easy to see without having to ask. That might be a one-line summary when a bill was
sent back in the second year: "Passed the Senate in 2025; that vote was reset in January 2026, and it hasn't
passed either house since."

Other states have their own carryover rules (New Jersey's bills die at the end of its two-year session, and so on).
If this goes in the profile, give each state its own wording rather than reusing New York's.

## 3. Smaller notes

- **GitHub Actions:** `actions/checkout@v4` and `actions/setup-python@v5` show Node 20 retirement warnings. Move to
  their current versions when convenient. Both repos use them.
- **The owner's style still holds:** short, plain wording. Explain jargon with a tip, not a paragraph.
