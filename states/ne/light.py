"""Light history for NE (states/light.py, states/LIGHT.md): the 105th to 107th Legislatures (2017-18 to 2021-22). Unicameral: passing the Legislature is "passed both". The Legislature's pages are one a bill at a 3-second crawl delay. From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ne/light_bulk.json."""
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015}
SESSIONS = [2015, 2017, 2019, 2021]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("ne", session, data)
    return O.fetch("ne", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ne", session, data, P)
    return O.records("ne", session, data, P)


# ---- Bills the source leaves at the governor's desk (2026-11-30, states/light_settle.py): 27 in 2017-22 (vetoes and
# laws whose governor's line Open States lacks). The Clerk's final worksheets for each session (/FloorDocs/<leg>/PDF/
# WorkSheet/r1dayfinal.pdf and r2dayfinal.pdf, the official tally states/ne/fetch.py reads too; robots.txt allows them,
# three seconds apart) list every bill under its outcome: "Approved by Governor (132): 4e 4Ae 30 ...", "Returned by
# Governor Without Approval", "Passed Notwithstanding Objections of Governor", "Line-item Veto", "Became Law Without
# Governor's Signature" ("e": an emergency clause). Two requests a Legislature; read with pdftotext.
OUTCOME = {"Approved by Governor": 5, "Line-item Veto": 5, "Passed Notwithstanding Objections of Governor": 5,
           "Became Law Without Governor's Signature": 5, "Returned by Governor Without Approval": 6}


def worksheet_outcomes(text):
    """{"LB607": (stage, heading)} from a final worksheet's text."""
    import re
    out = {}
    parts = re.split(r"(?m)^\s*([A-Z][A-Za-z' -]+?) \(\d+\):", text)
    for head, body in zip(parts[1::2], parts[2::2]):
        stage = OUTCOME.get(head.strip())
        if stage is None:
            continue
        for tok in re.findall(r"(?<![\w.])(\d{1,4})(A?)e?(?![\w])", body.split("\n\n\n")[0]):
            out[f"LB{tok[0]}{tok[1]}"] = (stage, head.strip())
    return out


def settle(session, recs, data):
    """Every law and veto the worksheets list (an official tally of the whole session, not only the bills left at the
    governor's desk: Open States' 107th lacks 13 of its 351 laws)."""
    import shutil, subprocess, tempfile
    from states import light_settle as LS
    known = LS.load("ne", session)
    if not known["bills"]:
        if not shutil.which("pdftotext"):
            print(f"ne {session}: pdftotext missing; the worksheets aren't read", flush=True)
            return
        leg = 105 + (session - 2017) // 2
        for name in ("r1dayfinal", "r2dayfinal"):
            body = LS.get(f"https://nebraskalegislature.gov/FloorDocs/{leg}/PDF/WorkSheet/{name}.pdf", pause=3, binary=True)
            if not body:
                print(f"ne {session}: worksheet {name} unreadable", flush=True)
                return
            with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
                f.write(body)
                f.flush()
                text = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True).stdout.decode("utf-8", "replace")
            for b, (stage, head) in worksheet_outcomes(text).items():
                known["bills"][b] = {"stage": stage, "why": f"{leg}th Legislature's final worksheet ({name}): {head}"}
        known["source"] = "the Clerk of the Legislature's final worksheets (nebraskalegislature.gov/FloorDocs/<leg>/PDF/WorkSheet/)"
        LS.save("ne", session, known)
    LS.report("ne", session, recs, LS.apply("ne", session, recs, known, every=True))


# The 107th's First Special Session, September 2021, redistricting (2026-12-10): fetch.py's specials() finds each LB by
# number search, three seconds apart; votes and statements left out.
SPECIALS = [2021]
SPECIALS_SOURCE = "nebraskalegislature.gov bill pages (Nebraska Legislature)"


def specials(session, data):
    import os, sys
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0], str(session)]
    try:
        from states.ne import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.MARKER = data, os.path.join(data, "incomplete")
    F.votes, F.statements = (lambda *a, **k: True), (lambda *a, **k: None)
    F.specials([session])
    return [SP.Special(session, int(n[-1]), n) for n in sorted(os.listdir(data)) if n.startswith(f"{session}-s")] or None
