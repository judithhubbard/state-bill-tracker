"""Alabama's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window, from ALISON's
GraphQL endpoint (no robots.txt; fetch.py's pace, a second apart) with fetch.py's own read_bills() and read_history():
the session's bills (one request) and its whole history (a few pages), so about a minute a session. Left out: the
Budget Isolation Resolutions' and passages' roll calls (the converter reads stages from the history lines) and the
introduced PDFs. The older years' wording goes through convert.py's old_wording() (written for 2023's).

"What it does" (2026-11-29): each bill's newest text, twenty to a request (fetch.py's read_texts(), about 50-60 requests
a session; texts_raw.json.gz is about 15 MB), which the converter reads as for the window's years: the summary is the
act's "Relating to ..." title, "What it does" the act's summary for a law (2022 on) or the Legislative Services Agency's
synopsis where the newest text is the introduced one (most bills that died). A bill that passed a house has only its
engrossed or enrolled text, with no synopsis (its introduced PDF isn't read): its title stands. These years' texts glue
each line number to the line ("8SYNOPSIS: ..."): fetch.py's glued() takes them off. what() gives the same for files
already written (`python3 states/light.py --what al`), without the summary."""
import os, sys
from states import window as W

SOURCE = "alison.legislature.state.al.us GraphQL (Alabama Legislature)"
# One regular session a year ("<year>RS"), 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its arguments when loaded)
    try:
        from states.al import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    folder = os.path.join(data, str(session))
    os.makedirs(folder, exist_ok=True)
    state = {}
    s = f"{session}RS"
    bills = F.read_bills(s, folder, state)
    if not bills:
        print(f"al {session}: no bills", flush=True)
        return False
    F.read_history(s, folder, state)
    texts = F.read_texts(s, folder, bills)
    F.save(state, os.path.join(folder, "state.json"))
    if not texts:
        print(f"al {session}: some texts not read (written without their \"What it does\")", flush=True)
    return bool(state.get("bills") and state.get("history"))


def what(session, data):
    """{bill: "What it does"}: the act's summary, else the synopsis, else the act's long title. (states/light.py calls it
    after fetch() too, when the texts are already in the folder: no second download.)"""
    folder = os.path.join(data, str(session))
    if not os.path.exists(os.path.join(folder, "texts.json")) and not fetch(session, data):
        return {}
    from states.al import fetch as F
    from states.al import convert as C
    bills = F.load(os.path.join(folder, "bills.json")) or {}
    texts = F.load(os.path.join(folder, "texts.json")) or {}
    out = {}
    for b in bills.get("bills") or []:
        p, tx = b["instrumentNbr"], texts.get(b["instrumentNbr"]) or {}
        t = (b.get("actSummary") or "").strip() or (C.synopsis_text(tx["synopsis"]) if tx.get("synopsis") else "") \
            or tx.get("title") or ""
        if t:
            out[p] = t
    return out


# Bills ALISON leaves at the governor's desk (no Act number, no governor's line), settled by hand from other official
# records into states/al/light_outcomes_<session>.json (states/light_settle.py's kept()): HB 366 of 2020 (ALISON's own
# status "Died in the Basket": a pocket veto), SB 94 of 2021 (the governor's statement: vetoed), HB 134 of 2022 (Act
# 2022-222, the Retirement Systems of Alabama's copy), HB 227 of 2016 and SB 392 of 2018 (died on the governor's executive
# amendment: one house never voted on it). Two stay at the desk (SB 377 of 2018, SB 323 of 2022): the Secretary of State's
# act records couldn't be read from here (states/al/NOTES.md, notes/todo.md).
from states import light_settle as _LS
settle = _LS.kept("al")
