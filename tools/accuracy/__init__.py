"""Shared pieces of the daily accuracy check (tools/accuracy_check.py): the request helper each state's reader uses
(Ctx), and the generic reading of an official history (newest real step, decisive outcome).

Each state's reader is tools/accuracy/<st>.py (or a module named in READERS below for states sharing one), with:

    PACE = 2.0          seconds between its requests (at least the state's own rule, doubled where a crawl delay is
                        strict, since a download job may be reading the same server at the time)
    def official(session, num, ctx):
        One bill as its legislature's official source says it now. session: our session key ("2025" for 2025-26),
        num: our number without a version letter ("HB1234"), ctx: a Ctx. Returns None when the source has no such
        bill, else a dict:
          "lines": [[YYYY-MM-DD, words], ...]   the bill's history as the source gives it (any order), and/or
          "last":  YYYY-MM-DD, "words": str     its newest step, when the source gives one directly;
          "stage": 0-6 (stages.py's numbers)    only when the source says so directly (a status code) or the state's
                                                own converter decided it from these lines; else left out, and only
                                                the decisive outcomes (law, veto, sent to the governor) are compared,
                                                read from the lines by level();
          "url":   the bill's official page, for the report.
        Raise on a failure to read (counted as "unreachable", never a mismatch).
    def recent(session, ctx, since):      optional, cheap (a list the source gives in one request, or the saved
        download): numbers whose official record changed since that day, so the sample includes bills that moved
        there but maybe not here.
    def bulk(session, ctx):               optional: {number: dict as above} for every bill at once, at no cost to
        the legislature's server (LegiScan's saved master list): then every bill is compared.
    ROUTINE = re.compile(...)              optional: more lines this state's converter leaves out (paperwork).
"""
import json, os, re, ssl, subprocess, threading, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

from states.named_day import governor_day

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"


class Gap(Exception):
    """A known gap in the source (Hawaii's mirror has no 2026 pages yet): reported as "gap", never a LOOK by itself."""


class Ctx:
    """One state's requests: paced (PACE seconds apart), counted, retried once; a time budget for the state."""

    def __init__(self, st, pace, budget, data):
        self.st, self.pace, self.budget, self.data = st, pace, budget, data
        self.requests, self.started, self._last = 0, time.time(), 0.0
        self.notes = []
        self.refused = None
        self._lock = threading.Lock()

    def over(self):
        return time.time() - self.started > self.budget

    def tick(self, n=1):
        """Count requests made by a state's own fetch functions (called instead of get())."""
        self.requests += n

    def wait(self):
        with self._lock:
            gap = self.pace - (time.time() - self._last)
            if gap > 0 and self._last:
                time.sleep(gap)
            self._last = time.time()

    def get(self, url, headers=None, data=None, binary=False, timeout=60, tries=2, context=None, method=None):
        """GET (or POST with data: a dict is form-encoded, bytes sent as is) -> text (or bytes). Raises on failure."""
        err = None
        if self.refused:
            # A server that answered "too many requests" twice isn't asked again this run (2026-12-02: flsenate.gov,
            # which turns GitHub's runs away while the Florida download reads it, got 4 requests in 4 minutes).
            raise self.refused
        for attempt in range(tries):
            self.wait()
            self.requests += 1
            try:
                body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
                req = urllib.request.Request(url, data=body, headers={"User-Agent": AGENT, **(headers or {})},
                                             method=method)
                with urllib.request.urlopen(req, timeout=timeout, context=context) as r:
                    raw = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        import gzip
                        raw = gzip.decompress(raw)
                    if binary:
                        return raw
                    cs = r.headers.get_content_charset() or "utf-8"
                    return raw.decode(cs, "replace")
            except urllib.error.HTTPError as e:
                err = e
                if e.code in (403, 404, 410):
                    raise
                if e.code == 429:
                    if attempt + 1 >= tries:
                        self.refused = e
                        break
                    # The server's own wait (a number of seconds), as long as the state's time allows; else stop.
                    ra = e.headers.get("Retry-After") or ""
                    wait = int(ra) if ra.isdigit() else 60
                    if wait > self.budget - (time.time() - self.started) - 5:
                        self.refused = e
                        break
                    time.sleep(wait)
            except Exception as e:  # network
                err = e
                time.sleep(3)
        raise err

    def curl(self, url, extra=()):
        """For servers Python's TLS won't talk to (a missing intermediate certificate: Illinois, Mississippi)."""
        self.wait()
        self.requests += 1
        out = subprocess.run(["curl", "-sS", "--fail", "--max-time", "60", "-A", AGENT, *extra, url],
                             capture_output=True)
        if out.returncode:
            raise RuntimeError(f"curl {out.returncode}: {out.stderr.decode('utf-8', 'replace')[:120]}")
        return out.stdout.decode("utf-8", "replace")

    def json(self, url, **kw):
        return json.loads(self.get(url, **kw))

    def key(self, env, path=None):
        """A secret from the environment (GitHub) or ~/.<file> (the owner's computer); never printed."""
        k = os.environ.get(env) or ""
        if not k and path:
            try:
                k = open(os.path.expanduser(path)).read()
            except OSError:
                pass
        return k.strip()

    def path(self, *parts):
        """A path in the state's saved download (data/<st>/... on GitHub, restored before the checks)."""
        return os.path.join(self.data, *parts)


# --- Reading an official history -------------------------------------------------------------------------------------

# Lines our converters leave out or that aren't a step (paperwork); a newer one of these never makes us "stale".
PAPERWORK = re.compile(
    r"effective date|\beffective\b|fiscal note|explanation of vote|filed with (?:the )?secretary of state|"
    r"secretary of state|printer|\bprinted\b|\breprinted\b|engross|enroll(?!ed bill (?:sent|delivered|presented))|"
    r"chapter (?:number )?(?:assigned|\d+)|transmitted to (?:the )?(?:house|senate|assembly)|journal|"
    r"\bcorrected\b|\bcorrection\b|sponsor(?:s|ship)? (?:added|removed|withdrawn)|co-?sponsor|co-?author|"
    r"added as|removed as|withdrawn as|motion to (?:print|reprint)|fiscal|bill text|amendment .* (?:filed|offered)|"
    r"\bfirst reading\b|read first time|report printed|placed on file|referred to (?:the )?(?:engrossing|enrolling)|"
    r"returned to (?:the )?(?:house|senate) (?:of origin)?$|message|signed by (?:the )?(?:speaker|president|presiding|"
    r"lieutenant)|presiding officers?'? signature|\bspeaker signed|president signed|vote explained|remarks",
    re.I)

SIGNED = re.compile(r"\bsigned by (?:the )?governor|governor'?s? (?:signed|approved|signature)|approved by (?:the )?governor|"
                    r"\bsigned\b(?! by the (?:speaker|president of the senate|president pro|senate president|lieutenant|"
                    r"presiding|chief clerk|secretary))(?=.*(?:governor|chapter|act|law|\bc\.?\s*\d|\d{4}))|"
                    r"became (?:law|act)|without (?:the |his |her |my )?(?:governor'?s? )?signature|"
                    r"w/o (?:the )?(?:governor'?s? )?sign|signed into law|public law(?: no\.?)? \d|became public law|"
                    r"veto overridden|override(?:s|n)? (?:the )?veto|overrode|veto (?:was )?over-?ridden|"
                    r"passed (?:over|notwithstanding) (?:the )?(?:governor'?s? )?(?:veto|objection)", re.I)
# The governor's own signature (not an override).
GOV_SIGNED = re.compile(r"\bsigned by (?:the )?governor|governor'?s? (?:signed|approved|signature)|approved by (?:the )?governor|"
                        r"signed into law|became (?:law|act)|without (?:the |his |her |my )?(?:governor'?s? )?signature", re.I)
# One house's vote to override: a law only once both houses have (Oklahoma's "Veto overridden: Ayes: 40 Nays: 7", then
# "To Senate"), so a single such line decides nothing.
OVERRIDE = re.compile(r"veto overridden|override(?:s|n)? (?:the )?veto|overrode|veto (?:was )?over-?ridden|"
                      r"passed (?:over|notwithstanding) (?:the )?(?:governor'?s? )?(?:veto|objection)", re.I)
VETOED = re.compile(r"\bveto(?:ed)?\b(?!.*(?:overrid|over-?ridden|overrode|notwithstanding|sustain.*fail))|pocket veto|"
                    r"line[- ]item veto", re.I)
LINE_ITEM = re.compile(r"line[- ]item|item veto|partial(?:ly)? veto|vetoed in part|with (?:item )?vetoes", re.I)
TO_GOV = re.compile(r"(?:delivered|presented|sent|transmitted|enrolled and sent|to be presented|forwarded) to (?:the )?"
                    r"(?:governor|president|mayor)|^to (?:the )?governor\b|"
                    r"received by (?:the )?governor|presented to the president", re.I)


def iso(day):
    """'3/14/2026', '2026-03-14T00:00:00', 'March 14, 2026' -> '2026-03-14' ('' when not a date)."""
    s = (day or "").strip()
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", s)
    if m:
        return m.group(0)
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", s)
    if m:
        y = int(m.group(3))
        y += 2000 if y < 100 else 0
        return f"{y:04d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.match(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}),? (\d{4})", s)
    if m:
        months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        if m.group(1) in months:
            return f"{m.group(3)}-{months.index(m.group(1)) + 1:02d}-{int(m.group(2)):02d}"
    return ""


def newest(lines, routine=None, today=None):
    """(day, words) of the newest real step: dated no later than today, not paperwork (PAPERWORK or the state's
    ROUTINE); the last such line of that day in the source's order."""
    today = today or date.today().isoformat()
    best = ("", "")
    for d, w in lines:
        d = iso(d)
        if not d or d > today:
            continue
        decisive = SIGNED.search(w or "") or VETOED.search(w or "") or TO_GOV.search(w or "")
        if not decisive and (PAPERWORK.search(w or "") or (routine and routine.search(w or ""))):
            continue
        if decisive:
            # The governor's day the line's words name, as the converters date it (states/named_day.py, 2026-12-06):
            # Oklahoma's "Approved by Governor 05/03/2025" is LegiScan's line of 2025-05-05, the day it was entered,
            # and was a stale FAIL against our 2025-05-03 (the 2026-12-08 checked publish: 231 of 5,809 bills).
            d = governor_day(w or "", d)
        if d >= best[0]:
            best = (d, w)
    return best


# A failed attempt to override: the veto stands (North Carolina's "Failed to Override Veto", S 50 of 2025, 2026-12-15,
# which OVERRIDE and SIGNED read as a law).
OVERRIDE_FAILED = re.compile(r"fail(?:ed|s)? to override|override (?:attempt |vote )?(?:fail|lost)|not overridden|"
                             r"veto (?:was |is )?sustained|sustain(?:ed|s)? (?:the )?(?:governor'?s? )?veto", re.I)


def level(lines):
    """The decisive outcome the lines show: "law", "veto" (standing), "gov" (sent to the governor, not yet acted on),
    or None. The newest decisive line wins (a veto then an override is a law; a line-item veto of a signed bill a law)."""
    out, overrides = None, 0
    for d, w in sorted(((iso(d), w or "") for d, w in lines), key=lambda x: x[0]):
        if OVERRIDE_FAILED.search(w):
            out = "veto"
        elif OVERRIDE.search(w) and not GOV_SIGNED.search(w):
            overrides += 1
            # (Two houses' overrides, or one line saying the bill passed over the veto, make a law; one house's alone
            # leaves it undecided here.)
            out = "law" if overrides >= 2 or re.search(r"both houses|became law|notwithstanding", w, re.I) else None
        elif SIGNED.search(w):
            out = "law"
        elif VETOED.search(w):
            if LINE_ITEM.search(w):
                # (A partial or line-item veto leaves the rest a law: Mississippi's "Partially Vetoed By Governor".)
                out = "law"
                continue
            out = "veto"
        elif TO_GOV.search(w) and out is None:
            out = "gov"
    return out


def stage_level(stage):
    """Our stage as the same coarse outcome."""
    return {5: "law", 6: "veto", 4: "gov"}.get(stage)


def days_between(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def ago(days):
    return (date.today() - timedelta(days=days)).isoformat()
