# Special sessions 2015-2022: what's missing and where it could come from (2026-12-10)

**Done since (2026-12-10, `states/light.py --specials`, states/LIGHT.md "Special sessions"; bills / laws, each session):**
NV 2015 4/4, 2016 2/2, 2020 8/5 and 11/8 (3 amendments), 2021 2/2. OR 2018 1/1, 2020 23/22, 11/10, 6/4, 2021 2/2, 4/4.
NM 2015 3/3, 2016 21/7, 2017 16/3, 2020 37/7, 5/1, 2021 10/4, 26/7, 2022 3/3. SD 2017 1/1, 2018 3/3, 2020 1/1, 2021 2/1 (the
attorney general's impeachment session had no bills). WV 2016 43/12, 2/1, 2017 42/7, 11/6, 1/1, 2018 17/8, 3/0, 2019 167/47,
6/3, 2021 9/7, 48/21, 80/40, 2022 12/6, 30/15, 5/1, 6/3. NC 2016 2/2, 1/1 (HB 2), 4/1, 23/2, 2/0, 2017-18 7/2, 5/2, 4/3.
CO 2017 2/0, 2020 34/10. MD 2021 7/3. WI 2017-18 11/11, 1/1 (Foxconn), 10/9, 6/0, 2020 8/0. NE 2021 15/7. WY 2020 10/3, 2021
41/1. MS 2016 1/1, 1/1, 2017 9/7, 2018 5/3, 2022 3/3. ID 2015 1/1, 2020 8/3, 2022 1/1. MT 2017 20/9. UT 2017 3/3, 2018 9/9, 3/3, 2019 5/5, 2/2, 2020
17/13, 4/4, 24/21, 22/19, 2021 16/15, 11/11, 2022 2/1.
MN 2020 20 laws. FL 2015 37/12, 3/0, 4/0, 2017 13/4, 2021 15/4, 8/4, 2022 6/3, 9/2, 7/3. Checked: wherever a session numbers its laws, the chapters run with none missing; MN's 20 match
the Revisor's list.
Later the same day: GA 2018 5/3, 2021 17/8 (the maps). KY 2018 2/0, 2019 3/1, 2021 9/4, 2022 1/1. LA 2016 151/30, 83/17, 2017
9/2, 13/5, 2018 38/2, 57/12, 14/2, 2020 100/37, 178/59, 2022 47/5 (the congressional map, over the veto), 7/0. IN 2018 5/5,
2022 11/2 (SB 1, abortion). MO 2017 13/1, 26/1, 2018 4/2, 2019 36/1, 2020 90/2, 7/1, 2021 13/1, 2022 42/2. AR 2015 18/12, 2016
2/2, 31/23, 2017 10/9, 2018 18/15, 2020 3/2, 2021 11/2, 27/14, 2022 12/3. KS 2016 9/1. VT 2018 24/11, 2021 1/1. (Arizona's
were read from apps.azleg.gov and left out: the permission there is for current bills. Take them from Open States.) Every session's list was confirmed on the legislature's own site, and the act
or chapter numbers run with none missing, except two numbers given to resolutions (KY 2021's chapter 1, LA 2020's Act 10).
Missouri's sessions don't give their laws numbers; its laws are the House's and Senate's own "Approved by Governor". Marked,
in the files already: IA 2021 (5), CT's two of 2016, ND 2016's SB 2379.
**Left:** VA, KS 2020-21, AL and AZ 2015, 2018, 2021 (Open States); HI, TN, OK, ME, RI (LegiScan); Alaska's marks, by number, weren't checked against
a list (akleg.gov didn't answer).
**Ready, not run (GitHub):** `gh workflow run light-history.yml -f state=ca -f specials=true` (2015-16's two) and the same
with `state=tx` (2017; the FTP answers only GitHub). Texas 2021's three come with the ordinary downloads
(states/tx/convert.py's SPECIALS_FROM is now 2021). Wisconsin's 2020-21 one waits for its 2021-22 file, which isn't written.

A survey, nothing built. (V) was verified that day; (I) is from memory: check before relying on it. Nobody checked
that Open States has the files listed at the end.

**A. Vermont, DC, Congress: nothing to build. No code changed, no commit, and data_check not run.**
- **Vermont:** no special session since 2023. LegiScan's saved session list has only 2018 and 2021. Vermont's API serves 2018.1 and 2021.1, and answers HTTP 500 (not a clean "none") for 2024.1 and 2026.1.
- **DC:** the Council's saved list has only whole Council Periods, with bills numbered through each one.
- **Congress:** numbers run through each two-year Congress, so a special session can't hide bills. The last one was 1948 (search result, not an official page).

**B. Fix two things before building**
1. **Special-session bills are already counted in the old statistics, unlabeled:** Alaska 72 (5 laws), Connecticut 47 (by introduction date, approximate), North Dakota 2021 20 (18 laws), Minnesota's "HFS1" records, and perhaps ND 2015's SB 2379. New York's full 2021-22 pages hold extraordinary-session numbers (S50001, A40001); I didn't check how they show.
2. **`states/light.py`'s `KEEP` drops `xs`.** Rewriting a light file today would write "HBXA1" records that still count in statistics. Add `xs` first, and check the build's light path excludes them.

Verified (V) = an official list or page answered today, or it's in repo data. Inferred (I) = from memory.

| State | Special sessions 2015-22 (bills; famous law) | Source |
|---|---|---|
| AK, CT, ND | as above; CT 2020 police accountability (HB 6004), 2021 cannabis (SB 1201) | 1, in file (V) |
| IA 2021 | 2, maps | done: in file, numbered on |
| MN | 2015, 17, 19, 21 laws in file; 2020: seven, 20 laws (V, notes) | 1 |
| FL | 2015A-C, 2017A, 2021A-B, 2022A, C, D; 2022 map, Disney, insurance | 1 (V list) |
| NV | 2015, 2016 Raiders stadium, 2020 two (mail voting), 2021 | 1 (V list) |
| NM | 2015, 2016, 2017, 2020 two, 2021 two (cannabis), 2022 | 1 (V list) |
| OR | 2018: 3; 2020: 27, 14, 8; 2021: 5, 6 (measures) | 1 (V) |
| SD | 2017, 2018, 2020, 2021 two | 1 (V list) |
| WI | 2017-18: four (Foxconn); 2020, 2021 | 1 (V list) |
| WV (items listed) | 2016: 42, 2; 2017: 42, 11, 1; 2018: 17, 2; 2019: 165, 6; 2021: 9, 48, 80; 2022: 12, 30, 5, 6+ | 1 (V) |
| MS (items listed) | 2016: 2, 1; 2017: 68; 2018: 31 (lottery); 2022: 3 | 1 (V) |
| UT (items listed) | 2016-22, several a year; 2018S3: 3 (medical marijuana), 2020S3: 21, 2021S1: 19 | 1 (V for codes tried) |
| NC | 2016: four (HB 2, the bathroom law); 2017-18: two | 1 (V) |
| WY | 2020: 10; 2021: 41 | 1 (V) |
| MD 2021 | 45 records; congressional map | 1 (V) |
| CO | 2017: 2; 2020: 33 | 1 (V) |
| MT 2017 | budget | 1 (V list) |
| ID | 2015, 2020, 2022 (tax rebate) | 1 (V: pages; bill lists not found) |
| NE 2021 | maps | 1 (V: LB 1 found) |
| MO | 2017-22, eight | done (V: the House's and Senate's lists) |
| VT | 2018: 24; 2021: 1 | done (V) |
| AZ | 2015 education funding, 2018 opioids, 2021 fires | left: Open States (it lists them); not apps.azleg.gov |
| TX | 2017; 2021 three (SB 1, voting) | 1, FTP, from GitHub (V 2021, notes; I 2017) |
| CA 2015 | two; End of Life Option Act | 1, same zip (I) |
| GA | 2018, 2021 maps; 2020's had only resolutions | done (V) |
| LA | 2016 two, 2017 two, 2018 three, 2020 two, 2022 two | done (V: the site's session menu) |
| KY | 2018, 2019, 2021, 2022 | done (V: the Legislature's list) |
| IN | 2018, 2022 (SB 1, abortion) | done (V: the API's list) |
| KS | 2016; 2020, 2021 | 2016 done (V); 2020-21: 2 (official 404) |
| VA | 2015; 2018 two (Medicaid); 2019; 2020 (policing); 2021 two; 2022 | 2 (CSVs 404). Fallback: legacy LIS pages, one bill at a time (V 2018, 2020) |
| AL | 2015 two, 2016, 2019 gas tax, 2021 two, 2022 | 2 or 3 (ALISON refuses programs) |
| AR | 2015, 2016 two, 2017, 2018, 2020, 2021 two, 2022; 2-31 bills each | done (V lists) |
| HI | 2017 (rail), 2021 | 2 (I) |
| TN, OK | TN 2016, 2020, 2021 (I); OK 2017, 2018, 2020, 2021, 2022 two (V list) | 3; TN's are in datasets already taken |
| WA, ME, SC, MA, MI, NJ, RI, DE, NH, IL, NY 2015-16, DC, US | none separate, or numbered on | none needed (WA, SC, MA, NJ, DC repo; rest I) |
| PA, OH | none | none needed (V: PA files 404; OH's list) |

**Shortest Open States list for the owner (12 files)**
**Checked 2026-12-10** on Open States' public list (open.pluralpolicy.com/data/session-json/; a download needs a login):
10 of the 12 are there, as "2018, 1st Special Session" and so on (Virginia's five), "2020 Special Session" and "2021
Special Session" (Kansas) and "First Special Session 2019", "2021", "2022" (Alabama). **Not there:** Alabama's 2021
Second, Hawaii's 2017. It also lists special sessions for states whose own sites didn't answer: GA, KY, LA, IN, MO, AR, OK, AZ.
- **Virginia (5):** 2018 Special I, 2018 Special II, 2019 Special I, 2020 Special I, 2021 Special II. (2021 Special I appears to be in our 2021 file: 560 laws.)
- **Kansas (2):** 2020 Special, 2021 Special.
- **Alabama (4):** 2019 First, 2021 First, 2021 Second, 2022 First.
- **Hawaii (1):** 2017 First Special.

Skip Alabama's four if LegiScan is preferred after its pause.
Not worth a download: Arkansas (official pages answer), Virginia 2022 Special I (small).
By LIGHT.md, Open States has few bulk files before 2017, so Alabama and Virginia 2015-16 would be LegiScan or nothing.
