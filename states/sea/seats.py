"""Who held each Seattle City Council seat, and when (2026-12-23). Legistar's office records give the members' dates but
not their seats (only 2020-23's records say "Council Position No. 4", the district's number), so the seats are written
here, each checked against the Council's own records: the dates are Legistar's (OfficeRecordStartDate/EndDate of the
"City Council" body), the seats today's from seattle.gov/council/members (read by contacts.py, which warns when a seat
there disagrees with this table) and, for members who have left, the 2020-23 records' position numbers and the Council's
appointment and election records (Tanya Woo appointed to Position 8, January 2024, until Alexis Mercedes Rinck won it in
November 2024; Mark Solomon appointed to District 2 after Tammy Morales resigned, January 2025, until Eddie Lin won it in
November 2025; Debora Juarez appointed to District 5 after Cathy Moore resigned, July 2025, until Nilu Jenks won it in
November 2026).

Seats: 1-7 the districts, 8 and 9 the citywide positions. A member's seat on a day: seat_of(name, day).
"""
import re

# (name as Legistar writes it, seat, first day, last day)
TERMS = [
    ("Lisa Herbold", 1, "2016-01-01", "2023-12-31"),
    ("Tammy J. Morales", 2, "2020-01-01", "2025-01-06"),
    ("Kshama Sawant", 3, "2014-01-01", "2023-12-31"),
    ("Alex Pedersen", 4, "2020-01-01", "2023-12-31"),
    ("Debora Juarez", 5, "2016-01-01", "2023-12-31"),
    ("Dan Strauss", 6, "2020-01-01", "2027-12-31"),
    ("Andrew Lewis", 7, "2020-01-01", "2023-12-31"),
    ("Teresa Mosqueda", 8, "2018-01-01", "2024-01-02"),
    ("Sara Nelson", 9, "2022-01-01", "2025-12-31"),
    ("Rob Saka", 1, "2024-01-02", "2027-12-31"),
    ("Joy Hollingsworth", 3, "2024-01-02", "2027-12-31"),
    ("Maritza Rivera", 4, "2024-01-02", "2027-12-31"),
    ("Cathy Moore", 5, "2024-01-02", "2025-07-07"),
    ("Robert Kettle", 7, "2024-01-02", "2027-12-31"),
    ("Tanya Woo", 8, "2024-01-23", "2024-11-26"),
    ("Alexis Mercedes Rinck", 8, "2024-11-26", "2029-12-31"),
    ("Mark Solomon", 2, "2025-01-27", "2025-11-25"),
    ("Debora Juarez", 5, "2025-07-28", "2026-11-24"),
    ("Eddie Lin", 2, "2025-11-25", "2027-12-31"),
    ("Dionne Foster", 9, "2026-01-01", "2029-12-31"),
    ("Nilu Jenks", 5, "2026-11-24", "2027-12-31"),
]


def key(name):
    """"Tammy J. Morales" and "Tammy Morales", "Robert Kettle" and "Bob Kettle": first initial-free last-name key."""
    words = re.sub(r"[^a-z ]", "", (name or "").lower()).split()
    return words[-1] if words else ""


def seat_of(name, day):
    """The seat a member held on a day (on a changeover day, the newcomer's), else their last seat, else None."""
    k = key(name)
    mine = [t for t in TERMS if key(t[0]) == k]
    on = [t for t in mine if t[2] <= day <= t[3]]
    if on:
        return max(on, key=lambda t: t[2])[1]
    return mine[-1][1] if mine else None


def holders(day):
    """{seat: name} on a day."""
    out = {}
    for name, seat, a, b in sorted(TERMS, key=lambda t: t[2]):
        if a <= day <= b:
            out[seat] = name
    return out
