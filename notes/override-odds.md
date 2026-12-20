# Override odds: does asking your legislators about the governor's decision do anything? (2026-12-02)

The owner's question: how much do rows like "Ask your legislators to urge the President/governor to veto it (sign it)"
achieve? Our view, which she agreed with: little, except when the legislator is in the executive's party (the executive
listens to their own party, and under divided government their votes are what sustain a veto). This note measures the
part of that the site's records can measure: when is a veto overridden? It decides where the page could ask legislators
to "vote to override" or "vote to sustain the veto" instead.

## Headline

- **3,399 vetoes** in the site's records of 2023-26 (every state, DC and Congress; the light history has no votes, so
  it's left out). 2,686 have a recorded passage vote in each house.
- **The divided-government case is real, and large.** Of vetoes the legislature could still vote on whose final passage
  votes already cleared the override line in both houses: with the other party holding the legislature, **143 of 196
  (73%) were overridden**; with the executive's own party holding it, **88 of 755 (12%)**.
  - The opposite-party number is Kentucky (86 of 87), Kansas (31 of 33), North Carolina (23 of 25) and Vermont (3 of 3).
    Nevada (0 of 36; its vetoes after the session wait for the next one, 2027, and none of 2023's were overridden in 2025),
    Virginia (0 of 9: Youngkin's vetoes of bipartisan bills stood at the reconvened sessions) and Arizona (0 of 2) are the
    exceptions: a cleared line is necessary, not sufficient. Members who voted yes often vote to sustain their party's
    governor.
  - The same-party 12% is almost all Oklahoma (52 of 147: its Republican legislature overrides Governor Stitt), Montana
    (6 of 7), South Carolina (8 of 11), Wyoming (6 of 10), Missouri (5 of 5), Delaware (3 of 3), Massachusetts (3 of 3),
    Ohio (2 of 4). California (0 of 258), New York (0 of 116), New Jersey (0 of 84), Georgia (0 of 21), Florida (1 of 23),
    Hawaii (1 of 19), Louisiana (0 of 12) never or almost never override their own party's governor.
- **Below the line, overrides are rare but not zero:** 16 of 673 vetoes short by more than 3 votes in a house were
  overridden, 17 of 205 short by 1-3, and 32 of 181 whose yeas fell short but whose noes were too few to block (a
  members-based line, where absences at passage count against the bill: Kansas 12 of 24, Oklahoma 18 of 34). North
  Carolina's 15 of 16 "short by 1-3" are bills a few Democrats then voted to override, or Democrats absent at the
  override. So the line is a good guide, not a rule; the page should treat "within 3 votes" (and, for a members-based
  rule, "noes too few to block") as possible.
- **Many vetoes come when the legislature can't vote any more:** 642 of the 1,627 vetoes that cleared the line came after
  the legislature's last floor vote of the session (California 272, Texas 85, New Jersey 40 pocket vetoes, New Mexico 35,
  Louisiana 29, West Virginia 26, Montana 25, Georgia 21). In Texas, Kentucky and West Virginia a veto after the session
  stands; elsewhere a veto session or the next session may take them up (Florida, Indiana, Maryland, Nevada).
- **Congress:** 15 vetoes (Biden's 13, Trump's 2 in December 2025), none overridden; no passage vote came near two-thirds
  in both houses. H.R. 2347 (on the President's desk now) passed the Senate 62-33 (2 short of two-thirds of those voting)
  and the House 249-176 (35 short): an override is out of reach.

So: "urge the governor" stays for legislators in the executive's party; for the others, an override ask is worth showing
where the bill cleared the line (or nearly) **and** the state's legislature actually overrides that kind of veto. On the
numbers that's Kansas, Kentucky, North Carolina and Vermont under divided government, and Oklahoma, Montana, South Carolina,
Wyoming, Missouri, Delaware (for the governor's own party too). It isn't worth showing in California, New York, New Jersey,
Georgia, Florida, Hawaii, Louisiana, Nevada, Virginia, or Congress.

## Method

`override_rates.py` (`rows()`: one dict per vetoed bill; `rates()`: the page's numbers), used by build_data.py for each
state's stats part (insights.override) and by `tools/override_odds.py` for every state at once (one JSON line per vetoed
bill; `--report` writes the table below, `--js` every state's rates()).

- **Vetoes:** records at stage 6, and laws (stage 5) with a veto date and a history line of the override ("overridden",
  "notwithstanding the objections", "over the veto"; not "failed to override", "veto sustained"). A law with a veto date
  and no override line is an item or partial veto and is left out. Constitutional amendments and bills sent to the voters
  are left out. The veto's day is keyDates' vetoed date, else the first history line naming the veto (Maryland's records
  carry none), else the last action.
- **Passage votes:** in each house, the last floor vote that carried on or before the veto day, leaving out any whose
  description names a veto or override (Alaska: both houses' together, as its override is a joint session).
- **The line** (`RULE`; seats from states/legislatures.json): members-based rules need yeas of at least the share of the
  house's seats; "of those voting" rules need yeas of at least the share of that passage vote's yeas plus noes (the best
  stand-in for who would be present at the override). Read from each profile.js `override` tip and states/legislatures.json;
  North Carolina's checked against the constitution itself (Art. II, sec. 22: "three-fifths of the members of that house
  present and voting"). Others are from the profiles' tips and the constitutions as commonly cited; the members-vs-present
  base was re-checked: Mississippi present and voting (House Rule 103(3), 2026-12-19), Minnesota all members, Oregon present.
- **Could the legislature still vote?** A floor vote (any bill) on or after the veto day in the same session's records, or
  the next session's for Florida, Indiana, Maryland and Nevada; Texas, Kentucky and West Virginia only before their regular
  session's last floor day (a later special session can't take up a veto). An overridden bill always counts as yes.
- **Party:** the executive's party and each chamber's majority from states/party_history.json (NCSL's tables, as of about
  March 1 each year) for 2023-25, balance.current() for 2026. "Same": the executive's party holds every chamber; "opposite":
  the other major party holds every chamber; "split": one each (no split-legislature veto in the records cleared the line).
  Nebraska is nonpartisan; Alaska's bipartisan coalitions are counted apart.

### Limits

- Records without member counts: Arkansas, Connecticut, Mississippi and Maryland have no floor tallies on their vetoed bills
  in this copy (Maryland's records also lack the December 2025 overrides of 19 vetoes); New York's Assembly votes are
  missing for most vetoes (141 of 381 complete), Wisconsin's for half, New Hampshire's and Vermont's for most (voice votes).
- The local data is the owner's computer's copy (December 2, 2026), not GitHub's; a few states may be a day or two behind.
- Passage-vote yeas stand in for override votes. Members change their vote on an override (party loyalty), which is the
  point of the same-party/opposite split, and absences differ.

## The rule each legislature uses, and the numbers

Columns: vetoes; with a passage vote in each house; cleared the line in both houses; of those overridden; of those the
legislature could still vote on; overridden of those; the same split by the executive's party; then vetoes short of the
line: yeas short but noes too few to block, short by 1-3 votes, short by more (each "vetoes / overridden").

| State | Rule | Vetoes | With both votes | Cleared the line | Overridden (cleared) | Cleared, legislature could still vote | Overridden of those | Same party: cleared / overridden | Opposite: cleared / overridden | Split: cleared / overridden | Short on yeas, noes too few to block / overridden | Short by 1-3 / overridden | Short by more / overridden |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AK | 2/3 of both houses together | 45 | 45 | 34 | 5 (15%) | 25 | 5 (20%) | – | – | – | 2 / 0 | 6 / 0 | 3 / 0 |
| AL | majority of members | 2 | 2 | 1 | 0 (0%) | 0 | 0 (–) | – | – | – | 1 / 0 | – | – |
| AR | majority of members | 6 | 0 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | – |
| AZ | 2/3 of members | 266 | 266 | 3 | 0 (0%) | 2 | 0 (0%) | – | 2 / 0 | – | 6 / 0 | 8 / 0 | 249 / 0 |
| CA | 2/3 of members | 588 | 587 | 530 | 0 (0%) | 258 | 0 (0%) | 258 / 0 | – | – | 52 / 0 | 1 / 0 | 4 / 0 |
| CO | 2/3 of members | 29 | 29 | 10 | 0 (0%) | 2 | 0 (0%) | 2 / 0 | – | – | 1 / 0 | 11 / 0 | 7 / 0 |
| CT | 2/3 of members | 10 | 0 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | – |
| DE | 3/5 of members | 8 | 8 | 7 | 3 (43%) | 3 | 3 (100%) | 3 / 3 | – | – | – | – | 1 / 0 |
| FL | 2/3 of those voting | 34 | 34 | 31 | 1 (3%) | 23 | 1 (4%) | 23 / 1 | – | – | – | 1 / 0 | 2 / 0 |
| GA | 2/3 of members | 45 | 44 | 42 | 0 (0%) | 21 | 0 (0%) | 21 / 0 | – | – | – | – | 2 / 0 |
| HI | 2/3 of members | 28 | 28 | 27 | 1 (4%) | 19 | 1 (5%) | 19 / 1 | – | – | – | – | 1 / 0 |
| IA | 2/3 of members | 9 | 9 | 4 | 0 (0%) | 3 | 0 (0%) | 3 / 0 | – | – | 2 / 0 | – | 3 / 0 |
| ID | 2/3 of those voting | 7 | 7 | 1 | 0 (0%) | 0 | 0 (–) | – | – | – | – | 3 / 0 | 3 / 0 |
| IL | 3/5 of members | 8 | 8 | 5 | 0 (0%) | 5 | 0 (0%) | 5 / 0 | – | – | 3 / 0 | – | – |
| IN | majority of members | 1 | 1 | 1 | 0 (0%) | 1 | 0 (0%) | 1 / 0 | – | – | – | – | – |
| KS | 2/3 of members | 92 | 92 | 36 | 31 (86%) | 33 | 31 (94%) | – | 33 / 31 | – | 24 / 12 | 2 / 1 | 30 / 6 |
| KY | majority of members | 89 | 89 | 89 | 86 (97%) | 87 | 86 (99%) | – | 87 / 86 | – | – | – | – |
| LA | 2/3 of members | 48 | 48 | 41 | 0 (0%) | 12 | 0 (0%) | 12 / 0 | – | – | 5 / 0 | 1 / 0 | 1 / 0 |
| MA | 2/3 of those voting | 3 | 3 | 3 | 3 (100%) | 3 | 3 (100%) | 3 / 3 | – | – | – | – | – |
| MD | 3/5 of members | 28 | 0 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | – |
| ME | 2/3 of those voting | 55 | 30 | 1 | 0 (0%) | 1 | 0 (0%) | 1 / 0 | – | – | – | 1 / 0 | 28 / 0 |
| MI | 2/3 of members | 23 | 23 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | 1 / 0 | 22 / 0 |
| MN | 2/3 of members | 1 | 1 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | 1 / 0 |
| MO | 2/3 of members | 6 | 6 | 5 | 5 (100%) | 5 | 5 (100%) | 5 / 5 | – | – | 1 / 1 | – | – |
| MS | 2/3 of those voting | 21 | 0 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | – |
| MT | 2/3 of those voting | 70 | 70 | 32 | 6 (19%) | 7 | 6 (86%) | 7 / 6 | – | – | – | 12 / 0 | 26 / 0 |
| NC | 3/5 of those voting | 47 | 47 | 25 | 23 (92%) | 25 | 23 (92%) | – | 25 / 23 | – | – | 16 / 15 | 6 / 3 |
| ND | 2/3 of members | 11 | 11 | 2 | 1 (50%) | 2 | 1 (50%) | 2 / 1 | – | – | – | 1 / 0 | 8 / 1 |
| NE | 3/5 of members | 11 | 11 | 9 | 2 (22%) | 9 | 2 (22%) | – | – | – | 1 / 0 | 1 / 0 | – |
| NH | 2/3 of those voting | 68 | 9 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | 9 / 0 |
| NJ | 2/3 of members | 182 | 152 | 124 | 0 (0%) | 84 | 0 (0%) | 84 / 0 | – | – | 13 / 0 | 3 / 0 | 12 / 0 |
| NM | 2/3 of those voting | 41 | 41 | 37 | 0 (0%) | 2 | 0 (0%) | 2 / 0 | – | – | – | 2 / 0 | 2 / 0 |
| NV | 2/3 of members | 162 | 162 | 51 | 0 (0%) | 36 | 0 (0%) | – | 36 / 0 | – | 13 / 0 | 93 / 0 | 5 / 0 |
| NY | 2/3 of members | 381 | 141 | 116 | 0 (0%) | 116 | 0 (0%) | 116 / 0 | – | – | 18 / 0 | – | 7 / 0 |
| OH | 3/5 of members | 6 | 6 | 4 | 2 (50%) | 4 | 2 (50%) | 4 / 2 | – | – | 2 / 1 | – | – |
| OK | 2/3 of members | 202 | 199 | 152 | 52 (34%) | 147 | 52 (35%) | 147 / 52 | – | – | 34 / 18 | – | 13 / 4 |
| OR | 2/3 of those voting | 10 | 10 | 8 | 0 (0%) | 4 | 0 (0%) | 4 / 0 | – | – | – | – | 2 / 0 |
| RI | 3/5 of those voting | 8 | 8 | 7 | 0 (0%) | 0 | 0 (–) | – | – | – | – | 1 / 0 | – |
| SC | 2/3 of those voting | 16 | 11 | 11 | 8 (73%) | 11 | 8 (73%) | 11 / 8 | – | – | – | – | – |
| SD | 2/3 of members | 4 | 4 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | 4 / 0 |
| TN | majority of members | 2 | 2 | 2 | 0 (0%) | 1 | 0 (0%) | 1 / 0 | – | – | – | – | – |
| TX | 2/3 of those voting | 102 | 94 | 89 | 0 (0%) | 4 | 0 (0%) | 4 / 0 | – | – | – | 1 / 0 | 4 / 0 |
| UT | 2/3 of members | 15 | 15 | 11 | 0 (0%) | 0 | 0 (–) | – | – | – | 1 / 0 | – | 3 / 0 |
| VA | 2/3 of those voting | 345 | 183 | 27 | 0 (0%) | 14 | 0 (0%) | 5 / 0 | 9 / 0 | – | – | 9 / 0 | 147 / 0 |
| VT | 2/3 of those voting | 30 | 10 | 3 | 3 (100%) | 3 | 3 (100%) | – | 3 / 3 | – | – | 3 / 1 | 4 / 2 |
| WA | 2/3 of those voting | 3 | 3 | 2 | 0 (0%) | 2 | 0 (0%) | 2 / 0 | – | – | – | – | 1 / 0 |
| WI | 2/3 of those voting | 168 | 78 | 1 | 0 (0%) | 1 | 0 (0%) | – | 1 / 0 | – | – | 27 / 0 | 50 / 0 |
| WV | majority of members | 26 | 26 | 26 | 0 (0%) | 0 | 0 (–) | – | – | – | – | – | – |
| WY | 2/3 of members | 22 | 21 | 17 | 6 (35%) | 10 | 6 (60%) | 10 / 6 | – | – | 2 / 0 | 1 / 0 | 1 / 0 |
| US | 2/3 of those voting | 15 | 12 | 0 | 0 (–) | 0 | 0 (–) | – | – | – | – | – | 12 / 0 |
| **All** | | 3399 | 2686 | 1627 | 238 (15%) | 985 | 238 (24%) | 755 / 88 | 196 / 143 | – | 181 / 32 | 205 / 17 | 673 / 16 |

Overall, of vetoes the legislature could still vote on whose passage cleared the line: same party 12% overridden (88 of 755), opposite party 73% (143 of 196), split legislature – (0 of 0). Short on yeas but with too few noes to block: 32 of 181 overridden. Short by 1-3 votes in a house: 17 of 205 overridden; short by more: 16 of 673. Vetoes without a recorded passage vote in each house: 713 (21 overridden).

## Thank-yous

The owner asked whether thank-yous for votes are worth offering. What's known, without overstating it: the Congressional
Management Foundation's surveys of congressional staff ("Communicating with Congress", 2011, and its later citizen-advocacy
reports) find that personal messages from constituents carry more weight than form messages, and that offices pay most
attention on issues where the member hasn't decided. Advocacy guides, CMF's among them, recommend thanking legislators
after a vote as part of a relationship with the office. We found no study measuring what a thank-you itself changes. So:
offer it, quietly, after the asks and only for people with no stronger ask (as on the site), and never as a step to
take.

## On the site (2026-12-02, the owner approved the mock; no longer behind ?asks=b)

At the executive's step (passed both houses, before the governor, President or Mayor acts), each of the visitor's
legislators gets one of:

- **In the executive's party** (an independent counted with the party the record says they caucus with: Congress's
  congress-legislators "caucus", Sanders and King with the Democrats; no state's records name one yet): "Ask them to urge
  the governor to sign it" / "to veto it", with "A Democrat, like the governor." Where the state overrides its own party's
  governor at least a fifth of the time (Oklahoma, Montana, South Carolina, Wyoming, Missouri, Delaware), ", and vote to
  override if the governor vetoes it" too.
- **Otherwise** (the other party; an independent with no known caucus; everyone in Nebraska's nonpartisan Legislature;
  everyone when the executive is an independent), only where an override is possible for this bill: "If the governor
  vetoes it, ask him [Rep. Hall] (not) to vote to override. An override takes two-thirds of each house; it passed the
  Senate 36–0 and the House 98–4." Within 3 votes: "It passed the House 78–40, two short of the 80 an override takes."
  Pronouns only where the profile's LEADERS give them; else the title and name. The rule's words come from the state's
  own rule (`overrideRule()`: "two-thirds of each house", "three-fifths of those voting in each house", "a majority of each
  house's members", Nebraska's "30 of the 49 senators", Alaska's both houses together). Possible: the last passage vote in
  every house cleared the line or came within 3 votes (or, under a members-based rule, had too few noes to block it), and
  the state's record (at least 5 such vetoes, else all its vetoes) isn't under 10% overridden.
- **Else** no row, and one grey line: "An override is out of reach: the House passed it 249–176, and overriding takes
  284." (prefixed with "Your legislators, ..., are Democrats and the President is a Republican." only when everyone in it
  has the same party and the executive is a Democrat or Republican).

Each row leads with the person's passage vote, or what the record says instead ("The House's roll call doesn't list how he
voted."); the override sentence is said once, on the first row that has it. A legislator asked about the override whose
passage vote was the visitor's side gets one message: "Thank you for voting for H96 (...) when the House passed it in
April. If the governor vetoes it, please vote to override." (an opponent: "... please vote to sustain the veto."); one who
voted the other way: "I know you voted for HB4679 ..., but if the governor vetoes it, please don't vote to override."
Thank-yous say how things turned out ("It passed the General Assembly anyway, and I was glad the governor vetoed it.").

The executive's office keeps its own row. Thank-yous: after the asks, a quieter list ("Thank ›"): the visitor's
legislators whose passage vote matched their side and who aren't asked anything else (one row, their votes in its grey
line), and on a decided bill the executive who signed or vetoed it as they wanted; a short drafted note ("Thank you for
voting against H171 (...)"). tracker.html: `execAsks()`, `overrideOdds()`, `overrideRule()`, `caucusParty()`,
`thankRows()`, taGroups() and taDraft().
