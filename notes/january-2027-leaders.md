# Leaders and governors changing, December 2026 to February 2027

Checked 2026-11-22; pending rows checked again 2026-11-30 (below: nothing new decided except Alabama's Senate caucus
renominating Gudger, the same person). **Checked again 2026-12-02:** US Senate Democrats re-elected Schumer (Dec 1,
38-12) and NC Senate Republicans chose Todd Johnson (Dec 2): both entered; NH elected Simpson and Perkins Kwoka (Dec 2)
and Maine re-elected Fecteau and Daughtry (Dec 2), as entered (NH's `POSITIONS` on members' cards updated: Osborne
"Republican Leader"; the new majority leaders and Senate Republican leader not reported yet); all 36 governors' races checked against GOVERNORS and
legislatures.json (21 new governors entered with their days, 15 re-elected, no change). Still undecided: VT Speaker
(Dec 5), KS Speaker (Dec 7), ID caucuses, NE (Jan 6), TX (Jan 12), IL (January caucus, Jan 13); the dates to look are
in notes/sessions-2027.md's "January 2027 checks". Where the site stands: each state's leaders are `LEADERS` in states/<st>/profile.py; the next ones
are `LEADERS_NEXT` (`{house: (name, title, pronoun, "YYYY-MM-DD")}`), which `governors.apply_leaders()` puts in place
from their day at build time. Governors are `GOVERNORS` in profile.py (the governor-elect listed with the day they take
office) and `governor` / `governorNext` in states/legislatures.json (the page's governor-elect line reads
`governorNext` until that day). New on 2026-11-22: a legislatures.json entry's `next`, `[{"from": day, field: value}]`,
swaps a note or coalition on its day (`governors.facts_on()`, read by `balance.table()`). The date is part of each
state's build hash, so every change below shows up in the first build on or after its day; nobody needs to deploy.

Pronouns: from an official biography where it gives them; otherwise "them".

Status:
- **confirmed**: the vote has happened, or the person was elected in November (governors; certification may still be due).
- **nominee**: picked by the majority caucus; the chamber's vote is still to come on the date shown. The site switches
  on that date.
- **pending**: nobody chosen yet. The site keeps the current leader. Add a `LEADERS_NEXT` entry once someone is chosen.

Main sources: NCSL, "Who Leads? State Legislative Leadership Changes in 2027"
(https://www.ncsl.org/elections-and-campaigns/who-leads-state-legislative-leadership-changes-in-2027, updated
2026-11-19); State Capital Lobbyist, "State Legislative Leadership 2027"
(https://statecapitallobbyist.com/elections/state-legislative-leaders-2027/, as of 2026-11-18). Both are secondary
sources; the news items below confirm the newer entries. Most governors' start dates come from each state's
constitution (commit 1e2c3c9; notes/governor-contacts-2026-11-17.md).

## By date

| Date | Change |
|---|---|
| 2026-11-17 | IN: Garten (Senate), Smaltz (House); already showing |
| 2026-12-01 | ND House: Pyle (added 2026-11-22) |
| 2026-12-02 | NH: Perkins Kwoka (Senate), Simpson (House): elected that day |
| 2026-12-07 | AK governor: Kreiss-Tomkins; HI: Green's second term (no change) |
| 2027-01-01 | MI governor: Benson; NM governor: Haaland (NM's note drops Lujan Grisham) |
| 2027-01-03 | US House: Jeffries; US Senate: Schumer (Majority Leader); legislatures.json "us" note becomes "Democrats hold both houses" |
| 2027-01-04 | Governors: CA Becerra, MN Klobuchar, NV Ford, WI Crowley, WY Barlow. OH Senate: Reineke. WI: Hesselbein, Neubauer. MT House: Zolnikov |
| 2027-01-05 | Governors: FL Donalds, RI Foulkes. PA Senate: Costa |
| 2027-01-06 | ME governor: Pingree. CT Senate: Duff. MO: Bean, Riley. VT Senate: Perchlik |
| 2027-01-11 | Governors: GA Bottoms, KS Holscher, OH Acton, OK Mazzei. AZ: Sundareshan, De Los Santos. AR Senate: Bryant. GA: McLaurin, Hugley. CO House: Bacon. OR House: Bowman (added 2026-11-22) |
| 2027-01-12 | CO governor: Weiser; IA governor: Sand (as reported). DE Senate: Townsend. MN House: Stephenson (MN's coalition ends). SD: Reed, Stevens. TN Senate: Johnson. WY: Nethercott, Larsen |
| 2027-01-13 | SC governor: Wilson. MI: Camilleri, Puri. NC House: Reives; NC Senate: Todd Johnson |
| 2027-01-16 | TN governor: Blackburn |
| 2027-01-18 | AL governor: Tuberville |
| 2027-01-19 | TX governor: Hinojosa; TX Lt. Governor: Goodwin. AK: Giessel, Schrage (AK note names them). UT Senate: Vickers |
| 2027-02-01 | NV: Flores (Senate), Marzola (Assembly) |

## Still to enter: decided later

| Where | Role | Now on the site | What's known | Check on |
|---|---|---|---|---|
| IL | Speaker | Emanuel "Chris" Welch | Welch isn't seeking another term (Nov 5). Seven Democrats have put their names in (Buckner, Davis, Delgado, Evans, Gordon-Booth, Hoffman, Williams); the caucus picks a nominee in January, 60 votes needed ([WiseVoter, 2026-11-25](https://wisevoter.com/world/us/il/2026/11/25/seven-democrats-seek-illinois-house-speaker)); the vote is Jan 13 ([WTTW](https://news.wttw.com/2026/11/05/welch-step-aside-illinois-house-speaker-after-26-illinois-democrats-called-new-top)) | When House Democrats pick a nominee, else Jan 13: add the winner from 2027-01-13 |
| TX | Speaker | Dustin Burrows | Democrats won the House. Senfronia Thompson says she has 90 pledges (76 needed); Eddie Morales Jr. is also running ([Texas Scorecard](https://texasscorecard.com/state/senfronia-thompson-launches-speaker-bid-as-democrats-seize-texas-house/); [CBS Austin](https://cbsaustin.com/news/local/texas-democrats-vie-for-house-speaker-as-thompson-morales-launch-bids); [TPR](https://www.tpr.org/government-politics/2026-11-07/senfronia-thompson-says-she-has-the-votes-to-become-the-first-woman-and-first-black-texas-house-speaker)). No caucus vote; the House elects on Jan 12 | Jan 12: add the winner from 2027-01-12 (pledges aren't a vote) |
| KS | Speaker | Daniel Hawkins | Hawkins was elected insurance commissioner. House Republicans elect leaders Dec 7 ([Lawrence Times](https://lawrencekstimes.com/2026/11/17/kns-gop-majority-less-power/)); no candidates reported by 2026-11-30. The session opens Jan 11 | Dec 7: add the caucus's nominee from 2027-01-11 |
| VT | Speaker | Jill Krowinski | Krowinski didn't run again. Lori Houghton has the votes lined up ([Vermont Public](https://www.vermontpublic.org/local-news/2026-08-24/votes-lined-up-next-house-speaker)). The caucus votes Dec 5 ([VTDigger](https://vtdigger.org/2026/11/16/vermont-senate-democrats-nominate-andrew-perchlik-to-be-chambers-next-leader/)) | Dec 5: add Houghton from 2027-01-06 |
| NE | Speaker | John Arch | Arch is term-limited. Teresa Ibach and Kathleen Kauth have said they're running; more may enter ([WOWT](https://www.wowt.com/2026/11/16/ibach-kauth-detail-runs-2027-28-speaker-nebraska-legislature/)). The senators elect a Speaker on Jan 6 (no caucuses: the Legislature is nonpartisan) | Jan 6: add the winner from 2027-01-06 |
| ID | Speaker, President Pro Tem | Moyle, Anthon | Caucuses meet at the organizational session in early December; nothing reported by 2026-11-30; no change expected | Early December: add a `LEADERS_NEXT` entry only if someone else is chosen |
| AL | President Pro Tem | Garlan Gudger | Senate Republicans renominated Gudger on Nov 6 ([Alabama Reflector](https://www.alreporter.com/2026/11/06/gudger-nominated-for-full-term-as-pro-tem-by-senate-republican-caucus)); House Republicans renominated Ledbetter (Nov 5, [Alabama Reflector](https://www.alreporter.com/2026/11/05/alabama-house-gop-reelects-legislative-leadership)). Both are the people the site names, so nothing to enter. The organizational session is Jan 12 | Jan 12: correct only if the floor vote goes otherwise |

## By state

Roles are the ones the site tracks (`LEADERS`). "Same" means the same person continues, per the sources above.

| State | Role | Outgoing | Incoming | Effective | Source | Status |
|---|---|---|---|---|---|---|
| AK | Governor | Mike Dunleavy | Jonathan Kreiss-Tomkins (D) | 2026-12-07 | [FairVote](https://fairvote.org/results-in-alaskas-2026-ranked-choice-voting-elections/): 51% of first choices, no RCV round; opponents conceded; the Division of Elections' calendar gives the swearing-in as Dec 7, 2026 ([elections.alaska.gov](https://www.elections.alaska.gov/?p=19939)) | confirmed |
| AK | President of the Senate | Gary Stevens | Cathy Giessel (coalition) | 2027-01-19 | NCSL; [Alaska Beacon via Yahoo](https://www.yahoo.com/news/politics/articles/bipartisan-coalitions-alaska-senate-house-230200622.html) | nominee (three Republicans said they'd leave the coalition) |
| AK | Speaker | Bryce Edgmon | Calvin Schrage (coalition) | 2027-01-19 | NCSL; [ADN](https://www.adn.com/politics/2026/11/18/coalition-aligned-candidates-flip-4-alaska-house-seats-shrinking-gop-minority/) | nominee |
| AL | Governor | Kay Ivey | Tommy Tuberville (R) | 2027-01-18 | election results | confirmed |
| AL | Pro Tem / Speaker | Gudger / Ledbetter | same | 2027-01-12 | Alabama Reflector (Nov 5 and Nov 6) | nominee (both renominated by caucus) |
| AR | President Pro Tem | Bart Hester | Joshua Bryant | 2027-01-11 | NCSL; State Capital Lobbyist (elected Nov 5) | confirmed by caucus |
| AR | Speaker | Brian S. Evans | same | | State Capital Lobbyist | confirmed |
| AZ | President of the Senate | Warren Petersen | Priya Sundareshan (D) | 2027-01-11 | NCSL | nominee |
| AZ | Speaker | Steve Montenegro | Oscar De Los Santos (D) | 2027-01-11 | NCSL | nominee |
| CA | Governor | Gavin Newsom | Xavier Becerra (D) | 2027-01-04 | election results | confirmed |
| CA | Pro Tem / Speaker | Limón / Rivas | same | | State Capital Lobbyist | expected |
| CO | Governor | Jared Polis | Phil Weiser (D) | 2027-01-12 | election results | confirmed |
| CO | Speaker | Julie McCluskie | Jennifer Bacon | 2027-01-11 (the session opens Jan 11: [Colorado Politics](https://www.coloradopolitics.com/2026/04/21/colorado-lawmakers-set-jan-11-start-date-for-2027-general-assembly/)) | NCSL | nominee |
| CO | President of the Senate | James Coleman | same | | State Capital Lobbyist | confirmed by caucus |
| CT | President Pro Tem | Martin Looney | Bob Duff | 2027-01-06 | NCSL | nominee |
| CT | Speaker | Matthew Ritter | same | | State Capital Lobbyist | expected |
| DE | President Pro Tem | David P. Sokola | Bryan Townsend | 2027-01-12 | [Newark Post](http://www.newarkpostonline.com/spotlight_delaware/newarks-bryan-townsend-selected-as-leader-of-delaware-senate/article_58d60228-1cab-4850-a3d1-56e52ddd86bf.html); [Delaware Public](https://www.delawarepublic.org/politics-government/2026-11-15/delaware-senate-majority-caucus-election-promotes-two-legislators-to-leadership) | nominee |
| DE | Speaker | Melissa Minor-Brown | same | | State Capital Lobbyist | nominee |
| FL | Governor | Ron DeSantis | Byron Donalds (R) | 2027-01-05 | election results | confirmed |
| FL | President / Speaker | Boyd / Garrison | already in office (organization session Nov 17) | | NCSL | confirmed |
| GA | Governor | Brian Kemp | Keisha Lance Bottoms (D) | 2027-01-11 | election results | confirmed |
| GA | Lt. Governor (presides) | Burt Jones | Josh McLaurin (D) | 2027-01-11 | NCSL | confirmed (elected) |
| GA | Speaker | Jon Burns | Carolyn Hugley (D) | 2027-01-11 | NCSL | nominee |
| HI | Governor | Josh Green | same (re-elected; second term from 2026-12-07) | | election results | confirmed |
| HI | President / Speaker | Kouchi / Nakamura | same | | State Capital Lobbyist | current |
| IA | Governor | Kim Reynolds | Rob Sand (D) | 2027-01-12 | [WGEM](https://www.wgem.com/2026/11/04/democrat-rob-sand-wins-iowa-governor/). The term begins the Tuesday after the second Monday in January (Iowa Constitution, Art. IV, sec. 15): Jan 12. Inaugural events are Jan 15-17 ([KCCI](https://www.kcci.com/article/lanon-baccam-rob-sand-inauguration-team/74416675)); the oath's day isn't announced | confirmed; see Later checks |
| IA | Majority Leader / Speaker | Klimesh / Grassley | same | | [Bleeding Heartland](https://www.bleedingheartland.com/2026/11/07/iowa-house-senate-republicans-stick-with-current-leaders/) | confirmed by caucus |
| ID | Pro Tem / Speaker | Anthon / Moyle | same expected | | State Capital Lobbyist | pending (December caucus) |
| IL | Senate President | Don Harmon | same | 2027-01-13 | State Capital Lobbyist | expected |
| IL | Speaker | Emanuel "Chris" Welch | ? | 2027-01-13 | WTTW | pending |
| IN | President Pro Tem / Speaker | Bray / Huston | Chris Garten / Ben Smaltz | 2026-11-17 | NCSL | confirmed (showing now) |
| KS | Governor | Laura Kelly | Cindy Holscher (D) | 2027-01-11 | election results | confirmed |
| KS | President of the Senate | Ty Masterson | same (Senate not up in 2026; he lost the governor's race) | | Lawrence Times | current |
| KS | Speaker | Daniel Hawkins | ? | 2027-01-11 | Lawrence Times | pending (caucus Dec 7) |
| KY | President / Speaker | Stivers / Osborne | same | | State Capital Lobbyist | expected |
| LA | President / Speaker | Henry / DeVillier | same (no 2026 election) | | | current |
| MA | President / Speaker | Spilka / Mariano | same | | State Capital Lobbyist | expected |
| MD | President / Speaker | Ferguson / Peña-Melnyk | same | | State Capital Lobbyist | expected |
| ME | Governor | Janet Mills | Hannah Pingree (D) | 2027-01-06 | [MultiState](https://www.multistate.us/elections/governor-race/maine-2026) | confirmed (not yet certified) |
| ME | President / Speaker | Daughtry / Fecteau | same | 2026-12-02 | [Press Herald, 2026-12-02](https://www.pressherald.com/2026/12/02/as-maine-swears-in-legislature-lawmakers-call-for-unity-and-mills-begins-goodbye/); [WABI](https://www.wabi.tv/2026/12/02/maines-133rd-legislature-sworn-new-session-convenes/) | confirmed (re-elected Dec 2) |
| MI | Governor | Gretchen Whitmer | Jocelyn Benson (D) | 2027-01-01 | election results | confirmed |
| MI | Majority Leader | Winnie Brinks | Darrin Camilleri (D) | 2027-01-13 | NCSL | confirmed by caucus |
| MI | Speaker | Matt Hall | Ranjeev Puri (D) | 2027-01-13 | NCSL | nominee |
| MN | Governor | Tim Walz | Amy Klobuchar (D) | 2027-01-04 | election results | confirmed |
| MN | Majority Leader | Erin Murphy | same | | [MN Medical Association](https://www.mnmed.org/news-and-publications/news/minnesota-legislature-elects-caucus-leaders-2027-2028-session) | confirmed by caucus |
| MN | Speaker | Lisa Demuth | Zack Stephenson (DFL) | 2027-01-12 | NCSL | nominee; the House's coalition flag ends that day (legislatures.json `next`) |
| MO | President Pro Tem | Cindy O'Laughlin | Jason Bean | 2027-01-06 | NCSL | nominee |
| MO | Speaker | Jonathan Patterson | Alex Riley | 2027-01-06 | NCSL | nominee |
| MS | Lt. Gov. / Speaker | Hosemann / White | same (no 2026 election) | | | current |
| MT | President of the Senate | Matt Regier | same | | State Capital Lobbyist | confirmed by caucus |
| MT | Speaker | Brandon Ler | Katie Zolnikov | 2027-01-04 | NCSL | nominee |
| NC | President Pro Tem | Phil Berger | Todd Johnson (Union County) | 2027-01-13 | [WUNC, 2026-12-02](https://www.wunc.org/politics/2026-12-02/senate-republicans-pick-sen-todd-johnson-as-chambers-new-leader); [Carolina Journal](https://www.carolinajournal.com/nc-senate-republicans-select-todd-johnson-as-next-pro-tem/) | nominee (caucus Dec 2; Berger leaves office Jan 1, and the site names him until Jan 13) |
| NC | Speaker | Destin Hall | Robert Reives (D) | 2027-01-13 | [NC Newsline](https://ncnewsline.com/2026/11/17/nc-house-dems-elect-reives-butler-to-2027-leadership-roles/) | nominee |
| ND | Majority Leader | David Hogue | same | | [ND Monitor via KFYR](https://www.kfyrtv.com/2026/11/12/state-rep-30-years-will-lead-north-dakota-house-republicans/) | confirmed by caucus |
| ND | Speaker | Robin Weisz | Brandy Pyle | 2026-12-01 (organizational session Dec 1-3) | [Prairie Public](https://news.prairiepublic.org/local-news/2026-11-13/casselton-republican-in-line-to-become-the-fourth-woman-to-be-speaker-of-the-north-dakota-house); dates: [Legislative Council deadlines](https://ndlegis.gov/sites/default/files/resource/70-2027/legislative-deadlines/2027-legislative-deadlines.pdf) | nominee (added 2026-11-22) |
| NE | Speaker | John Arch | ? | 2027-01-06 | State Capital Lobbyist | pending |
| NH | President of the Senate | Sharon Carson | Rebecca Perkins Kwoka (D) | 2026-12-02 | [NH Bulletin, 2026-12-02](https://newhampshirebulletin.com/2026/12/02/simpson-and-perkins-kwoka-take-command-of-state-house-cementing-democratic-flip/) | confirmed (elected unanimously Dec 2) |
| NH | Speaker | Sherman Packard | Alexis Simpson (D) | 2026-12-02 | [NH Bulletin, 2026-12-02](https://newhampshirebulletin.com/2026/12/02/simpson-and-perkins-kwoka-take-command-of-state-house-cementing-democratic-flip/) | confirmed (elected Dec 2, 269 of 383 votes) |
| NJ | President / Speaker | Scutari / Coughlin | same (no 2026 election) | | | current |
| NM | Governor | Michelle Lujan Grisham | Deb Haaland (D) | 2027-01-01 | election results | confirmed |
| NM | Pro Tem / Speaker | Stewart / Martínez | same (only the Majority Leader changes, Wirth to Linda Trujillo, a post the site doesn't track) | | NCSL | current |
| NV | Governor | Joe Lombardo | Aaron Ford (D) | 2027-01-04 | election results | confirmed |
| NV | Majority Leader | Nicole Cannizzaro | Edgar Flores | 2027-02-01 | NCSL | confirmed by caucus |
| NV | Speaker | Steve Yeager | Elaine Marzola | 2027-02-01 | NCSL | nominee |
| NY | Majority Leader / Speaker | Stewart-Cousins / Heastie | same | | State Capital Lobbyist | expected |
| OH | Governor | Mike DeWine | Amy Acton (D) | 2027-01-11 | election results | confirmed |
| OH | Senate President | Rob McColley | Bill Reineke | 2027-01-04 | NCSL | nominee |
| OH | Speaker | Matt Huffman | same | | State Capital Lobbyist | current |
| OK | Governor | Kevin Stitt | Mike Mazzei (R) | 2027-01-11 | election results (certified) | confirmed |
| OK | Pro Tem / Speaker | Paxton / Hilbert | same | | State Capital Lobbyist | nominee |
| OR | Senate President | Rob Wagner | same | 2027-01-11 | [Portland Tribune](https://portlandtribune.com/2026/11/14/oregon-senate-democrats-choose-leadership-team-nominate-wagner-to-continue-as-president/) | nominee |
| OR | Speaker | Julie Fahey | Ben Bowman (D) | 2027-01-11 | [Oregon Capital Chronicle](https://oregoncapitalchronicle.com/2026/11/20/oregon-democrats-tap-majority-leader-ben-bowman-as-next-house-speaker/); [OPB](https://www.opb.org/article/2026/11/20/oregon-house-speaker-ben-bowman-to-replace-julie-fahey/) | nominee (added 2026-11-22) |
| PA | President Pro Tem | Kim Ward | Jay Costa (D) | 2027-01-05 | NCSL | nominee |
| PA | Speaker | Joanna McClinton | same | 2027-01-05 | State Capital Lobbyist | nominee |
| RI | Governor | Dan McKee | Helena Foulkes (D) | 2027-01-05 | election results | confirmed |
| RI | President / Speaker | Lawson / Blazejewski | same | | State Capital Lobbyist | current |
| SC | Governor | Henry McMaster | Alan Wilson (R) | 2027-01-13 | election results (certified) | confirmed |
| SC | President / Speaker | Alexander / Smith | same | | State Capital Lobbyist | current |
| SD | President Pro Tem | Chris Karr | Tim Reed | 2027-01-12 | NCSL | nominee |
| SD | Speaker | Jon Hansen | Mike Stevens | 2027-01-12 | NCSL | nominee |
| TN | Governor | Bill Lee | Marsha Blackburn (R) | 2027-01-16 | election results | confirmed |
| TN | Lt. Gov. and Speaker of the Senate | Randy McNally | Jack Johnson | 2027-01-12 | NCSL | nominee |
| TN | Speaker | Cameron Sexton | same | | State Capital Lobbyist | current |
| TX | Governor | Greg Abbott | Gina Hinojosa (D) | 2027-01-19 | election results | confirmed |
| TX | Lieutenant Governor | Dan Patrick | Vikki Goodwin (D) | 2027-01-19 | NCSL | confirmed (elected) |
| TX | Speaker | Dustin Burrows | ? | 2027-01-12 | Texas Scorecard | pending |
| US | President | Donald Trump | same | | | current |
| US | Senate Majority Leader | John Thune | Chuck Schumer (D) | 2027-01-03 | [CNBC, 2026-12-01](https://www.cnbc.com/2026/12/01/senate-democrats-schumer-van-hollen.html); [PBS](https://www.pbs.org/newshour/politics/schumer-is-reelected-democratic-leader-defeating-an-insurgent-challenge-from-van-hollen) | confirmed by caucus (38-12 over Van Hollen, Dec 1) |
| US | Speaker | Mike Johnson | Hakeem Jeffries (D) | 2027-01-03 | [Roll Call](https://rollcall.com/2026/11/18/democrats-nominate-jeffries-to-be-house-speaker-a-historic-first); [Axios](https://www.axios.com/2026/11/18/jeffries-speaker-house-democrats-nominate-jan-3) | nominee (251-11 in caucus, Nov 18) |
| UT | President of the Senate | J. Stuart Adams | Evan Vickers | 2027-01-19 | NCSL | nominee |
| UT | Speaker | Mike Schultz | same | | State Capital Lobbyist | confirmed by caucus |
| VA | Majority Leader / Speaker | Surovell / Scott | same (no 2026 election) | | | current |
| VT | Governor | Phil Scott | same (re-elected) | | election results | confirmed |
| VT | President Pro Tem | Philip Baruth | Andrew Perchlik | 2027-01-06 | [VTDigger](https://vtdigger.org/2026/11/16/vermont-senate-democrats-nominate-andrew-perchlik-to-be-chambers-next-leader/) | nominee |
| VT | Speaker | Jill Krowinski | Lori Houghton (expected) | 2027-01-06 | Vermont Public | pending (caucus Dec 5) |
| WA | Majority Leader / Speaker | Pedersen / Jinkins | same | 2027-01-11 | [Washington State Standard](https://washingtonstatestandard.com/2026/11/16/democrats-re-elect-jinkins-as-house-speaker-in-wa-legislature/) | confirmed by caucus |
| WI | Governor | Tony Evers | David Crowley (D) | 2027-01-04 | election results | confirmed |
| WI | Majority Leader | Devin LeMahieu | Dianne Hesselbein (D) | 2027-01-04 | NCSL | nominee |
| WI | Speaker | Robin Vos | Greta Neubauer (D) | 2027-01-04 | NCSL | nominee |
| WV | President / Speaker | Smith / Hanshaw | same | | State Capital Lobbyist | current |
| WY | Governor | Mark Gordon | Eric Barlow (R) | 2027-01-04 | election results | confirmed |
| WY | President of the Senate | Bo Biteman | Tara Nethercott | 2027-01-12 | [Cowboy State Daily](https://cowboystatedaily.com/2026/11/14/tara-nethercott-elected-wyoming-senate-president-lloyd-larsen-house-speaker/) | nominee |
| WY | Speaker | Chip Neiman | Lloyd Larsen | 2027-01-12 | [WyoFile](https://wyofile.com/after-voters-sweep-away-freedom-caucus-traditional-republicans-set-to-lead-wyoming-legislature/) | nominee |

## Party control (balance.py)

- The balance line counts party seats from the member list of the session in office (`contacts_path()`: a 2027 list counts
  from January 1, or earlier in FL, NV, AL and ND). A chamber whose majority flipped therefore shows the new majority
  once the state's 2027 member list is downloaded, not on a fixed day. Until then it shows 2025–26.
- The front page's next-year view reads states/elected_2026.json (reported results, as of 2026-11-14). It agrees with
  the leaders above: Democrats win AZ, MI House, MN House, NC House, NH, PA Senate, TX House and WI; coalitions continue
  in AK; MN loses its tie.
- Changes in legislatures.json, by date (`next`): MN's House coalition flag and note on 2027-01-12; AK's note (naming
  Schrage and Giessel) on 2027-01-19; Congress's note on 2027-01-03; the notes that named an outgoing governor (AL, FL,
  IA, KS, NM, SC) lose that sentence on inauguration day. HI's note now says Green was re-elected.

## Later checks

- Congress, 2027-01-03: once the House elects its Speaker and the Senate Democrats' leader takes the post, add
  `120: {"S": ..., "H": ...}` to `OFFICERS` in states/us/profile.py (a record only; `LEADERS_NEXT` already switches the
  page), and update the comment above `LEADERS` there.
- Dec 5: Vermont House Democrats. Dec 7: Kansas House Republicans. December: Idaho caucuses. January: Illinois House
  Democrats, Texas House (Jan 12), Nebraska (Jan 6). (Done 2026-12-02: the US Senate Democrats, NC Senate Republicans.)
- Each nominee's date assumes the chamber elects them on its first day. If a floor vote goes another way (Jeffries and
  Schumer on Jan 3, the AK coalitions on Jan 19, Todd Johnson on Jan 13), correct `LEADERS_NEXT` that day.
- Governors' contact links that name the outgoing governor (checked 2026-11-30):
  - FL: states/fl/profile.js's `govReach` is now a getter that switches by itself on 2027-01-05 from
    `.../people/ron-desantis/contact` to https://www.flgov.com/ (the office's own site). By hand on 2027-01-05:
    states/fl/weighin.html's "Online:" line (the same old address); and once Governor Donalds' contact page exists,
    put it in both. (flgov.com's robots.txt now bars ClaudeBot: look in a browser, or ask the owner.)
  - ME: `.../governor/mills/contact` in states/me/profile.js `govReach` and states/me/weighin.html. maine.gov now
    answers 403 to automated requests, so no replacement address could be checked; nothing switches by itself. By hand
    on 2027-01-06: Governor Pingree's contact page (in 2019 the site moved from /governor/lepage/ to /governor/mills/).
  - AK: the link (gov.alaska.gov/contact/email-the-governor/) has no name in it, but its page was titled "Email the
    Dunleavy Administration": check it after 2026-12-07.
  - Every other changing state: no name in the link, phone or mail line (MI's and SC's mail lines already say "Office of
    the Governor"). Governors' sites often move with a new governor: check each changing state's link in its first week.
- Iowa's inauguration date (checked 2026-11-30): the constitution starts the term Jan 12, which the site uses; the
  announced inaugural events are Jan 15-17, and Iowa's past new governors took the oath at the ceremony (Branstad on
  Friday, January 14, 2011). If the oath is announced for Jan 15, change `("Sand", "2027-01-12")` in states/ia/profile.py,
  `governorNext` and the note's `next` day in states/legislatures.json to 2027-01-15.
- Certification: most governors-elect certify by mid-December. IA, ME, TN and TX certify when their Legislature canvasses
  in January.
