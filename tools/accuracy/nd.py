"""North Dakota: the Legislative Council's bill actions page on ndlegis.gov (/assembly/69-2025/regular/bill-actions/
ba1012.html; a special session's bills under its folder, /special/, /special-2/ from the assembly's sessions.json), one
request a bill (two or three for a special session's bill: the regular page answers 404 first). The download reads the API's whole-assembly files (/api/assembly/69-2025/data/
bills.json, 8 MB), too big for a sample; robots.txt (Drupal's stock one) allows these pages, no crawl delay; the
download goes a second apart. The page's dates have no year ("05/02"): the regular session's are its year (December's
the year before: prefiled bills), a special session's its start's. A line's own date ("Signed by
Governor 05/16") is the step's."""
import html, re, urllib.error

PACE = 2.0
SITE = "https://ndlegis.gov/assembly"
ROUTINE = re.compile(r"^Introduced, first reading|^Request return from|^Returned to|^Signed by (?:Speaker|President)|"
                     r"^Received from|^Committee hearing|^Hearing|^Amendment adopted, placed on calendar$|"
                     r"^Second reading, (?:passed|failed)$|^Rereferred|^Withdrawn from further consideration$", re.I)


def assembly(session):
    y = int(session)
    first = y - (y + 1) % 2
    return f"{66 + (first - 2019) // 2}-{first}", first


_folders = {}


def folders(session, ctx):
    """[(folder, start)]: the regular session first, then the special sessions, newest first (the assembly's
    sessions.json, one small request: "regular", "special", "special-2" ...)."""
    if session not in _folders:
        key, first = assembly(session)
        try:
            d = ctx.json(f"https://ndlegis.gov/api/assembly/{key}/data/sessions.json")
            sp = [(s["folder"], s.get("start") or "") for s in d.get("sessions") or [] if s.get("type") == "Special"]
        except Exception:
            sp = [("special", f"{first + 1}")]
        _folders[session] = [("regular", str(first))] + sp[::-1]
    return _folders[session]


def official(session, num, ctx):
    m = re.match(r"(HB|SB|HCR|SCR)(\d+)$", num)
    if not m:
        return None
    key, first = assembly(session)
    t, url, special, year = None, None, False, first
    for folder, start in folders(session, ctx):
        url = f"{SITE}/{key}/{folder}/bill-actions/ba{m.group(2)}.html"
        try:
            t = ctx.get(url)
            special, year = folder != "regular", int(start[:4]) if folder != "regular" else first
            break
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    if t is None:
        return None
    lines = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        cells = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(cells) < 3 or not re.fullmatch(r"\d\d/\d\d", cells[0]):
            continue
        own = re.search(r"\b(\d\d)/(\d\d)$", cells[2])
        mm, dd = (own.group(1), own.group(2)) if own else cells[0].split("/")
        y = year - 1 if int(mm) == 12 and not special else year
        lines.append([f"{y}-{mm}-{dd}", cells[2]])
    words = " ".join(w for _, w in lines)
    stage = None
    if re.search(r"Signed by Governor|Veto overridden", words, re.I):
        stage = 5
    elif re.search(r"Vetoed by Governor", words, re.I):
        stage = 6
    return {"lines": lines, "stage": stage, "url": url}
