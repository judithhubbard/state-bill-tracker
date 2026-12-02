#!/usr/bin/env python3
"""The governor's veto explanations for Virginia's vetoed bills, into data/va/vetoes_<session>.json
({"HB46": {"text": the reasons, "source": "dls" | "lis"}}), read by convert.py's veto_memos().

Sources (both robots.txt-free or allowing all; read 2026-12-02):
- The Division of Legislative Services' yearly "Governor's Amendments and Vetoes" (dls.virginia.gov/pubs/vetoes/
  Vetoes<year>.pdf, listed on dls.virginia.gov/pubs_vetoes.html): written for the reconvened session in April, so it has
  every veto made by then (2023: 3 of 6; 2024: 153 of 154; 2025: 157 of 163; 2026: 8 of 22), each under "HB 86. <title>.
  The enrolled bill ... The Governor's veto explanation states:" and the letter in quotes. Twins have an entry each.
  Read weekly from February through June of its year (it's posted in late March or April), then once if still missing.
- The legacy LIS's per-bill document "Governor's veto explanation" (legacylis.virginia.gov/cgi-bin/legp604.exe?
  241+amd+HB46AG; robots.txt "User-agent: *" with nothing disallowed): the vetoes after the reconvened session, but only
  for sessions the legacy LIS still posts (2023 and 2024; 2025's answers "Posting in progress", and 2026 isn't there).
  Each read once, 2 seconds apart; a page that isn't there is asked again weekly.
The vetoes of May 2025 and 2026 (6 and 14) have no allowed source: the governor's own site blocks automated readers, and
the new LIS's documents are found only through its API, whose key is for personal use (states/va/NOTES.md).

Only the reasons are kept: the formal opening paragraph ("Pursuant to Article V, Section 6, of the Constitution of
Virginia, I veto House Bill 46, which relates to ...") and the closing "Accordingly, I veto this bill." are left out
(the opening is kept, without its formula, when it's all there is).
Usage: python3 states/va/vetoes.py [--pages N] [session ...]   (default: the shared window's sessions through this year)
"""
import csv, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.va import profile as P
from states import window as W

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
DLS = "https://dls.virginia.gov/pubs/vetoes/Vetoes{year}.pdf"
LIS = "https://legacylis.virginia.gov/cgi-bin/legp604.exe?{yy}1+amd+{bill}AG"
LEGACY_SESSIONS = (2023, 2024)  # the legacy LIS posts these; later ones are only on the new LIS
WEEK = 7 * 86400


def path(session):
    return os.path.join(P.DATA, f"vetoes_{session}.json")


def load(session):
    try:
        return json.load(open(path(session), encoding="utf-8"))
    except (OSError, ValueError):
        return {"bills": {}, "checked": {}}


def save(session, data):
    with open(path(session) + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(path(session) + ".tmp", path(session))


def get(url):
    """The page's bytes, or None (not there, or the site down: tried again later)."""
    time.sleep(2)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=90) as r:
            return r.read()
    except Exception as e:  # noqa: BLE001
        print(f"  {url}: {e}", file=sys.stderr)
        return None


# ---- Reading the texts

def reasons(paras):
    """The letter's paragraphs -> its reasons: without the formal opening and closing."""
    paras = [re.sub(r"\s+", " ", p.replace("\xa0", " ").replace("�", "")).strip() for p in paras]
    paras = [re.sub(r"\s*Accordingly,? I (?:hereby )?veto (?:this|these) bills?\.?$", "", p) for p in paras]
    paras = [p for p in paras if p]
    paras = [p for p in paras if not re.fullmatch(r"Accordingly,? I (?:hereby )?veto (?:this|these) bills?\.?", p, re.I)]
    if paras and re.match(r"Pursuant to Article ?V,? Section 6", paras[0], re.I):
        if len(paras) > 1:
            paras = paras[1:]
        else:
            paras[0] = re.sub(r"^Pursuant to Article ?V,? Section 6,? of the Constitution of Virginia,?\s*", "", paras[0], flags=re.I)
            paras[0] = paras[0][:1].upper() + paras[0][1:]
    return "\n".join(paras)


def pdf_paragraphs(text):
    """pdftotext's wrapped lines -> paragraphs: a line ending a sentence well short of the column ends one."""
    out, cur = [], []
    for line in text.split("\n"):
        line = line.rstrip()
        if not line.strip():
            continue
        if cur and re.match(r"\s*Accordingly,? I (?:hereby )?veto", line):
            out.append(" ".join(cur))
            cur = []
        cur.append(line.strip())
        if re.search(r"[.:;?!\"”]$", line) and len(line) < 85:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    # Words split at a line's end ("long-\nterm" was "longterm" in the text already; "nonpresi-\ndential" isn't).
    return [re.sub(r"(\w)- (?=[a-z])", r"\1", p) for p in out]


def read_pdf(pdf):
    """{"HB1": reasons} from the DLS publication's "Governor's Vetoes" part."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        text = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    text = text.replace("\f", "\n")
    text = re.sub(r"\n\s*\d{1,3}\s*\n", "\n", text)  # page numbers
    start = text.find("Governor's Vetoes")
    if start < 0:
        start = text.find("Governor’s Vetoes")
    if start < 0:
        return {}
    end = text.find("Bills Returned by the Governor", start)
    part = text[start:end if end > 0 else None]
    # Each entry opens "HB 86. Mattress Stewardship Program; ..." at a line's start; "HB 819. The Governor's ..." or a
    # line beginning with a bill named mid-sentence isn't one (an entry always summarizes "The enrolled bill").
    entries, cur = [], None
    for line in part.split("\n"):
        m = re.match(r"(HB|SB) (\d+)\. (?!The Governor)", line)
        if m:
            cur = [m.group(1) + m.group(2), [line]]
            entries.append(cur)
        elif cur:
            cur[1].append(line)
    out = {}
    for bill, lines in entries:
        body = "\n".join(lines)
        m = re.search(r"veto\s+explanation\s+states?:\s*[\"“](.*)[\"”]\s*(?:\n\s*)?(?:Contact:|$)", body, re.S)
        if not m:
            m = re.search(r"veto\s+explanation\s+states?:\s*[\"“](.*)", body, re.S)
        if not m:
            continue
        letter = re.split(r"\nContact:", m.group(1))[0].rstrip().rstrip("\"”")
        text_ = reasons(pdf_paragraphs(letter))
        if len(text_) > 40 and bill not in out:
            out[bill] = text_
    return out


def read_lis(page):
    """The legacy LIS's "GOVERNOR'S VETO" document -> reasons, or "" (none posted)."""
    html_ = page.decode("cp1252", "replace")
    if "GOVERNOR'S VETO" not in html_:
        return ""
    body = html_.split("GOVERNOR'S VETO", 1)[1]
    import html as H
    paras = []
    for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", body):
        p = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", p)).replace("\xa0", " ")).strip()
        # The letter ends at "Accordingly, I veto this bill."; after a veto of a bill whose amendments were refused
        # (HB 173 of 2024) the document goes on with the earlier "GOVERNOR'S RECOMMENDATION", not part of it.
        if re.fullmatch(r"[A-Z'’ ]{6,}", p):
            break
        paras.append(p)
        if re.match(r"Accordingly,? I (?:hereby )?veto", p):
            break
    return reasons(paras)


# ---- Which bills were vetoed

def vetoed(session):
    """The session's vetoed bills, from HISTORY.CSV ("Vetoed by Governor"; 2023's legacy file "G Vetoed by Governor")."""
    f = os.path.join(P.DATA, f"{session}1", "HISTORY.CSV")
    out = set()
    try:
        raw = open(f, "rb").read()
    except OSError:
        return out
    for enc in ("utf-8", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    for row in csv.reader(text.splitlines()):
        if len(row) > 2 and re.search(r"\bVetoed by Governor\b", row[2], re.I):
            m = re.match(r"([HS]B)0*(\d+)$", row[0].strip())
            if m:
                out.add(m.group(1) + m.group(2))
    return out


def one(session, today=None, pages=200):
    """One session's explanations; at most `pages` legacy LIS pages a run."""
    today = today or date.today()
    data = load(session)
    bills, checked = data.setdefault("bills", {}), data.setdefault("checked", {})
    now = time.time()
    changed = False
    # The DLS publication: weekly through June of its year, then only while it's missing.
    last = checked.get("dls", 0)
    due = not checked.get("dls_final") and (today.year > session or today.month >= 2)
    if due and now - last > WEEK:
        pdf = get(DLS.format(year=session))
        checked["dls"] = now
        changed = True
        if pdf and pdf[:4] == b"%PDF":
            got = read_pdf(pdf)
            for b, t in got.items():
                if bills.get(b, {}).get("source") != "lis":
                    bills[b] = {"text": t, "source": "dls"}
            if today.year > session or today.month > 6:
                checked["dls_final"] = True
            print(f"{session}: the DLS publication has {len(got)} veto explanations")
    # The legacy LIS, once a bill: the vetoes the publication doesn't have.
    if session in LEGACY_SESSIONS:
        for b in sorted(vetoed(session) - set(bills)):
            if now - checked.get(b, 0) < WEEK:
                continue
            if pages <= 0:
                break
            pages -= 1
            page = get(LIS.format(yy=str(session)[2:], bill=b))
            checked[b] = now
            changed = True
            text_ = read_lis(page) if page else ""
            if len(text_) > 40:
                bills[b] = {"text": text_, "source": "lis"}
                print(f"{session} {b}: the legacy LIS's veto explanation")
    if changed:
        save(session, data)
    miss = sorted(vetoed(session) - set(bills))
    print(f"{session}: {len(bills)} veto explanations; vetoed without one: {len(miss)}" + (f" ({' '.join(miss[:30])})" if miss else ""))


def main(sessions, pages=200):
    for s in sessions:
        try:
            one(s, pages=pages)
        except Exception as e:  # noqa: BLE001 (never holds the run back; the last copy stays)
            print(f"{s}: veto explanations not refreshed ({type(e).__name__}: {e})", file=sys.stderr)


if __name__ == "__main__":
    args = sys.argv[1:]
    pages = 200
    if "--pages" in args:  # at most this many legacy LIS pages a session (a test from a home computer: a few)
        i = args.index("--pages")
        pages = int(args[i + 1])
        del args[i:i + 2]
    main([int(a) for a in args] or list(range(W.first_year(), date.today().year + 1)), pages)
