#!/usr/bin/env python3
"""Vermont governor's veto letters, from the House and Senate Calendars on legislature.vermont.gov (robots.txt: Crawl-delay
30, /Documents/ allowed). When a veto comes back, the house where the bill started puts it on its Notice Calendar, which
prints the letter: "GOVERNOR'S VETO / H. 91 / ... The text of the communication from His Excellency, the Governor, whereby
he vetoed and returned unsigned House Bill No. H. 91 to the House is as follows: / June 11, 2025 / The Honorable ... /
Dear Ms. Wrask: / Pursuant to Chapter II, Section 11 of the Vermont Constitution, I'm returning H.91, ..., without my
signature. / [the reasons] / Sincerely, /s/ Philip B. Scott". Calendars are text PDFs, one a day a house:
/Documents/2026/Docs/CALENDAR/hc250613.pdf (the House's, June 13, 2025, biennium 2025-26) and sc250613.pdf (the Senate's).

Which calendar: the bill's history from the Legislature's API (states/vt/fetch_api.py: data/vt/api/<biennium>/bills/
<H.91>.json) names it ("On Notice Calendar", chamber House, 6/13/2025; else the Action Calendar). A veto that came after
the Legislature adjourned with no veto session (H.710, H.817, S.190, S.230 of 2026) has no calendar until the next
session takes it up; its letter is then read from that calendar.

fetch() reads each calendar a vetoed bill names, once, one request every 30 seconds within --minutes, keeping the
pages' text in data/vt/vetoes/<biennium>/<hc250613>.txt (a calendar that isn't posted yet, a 404, is asked again a week
later). messages(biennium) reads them: {"H91": {"text", "day", "url"}}: the reasons only.

Until a calendar prints it, the governor's own copy (governor.vermont.gov; robots.txt "User-agent: *" allows all but
Drupal's paths, checked 2026-12-07): the press release of the veto's day, /press-release/action-taken-governor-phil-
scott-legislation-june-17-2026 (the day from the API's "Vetoed by Governor on [June 17, 2026]"), and the year's list,
/governor-scotts-blog/action-taken-governor-scott-bills-during-2026legislative-session (2025's has a hyphen before
"legislative"), link "/sites/scott/files/documents/H.710 Veto Letter.pdf". The letter's text is kept as
data/vt/vetoes/<biennium>/gov-H710.txt; a calendar's copy, once there, comes first.

Usage: python3 states/vt/vetoes.py [--minutes 4] [biennium ...]
"""
import glob, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.vt import profile as P

SITE = "https://legislature.vermont.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
API = os.path.join(P.DATA, "api")
FOLDER = os.path.join(P.DATA, "vetoes")
GAP = 30.5


def _mdy(s):
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def vetoed(biennium):
    """{"H91": [(calendar file name, day)]}: each vetoed bill's calendars that carry the veto, the Notice Calendar first."""
    out = {}
    for f in glob.glob(os.path.join(API, str(biennium), "bills", "*.json")):
        try:
            hist = (json.load(open(f, encoding="utf-8")).get("bill") or {}).get("StatusHistory") or []
        except (OSError, ValueError):
            continue
        if not any(re.search(r"vetoed", h.get("FullStatus") or "", re.I) for h in hist):
            continue
        cals = []
        for kind in ("Notice", "Action"):
            for h in hist:
                if kind in (h.get("Location") or "") and "Calendar" in (h.get("Location") or "") \
                        and re.search(r"veto", h.get("FullStatus") or "", re.I):
                    day = _mdy(h.get("StatusDate"))
                    name = ("hc" if h.get("Chamber") == "House" else "sc") + (day[2:4] + day[5:7] + day[8:10] if day else "")
                    if day and (name, day) not in cals:
                        cals.append((name, day))
        bill = os.path.basename(f)[:-5].replace(".", "")
        out[bill] = cals
    return out


def _path(biennium, name):
    return os.path.join(FOLDER, str(biennium), f"{name}.txt")


def _state(biennium):
    try:
        return json.load(open(os.path.join(FOLDER, str(biennium), "state.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(biennium, st):
    os.makedirs(os.path.join(FOLDER, str(biennium)), exist_ok=True)
    with open(os.path.join(FOLDER, str(biennium), "state.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, indent=0, sort_keys=True)


_LAST = [time.time()]  # (the script before in the job may have just asked: the crawl delay counts from the start)


def _get(url, gap=GAP):
    wait = _LAST[0] + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _LAST[0] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429, 503):
            raise RuntimeError(f"HTTP {e.code}")
        return 404 if e.code == 404 else None
    except (urllib.error.URLError, OSError):
        return None


def _text(pdf):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        try:
            return subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f.name, "-"], capture_output=True,
                                  timeout=300).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            return ""


def fetch(bienniums, minutes=4, today=None):
    today = today or date.today()
    stop = time.time() + minutes * 60
    got = 0
    try:
        for bien in sorted(bienniums, reverse=True):
            have = messages(bien)
            st = _state(bien)
            for bill, cals in sorted(vetoed(bien).items()):
                if bill in have:
                    continue
                for name, day in cals:
                    if os.path.exists(_path(bien, name)):
                        continue
                    if st.get(name) and st[name] > (today - timedelta(days=7)).isoformat():
                        continue
                    if time.time() > stop:
                        raise TimeoutError
                    body = _get(f"{SITE}/Documents/{bien}/Docs/CALENDAR/{name}.pdf")
                    if isinstance(body, bytes) and body[:5] == b"%PDF-":
                        txt = _text(body)
                        if txt:
                            os.makedirs(os.path.join(FOLDER, str(bien)), exist_ok=True)
                            with open(_path(bien, name) + ".tmp", "w", encoding="utf-8") as f:
                                f.write(txt)
                            os.replace(_path(bien, name) + ".tmp", _path(bien, name))
                            got += 1
                            if bill in _from_file(bien, name):
                                break
                            continue
                    if body == 404:
                        st[name] = today.isoformat()
                        _save_state(bien, st)
            got += _governor(bien, today, stop)
    except TimeoutError:
        pass
    except RuntimeError as e:
        print(f"veto letters: {e}; stopping for this run", flush=True)
    print(f"veto letters: {got} calendars read", flush=True)


GOV = "https://governor.vermont.gov"
_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
           "december"]


def veto_days(biennium):
    """{"H710": "2026-06-17"}: the day each bill was vetoed, from the API's "Vetoed by Governor on [June 17, 2026]"."""
    out = {}
    for f in glob.glob(os.path.join(API, str(biennium), "bills", "*.json")):
        try:
            hist = (json.load(open(f, encoding="utf-8")).get("bill") or {}).get("StatusHistory") or []
        except (OSError, ValueError):
            continue
        for h in hist:
            m = re.search(r"(?:Vetoed by Governor|Governor vetoed bill)(?: on)? \[?([A-Z][a-z]+ \d{1,2}, \d{4})", h.get("FullStatus") or "")
            if m:
                try:
                    out[os.path.basename(f)[:-5].replace(".", "")] = datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat()
                except ValueError:
                    pass
                break
    return out


def _letter_links(page):
    """{"H710": url} for the veto letters a governor's page links ("/sites/scott/files/documents/H.710 Veto Letter.pdf",
    sometimes inside an Outlook safelink)."""
    import html as H
    from urllib.parse import quote, unquote
    out = {}
    for h in re.findall(r'href="([^"]+)"', page.decode("utf-8", "replace")):
        h = H.unescape(h)
        m = re.search(r"[?&]url=([^&]+)", h)
        if m and "safelinks" in h:
            h = unquote(m.group(1))
        h = unquote(h)
        m = re.search(r"/sites/scott/files/documents/([^/]*?\b([HS])\.?\s?(\d+)[^/]*\.pdf)$", h, re.I)
        if m and re.search(r"veto", m.group(1), re.I):
            out.setdefault(f"{m.group(2).upper()}{int(m.group(3))}",
                           GOV + "/sites/scott/files/documents/" + quote(m.group(1)))
    return out


def _governor(bien, today, stop):
    """The governor's copies of the letters no calendar has printed yet: data/vt/vetoes/<biennium>/gov-H710.txt."""
    have = messages(bien)
    days = veto_days(bien)
    todo = {b: d for b, d in days.items() if b not in have and b in vetoed(bien)
            and not os.path.exists(_path(bien, f"gov-{b}"))}
    if not todo:
        return 0
    st = _state(bien)
    got, links, pages = 0, {}, []
    for b, d in sorted(todo.items()):
        if st.get(f"gov-{b}", "") > (today - timedelta(days=7)).isoformat():
            continue
        y, mo, dd = d.split("-")
        pages.append(f"{GOV}/press-release/action-taken-governor-phil-scott-legislation-{_MONTHS[int(mo) - 1]}-{int(dd)}-{y}")
        pages += [f"{GOV}/governor-scotts-blog/action-taken-governor-scott-bills-during-{y}{sep}legislative-session"
                  for sep in ("-", "")]
    for url in dict.fromkeys(pages):
        if time.time() > stop:
            raise TimeoutError
        body = _get(url, gap=3)
        if isinstance(body, bytes):
            for b, u in _letter_links(body).items():
                links.setdefault(b, u)
    for b in sorted(todo):
        if st.get(f"gov-{b}", "") > (today - timedelta(days=7)).isoformat():
            continue
        if b not in links:
            st[f"gov-{b}"] = today.isoformat()
            continue
        if time.time() > stop:
            raise TimeoutError
        pdf = _get(links[b], gap=3)
        txt = _text(pdf) if isinstance(pdf, bytes) and pdf[:5] == b"%PDF-" else ""
        if txt and _gov_letter(txt):
            os.makedirs(os.path.join(FOLDER, str(bien)), exist_ok=True)
            with open(_path(bien, f"gov-{b}") + ".tmp", "w", encoding="utf-8") as f:
                f.write(links[b] + "\n" + txt)
            os.replace(_path(bien, f"gov-{b}") + ".tmp", _path(bien, f"gov-{b}"))
            got += 1
        else:
            st[f"gov-{b}"] = today.isoformat()
    _save_state(bien, st)
    return got


def _gov_letter(txt):
    """(day, [paragraphs]) from the governor's PDF of a letter, or None: "Dear Ms. Wrask:" to "Sincerely,", less the
    letterhead's foot ("109 STATE STREET ♦ ...") and the second page's head ("The Honorable ..." / the date / "Page Two")."""
    flat = [ln.strip() for ln in txt.replace("\f", "\n").split("\n")]
    flat = [t for t in flat if "♦" not in t and not re.fullmatch(r"Page (?:Two|Three|Four|\d+)|-\s*\d+\s*-", t)]
    s = next((j for j, t in enumerate(flat) if re.match(r"Dear .{2,60}:$", t)), None)
    if s is None:
        return None
    e = next((j for j in range(s, len(flat)) if re.match(r"Sincerely,?$", flat[j])), None)
    if e is None:
        return None
    day = ""
    for t in flat[:s]:
        mm = re.fullmatch(r"([A-Z][a-z]+ \d{1,2}, \d{4})", t)
        if mm:
            day = datetime.strptime(mm.group(1), "%B %d, %Y").date().isoformat()
            break
    body = flat[s + 1:e]
    # The second page's head: "The Honorable John Bloomer" and the letter's date, just before "Page Two" (dropped above).
    body = [t for i, t in enumerate(body) if not (re.match(r"The Honorable ", t) or (day and t == datetime.fromisoformat(day).strftime("%B %-d, %Y")))]
    paras = [re.sub(r"(\w)- (\w)", r"\1-\2", p) for p in L.wrapped(body)]
    return (day, paras) if paras else None


_BILL = re.compile(r"vetoed and returned unsigned\s+(?:(?:House|Senate) Bill No\.\s*)?([HS])\.\s*(\d+)", re.I)


def _from_file(bien, name):
    """{"H91": (day, [paragraphs])} from one calendar's text."""
    try:
        txt = open(_path(bien, name), encoding="utf-8").read()
    except OSError:
        return {}
    lines = [ln for ln in txt.replace("\f", "\n").split("\n")
             if not re.fullmatch(r"\s*-\s*\d+\s*-\s*", ln)]
    flat = [ln.strip() for ln in lines]
    starts, pos = [], 0
    for t in flat:
        starts.append(pos)
        pos += len(t) + 1
    joined = "\n".join(flat)
    out = {}
    found = list(_BILL.finditer(joined))
    line_of = lambda at: max(i for i, p0 in enumerate(starts) if p0 <= at)
    for n, m in enumerate(found):
        k = line_of(m.end() - 1)
        # (The letter belongs to this bill only if it comes before the next bill's: H.305 of 2023's calendar entry
        # has none of its own.)
        nxt = line_of(found[n + 1].start()) if n + 1 < len(found) else len(flat)
        bill = f"{m.group(1).upper()}{int(m.group(2))}"
        if bill in out:
            continue
        s = next((j for j in range(k, min(k + 30, nxt)) if re.match(r"Dear .{2,60}:$", flat[j])), None)
        if s is None:
            continue
        e = next((j for j in range(s, min(s + 200, len(flat))) if re.match(r"Sincerely,?$", flat[j])), None)
        if e is None:
            continue
        day = ""
        for t in flat[k:s]:
            mm = re.fullmatch(r"([A-Z][a-z]+ \d{1,2}, \d{4})", t)
            if mm:
                day = datetime.strptime(mm.group(1), "%B %d, %Y").date().isoformat()
        paras = [re.sub(r"(\w)- (\w)", r"\1-\2", p) for p in L.wrapped(flat[s + 1:e])]
        # A letter that names another bill in its opening: the House Calendar of June 20, 2023 printed H.509's letter
        # under H.305 (H.509's own entry has it too). Not this bill's.
        said = re.search(r"\breturning\s+([HS])\.\s?(\d+)", paras[0] if paras else "")
        if said and f"{said.group(1)}{int(said.group(2))}" != bill:
            continue
        out[bill] = (day, paras)
    return out


_OPEN = re.compile(r"^Pursuant to Chapter II, Section 11 of the Vermont Constitution, I(?:\u2019|')?(?:m| am) returning .{0,400}?"
                   r"without my signature(?: because of (?:my|the) objections described (?:herein|below))?\s*[.:]\s*|"
                   # (2026's: "I'm returning unsigned and without my approval, in the time permitted by the
                   # Constitution, H.674, An act relating to the creation of the Vermont Sister State Program.")
                   r"^Pursuant to Chapter II, Section 11 of the Vermont Constitution, I(?:’|')?(?:m| am) returning "
                   r"unsigned and without my approval,[^.]{0,80}?[HS]\.\s?\d+, An act [^.]{0,300}\.\s*")
_CLOSE = re.compile(r"\s*(?:For (?:all )?(?:these|this|the above) reasons?,? )?I(?:\u2019|')?(?:m| am) returning this "
                    r"(?:legislation|bill) without my signature(?: pursuant to Chapter II, Section 11 of the Vermont Constitution)?\.$")


def reasons(paras):
    """The letter less its formulas: "Pursuant to Chapter II, Section 11 of the Vermont Constitution, I'm returning H.91,
    An act relating to ..., without my signature." and "For these reasons, I'm returning this legislation without my
    signature pursuant to ..."."""
    out = []
    for i, p in enumerate(paras):
        if i == 0:
            p = _OPEN.sub("", p)
        p = _CLOSE.sub("", p).strip()
        if p:
            out.append(p)
    return out


def messages(biennium):
    out = {}
    folder = os.path.join(FOLDER, str(biennium))
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    for name in names:
        if not name.endswith(".txt") or name.startswith("gov-"):
            continue
        for bill, (day, paras) in _from_file(biennium, name[:-4]).items():
            text = L.cut(reasons(paras))
            if text and bill not in out:
                out[bill] = {"text": text, "day": day,
                             "url": f"{SITE}/Documents/{biennium}/Docs/CALENDAR/{name[:-4]}.pdf"}
    # The governor's own copies, for the letters no calendar has printed yet.
    for name in names:
        bill = name[4:-4]
        if not (name.startswith("gov-") and name.endswith(".txt")) or bill in out:
            continue
        try:
            url, txt = open(os.path.join(folder, name), encoding="utf-8").read().split("\n", 1)
        except (OSError, ValueError):
            continue
        got = _gov_letter(txt)
        text = L.cut(reasons(got[1])) if got else ""
        if text:
            out[bill] = {"text": text, "day": got[0], "url": url}
    return out


if __name__ == "__main__":
    argv = sys.argv[1:]
    minutes = 4
    if "--minutes" in argv:
        i = argv.index("--minutes")
        minutes = float(argv[i + 1])
        del argv[i:i + 2]
    biens = argv or ([b for b in sorted(os.listdir(API)) if b.isdigit()] if os.path.isdir(API) else [])
    fetch(biens, minutes=minutes)
    for b in biens:
        v = vetoed(b)
        ms = messages(b)
        print(b, f"vetoed {len(v)}, with a letter {len(set(v) & set(ms))}, without: {sorted(set(v) - set(ms))}")
        for k, m in sorted(ms.items()):
            print(" ", k, m["day"], len(m["text"]), m["text"][:200].replace("\n", " | "))
