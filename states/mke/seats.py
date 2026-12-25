"""Who held each Milwaukee aldermanic district, and when (2026-12-25).

Legistar's office records of the COMMON COUNCIL body give each member's dates, and since the 2024-28 term their district
("4th District" as OfficeRecordTitle); the 2020-24 records have no title. So each member's district is written here by
their Legistar PersonId, checked against the Council's own records: the 2024-28 titles (contacts.py warns when one
disagrees), the persons' own web addresses in Legistar ("milwaukee.gov/district10" for Michael Murphy, district1 Ashanti
Hamilton, district3 Nicholas Kovac, district4 Robert Bauman, district6 Milele A. Coggs, district12 José G. Pérez), Nikiya
Dodd's office email (ALD05@), and for the rest the zoning files each sponsored for their own district ("... in the 7th
Aldermanic District", sponsor ALD. RAINEY: convert.py's checks() counts the files whose sponsor's seat isn't the district
the title names). The dates are the office records' (fetch.py's officerecords.json); members whose record is missing
have theirs here (DATES).

Seats: 1-15. A member's seat on a day: seat_of(person_id, day).
"""
import json, os

from states.mke import profile as P

# PersonId -> district (the same district in both terms for everyone who served in both).
DISTRICT = {
    1660: 1, 1589: 1, 3694: 1,          # Ashanti Hamilton (two Legistar persons), Andrea M. Pratt
    2866: 2, 3646: 2,                   # Cavalier Johnson, Mark Chambers, Jr.
    2108: 3, 3647: 3, 3906: 3,          # Nicholas Kovac, Jonathan Brostoff, Alex Brower
    1661: 4,                            # Robert Bauman
    2628: 5, 3693: 5,                   # Nikiya Dodd, Lamont Westmoreland
    2109: 6,                            # Milele A. Coggs
    2867: 7, 3803: 7,                   # Khalif J. Rainey, DiAndre Jackson
    3381: 8,                            # JoCasta Zamarripa
    2865: 9, 3695: 9,                   # Chantia Lewis, Larresa Taylor
    434: 10, 3804: 10,                  # Michael Murphy, Sharlen P. Moore
    2821: 11, 3805: 11,                 # Mark Borkowski, Peter Burgelis
    2462: 12,                           # José G. Pérez
    3209: 13,                           # Scott Spiker
    3380: 14,                           # Marina Dimitrijevic
    2748: 15,                           # Russell W. Stamper, II
}
# Terms with no office record in Legistar (2026-12-25): Chantia Lewis's of 2020 (her 2016-20 record is there). She was
# removed from office on her conviction, July 18, 2022 (news reports; her last vote in Legistar is July 12, 2022).
DATES = {2865: [("2020-04-21", "2022-07-18")]}

# Names Legistar writes without their accents ("Jose Perez"), as the Council's own page writes them.
NAMES = {2462: "José G. Pérez"}

_TERMS = None


def terms():
    """[(person id, seat, first day, last day)] from the office records, with DATES added."""
    global _TERMS
    if _TERMS is None:
        try:
            orc = json.load(open(os.path.join(P.DATA, "legistar", "officerecords.json")))
        except (OSError, ValueError):
            orc = []
        out = []
        for r in orc:
            if r.get("OfficeRecordBodyName") != "COMMON COUNCIL" or r.get("OfficeRecordPersonId") not in DISTRICT:
                continue
            a, b = (r.get("OfficeRecordStartDate") or "")[:10], (r.get("OfficeRecordEndDate") or "9999-12-31")[:10]
            if b < "2020-04-21" or b <= a:
                continue
            out.append((r["OfficeRecordPersonId"], DISTRICT[r["OfficeRecordPersonId"]], a, b))
        for pid, spans in DATES.items():
            for a, b in spans:
                out.append((pid, DISTRICT[pid], a, b))
        _TERMS = sorted(set(out), key=lambda t: (t[2], t[1]))
    return _TERMS


def seat_of(pid, day=None):
    """The seat a member held on a day, else the seat they're known for, else None."""
    return DISTRICT.get(pid)


def holders(day):
    """{seat: person id} on a day (on a changeover day, the newcomer)."""
    out = {}
    for pid, seat, a, b in terms():
        if a <= day <= b:
            out[seat] = pid
    return out
