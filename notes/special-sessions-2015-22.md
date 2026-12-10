# Special sessions 2015-2022: what's missing and where it could come from (2026-12-10)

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
| IA 2021 | 2, maps | 1, in file, numbered on (I) |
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
| MO | 2017-22, most years | 1 (V: 2020's first; rest I) |
| VT | 2018: 24; 2021: 1 | 1, the API (V) |
| AZ | 2018 opioids, 2021 fires | 1, or by hand (I) |
| TX | 2017; 2021 three (SB 1, voting) | 1, FTP, from GitHub (V 2021, notes; I 2017) |
| CA 2015 | two; End of Life Option Act | 1, same zip (I) |
| GA | 2018, 2021 maps | 1 (I; timed out) |
| LA | 2016-18, 2020, 2022 | 1 (I) |
| KY | 2018, 2019, 2021, 2022 | 1 (I; server didn't answer) |
| IN | 2018, 2022 (SB 1, abortion) | 1 (I) |
| KS | 2016; 2020, 2021 | 2016: 1 (V); 2020-21: 2 (official 404) |
| VA | 2015; 2018 two (Medicaid); 2019; 2020 (policing); 2021 two; 2022 | 2 (CSVs 404). Fallback: legacy LIS pages, one bill at a time (V 2018, 2020) |
| AL | 2015 two, 2016, 2019 gas tax, 2021 two, 2022 | 2 or 3 (ALISON refuses programs) |
| AR | 2015, 2016 two, 2017, 2018, 2020, 2021 two, 2022; 2-31 bills each | 1, needs a new arkleg reader (V lists); or 2 from 2017 |
| HI | 2017 (rail), 2021 | 2 (I) |
| TN, OK | TN 2016, 2020, 2021 (I); OK 2017, 2018, 2020, 2021, 2022 two (V list) | 3; TN's are in datasets already taken |
| WA, ME, SC, MA, MI, NJ, RI, DE, NH, IL, NY 2015-16, DC, US | none separate, or numbered on | none needed (WA, SC, MA, NJ, DC repo; rest I) |
| PA, OH | none | none needed (V: PA files 404; OH's list) |

**Shortest Open States list for the owner (12 files)**
I didn't check that Open States offers these, or its exact names.
- **Virginia (5):** 2018 Special I, 2018 Special II, 2019 Special I, 2020 Special I, 2021 Special II. (2021 Special I appears to be in our 2021 file: 560 laws.)
- **Kansas (2):** 2020 Special, 2021 Special.
- **Alabama (4):** 2019 First, 2021 First, 2021 Second, 2022 First.
- **Hawaii (1):** 2017 First Special.

Skip Alabama's four if LegiScan is preferred after its pause.
Not worth a download: Arkansas (official pages answer), Virginia 2022 Special I (small).
By LIGHT.md, Open States has few bulk files before 2017, so Alabama and Virginia 2015-16 would be LegiScan or nothing.
