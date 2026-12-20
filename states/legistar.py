"""A city council's records from Granicus's Legistar Web API (webapi.legistar.com/v1/<client>/), shared by the cities on the
site (New York City first, 2026-12-20; notes/nyc-council-survey.md, and the 27 other cities that answer it: notes/todo.md,
"Cities").

webapi.legistar.com has no robots.txt. Requests go one at a time, at most one a second. New York City's needs a token (the
Council's, issued to the owner on 2026-12-17: ~/.nyc_council_api_key, or NYC_COUNCIL_KEY in GitHub's runs), sent as
?token= and never printed: errors are reported without the address. Its User-Agent must be "GovMeetingsLegistarAPI"
(Granicus's required name, the Council's email of 2026-12-18: notes/data-requests.md); other clients get
"statebilltracker.org".

OData paging: $top is at most 1000; all_pages() follows $skip.
"""
import json, os, time, urllib.error, urllib.parse, urllib.request

BASE = "https://webapi.legistar.com/v1/"
AGENTS = {"nyc": "GovMeetingsLegistarAPI"}
TOKENS = {"nyc": ("NYC_COUNCIL_KEY", "~/.nyc_council_api_key")}
DELAY = 1.05


class LegistarError(Exception):
    pass


class Client:
    def __init__(self, client):
        self.client = client
        self.count = 0
        self._last = 0.0
        self._tok = ""
        if client in TOKENS:
            env, path = TOKENS[client]
            tok = os.environ.get(env) or ""
            if not tok:
                try:
                    tok = open(os.path.expanduser(path)).read()
                except OSError:
                    tok = ""
            self._tok = tok.strip()
            if not self._tok:
                raise LegistarError(f"no key for {client}: set {env} or write {path}")

    def get(self, path, tries=3, **params):
        """One request: the parsed JSON. Errors name the path, never the token."""
        q = dict(params)
        if self._tok:
            q["token"] = self._tok
        url = BASE + self.client + "/" + path + ("?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote) if q else "")
        req = urllib.request.Request(url, headers={"User-Agent": AGENTS.get(self.client, "statebilltracker.org"),
                                                   "Accept": "application/json"})
        for i in range(tries):
            wait = DELAY - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            self.count += 1
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and i + 1 < tries:
                    time.sleep(10 * (i + 1))
                    continue
                raise LegistarError(f"{path}: HTTP {e.code}") from None
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                if i + 1 < tries:
                    time.sleep(10 * (i + 1))
                    continue
                raise LegistarError(f"{path}: {type(e).__name__}") from None

    def all_pages(self, path, **params):
        out, skip = [], 0
        while True:
            r = self.get(path, **{**params, "$top": 1000, "$skip": skip})
            if not isinstance(r, list):
                raise LegistarError(f"{path}: not a list")
            out += r
            if len(r) < 1000:
                return out
            skip += 1000
