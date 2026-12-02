#!/usr/bin/env python3
"""New Hampshire's House Calendars: which day each one's floor session is (states/floorcal.py; convert.py's
house_floor()).

A House committee's report line in the Docket is dated the committee's vote and names the House Calendar it's printed in
("Committee Report: Ought to Pass  02/12/2025 (Vote 18-0; RC)  HC 14  P. 21"); the floor session it's taken up at is
only in that calendar, a PDF: "The House will meet Thursday, March 6th at 10:00 a.m." (No14 of 2025, posted Friday,
February 28). The Calendars & Journals page (gc.nh.gov/house/calendars_journals/default.aspx; robots.txt bars only
AhrefsBot and asks for an 11-second crawl delay) lists the newest year's calendars in a menu, each with its file name,
which changes style from year to year ("No14 February 28 2025.pdf", "No13aFebruary 21 2025.pdf", "HC 1.pdf"); the PDF is
viewer.aspx?fileName=calendars\\2025\\No14 February 28 2025.pdf. Each run: the page (at most every 6 hours) and each
calendar on it not read yet (at most MAX_PDFS a run), at fetch.py's crawl delay, into data/nh/house_calendars.json
{"2025": {"14": {"file", "day"}}, "_listed": time}. A supplement ("No13a") is read too; its number's day is the first
one found. Never holds the run back.

Usage: python3 states/nh/calendars.py <calendar.pdf> <year>   (prints the day it names)
"""
import json, os, re, subprocess, sys, time, urllib.parse
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.nh import profile as P

PATH = os.path.join(P.DATA, "house_calendars.json")
PAGE = "/house/calendars_journals/default.aspx"
MAX_PDFS = 4
LIST_EVERY = 6 * 3600
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
          "december"]


def session_day(text, year):
    """"The House will meet Thursday, March 6th at 10:00 a.m." -> "2025-03-06", or ""."""
    m = re.search(r"The House will meet(?: in session)?(?: on)?\s+\w+day,?\s+([A-Za-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?",
                  re.sub(r"\s+", " ", text or ""))
    if not m:
        return ""
    mon = next((i + 1 for i, n in enumerate(MONTHS) if n.startswith(m.group(1).lower()[:3])), None)
    try:
        return date(year, mon, int(m.group(2))).isoformat() if mon else ""
    except ValueError:
        return ""


def load():
    try:
        return json.load(open(PATH))
    except (OSError, ValueError):
        return {}


def fetch(rp, request, site, agent):
    have = load()
    if time.time() - have.get("_listed", 0) < LIST_EVERY:
        return
    url = site + PAGE
    if rp is not None and not rp.can_fetch(agent, url):
        return
    body, _ = request(url, "House calendars list")
    if not body:
        return
    page = body.decode("utf-8", "replace")
    year = re.search(r'<option selected="selected" value="(\d{4})"', page)
    if not year:
        return
    year = year.group(1)
    files = re.findall(r'<option[^>]*value="((?:No\s*|HC\s*)(\d+)[a-zA-Z]?[^"]*\.pdf)"', page)
    got = have.setdefault(year, {})
    done = {v.get("file") for v in got.values()} | set(have.get("_read", {}).get(year, []))
    n = 0
    for name, num in files:
        if name in done or n >= MAX_PDFS:
            continue
        pdf = f"{site}/house/calendars_journals/viewer.aspx?fileName=" + urllib.parse.quote(f"calendars\\{year}\\{name}")
        b, _ = request(pdf, f"House calendar {name}")
        n += 1
        if not b or b[:5] != b"%PDF-":
            continue
        text = subprocess.run(["pdftotext", "-layout", "-", "-"], input=b, capture_output=True).stdout.decode("utf-8", "replace")
        day = session_day(text, int(year))
        have.setdefault("_read", {}).setdefault(year, []).append(name)
        if day and str(int(num)) not in got:
            got[str(int(num))] = {"file": name, "day": day}
    if n < MAX_PDFS:  # (the whole list was gone through: not again for LIST_EVERY)
        have["_listed"] = time.time()
    json.dump(have, open(PATH + ".tmp", "w"), indent=0, sort_keys=True)
    os.replace(PATH + ".tmp", PATH)
    print(f"House calendars: {n} read; {sum(len(v) for k, v in have.items() if not k.startswith('_'))} days known", flush=True)


if __name__ == "__main__":
    t = subprocess.run(["pdftotext", "-layout", sys.argv[1], "-"], capture_output=True, text=True).stdout
    print(session_day(t, int(sys.argv[2])))
