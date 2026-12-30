#!/usr/bin/env python3
"""The contacts audit (2026-12-01, the owner: "a regular scan to make sure contact info is up-to-date and as complete as
possible"). Runs in publish.yml's daily data checks, after check_site.py; downloads nothing: it reads each state's newest
contacts file (data/<st>/contacts_<session>.json; New York's in data/ itself), as the build has it.

1. Losses: each member's fields against the last audit's snapshot (.contacts-audit/<st>.json, kept in the
   `contacts-audit-` Actions cache, never committed): party, email or form, phone, an own phone (not only a shared line),
   page, photo, office, and the seat. South Carolina's redesigned pages dropped parties, phones and offices on
   2026-11-30, and a re-read emptied 17 members' phones before anyone noticed. More than LOSS_FAIL members of a state
   losing a field FAIL the run (GitHub emails the owner); fewer warn. Members gone from the same file: more than
   max(3, a tenth) FAIL, fewer warn; a new session's file (January's switch to the members-elect) only warns.
   A failing state's snapshot is held (not replaced), so the run keeps failing until the contacts come back, the
   owner accepts (CONTACTS_ACCEPT="sc ar" or "all"), or HOLD_DAYS pass (then accepted, with a warning).
2. Gaps, counted honestly: members with no phone of their own (a shared line counts apart: a number labeled as a
   switchboard, message, main or caucus line, or one SHARED_BY or more members of the state share), no email or form,
   no page, no party, no photo (the contacts' own or photos.py's). What a state's sources never had (CONTACT_GAPS in
   test/data_check.py) is marked, not counted as a problem.
3. Report: one table in $GITHUB_STEP_SUMMARY (and printed), and the details (who lacks what, who lost what) in
   .contacts-audit/report.md, which publish.yml keeps as the run's artifact. Names and fields only, all on the site already.

Usage: python3 tools/contacts_audit.py [st ...]     (no states: every state, DC and Congress)
       CHECK_DATA (another data/ folder), CONTACTS_AUDIT_DIR (the snapshots' folder), CHECK_TODAY (YYYY-MM-DD),
       CONTACTS_AUDIT_DRY=1 (compare and report, but write no snapshot).
Exits 1 on a FAIL."""
import ast, glob, json, os, re, sys
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import photos  # noqa: E402

DATA = os.environ.get("CHECK_DATA") or os.path.join(HERE, "data")
KEEP = os.environ.get("CONTACTS_AUDIT_DIR", ".contacts-audit")
TODAY = date.fromisoformat(os.environ["CHECK_TODAY"]) if os.environ.get("CHECK_TODAY") else date.today()
DRY = bool(os.environ.get("CONTACTS_AUDIT_DRY"))
ACCEPT = set(os.environ.get("CONTACTS_ACCEPT", "").lower().split())
LOSS_FAIL = 3       # more members than this losing a field fail the run
HOLD_DAYS = 7       # a failing state's old snapshot is kept this long, then the new one is accepted
SHARED_BY = 5       # a number this many members share is a shared line, whatever its label
SHARED_LABEL = re.compile(r"switchboard|message|main line|caucus|toll.?free", re.I)
# Nebraska's Legislature is nonpartisan: no member has a party on the site.
NO_PARTY = {"ne"}
FIELDS = ("party", "contact", "phone", "own phone", "page", "photo", "office")
# Fields the site never shows (build_data.py passes email, phones, form, page and photo; the owner, 2026-12-24: office
# addresses stay off the site): still counted in the table, never a lost contact (89 Maine offices failed the check that day).
NOT_SHOWN = {"office"}
# Losses checked against the legislature's own pages and found to be the source's change, not ours: {st: (until, why,
# {field: names})}. Until that day they're listed as explained, not counted (the run's next snapshot drops them from the
# comparison; an entry past its day does nothing and can be deleted).
EXPLAINED = {
    # The biography pages and the Legislative Council's 2027 Senate member list (2027-senate-members.pdf) give these
    # nine no phone any more (checked 2026-12-17: Schaible's and Lee's pages show only an email).
    "nd": ("2026-12-31", "their ndlegis.gov pages and the 2027 member list no longer give a phone", {
        f: {"Donald Schaible", "Jim Grueneich", "Jon Nelson", "Judy Lee", "Keith Kempenich", "Kyle Davison",
            "Mike Schatz", "Scott Louser", "Vicky Steiner"} for f in ("phone", "own phone")}),
    # Photos linked unchecked on 2026-12-10 that gc.nh.gov answered 404 when checked (states/nh/NOTES.md, "Photos"):
    # their member pages show nophoto.jpg (pid=9156 checked again 2026-12-17).
    "nh": ("2026-12-31", "the General Court has no photo of them (its addresses answer 404; member pages show nophoto.jpg)", {
        "photo": {"Alissandra Murray", "Billie Butler", "Brian Nadeau", "Buzz Scherr", "Carrie Sorensen", "Connie Lane",
                  "Dennis Mannion", "Diane Kelley", "Dillon Dumont", "Ellen Rockmore", "Gary Gilmore", "Geoffrey Smith",
                  "Gregory Hill", "Heather Raymond", "James Thibault", "Jay Markell", "Jeffrey Tenczar", "Jim Kofalt",
                  "Jim Maggiore", "Jonah Wheeler", "Keith Erf", "Laurel Stavis", "Laurence Miner", "Lily Foss",
                  "Linda Ryan", "Mark Vallone", "Mary Ford", "Mary Georges", "Mary Murphy", "Megan Murray",
                  "Melissa Litchfield", "Mike Drago", "Patrick Long", "Rosemarie Rung", "Russell Muirhead",
                  "Santosh Salvi", "Sayra DeVito", "Stephanie Payeur", "Thomas Schamberg", "Trinidad Tellez",
                  "Zoe Manos"}}),
    # The owner's rule of 2026-12-30 (docs/features.md, "Which emails are shown"): an address only where Open States' and
    # LegiScan's agree; these 22 members new in November had Open States' alone, and get their capitol.tn.gov page until
    # LegiScan lists them (its 115th's people had 22 of 132 records in December).
    "tn": ("2027-02-15", "only Open States gave their address; their capitol.tn.gov page until LegiScan lists them (the owner's email rule, 2026-12-30)", {
        "contact": {"Allie Phillips", "Andrea Bond-Johnson", "Andy Swafford", "Brett Giannini", "Brett Windrow",
                    "Brian Stewart", "Bryan Goldberg", "Connie Casha", "Gary Stidham", "Jack Stockton", "Jesse Huseth",
                    "Jessica Means", "Jimmy Matlock", "John Bradley", "Jordan Henderson", "Kenny Cody", "Mark Proctor",
                    "Matthew Szalaj", "Noah Smith", "Owen Farnsworth", "Perry Keenan", "Telisa Franklin"}}),
}


def contact_gaps():
    """CONTACT_GAPS from test/data_check.py, read without running it."""
    tree = ast.parse(open(os.path.join(HERE, "test", "data_check.py")).read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "CONTACT_GAPS" for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


GAPS = contact_gaps()


def folder(st):
    return DATA if st == "ny" else os.path.join(DATA, st)


def newest(st):
    files = sorted(f for f in glob.glob(os.path.join(folder(st), "contacts_*.json"))
                   if re.fullmatch(r"contacts_\d{4}\.json", os.path.basename(f)))
    return files[-1] if files else None


def phones_of(p):
    ph = [tuple(x[:2]) for x in p.get("phones") or [] if len(x) >= 2 and x[1]]
    if not ph and p.get("phone"):
        ph = [("", p["phone"])]
    return list(dict.fromkeys(ph))


def digits(n):
    return re.sub(r"\D", "", n)[-10:]


def members(st, path):
    """{key: {"name", "seat", field: bool ...}} for the file's members."""
    people = json.load(open(path)).get("people") or {}
    sharing = {}
    for p in people.values():
        for _, n in phones_of(p):
            sharing[digits(n)] = sharing.get(digits(n), 0) + 1
    out = {}
    for seat, p in people.items():
        ph = phones_of(p)
        own = [n for label, n in ph if not SHARED_LABEL.search(label or "") and sharing[digits(n)] < SHARED_BY]
        key = (p.get("key") or p.get("name") or seat).lower().strip()
        if key in out:
            key = f"{key}|{seat}"
        out[key] = {"name": p.get("name") or seat, "seat": seat, "party": bool(p.get("party")),
                    "contact": bool(p.get("email") or p.get("form")), "phone": bool(ph), "own phone": bool(own),
                    "page": bool(p.get("url")), "photo": bool(photos.image_of(folder(st), seat, p)),
                    "office": bool(p.get("office")), "left": p.get("left")}
    return out


def states(asked):
    if asked:
        return asked
    return sorted(d for d in os.listdir(os.path.join(HERE, "states"))
                  if os.path.exists(os.path.join(HERE, "states", d, "profile.py")))


LABEL = {"contact": "email or form", "own phone": "own phone (not a shared line)"}


def members_text(n, word="member"):
    return f"{n} {word}" + ("" if n == 1 else "s")


def names(xs, n=6):
    xs = sorted(xs)
    return ", ".join(xs[:n]) + (f" and {len(xs) - n} more" if len(xs) > n else "")


def main():
    os.makedirs(KEEP, exist_ok=True)
    fails, warns, rows, details = [], [], [], []
    for st in states([a.lower() for a in sys.argv[1:] if not a.startswith("-")]):
        snap_path = os.path.join(KEEP, f"{st}.json")
        old = json.load(open(snap_path)) if os.path.exists(snap_path) else None
        path = newest(st)
        if not path:
            if old:
                warns.append(f"{st}: no contacts file in this run's data (its saved download not restored?); "
                             f"the last audit had {os.path.basename(old['file'])}")
            continue
        fname = os.path.basename(path)
        raw = json.load(open(path))
        fetched, source = (raw.get("fetched") or "")[:10], raw.get("source") or ""
        now = members(st, path)
        n = len(now)
        gap = {f: sorted(m["name"] for m in now.values() if not m[f]) for f in FIELDS}
        shared_only = sorted(m["name"] for m in now.values() if m["phone"] and not m["own phone"])
        never = set(GAPS.get(st, ()))
        never = {"phone", "own phone"} if "phone" in never else never
        never |= {"contact"} if {"email", "email or form"} & never else set()
        never |= {"party"} if st in NO_PARTY else set()

        # Changes since the last audit.
        lost, moved, gone, came, change = {}, [], [], [], ""
        mine = []  # this state's failures
        until, why, known = EXPLAINED.get(st, ("", "", {}))
        known = known if until and TODAY.isoformat() <= until else {}
        explained = set()
        if old:
            was = old["members"]
            # (A file whose source changed is a new list: the members sitting since November's election, which
            # states/seated.py writes over a session file that named the outgoing members, as Oklahoma's contacts_2027.)
            same_file = old["file"] == fname and old.get("source", "") == source
            left = []
            # (The same member written another way in the same seat, "Christopher Mattos" for "Chris Mattos" or "Anne B.
            # Donahue" for "Anne Donahue" when Vermont's names came from the Legislature instead of Open States,
            # 2026-12-18: seated.same_member(); not gone and new.)
            from states.seated import same_member
            by_seat = {o.get("seat"): (k, o) for k, o in was.items() if k not in now}
            renamed = {}
            for k, m in now.items():
                ok, o = by_seat.get(m["seat"], (None, None))
                if k not in was and o and same_member(o["name"], m["name"]):
                    renamed[k] = ok
            for k, m in now.items():
                o = was.get(renamed.get(k, k))
                if not o:
                    came.append(m["name"])
                    continue
                if m["left"] and any(o.get(f) and not m[f] for f in FIELDS):
                    # A member the state's reader marks as having left office (North Dakota's terms ending November 30
                    # of an election year: their pages drop the contact fields): turnover, not a lost contact.
                    left.append(m["name"])
                    continue
                for f in FIELDS:
                    if f in NOT_SHOWN:
                        continue
                    if f == "photo" and (o.get("seat") or " ")[0] != m["seat"][0]:
                        continue  # photos are kept by house and member (photos.py finds the new house's next run)
                    if o.get(f) and not m[f]:
                        if m["name"] in known.get(f, ()):
                            explained.add(m["name"])
                        else:
                            lost.setdefault(f, []).append(m["name"])
                if o.get("seat") != m["seat"]:
                    moved.append(f"{m['name']} ({o.get('seat')} to {m['seat']})")
            gone = [o["name"] for k, o in was.items() if k not in now and k not in set(renamed.values())]
            who_lost = {x for xs in lost.values() for x in xs}
            what = "; ".join(f"{LABEL.get(f, f)} {len(xs)} ({names(xs, 4)})" for f, xs in lost.items())
            if who_lost:
                line = f"{st}: {members_text(len(who_lost))} lost contact details since {old['audited']} ({fname}): {what}"
                if len(who_lost) > LOSS_FAIL:
                    mine.append(line)
                else:
                    warns.append(line)
            if gone:
                line = (f"{st}: {len(gone)} of {len(was)} members gone from {old['file']} since {old['audited']}"
                        + ("" if same_file else f" (now {fname}, a new session's list)") + f": {names(gone)}")
                if same_file and len(gone) > max(3, len(was) // 10):
                    mine.append(line)
                else:
                    warns.append(line)
            if explained:
                warns.append(f"{st}: {members_text(len(explained))} lost contact details, checked: {why} "
                             f"(EXPLAINED in tools/contacts_audit.py): {names(explained)}")
            if left:
                warns.append(f"{st}: {members_text(len(left))} left office ({fname} marks them; their contact details "
                             f"went with them): {names(left)}")
            if moved:
                warns.append(f"{st}: {members_text(len(moved))} changed seats: {names(moved, 4)}")
            if came and same_file:
                warns.append(f"{st}: {members_text(len(came), 'new member')} in {fname}: {names(came)}")
            bits = [f"{len(who_lost)} lost a field" if who_lost else "", f"{len(gone)} gone" if gone else "",
                    f"{len(came)} new" if came else "", f"{len(moved)} moved" if moved else "",
                    "new file" if not same_file else ""]
            change = ", ".join(b for b in bits if b) or "none"
        else:
            change = "first audit"

        # Keep the old snapshot while a state fails, up to HOLD_DAYS or until accepted.
        snap = {"file": fname, "source": source, "fetched": fetched, "audited": TODAY.isoformat(), "members": {
            k: {f: m[f] for f in ("name", "seat") + FIELDS} for k, m in now.items()}}
        if mine:
            held = date.fromisoformat(old.get("held_since") or TODAY.isoformat())
            if st in ACCEPT or "all" in ACCEPT:
                warns.extend(mine + [f"{st}: these accepted (CONTACTS_ACCEPT); this list is the new baseline"])
            elif (TODAY - held).days >= HOLD_DAYS:
                warns.extend(mine + [f"{st}: failing since {held}; accepted after {HOLD_DAYS} days as the new baseline"])
            else:
                snap = dict(old, held_since=held.isoformat())
                fails.extend(mine + [f"{st}: compared with the {old['audited']} list until fixed, or until accepted "
                                     f"(`gh workflow run publish.yml -f checks=true -f contacts_accept={st}`; by itself "
                                     f"after {HOLD_DAYS} days)"])
        if not DRY:
            json.dump(snap, open(snap_path, "w"), ensure_ascii=False, separators=(",", ":"))

        def cell(f, xs):
            return "n/a" if f in never and xs else str(len(xs))
        rows.append([st, fname[9:13], fetched, str(n), cell("own phone", [x for x in gap["own phone"] if x not in shared_only]),
                     str(len(shared_only)), cell("contact", gap["contact"]), cell("page", gap["page"]),
                     cell("party", gap["party"]), str(len(gap["photo"])), str(len(gap["office"])), change])
        detail = [f"### {st} ({fname}, fetched {fetched}, {n} members)"]
        for label, xs in (("No phone at all", [x for x in gap["own phone"] if x not in shared_only]),
                          ("Only a shared line", shared_only), ("No email or form", gap["contact"]),
                          ("No page", gap["page"]), ("No party", gap["party"]), ("No photo", gap["photo"]),
                          ("No office", gap["office"])):
            if xs:
                detail.append(f"- {label} ({len(xs)}): {', '.join(xs)}")
        for f, xs in lost.items():
            detail.append(f"- Lost {LABEL.get(f, f)} since {old['audited']} ({len(xs)}): {', '.join(sorted(xs))}")
        if gone:
            detail.append(f"- Gone since {old['audited']} ({len(gone)}): {', '.join(sorted(gone))}")
        if came:
            detail.append(f"- New since {old['audited']} ({len(came)}): {', '.join(sorted(came))}")
        details.append("\n".join(detail))

    head = ["State", "Session", "Fetched", "Members", "No phone", "Shared line only", "No email/form", "No page",
            "No party", "No photo", "No office", "Since last audit"]
    table = "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows])
    total = sum(int(r[3]) for r in rows)
    report = (f"## Contacts audit ({len(rows)} states, {total} members)\n\n"
              + ("### Problems\n\n" + "\n".join(f"- {p}" for p in fails) + "\n\n" if fails else "")
              + ("### Worth a look\n\n" + "\n".join(f"- {w}" for w in warns) + "\n\n" if warns else "")
              + table + "\n\n\"n/a\": the state's sources don't have it (CONTACT_GAPS in test/data_check.py). "
              "\"Shared line only\": a switchboard, message, main or caucus line, or a number "
              f"{SHARED_BY} or more members share. Who lacks what is in the run's contacts-audit artifact.\n")
    print(report)
    with open(os.path.join(KEEP, "report.md"), "w") as f:
        f.write(report + "\n## Details\n\n" + "\n\n".join(details) + "\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(report)
        for w in warns:
            print(f"::warning::contacts: {w}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
