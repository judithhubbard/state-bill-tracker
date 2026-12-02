#!/usr/bin/env python3
"""North Dakota governor's veto messages, from the Session Laws' "Vetoed Measures" (ndlegis.gov; robots.txt bars only
Drupal's own paths): one text PDF a Legislative Assembly, /assembly/69-2025/session-laws/documents/VETOM.pdf (2023's
named vetom.pdf), published months after the session with the rest of the Session Laws. Each vetoed measure is a
chapter: "CHAPTER 598 / SENATE BILL NO. 2261 / (sponsors) / AN ACT ... / VETO / March 21, 2025 / The Honorable ... /
Re: Senate Bill 2261 / Dear President Strinden: / Pursuant to Article V, Section 9 of the North Dakota Constitution, I have
vetoed Senate Bill 2261 and return it to the Senate. / [the reasons] / For the reasons stated above, Senate Bill 2261 is
vetoed. / Sincerely, / Kelly Armstrong", then the bill's text. Item vetoes of appropriation bills (laws) are chapters
too ("Re: Section 12 of House Bill 1003", "I have signed House Bill 1003 ... I also have vetoed Section 12"). Vetoes the
Assembly overrode aren't in it (their chapters are laws).

fetch() asks for the file from each Assembly's first May on, weekly until it's there, then monthly (If-Modified-Since)
for two years, and keeps its text in data/nd/<year>/vetom.txt. messages(year) reads it: {"SB2261": {"text", "day",
"item"}}: the letter's reasons (the opening and closing formulas left out).

Usage: python3 states/nd/vetoes.py [year ...]
"""
import json, os, re, subprocess, sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.nd import profile as P

SITE = "https://ndlegis.gov"
NAMES = ("VETOM.pdf", "vetom.pdf")


def _path(year, name):
    return os.path.join(P.DATA, str(year), name)


def fetch(found, request, gone, not_modified, today=None):
    """found: fetch.py's assemblies(); request: fetch.py's request() (its pace and refusals)."""
    today = today or date.today()
    for a in found:
        year = a["year"]
        if today < date(year, 5, 1) or not os.path.isdir(os.path.join(P.DATA, str(year))):
            continue
        sp = _path(year, "vetom.json")
        try:
            st = json.load(open(sp, encoding="utf-8"))
        except (OSError, ValueError):
            st = {}
        have = os.path.exists(_path(year, "vetom.txt"))
        if have and today > date(year + 2, 6, 30):
            continue
        if st.get("checked") and st["checked"] > (today - timedelta(days=30 if have else 7)).isoformat():
            continue
        names = [st["name"]] if st.get("name") else NAMES
        for name in names:
            body, modified = request(f"{SITE}/assembly/{a['key']}/session-laws/documents/{name}", f"{year} vetoed measures",
                                     since=st.get("modified") if have else None)
            if body is gone or body is None:
                continue
            st["checked"] = today.isoformat()
            if body is not_modified:
                break
            if isinstance(body, bytes) and body[:5] == b"%PDF-":
                txt = L.pdf_text(body)
                if len(txt) > 500:
                    with open(_path(year, "vetom.txt") + ".tmp", "w", encoding="utf-8") as f:
                        f.write(txt)
                    os.replace(_path(year, "vetom.txt") + ".tmp", _path(year, "vetom.txt"))
                    st.update(name=name, modified=modified or "")
                    print(f"{year} vetoed measures: {len(chapters(txt))} messages", flush=True)
            break
        else:
            st["checked"] = today.isoformat()  # not published yet
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(st, f)


_HEADER = re.compile(r"^\s*(?:Vetoed Measures\s+Chapter \d+|Chapter \d+\s+Vetoed Measures)\s*$")


def chapters(txt):
    """The file's text -> [(bill, [letter lines])], each letter from "Dear ...:" to "Sincerely,"."""
    # Pages joined without their running heads; a page that ends mid-sentence runs on into the next.
    pages = []
    for page in txt.split("\f"):
        lines = page.split("\n")
        while lines and (not lines[0].strip() or _HEADER.match(lines[0])):
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        if pages and pages[-1] and re.search(r"[.:!?\"”]$", pages[-1][-1].strip()):
            pages[-1].append("")
        pages.append(lines)
    lines = [ln for p in pages for ln in p if not _HEADER.match(ln)]
    out, i = [], 0
    heads = [k for k, ln in enumerate(lines) if re.fullmatch(r"\s*CHAPTER \d+\s*", ln)]
    for n, k in enumerate(heads):
        block = lines[k:heads[n + 1] if n + 1 < len(heads) else len(lines)]
        m = next((re.search(r"\b(HOUSE|SENATE) (BILL|CONCURRENT RESOLUTION) NO\. (\d+)", ln) for ln in block[:6]
                  if re.search(r"\b(HOUSE|SENATE) (BILL|CONCURRENT RESOLUTION) NO\. \d+", ln)), None)
        if not m:
            continue
        bill = f"{m.group(1)[0]}{'B' if m.group(2) == 'BILL' else 'CR'}{m.group(3)}"
        try:
            s = next(j for j, ln in enumerate(block) if re.match(r"\s*Dear .{2,80}:\s*$", ln))
            e = next(j for j in range(s, len(block)) if re.match(r"\s*Sincerely,?\s*$", block[j]))
        except StopIteration:
            continue
        day = ""
        veto = next((j for j, ln in enumerate(block[:s]) if ln.strip() == "VETO"), None)
        for ln in block[(veto or 0):s]:
            mm = re.match(r"\s*([A-Z][a-z]+ \d{1,2}, \d{4})\s*$", ln)
            if mm:
                day = datetime.strptime(mm.group(1), "%B %d, %Y").date().isoformat()
                break
        out.append((bill, day, block[s + 1:e]))
    return out


_DROP = re.compile(r"^(?:Pursuant to Article V, Section 9\b.*|For (?:the|these) reasons? (?:stated|said|set forth|given)?"
                   r"(?: above)?,? .{0,80}\b(?:is|are) (?:hereby )?vetoed\.)$", re.I)


def messages(year):
    try:
        txt = open(_path(year, "vetom.txt"), encoding="utf-8").read()
    except OSError:
        return {}
    out = {}
    for bill, day, lines in chapters(txt):
        paras = L.wrapped(lines)
        n = re.search(r"\d+", bill).group(0)
        item = bool(re.search(rf"\bI have signed (?:House|Senate) Bill {n}\b", " ".join(paras[:2])))
        # (Item headings, "Section 30." on a line of its own, or run into the paragraph: "Section 7 Section 7 of ...".)
        paras = [re.sub(r"^(Section \d+) (?=\1\b)", "", p) for p in paras]
        body = [p for p in paras if not _DROP.match(p) and not re.fullmatch(r"Section \d+\.?", p)]
        text = L.cut(body)
        if text:
            out[bill] = {"text": text, "day": day, "item": item}
    return out


if __name__ == "__main__":
    for y in [int(a) for a in sys.argv[1:]] or [2023, 2025]:
        for b, m in sorted(messages(y).items()):
            print(y, b, m["day"], "item" if m["item"] else "", len(m["text"]), m["text"][:250].replace("\n", " | "))
