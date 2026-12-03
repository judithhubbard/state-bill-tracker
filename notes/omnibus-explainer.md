# Explaining how bills really pass, with omnibus bills (measured and mocked 2026-12-03)

The owner's to-do (2026-11-30, notes/todo.md "Explaining how bills really pass, with omnibus bills"): pictures and
explanations of how bills become law when many pass inside omnibus or budget bills. "Mock before building." Nothing here
is on the site: the mocks are in tracker.html behind `?omni=` (a, b, c or any mix), drawn from the page's own bills.

What is live already, so the options don't repeat it: the odds chart's third ending ("Became law in an omnibus bill",
2026-12-01), Statistics' "another 1 in 100 became law inside a larger bill", How's "Omnibus bills" tab (text and the last
two sessions' counts, MN, NE, US, NY, MO), a law's "Bills that became law inside it", a dead bill's "Became law as part
of SF2909", and, in season only (until the month the omnibus usually passes), the committee step's line "Of bills sent
here in 2023–24, 22% were approved on their own and another 6% became law inside the committee's omnibus bill"
(`omniComm()`, MN and NE).

## 1. Measurements

From the published data (statebilltracker.pages.dev, fetched 2026-12-03 with test/issues/get.py's `page_data()`), each
session's records: laws (stage 5), bills marked `partOf` (their contents became law inside a larger law), and the laws
`omnibus.py` marks. "Share" = bills inside a larger law / (laws + bills inside), that is, of all the bills whose contents
became law, how many got there inside another bill. Every count is a floor: only bills the state's own records name.

| State, session | Laws | Bills inside a larger law | Share | The biggest (bills inside) | When the laws passed |
|---|---|---|---|---|---|
| Minnesota 2023-24 | 125 (28 omnibus) | 108 | 46% | S.F. 2909 public safety 61, S.F. 4097 commerce 22, S.F. 3492 housing/judiciary 8, H.F. 5216 public safety 2024 7 | May 2023 70, May 2024 38 |
| Minnesota 2025-26 | 145 (33 omnibus; 15 in the 2025 special session) | 21 | 13% | H.F. 2432 public safety 15, S.F. 1959 6 | May 2025 |
| Nebraska 2023-24 | 250 | 423 | 63% | LB814 37, LB727 28, LB227 25, LB705 23 | Apr-Jun 2023, Mar-Apr 2024 |
| Nebraska 2025-26 | 364 | 284 | 44% | LB912 11, LB261 10, LB150 10 | May-Jun 2025, Apr 2026 |
| Missouri 2023 / 2024 / 2025 / 2026 | 57 / 44 / 64 / 96 | 60 / 31 / 97 / 28 | 51% / 41% / 60% / 23% | SB348 (2025) 41, SB139 (2023) 13 | signed June-July |
| West Virginia 2025 / 2026 | 243 / 294 | 76 / 31 | 24% / 10% | SB369 46 (agency rules) | Mar-Apr |
| DC 2023-24 / 2025-26 | 173 / 129 | 19 / 5 | 10% / 4% | B25-345 11 | |
| Virginia 2023-2026 | 580-849 a year | 13 / 58 / 37 / 58 | 2-8% | committee merges, 2-3 each | Mar-Apr |
| Kansas 2023-24 / 2025-26 | 209 / 286 | 8 / 12 | 4% | HB2010 3 | Apr-May |
| California 2023-24 / 2025-26 | 1,903 / 1,827 | 15 / 20 | 1% | AB126 2 (by text match) | Sept |
| Connecticut 2023 | 235 | 2 | 1% | | |

Read the shares as "how much the records say", not as a ranking of states: Nebraska's and Missouri's own histories name
every merged bill; Minnesota's come from House Research and Senate summaries that cite some bills, not all; California's
only from matching bill texts; West Virginia's and Connecticut's before 2025 say nothing. Only MN, NE and MO have enough
for a picture or a Statistics block. (The table's MN 2023-24 108 is the published figure; NOTES.md's 104 is folded.py's
own count before PART_OF and the light history's bills.)

**Per committee: of the bills that stopped there without a floor vote of their own** (any version waiting in it), how
many still became law inside a larger bill:

- Minnesota 2023-24: House Public Safety Finance and Policy 40 of 306 (13%, about 1 in 8); Senate Judiciary and Public
  Safety 61 of 564 (11%); Senate Commerce 17 of 168 (10%); House Judiciary Finance and Civil Law 16 of 157 (10%); House
  Commerce 14 of 200 (7%). 2025-26: House Public Safety 11 of 314 (4%), the Senate's 11 of 538 (2%).
- Nebraska 2023-24: Appropriations 58 of 145 (40%), General Affairs 11 of 27 (41%), Natural Resources 14 of 36 (39%),
  Banking 23 of 63 (37%), Revenue 46 of 133 (35%), Transportation 10 of 47 (21%), HHS 16 of 82 (20%), Judiciary 12 of 148
  (8%). 2025-26: Appropriations 23 of 63 (37%), Business and Labor 34%, Transportation 34%, Urban Affairs 33%, Government
  29%, Judiciary 18%.
- West Virginia 2025: Senate Judiciary 73 of 283 (26%; agency-rule bundles), House Government Organization 45 of 212 (21%).
- DC 2023-24: Judiciary and Public Safety 11 of 42 (26%). Virginia 2024: House Education 11 of 68 (16%).
- Missouri: spread thin (House Emerging Issues 23 of 934, 2%): its bills are added on the floor and in conference, as
  states/mo/NOTES.md says.

The live line counts differently: of bills *first sent* to the committee (firstComms), 6% of House Public Safety's 332
became law inside its omnibus; counting every bill waiting there when the session ended gives 40 of 306. The second is
the fairer answer to "my bill is stuck here: is it over?", because Minnesota bills are re-referred (to a finance
division, then Ways and Means) before they stop.

**When.** Minnesota 2023-24: of the 108 bills, 74 were introduced in January-March 2023 (38 in January, 26 in
February) and 31 in February-March 2024; most last moved in committee in March. S.F. 2909 itself was introduced March 15, approved by the committee April 13, passed the
Senate April 14 and the House April 26, the conference version May 15, signed May 19. Half of them became law within
about 100 days of being introduced. Nebraska: introduced in January, law in April-June (a median of 133 days in 2023-24,
97 in 2025-26). Missouri: prefiled December-February, signed June-July (median 191 days). So the season is the same
everywhere these records reach: committees put the bills together in the last month before their deadlines, and they
become law at the session's end.

## 2. The options

Each is drawn from the page's own bills on Minnesota's 2023-24 page; built for real, the numbers would come from the build
(`insights.omnibus`, which already has the laws, the counts and the days) so the current session's page can show the last
finished session. Screenshots (light mode; desktop 1100 px and a 375 px iframe):

**(a) How's "Omnibus bills": a picture** (`?omni=a#how`, `omniMockPic()`). "Many bills don't pass on their own: a
committee puts them inside one bigger bill. In 2023, 61 bills became law inside SF2909, the public safety bill." Small
bill cards (HF14, HF15 ... "and 53 more") flow into one big card "SF2909 · public safety bill · 61 bills inside", then
"both houses pass it", then the law, signed May 19; along the bottom, the months (Jan-Mar the bills are introduced, Apr 13
a committee puts it together, May 19 signed). On a phone, top to bottom. It sits above the tab's existing text.
- a_desktop.png, a_phone.png

**(b) Statistics, under the odds: how the session's laws passed** (`?omni=b#stats`, `omniMockStats()`). "How 2023–24's
laws passed. About half of the bills that became law in 2023–24 didn't pass on their own: 108 of 233 rode inside a larger
bill." One bar (125 on their own, the paler 108 inside), then "The bills that carried the most": SF2909 61, SF4097 22,
SF3492 8, HF5216 7, and "At least: counted where the Legislature's own summaries name the bill a part came from."
- b_desktop.png, b_phone.png (b_phone_crop.png: the block alone)

**(c) The bill panel, a committee where bills ride into larger ones** (`?omni=c#HF140`, `omniMockLine()`). Under the
road of a bill that stopped (HF 140, soft body armor grants, in House Public Safety): "In this committee, about 1 in 8
bills that never got a vote of their own still became law inside a larger bill (40 of 306 in 2023–24, most in SF2909 and
HF5216)." Shown all year, on a stopped bill as well as a waiting one; for a waiting bill in season it would replace
omniComm()'s line rather than add a second.
- c_desktop.png, c_phone.png

## 3. Recommendation

1. **(a) first.** It's the explainer the to-do asked for, in the form the owner wants for the public (a simple cartoon,
   one claim), and it shows the season without a separate calendar picture. Build: the biggest law of the last finished
   session with 20 or more bills inside (MN, NE, MO; maybe WV's SB369 without the "committee" wording, since its bills are
   agency rules), its days and the first eight bills' numbers from the build. Nebraska's would read "In 2024, 37 bills
   became law inside LB814"; Missouri's "Senate" in place of "a committee", since its bills are added on the floor and in
   conference (wording to check per state).
2. **(c) as a change to the live line, not a new one.** Count every bill waiting in the committee when the session ended
   (the 1 in 8), and keep it after the season as a plain fact on a stopped bill's panel. Only where a committee had 20 or
   more such bills and 5 or more taken in (MN's 5 committees, NE's 9). A shorter wording to consider: "About 1 in 8 bills
   that stop in this committee still become law inside a larger bill."
3. **(b) only for MN, NE and MO**, with a floor (30 or more bills inside and 10% or more of the session's laws' bills),
   because elsewhere the records name too few for "how laws passed" to be true; and the odds headline already gives the
   per-introduced-bill version. It's the most "data plot" of the three: worth it if the owner wants the comparison
   ("about half"), not needed for the explanation.

A budget-calendar picture for New York (January-April) is a different thing (its bills don't ride in named omnibus
bills in these records: 0 counted) and stays with notes/budget-and-bills.md's item 4.

## 4. Built (2026-12-03, the owner chose all three)

The `?omni=` mocks are gone; docs/features.md "Explaining bills that ride in a bigger bill" has the detail. Differences
from the mocks: the numbers come from the build (omnibus_comms()'s pics, stuck and sessions), so the current session's
page shows the last finished session; (a) and (b) only for MN, NE and MO (`STATE.omnibusPic`, each state's own wording:
Nebraska's committees amend bills into one already moving; Missouri's are added as the bigger bill moves, marked at its
last passage, "the second house passes it"); the bracket spans whole months (Jan-Mar); (b) shows the latest finished
session with 30 or more such bills (Minnesota's 2025-26 names only 21, so it shows 2023-24); (c), per the owner, never
stands alone: "Of bills sent to the House Public Safety Finance and Policy Committee in 2023–24, 22% got out with a
committee vote. Of the rest, about 1 in 8 still became law inside a larger bill (40 of 301, most in SF2909 and HF5216)."
on a stopped bill once the session is over; on a live bill the step's "22% of bills make it out of this committee." gets
the second sentence with the years. Its count is bills still waiting in the committee when the session ended (stage 0):
301, not the mock's 306, which also counted bills approved but never voted on.

**Reworded the same day (the owner found the Statistics block confusing: "233 bills became law" mixed the 125 laws with
the 108 folded bills, the pale part of the bar, the four bars, the "At least" fragment).** Statistics now says only, in
her words: "108 bills became law without passing on their own. Lawmakers folded them into 9 bigger bills. The biggest,
the public safety bill, held 61 of them.", with "108" a TERM: "Counted only where the Legislature's records name the
bill, so it may be more." The same caveat is a TERM (never an ⓘ) on the How caption's count and the tab's counts
paragraph. The How caption is one idea a sentence ("Many bills don't pass on their own. A committee puts them inside one
bigger bill. In 2023, 61 bills became law inside SF2909, the public safety bill."). The committee line: "In 2023–24, the
House Public Safety Finance and Policy Committee approved 22% of the bills sent to it. About 1 in 8 of the bills it left
waiting still became law inside a larger bill, most of them in SF2909 or HF5216.", with "40 of the 301 bills still
waiting there when the session ended" in the TERM on "About 1 in 8" in place of the parentheses.

Examples now: MN S.F. 2909 (2023, 61 bills, introduced Jan-Mar, committee Apr 13, signed May 19); NE LB814, the state
budget (2023, 37, Jan, committee May 2, signed May 24); MO SB348, state designations (2025, 41, Dec-Feb, second house
May 9, signed Jun 26). Committee lines: MN 5 committees in 2023-24 (Ways and Means and Senate Finance also have enough
inside, but too few bills are sent there first); NE 12 (Appropriations 58 of 145, "about 4 in 10"); MO the Senate Judiciary of 2024 (6 of 94,
about 1 in 16).
