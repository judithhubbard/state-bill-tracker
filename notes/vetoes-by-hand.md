# Veto messages to copy by hand (2026-12-07)

Every veto of 2023-26 still without the governor's message once the sources wired on 2026-12-07 have run (Michigan's
Public and Local Acts letters, Vermont's and Virginia's governors' own copies: notes/veto-reasons-survey.md), where no
allowed source for programs exists. Each line names the page a person can open in a browser to read the letter. The
program never fetches these pages (robots.txt bars them, or they answer programs with a bot challenge); a person reading
them and pasting the text is fine.

Not listed, because they will arrive by themselves: Colorado's 12 vetoes of 2026 (the 2026 House and Senate Journals,
checked weekly), Florida's Senate bills of 2026 (SB 382, SB 688: the Senate Journal of the 2027 session's first day),
Maine's HLD 307 (the House record of 2026-04-29), New York's newest messages. Pocket vetoes have no message (the bill
panel now says so: tracker.html's `pocketNote()`).

## How to paste a letter

Each state's file is `states/<st>/vetoes_by_hand.json` (states/letters.py's `by_hand()`; Minnesota, Delaware, Indiana and
Pennsylvania already use it). Create the file if it isn't there. The shape:

```json
{
 "2025": {
  "HB11": {
   "day": "2025-07-01",
   "url": "the page you copied it from",
   "source": "The governor's letter of 2025-07-01, linked from <page>; copied by hand 2026-12-..",
   "text": "First paragraph of the reasons.\nSecond paragraph.\nLast paragraph."
  }
 }
}
```

- The top key is the site's session for the bill: the year in the bill's address on the site (statebilltracker.org/fl/
  2025.html, /tn/2025.html for 2025-26), which is the year the session started.
- The bill key is the number as the site writes it, without spaces or leading zeros: `HB11`, `SB455`, `H7183`, `S830`.
  For a House and Senate pair shown as one bill, either number works.
- `text`: the reasons only, paragraphs joined by `\n`; leave out the address, "Dear ...", the formula that names the bill
  ("Pursuant to ..., I veto ...") and the closing and signature. `day` is the letter's date. Add `"kind": "line-item"`
  only for items vetoed in a bill that became law.
- Then run `python3 test/data_check.py <st>` and rebuild the state.

## Tennessee (2): states/tn/vetoes_by_hand.json, session "2025"

Every official host bars programs (tn.gov 403, capitol.tn.gov robots "Disallow: /", sos.tn.gov CloudFront 403).

| Bill | Vetoed | Where to read it |
|---|---|---|
| SB455 (HB527) | 2025-05-05 | wapp.capitol.tn.gov/apps/BillInfo/Default.aspx?BillNumber=SB0455&GA=114 (the Senate Journal of the day it was returned), or the governor's release on tn.gov/governor |
| HB1882 (SB1649) | 2026-05-01 | wapp.capitol.tn.gov/apps/BillInfo/Default.aspx?BillNumber=HB1882&GA=114, or tn.gov/governor |

## Rhode Island (11): states/ri/vetoes_by_hand.json, sessions "2023" to "2026"

The governor's releases on governor.ri.gov (allowed) link the "transmittal with disapproval" letters on
files.constantcontact.com, whose robots.txt refuses programs. Open the links in a browser.

| Session | Bill | Vetoed | Letter |
|---|---|---|---|
| 2023 | H5206 (S1097) | 2023-06-24 | governor.ri.gov/press-releases, the release of 2023-06-24 ("transmittal with disapproval") |
| 2023 | H5815 (S672) | 2023-06-24 | same release |
| 2023 | S990 (H6494) | 2023-09-26 | governor.ri.gov/press-releases, the release of that day |
| 2024 | H7733 (S2621) | 2024-06-26 | https://files.constantcontact.com/95de6620601/40509ccf-796c-4fe8-9887-802a2f034780.pdf (from governor.ri.gov/press-releases/governor-mckee-acts-final-bills-legislative-session) |
| 2024 | S2436 (H8059) | 2024-06-26 | https://files.constantcontact.com/95de6620601/694d0b30-c135-45b8-98be-77671a8fc604.pdf |
| 2024 | H7231 (S2704) | 2024-06-26 | https://files.constantcontact.com/95de6620601/5dffdb2e-3323-4702-8de6-ac3e8ad029cd.pdf |
| 2024 | S2935 (H7830) | 2024-06-26 | https://files.constantcontact.com/95de6620601/61919c6a-86c6-4e6d-82b0-4f29d1b8aaa0.pdf |
| 2024 | H7825 (S2874) | 2024-06-26 | https://files.constantcontact.com/95de6620601/46a8a663-d4ef-4766-8c42-69fbbc642137.pdf |
| 2025 | S830 (H5768) | 2025-07-02 | https://files.constantcontact.com/95de6620601/b3c7ddbc-344a-4a2c-a9c7-e3de84680012.pdf (S0830; H5768's: .../eec9b0c0-a680-444c-8e95-437954cc8914.pdf), from the release of 2025-07-02 (Spanish copy: governor.ri.gov/node/9781) |
| 2025 | S833 (H5769) | 2025-07-02 | https://files.constantcontact.com/95de6620601/27818c7c-dca2-49d7-b577-0e48af8b8a7b.pdf (S0833; H5769's: .../69a562ec-c214-48b9-a227-18510e1181d8.pdf) |
| 2026 | H7183 (S2260) | 2026-06-24 | governor.ri.gov/press-releases, the release of 2026-06-24. The General Assembly overrode this veto (reported 2026-12-01); the journal of that day (www.rilegislature.gov/journals/, allowed) should print the message once posted, so it may come by program |

## Delaware (5): states/de/vetoes_by_hand.json, sessions "2023" and "2025"

The letters are Google Drive files (Drive's robots.txt bars programs) linked from news.delaware.gov, or weren't found
(states/de/NOTES.md).

| Session | Bill | Vetoed | Where to read it |
|---|---|---|---|
| 2023 | HB140 | 2024-09-20 | news.delaware.gov/2024/09/20/ (Gov. Carney; End of Life Options) |
| 2025 | HB329 | 2026-09-30 | news.delaware.gov/2026/09/30/ |
| 2025 | HB393 | 2026-09-30 | same |
| 2025 | SB231 | 2026-09-30 | same |
| 2025 | SB279 | 2026-09-30 | same |

## Florida, House bills (27): states/fl/vetoes_by_hand.json, sessions "2023" to "2026"

The House Journal is robots-barred (flhouse.gov loaddoc.aspx); flgov.com, dos.fl.gov and floridamemory.com answer
programs with a bot challenge; laws.flrules.org has chapter laws only; flsenate.gov's House bill pages link no letter
(checked 2026-12-07). Each letter is on flgov.com (names vary, e.g. /wp-content/uploads/2024/06/Veto-Letter_HB-821.pdf;
search flgov.com for "veto letter HB 11") and in the House Journal of the next regular session's first day. The bill's
page on flsenate.gov, www.flsenate.gov/Session/Bill/<year>/<number>, gives the dates.

| Session | Bills (vetoed) |
|---|---|
| 2023 | HB385, HB605, HB1267 (message received in Special Session 2023C, 2023-10-26) |
| 2024 | HB1, HB133, HB165, HB317, HB473, HB821, HB1241, HB1377 |
| 2025 | HB11, HB181, HB295, HB827, HB1095, HB1133, HB1427, HB1445, HB5015, HB6017 |
| 2026 | HB145, HB325, HB461, HB893, HB1245, HB4075 |

## Virginia (42): states/va/vetoes_by_hand.json, sessions "2025" and "2026"

The vetoes after the reconvened session of 2025 (Gov. Youngkin, 2025-05-02): his releases are gone from
governor.virginia.gov, the DLS publication was written before them, and the new LIS's documents are found only through
its API (personal-use key). Each bill's LIS page, lis.virginia.gov/bill-details/20251/HB1601, links the governor's veto
explanation.

| Session | Bills |
|---|---|
| 2025 (2025-05-02) | HB1601, HB1630, HB1649, HB1675, HB1678, HB1699, HB1716, HB1721, HB1796, HB1824, HB1883, HB1989, HB2087, HB2134, HB2157, HB2158, HB2161, HB2350, HB2351, HB2371, HB2520, HB2537, HB2779, SB740, SB780, SB881, SB940, SB949, SB963, SB1040, SB1048, SB1105, SB1259, SB1386, SB1393, SB1394, SB1449, SB1462 |
| 2025 (2025-03-24) | HB1736, SB1348 (not in the DLS publication) |
| 2026 (2026-05-14) | HB1263, SB378 (in none of Gov. Spanberger's releases): lis.virginia.gov/bill-details/20261/HB1263 |

## Colorado (1): states/co/vetoes_by_hand.json, session "2025"

| Bill | Vetoed | Where to read it |
|---|---|---|
| SB5 (SB25-005) | 2025-05-16 | the governor's veto letters on governor.colorado.gov (it doesn't answer programs from here); no journal prints it |

## Optional

- Michigan, SB 747 of 2024 (items vetoed in a law): the Public and Local Acts copy marks the items but gives no reasons;
  the governor's letter would be kind "line-item" (states/mi has no by-hand hook yet).
