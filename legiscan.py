#!/usr/bin/env python3
"""Download bills from LegiScan's API (https://api.legiscan.com/) for the states whose legislatures' websites turn
automated requests away in robots.txt: Tennessee, Oklahoma and Rhode Island (Maine left on 2026-12-17 and Vermont on
2026-12-18 for their own jobs; the District on 2026-11-30). LegiScan's data is CC BY 4.0: the pages built from it must
credit LegiScan.

Vermont (2026-12-18): built from the Legislature's own sources in its own job (states/vt/NOTES.md, "The Legislature's
own sources"); "vt" left this job's command, as the District's did, and its last copy (data/vt/legiscan/) stays as the
frozen fallback (states/vt/profile.py's SOURCE, VT_SOURCE=legiscan). data/vt is now saved by Vermont's job, so bringing
LegiScan's downloads back would go Maine's way (SWITCHED, OWN_FOLDER: data/legiscan/vt/, read by convert.py beside the
frozen copy), not by putting "vt" back in the command.

The key (env LEGISCAN_API_KEY, or ~/.legiscan_api_key) travels in the address, so no message here prints an address,
and every error is scrubbed of the key before it's printed. Never write it to a file in this (public) repository.

LegiScan's rules (breaking them gets the key suspended), kept as hard limits:
- The free tier allows 10,000 queries a month: every query is counted in data/legiscan/usage.json ({"2026-11": n})
  before it's sent, and the run stops cleanly at 9,000 in a month. 0.6 seconds between requests.
- getDatasetList at most once a day per state (its answer is kept with the date in data/legiscan/datasetlist_<st>.json).
- getDataset (each session's weekly zip, made Sundays) only when the list's dataset_hash differs from the saved one and
  from every dataset ever taken (`may_take()`: the records in states/legiscan_taken/ (git) and data/legiscan/taken.json),
  sent once (no retry), at most once a week a session, 6 a run and 24 in 7 days; a refusal stops datasets for the run
  (master lists and bills go on) and pauses them until the suspension's end plus 12 hours (else a week), recorded.
- Between Sundays, for a session still running: getMasterList (not ...Raw, which lacks the status; one query either
  way) at most every 110 minutes, so every two-hourly run (hourly runs in busy hours, .github/schedule.json, read it
  every other run, and the month's count stays as planned): each bill's change_hash, status, status date and last action go into
  meta.json (the bill's "ml"), and the converters bring an older saved copy up to date from it
  (legiscan_convert.bills() adds the last action to its history), so stages never wait for the full record.
- getBill (the full record: history, votes, sponsors) only for bills whose change_hash differs from the saved copy,
  never one bill twice within 3 hours, within a daily allowance (`allowance()`): what's left of the month at the day's
  first run (UTC), less MARGIN (300), a reserve for the Sundays left (each wanted session's dataset and each state's
  people) and the fixed queries of the days left (5 dataset lists, and each running session's master list at
  RUNS_PER_DAY = 13 reads), divided by the days left, today included; what a day leaves goes to the days after. The
  queue (all running sessions together): first bills whose status changed or whose last action is a passage, floor
  vote, concurrence, the governor, a law or a veto (these may spend the whole day's allowance at any run); then bills
  never saved (new), then minor changes, most recent first, paced through the day (the share of the day so far). What
  isn't read comes with Sunday's dataset. getRollCall only for roll calls not saved yet (they never change), counted
  in the allowance; getSessionPeople at most once a week, when a bill names someone not saved. usage.json's "day"
  holds the day's starting count and its getBill/getRollCall reads.
- No bill texts (getBillText; but for the old texts below) and never legiscan.com's pages. getSupplement only for
  Oklahoma's staff summaries (laws and vetoed bills first, then, since 2026-12-02, its other bills: `read_supplements()`, states/ok/summaries.py): each document once, after the bills, at most
  SUPPLEMENT_DAY (60) a day and a third of the day's allowance, counted in it, and only when no status change, major
  action or new bill is still waiting.
- Old bill texts (the owner's decision, 2026-11-29): getBill and getBillText only for Oklahoma's light history (2015-2022,
  `read_old_texts()`, states/ok/light_texts.py: each bill's long title), and only in OLD_TEXT_MONTH (December 2026,
  whose queries the month doesn't otherwise need): after the bills and the supplements, within the day's paced
  allowance and counted in it, never past OLD_TEXT_TOTAL queries in all (usage.json's "oldTexts"); none in January.

Maine (2026-12-17, OFF): built from Open States' bulk files in its own job (states/me/openstates_source.py,
states/me/NOTES.md); its switch (states/me/profile.py's SOURCE = "legiscan", or ME_SOURCE) brings it back here as
Alabama's below, from its 2027 session, in data/legiscan/me/<session_id>/.

Alabama (prepared 2026-12-03, OFF): its own API refuses programs since 2026-12-02 (states/al/NOTES.md). When the owner
switches it on (states/al/profile.py's SOURCE = "legiscan"), every run of this job adds "al" by itself: its 2026 session
(one dataset, for the comparison with the official copy: states/al/legiscan_source.py --compare 2026) and 2027 on
(FROM_YEAR), kept in data/legiscan/al/<session_id>/ (inside this job's saved copy, so the job's paths don't change; the
Alabama job keeps data/al), getBill only for House and Senate bills (WANT_BILL: Alabama's many resolutions are never read
in full) and getRollCall only for votes on the bill (SKIP_ROLLCALL: budget isolation resolutions' and amendments'
tallies come with the bill). Its cost: states/al/NOTES.md, "LegiScan as a fallback".

In session (five running sessions): about 65 fixed queries a day (5 lists + 12 x 5 master lists), ~2,000 a month, about
20 each Sunday for datasets and people, and the rest (about 220 a day) for full records when bills change: the month
ends near 8,700 at most.

What's kept, per state: the regular sessions that end in the shared window's years (states/window.py: this year and the
four before, not before 2023) and start no later than next year (the next Legislature's prefiled bills, once LegiScan
lists its session: their master list is read once a day until the session opens, MASTERLIST_BEFORE), and since
2026-12-14 the special sessions in the same years for SPECIAL_STATES (Tennessee, Oklahoma, Maine, Rhode Island; the
owner's decision of 2026-12-10, docs/features.md "Special sessions"): each is a session of its own in LegiScan's list
("special": 1, "2024 3rd Special Session"), downloaded through may_take() like any other (one dataset each, taken once,
again only when its dataset_hash changes), at most SPECIALS_PER_RUN finished ones a run, never holding a state off the
site, and read with its regular session by states/legiscan_convert.py (marked "xs", numbered "HBXA1"). Tennessee's
extraordinary sessions are in its regular sessions' datasets (bills 6001, 7001 ...), so they cost nothing more.
Everything is kept in data/<st>/legiscan/<session_id>/ with the dataset's own layout:
bill/<bill_number>.json, vote/<roll_call_id>.json, people/<people_id>.json (each as LegiScan gives it: {"bill": ...},
{"roll_call": ...}, {"person": ...}), plus meta.json (the session, dataset_hash and date, the last master list's time,
each bill's number, change_hash, when it was last read and the master list's "ml"). data/<st>/incomplete says "running"
during a run, then lists the sessions that have opened (OPENS: each state's opening day) and whose dataset was never
downloaded; a session not yet open (prefiled bills in January) is downloaded when listed but never holds the state off
the site, nor does a new one while an earlier session's dataset is saved (`holds_back()`), nor do bills waiting for their full record or a failed refresh (the last copy stays). FETCH_MINUTES (set by
the workflow) stops the run five minutes before it.

--dry-run prints what a run would request today from the saved files (dataset lists, datasets, master lists, the
allowance and how many full records it would read), with no key, no queries and nothing written; --today=YYYY-MM-DD
pretends another day.

Usage: python3 legiscan.py [--dry-run [--today=YYYY-MM-DD]] tn [ok ri vt dc]
"""
import base64, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from states import window as W

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
SHARED = os.path.join(DATA, "legiscan")
USAGE = os.path.join(SHARED, "usage.json")
API = "https://api.legiscan.com/"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
STATES = ("tn", "ok", "me", "ri", "vt", "dc", "al")
# Alabama's and Maine's copies are read only while their switches are on (states/al/profile.py's and states/me/profile.py's
# SOURCE), and live in data/legiscan/<st>/ (this job's saved copy) rather than data/<st>/legiscan/ (the state's own job's);
# only Alabama's 2026 session and later, Maine's 2027 and later (its 2023-26 copy stays in data/me/legiscan/, kept).
SWITCHED = {"al": lambda: __import__("states.al.profile", fromlist=["x"]).legiscan_on(),
            "me": lambda: __import__("states.me.profile", fromlist=["x"]).legiscan_on()}
OWN_FOLDER = {"al": os.path.join(SHARED, "al"), "me": os.path.join(SHARED, "me")}
FROM_YEAR = {"al": 2026, "me": 2027}
# The states whose special sessions are kept (2026-12-14): their own LegiScan sessions, in the window's years. Not Vermont
# (its bills come from its own API, and it has had none since 2021), the District (no special sessions) or Alabama.
SPECIAL_STATES = ("tn", "ok", "me", "ri")
# Finished special sessions never downloaded (a one-time catch-up: Oklahoma's four of 2023-24) taken at most this many in
# a run, after the regular sessions, so they never crowd out a running session's Sunday dataset; within may_take()'s caps.
SPECIALS_PER_RUN = 2
BACKFILL = [0]  # finished special sessions never downloaded, asked for in this run (all states together)
# The bills read in full (getBill): only the House and Senate bills the site shows (Alabama's resolutions, about as many
# as its bills, would otherwise take a getBill each as "new").
WANT_BILL = {"al": re.compile(r"[HS]B\d+$")}
# Roll calls not read (getRollCall): votes that aren't on the bill, whose tallies the bill's record already gives (budget
# isolation resolutions, amendments, motions; convert.py shows them as history lines).
SKIP_ROLLCALL = {"al": re.compile(r"Budget Isolation|\bBIR\b|Third Reading in |Amendment|Substitute|motion to (?:Adopt|Table)|"
                                  r"Local ?Certification|Reconsider|Cloture|Previous Question|Carr(?:y|ied) Over|"
                                  r"Non-?Concur|Accede|In Conference|Indefinitely Postpone", re.I)}


def active(states=STATES):
    """The states whose LegiScan copy is read: Alabama's only while its switch is on."""
    return [st for st in states if st not in SWITCHED or SWITCHED[st]()]


def base(st):
    """The folder of a state's sessions."""
    return OWN_FOLDER.get(st) or os.path.join(DATA, st, "legiscan")


def state_of(folder):
    for st, f in OWN_FOLDER.items():
        if os.path.normpath(folder).startswith(os.path.normpath(f) + os.sep):
            return st
    parts = os.path.normpath(folder).split(os.sep)
    return parts[-3] if len(parts) >= 3 else ""


def marker_path(st):
    """data/<st>/incomplete, which build_site.sh reads; Alabama's (a fallback beside its own finished years) only notes it."""
    return os.path.join(OWN_FOLDER[st], "incomplete") if st in OWN_FOLDER else os.path.join(DATA, st, "incomplete")
MONTHLY_STOP = 9000      # LegiScan's free tier allows 10,000 a month
PAUSE = 0.6              # seconds between requests
MASTERLIST_EVERY = 110 * 60  # at most every 110 minutes per session: every 2-hour run, every other hourly one
MASTERLIST_BEFORE = 86400  # once a day for a session not yet open (prefiled bills)
BILL_EVERY = 3 * 3600    # one bill at most every three hours
PEOPLE_EVERY = 7 * 86400 # once a week
RUNS_PER_DAY = 13        # master-list reads a day at most (24 hours / 110 minutes), whether runs are 1 or 2 hours apart
MARGIN = 300             # kept back from the daily allowances (retries, a late Sunday), so the stop isn't reached
TODAY = date.today()     # (a dry run can pretend another day: --today=YYYY-MM-DD)
YEAR = TODAY.year
PRETEND = False


def nth(year, month, weekday, n=1):
    """The n-th weekday (0 Monday ... 6 Sunday) of a month."""
    first = date(year, month, 1)
    return date.fromordinal(first.toordinal() + (weekday - first.weekday()) % 7 + 7 * (n - 1))


# When each state's regular session opens, by the LegiScan session's first year. A session that hasn't begun is
# downloaded when LegiScan has it (prefiled bills), but never marks the state incomplete. Checked 2026-12-01 against
# each one's constitution or statute (2027: TN Jan 12, OK Feb 1, ME Dec 2, 2026, RI Jan 5, VT Jan 6, DC Jan 2):
OPENS = {
    # Tennessee Constitution, Art. II, sec. 8: "The General Assembly shall meet in organizational session on the second
    # Tuesday in January next succeeding the election of the members of the House of Representatives" (the Secretary of
    # State's civics guide, sos.tn.gov/civics/guides/legislative-branch, likewise; capitol.tn.gov's robots.txt bars us).
    "tn": lambda y: nth(y, 1, 1, 2),
    # Oklahoma Constitution, Art. V, sec. 26: regular session "at twelve o'clock noon on the first Monday in February of
    # each year"; the odd years' first Tuesday after the first Monday in January is for organizing only (the text as
    # law.justia.com/constitution/oklahoma/V-26.html gives it: oklegislature.gov's robots.txt bars us and oksenate.gov's
    # firewall refuses automated requests; states/ok/profile.js cites the same section).
    "ok": lambda y: nth(y, 2, 0, 1),
    # Maine Constitution, Art. IV, Part Third, sec. 1 (Codification of 2024, lldc.mainelegislature.org/Open/Const/
    # Versions/MeConst_2024_Amd.pdf): "The Legislature shall convene on the first Wednesday of December following the
    # general election in what shall be designated the first regular session ...; and shall further convene on the first
    # Wednesday after the first Tuesday of January in the subsequent even-numbered year" (the second regular session; it
    # was "the first Wednesday of January" here until 2026-12-01, a week early when January 1 is a Wednesday, as in 2042).
    # LegiScan's Maine sessions are two-year (year_start odd), so the first rule is the one used.
    "me": lambda y: nth(y - 1, 12, 2, 1) if y % 2 else nth(y, 1, 1, 1) + timedelta(days=1),
    # Rhode Island Constitution, Art. VI, sec. 3 (rilegislature.gov/riconstitution/Constitution/C06.aspx): "There shall
    # be a session of the general assembly at Providence commencing on the first Tuesday of January in each year."
    "ri": lambda y: nth(y, 1, 1, 1),
    # 2 V.S.A. sec. 6 (legislature.vermont.gov/statutes/section/02/001/00006): the House is called to order "at 10
    # o'clock in the forenoon of the first Wednesday next after the first Monday of January" (the biennium's first year;
    # the second year's day is set by joint resolution, usually early January).
    "vt": lambda y: nth(y, 1, 0, 1) + timedelta(days=2),
    # A Council Period begins January 2 of the odd year: members elected in November take office at noon on January 2
    # (D.C. Code sec. 1-204.01, the Home Rule Act; dccouncil.gov's "Jumping January" on Council Period 26's start). The
    # Council meets all year: states/dc/NOTES.md. (Its bills come from LIMS since 2026-11-30; kept for the fallback.)
    "dc": lambda y: date(y, 1, 2),
    # Alabama Constitution, sec. 48.01 (states/al/profile.js's opens()): the first Tuesday of February; the second Tuesday
    # of January in a gubernatorial election year (2026, 2030); the first Tuesday of March in the year after (2027).
    "al": lambda y: nth(y, 1, 1, 2) if y % 4 == 2 else nth(y, 3, 1, 1) if y % 4 == 3 else nth(y, 2, 1, 1),
}


def holds_back(st, ds):
    """A session never downloaded keeps the state off the site only once it has begun, and only if it ends this year or
    last year: one the window added back (Rhode Island's 2023) fills in without holding anything back (a dataset is one
    zip, so it's there whole or not at all). Nor does a new session while an earlier one's dataset is saved
    (states/window.py's `opening()`, 2026-12-01): its dataset may not be readable for weeks after opening day (Tennessee's
    115th "Invalid access key" while taking prefiled bills), and the converter shows it once it has bills."""
    return (not special(ds) and begun(st, ds) and W.recent(int(ds["year_end"]), TODAY)
            and not W.opening(int(ds["year_start"]), saved_before(st, ds), TODAY))


def special(ds):
    """A special session (LegiScan's "special": 1): never holds a state off the site."""
    return bool(int(ds.get("special") or 0))


def saved_before(st, ds):
    """Whether a regular session that began before this one has its dataset saved."""
    for f in os.listdir(base(st)) if os.path.isdir(base(st)) else []:
        meta = read_json(os.path.join(base(st), f, "meta.json")) or {}
        s = meta.get("session") or {}
        if meta.get("dataset_hash") and not int(s.get("special") or 0) and int(s.get("year_start") or 9999) < int(ds["year_start"]):
            return True
    return False


def begun(st, ds):
    """Whether the session has opened (today on or after its opening day; a special session, once LegiScan lists it)."""
    return special(ds) or TODAY >= OPENS[st](int(ds["year_start"]))

START = time.time()
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
LAST = [0.0]


class Stop(Exception):
    """A reason to stop the whole run cleanly: the monthly limit, a refused key, an answer that isn't OK."""


class Refused(Stop):
    """An answer that isn't OK, or HTTP 401/403 (`op` says which query): take_dataset() keeps a refused getDataset from
    stopping the run."""
    def __init__(self, message, op=None):
        super().__init__(message)
        self.op = op


def out_of_time():
    return BUDGET and time.time() - START > BUDGET


def load_key():
    key = (os.environ.get("LEGISCAN_API_KEY") or "").strip()
    if not key:
        try:
            key = open(os.path.expanduser("~/.legiscan_api_key")).read().strip()
        except OSError:
            pass
    if not key:
        sys.exit("No LegiScan key: set LEGISCAN_API_KEY or write it to ~/.legiscan_api_key")
    return key


KEY = None


def scrub(text):
    text = str(text)
    if KEY:
        text = text.replace(KEY, "<key>").replace(urllib.parse.quote(KEY), "<key>")
    return re.sub(r"key=[^&\s'\"]+", "key=<key>", text)


def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, obj, **kw):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, **kw)
    os.replace(tmp, path)


def month():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def used():
    return (read_json(USAGE, {}) or {}).get(month(), 0)


def count_query():
    """Count a query before it's sent; refuse past the month's limit."""
    usage = read_json(USAGE, {}) or {}
    n = usage.get(month(), 0)
    if n >= MONTHLY_STOP:
        raise Stop(f"LegiScan: {n} queries this month already; stopping at {MONTHLY_STOP} (the free tier allows 10,000)")
    usage[month()] = n + 1
    write_json(USAGE, usage, indent=1, sort_keys=True)


def query(op, **params):
    """One API answer (a dict whose status is "OK"). Raises Stop when the answer isn't OK or the key is refused;
    returns None after three failed tries (network trouble)."""
    url = API + "?" + urllib.parse.urlencode({"key": KEY, "op": op, **params})
    # (getDataset is sent once: a zip that fails midway may already count as a download, and LegiScan suspends dataset
    # access for an unchanged dataset downloaded twice.)
    for attempt in range(1 if op == "getDataset" else 3):
        wait = PAUSE - (time.time() - LAST[0])
        if wait > 0:
            time.sleep(wait)
        count_query()
        LAST[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=300) as r:
                body = r.read()
            answer = json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise Refused(f"LegiScan {op}: refused (HTTP {e.code})", op)
            print(scrub(f"LegiScan {op}: HTTP {e.code}; trying again"), flush=True)
            time.sleep(10 * (attempt + 1))
            continue
        except (OSError, ValueError) as e:
            print(scrub(f"LegiScan {op}: {e.__class__.__name__} {e}; trying again"), flush=True)
            time.sleep(10 * (attempt + 1))
            continue
        if not isinstance(answer, dict) or answer.get("status") != "OK":
            alert = answer.get("alert", {}).get("message") if isinstance(answer, dict) else None
            raise Refused(scrub(f"LegiScan {op}: status {answer.get('status') if isinstance(answer, dict) else '?'}"
                                + (f" ({alert})" if alert else "")), op)
        return answer
    return None


def dataset_list(st):
    """The state's datasets: from today's saved answer, else one getDatasetList."""
    path = os.path.join(SHARED, f"datasetlist_{st}.json")
    saved = read_json(path)
    today = TODAY.isoformat()
    if saved and saved.get("date") == today:
        return saved["datasetlist"]
    answer = query("getDatasetList", state=st.upper())
    if answer is None:
        return saved["datasetlist"] if saved else None
    write_json(path, {"date": today, "datasetlist": answer["datasetlist"]}, indent=1)
    return answer["datasetlist"]


def wanted(datasets, st=None):
    """Regular sessions ending in the shared window's years (states/window.py), and starting no later than next year
    (the next Legislature's prefiled bills, once LegiScan lists its session); Alabama's from FROM_YEAR. Special sessions
    in the same years for SPECIAL_STATES (2026-12-14), after the regular ones (newest first in each), so a running
    session's dataset always comes first in a run."""
    return sorted((d for d in datasets if (not special(d) or st in SPECIAL_STATES)
                   and int(d["year_end"]) >= W.first_year(TODAY) and int(d["year_start"]) <= YEAR + 1
                   and int(d["year_start"]) >= FROM_YEAR.get(st, 0)),
                  key=lambda d: (special(d) and not running(d), -int(d["year_start"]), -int(d["session_id"])))


def bill_entry(meta, bill, fetched):
    """The saved copy's number, change_hash and read time (the master list's "ml" stays)."""
    e = meta["bills"].setdefault(str(bill["bill_id"]), {})
    e.update({"number": bill["bill_number"], "change_hash": bill.get("change_hash"), "fetched": fetched})


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(name))


# ---- The record of datasets taken (2026-12-09) -------------------------------------------------------------------
# LegiScan suspends a key's dataset downloads when an unchanged dataset (same session_id + dataset_hash) is downloaded
# again: 2026-11-28 (Maine's older years, twice from the owner's computer), 2026-12-01 (light-history.yml --partof for the
# District: 4 sessions first taken 2026-11-24) and 2026-12-03 (light-history.yml --overrides for Tennessee and Oklahoma,
# the same), each longer than the last (the third until 2026-12-11 20:03 UTC; "repeat occurrences ... up to permanent").
# Each time the record of what had been taken lived somewhere the next reader couldn't see (another machine, a per-state
# Actions cache that had expired or never existed). So every getDataset goes through may_take(), which reads:
# - LEDGER_DIR, states/legiscan_taken/*.json, kept in git: every dataset taken by light-history.yml (each run writes its
#   own file and pushes it at once, so runs for different states never conflict; a run reads main's files again before
#   its first getDataset), the downloads rebuilt from run logs (2026-12-09), and the pause after a refusal;
# - CACHE_LEDGER, data/legiscan/taken.json, in the LegiScan download job's saved copy (that job can't commit): the same
#   for the weekly datasets of the running sessions;
# - the light workflow's own LIGHT_KEEP/legiscan/taken.json ({session_id: hash}, 2026-11-28 to 2026-12-09).
# A dataset is never asked for again when any record has its session with the same hash (or, for the entries rebuilt
# from run logs without a hash, with a dataset_date as new), nor within 6 days of the session's last download, nor past
# DATASETS_PER_RUN in a run or DATASETS_PER_WEEK in 7 days, nor while a pause is recorded. A refused getDataset stops
# every further one in the run (the master lists and bills go on) and records a pause until LegiScan's "lift at" time
# plus PAUSE_GRACE, else for PAUSE_DAYS. getDataset is never retried (a download that times out midway may have been
# counted as one).
LEDGER_DIR = os.path.join(ROOT, "states", "legiscan_taken")
CACHE_LEDGER = os.path.join(SHARED, "taken.json")
DATASETS_PER_RUN = 6          # getDataset requests in one run (one process), at most
DATASETS_PER_WEEK = 24        # in any 7 days, every workflow's together (as far as the records show)
SESSION_EVERY = 6 * 86400     # one session's dataset at most every 6 days (LegiScan makes them weekly, on Sundays)
TRY_EVERY = 86400             # a dataset LegiScan says isn't readable yet ("Invalid access key"): asked again a day later
PAUSE_DAYS = 7                # after a refusal that names no end
PAUSE_GRACE = 12 * 3600       # after the end a refusal names (LegiScan adds a 1-hour grace period of its own)
DATASETS_OFF = [None]         # the reason no more getDataset is sent in this run
DATASETS_SENT = [0]           # getDataset requests sent in this run
COLD = [None]                 # the download job's saved copy was lost: the date its record starts (see cold_start())
SYNCED = [False]              # main's LEDGER_DIR read again in this process (light-history.yml)


def _iso(t=None):
    return datetime.fromtimestamp(time.time() if t is None else t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _when(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def _light():
    return bool(os.environ.get("LEGISCAN_LIGHT"))


def own_ledger():
    """The one record this process writes: the download job's CACHE_LEDGER, or a light run's own file in LEDGER_DIR."""
    if not _light():
        return CACHE_LEDGER
    run = os.environ.get("GITHUB_RUN_ID") or "local"
    return os.path.join(LEDGER_DIR, f"run-{safe_name(run)}.json")


def ledgers():
    """Every record to read: git's files, and the download job's (outside the light workflow)."""
    out = sorted(os.path.join(LEDGER_DIR, f) for f in (os.listdir(LEDGER_DIR) if os.path.isdir(LEDGER_DIR) else [])
                 if f.endswith(".json"))
    if not _light() and os.path.exists(CACHE_LEDGER):
        out.append(CACHE_LEDGER)
    return out


def _read_ledger(path):
    d = read_json(path, {}) or {}
    d.setdefault("sessions", {})
    return d


def _light_taken():
    """The light workflow's older record ({session_id: hash}), where it is kept."""
    store = os.path.join(os.environ.get("LIGHT_KEEP") or os.path.expanduser("~/.cache/statebilltracker"), "legiscan")
    return read_json(os.path.join(store, "taken.json"), {}) or {}


def _vcs(*args):
    import subprocess
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True).returncode == 0


def sync_ledgers():
    """A light run on GitHub: main's LEDGER_DIR as it is now (another state's run may have taken or been refused since
    this checkout), once per process. Nothing else in the checkout changes."""
    if SYNCED[0] or not _light() or not os.environ.get("GITHUB_ACTIONS"):
        return
    SYNCED[0] = True
    if _vcs("fetch", "-q", "origin", "main"):
        _vcs("checkout", "origin/main", "--", os.path.relpath(LEDGER_DIR, ROOT))


def share_ledger():
    """A light run on GitHub: its own record committed and pushed at once (light-history.yml commits it again at the end)."""
    if not _light() or not os.environ.get("GITHUB_ACTIONS"):
        return
    path = os.path.relpath(own_ledger(), ROOT)
    _vcs("add", path)
    if _vcs("diff", "--cached", "--quiet"):
        return
    _vcs("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
         "commit", "-q", "-m", "LegiScan: datasets taken by light history", "--", path)
    for _ in range(5):
        if _vcs("pull", "-q", "--rebase", "--autostash") and _vcs("push", "-q"):
            return
        time.sleep(10)
    print("  (the record of datasets taken wasn't pushed yet: the workflow's last step commits it)", flush=True)


def entries(sid):
    """Every recorded download of one session ({"hash", "date", "taken", "by"}), from all the records."""
    out = []
    for path in ledgers():
        out += _read_ledger(path)["sessions"].get(str(sid), [])
    h = _light_taken().get(str(sid))
    if h:
        out.append({"hash": h, "by": "light keep"})
    return out


def paused_until():
    """The latest pause any record holds (a timestamp), or 0."""
    return max([_when(_read_ledger(p).get("paused_until")) or 0 for p in ledgers()] + [0])


def week_count(now=None):
    now = time.time() if now is None else now
    seen = set()
    for path in ledgers():
        for sid, es in _read_ledger(path)["sessions"].items():
            for e in es:
                t = _when(e.get("taken"))
                if t and now - t < 7 * 86400:
                    seen.add((sid, e.get("hash"), e.get("taken")))
    return len(seen)


def may_take(ds, now=None):
    """None when one getDataset for this dataset is allowed now, else the reason it isn't."""
    sync_ledgers()
    now = time.time() if now is None else now
    sid, h, made = str(ds["session_id"]), ds.get("dataset_hash"), ds.get("dataset_date") or ""
    if DATASETS_OFF[0]:
        return DATASETS_OFF[0]
    until = paused_until()
    if now < until:
        return f"getDataset paused until {_iso(until)} (LegiScan refused datasets; states/legiscan_taken/)"
    for e in entries(sid):
        if h and e.get("hash") == h:
            return f"already taken ({e.get('taken') or 'date not kept'}, by {e.get('by') or '?'}): same session and dataset_hash"
        if not e.get("hash") and (not e.get("date") or made <= e["date"]):
            return f"already taken ({e.get('taken') or '?'}, dataset of {e.get('date') or '?'}; hash not kept): not newer"
        t = _when(e.get("taken"))
        if t and now - t < SESSION_EVERY:
            return f"this session's dataset was taken {_iso(t)}: at most one a week"
    for path in ledgers():
        tried = (_read_ledger(path).get("tried") or {}).get(sid) or {}
        t = _when(tried.get("at"))
        if tried.get("hash") == h and t and now - t < TRY_EVERY:
            return f"asked at {tried['at']} with no dataset back (not readable yet, or a failure): asked again a day later"
    if COLD[0] and made <= COLD[0]:
        return (f"the saved copy (and its record of datasets taken) was lost on {COLD[0]}: a dataset made before then may "
                "have been taken already, so only a newer one is (the master list carries the session meanwhile)")
    if DATASETS_SENT[0] >= DATASETS_PER_RUN:
        return f"{DATASETS_PER_RUN} datasets already asked for in this run"
    if week_count(now) >= DATASETS_PER_WEEK:
        return f"{DATASETS_PER_WEEK} datasets taken in the last 7 days"
    return None


def _write_ledger(change):
    path = own_ledger()
    d = _read_ledger(path)
    change(d)
    write_json(path, d, indent=1, sort_keys=True)
    share_ledger()


def record_taken(ds, by):
    e = {"hash": ds.get("dataset_hash"), "date": ds.get("dataset_date"), "taken": _iso(), "by": by}
    _write_ledger(lambda d: d["sessions"].setdefault(str(ds["session_id"]), []).append(e))


def record_tried(ds):
    _write_ledger(lambda d: d.setdefault("tried", {}).__setitem__(str(ds["session_id"]),
                                                                    {"hash": ds.get("dataset_hash"), "at": _iso()}))


def record_refusal(message):
    """Stop every getDataset in this run, and in later runs until LegiScan's end of the suspension plus PAUSE_GRACE (else
    PAUSE_DAYS)."""
    m = re.search(r"lift at (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) UTC", message)
    end = (datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp() + PAUSE_GRACE
           if m else time.time() + PAUSE_DAYS * 86400)
    end = max(end, paused_until())
    DATASETS_OFF[0] = f"getDataset refused in this run; paused until {_iso(end)}"

    def change(d):
        d["paused_until"] = _iso(end)
        d["pause_reason"] = scrub(message)[:600]
        d.setdefault("refusals", []).append({"at": _iso(), "message": scrub(message)[:600]})
    _write_ledger(change)
    print(f"  LegiScan refused getDataset: no more datasets in this run, nor until {_iso(end)} (recorded)", flush=True)


def cold_start():
    """The download job's first run with this record: its sessions' saved hashes (meta.json) go in. With none at all, the
    saved copy was lost (an expired cache): datasets made before today may have been taken, so they aren't asked for."""
    if os.path.exists(CACHE_LEDGER):
        COLD[0] = (read_json(CACHE_LEDGER, {}) or {}).get("cold_since")
        return
    d = {"sessions": {}}
    for st in STATES:
        b = base(st)
        for f in os.listdir(b) if os.path.isdir(b) else []:
            meta = read_json(os.path.join(b, f, "meta.json")) or {}
            if meta.get("dataset_hash"):
                d["sessions"].setdefault(f, []).append({"hash": meta["dataset_hash"], "date": meta.get("dataset_date"),
                                                        "by": "download job (from its saved meta.json)"})
    if not d["sessions"]:
        d["cold_since"] = COLD[0] = TODAY.isoformat()
        print(f"No saved LegiScan copy: datasets made before {COLD[0]} aren't asked for (they may have been taken)", flush=True)
    write_json(CACHE_LEDGER, d, indent=1, sort_keys=True)


def take_dataset(folder, meta, ds, raw=None, keep=None, by="download job"):
    """Download and unpack a session's dataset. A bill read on its own since the dataset was made keeps that copy.
    raw: the dataset's zip already in hand (no query); keep: a path to save a downloaded zip to (states/legiscan_light.py).
    Returns True, False (a network failure), "unreadable" (not out yet: the master list carries the session) or "paused"
    (may_take() said no: the last copy stays)."""
    # A session still taking prefiled bills can be listed before its dataset can be read ("Invalid access key", Tennessee's
    # 115th on 2026-11-22): skip it, so the master list and single bills carry the session and the other states go on.
    if raw is None:
        why = may_take(ds)
        if why:
            print(f"  {ds.get('session_id')}: no getDataset ({why}); kept the last copy", flush=True)
            return "paused"
        DATASETS_SENT[0] += 1
        try:
            answer = query("getDataset", id=ds["session_id"], access_key=ds["access_key"])
        except Refused as e:
            if "access key" in str(e).lower():
                record_tried(ds)
                print(scrub(f"  dataset not readable yet ({e}); using the master list"), flush=True)
                return "unreadable"
            record_refusal(str(e))
            print(scrub(f"  {e}"), flush=True)
            return "paused"
        if answer is None:
            # (Not asked again in this run or for a day: a download that failed midway may have counted.)
            record_tried(ds)
            return False
        raw = base64.b64decode(answer["dataset"]["zip"])
        record_taken(ds, by)
        if keep:
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            with open(keep + ".tmp", "wb") as f:
                f.write(raw)
            os.replace(keep + ".tmp", keep)
    made = datetime.strptime(ds.get("dataset_date") or "1970-01-01", "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
    counts = {"bill": 0, "vote": 0, "people": 0, "kept": 0}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for name in z.namelist():
            parts = name.split("/")
            if len(parts) < 2 or not parts[-1].endswith(".json") or parts[-2] not in ("bill", "vote", "people"):
                continue
            kind = parts[-2]
            data = json.loads(z.read(name))
            if kind == "bill":
                bill = data["bill"]
                old = meta["bills"].get(str(bill["bill_id"]))
                if old and old.get("fetched", 0) > made + 86400 and old.get("change_hash") != bill.get("change_hash") \
                        and os.path.exists(os.path.join(folder, "bill", safe_name(bill["bill_number"]) + ".json")):
                    counts["kept"] += 1  # read on its own after this dataset was made
                    continue
                out = os.path.join(folder, "bill", safe_name(bill["bill_number"]) + ".json")
                bill_entry(meta, bill, made)
            elif kind == "vote":
                out = os.path.join(folder, "vote", f"{data['roll_call']['roll_call_id']}.json")
            else:
                out = os.path.join(folder, "people", f"{data['person']['people_id']}.json")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(z.read(name))
            counts[kind] += 1
    meta["dataset_hash"] = ds["dataset_hash"]
    meta["dataset_date"] = ds.get("dataset_date")
    print(f"  dataset of {ds.get('dataset_date')}: {counts['bill']} bills, {counts['vote']} roll calls, "
          f"{counts['people']} people" + (f"; {counts['kept']} newer bills kept" if counts["kept"] else ""), flush=True)
    return True


# The District of Columbia (LegiScan state_id 51): a Council Period ends December 31 of its second year, but its last acts
# go to the Mayor and then to Congress for 30 to 60 days of review in the months after, and LegiScan's dataset for a
# finished period stops at its last Sunday (the 25th Council's at 2024-12-29, before 160 bills' later steps). Its
# sessions count as running until June 30 after the period, and a finished period's master list is read once after its
# dataset (`catch_up()`), so the bills it shows changed are read in full within the allowance.
AFTER_END = {51: (6, 30)}


# Alabama (LegiScan state_id 1): a year's session is over 10 days after its last day (the governor's), whatever LegiScan's
# sine_die says (states/al/profile.py's SESSION_ENDS), so a finished year's master list isn't read 13 times a day.
def _al_over(ds):
    if int(ds.get("state_id") or 0) != 1:
        return False
    end = __import__("states.al.profile", fromlist=["x"]).SESSION_ENDS.get(int(ds["year_end"]))
    return bool(end) and TODAY > date.fromisoformat(end) + timedelta(days=10)


def running(ds):
    """A session still meeting: its bills are caught up between Sundays."""
    if _al_over(ds):
        return False
    after = AFTER_END.get(int(ds.get("state_id") or 0))
    if after and int(ds["year_end"]) == YEAR - 1 and (TODAY.month, TODAY.day) <= after:
        return True
    return int(ds["year_end"]) >= YEAR and not int(ds.get("sine_die") or 0)


def catch_up(ds, meta):
    """A finished session whose master list was never read, for the states whose datasets stop early (AFTER_END)."""
    return int(ds.get("state_id") or 0) in AFTER_END and not running(ds) and not meta.get("masterlist_time")


def utc_today():
    return TODAY if PRETEND else datetime.now(timezone.utc).date()


def allowance():
    """(the day's allowance for getBill and getRollCall, those already made today, how it was worked out). The allowance
    is what's left of the month at the day's first run, less a reserve for the Sundays left (each wanted session's dataset
    and each state's people) and for the fixed queries of the days left (each state's dataset list, and each running
    session's master list at every run), shared among the days left, today included. What one day leaves unspent goes
    to the days after."""
    today = utc_today()
    usage = read_json(USAGE, {}) or {}
    day = usage.get("day") or {}
    start = day.get("start", used()) if day.get("date") == today.isoformat() else used()
    spent = day.get("reads", 0) if day.get("date") == today.isoformat() else 0
    nxt = date(today.year + today.month // 12, today.month % 12 + 1, 1)
    days = (nxt - today).days
    sundays = sum(1 for k in range(days) if (today.toordinal() + k) % 7 == 0)  # (toordinal() % 7 == 0: Sunday)
    sessions = runs = before = 0  # before: sessions not yet open, their master list read once a day
    states = active()
    for st in states:
        saved = read_json(os.path.join(SHARED, f"datasetlist_{st}.json")) or {}
        ws = wanted(saved.get("datasetlist") or [], st)
        # (A finished special session's dataset doesn't change: no Sunday reserve for it once it's saved.)
        sessions += sum(1 for d in ws if not special(d) or running(d) or not (read_json(os.path.join(
            base(st), str(d["session_id"]), "meta.json")) or {}).get("dataset_hash"))
        runs += sum(1 for d in ws if running(d) and begun(st, d))
        before += sum(1 for d in ws if running(d) and not begun(st, d))
    reserve = sundays * (sessions + len(states))
    fixed = days * (len(states) + RUNS_PER_DAY * runs + before)
    each = max(0, (MONTHLY_STOP - MARGIN - start - reserve - fixed) // days)
    how = (f"{MONTHLY_STOP:,} - {MARGIN} margin - {start:,} used before today - {reserve} for {sundays} Sundays - {fixed:,} fixed "
           f"({len(states)} lists + {RUNS_PER_DAY} runs x {runs} running sessions, x {days} days), / {days} days")
    return each, spent, how


def count_read(n=1):
    """Count getBill and getRollCall queries against the day's allowance (usage.json's "day")."""
    usage = read_json(USAGE, {}) or {}
    today = utc_today().isoformat()
    day = usage.get("day") or {}
    if day.get("date") != today:
        day = {"date": today, "start": usage.get(month(), 0), "reads": 0}
    day["reads"] = day.get("reads", 0) + n
    usage["day"] = day
    write_json(USAGE, usage, indent=1, sort_keys=True)


def mark_day():
    """Note the month's count at the day's first run (the allowance is worked out from it)."""
    usage = read_json(USAGE, {}) or {}
    today = utc_today().isoformat()
    if (usage.get("day") or {}).get("date") != today:
        usage["day"] = {"date": today, "start": usage.get(month(), 0), "reads": 0}
        write_json(USAGE, usage, indent=1, sort_keys=True)


# A last action that moves a bill along (a passage, a floor or concurrence vote, the governor, a law or a veto) puts
# it first in line for its full record (its roll calls and full history); one whose status changed, too.
MAJOR = re.compile(r"pass|third reading|3rd reading|ayes|yeas|nays|concur|conference|enrol|governor|sign|veto|override|"
                   r"chapter|public (?:law|act|ch)|became law|adopted|failed|defeated|withdrawn", re.I)


def take_masterlist(meta, session_id, every=MASTERLIST_EVERY):
    """One getMasterList (at most every 110 minutes; `every` seconds apart): each bill's change_hash, status, status date and last action, kept in
    meta.json as the bill's "ml" (the converters bring an older saved copy up to date from it: legiscan_convert.bills()).
    Returns False when it wasn't read (read too recently, or a failure)."""
    if time.time() - meta.get("masterlist_time", 0) < every:
        print("  master list read within 110 minutes; skipped" if every <= MASTERLIST_EVERY else "  master list read today; skipped")
        return False
    answer = query("getMasterList", id=session_id)
    if answer is None:
        return False
    meta["masterlist_time"] = time.time()
    n = 0
    for k, e in answer["masterlist"].items():
        if k == "session" or not isinstance(e, dict) or not e.get("bill_id"):
            continue
        entry = meta["bills"].setdefault(str(e["bill_id"]), {"number": e.get("number")})
        entry["ml"] = {f: e.get(f) for f in ("change_hash", "status", "status_date", "last_action", "last_action_date")}
        n += 1
    print(f"  master list: {n} bills", flush=True)
    return True


def own_copy(folder, meta, number):
    """Vermont's bills come from the Legislature's own API since 2026-11-30 (states/vt/fetch_api.py: history, sponsors,
    Act numbers, documents), read every run for changed bills, so LegiScan's full record adds only its roll calls (the
    API gives totals, LegiScan each member's vote) and hearings (its calendar). The API's saved copy of the bill
    (data/vt/api/<biennium>/bills/H.141.json), {} for a resolution (not shown on the site), or None for other states, or
    when the API hasn't got the bill yet."""
    parts = os.path.normpath(folder).split(os.sep)
    if "vt" not in parts:
        return None
    m = re.match(r"([HS])0*(\d+)$", number or "")
    if not m:
        return {}  # (a resolution: the site leaves them out, so nothing in its record goes first)
    year = str(((meta.get("session") or {}).get("year_end")) or "")
    if not year:
        return None
    return (read_json(os.path.join(DATA, "vt", "api", year, "bills", f"{m.group(1)}.{m.group(2)}.json")) or {}).get("bill")


def queue(folder, meta, session_id):
    """The session's bills whose full record is older than the master list, as (tier, -last action day, ...): 0 a status
    change or a major action, 1 a bill never saved, 2 a minor change (waits for leftover allowance or Sunday's dataset)."""
    out = []
    want = WANT_BILL.get(state_of(folder))
    for bid, e in meta["bills"].items():
        ml = e.get("ml") or {}
        if not ml.get("change_hash") or ml["change_hash"] == e.get("change_hash"):
            continue
        if want and not want.match(re.sub(r"^([A-Z]+)0*", r"\1", e.get("number") or "")):
            continue  # (not shown on the site: its dataset copy is enough)
        if not e.get("change_hash"):
            tier, why = 1, "new"
        else:
            saved = (read_json(os.path.join(folder, "bill", safe_name(e.get("number")) + ".json")) or {}).get("bill") or {}
            moved = ml.get("status") not in (None, saved.get("status"))
            tier, why = (0, "status" if moved else "major") if moved or MAJOR.search(ml.get("last_action") or "") else (2, "minor")
        own = own_copy(folder, meta, e.get("number")) if tier < 2 else None
        if own is not None:
            # (Vermont: the API already has the step; LegiScan's record is read first only for a roll call it doesn't
            # have yet, else with the minor changes, for its hearings: own_copy().)
            saved = saved if e.get("change_hash") else {}
            if len(own.get("RollCallVotes") or []) > len(saved.get("votes") or []):
                why = "roll call"
            else:
                tier, why = 2, "minor"
        day = (ml.get("last_action_date") or "")[:10]
        out.append((tier, -int(day.replace("-", "") or 0), session_id, int(bid), why, folder, meta))
    return out


def read_bills(todo, dry=False):
    """getBill for the queued bills in order, within the day's allowance: the first tier may spend all of it at any run,
    the others only their share of the day so far (a run every two hours), so a busy morning leaves room for the
    afternoon's floor votes. Each bill's roll calls not saved yet come with it (they never change) and count too.
    Returns the people named who aren't saved yet ({folder: set})."""
    each, spent, how = allowance()
    hour = 12 if PRETEND else datetime.now(timezone.utc).hour
    paced = -(-each * min(24, hour + 2) // 24)
    print(f"Daily allowance for full bill records: {each} ({how}); {spent} used today; "
          f"minor changes and new bills up to {paced} by this hour", flush=True)
    todo = sorted(todo, key=lambda t: t[:4])
    tiers = defaultdict(int)
    for t in todo:
        tiers[t[4]] += 1
    print("  waiting: " + (", ".join(f"{n} {w}" for w, n in sorted(tiers.items())) or "none"), flush=True)
    new_people = defaultdict(set)
    got = skipped = urgent_done = 0
    for tier, _, sid, bid, why, folder, meta in todo:
        if out_of_time():
            break
        if spent >= (each if tier == 0 else paced):
            break
        entry = meta["bills"][str(bid)]
        urgent_done += tier <= 1
        if time.time() - entry.get("fetched", 0) < BILL_EVERY:
            skipped += 1
            continue  # read within three hours: a later run
        if dry:
            spent += 1
            got += 1
            continue
        answer = query("getBill", id=bid)
        spent += 1
        count_read()
        if answer is None:
            continue
        bill = answer["bill"]
        write_json(os.path.join(folder, "bill", safe_name(bill["bill_number"]) + ".json"), {"bill": bill})
        bill_entry(meta, bill, time.time())
        got += 1
        skip = SKIP_ROLLCALL.get(state_of(folder))
        for v in bill.get("votes") or []:
            path = os.path.join(folder, "vote", f"{v['roll_call_id']}.json")
            if os.path.exists(path) or out_of_time() or (skip and skip.search(v.get("desc") or "")):
                continue
            rc = query("getRollCall", id=v["roll_call_id"])
            spent += 1
            count_read()
            if rc is None:
                continue
            write_json(path, {"roll_call": rc["roll_call"]})
            for m in rc["roll_call"].get("votes") or []:
                new_people[folder].add(m.get("people_id"))
        for s in bill.get("sponsors") or []:
            new_people[folder].add(s.get("people_id"))
        if got % 25 == 0:
            write_json(os.path.join(folder, "meta.json"), meta, indent=1)
    verb = "would read" if dry else "read"
    print(f"  {got} bills {verb}" + (" (roll calls not counted)" if dry else "") +
          (f"; {skipped} read within 3 hours wait" if skipped else "") +
          f"; {len(todo) - got - skipped} wait for a later day or Sunday's dataset", flush=True)
    URGENT[0] = sum(1 for t in todo if t[0] <= 1) - urgent_done
    return new_people


URGENT = [0]   # status changes, major actions and new bills read_bills() left for later: supplements wait for them

# Supplements (LegiScan's copies of documents a legislature posts beside its bills), by state: a module with
# wanted(cache) -> [(order, supplement_id, bill number, folder name)], read(), save(cache), take(cache, sid, bill,
# folder, supplement) and plan(cache) -> {session: documents to read}. Oklahoma's House and Senate staff summaries of
# its laws and vetoed bills (approved by the owner 2026-11-22; states/ok/summaries.py): about 1,900 documents for
# 2023-24 and 2025-26, each read once and kept for good.
SUPPLEMENTS = {"ok": "states.ok.summaries"}
SUPPLEMENT_DAY = 60      # at most this many getSupplement queries a day (and a third of the day's allowance)


OLD_TEXTS = {"ok": "states.ok.light_texts"}
OLD_TEXT_MONTH = "2026-12"   # the only month old texts are read (UTC): January's budget is untouched
OLD_TEXT_TOTAL = 20000       # queries for old texts in all, at most


def read_old_texts(states, dry=False):
    """Oklahoma's light history's long titles (states/ok/light_texts.py): getMasterList for each old session's bill ids,
    then getBill (the bill's texts) and getBillText (the one text wanted), most important bills first, only in
    OLD_TEXT_MONTH, after read_bills() and read_supplements() and only when no status change, major action or new bill
    waits, with what's left of the day's paced allowance (counted in it), and at most OLD_TEXT_TOTAL in all."""
    import importlib, shutil
    mods = [(st, importlib.import_module(OLD_TEXTS[st])) for st in states if st in OLD_TEXTS]
    if not mods:
        return
    now = TODAY.strftime("%Y-%m") if PRETEND else month()
    if now != OLD_TEXT_MONTH:
        return
    each, spent, _ = allowance()
    hour = 12 if PRETEND else datetime.now(timezone.utc).hour
    paced = -(-each * min(24, hour + 2) // 24)
    total = (read_json(USAGE, {}) or {}).get("oldTexts", 0)
    for st, mod in mods:
        cache = mod.read()
        todo = mod.wanted(cache)
        left = ", ".join(f"{k} {v:,}" for k, v in mod.plan(cache).items()) or "none"
        print(f"{st.upper()} old texts: {left} queries left; {total:,} of {OLD_TEXT_TOTAL:,} used so far; "
              f"allowance used today {spent} of {paced} by this hour", flush=True)
        if URGENT[0]:
            print(f"  {URGENT[0]} bills wait for their full record: old texts come after them", flush=True)
            return
        if not dry and not shutil.which("pdftotext"):
            print("  no pdftotext: old texts wait for a later run", flush=True)
            continue
        stages = None
        got = 0
        try:
            while todo:
                if spent >= paced or total >= OLD_TEXT_TOTAL or out_of_time():
                    break
                op, ident, key, _ = todo.pop(0)
                got += 1
                spent += 1
                total += 1
                if dry:
                    continue
                try:
                    answer = query(op, id=ident)
                except Stop as e:
                    # (One record LegiScan won't give is set aside, as a supplement is; the month's limit or a refused
                    # key stops the run.)
                    if "this month" in str(e) or "refused" in str(e):
                        raise
                    print(f"  {op} {key or ident}: {e}; set aside", flush=True)
                    answer = {}
                count_read()
                usage = read_json(USAGE, {}) or {}
                usage["oldTexts"] = total
                write_json(USAGE, usage, indent=1, sort_keys=True)
                if answer is None:
                    continue
                if op == "getBill" and stages is None:
                    stages = {f"{s}:{r['nums'][0]}": r.get("stage") or 0 for s, r in mod.records() if r.get("nums")}
                mod.take(cache, op, ident, key, answer, stages)
                if op == "getMasterList" and not todo:
                    todo = mod.wanted(cache)
                elif op == "getBill":
                    x = (cache.get("bills") or {}).get(key) or {}
                    if x.get("doc") and "text" not in x:
                        todo.insert(0, ("getBillText", x["doc"], key, None))
                if got % 40 == 0:
                    mod.save(cache)
        finally:
            if not dry and got:
                mod.save(cache)
        print(f"  {got} {'would be read' if dry else 'read'}; {total:,} of {OLD_TEXT_TOTAL:,} used in all", flush=True)


def read_supplements(states, dry=False):
    """getSupplement for the states' wanted documents, one query each, after the bills: only when read_bills() left no
    status change, major action or new bill waiting, within the day's paced allowance (they count in it, as getBill
    does: usage.json's "day" "reads", and its "supplements"), and at most min(SUPPLEMENT_DAY, a third of the allowance)
    a day. A dry run says how many it would read."""
    import importlib, shutil
    mods = [(st, importlib.import_module(SUPPLEMENTS[st])) for st in states if st in SUPPLEMENTS]
    if not mods:
        return
    each, spent, _ = allowance()
    hour = 12 if PRETEND else datetime.now(timezone.utc).hour
    paced = -(-each * min(24, hour + 2) // 24)
    day = (read_json(USAGE, {}) or {}).get("day") or {}
    done = day.get("supplements", 0) if day.get("date") == utc_today().isoformat() else 0
    cap = min(SUPPLEMENT_DAY, each // 3)
    for st, mod in mods:
        cache = mod.read()
        todo = mod.wanted(cache)
        left = ", ".join(f"{s}: {n}" for s, n in sorted(mod.plan(cache).items(), reverse=True)) or "none"
        print(f"{st.upper()} supplements: {len(todo)} documents to read (by session: {left}); {done} read today, "
              f"at most {cap} a day", flush=True)
        if URGENT[0]:
            print(f"  {URGENT[0]} bills with a status change, a major action or new wait for their full record: "
                  "supplements come after them", flush=True)
            return
        if not dry and not shutil.which("pdftotext"):
            print("  no pdftotext: supplements wait for a later run", flush=True)
            continue
        got = 0
        try:
            for _, sid, bill, folder in todo:
                if done >= cap or spent >= paced or out_of_time():
                    break
                got += 1
                done += 1
                spent += 1
                if dry:
                    continue
                try:
                    answer = query("getSupplement", id=sid)
                except Stop as e:
                    # One document LegiScan won't give (an answer that isn't OK) is set aside, so it can't stop every
                    # run; the month's limit or a refused key stops the run as usual.
                    if "this month" in str(e) or "refused" in str(e):
                        raise
                    print(f"  {bill} ({sid}): {e}; set aside", flush=True)
                    answer = {"supplement": {}}
                count_read()
                usage = read_json(USAGE, {}) or {}
                usage.setdefault("day", {})["supplements"] = done
                write_json(USAGE, usage, indent=1, sort_keys=True)
                if answer is None:
                    continue
                mod.take(cache, sid, bill, folder, answer.get("supplement") or {})
                if got % 20 == 0:
                    mod.save(cache)
        finally:
            if not dry and got:
                mod.save(cache)
        print(f"  {got} {'would be read' if dry else 'read'} (allowance used today: {spent} of {paced} by this hour); "
              f"{len(todo) - got} left for later days", flush=True)


def take_people(folder, meta, session_id, missing):
    if time.time() - meta.get("people_time", 0) < PEOPLE_EVERY:
        print(f"  {len(missing)} people not saved yet; the session's people are read once a week")
        return
    if out_of_time():
        return
    answer = query("getSessionPeople", id=session_id)
    if answer is not None:
        meta["people_time"] = time.time()
        for p in answer["sessionpeople"]["people"]:
            write_json(os.path.join(folder, "people", f"{p['people_id']}.json"), {"person": p})
        print(f"  people: {len(answer['sessionpeople']['people'])} read", flush=True)


def prepare_state(st, sessions, dry=False):
    """One state's dataset list, datasets and running sessions' master lists. Adds each running session to `sessions`
    as (folder, meta, session_id). Returns the parts left undone (sessions never downloaded)."""
    undone = []
    folder_of = base(st)
    if dry:
        path = os.path.join(SHARED, f"datasetlist_{st}.json")
        saved = read_json(path) or {}
        fresh = saved.get("date") == TODAY.isoformat()
        print(f"{st.upper()}: getDatasetList " + ("already read today" if fresh else "x1"))
        datasets = saved.get("datasetlist")
    else:
        datasets = dataset_list(st)
    if datasets is None:
        return ["datasetlist"]
    for ds in wanted(datasets, st):
        sid = ds["session_id"]
        folder = os.path.join(folder_of, str(sid))
        meta_path = os.path.join(folder, "meta.json")
        meta = read_json(meta_path) or {"bills": {}}
        # Only a session never downloaded holds the state off the site, and only once it has begun; a failed refresh
        # keeps the last dataset.
        holds = not meta.get("dataset_hash") and holds_back(st, ds)
        read_once = not holds
        # A finished special session never downloaded: one getDataset, at most SPECIALS_PER_RUN a run (the rest wait for
        # the next run; may_take() still decides).
        later = special(ds) and not running(ds) and not meta.get("dataset_hash") and BACKFILL[0] >= SPECIALS_PER_RUN
        if special(ds) and not running(ds) and not meta.get("dataset_hash") and not later:
            BACKFILL[0] += 1
        if dry:
            why = "" if holds else ("; a special session" if special(ds) else
                                    f"; opens {OPENS[st](int(ds['year_start']))}" if not begun(st, ds) else
                                    "; an older session the window added back" if not W.recent(int(ds["year_end"]), TODAY) else
                                    "; a new session, the last one's saved") + ", so it can't mark the state incomplete"
            note = ("getDataset x1 if listed (never read" + why + ")") if not meta.get("dataset_hash") else \
                "getDataset x1 (saved list's hash is newer)" if meta.get("dataset_hash") != ds["dataset_hash"] else \
                "dataset unchanged in the saved list (getDataset only if today's list has a new hash: Sundays)"
            if meta.get("dataset_hash") != ds["dataset_hash"] and may_take(ds):
                note = f"no getDataset: {may_take(ds)}"
            elif later:
                note = f"no getDataset in this run: {SPECIALS_PER_RUN} finished special sessions already (a later run)"
            elif meta.get("dataset_hash") != ds["dataset_hash"]:
                DATASETS_SENT[0] += 1  # (counted as a run would, for the run's cap)
            run = running(ds)
            every = MASTERLIST_EVERY if begun(st, ds) else MASTERLIST_BEFORE
            ml = "" if not run else ("; getMasterList x1" if time.time() - meta.get("masterlist_time", 0) >= every
                                     else "; master list read recently")
            print(f"  {ds['session_name']} ({sid}, {ds['year_start']}-{ds['year_end']}"
                  f"{', special' if special(ds) else ''}{', running' if run else ', over'}): {note}{ml}")
            if holds:
                undone.append(f"{sid}:dataset")
            if run:
                sessions.append((folder, meta, sid))
            continue
        if out_of_time():
            if not read_once:
                undone.append(f"{sid}:time")
            continue
        if later:
            print(f"{st.upper()} {ds['session_name']} (session {sid}): waits for a later run ({SPECIALS_PER_RUN} finished "
                  "special sessions a run)", flush=True)
            continue
        meta["session"] = {k: ds.get(k) for k in ("session_id", "state_id", "year_start", "year_end", "session_name",
                                                  "session_title", "session_tag", "special", "sine_die", "prior")}
        print(f"{st.upper()} {ds['session_name']} (session {sid}, {ds['year_start']}-{ds['year_end']})", flush=True)
        try:
            if meta.get("dataset_hash") != ds["dataset_hash"]:
                got = take_dataset(folder, meta, ds)
                if not got:
                    if not read_once:
                        undone.append(f"{sid}:dataset")
                    continue
                if got == "paused" and not read_once:
                    undone.append(f"{sid}:dataset")  # (never downloaded and held back: the master list still runs)
                if got is True:  # ("unreadable": a new session's dataset not out yet; "paused": may_take() said no;
                    write_json(meta_path, meta, indent=1)  # the master list below carries the session either way)
            else:
                print(f"  dataset unchanged ({ds.get('dataset_date')})")
            # A session over waits for the weekly datasets; the running ones are caught up (and, once, a finished
            # District of Columbia period: catch_up()).
            if running(ds) or catch_up(ds, meta):
                take_masterlist(meta, sid, MASTERLIST_EVERY if begun(st, ds) else MASTERLIST_BEFORE)
                sessions.append((folder, meta, sid))
        finally:
            write_json(meta_path, meta, indent=1)
    return undone


def never_read(st):
    """The sessions (from the last saved dataset list) whose dataset was never downloaded: what keeps the marker when a
    run stops early."""
    saved = read_json(os.path.join(SHARED, f"datasetlist_{st}.json"))
    if not saved:
        return ["datasetlist"]
    return [f"{d['session_id']}:dataset" for d in wanted(saved["datasetlist"], st)
            if holds_back(st, d) and not (read_json(os.path.join(base(st), str(d["session_id"]), "meta.json")) or {}).get("dataset_hash")]


def main():
    global KEY, TODAY, YEAR, PRETEND
    args = [a.lower() for a in sys.argv[1:]]
    dry = "--dry-run" in args
    pretend = [a.split("=", 1)[1] for a in args if a.startswith("--today=")]
    states = [a for a in args if not a.startswith("--")]
    if not states or any(s not in STATES for s in states) or (pretend and not dry):
        sys.exit(f"Usage: python3 legiscan.py [--dry-run [--today=YYYY-MM-DD]] {' '.join(STATES)}   (one or more)")
    # A state behind a switch (Alabama) is read only while it's on: added to the job's states by itself, and left out
    # when it's off, even if named.
    states = active(states) + [st for st in active(tuple(SWITCHED)) if st not in states]
    if dry:
        if pretend:
            TODAY, PRETEND = date.fromisoformat(pretend[0]), True
            YEAR = TODAY.year
        print(f"Dry run{' for ' + TODAY.isoformat() if pretend else ''}: no queries, nothing written. "
              f"LegiScan queries this month so far: {used():,} of {MONTHLY_STOP:,}")
        sessions = []
        for st in states:
            undone = prepare_state(st, sessions, dry=True)
            print(f"  {st.upper()} would be " + (f"incomplete ({' '.join(undone)}) unless today's list and datasets fill it"
                                                 if undone else "complete (on the site)"))
        todo = [t for folder, meta, sid in sessions for t in queue(folder, meta, sid)]
        print(f"Running sessions: {len(sessions)}; bills behind the saved master lists: {len(todo)}"
              " (today's master lists may show more)")
        read_bills(todo, dry=True)
        read_supplements(states, dry=True)
        read_old_texts(states, dry=True)
        return
    KEY = load_key()
    mark_day()
    cold_start()
    if paused_until() > time.time():
        print(f"LegiScan datasets paused until {_iso(paused_until())} (states/legiscan_taken.json): master lists and bills only",
              flush=True)
    stopped = None
    undone = {}
    sessions = []
    for st in states:
        marker = marker_path(st)
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        if not os.path.exists(marker):
            with open(marker, "w") as f:
                f.write("running\n")
        # A run stopped early (the month's limit, an error) leaves the saved copies as they were: only sessions never
        # downloaded keep the state off the site.
        if stopped:
            undone[st] = never_read(st)
            continue
        try:
            undone[st] = prepare_state(st, sessions)
        except Stop as e:
            stopped = str(e)
            print(stopped, flush=True)
            undone[st] = never_read(st)
        except Exception as e:  # never let a message carry the key
            print(scrub(f"{st.upper()}: {e.__class__.__name__} {e}"), flush=True)
            undone[st] = never_read(st)
    # Full records for all the running sessions together, most important first (no state's backlog crowds out
    # another's floor votes), then people. Bills not read now are shown from the master list and complete on Sunday.
    if sessions and not stopped:
        try:
            todo = [t for folder, meta, sid in sessions for t in queue(folder, meta, sid)]
            new_people = read_bills(todo)
            for folder, meta, sid in sessions:
                missing = {p for p in new_people.get(folder, ()) if p and not os.path.exists(os.path.join(folder, "people", f"{p}.json"))}
                if missing:
                    take_people(folder, meta, sid, missing)
        except Stop as e:
            stopped = str(e)
            print(stopped, flush=True)
        except Exception as e:
            print(scrub(f"bills: {e.__class__.__name__} {e}"), flush=True)
        finally:
            for folder, meta, sid in sessions:
                write_json(os.path.join(folder, "meta.json"), meta, indent=1)
    # Then supplements (Oklahoma's staff summaries), with what the bills left of the day's allowance.
    if not stopped:
        try:
            read_supplements(states)
        except Stop as e:
            stopped = str(e)
            print(stopped, flush=True)
        except Exception as e:
            print(scrub(f"supplements: {e.__class__.__name__} {e}"), flush=True)
    # Then, in December 2026 only, Oklahoma's old texts (its light history's long titles), with what's still left.
    if not stopped:
        try:
            read_old_texts(states)
        except Stop as e:
            stopped = str(e)
            print(stopped, flush=True)
        except Exception as e:
            print(scrub(f"old texts: {e.__class__.__name__} {e}"), flush=True)
    for st in states:
        marker = marker_path(st)
        if undone.get(st):
            with open(marker, "w") as f:
                f.write(" ".join(undone[st]) + "\n")
            print(f"{st.upper()}: incomplete ({' '.join(undone[st])})", flush=True)
        elif os.path.exists(marker):
            os.remove(marker)
    print(f"run: {round((time.time() - START) / 60)} min" + ("; stopped at the time limit" if out_of_time() else ""))
    print(f"LegiScan queries this month: {used():,} of {MONTHLY_STOP:,} allowed", flush=True)
    if stopped:
        sys.exit(1)


if __name__ == "__main__":
    main()
