#!/usr/bin/env python3
"""Legislators' photos, for the states whose own files have none: data/<state>/photos.json.

A legislator's page shows the photo in their contacts ("image") when the state's own files give one (NJ, CA, TX ...).
For the rest this fills in a web address from:
- the states: Open States' people data (public domain), from its people repository on GitHub (openstates_people.py),
  whose `image` is usually the legislature's own photo. Only photos on official sites are kept (`official()`: the
  legislature's, the government's, a caucus's; and Wikimedia Commons): Open States also links news sites' photos, campaign
  sites and Google's image-search thumbnails, which aren't ours to show.
- Congress: the unitedstates/images project (public domain; the Government Publishing Office's member photos), by
  bioguide id, which Congress's contacts carry ("id"). Congress.gov's own photos answer 403 to programs.
- Ballotpedia (approved by the owner 2026-11-22): Open States links about 400 members' photos to Ballotpedia's
  thumbnails (s3.amazonaws.com/ballotpedia-api4/files/thumbs/200/300/..., cdn.ballotpedia.org), kept only when there's
  no official one (the legislature's own address, `PATTERNS`, wins; so do the contacts' own). Ballotpedia asks that its
  person photos be reused only non-commercially, with credit: they're linked, never copied (`ballotpedia()`), and the
  page's "About this data" names them. Since 2026-12-19 (the owner, before a paid tier) a Ballotpedia photo counts as
  missing (`not_official()`): the member's own page and Wikidata/Commons are tried for it too, and replace it when found;
  each run prints "Ballotpedia photos left".
Photos are linked, not copied (as NJ's and the other states' own are), except heavy ones: a photo over HEAVY (500 KB;
Georgia's and the Oklahoma Senate's are 5-10 MB originals) is downloaded once, made 240 pixels wide (JPEG, `shrink()`),
and kept in data/<state>/photos/<hash>.jpg (the state's cache); photos.json's "small" names it, and build_data.py
copies it to the site's /assets/photos/, which browsers keep for good. The name is a hash of the address and the
original's size, so a changed photo gets a new name. Ballotpedia's are never copied (and are 200x300 anyway).

It runs after each state's download (download.yml's "Add photos" step, every run): the matching is quick, and the source
file is downloaded again only when the copy is a week old (kept in the state's folder, so in its cache). photos.json is
rewritten only when it changes. build_data.py's legislators() reads it (`image_of()`); test/data_check.py counts how many
current members have a photo either way.

- The legislature's own pages (2026-11-22), preferred to Open States' when they answer with an image: an address built
  from the seat or the state's own member data (`PATTERNS`: Louisiana by seat, New Hampshire's senators by district and
  House members by the picture number its CommitteeMembers.txt gives each PersonID, Florida's House by MemberId), or read
  from one roster page that lists every member with a photo (`ROSTERS`, read weekly into photos_roster.json: the Oklahoma
  House's /representatives, the Florida Senate's /Senators/). Added 2026-12-03: Arkansas (the photo id from
  LegislativeMembers.txt), New Mexico (by sponsor code) and Indiana (the API's portraits,
  with its key, shown only as small copies: `API_PHOTOS`) as patterns; Hawaii's data.capitol.hawaii.gov list and Idaho's
  membership pages as rosters whose seats may have changed hands ([url, name]: used only for the member of that name);
  Delaware's caucus pages (fetch.py's caucus.json) as a roster read from the state's own download (`LOCAL_ROSTERS`).
  Connecticut's from its four caucuses' sites (2026-12-10; the Legislature's own, /legpics/, are barred by its robots.txt).
  The same day, for the states with the most members missing: the caucuses' sites in Colorado, Tennessee, Maine (the
  Senate), Michigan (the House) and Indiana (the Senate), and the chambers' own lists in Missouri (the Senate), Nevada,
  New Hampshire (the Senate, by district but named) and West Virginia (rosters, for January); patterns for Alaska, Georgia, North
  Carolina, Massachusetts and Wisconsin. In the `FILL` states a roster or pattern photo only fills a gap: an official
  one from Open States that still answers stays.
- The member's own official page (2026-12-10, `PAGES`, `member_pages()`), for members still without one: Colorado's House
  Democrats, Kansas, Kentucky, North Dakota, New Hampshire's House, Oregon, Rhode Island, Texas and Vermont. One page a
  member, at the Crawl-delay, 100 seconds a run, kept in photos_pages.json a month ("none" two weeks); taken only when
  the page names the member.
Every request respects the host's robots.txt (`allowed()`, 2026-11-22): a photo under a path it disallows is never asked
for, checked or copied (Colorado's /rails/active_storage/, South Carolina's /images/, Tennessee's capitol.tn.gov for all
but named search engines, the Missouri House's and the Indiana House Republicans' photo folders); it stays linked only if
an answer from before showed a light photo, else it's left out. A roster's or member's page is read only when the
host's robots.txt can be (2026-12-10). An address that didn't answer ("net") is asked again the next day. Requests to a host keep its Crawl-delay (gc.nh.gov's 11 seconds, flsenate.gov's 10); a host with a delay of 5 seconds or more is asked again
monthly instead of weekly.

- Wikidata and Wikimedia Commons (2026-11-22), the last resort for members still without a photo (`add_wikidata()`):
  the portrait (P18) of the person Wikidata says holds the member's seat (P39 of the house's member position,
  `POSITIONS`; the district (P768) where the house's districts are its seat numbers; a term reaching the session), or,
  when Wikidata has them only in the other house or no term at all, the only person of that name, if they held a seat in
  the state's legislature or their description names it. Linked as a 330-pixel Commons thumbnail; photos.json's
  "credits" keeps each one's author and license (the photo's tooltip on the legislator's page, `credit_of()`, and a line
  in How's "About this data", `uses_commons()`). Answers, "none" too, are kept a month in photos_wikidata.json.
  Then (2026-12-03) for today's members still without one, Commons's own search for files titled with their name, kept
  only when the title is plainly their portrait (`portrait_titled()`: the name, the state, the office, a year, nothing
  else: "Colorado State Senator Marc Catlin 2025 (cropped).jpg"; a title without the state's name only when the file's
  description names it).
  Then (2026-12-12) the members elected in 2026 who aren't in office yet, for their pages (`add_incoming()`, photos.json's
  "incoming", answers a month in photos_incoming.json).

Matching: each contacts file's members, by house, name and district (`match()`); a member the state's files give a photo
keeps it. Each address is asked once a week whether it answers with an image (`head()`, a HEAD request, two a second,
answers in photos_checked.json, with its size): a 404 or a web page is left out, and a heavy one shrunk (above).
Usage: python3 photos.py data/<state> ...   (folders that aren't a state's are skipped; --force downloads again)
"""
import csv, glob, hashlib, io, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import openstates_people as OP

HERE = os.path.dirname(os.path.abspath(__file__))
WEEK = 7 * 86400
DAY = 86400
UA = {"User-Agent": "statebilltracker.org (a free, nonpartisan bill tracker)"}
# Photo hosts kept besides the official-looking ones (official()): who they are.
KNOWN = {
    "upload.wikimedia.org": "Wikimedia Commons",
    "unitedstates.github.io": "the unitedstates/images project (GPO's member photos)",
    "cdn.zephyrcms.com": "the Indiana Senate Republicans' site",
    "dtj5wlj7ond0z.cloudfront.net": "the Michigan House Republicans' site (gophouse.org)",
    "lawmakerdocuments.blob.core.usgovcloudapi.net": "the South Dakota Legislature's storage",
}
# Photo addresses the legislature names itself, preferred to Open States' when they answer with an image (seat, member,
# contacts session). Louisiana's by seat (whoever holds it now; 88 of 141 have none in Open States).
def nh_pictures(folder):
    """New Hampshire's House photos are /house/images/memberpics/<n>.jpg, n the number CommitteeMembers.txt gives each
    PersonID (its third and fourth columns: "H43|51|377257|902|1|V Chairman"): {PersonID: n}, from the newest file."""
    files = sorted(glob.glob(os.path.join(folder, "[0-9]" * 4, "CommitteeMembers.txt")))
    out = {}
    for line in (open(files[-1], encoding="utf-8", errors="replace").read().split("\n") if files else []):
        f = line.strip().split("|")
        if len(f) >= 4 and f[2].strip().isdigit() and f[3].strip().isdigit():
            out[f[3].strip()] = f[2].strip()
    return out


_NH = {}


def nh_photo(seat, p, session, folder):
    if seat[0] == "S":  # (nh_senate()'s: by district, with the name.)
        return None
    if folder not in _NH:
        _NH[folder] = nh_pictures(folder)
    n = _NH[folder].get(str(p.get("id") or ""))
    return f"https://gc.nh.gov/house/images/memberpics/{n}.jpg" if n else None


def ct_photo(seat, p, session, folder):
    """Connecticut's photos are by seat (2026-12-03): www.cga.ct.gov/legpics/044.png for House district 44, S21.png for
    Senate district 21, whoever holds it now. (Open States still links Jason Perillo, a senator since 2025, to 113.png,
    his old House seat's, now Amy Romano's: `seat_photo_ok()` leaves such a link out.)"""
    d = digits(seat[2:])
    if not d:
        return None
    return f"https://www.cga.ct.gov/legpics/S{int(d):02}.png" if seat[0] == "S" else f"https://www.cga.ct.gov/legpics/{int(d):03}.png"


def seat_photo_ok(st, seat, url):
    """False for a photo address that names another seat than the member's (Connecticut's legpics are by seat)."""
    m = re.search(r"cga\.ct\.gov/legpics/(S?\d+)\.png", url or "", re.I) if st == "ct" else None
    return not m or m.group(1).upper() == (ct_photo(seat, {}, 0, "") or "").rsplit("/", 1)[-1][:-4].upper()


_AR = {}


def ar_photo(seat, p, session, folder):
    """Arkansas's photos (2026-12-03): arkleg.state.ar.us/Content/photos/<biennium>/<House|Senate>/<id>_sm.jpg, the id
    the first column of the Bureau of Legislative Research's LegislativeMembers.txt (the member's page shows the same
    address: Randy Torres, 652), for the member holding the seat there under the same name."""
    b = session - (session + 1) % 2  # the biennium's first (odd) year
    path = os.path.join(folder, str(b), "LegislativeMembers.txt")
    if path not in _AR:
        rows = {}
        try:
            for line in open(path, encoding="utf-8-sig", errors="replace"):
                r = line.rstrip("\r\n").split("|")
                if len(r) > 18 and r[0].strip().isdigit() and r[8].strip().isdigit() and r[6] in ("Senator", "Representative") \
                        and (len(r) < 20 or r[19] in ("A", "")):
                    h = "S" if r[6] == "Senator" else "H"
                    rows[f"{h}:{int(r[8])}"] = (r[0].strip(), f"{r[1]} {r[2]}", "Senate" if h == "S" else "House")
        except OSError:
            pass
        _AR[path] = rows
    hit = _AR[path].get(seat)
    if not hit or not same_person(p, [re.sub(r"\s+", " ", hit[1]).strip()]):
        return None
    return f"https://arkleg.state.ar.us/Content/photos/{b}/{hit[2]}/{hit[0]}_sm.jpg"


_IN = {}
# Photos only the state's API gives (a key needed): never linked, only shown from the small copy made with the key.
API_PHOTOS = ("https://api.iga.in.gov/",)


def in_photo(seat, p, session, folder):
    """Indiana's official portraits (2026-12-03), from the General Assembly's API (the key states/in/fetch.py uses):
    each legislator's "jpegDownloadLink" in data/in/<year>/legislators.json ("/2027/legislators/nick_neal_1?format=jpeg",
    a PNG of about 1800x2700 as base64), the contacts' "id" being the same name. Made into a small copy here (`shrink()`),
    never linked."""
    path = os.path.join(folder, str(session), "legislators.json")
    if path not in _IN:
        try:
            _IN[path] = {x.get("link", "").rsplit("/", 1)[-1]: x.get("jpegDownloadLink") for x in json.load(open(path))}
        except (OSError, ValueError, AttributeError):
            _IN[path] = {}
    link = _IN[path].get(str(p.get("id") or ""))
    return "https://api.iga.in.gov" + link if link and link.startswith("/") else None


def member_code(rx, url):
    """A pattern (2026-12-10) from the member's own code in their official page's address (`rx`'s groups), whoever holds
    the seat: "https://www.ncleg.gov/Members/Biography/S/1002" -> ".../Members/MemberImage/S/1002/Low"."""
    def fn(seat, p, session, folder):
        m = re.search(rx, p.get("url") or "")
        return url.format(*m.groups()) if m else None
    return fn


def ga_photo(seat, p, session, folder):
    """Georgia's portraits, named for the member and their number (2026-12-10): legis.ga.gov/members/house/5085, Jaclyn
    Ford -> /api/images/default-source/portraits/ford-jaclyn-5085.jpg. (A wrong name answers 200 with a small web page:
    `head()`.)"""
    m, words = re.search(r"legis\.ga\.gov/members/(?:house|senate)/(\d+)", p.get("url") or ""), norm(p.get("name"))
    return (f"https://www.legis.ga.gov/api/images/default-source/portraits/{words[-1]}-{words[0]}-{m.group(1)}.jpg"
            if m and len(words) > 1 else None)


def al_photo(seat, p, session, folder):
    """Alabama's photo address, alaleg.gov/files/pdf/<house|senate>/members/<Surname>_<district>.png, as its members'
    records gave it (2026-12-29: the member list comes from /graphql, refused since 2026-12-02, so members seated in
    November have no record; a new member's photo is found here once the Legislature posts it; 404 until then)."""
    d = re.search(r"\d+", seat)
    words = [w for w in re.sub(r"\([^)]*\)", " ", p.get("name") or "").replace(",", " ").split()
             if w.rstrip(".").lower() not in ("jr", "sr", "ii", "iii", "iv")]
    if not d or not words:
        return None
    last = re.sub(r"[^A-Za-z-]", "", words[-1])
    return f"https://alaleg.gov/files/pdf/{'senate' if seat[0] == 'S' else 'house'}/members/{last}_{int(d.group(0))}.png"


PATTERNS = {
    "al": al_photo,
    "ga": ga_photo,
    # Alaska's, North Carolina's and Massachusetts's: the addresses their member pages show.
    "ak": member_code(r"akleg\.gov/.*code=([A-Z]{3})$", "https://akleg.gov/images/legislators/450x600/{}.jpg"),
    "nc": member_code(r"ncleg\.gov/Members/Biography/([HS]/\d+)$", "https://www.ncleg.gov/Members/MemberImage/{}/Low"),
    "ma": member_code(r"malegislature\.gov/Legislators/Profile/(\w+)$", "https://malegislature.gov/Legislators/Profile/170/{}.jpg"),
    # Wisconsin's by the member's number for the biennium (the contacts' "id"), as the members' list shows it.
    "wi": lambda seat, p, session, folder: (
        f"https://docs.legis.wisconsin.gov/{session - (session + 1) % 2}/legislators/{'senate' if seat[0] == 'S' else 'assembly'}/{p['id']}.jpg"
        if str(p.get("id") or "").isdigit() else None),
    "in": in_photo,
    # Mississippi's by the member's own file, the contacts' "id" (2026-12-03): /members/house/burch.xml names its picture, IMG_NAME burch.jpg,
    # in the same folder (about 1.1 MB: made into small copies).
    "ms": lambda seat, p, session, folder: (
        f"https://billstatus.ls.state.ms.us/members/{'senate' if seat[0] == 'S' else 'house'}/{p['id']}.jpg"
        if re.fullmatch(r"[\w()-]+", str(p.get("id") or "")) else None),
    # New Mexico's by the member's sponsor code (2026-12-03; the contacts' "id", "STHOR"): the Legislature's own photo
    # (/Images/Legislators/Senate/STHOR.jpg, about 40 KB), as its member pages show.
    "nm": lambda seat, p, session, folder: (
        f"https://www.nmlegis.gov/Images/Legislators/{'Senate' if seat[0] == 'S' else 'House'}/{p['id']}.jpg"
        if re.fullmatch(r"[HS][A-Z]{3,5}", str(p.get("id") or "")) and str(p["id"])[0] == seat[0] else None),
    "la": lambda seat, p, session, folder: (f"https://senate.la.gov/SenPics/Sen{digits(seat[2:])}.jpg" if seat[0] == "S"
                                            else f"https://house.louisiana.gov/H_Reps/RepPics/rep{digits(seat[2:])}.jpg"),
    "nh": nh_photo,
    "ar": ar_photo,
    # Florida's House: the MemberId the contacts carry ("id"; the roster's /FileStores/Web/Imaging/Member/4864.jpg).
    "fl": lambda seat, p, session, folder: (f"https://www.flhouse.gov/FileStores/Web/Imaging/Member/{p['id']}.jpg"
                                            if seat[0] == "H" and str(p.get("id") or "").isdigit() else None),
}


def ok_house(get_, folder=None):
    """The Oklahoma House's roster page (www.okhouse.gov/representatives; no robots.txt): its page data lists every
    member with district and portrait, in several sizes ("small" is 400x500, about 35 KB). {"H:97": url}."""
    page = get_("https://www.okhouse.gov/representatives").decode("utf-8", "replace")
    data = json.loads(re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', page, re.S).group(1))
    out = {}
    for m in data["props"]["pageProps"]["members"]["legislatureMembers"]:
        a = m.get("attributes") or {}
        d = ((((a.get("district") or {}).get("data") or {}).get("attributes")) or {}).get("number")
        pic = (((a.get("portrait") or {}).get("data") or {}).get("attributes")) or {}
        url = ((pic.get("formats") or {}).get("small") or {}).get("url") or pic.get("url")
        if d and url:
            out[f"H:{int(d)}"] = url
    return out


def fl_senate(get_, folder=None):
    """The Florida Senate's list of senators (www.flsenate.gov/Senators/, robots.txt allows /Senators/): each one's
    thumbnail, /PublishedContent/Senators/2026-2028/Photos/S27_5342_Thumbnail.jpg; the photo is the same name without
    "_Thumbnail" (about 60 KB). {"S:27": url}."""
    page = get_("https://www.flsenate.gov/Senators/").decode("utf-8", "replace")
    out = {}
    for path, d in re.findall(r'src="(/PublishedContent/Senators/[^"]*/Photos/S(\d+)_[^"]*?)_Thumbnail\.jpg"', page):
        out[f"S:{int(d)}"] = "https://www.flsenate.gov" + path + ".jpg"
    return out


def hi_legislators(get_, folder=None):
    """Hawaii's list of legislators (2026-12-03), on data.capitol.hawaii.gov, the mirror the Legislature's IT asked
    programs to use (states/hi/NOTES.md, 2026-12-01; www.capitol.hawaii.gov answers programs with Cloudflare's block):
    one page, each member's card with the photo (/MemberFiles/RepSenPhotos/Miyake.jpg), name and district.
    {"H:10": [url, "Tyson K. Miyake"]}: kept only for the member of that name (the list is the outgoing Legislature's
    until January; a seat with a new member keeps none)."""
    page = get_("https://data.capitol.hawaii.gov/legislature/legislators.aspx?chamber=all").decode("utf-8", "replace")
    out = {}
    for pic, name, house, d in re.findall(r"memberpage\.aspx\?member=\d+[^']*'>\s*<img src='(/MemberFiles/RepSenPhotos/[^']+)'"
                                         r".*?<strong>\s*(.*?)\s*</strong>.*?(House|Senate) District (\d+)", page, re.S):
        name = re.sub(r"\s*\([A-Z]\)\s*$", "", re.sub(r"\s+", " ", name)).strip()
        last, _, first = name.partition(", ")  # "Alcos III, David"
        out[f"{house[0]}:{int(d)}"] = ["https://data.capitol.hawaii.gov" + urllib.parse.quote(pic), f"{first} {last}".strip()]
    return {**out, **hi_new_members(out, folder)}


def mi_senate(get_, folder=None):
    """The Michigan Senate's own list of senators (2027-01-02), which has the members elected in November before the
    Legislature's web service does: {"S:1": [portrait, "Justin Onwenu"]}, from the JSON objects its page holds."""
    page = html_text(get_("https://senate.michigan.gov/senators/all-senators/").decode("utf-8", "replace"))
    out = {}
    for m in re.finditer(r'\{"id":\d+,"firstName":[^{}]*\}', page):
        try:
            x = json.loads(m.group(0))
        except ValueError:
            continue
        if str(x.get("district") or "").isdigit() and re.match(r"/media/.+\.(?:jpe?g|png)", x.get("image") or "", re.I):
            out[f"S:{int(x['district'])}"] = ["https://senate.michigan.gov" + urllib.parse.quote(x["image"], safe="/%"),
                                              f"{x.get('firstName')} {x.get('lastName')}"]
    return out


def hi_new_members(listed, folder):
    """New members' official portraits (2027-01-02): the Legislature puts them on its server within days of the election
    (/MemberFiles/RepSenPhotos/Rosenlee.jpg) and lists them only once the session opens. Asked for by last name, and
    taken only when the file was posted after that election, so a former member of the same name isn't shown."""
    import glob
    files = sorted(glob.glob(os.path.join(folder or "", "contacts_20*.json")))
    if not files:
        return {}
    year = int(re.search(r"contacts_(\d{4})", files[-1]).group(1))
    election = f"{year - 1 if year % 2 else year - 2}-11-02"
    out = {}
    for seat, p in json.load(open(files[-1])).get("people", {}).items():
        if p.get("name") and not same_person(p, [(listed.get(seat) or ["", ""])[1]]):
            last = re.sub(r"[,\s]+(?:Jr|Sr|II|III|IV)\.?$", "", p["name"]).split()[-1]
            url = "https://data.capitol.hawaii.gov/MemberFiles/RepSenPhotos/" + urllib.parse.quote(last) + ".jpg"
            if robots(url) is None or not allowed(url):
                break
            pace(url, 1)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=UA), timeout=30) as r:
                    posted = parsedate_to_datetime(r.headers["Last-Modified"]).date().isoformat() if r.headers.get("Last-Modified") else ""
                    if posted >= election and (r.headers.get("Content-Type") or "").startswith("image/"):
                        out[seat] = [url, p["name"]]
            except (OSError, ValueError):
                pass
    return out


def id_membership(get_, folder=None):
    """Idaho's /house/house-membership/ and /senate/senate-membership/ (2026-12-03: listing the members elected in
    November, with /wp-content/uploads/sessioninfo/2027/directory/Alfieri7857.jpg photos): a card per member, the photo's
    alt their name, "District 4" and "Seat A". {"H:4a": [url, "Joe Alfieri"], "S:4": [...]}."""
    out = {}
    for house, h in (("house", "H"), ("senate", "S")):
        page = get_(f"https://legislature.idaho.gov/{house}/{house}-membership/").decode("utf-8", "replace")
        for card in page.split('<div class="legislator ')[1:]:
            img = re.search(r'<img src="(https://legislature\.idaho\.gov/wp-content/uploads/[^"]+\.(?:jpe?g|png))"\s+alt="([^"]*)"', card)
            d = re.search(r"<p>District (\d+)</p>", card)
            seat = re.search(r"Seat ([AB])\b", card)
            if img and d and (h == "S" or seat):
                out[f"{h}:{int(d.group(1))}" + (seat.group(1).lower() if h == "H" else "")] = [img.group(1), html_text(img.group(2))]
    return out


def me_house(get_, folder=None):
    """The Maine House's member list (2026-12-03: already the 133rd's), one page, a card per member with
    data-district="102" and the photo (/house/Repository/MemberProfiles/<uuid>_Pillsbury.jpg) whose alt is the name.
    {"H:102": [url, "Maura Pillsbury"]}."""
    page = get_("https://legislature.maine.gov/house/MemberProfiles").decode("utf-8", "replace")
    out = {}
    for d, src, alt in re.findall(r'data-district="(\d+)".*?<img src="(/house/Repository/MemberProfiles/[^"]+)"\s+class="member-photo"\s+'
                                  r'alt="([^"]*)"', page, re.S):
        if "_NoPhotoHolder" not in src:
            out[f"H:{int(d)}"] = ["https://legislature.maine.gov" + urllib.parse.quote(src), html_text(alt)]
    return out


def html_text(s):
    import html
    return re.sub(r"\s+", " ", html.unescape(s or "")).strip()


def de_caucuses(get_, folder=None):
    """Delaware's caucus sites' member pages (2026-12-03): the photo states/de/fetch.py's caucus_pages() reads from each
    (housedems, housegop, senatedems, senategop .delaware.gov; data/de/caucus.json, weekly), with the page's name."""
    try:
        pages = json.load(open(os.path.join(folder, "caucus.json")))
    except (OSError, ValueError, TypeError):
        return {}
    return {sid: [v["photo"], v.get("name") or ""] for sid, v in pages.items() if v.get("photo")}


def _seats_by_name(folder, house):
    """{surname: [(seat, name)]} of the newest contacts' members of a house, for a list that names no districts."""
    people = json.load(open(contacts_files(folder)[-1])).get("people", {})
    out = {}
    for seat, p in people.items():
        mine = norm(p.get("name"))
        if seat[0] == house and mine:
            out.setdefault(mine[-1], []).append((seat, p.get("name")))
    return out


def _named(folder, house, pairs):
    """[(photo, "Saud Anwar")] -> {seat: [photo, name]}: the one member of the house with that surname."""
    seats, out = _seats_by_name(folder, house), {}
    for url, name in pairs:
        hits = seats.get((norm(name) or [""])[-1]) or []
        hits = hits if len(hits) < 2 else [h for h in hits if norm(h[1])[0] == norm(name)[0]]
        if len(hits) == 1 and (norm(name)[0][:1] == norm(hits[0][1])[0][:1] or same_person({"name": hits[0][1]}, [name])):
            # (A name same_person() can't read, "MD Rahman" with MD taken for a degree: the address alone.)
            out[hits[0][0]] = [url, hits[0][1]] if len(norm(name)) > 1 else url
    return out


# Connecticut (2026-12-10): the Legislature's own photos are under /legpics/, which its robots.txt bars; the four
# caucuses' sites allow programs and list every member with a photo.
def _ours(folder, seats):
    """A list's nicknames as the contacts' own names ("Manny Sanchez" of the 24th: Emmanuel Sanchez), for the member of
    that seat and surname."""
    people = json.load(open(contacts_files(folder)[-1])).get("people", {})
    last = lambda s: (norm(s) or [""])[-1]
    return {k: [v[0], people[k]["name"]] if k in people and last(people[k].get("name")) == last(v[1]) else v for k, v in seats.items()}


def ct_house_dems(get_, folder=None):
    """www.housedems.ct.gov/find/: one page, the map's data: {"29": {"name": "State Representative Kerry Wood", "photo"}}."""
    page = get_("https://www.housedems.ct.gov/find/").decode("utf-8", "replace")
    out = {}
    for d, name, photo in re.findall(r'"(\d+)":\{"name":"State Representative ([^"]+)","url":"[^"]*","photo":"([^"]+)"', page):
        out[f"H:{int(d)}"] = [photo.replace("\\/", "/"), json.loads(f'"{name}"')]
    return _ours(folder, out)


def ct_house_gop(get_, folder=None):
    """www.cthousegop.com/caucus-members: each member's page and district; the photo is on the member's own page, the
    picture named for them."""
    page = get_("https://www.cthousegop.com/caucus-members").decode("utf-8", "replace")
    out = {}
    for path, name, d in re.findall(r'<a href="https://www\.cthousegop\.com/([\w-]+)"[^>]*>([^<]+)</a></td><td[^>]*>(\d+)<', page):
        try:
            own = get_(f"https://www.cthousegop.com/{path}").decode("utf-8", "replace")
        except Exception:
            continue
        for tag in re.findall(r"<img[^>]+>", own):
            src = re.search(r'\bsrc="(https://media\.cthousegop\.com/[^"]+)"', tag)
            alt = re.search(r'\balt="([^"]*)"', tag)
            if src and alt and html_text(alt.group(1)) == html_text(name):
                out[f"H:{int(d)}"] = [urllib.parse.quote(html_text(src.group(1)).replace("/./", "/"), safe=":/%"), html_text(name)]
                break
    return _ours(folder, out)


def ct_senate_dems(get_, folder=None):
    page = get_("https://senatedems.ct.gov/senators").decode("utf-8", "replace")
    return _named(folder, "S", [(u, html_text(a)) for u, a in re.findall(
        r'<img src="(https://senatedems\.ct\.gov/wp-content/uploads/[^"]+)" alt="([^"]+)"', page)])


def ct_senate_gop(get_, folder=None):
    """ctsenaterepublicans.com/senators/: a card per senator, the photo its background, the page's name in its link."""
    page = get_("https://ctsenaterepublicans.com/senators/").decode("utf-8", "replace")
    return _named(folder, "S", [(u, s.replace("-", " ")) for u, s in re.findall(
        r'class="?senator-card[^>]*url\(([^)]+)\).*?href="https://ctsenaterepublicans\.com/senators/([\w-]+)/"', page, re.S)])



# The parties' caucus sites and the chambers' own lists (2026-12-10), for the states with the most members missing; each
# host's robots.txt allows them. Every photo stands with the member's name (and district, where the list gives it).
def _wix(src):
    """A Wix image in a small size: ".../media/49f53f_14e1~mv2.jpg/v1/fill/..." -> 300 pixels wide at most."""
    m = re.match(r"https://static\.wixstatic\.com/media/([^/]+)/", src or "")
    return f"https://static.wixstatic.com/media/{m.group(1)}/v1/fit/w_300,h_400,q_85/photo.jpg" if m else None


def _squarespace(page):
    """A Squarespace page's people lists: [(title, description, photo, 300 pixels wide)]."""
    import html
    out = []
    for m in re.finditer(r'data-current-context="([^"]+)"', page):
        try:
            items = json.loads(html.unescape(m.group(1))).get("userItems") or []
        except ValueError:
            continue
        for it in items:
            url = (it.get("image") or {}).get("assetUrl")
            if it.get("title") and url:
                out.append((html_text(it["title"]), html_text(re.sub(r"<[^>]+>", " ", it.get("description") or "")), url + "?format=300w"))
    return out


def co_house_gop(get_, folder=None):
    """www.coloradohouserepublicans.com/representatives: "Carlos Barron", "(HD-48)"."""
    page = get_("https://www.coloradohouserepublicans.com/representatives").decode("utf-8", "replace")
    return {f"H:{int(d.group(1))}": [u, t] for t, about, u in _squarespace(page) if (d := re.search(r"HD-?\s*(\d+)", about))}


def co_senate_dems(get_, folder=None):
    """www.senatedems.co's first page: "Lisa Cutter", "Assistant Majority Leader, SD20"."""
    page = get_("https://www.senatedems.co/").decode("utf-8", "replace")
    return {f"S:{int(d.group(1))}": [u, t] for t, about, u in _squarespace(page) if (d := re.search(r"\bSD\s*(\d+)", about))}


def co_house_dems(get_, folder=None):
    """www.cohousedems.com/team: a card per member, the photo's alt their name (the first 20 or so; the rest only on
    their own pages, `PAGES`)."""
    page = get_("https://www.cohousedems.com/team").decode("utf-8", "replace")
    pairs = []
    for tag in re.findall(r"<img[^>]+>", page):
        src, alt = re.search(r'\bsrc="([^"]+)"', tag), re.search(r'\balt="([^"]*)"', tag)
        if src and alt and "/fill/w_1" in src.group(1) and _wix(src.group(1)):
            pairs.append((_wix(src.group(1)), html_text(alt.group(1))))
    return _named(folder, "H", pairs)


def tn_house_gop(get_, folder=None):
    """tnhousegop.org/members/ (two pages): data-member-name="Representative Kenny Cody" data-member-district="11"."""
    out = {}
    for n in range(1, 4):
        try:
            page = get_("https://tnhousegop.org/members/" + (f"page/{n}/" if n > 1 else "")).decode("utf-8", "replace")
        except urllib.error.HTTPError:
            break
        for name, d, src in re.findall(r'data-member-name="[^"]*?(?:Representative|Represenative|Speaker|Leader) ([^"]+)" data-member-district="(\d+)"'
                                       r'(?:(?!data-member-name).)*?<img src="(https://tnhousegop\.org/wp-content/uploads/[^"]+)"', page, re.S):
            out[f"H:{int(d)}"] = [src, html_text(name)]
        if f"/members/page/{n + 1}/" not in page:
            break
    return _ours(folder, out)


def tn_house_dems(get_, folder=None):
    """tnhousedems.com/our-members/: photo, name, "District 60", in that order."""
    page = get_("https://tnhousedems.com/our-members/").decode("utf-8", "replace")
    out, photo, name = {}, None, None
    for src, head, d in re.findall(r'<img[^>]*?\ssrc="(https://tnhousedems\.com/wp-content/uploads/[^"]+)"'
                                   r'|elementor-heading-title[^>]*>([^<]+)<|District (\d+)\s*<', page):
        if src:
            photo, name = src, None
        elif head:
            # (A second heading with no photo of its own: another list's, not a member's.)
            name, photo = (html_text(head), photo) if not name else (None, None)
        elif d and name and photo:
            out[f"H:{int(d)}"] = [photo, name]
            photo = name = None
    return _ours(folder, out)


def tn_senate_gop(get_, folder=None):
    """www.tnsenategop.com/gallery: "Senator Bobby Harshbarger"."""
    page = get_("https://www.tnsenategop.com/gallery").decode("utf-8", "replace")
    return _named(folder, "S", [(u, re.sub(r"^.*\bSenator ", "", t)) for t, _, u in _squarespace(page) if "Senator " in t])


def me_senate_dems(get_, folder=None):
    page = get_("https://www.mainesenate.org/senators/").decode("utf-8", "replace")
    return _named(folder, "S", [(u, html_text(a)) for u, a in re.findall(
        r'<img src="(https://www\.mainesenate\.org/wp-content/uploads/[^"]+)"[^>]*? alt="([^"]+)"', page)])


def me_senate_gop(get_, folder=None):
    """mesenategop.com/your-senators/: a figure per senator, captioned "Liz Caruso<br>District 5"."""
    page = get_("https://mesenategop.com/your-senators/").decode("utf-8", "replace")
    out = {}
    for fig in re.findall(r"<figure class=\"wp-block-image.*?</figure>", page, re.S):
        src = re.search(r'\ssrc="(https://mesenategop\.com/wp-content/uploads/[^"?]+)', fig)
        cap = re.search(r"<figcaption[^>]*>(.*?)<br\s*/?>\s*District (\d+)", fig, re.S)
        if src and cap:
            out[f"S:{int(cap.group(2))}"] = [src.group(1) + "?w=300", html_text(re.sub(r"<[^>]+>", " ", cap.group(1)))]
    return _ours(folder, out)


def mi_house_dems(get_, folder=None):
    """housedems.com/members/: the photo's alt the member's name."""
    page = get_("https://housedems.com/members/").decode("utf-8", "replace")
    pairs = []
    for tag in re.findall(r"<img[^>]+>", page):
        src, alt = re.search(r'\b(?:data-orig-src|src)="(https://housedems\.com/wp-content/uploads/[^"]+)"', tag), re.search(r'\balt="([^"]+)"', tag)
        if src and alt and len(html_text(alt.group(1)).split()) > 1 and "logo" not in alt.group(1).lower():
            pairs.append((src.group(1), html_text(alt.group(1))))
    return _named(folder, "H", pairs)


def mi_house_gop(get_, folder=None):
    """gophouse.org/members: the page's own data, each member with district and portrait in several sizes."""
    page = get_("https://gophouse.org/members").decode("utf-8", "replace")
    data = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S).group(1))
    out = {}

    def walk(x):
        if isinstance(x, dict):
            f = x.get("repProfileFields")
            pic = (f or {}).get("profileImage") or {}
            url = pic.get('sourceUrl({"size":"MEDIUM_LARGE"})') or pic.get("sourceUrl")
            if f and url and str(f.get("district") or "").isdigit() and x.get("lastName"):
                out[f"H:{int(f['district'])}"] = [url, f"{x.get('firstName')} {x['lastName']}"]
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(data)
    return _ours(folder, out)


def mo_senate(get_, folder=None):
    """www.senate.mo.gov/senators/: "Senator Doug Beck", "District 1", with the Senate's portrait."""
    page = get_("https://www.senate.mo.gov/senators/").decode("utf-8", "replace")
    return {f"S:{int(d)}": [src, html_text(name)] for src, name, d in re.findall(
        r'<img src="(https://www\.senate\.mo\.gov/WebPhotos/SenatorPortraits/[^"]+)"[^>]*alt="Senator ([^"]+)">'
        r'(?:(?!<img).)*?District (\d+)', page, re.S) if "vacan" not in src.lower()}


def nv_legislators(get_, folder=None):
    """Nevada's member lists, /App/Legislator/A/<house>/Current: "Butler, Julie", "No. 40" (a member with no photo yet has
    the folder's address alone)."""
    out = {}
    for h, house in (("A", "Assembly"), ("S", "Senate")):
        page = get_(f"https://www.leg.state.nv.us/App/Legislator/A/{house}/Current").decode("utf-8", "replace")
        for src, name, d in re.findall(r'<img src="(https://www\.leg\.state\.nv\.us/Session/[^"]+\.(?:jpe?g|png))"[^>]* alt="([^"]+)"'
                                       r'(?:(?!<img).)*?data-order="No\. (\d+)"', page, re.S):
            last, _, first = html_text(name).partition(", ")
            out[f"{h}:{int(d)}"] = [src, f"{re.sub(r'[. ]+$', '', first)} {last}".strip()]
    return _ours(folder, out)


def nh_senate(get_, folder=None):
    """New Hampshire's Senate roster (2026-12-10): "District 04 - Senator David Watters" over /senate/images/senators/04.jpg,
    the photo of the district's last senator until the new one takes the seat: kept only for the senator named."""
    page = get_("https://gc.nh.gov/senate/members/senate_roster.aspx").decode("utf-8", "replace")
    return {f"S:{int(d)}": ["https://gc.nh.gov" + src, html_text(name)] for d, name, src in re.findall(
        r'card-header">District&nbsp;(\d+)&nbsp;-&nbsp;Senator&nbsp;([^<]+)</h5>(?:(?!card-header).)*?'
        r"src=[\"'](/senate/images/senators/\d+\.jpg)(?:\?[^\"']*)?[\"']", page, re.S)}  # (a "?v=76e9856" after it since December 2026)


def in_senate_gop(get_, folder=None):
    """www.indianasenaterepublicans.com/senators: the photo's alt the senator's name (until the state's API has the
    official portrait, `in_photo()`)."""
    page = get_("https://www.indianasenaterepublicans.com/senators").decode("utf-8", "replace")
    return _named(folder, "S", [(u, html_text(a)) for a, u in re.findall(
        r'<img alt="([^"]+)" src="(https://cdn\.zephyrcms\.com/[^"]+/scale_crop/200x300/[^"]+)"', page)])


def in_senate_dems(get_, folder=None):
    """indianasenatedemocrats.org/senators/: alt="State Senator Natasha Baker", in several sizes."""
    page = get_("https://indianasenatedemocrats.org/senators/").decode("utf-8", "replace")
    return _named(folder, "S", [(u, html_text(a)) for a, u in re.findall(
        r'<img[^>]*? alt="State Senator ([^"]+)"[^>]*? data-srcset="[^"]*?(https://indianasenatedemocrats\.org/wp-content/uploads/[^" ]+) 400w', page)])


def wv_legislators(get_, folder=None):
    """West Virginia's rosters (the sitting members; the new ones from January): photo, name, party, "062" (the House's
    districts; senators share theirs, so by name)."""
    page = get_("https://www.wvlegislature.gov/house/roster.cfm").decode("utf-8", "replace")
    out = {}
    row = (r'<img src="(?:\.\./)*(images/members/[^"]+\.jpe?g)"[^>]*></span></a>\s*<a href="lawmaker\.cfm[^>]*>([^<]+)</a>')
    for src, name, d in re.findall(row + r'(?:(?!<img).)*?<td class="tdborder">(\d{3})</td>', page, re.S):
        out[f"H:{int(d)}"] = ["https://www.wvlegislature.gov/" + urllib.parse.quote(src), html_text(name)]
    page = get_("https://www.wvlegislature.gov/Senate1/roster.cfm").decode("utf-8", "replace")
    out.update(_named(folder, "S", [("https://www.wvlegislature.gov/" + urllib.parse.quote(src), html_text(name))
                                    for src, name in re.findall(row, page, re.S)]))
    return out


# The legislature's own roster pages, one request each, read weekly into photos_roster.json (seat -> url, or
# [url, name] for a list whose seats may have changed hands: used only for the member of that name): for the newest
# contacts, preferred to Open States' when the photo answers.
ROSTERS = {"ok": [ok_house], "fl": [fl_senate], "hi": [hi_legislators], "id": [id_membership],
           "me": [me_house, me_senate_dems, me_senate_gop],
           "ct": [ct_house_dems, ct_house_gop, ct_senate_dems, ct_senate_gop],
           "co": [co_house_gop, co_house_dems, co_senate_dems], "tn": [tn_house_gop, tn_house_dems, tn_senate_gop],
           "mi": [mi_house_dems, mi_house_gop, mi_senate], "mo": [mo_senate], "nv": [nv_legislators], "nh": [nh_senate],
           "wv": [wv_legislators], "in": [in_senate_gop, in_senate_dems]}
# The states whose pattern or roster only fills gaps: a member's official photo from Open States that still answers stays.
FILL = {"ak", "co", "ga", "ma", "mi", "mo", "nc", "nv", "tn", "wi", "wv"}
def nyc_council(get_, folder=None):
    """New York City's Council Members (2026-12-20): the head shots the Council's districts page shows, kept in its own
    GitHub repository (NewYorkCityCouncil/districts, thumbnails/district-N.jpg, 2-4 MB each: shrunk here); states/nyc/
    contacts.py reads them from the page into the contacts as "headshot" (not "image", so they come here to be shrunk)."""
    people = json.load(open(contacts_files(folder)[-1])).get("people", {})
    return {seat: [p["headshot"], p.get("name") or ""] for seat, p in people.items() if p.get("headshot")}


# Rosters from files the state's own download keeps (no request here): read every run.
LOCAL_ROSTERS = {"de": [de_caucuses], "nyc": [nyc_council], "chi": [nyc_council], "sea": [nyc_council], "mke": [nyc_council]}  # (Chicago's contacts.py writes "headshot" the same way: the Clerk's photos)


# A state whose reader learned something new: copies read before this moment are read again at once, not a week later.
ROSTERS_NEW = {"hi": 1798902600, "mi": 1798918327}  # 2027-01-02 (hi_new_members(), mi_senate())


def rosters(folder, st, force=False):
    path = os.path.join(folder, "photos_roster.json")
    try:
        old = json.load(open(path))
    except (OSError, ValueError):
        old = None
    local = {}
    for fn in LOCAL_ROSTERS.get(st, []):
        local.update(fn(None, folder))
    if st not in ROSTERS:
        return local
    if old and not force and time.time() - old.get("t", 0) < WEEK and old.get("t", 0) > ROSTERS_NEW.get(st, 0):
        return {**old["seats"], **local}
    seats = {}
    for fn in ROSTERS[st]:
        try:
            def get_(u):
                if robots(u) is None or not allowed(u):  # (robots.txt that can't be read isn't taken as leave)
                    raise RuntimeError("robots.txt disallows it")
                pace(u, 1)
                return get(u)
            got = fn(get_, folder)
            if not got:  # (a page that loads but lists no one: the last copy's, 2026-12-25, New Hampshire's Senate)
                raise RuntimeError("the page listed no one")
            seats.update(got)
        except Exception as e:  # a failed page keeps the last copy's seats
            print(f"{st}: photo roster {fn.__name__} didn't load ({str(e)[:100]})")
            seats.update({k: v for k, v in ((old or {}).get("seats") or {}).items() if k not in seats})
    if seats:
        with open(path + ".tmp", "w") as f:
            json.dump({"t": int(time.time()), "seats": seats}, f, indent=0, sort_keys=True)
        os.replace(path + ".tmp", path)
    return {**seats, **local}


# Members still without a photo: their own official page (2026-12-10), where that shows one the state's lists don't.
# The page (the contacts' "url", unless a function gives another) and what its photo's address looks like. Asked one
# member at a time, at the host's Crawl-delay, PAGE_SECONDS a run (the rest wait for the next), the answers kept in
# photos_pages.json: a found photo's a month, "none" two weeks (a page that failed, two days).
def co_page(seat, p):
    if seat[0] != "H" or not str(p.get("party") or "").startswith("Dem"):
        return None
    words = norm(p.get("name"))
    return "https://www.cohousedems.com/team/" + "-".join(words) if len(words) > 1 else None


PAGES = {
    "ks": (None, r"/static/li_pics/"),
    "ky": (None, r"/Legislators%20Thumbnail%20Images/"),
    "nd": (None, r"/public/person/photo/"),
    "nh": (lambda seat, p: p.get("url") if seat[0] == "H" else None, r"/house/images/memberpics/"),
    "or": (None, r"/PublishingImages/member_photo\.jpg"),
    "ri": (None, r"/LegislationPictures/|/(?:senators|representatives)/pictures/"),
    "tx": (None, r"/members/d\d+/img/"),
    "vt": (None, r"/Documents/Legislators/"),
    "co": (co_page, r"static\.wixstatic\.com/media/"),
    # (2026-12-29, for members whose only photo was Ballotpedia's: Hawaii's own on its member pages (Arizona's, whose pages
    # ask for two minutes between requests, come from its roster in states/az/contacts.py); Michigan's
    # Senate Democrats' caucus pages, as Indiana's caucus roster is used; New York's Assembly members' headshots.)
    "hi": (None, r"/memberfiles/repsenphotos/"),
    "mi": (lambda seat, p: p.get("url") if "senatedems.com/" in (p.get("url") or "") else None,
           r"senatedems\.com/[a-z-]+/wp-content/uploads/.*(?i:headshot)"),
    "ny": (lambda seat, p: p.get("url") if "nyassembly.gov/mem/" in (p.get("url") or "") else None,
           r"nyassembly\.gov/write/upload/member_files/\d+/headshot/"),
}
PAGE_SECONDS = 100
# States whose members' own pages come first for every member, not only those without an official photo (2026-12-30: so
# a photo no longer depends on Open States' people file): the house letter it's for, or None for both. Each page is asked
# at most monthly (photos_pages.json), members without a photo first, within PAGE_SECONDS a run.
PAGES_FIRST = {"ks": None, "ky": None, "or": None, "vt": None, "tx": "S"}
# Pictures that aren't of the member.
PLACEHOLDER = re.compile(r"(?i)no_?-?photo|placeholder|generic|silhouette|/profile\.png|vacan|coming_?-?soon|nopic|unavailable|default\.(?:jpg|png)")


def page_photo(page, url, p, rx):
    """The photo on a member's own page: the first image whose address fits `rx`, when the page is the member's (their
    surname in its title, a heading, or the photo's alt or file name; with several fitting, the one whose alt names
    them)."""
    last = (norm(p.get("name")) or [""])[-1]
    heads = " ".join(re.findall(r"(?is)<(?:title|h[1-4])\b[^>]*>(.*?)</(?:title|h[1-4])>", page))
    heads = norm(html_text(re.sub(r"<[^>]+>", " ", heads)).replace("(", " ").replace(")", " "))
    hits = []
    for tag in re.findall(r"<img\b[^>]*>", page):
        src, alt = re.search(r'(?<![.\w-])src\s*=\s*["\']([^"\']+)["\']', tag), re.search(r'\balt\s*=\s*"([^"]*)"', tag)
        if not src:
            continue
        full = urllib.parse.urljoin(url, urllib.parse.quote(html_text(src.group(1)), safe=":/%?=&~,;+@!$()*'"))
        if re.search(rx, full) and not PLACEHOLDER.search(full):
            hits.append((full, html_text(alt.group(1)) if alt else ""))
    named = [h for h in hits if last and last in norm(h[1])]
    if "wixstatic" in rx:  # (a caucus page's other pictures: only the one whose alt is the member's name)
        return next((_wix(h[0]) for h in named if same_person(p, [h[1]])), None)
    hit = (named or (hits if len(hits) == 1 else []))[:1]
    if not hit or not last:
        return None
    file_ = norm(urllib.parse.unquote(hit[0][0]).rsplit("/", 1)[-1].replace("_", " ").replace(".", " ").replace(",", " "))
    return hit[0][0] if named or last in heads or last in file_ else None


def member_pages(folder, st, missing, seconds=PAGE_SECONDS):
    """{seat: [photo, name]} for `missing` ([(seat, person)]) from their own pages (`PAGES`)."""
    if st not in PAGES or not missing:
        return {}
    page_of, rx = PAGES[st]
    path = os.path.join(folder, "photos_pages.json")
    try:
        seen = json.load(open(path))
    except (OSError, ValueError):
        seen = {}
    until, out, changed, failed = time.time() + seconds, {}, False, 0
    # (A page whose address changed only by its term's year, Vermont's /people/single/2026/<id> now /2028/<id>: the photo
    # found on the earlier term's page, until that answer is a month old; 2026-12-25, when a new biennium's addresses had
    # all 76 found photos waiting to be asked again, three a run.)
    term = lambda u: re.sub(r"/(?:19|20)\d\d/", "/~/", u)
    earlier = {}
    for u, v in seen.items():
        if v[1].startswith("http") and term(u) != u and v[0] > earlier.get(term(u), [0])[0]:
            earlier[term(u)] = v
    for seat, p in missing:  # (in the caller's order: those without a photo first)
        url = page_of(seat, p) if page_of else p.get("url")
        if not url:
            continue
        old = seen.get(url) or earlier.get(term(url))
        if not old or time.time() - old[0] > {"": 2 * WEEK, "failed": 2 * DAY}.get(old[1], MONTH):
            # (Three failures in a row: the host isn't answering; the rest wait.)
            if time.time() + crawl_delay(url) < until and failed < 3 and robots(url) is not None and allowed(url):
                pace(url, 1)
                try:
                    old = [int(time.time()), page_photo(get(url, 30).decode("utf-8", "replace"), url, p, rx) or ""]
                    failed = 0
                except urllib.error.HTTPError as e:
                    old = [int(time.time()), "" if e.code in (404, 410) else "failed"]
                    failed += e.code not in (404, 410)
                except Exception:
                    old, failed = [int(time.time()), "failed"], failed + 1
                seen[url], changed = old, True
        if old and old[1].startswith("http"):
            out[seat] = [old[1], p.get("name")]
    if changed:
        with open(path + ".tmp", "w") as f:
            json.dump(seen, f, indent=0, sort_keys=True)
        os.replace(path + ".tmp", path)
    return out


OFFICIAL = re.compile(r"(?:\.gov|\.us)$|leg|senate|house|assembly|capitol|statehouse|gencourt|dems\b|democrats|gop|republicans")
# (And not campaign sites, whose names can say "senate": overture4scsenate.com.)
# (And not LegiStorm, a paid subscription service whose host passes "leg": 11 of its photos were shown, 2026-12-30.)
NOT = re.compile(r"gstatic|googleusercontent|townnews|gannett|brightspot|arcpublishing|patch\.com|enview|legistorm|"
                 r"(?:for|4)[a-z]{0,3}(?:senate|house|assembly|rep|delegate)|elect|vote")
HEAVY = 500_000  # bytes: over this a photo is shrunk (shrink()); a few legislatures' are 5-10 MB originals (GA, OK, CT)
BIG = 40_000_000  # and over this left out (not downloaded)
LINK_MAX = 5_000_000  # a heavy photo without a copy yet is linked up to this size, and left out over it
WIDTH = 240  # pixels: the page shows 96x120 (2.5x)
MAX_SMALL = 400  # shrunk copies a state (each is a file in the deployment: Cloudflare Pages allows 20,000)
SHRINK_SECONDS = 120  # of downloading a run; the rest wait for the next run


def ballotpedia(url):
    """Ballotpedia's photo storage (linked only when there's no official photo; never copied)."""
    parts = url.split("/")
    return len(parts) > 3 and (parts[2].lower() == "cdn.ballotpedia.org" or
                               (parts[2].lower() == "s3.amazonaws.com" and parts[3].startswith("ballotpedia-api")))


def official(url):
    if not url or not url.startswith(("http://", "https://")):
        return False
    host = url.split("/")[2].lower()
    if ballotpedia(url):
        return True
    if NOT.search(url.lower()):
        return False
    return host in KNOWN or bool(OFFICIAL.search(host))


def https(url):
    # The pages are https: an http photo would be blocked or upgraded by the browser.
    url = "https://" + url[7:] if url.startswith("http://") else url
    # Wikimedia serves thumbnails only in its standard widths (an 800px one answers 400).
    if url.startswith("https://upload.wikimedia.org/") and "/thumb/" in url:
        url = re.sub(r"/\d+px-([^/]+)$", r"/330px-\1", url)
    return url


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\([^)]*\)|\"[^\"]*\"|“[^”]*”", " ", s)  # nicknames
    return [w for w in re.sub(r"[^a-z\s-]", " ", s).replace("-", " ").split() if w not in ("jr", "sr", "ii", "iii", "iv", "v", "dr", "rev", "md", "phd", "esq")]


def digits(s):
    m = re.search(r"\d+", s or "")
    return str(int(m.group())) if m else None


def get(url, timeout=60):
    headers = dict(UA)
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout).read()


_ROBOTS = {}


def robots(url):
    """The host's robots.txt (urllib.robotparser), read once a run; None when it can't be read (a 404: everything
    allowed, as robotparser itself takes it)."""
    import urllib.robotparser
    host = "/".join(url.split("/")[:3])
    if host not in _ROBOTS:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = urllib.request.urlopen(urllib.request.Request(host + "/robots.txt", headers=UA), timeout=20)
            body = r.read(500_000).decode("utf-8", "replace").lstrip("\ufeff")  # (flsenate.gov's starts with a BOM)
            kind = (r.headers.get("Content-Type") or "").lower()
            # (A site answering every address with its home page, as flhouse.gov's old name did, has no robots.txt.)
            rp.parse(body.splitlines() if "html" not in kind else [])
        except urllib.error.HTTPError as e:
            # (RFC 9309: a robots.txt answering 4xx means no rules (S3 and CloudFront answer 403 for a missing one);
            # 5xx means the site may be down: all disallowed for now.)
            rp.parse([] if 400 <= e.code < 500 else ["User-agent: *", "Disallow: /"])
        except Exception:
            rp = None  # (not reached: treated as no rules, as before robots.txt was read)
        _ROBOTS[host] = rp
    return _ROBOTS[host]


# Official photos under a folder robots.txt closes, linked without ever being asked for: visitors' browsers load them, as
# from the legislature's own member pages (the owner, 2026-12-24: South Carolina's /images/members/, 31 members without a
# photo otherwise). Never fetched, checked or copied here.
LINK_UNASKED = re.compile(r"^https://(?:www\.)?scstatehouse\.gov/images/members/\d{10}\.jpg$")


def allowed(url):
    # (Connecticut's robots.txt bars /legpics/, but its server leaves out a certificate, so robots() can't read it and took
    # it as no rules. 2026-12-10.)
    if "cga.ct.gov/legpics/" in url.lower():
        return False
    rp = robots(url)
    return True if rp is None else rp.can_fetch(UA["User-Agent"], url)


def crawl_delay(url):
    rp = robots(url)
    try:
        d = rp.crawl_delay(UA["User-Agent"]) if rp else None
    except Exception:
        d = None
    return float(d or 0)


_LAST = {}


def pace(url, least=0.5):
    """Waits so requests to one host are its Crawl-delay apart (at least `least` seconds)."""
    host = url.split("/")[2]
    wait = _LAST.get(host, 0) + max(least, crawl_delay(url)) - time.time()
    if wait > 0:
        time.sleep(wait)
    _LAST[host] = time.time()


# ---- sources ----

def openstates(folder, st):
    """[{name, given, family, chamber, district, image}] for a state's current legislators. Several states' contacts
    download the same file each run (data/<st>/openstates_people.csv): a copy less than a week old is read instead."""
    mine = os.path.join(folder, "openstates_people.csv")
    if os.path.exists(mine) and time.time() - os.path.getmtime(mine) < WEEK:
        text = open(mine, encoding="utf-8").read()
    else:
        body = OP.download(st)  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
        if not body:
            raise RuntimeError("Open States people: GitHub's copy didn't download")
        text = body.decode("utf-8")
    rows = csv.DictReader(io.StringIO(text))
    return [{"name": r["name"], "given": r["given_name"], "family": r["family_name"], "chamber": r["current_chamber"],
             "district": r["current_district"], "image": r["image"]} for r in rows]


def congress_ids():
    """Bioguide ids with a photo in unitedstates/images (its gh-pages tree, three requests)."""
    api = "https://api.github.com/repos/unitedstates/images/git/trees/"
    tree = lambda sha: json.loads(get(api + sha))["tree"]
    sha = next(t["sha"] for t in tree("gh-pages") if t["path"] == "congress")
    sha = next(t["sha"] for t in tree(sha) if t["path"] == "225x275")
    return sorted(t["path"][:-4] for t in tree(sha) if t["path"].endswith(".jpg"))


NO_SOURCE = {"nyc", "chi", "sea", "mke"}  # places Open States doesn't cover: only their own photos (a roster)


def source(folder, st, force=False):
    """The saved source copy (photos_source.json), downloaded again when a week old. None when there's none."""
    path = os.path.join(folder, "photos_source.json")
    try:
        old = json.load(open(path))
    except (OSError, ValueError):
        old = None
    if old and not force and time.time() - old.get("t", 0) < WEEK:
        return old
    try:
        # (New York City: no Open States file; its photos are all its own, from the roster.)
        data = congress_ids() if st == "us" else [] if st in NO_SOURCE else openstates(folder, st)
    except Exception as e:  # a failed download keeps the last copy
        print(f"{st}: photos' source didn't load ({str(e)[:120]}); {'kept the last copy' if old else 'no photos added'}")
        return old
    if not data and st not in NO_SOURCE:
        return old
    new = {"t": int(time.time()), "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "data": data}
    with open(path + ".tmp", "w") as f:
        json.dump(new, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    return new


def head(url):
    """(verdict, size): "ok" when an address answers 200 with an image no heavier than HEAVY; "big" when it's heavier
    (shrunk: shrink()), "bad" when it answers otherwise (404, a web page, over BIG); "net" when it doesn't answer here (a timeout; a certificate chain Python can't complete, as
    Illinois's and the Michigan House's, which browsers do): kept, as a browser may well load it. When HEAD fails, the
    first byte is asked for instead: servers answer HEAD in their own ways (Georgia's 405; Massachusetts's 404 for photos
    a GET gets; Colorado's redirect to signed addresses that answer HEAD 403)."""
    r = None
    for method, extra in (("HEAD", {}), ("GET", {"Range": "bytes=0-0"})):
        if method == "GET":
            pace(url)  # (the second request keeps the host's Crawl-delay too)
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, method=method, headers={**UA, **extra}), timeout=10)
            break
        except urllib.error.HTTPError as e:
            if method == "GET" and e.code in (400, 404, 410):
                return "bad", 0
        except Exception:
            if method == "GET":
                return "net", 0
    if r is None:
        return "net", 0
    kind = (r.headers.get("Content-Type") or "").lower()
    total = re.search(r"/(\d+)$", r.headers.get("Content-Range") or "")
    size = int(total.group(1) if total else r.headers.get("Content-Length") or 0)
    r.close()
    # (Georgia's photos say application/octet-stream; browsers show them.)
    # (Its missing ones answer 200 with a web page of about 2 KB, under the same type.)
    if r.status not in (200, 206) or ("octet-stream" in kind and 0 < size < 5000) or not (kind.startswith("image/") or "octet-stream" in kind) or size > BIG:
        return "bad", size
    return ("big" if size > HEAVY else "ok"), size


class Checks:
    """Each photo address's last answer (photos_checked.json), asked again after a week; at most `budget` seconds of
    asking a run (two a second), so a first run's few hundred can spread over a few runs (unasked ones are kept)."""
    def __init__(self, folder, budget=150):
        self.path = os.path.join(folder, "photos_checked.json")
        try:
            self.seen = json.load(open(self.path))
        except (OSError, ValueError):
            self.seen = {}
        self.until = time.time() + budget
        self.changed = False
        self.asked = set()
        self.silent = Counter()

    def __call__(self, url):
        self.asked.add(url)
        old = self.seen.get(url)
        if url.startswith(API_PHOTOS):
            return "big"  # (only a small copy is ever shown: `shrink()` asks for it with the key)
        if not allowed(url) and LINK_UNASKED.search(url):
            return "ok"  # (never asked for; the owner's choice to link it: LINK_UNASKED)
        if not allowed(url):
            # Never asked for (robots.txt): linked only when an answer from before robots.txt was read showed a light
            # photo (visitors' browsers load it, as from the legislature's own page); unknown or heavy ones left out,
            # since they can't be checked or copied small.
            return "ok" if old and old[0] == "ok" else "bad"
        # (Answers saved before sizes were, [verdict, time], are asked again: 5 MB originals were "bad" then.)
        # (No answer ("net") may be a bad day: asked again the next, but a host silent three times running isn't asked more.)
        host = url.split("/")[2]
        if old and len(old) > 2 and time.time() - old[1] < (DAY if old[0] == "net" else 4 * WEEK if crawl_delay(url) >= 5 else WEEK):
            return old[0]
        if self.silent[host] >= 3:
            return "net"
        if time.time() > self.until:
            return old[0] if old and len(old) > 2 else None
        pace(url)
        v, size = head(url)
        self.silent[host] = self.silent[host] + 1 if v == "net" else 0
        self.seen[url] = [v, int(time.time()), size]
        self.changed = True
        return v

    def size(self, url):
        old = self.seen.get(url)
        return old[2] if old and len(old) > 2 else 0

    def save(self):
        """Saved when something was asked; addresses no longer asked about (members gone) are dropped."""
        if not self.changed:
            return
        self.seen = {u: v for u, v in self.seen.items() if u in self.asked}
        with open(self.path + ".tmp", "w") as f:
            json.dump(self.seen, f, indent=0, sort_keys=True)
        os.replace(self.path + ".tmp", self.path)


# ---- heavy photos: small copies ----

def shrink(url, size=0):
    """A heavy photo as a WIDTH-pixel JPEG (bytes), or None when it doesn't load or isn't a picture Pillow reads.
    A download shorter than the size the server gave is a failure (tried again in a week); a file the server itself
    serves cut short is read as browsers show it (Georgia serves two portraits cut at exactly 1 MiB: the last rows grey)."""
    from PIL import Image, ImageFile, ImageOps
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    headers = dict(UA)
    if url.startswith("https://api.iga.in.gov/"):
        # Indiana's API (in_photo()): its key, and the photo comes as base64 text.
        key = os.environ.get("INDIANA_API_KEY") or ""
        if not key and os.path.exists(os.path.expanduser("~/.indiana_api_key")):
            key = open(os.path.expanduser("~/.indiana_api_key")).read().strip()
        if not key:
            return None
        headers["x-api-key"] = key
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60)
        raw = r.read(BIG + 1)
        r.close()
    except Exception as e:
        print(f"   {url}: didn't load ({str(e)[:80]})")
        return None
    if len(raw) > BIG or (size and len(raw) < size):
        return None
    if url.startswith(API_PHOTOS) and re.fullmatch(rb"[A-Za-z0-9+/=\s]+", raw[:4096]):
        import base64
        try:
            raw = base64.b64decode(raw)
        except ValueError:
            return None
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
        if im.mode in ("RGBA", "LA", "P", "PA"):
            im = im.convert("RGBA")
            back = Image.new("RGB", im.size, (255, 255, 255))
            back.paste(im, mask=im.split()[-1])
            im = back
        elif im.mode != "RGB":
            im = im.convert("RGB")
        if im.width > WIDTH:
            im = im.resize((WIDTH, max(1, round(im.height * WIDTH / im.width))), Image.LANCZOS)
        out = io.BytesIO()
        im.save(out, "JPEG", quality=80, optimize=True, progressive=True)
        return out.getvalue()
    except Exception as e:
        print(f"   {url}: not read as a picture ({str(e)[:80]})")
        return None


class Small:
    """The shrunk copies, data/<state>/photos/<name>.jpg, and what they were made from (photos/index.json:
    {url: [name, original's size, time]}; a name of "" is a copy that failed, tried again after a week)."""
    def __init__(self, folder, budget=SHRINK_SECONDS):
        self.dir = os.path.join(folder, "photos")
        self.path = os.path.join(self.dir, "index.json")
        try:
            self.index = json.load(open(self.path))
        except (OSError, ValueError):
            self.index = {}
        self.until = time.time() + budget
        self.changed = False
        self.made = 0

    def name(self, url, size):
        """The copy's file name, made first when there's none for this address and size; None when there's none."""
        name = hashlib.sha256(f"{url} {size}".encode()).hexdigest()[:16] + ".jpg"
        old = self.index.get(url)
        if old and old[0] == name and os.path.exists(os.path.join(self.dir, name)):
            return name
        if old and old[0] == "" and old[1] == size and time.time() - old[2] < WEEK:
            return None
        if ballotpedia(url) or time.time() > self.until or not allowed(url):
            return None
        try:
            import PIL  # noqa: F401 (installed in download.yml; without it heavy photos are left out)
        except ImportError:
            return None
        pace(url, 1)
        data = shrink(url, size)
        self.changed = True
        if not data:
            self.index[url] = ["", size, int(time.time())]
            return None
        os.makedirs(self.dir, exist_ok=True)
        with open(os.path.join(self.dir, name + ".tmp"), "wb") as f:
            f.write(data)
        os.replace(os.path.join(self.dir, name + ".tmp"), os.path.join(self.dir, name))
        self.index[url] = [name, size, int(time.time())]
        self.made += 1
        return name

    def save(self, keep):
        """Copies no longer used (members gone, photos changed) are deleted with their lines."""
        index = {u: v for u, v in self.index.items() if u in keep}
        names = {v[0] for v in index.values() if v[0]}
        gone = [f for f in (os.listdir(self.dir) if os.path.isdir(self.dir) else [])
                if f.endswith(".jpg") and f not in names]
        for f in gone:
            os.remove(os.path.join(self.dir, f))
        if index != self.index or self.changed or gone:
            self.index = index
            os.makedirs(self.dir, exist_ok=True)
            with open(self.path + ".tmp", "w") as f:
                json.dump(index, f, indent=0, sort_keys=True)
            os.replace(self.path + ".tmp", self.path)


# ---- matching ----

# Short first names the contacts and Open States write differently ("William C. Galvin", "Bill Galvin").
NICK = {"bill": "william", "billy": "william", "will": "william", "mike": "michael", "jim": "james", "jimmy": "james",
        "tom": "thomas", "tommy": "thomas", "bob": "robert", "rob": "robert", "bobby": "robert", "dick": "richard",
        "rick": "richard", "ted": "edward", "ed": "edward", "tony": "anthony", "peggy": "margaret", "peg": "margaret",
        "kathy": "kathleen", "jack": "john", "chuck": "charles", "liz": "elizabeth", "beth": "elizabeth",
        "becky": "rebecca", "pat": "patricia", "patty": "patricia", "sam": "samuel", "joe": "joseph", "don": "donald",
        "rod": "rodney", "nick": "nicholas", "andy": "andrew", "drew": "andrew", "dan": "daniel", "dave": "david",
        "jen": "jennifer", "jenn": "jennifer", "matt": "matthew", "chris": "christopher", "steve": "steven",
        "jeff": "jeffrey", "greg": "gregory", "ken": "kenneth", "ron": "ronald", "larry": "lawrence", "jerry": "gerald",
        "nate": "nathan", "debbie": "deborah", "deb": "deborah", "debra": "deborah"}

# A new member with the last one's surname and seat (a husband or wife): not the person Open States still lists.
NOT_SAME = {("Brenden Kelley", "Ann Kelley"), ("Jane L. Sauter", "Mark Sauter"), ("Joe Cohenour", "Jill Cohenour")}


def match(seat, p, people, used, strict=False):
    """The Open States record for a contacts member: same house, then the surname, then the district or first name.
    strict: the state's seats and Open States' districts are the same numbers (`numbered()`), so a different district
    rules a record out (a new member who shares a surname with someone the copy still lists)."""
    chamber = {"S": "upper", "L": "legislature"}.get(seat[0], "lower")
    mine = norm(p.get("name")) or norm(p.get("key"))
    if not mine:
        return None
    last, first = mine[-1], mine[0]
    dist = digits(seat[2:])
    cands = [i for i, r in enumerate(people) if i not in used and r["chamber"] == chamber
             and (p.get("name"), r["name"]) not in NOT_SAME]

    def surname(r):
        theirs = norm(r["family"]) or norm(r["name"])[-1:]
        return last in theirs or (theirs and theirs[-1] in mine[1:]) or last in norm(r["name"])

    def firstname(r):
        g = norm(r["given"]) + norm(r["name"])[:1]
        return first in g or any(x[:1] == first[:1] and (x.startswith(first) or first.startswith(x)) for x in g) \
            or any(NICK.get(x) == first or NICK.get(first) == x for x in g)

    def initial(r):
        return any(x[:1] == first[:1] for x in norm(r["given"]) + norm(r["name"])[:1])

    # (District numbers are compared only where both are numbers: MA's and VT's districts are names.)
    same_dist = lambda r: dist is not None and digits(r["district"]) == dist
    if strict:
        cands = [i for i in cands if same_dist(people[i])]
    for test in (lambda r: surname(r) and firstname(r) and same_dist(r),
                 lambda r: surname(r) and same_dist(r),
                 lambda r: surname(r) and firstname(r),
                 lambda r: surname(r) and initial(r)):
        hits = [i for i in cands if test(people[i])]
        if len(hits) == 1:
            return hits[0]
    return None


def numbered(people, recs):
    """The houses whose seats ("H:12", "H:12a") carry Open States' district numbers: for 90% of their members found
    by name (not MA's or VT's named districts, AK's lettered Senate seats, MN's House seats counted 1-134)."""
    same, n = Counter(), Counter()
    for seat, p in people.items():
        i = match(seat, p, recs, set())
        if i is not None:
            n[seat[0]] += 1
            same[seat[0]] += digits(seat[2:]) == digits(recs[i]["district"])
    return {h for h in n if same[h] >= 0.9 * n[h]}


def contacts_files(folder):
    # (New York's contacts are in data/ itself, beside its other old files: its photo files in data/ny, 2026-12-21.)
    if os.path.basename(os.path.normpath(folder)) == "ny":
        folder = os.path.dirname(os.path.normpath(folder))
    return sorted(glob.glob(os.path.join(folder, "contacts_*.json")))


def own_folder(folder):
    """Where a state's photo files are: its data folder, New York's data/ny (its profile's DATA is data/ itself, which its
    download job doesn't keep whole)."""
    f = os.path.normpath(folder)
    return os.path.join(f, "ny") if os.path.basename(f) == "data" else f


def build(folder, st, src, check=lambda url: None, roster=None, fallback=None):
    """{"<house>|<name key>": url} for members whose contacts have no photo. check(url) "bad" leaves a photo out.
    fallback: filled with the photo an API photo (`API_PHOTOS`) replaced, used until its small copy is made."""
    out = {}
    fallback = {} if fallback is None else fallback
    for path in contacts_files(folder):
        people = json.load(open(path)).get("people", {})
        if st == "us":
            have = set(src["data"])
            for seat, p in people.items():
                url = f"https://unitedstates.github.io/images/congress/225x275/{p['id']}.jpg"
                if not p.get("image") and p.get("id") in have:  # (in the project's own file list)
                    out[f"{seat[0]}|{p['key']}"] = url
            continue
        recs = src["data"]
        used, strict = set(), numbered(people, recs)
        session = int(re.search(r"(\d{4})", os.path.basename(path)).group(1))
        for seat, p in sorted(people.items()):
            # (A Ballotpedia photo in the state's own files, from Open States' records, is looked past too: 2026-12-29, 146
            # members kept one that way, uncounted. It stays only when nothing official turns up, below.)
            bp = p.get("image") if ballotpedia(p.get("image") or "") else None
            if p.get("image") and not bp and not dead_own(folder, check, p["image"]):
                continue
            i = match(seat, p, recs, used, seat[0] in strict)
            url = None
            if i is not None:
                used.add(i)
                url = https(recs[i]["image"]) if official(recs[i]["image"]) else None
                if url and not seat_photo_ok(st, seat, url):
                    url = None
            # The legislature's own (only for the newest contacts: Louisiana's is whoever holds the seat now), when it
            # answers with an image.
            newest = path == contacts_files(folder)[-1]
            own = PATTERNS[st](seat, p, session, folder) if st in PATTERNS and newest else None
            listed = (roster or {}).get(seat) if newest else None
            if isinstance(listed, list):  # ([url, name]: only for the member of that name)
                listed = listed[0] if listed[1] and same_person(p, [listed[1]]) else None

            # (Where the API's portrait isn't there yet, the caucus's photo until it is.)
            if own and listed and own.startswith(API_PHOTOS) and not url:
                url = listed
            own = own or listed
            if own and st in FILL and url and not ballotpedia(url) and check(url) in ("ok", "big"):
                own = None
            # (The legislature's own address for the member's picture is taken at its word when its server doesn't answer
            # GitHub ("net"): New Hampshire's first, every state's since 2026-12-25, when Wisconsin's server gave no answer
            # for five members' files that load in a browser. A page whose photo doesn't load shows initials.)
            if own and check(own) in ("ok", "big", "net"):
                if own.startswith(API_PHOTOS) and url and check(url) != "bad":
                    fallback[f"{seat[0]}|{p['key']}"] = url
                url = own
            elif own and not url:
                # (Why a member is left without the legislature's own photo, in the log: 2026-12-25.)
                print(f"{st}: {p.get('name')}'s photo {own} left out: {check(own)!r}")
            url = url if url and check(url) != "bad" else None
            if bp and (not url or ballotpedia(url)):
                url = bp
            if url:
                out[f"{seat[0]}|{p['key']}"] = url
    return out


_DEAD = {}   # {folder: {url}}: contacts' own photos that answered 404 or a web page this run (dead_own())


def dead_own(folder, check, url):
    """Whether a member's photo from the state's own files is gone (2026-12-29, the links check: Ohio's and Montana's
    answered 404, and a contacts photo was never asked, so it also kept the other sources from being tried). Only an
    address actually asked that answered 404 or a web page: one robots.txt bars is never asked, and a heavy photo is still
    a photo."""
    if not url or not allowed(url) or url.startswith(API_PHOTOS):
        return False
    if check(url) == "bad" and check.size(url) <= BIG:
        _DEAD.setdefault(folder, set()).add(url)
        return True
    return False


def own_image(folder, p):
    """The member's photo from the state's own files, unless it's gone (photos.json's "dead") or Ballotpedia's."""
    u = p.get("image")
    if u and ballotpedia(u):
        return None  # (not official: build() keeps it in photos.json only when nothing better was found)
    return None if u and (u in _DEAD.get(folder, ()) or u in _read(folder).get("dead", [])) else u


def refresh(folder, force=False):
    began = time.time()
    st = os.path.basename(os.path.normpath(folder))
    if not re.fullmatch(r"[a-z]{2,3}", st) or not os.path.isdir(folder) or not contacts_files(folder):
        return
    if st == "ny":
        # (New York's members have the Senate's and the Assembly's own photos; only its members-elect are looked for here,
        # 2026-12-21: it was skipped whole before.)
        return refresh_incoming_only(folder, st, began)
    src = source(folder, st, force)
    if not src:
        return
    # (Hosts with a crawl delay get more time: New Hampshire's 200 photos at 11 seconds take several runs. Under the
    # step's 8 minutes: a run stopped there would save nothing.)
    check = Checks(folder, budget=200 if st in ("nh", "fl") else 150)
    fallback = {}
    roster = rosters(folder, st, force)
    images = build(folder, st, src, check, roster, fallback)
    if st in PAGES:
        people = json.load(open(contacts_files(folder)[-1])).get("people", {})
        # (A Ballotpedia photo counts as missing (2026-12-19, the owner): its non-commercial terms don't suit a paid
        # tier, so the member's own page is tried for an official one first.)
        # (In PAGES_FIRST's states every member's page, those without an official photo first.)
        first = PAGES_FIRST.get(st, False)
        lacking = sorted((seat, p) for seat, p in people.items() if not own_image(folder, p)
                         and not_official(images.get(f"{seat[0]}|{p.get('key')}")))
        rest = sorted((seat, p) for seat, p in people.items() if first is not False and (first is None or seat[0] == first)
                      and not own_image(folder, p) and (seat, p) not in lacking)
        more = member_pages(folder, st, lacking + rest)
        if more:
            images = build(folder, st, src, check, {**roster, **more}, fallback)
    check.save()
    # Heavy photos: their small copies, else left out (not made yet: the next run makes more; over MAX_SMALL; Ballotpedia's).
    small, heavy = Small(folder), sorted({u for u in images.values() if check(u) == "big"})
    names = {}
    for url in heavy:
        if len(names) >= MAX_SMALL:
            print(f"{st}: over {MAX_SMALL} heavy photos; the rest left out (MAX_SMALL)")
            break
        name = small.name(url, check.size(url))
        if name:
            names[url] = name
    small.save(set(heavy))
    # (An API photo without its copy yet: the photo it replaced, until the copy is made.)
    images = {k: (fallback.get(k, u) if u.startswith(API_PHOTOS) and u not in names else u) for k, u in images.items()}
    # (Until its copy is made, a photo up to LINK_MAX is linked as before.)
    images = {k: u for k, u in images.items() if u not in heavy or u in names
              or (check.size(u) <= LINK_MAX and not u.startswith(API_PHOTOS))}
    if heavy:
        print(f"{st}: {len(heavy)} heavy photos, {len(names)} with small copies ({small.made} made this run)")
    # Members still without one: Wikidata's portrait, from Commons (light thumbnails: never shrunk).
    try:
        # (Within the step's 8 minutes: what's left of RUN_SECONDS, else only the answers already saved.)
        credits = add_wikidata(folder, st, images, max(0, min(WD_SECONDS, began + RUN_SECONDS - time.time())))
    except Exception as e:  # (the photos found so far still count)
        print(f"{st}: Wikidata fallback failed ({str(e)[:120]})")
        credits = {}
    # The members elected in 2026 not in office yet (2026-12-12): their pages' photos, the same way (add_incoming()).
    coming = {}
    try:
        coming, more = add_incoming(folder, st, images, max(0, min(60, began + RUN_SECONDS - time.time())))
        credits.update(more)
    except Exception as e:
        print(f"{st}: members-elect's photos not looked for ({str(e)[:120]})")
        coming = _read(folder).get("incoming", {})  # (the last ones found)
        credits.update({u: c for u, c in _read(folder).get("credits", {}).items() if u in coming.values()})
    path = os.path.join(folder, "photos.json")
    out = {"source": "unitedstates/images" if st == "us" else "Open States people", "fetched": src.get("fetched"),
           "images": dict(sorted(images.items()))}
    if _DEAD.get(folder):
        out["dead"] = sorted(_DEAD[folder])
        print(f"{st}: {len(_DEAD[folder])} photos from the state's own files gone (404 or a web page); others tried instead")
    if names:
        out["small"] = dict(sorted(names.items()))
    if coming:
        out["incoming"] = dict(sorted(coming.items()))
    if credits:
        out["credits"] = dict(sorted(credits.items()))
    try:
        same = json.load(open(path)) == out
    except (OSError, ValueError):
        same = False
    if not same:
        with open(path + ".tmp", "w") as f:
            json.dump(out, f, indent=0, sort_keys=True)
        os.replace(path + ".tmp", path)
    print(f"{st}: {len(images)} photos added{'' if not same else ' (unchanged)'}")
    # (For the move off Ballotpedia's photos before a paid tier (notes/todo.md): how many are left.)
    print(f"{st}: Ballotpedia photos left: {sum(1 for u in images.values() if ballotpedia(u))}")


# ---- Wikidata and Wikimedia Commons: the last resort ----
#
# For members still without a photo (no contacts' own, no official or Ballotpedia one robots.txt lets us use), the
# portrait Wikidata gives them (P18), linked as a Commons thumbnail, with its author and license for the credit.
# Each state's members of each house are one SPARQL query (people holding the house's member position, P39, with the
# district (P768) and dates of each term), asked monthly; members not found there are looked up by name, once a month
# each, and kept only when one person has that name and their description names the state's legislature.
# (query.wikidata.org's and commons.wikimedia.org's robots.txt disallow /sparql and /w/ for crawlers; these are the
# query service and API Wikimedia offers programs, used here as its User-Agent policy and API etiquette ask: an honest
# User-Agent, one request at a time, a second apart, maxlag. The photos themselves are on upload.wikimedia.org, which
# robots.txt allows.)

WD_UA = {"User-Agent": "StateBillTracker/1.0 (https://statebilltracker.org/; legislators' photos, a monthly request) "
                       "Python-urllib"}
MONTH = 30 * 86400
WD_SECONDS = 120  # of asking Wikidata and Commons a run; the rest waits for the next run
RUN_SECONDS = 420  # a state's whole photos run (download.yml's step stops it at 8 minutes)
WD_WIDTH = 330  # pixels: one of Wikimedia's standard thumbnail widths (https()), over WIDTH
# Each house's member position on Wikidata ("member of the Colorado House of Representatives"), by the seat's first
# letter: "S" the upper house, "L" Nebraska's Legislature, "B" the Council of the District of Columbia, any other the
# lower house ("H", "A"). Found by their "subclass of" (member of United States state lower house; state senator) and
# "applies to jurisdiction" (the state), checked by name, 2026-11-22.
POSITIONS = {
    "al": ("Q18648747", "Q20058764"), "ak": ("Q26265831", "Q21360107"), "az": ("Q17486298", "Q21360913"),
    "ar": ("Q19681513", "Q21361754"), "ca": ("Q18180908", "Q19690441"), "co": ("Q17485005", "Q20064489"),
    "ct": ("Q18763331", "Q19831739"), "de": ("Q22679266", "Q21362489"), "fl": ("Q18342844", "Q19961062"),
    "ga": ("Q17548315", "Q20065663"), "hi": ("Q19319643", "Q20058751"), "id": ("Q17546641", "Q18655026"),
    "il": ("Q17495450", "Q20058778"), "in": ("Q18190880", "Q19362907"), "ia": ("Q17486706", "Q18707052"),
    "ks": ("Q17487134", "Q19617175"), "ky": ("Q20065966", "Q20066070"), "la": ("Q17355090", "Q18091440"),
    "me": ("Q18713970", "Q18342769"), "md": ("Q20064986", "Q20064926"), "ma": ("Q17342542", "Q20058776"),
    "mi": ("Q18654736", "Q18675883"), "mn": ("Q17505193", "Q21363942"), "ms": ("Q17487661", "Q18195558"),
    "mo": ("Q18131809", "Q21364537"), "mt": ("Q17496847", "Q21365323"), "nv": ("Q18341124", "Q20064517"),
    "nh": ("Q21971205", "Q19264592"), "nj": ("Q18536527", "Q19385767"), "nm": ("Q17631457", "Q20658713"),
    "ny": ("Q20058770", "Q18691526"), "nc": ("Q18089655", "Q19727887"), "nd": ("Q19360961", "Q21366730"),
    "oh": ("Q17502533", "Q20065429"), "ok": ("Q18925362", "Q21367377"), "or": ("Q19360415", "Q19689183"),
    "pa": ("Q14616716", "Q18199902"), "ri": ("Q20058759", "Q19397347"), "sc": ("Q19754409", "Q18676729"),
    "sd": ("Q19360976", "Q6814783"), "tn": ("Q18538054", "Q18534307"), "tx": ("Q18604553", "Q18565274"),
    "ut": ("Q18810381", "Q20065565"), "vt": ("Q17484018", "Q20065418"), "va": ("Q20065408", "Q18604340"),
    "wa": ("Q17598395", "Q20065405"), "wv": ("Q19772501", "Q21368444"), "wi": ("Q18526160", "Q17602055"),
    "wy": ("Q18341783", "Q19394559"), "us": ("Q13218630", "Q4416090"),
}
ONE_HOUSE = {"ne": ("L", "Q20065395"), "dc": ("B", "Q54855275")}
STATE_NAMES = {
    "al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California", "co": "Colorado",
    "ct": "Connecticut", "de": "Delaware", "fl": "Florida", "ga": "Georgia", "hi": "Hawaii", "id": "Idaho",
    "il": "Illinois", "in": "Indiana", "ia": "Iowa", "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana", "me": "Maine",
    "md": "Maryland", "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota", "ms": "Mississippi", "mo": "Missouri",
    "mt": "Montana", "ne": "Nebraska", "nv": "Nevada", "nh": "New Hampshire", "nj": "New Jersey", "nm": "New Mexico",
    "ny": "New York", "nc": "North Carolina", "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma", "or": "Oregon",
    "pa": "Pennsylvania", "ri": "Rhode Island", "sc": "South Carolina", "sd": "South Dakota", "tn": "Tennessee",
    "tx": "Texas", "ut": "Utah", "vt": "Vermont", "va": "Virginia", "wa": "Washington", "wv": "West Virginia",
    "wi": "Wisconsin", "wy": "Wyoming", "dc": "District of Columbia", "us": "United States"}
# Files that aren't portraits (a signature, a coat of arms), whatever P18 says.
NOT_PORTRAIT = re.compile(r"(?i)signature|autograph|logo|seal|coat of arms|flag|map\b|\.(svg|pdf|djvu|webm|ogv)$")


def position_of(st, seat):
    if st in ONE_HOUSE:
        return ONE_HOUSE[st][1]
    pair = POSITIONS.get(st)
    return pair and (pair[1] if seat[0] == "S" else pair[0])


def wd_get(url, data=None, headers=None):
    pace(url, 1)
    req = urllib.request.Request(url, data=data, headers={**WD_UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def sparql(q):
    try:
        return _sparql(q)
    except urllib.error.HTTPError as e:
        if e.code not in (500, 502, 503, 504):
            raise
        time.sleep(10)  # (the query service is busy now and then: once more, a little later)
        return _sparql(q)


def _sparql(q):
    return wd_get("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": q}).encode(),
                  {"Accept": "application/sparql-results+json",
                   "Content-Type": "application/x-www-form-urlencoded"})["results"]["bindings"]


def qid(uri):
    return (uri or "").rsplit("/", 1)[-1]


def file_name(uri):
    """"Name.jpg" from a Special:FilePath address (as SPARQL gives P18)."""
    return urllib.parse.unquote(uri.rsplit("/", 1)[-1]).replace("_", " ") if uri else ""


def holders(st):
    """{qid: {"names": [..], "desc", "image", "born" (year), "died", "terms": [[house letter, start, end, district
    label]]}}: everyone Wikidata says held one of the state's member positions with a term ending in 2019 or later, or
    with no end, leaving out people who died before 2019 or were born before 1930. One query a house for the terms,
    then the people's names and photos 300 at a time (one query for everything timed out for the biggest houses:
    Massachusetts's, Iowa's, the U.S. House)."""
    pos = ({ONE_HOUSE[st][0]: ONE_HOUSE[st][1]} if st in ONE_HOUSE else
           {"H": POSITIONS[st][0], "S": POSITIONS[st][1]})
    out = {}
    for house, position in pos.items():
        q = """
SELECT ?person ?start ?end ?distL WHERE {
  ?person p:P39 ?stmt. ?stmt ps:P39 wd:%s.
  OPTIONAL { ?stmt pq:P582 ?end }
  FILTER(!BOUND(?end) || ?end >= "2019-01-01T00:00:00Z"^^xsd:dateTime)
  FILTER NOT EXISTS { ?person wdt:P570 ?died. FILTER(?died < "2019-01-01T00:00:00Z"^^xsd:dateTime) }
  FILTER NOT EXISTS { ?person wdt:P569 ?born. FILTER(?born < "1930-01-01T00:00:00Z"^^xsd:dateTime) }
  OPTIONAL { ?stmt pq:P580 ?start }
  OPTIONAL { ?stmt pq:P768 ?dist. OPTIONAL { ?dist rdfs:label ?distL. FILTER(LANG(?distL) = "en") } }
}""" % position
        for b in sparql(q):
            r = {k: v["value"] for k, v in b.items()}
            p = out.setdefault(qid(r["person"]), {"names": [], "desc": "", "image": "", "born": "", "died": "", "terms": []})
            term = [house, r.get("start", "")[:10], r.get("end", "")[:10], r.get("distL", "")]
            if term not in p["terms"]:
                p["terms"].append(term)
    ids = sorted(out)
    for i in range(0, len(ids), 300):
        q = """
SELECT ?person ?desc ?img ?born ?died
       (GROUP_CONCAT(DISTINCT ?label; separator="|") AS ?labels) (GROUP_CONCAT(DISTINCT ?alias; separator="|") AS ?aliases) WHERE {
  VALUES ?person { %s }
  OPTIONAL { ?person rdfs:label ?label. FILTER(LANG(?label) = "en" || LANG(?label) = "mul") }
  OPTIONAL { ?person skos:altLabel ?alias. FILTER(LANG(?alias) = "en") }
  OPTIONAL { ?person schema:description ?desc. FILTER(LANG(?desc) = "en") }
  OPTIONAL { ?person wdt:P18 ?img }
  OPTIONAL { ?person wdt:P569 ?born }
  OPTIONAL { ?person wdt:P570 ?died }
} GROUP BY ?person ?desc ?img ?born ?died""" % " ".join("wd:" + x for x in ids[i:i + 300])
        for b in sparql(q):
            r = {k: v["value"] for k, v in b.items()}
            p = out[qid(r["person"])]
            for n in (r.get("labels") or "").split("|") + (r.get("aliases") or "").split("|"):
                if n and n not in p["names"]:
                    p["names"].append(n)
            p["desc"] = p["desc"] or r.get("desc", "")
            p["image"] = p["image"] or file_name(r.get("img"))
            p["born"] = p["born"] or r.get("born", "")[:4]
            p["died"] = p["died"] or r.get("died", "")[:10]
    return out


def by_names(names):
    """{name: [[qid, description, image file], ...]}: people (humans) with that English label or alias."""
    values = " ".join(json.dumps(n) + lang for n in names for lang in ("@en", "@mul"))
    q = """
SELECT ?name ?person ?desc ?img WHERE {
  VALUES ?name { %s }
  { ?person rdfs:label ?name } UNION { ?person skos:altLabel ?name }
  ?person wdt:P31 wd:Q5.
  OPTIONAL { ?person schema:description ?desc. FILTER(LANG(?desc) = "en") }
  OPTIONAL { ?person wdt:P18 ?img }
}""" % values
    out = {n: {} for n in names}
    for b in sparql(q):
        r = {k: v["value"] for k, v in b.items()}
        same = out.setdefault(r["name"], {})
        q_ = qid(r["person"])
        old = same.get(q_, [q_, "", ""])
        same[q_] = [q_, old[1] or r.get("desc", ""), old[2] or file_name(r.get("img"))]
    return {n: list(v.values()) for n, v in out.items()}


def commons_info(files):
    """{file: {"src", "page", "author", "license", "about"}} from Commons' imageinfo, 50 files a request."""
    out = {}
    files = sorted(set(f for f in files if f))
    for i in range(0, len(files), 50):
        part = files[i:i + 50]
        q = urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo",
                                    "iiprop": "url|extmetadata", "iiurlwidth": WD_WIDTH, "maxlag": 5,
                                    "titles": "|".join("File:" + f for f in part),
                                    "iiextmetadatafilter": "Artist|LicenseShortName|ImageDescription|ObjectName"})
        data = wd_get("https://commons.wikimedia.org/w/api.php?" + q).get("query", {})
        asked = {"File:" + f: f for f in part}
        for n in data.get("normalized", []):
            asked[n["to"]] = asked.get(n["from"], n["from"][5:])
        for p in data.get("pages", []):
            info = (p.get("imageinfo") or [{}])[0]
            f = asked.get(p["title"], p["title"][5:])
            if not info.get("thumburl"):
                out[f] = {}
                continue
            m = info.get("extmetadata", {})
            val = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.get(k, {}).get("value", "") or "")).strip()
            author = val("Artist")
            if re.match(r"(?i)unknown author", author):
                author = ""
            out[f] = {"src": https(info["thumburl"].split("?")[0]), "page": info.get("descriptionurl", ""),
                      "author": author[:120].rstrip(". "), "license": val("LicenseShortName"),
                      "about": (val("ObjectName") + " | " + val("ImageDescription"))[:240]}
    return out


def commons_titled(name):
    """Commons files (File: namespace) whose title has this name, from Commons's own search (one request)."""
    q = urllib.parse.urlencode({"action": "query", "format": "json", "list": "search", "srnamespace": 6,
                                "srsearch": f'intitle:"{name}"', "srlimit": 20, "maxlag": 5})
    return [x["title"][5:] for x in wd_get("https://commons.wikimedia.org/w/api.php?" + q).get("query", {}).get("search", [])]


# Words a portrait's file title may have besides the member's name, the state's name and years (2026-12-03):
# "Colorado State Senator Marc Catlin 2025 (cropped).jpg". Any other word (a second person, "signs", "rally") and the
# file isn't taken: only a title that is plainly this member's portrait.
TITLE_WORDS = set("state senator senate representative representatives rep house of the member assembly assemblymember "
                  "assemblyman assemblywoman delegate legislator legislature general district official portrait "
                  "headshot photo cropped crop st nd rd th jpg jpeg png tif tiff webp hon honorable".split())
TITLE_OFFICE = re.compile(r"(?i)\b(senat|representative|rep\b|house\b|assembly|delegate|legislat)")


def portrait_titled(st, p, files, state_elsewhere=False):
    """The file, of those Commons found by the member's name, whose title is only the member's name, the state's name,
    their office and a year (`TITLE_WORDS`): (cropped) ones first, then the newest year; None when there's none.
    state_elsewhere: titles without the state's name too ("Representative Jarvis Caldwell (cropped).jpg"), for the
    caller to keep only one whose description on Commons names the state."""
    state = norm(STATE_NAMES.get(st, ""))
    mine = set(norm(p.get("name")) + norm(p.get("key")))
    nick = re.search(r"[\"“(]([^\"”)]+)[\"”)]", p.get("name") or "")
    mine |= set(norm(nick.group(1))) if nick else set()
    ok = []
    for f in files:
        if NOT_PORTRAIT.search(f) or not re.search(r"(?i)\.(jpe?g|png|tiff?|webp)$", f):
            continue
        words = norm(re.sub(r"\.\w+$", "", f).replace("(", " ").replace(")", " "))
        if not state or not (state_elsewhere or all(w in words for w in state)) or not TITLE_OFFICE.search(f):
            continue
        if not same_person(p, [" ".join(w for w in words if w in mine)]):
            continue
        if any(w not in mine and w not in state and w not in TITLE_WORDS for w in words):
            continue
        ok.append(f)
    years = lambda f: max([int(y) for y in re.findall(r"\b(?:19|20)\d\d\b", f)] or [0])
    ok.sort(key=lambda f: ("crop" not in f.lower(), -years(f), len(f)))
    return ok[0] if ok else None


def names_of(p):
    """A member's name as Wikidata may write it: "Carl L. Anderson", "Carl Anderson", the nickname in quotes."""
    name = re.sub(r"\s+", " ", (p.get("name") or "").replace(" ", " ")).strip()
    out = [name]
    plain = re.sub(r"\s*[\"“(][^\"”)]*[\"”)]\s*", " ", name).strip()
    words = [w for i, w in enumerate(plain.split()) if i == 0 or not re.fullmatch(r"[A-Z]\.?", w)]
    out += [plain, " ".join(words)]
    words = [w for w in words if not re.fullmatch(r"(?i)(jr|sr|ii|iii|iv)\.?,?", w)]
    out.append(" ".join(words).rstrip(","))
    nick = re.search(r"[\"“(]([^\"”)]+)[\"”)]", name)
    if nick and len(words) > 1:
        out.append(f"{nick.group(1)} {words[-1]}")
    return [n for i, n in enumerate(out) if n and n not in out[:i]]


def same_person(p, names):
    """Whether a contacts member and a Wikidata person's names fit: the same surname and a first name (or nickname, or
    another given name) that fits."""
    mine = norm(p.get("name")) or norm(p.get("key"))
    if not mine:
        return False
    last, first, given = mine[-1], mine[0], set(w for w in mine[:-1] if len(w) > 1)
    for n in names:
        theirs = norm(n)
        if len(theirs) < 2:
            continue
        if not (theirs[-1] == last or last in theirs[1:] or theirs[-1] in mine[1:]):
            continue
        f = theirs[0]
        if f == first or NICK.get(f) == first or NICK.get(first) == f or NICK.get(f, 1) == NICK.get(first, 2) \
                or (min(len(f), len(first)) >= 3 and (f.startswith(first) or first.startswith(f))) \
                or given & set(w for w in theirs[:-1] if len(w) > 1):
            return True
    return False


class Wiki:
    """The fallback's answers, data/<state>/photos_wikidata.json: {"t", "holders", "names": {name: [t, [candidates]]},
    "files": {file: [t, info]}}, each asked again after a month; a failed request keeps the last copy."""
    def __init__(self, folder, st, budget=WD_SECONDS, file="photos_wikidata.json"):
        self.st, self.path = st, os.path.join(folder, file)
        try:
            self.d = json.load(open(self.path))
        except (OSError, ValueError):
            self.d = {}
        self.until = time.time() + budget
        self.changed = False

    def busy(self):
        return time.time() > self.until

    def holders(self):
        if (not self.d.get("holders") or time.time() - self.d.get("t", 0) > MONTH) and not self.busy():
            try:
                h = holders(self.st)
                if h or not self.d.get("holders"):
                    self.d.update(t=int(time.time()), holders=h)
                    self.changed = True
            except Exception as e:
                print(f"{self.st}: Wikidata's members didn't load ({str(e)[:100]}); kept the last copy")
        return self.d.get("holders") or {}

    def names(self, wanted, ask_=None):
        """ask_: the lookup (by_names(); elect_names() for the members-elect)."""
        ask_ = ask_ or by_names
        cache = self.d.setdefault("names", {})
        ask = sorted(n for n in wanted if n not in cache or time.time() - cache[n][0] > MONTH)
        for i in range(0, len(ask), 20):
            if self.busy():
                break
            try:
                got = ask_(ask[i:i + 20])
            except Exception as e:
                print(f"{self.st}: Wikidata's names didn't load ({str(e)[:100]})")
                break
            for n in ask[i:i + 20]:
                cache[n] = [int(time.time()), got.get(n, [])]
            self.changed = True
        return {n: cache[n][1] for n in wanted if n in cache}

    def files(self, wanted):
        cache = self.d.setdefault("files", {})
        ask = sorted(f for f in wanted if f not in cache or time.time() - cache[f][0] > MONTH)
        for i in range(0, len(ask), 50):
            if self.busy():
                break
            try:
                got = commons_info(ask[i:i + 50])
            except Exception as e:
                print(f"{self.st}: Commons didn't answer ({str(e)[:100]})")
                break
            for f in ask[i:i + 50]:
                if f in got:
                    cache[f] = [int(time.time()), got[f]]
            self.changed = True
        return {f: cache[f][1] for f in wanted if f in cache and cache[f][1]}

    def titled(self, wanted):
        """{name: [file, ...]}: Commons files whose title has the name (`commons_titled()`), asked monthly."""
        cache = self.d.setdefault("titled", {})
        for n in sorted(n for n in wanted if n not in cache or time.time() - cache[n][0] > MONTH):
            if self.busy():
                break
            try:
                cache[n] = [int(time.time()), commons_titled(n)]
            except Exception as e:
                print(f"{self.st}: Commons's search didn't answer ({str(e)[:100]})")
                break
            self.changed = True
        return {n: cache[n][1] for n in wanted if n in cache}

    def save(self, names, files, titled=()):
        """Saved when something was asked; names and files no longer wanted are dropped."""
        self.d["names"] = {n: v for n, v in self.d.get("names", {}).items() if n in names}
        self.d["titled"] = {n: v for n, v in self.d.get("titled", {}).items() if n in titled}
        self.d["files"] = {f: v for f, v in self.d.get("files", {}).items() if f in files}
        if not self.changed:
            return
        with open(self.path + ".tmp", "w") as f:
            json.dump(self.d, f, indent=0, sort_keys=True)
        os.replace(self.path + ".tmp", self.path)


def legislature_words(st, house):
    """Whether a Wikidata description names this state's legislature (and the member's house, when it says)."""
    state = STATE_NAMES.get(st, "")
    if st == "us":
        return lambda d: bool(re.search(r"(?i)\b(congress(wo)?man|u\.?s\.? (representative|senator)|united states "
                                        r"(representative|senator)|member of the u\.?s\.? house)", d))
    upper, lower = r"senat", r"house|assembly|delegate|representative"
    house_re = {"S": upper, "L": upper + "|legislat", "B": r"council"}.get(house, lower)
    return lambda d: bool(state and state.lower() in d.lower() and re.search(r"(?i)" + house_re, d)
                          and not re.search(r"(?i)\b(u\.?s\.?|united states|congress)", d))


def wikidata(folder, st, wanted, budget=WD_SECONDS):
    """{"<house>|<name key>": (file, how)} for wanted members ([(seat, person, session)]), from Wikidata: someone who
    held the member's house's position in a term reaching the session, with a fitting name (and district, where the
    house's Wikidata districts are its seat numbers), and no other such person; else one person by that exact name whose
    description names the state's legislature. Returns (found, Wiki) so the caller can save it."""
    w = Wiki(folder, st, budget)
    if not wanted or (st not in POSITIONS and st not in ONE_HOUSE):
        return {}, w
    people = w.holders()
    found, unresolved = {}, []
    cands = {}
    for seat, p, session in wanted:
        pos_house = seat[0] if st in ONE_HOUSE else ("S" if seat[0] == "S" else "H")
        begun = f"{session}-01-01"
        same, other = [], []
        for q, r in people.items():
            # (Not someone who died before the session, or was born before 1930: a namesake from long ago, whose
            # terms Wikidata often has without dates.)
            if (r.get("died") and r["died"] < begun) or (r.get("born") and r["born"] < "1930") \
                    or not same_person(p, r["names"]):
                continue
            mine = [t for t in r["terms"] if t[0] == pos_house and (not t[2] or t[2] >= begun)]
            if mine:
                same.append((q, mine))
            elif r.get("born") or any(t[1] >= "2000" or t[2] for t in r["terms"]):
                other.append((q, []))
        # Someone Wikidata has only in the other house (a representative since elected to the Senate, the statement not
        # yet added) counts when no one fits in the member's own house; districts aren't compared then. (One with only
        # undated terms there is checked by name below: the only person of that name.)
        cands[(seat, p["key"], session)] = same or other
    # Districts count where the house's Wikidata districts are its seat numbers (90% of the single matches agree).
    agree, n = Counter(), Counter()
    for (seat, key, session), c in cands.items():
        ds = {digits(t[3]) for t in (c[0][1] if len(c) == 1 else []) if digits(t[3])}
        if ds and digits(seat[2:]):
            n[seat[0]] += 1
            agree[seat[0]] += digits(seat[2:]) in ds
    numbered_ = {h for h in n if n[h] >= 3 and agree[h] >= 0.9 * n[h]}
    for seat, p, session in wanted:
        c = cands[(seat, p["key"], session)]
        if seat[0] in numbered_ and digits(seat[2:]):
            # (A term with no district recorded doesn't rule a person out.)
            c = [x for x in c if any(not digits(t[3]) or digits(t[3]) == digits(seat[2:]) for t in x[1])] or []
            if len(c) > 1:
                exact = [x for x in c if any(digits(t[3]) == digits(seat[2:]) for t in x[1])]
                c = exact if len(exact) == 1 else c
        if len(c) > 1:
            # (Someone whose term has dates beats a namesake with none, often a member from long ago.)
            dated = [x for x in c if any(t[1] for t in x[1])]
            c = dated if len(dated) == 1 else c
        k = f"{seat[0]}|{p['key']}"
        if len(c) == 1:
            r = people[c[0][0]]
            if r["image"] and not NOT_PORTRAIT.search(r["image"]):
                found[k] = (r["image"], f"held the position: {c[0][0]} {r['names'][0]} ({r['desc']})")
        elif not cands[(seat, p["key"], session)]:
            # (Not when the district ruled the only ones out.)
            unresolved.append((seat, p))
    # Not found holding the position: one person by exactly that name, described as one of the state's legislators.
    names = {}
    for seat, p in unresolved:
        names[(seat, p["key"])] = names_of(p)
    answers = w.names(sorted({n for v in names.values() for n in v})) if names else {}
    for (seat, key), ns in names.items():
        k = f"{seat[0]}|{key}"
        if k in found or not all(n in answers for n in ns):
            continue
        c = {x[0]: x for n in ns for x in answers[n]}
        if len(c) != 1:
            continue
        q, desc, img = next(iter(c.values()))
        # (The only person of that name, who held a seat in this state's legislature, or is described as a member.)
        held = people.get(q)
        if held and ((held.get("died") and held["died"] < "2019") or (held.get("born") and held["born"] < "1930")):
            continue
        if img and (held or legislature_words(st, seat[0])(desc)) and not NOT_PORTRAIT.search(img):
            found[k] = (img, f"by name{', held a seat' if held else ''}: {q} ({desc})")
    w.names_asked = {n for v in names.values() for n in v}
    # (2026-12-03) Still none, for today's members: a Commons file whose title is plainly their portrait (`portrait_titled()`:
    # "Colorado State Senator Marc Catlin 2025 (cropped).jpg", a photo Wikidata's item doesn't name), found by Commons's
    # own search for "First Last" (and the nickname's), asked monthly.
    newest = max((s for _, _, s in wanted), default=0)
    searched = {}
    for seat, p, session in wanted:
        k = f"{seat[0]}|{p['key']}"
        if k in found or session != newest:
            continue
        words = [w for w in re.sub(r"\s*[\"“(][^\"”)]*[\"”)]\s*", " ", p.get("name") or "").split()
                 if not re.fullmatch(r"(?i)[A-Z]\.?|(jr|sr|ii|iii|iv)\.?,?", w)]
        nick = re.search(r"[\"“(]([^\"”)]+)[\"”)]", p.get("name") or "")
        ns = [f"{words[0]} {words[-1]}".rstrip(",")] if len(words) > 1 else []
        ns += [f"{nick.group(1)} {words[-1]}".rstrip(",")] if nick and len(words) > 1 else []
        searched[k] = (p, ns)
    titles = w.titled(sorted({n for _, ns in searched.values() for n in ns})) if searched else {}
    maybe = {}
    for k, (p, ns) in searched.items():
        files = [t for n in ns for t in titles.get(n, [])]
        f = portrait_titled(st, p, files)
        if f:
            found[k] = (f, "by the file's title on Commons")
        else:
            # (A title without the state's name: kept when the file's description on Commons names the state.)
            f = portrait_titled(st, p, files, state_elsewhere=True)
            if f:
                maybe[k] = f
    about = w.files(sorted(set(maybe.values()))) if maybe else {}
    for k, f in maybe.items():
        if STATE_NAMES.get(st, "~").lower() in (about.get(f) or {}).get("about", "").lower():
            found[k] = (f, "by the file's title on Commons, the state named in its description")
    w.titled_asked = {n for _, ns in searched.values() for n in ns}
    return found, w


def add_wikidata(folder, st, images, budget=WD_SECONDS):
    """Adds Commons photos for members of every contacts file that have none; returns {url: credit}."""
    wanted, seen = [], set()
    for path in reversed(contacts_files(folder)):  # (a member's newest session)
        session = int(re.search(r"(\d{4})", os.path.basename(path)).group(1))
        for seat, p in sorted(json.load(open(path)).get("people", {}).items()):
            k = f"{seat[0]}|{p.get('key')}"
            if own_image(folder, p) or not not_official(images.get(k)) or k in seen or not p.get("key"):
                continue
            seen.add(k)
            wanted.append((seat, p, session))
    found, w = wikidata(folder, st, wanted, budget)
    info = w.files(sorted({f for f, _ in found.values()}))
    credits = {}
    for k, (f, how) in found.items():
        i = info.get(f)
        if i and i.get("src", "").startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):
            images[k] = i["src"]
            credits[i["src"]] = {"file": f, "page": i["page"], "author": i["author"], "license": i["license"]}
    w.save(getattr(w, "names_asked", set()), {f for f, _ in found.values()}, getattr(w, "titled_asked", set()))
    if wanted:
        print(f"{st}: {len(credits)} of {len(wanted)} members without a photo (or with only Ballotpedia's) found on Wikidata")
    return credits


# ---- Members elected in 2026 who aren't in office yet (2026-12-12, the owner) ----
#
# Their small pages (build_data.py's incoming_page()) show a photo too: the one the state's own list of the new session's
# members gives (contacts_<next year>.json, matched above like everyone else's), else Wikidata's portrait (P18), as a
# Commons thumbnail with its credit. Wikidata rarely has the member's seat yet, so the person is found by name: a human
# with exactly that name (or a form of it, names_of()) who is tied to the seat's state and office (`elect_fits()`): a
# 2026 election in the state for that house (P3602, "2026 United States Senate election in Michigan"), the state
# legislature's member position (P39), or, for state legislators, a description naming the state as a politician
# ("Michigan politician"). Two such people of one name: neither (INCOMING_PICK settles it by hand). Kept in
# photos.json's "incoming" until the member is in the state's own list; answers in photos_incoming.json, a month.

# (state, name as the list writes it): the Wikidata id of the right person, checked by eye; None for no photo.
INCOMING_PICK = {
    # (Two entries, apparently one person; this one names his seat, the 129th Assembly district. Neither has a photo yet.)
    ("ny", "Maurice Brown"): "Q142144535",
}


def elect_names(names):
    """{name: [[qid, description, image file, politician (0/1), [2026+ election labels], [[position qid, start]]], ...]}:
    humans with that English label or alias, with what ties them to a seat."""
    values = " ".join(json.dumps(n) + lang for n in names for lang in ("@en", "@mul"))
    q = """
SELECT ?name ?person ?desc ?img ?pol (GROUP_CONCAT(DISTINCT ?eL; separator="|") AS ?els)
       (GROUP_CONCAT(DISTINCT CONCAT(STR(?pos), "@", STR(?start)); separator="|") AS ?held) WHERE {
  VALUES ?name { %s }
  { ?person rdfs:label ?name } UNION { ?person skos:altLabel ?name }
  ?person wdt:P31 wd:Q5.
  OPTIONAL { ?person schema:description ?desc. FILTER(LANG(?desc) = "en") }
  OPTIONAL { ?person wdt:P18 ?img }
  OPTIONAL { ?person wdt:P3602 ?e. ?e rdfs:label ?eL. FILTER(LANG(?eL) = "en" && CONTAINS(?eL, "202")) }
  OPTIONAL { ?person p:P39 ?s. ?s ps:P39 ?pos. OPTIONAL { ?s pq:P580 ?start } }
  BIND(EXISTS { ?person wdt:P106 wd:Q82955 } AS ?pol)
} GROUP BY ?name ?person ?desc ?img ?pol""" % values
    out = {n: {} for n in names}
    for b in sparql(q):
        r = {k: v["value"] for k, v in b.items()}
        same = out.setdefault(r["name"], {})
        q_ = qid(r["person"])
        old = same.get(q_, [q_, "", "", 0, [], []])
        els = sorted(set(old[4]) | {e for e in (r.get("els") or "").split("|") if e})
        held = [[qid(a), b_[:10]] for a, _, b_ in (h.partition("@") for h in (r.get("held") or "").split("|") if h)]
        same[q_] = [q_, old[1] or r.get("desc", ""), old[2] or file_name(r.get("img")),
                    int(old[3] or r.get("pol") == "true"), els, old[5] + [h for h in held if h not in old[5]]]
    return {n: list(v.values()) for n, v in out.items()}


def state_named(text, where):
    """Whether the text names the state ("Virginia", not "West Virginia"; "Kansas", not "Arkansas")."""
    return bool(where) and bool(re.search(r"(?<!West )\b" + re.escape(where) + r"\b", text or ""))


def elect_fits(st, house, where, c):
    """Whether Wikidata's person c (elect_names()) is tied to this seat: where, the state's name (the member's state, for
    Congress)."""
    q, desc, img, pol, els, held = c
    if re.search(r"\b1[89]\d\d\s*[-–]\s*(19|20)\d\d\b|\bdied\b", desc or ""):
        return False  # (someone of that name who died)
    us = st == "us"
    chamber = r"\bSenate\b" if house == "S" else r"\b(House|Assembly|Delegates|Legislature|Council)\b"
    ran = [e for e in els if re.search(r"\b202[6-9]\b", e) and state_named(e, where) and re.search(chamber, e)
           and bool(re.search(r"United States|U\.S\.", e)) == us]
    if ran:
        return True
    if us:
        return False  # (Congress's positions don't name the state: the election must)
    positions = set(POSITIONS.get(st, ())) | ({ONE_HOUSE[st][1]} if st in ONE_HOUSE else set())
    if any(p in positions for p, _ in held):
        return True
    return (state_named(desc, where) and not re.search(r"(?i)\b(united states|u\.s\.|congress)", desc)
            and (pol or re.search(r"(?i)politician|legislator|senator|representative|delegate|assembly", desc)) and True)


def incoming_members(folder, st):
    """[(house letter, name, name key, state's name)]: the members elected in 2026 for the next session who aren't in the
    state's newest list of today's members: states/elected_members_2026.json's, and those of a contacts file for a later
    session (contacts_2027.json) not in today's."""
    from fetch_contacts import name_key
    year = datetime.now(timezone.utc).year
    files = contacts_files(folder)
    year_of = lambda path: int(re.search(r"(\d{4})", os.path.basename(path)).group(1))
    now = [f for f in files if year_of(f) <= year]
    from states.seated import same_member
    today = [p.get("name") or "" for p in (json.load(open(now[-1])).get("people", {}).values() if now else [])]
    out, seen = [], set()

    def add(h, name, key, where):
        if key and (h, key) not in seen and not any(same_member(t, name) for t in today):
            seen.add((h, key))
            out.append((h, name, key, where))
    for path in files:
        if year_of(path) > year:
            for seat, p in sorted(json.load(open(path)).get("people", {}).items()):
                if not_official(p.get("image")):
                    add(seat[0], p.get("name") or "", p.get("key"), STATE_NAMES.get(st, ""))
    try:
        with open(os.path.join(HERE, "states", "elected_members_2026.json"), encoding="utf-8") as f:
            rows = (json.load(f).get(st) or {}).get("members") or []
    except (OSError, ValueError):
        rows = []
    for r in rows:
        h, name, where = (r[0], r[3], r[1]) if st == "us" else (r[0], r[2], STATE_NAMES.get(st, ""))
        add(h, name, name_key(name), where)
    return out


def refresh_incoming_only(folder, st, began):
    """photos.json with only the members-elect's photos (and their credits): New York's."""
    path = os.path.join(folder, "photos.json")
    try:
        coming, credits = add_incoming(folder, st, {}, max(0, min(60, began + RUN_SECONDS - time.time())))
    except Exception as e:
        print(f"{st}: members-elect's photos not looked for ({str(e)[:120]})")
        return
    # (Members whose photo in the state's own files is Ballotpedia's: the Assembly's own headshot (PAGES), else that
    # photo still, 2026-12-29; the Senate's site refuses programs.)
    images = {}
    try:
        people = json.load(open(contacts_files(folder)[-1])).get("people", {})
        bp = [(seat, p) for seat, p in people.items() if ballotpedia(p.get("image") or "")]
        found = member_pages(folder, st, bp, 60) if bp else {}
        for seat, p in bp:
            images[f"{seat[0]}|{p.get('key')}"] = (found.get(seat) or [p["image"]])[0]
    except Exception as e:
        print(f"{st}: Ballotpedia photos not looked past ({str(e)[:120]})")
    out = {"source": "Wikidata", "images": dict(sorted(images.items()))}
    print(f"{st}: Ballotpedia photos left: {sum(1 for u in images.values() if ballotpedia(u))}")
    if coming:
        out["incoming"] = dict(sorted(coming.items()))
    if credits:
        out["credits"] = dict(sorted(credits.items()))
    try:
        same = json.load(open(path)) == out
    except (OSError, ValueError):
        same = False
    if not same:
        with open(path + ".tmp", "w") as f:
            json.dump(out, f, indent=0, sort_keys=True)
        os.replace(path + ".tmp", path)
    print(f"{st}: {len(coming)} members-elect's photos{' (unchanged)' if same else ''}")


def add_incoming(folder, st, images, budget=60):
    """({"<house>|<name key>": url}, {url: credit}): Commons photos for the members-elect (incoming_members()) that have
    none, found by name (elect_fits()). Prints the ones two people could be."""
    members = [m for m in incoming_members(folder, st) if f"{m[0]}|{m[2]}" not in images]
    w = Wiki(folder, st, budget, "photos_incoming.json")
    asked = {m: names_of({"name": m[1]}) for m in members}
    answers = w.names(sorted({n for v in asked.values() for n in v}), elect_names) if members else {}
    found, unsure = {}, []
    for m, ns in asked.items():
        h, name, key, where = m
        if not all(n in answers for n in ns):
            continue
        c = {x[0]: x for n in ns for x in answers[n]}
        fit = [x for x in c.values() if elect_fits(st, h, where, x)]
        if (st, name) in INCOMING_PICK:
            fit = [x for x in c.values() if x[0] == INCOMING_PICK[(st, name)]]
        if len(fit) > 1:
            unsure.append(f"{h} {name}: " + ", ".join(f"{x[0]} ({x[1]})" for x in fit))
            continue
        if fit and fit[0][2] and not NOT_PORTRAIT.search(fit[0][2]):
            found[f"{h}|{key}"] = fit[0][2]
    info = w.files(sorted(set(found.values())))
    out, credits = {}, {}
    for k, f in found.items():
        i = info.get(f)
        if i and i.get("src", "").startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):
            out[k] = i["src"]
            credits[i["src"]] = {"file": f, "page": i["page"], "author": i["author"], "license": i["license"]}
    w.save({n for v in asked.values() for n in v}, set(found.values()))
    if members:
        print(f"{st}: {len(out)} of {len(members)} members-elect without a photo found on Wikidata")
    for u in unsure:
        print(f"{st}: member-elect left without a photo, two people of that name fit (INCOMING_PICK): {u}")
    return out, credits


def incoming(folder):
    return _read(folder).get("incoming", {})


def incoming_image(folder, house, key, own=None, local=None):
    """A member-elect's photo (build_data.py's incoming_page()): the state's own list's, else photos.json's for that
    list, else the Wikidata one (add_incoming())."""
    k = f"{house}|{key}"
    url = own or load(folder).get(k) or incoming(folder).get(k)
    name = _read(folder).get("small", {}).get(url)
    return local(name) if local and name and name in small_copies(folder) else url


def credit_of(folder, url):
    """"Photo: author, license, via Wikimedia Commons" for a Commons photo the fallback added, else ""."""
    c = _read(folder).get("credits", {}).get(url)
    if not c:
        return ""
    lic = c.get("license") or ""
    by = "" if lic.lower() in ("public domain", "cc0") or not c.get("author") else c["author"]
    return "Photo: " + ", ".join(x for x in (by, lic, "via Wikimedia Commons") if x)


def uses_commons(folder):
    return bool(_read(folder).get("credits"))


# ---- reading (build_data.py, test/data_check.py) ----

_CACHE = {}


def _read(folder):
    if folder not in _CACHE:
        try:
            _CACHE[folder] = json.load(open(os.path.join(own_folder(folder), "photos.json")))
        except (OSError, ValueError):
            _CACHE[folder] = {}
    return _CACHE[folder]


def load(folder):
    return _read(folder).get("images", {})


def small_copies(folder):
    """{name: path} of the shrunk copies photos.json uses (build_data.py copies them to /assets/photos/)."""
    return {n: os.path.join(folder, "photos", n) for n in _read(folder).get("small", {}).values()
            if os.path.exists(os.path.join(folder, "photos", n))}


def image_of(folder, seat, p, local=None):
    """A member's photo: their contacts' own, else photos.json's. local(name): the site's address for a shrunk copy
    (without it, as in the Claude copies, the original's address)."""
    url = own_image(folder, p) or load(folder).get(f"{seat[0]}|{p.get('key')}")
    name = _read(folder).get("small", {}).get(url)
    return local(name) if local and name and name in small_copies(folder) else url


def not_official(url):
    """No photo, or only Ballotpedia's (non-commercial: looked past since 2026-12-19, the owner)."""
    return not url or ballotpedia(url)


def uses_ballotpedia(folder):
    return any(ballotpedia(u) for u in load(folder).values())


if __name__ == "__main__":
    force = "--force" in sys.argv
    for a in sys.argv[1:]:
        if not a.startswith("--"):
            try:
                refresh(a, force)
            except Exception as e:  # one state's trouble mustn't stop the others (or the download)
                print(f"{a}: photos not updated ({e})")
