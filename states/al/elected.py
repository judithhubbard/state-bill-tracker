#!/usr/bin/env python3
"""Alabama's legislators elected November 3, 2026 (in office from November 4: balance.py's TAKE_OFFICE_EARLY), written
once as states/al/elected_2026.json from the Secretary of State's certified results, while the Legislature's member list
(the alaleg.gov API) answers 403 to us (access requested 2026-12-02).

Source: sos.alabama.gov's "2026 General Election Precinct Results" (election-data/2026-11/2026GeneralElectionPrecinct
Results.zip: one .xls a county, every contest's votes by precinct, certified by the State Canvassing Board on November
23, 2026). Each "STATE SENATOR, DISTRICT n" and "STATE REPRESENTATIVE, DISTRICT n" contest's candidate votes are summed
over the counties; the most votes wins (write-ins, over and under votes aside). RECOUNT replaces a county's figures with
its official recount (Senate District 10, November 25, 2026: Cherokee's and Etowah's recount reports on the same page;
DeKalb's figures stand), which kept Jesse Battles (independent) ahead of Andrew Jones.

Reading .xls files takes xlrd (pip install xlrd==2.0.1), so this runs by hand, not on GitHub: the certified results
don't change. contacts.py reads the file. Usage: python3 states/al/elected.py <unzipped precinct results folder>
"""
import collections, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "elected_2026.json")
SOURCE = ("https://www.sos.alabama.gov/sites/default/files/election-data/2026-11/2026GeneralElectionPrecinctResults.zip")
# Senate District 10's official recount (2026-11-25), by county: the reports' totals.
RECOUNT = {("STATE SENATOR, DISTRICT 10", "CHEROKEE"): {"Andrew Jones": 4573, "Jesse Battles": 3492},
           ("STATE SENATOR, DISTRICT 10", "ETOWAH"): {"Andrew Jones": 12311, "Jesse Battles": 15768}}
NOT_CANDIDATES = {"Under Votes", "Over Votes", "Write-In"}


def key(name):
    """A candidate's name for adding up the counties, which don't all spell it alike: Jefferson's 'J.T. "Jabo" Waggoner'
    is Shelby's 'J. T. "Jabo" Waggoner' (counted as two people, he lost Senate District 16, which he won)."""
    return re.sub(r"[^a-z]", "", name.lower())


def main(folder):
    import xlrd
    votes, party, full = collections.defaultdict(lambda: collections.defaultdict(float)), {}, {}
    for f in sorted(glob.glob(os.path.join(folder, "*.xls"))):
        county = re.search(r"-([A-Z ._]+)\.xls$", f).group(1)
        sheet = xlrd.open_workbook(f).sheet_by_index(0)
        here = collections.defaultdict(dict)
        for r in range(1, sheet.nrows):
            row = sheet.row_values(r)
            contest, name = row[0].strip(), row[2].strip()
            if not re.match(r"STATE (SENATOR|REPRESENTATIVE), DISTRICT \d+$", contest) or name in NOT_CANDIDATES:
                continue
            party[(contest, name)] = row[1].strip()
            here[contest][name] = sum(v for v in row[3:] if isinstance(v, float))
        for contest, counts in here.items():
            for name, n in RECOUNT.get((contest, county), counts).items():
                full.setdefault(key(name), name)
                votes[contest][full[key(name)]] += n
    seats = {}
    for contest, counts in votes.items():
        parties = [party[(contest, n)] for n in counts]
        twice = [p for p in ("REP", "DEM") if parties.count(p) > 1]
        if twice:
            raise SystemExit(f"{contest}: two {twice[0]} candidates, {list(counts)}: one person spelled two ways?")
        ranked = sorted(counts.items(), key=lambda x: -x[1])
        name, n = ranked[0]
        sid = ("S" if "SENATOR" in contest else "H") + ":" + contest.split()[-1]
        seats[sid] = {"name": name, "party": party[(contest, name)], "votes": int(n),
                      "runnerUp": int(ranked[1][1]) if len(ranked) > 1 else None}
    if len(seats) != 140:
        raise SystemExit(f"{len(seats)} contests, not 140")
    out = {"_about": "Winners of Alabama's 35 Senate and 105 House seats, November 3, 2026, from the Secretary of State's "
                     "certified precinct results (states/al/elected.py).", "source": SOURCE, "certified": "2026-11-23",
           "seats": dict(sorted(seats.items(), key=lambda x: (x[0][0], int(x[0][2:]))))}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"{OUT}: {collections.Counter((s[0], v['party']) for s, v in seats.items())}")


if __name__ == "__main__":
    main(sys.argv[1])
