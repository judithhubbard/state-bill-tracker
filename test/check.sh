#!/bin/bash
# Quick check after editing tracker.html or build_data.py:
#   1. the page's main script parses (a duplicate name or stray bracket breaks the whole page),
#   2. the current session's page builds,
#   3. headless Chrome clicks every button, tab and filter and reports script errors,
#   and every file the build reads is in the build cache's key (test/cache_key_check.py).
# Usage: test/check.sh [session]   (default: the newest session in data/)
set -e
cd "$(dirname "$0")/.."
TMP=$(mktemp -d)
SESSION=${1:-$(ls data/bills_*.json* | sed -E 's/.*bills_([0-9]{4}).*/\1/' | sort -n | tail -1)}
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

python3 -c "
import re, sys
s = open('tracker.html').read()
open(sys.argv[1], 'w').write(max(re.findall(r'<script>(.*?)</script>', s, re.S), key=len))
" "$TMP/main.js"
# (Each its own command, so set -e stops on a failure: inside an && chain it didn't, and a duplicate `const andList`
# broke every page while the click test passed, 2026-12-23.)
node --check "$TMP/main.js" || { echo "FAIL: the page's main script doesn't parse (above)"; exit 1; }
for f in states/*/profile.js; do node --check "$f" || { echo "FAIL: $f doesn't parse"; exit 1; }; done
echo "Scripts parse."

# The short forms ("IDA" for "industrial development agency", 2026-12-15) are listed twice: the bill pages' titles
# (lists_pages/bill_worker.js), the state search (tracker.html) and the front page's (lists_pages/status.js). They must
# be the same list.
python3 -c "
import re
lists = [re.sub(r'\s+', ' ', re.search(r'const SHORT_FORMS = \[.*?\n\s*\];', open(f).read(), re.S).group(0))
         for f in ('tracker.html', 'lists_pages/bill_worker.js', 'lists_pages/status.js')]
assert len(set(lists)) == 1, 'SHORT_FORMS differ between tracker.html, lists_pages/bill_worker.js and lists_pages/status.js'
lists = [re.sub(r'\s+', ' ', re.search(r'const STATE_SHORT_FORMS = \{.*?\n\s*\};\n.*?const shortsFor = [^\n]*', open(f).read(), re.S).group(0))
         for f in ('tracker.html', 'lists_pages/bill_worker.js', 'lists_pages/status.js')]
assert len(set(lists)) == 1, 'STATE_SHORT_FORMS differ between tracker.html, lists_pages/bill_worker.js and lists_pages/status.js'
print('Short forms agree.')
"

# Explanations are dotted words (TERM), never ⓘ icons (the owner, 2026-11-28): no TIP(/TIPI(/TIPR( or class="tip" in page
# code but the short list in test/no_info_icons.py.
python3 test/no_info_icons.py
python3 test/place_names.py
python3 test/vacant_check.py

# Top-level functions declared twice silently replace each other (no error), so look for them.
DUPES=$(grep -oE '^(async )?function [A-Za-z0-9_]+' tracker.html | awk '{print $NF}' | sort | uniq -d)
if [ -n "$DUPES" ]; then echo "Functions declared twice: $DUPES"; exit 1; fi
# The same in the build's Python (2026-12-14: a second build_data.py member_key() replaced the first and failed every
# state's build in the publish).
for f in build_data.py issues_site.py person_pages.py front_page.py search_site.py; do
  PYD=$(grep -oE '^def [A-Za-z0-9_]+' "$f" | awk '{print $2}' | sort | uniq -d)
  if [ -n "$PYD" ]; then echo "$f: functions defined twice: $PYD"; exit 1; fi
done

# GitHub runs each job's commands under "bash -e", so "a.py; x=$?; b.py" stops at a.py's failure and b.py never runs
# (Alabama's contacts.py, 2026-12-03): write "x=0; a.py || x=$?; b.py".
BADRUN=$(grep -nE '; *[A-Za-z_]+=\$\?' .github/states.json .github/workflows/*.yml | grep -vE '\|\| *[A-Za-z_]+=\$\?' || true)
if [ -n "$BADRUN" ]; then echo "A command's failure would stop the step under bash -e (use 'x=0; cmd || x=\$?'):"; echo "$BADRUN"; exit 1; fi

# Each state's governor's deadline against its constitution's rule (test/deadlines.js; under a second).
node test/deadlines.js > "$TMP/deadlines.txt" || { grep -v '^KNOWN' "$TMP/deadlines.txt"; exit 1; }
tail -1 "$TMP/deadlines.txt"

# A named list's save keeps its sections and sides (named.js and the lists Worker; 2026-12-09, the owner's list lost its
# headings when its key was pasted on Your bills).
node test/lists_save_check.mjs > "$TMP/lists_save.txt" || { cat "$TMP/lists_save.txt"; exit 1; }
tail -1 "$TMP/lists_save.txt"
# The bill emails (alerts_worker/): confirmed before anything is sent, one email a day, no step twice, unsubscribing deletes
# everything; with the email service made up (2026-12-10).
node --no-warnings test/alerts_check.mjs > "$TMP/alerts.txt" || { cat "$TMP/alerts.txt"; exit 1; }
tail -1 "$TMP/alerts.txt"
# Suggestions to a list's author: private to its editors, and the spam checks hold (the lists Worker; 2026-12-09).
node test/lists_suggest_check.mjs > "$TMP/lists_suggest.txt" || { cat "$TMP/lists_suggest.txt"; exit 1; }
node test/lists_feedback_check.mjs > "$TMP/lists_feedback.txt" || { cat "$TMP/lists_feedback.txt"; exit 1; }
tail -1 "$TMP/lists_suggest.txt"
# A group list's "opened N times" counts people only: not its editors, the owner's token, our scripts (User-Agent
# statebilltracker-admin), link previews or programs and bots (the lists Worker; 2026-12-09).
node test/lists_views_check.mjs > "$TMP/lists_views.txt" || { cat "$TMP/lists_views.txt"; exit 1; }
tail -1 "$TMP/lists_views.txt"

# Every file the build reads is in the build cache's key (state_hash.py), so the cache can't go stale (about 30 s).
python3 test/cache_key_check.py wy

# Logic and settings written in both the build (Python) and the pages (JavaScript) must agree (notes/duplication.md):
# profile.py against profile.js (test/profile_check.py, about 10 s); the build's ports of page logic against tracker.html
# (test/ports_check.js), on a public build of one small state (from the build cache, .build-cache/, after the first time).
python3 test/profile_check.py
# The color tokens pages share have the same values everywhere (test/tokens_check.py).
python3 test/tokens_check.py
# LegiScan's getDataset guard (legiscan.py's may_take(): no dataset asked for twice, a refusal pauses them), with a
# fake API (test/legiscan_datasets_check.py, under a second).
python3 test/legiscan_datasets_check.py > "$TMP/legiscan.log" 2>&1 || { grep -v '^ok' "$TMP/legiscan.log"; exit 1; }
# Special sessions in the LegiScan job (2026-12-14): which datasets a run takes, from a made-up session list, no queries.
python3 test/legiscan_specials_check.py > "$TMP/legiscan_sp.log" 2>&1 || { grep -v '^ok' "$TMP/legiscan_sp.log"; exit 1; }
PUB=${PUB_STATE:-wy}
if [ -n "$(ls "data/$PUB" 2>/dev/null | grep -v district_towns.json)" ]; then
  SITE_URL=http://localhost:8765/ python3 build_data.py --state "$PUB" --github "$TMP/pub/$PUB" > "$TMP/pub.log" 2>&1 || { tail -20 "$TMP/pub.log"; exit 1; }
  node test/ports_check.js "$TMP/pub"
else
  echo "(No data for $PUB here: test/ports_check.js skipped.)"
fi

python3 build_data.py "$SESSION" > "$TMP/build.log" 2>&1 || { tail -20 "$TMP/build.log"; exit 1; }
echo "Built site/$SESSION.html."

cat "site/$SESSION.html" test/crawl.js > "$TMP/crawl.html"
"$CHROME" --headless=new --disable-gpu --user-data-dir="$TMP/chrome" --virtual-time-budget=60000 \
  --dump-dom "file://$TMP/crawl.html" 2>/dev/null > "$TMP/dom.html"
python3 - "$TMP/dom.html" <<'PY'
import html, re, sys
d = open(sys.argv[1]).read()
m = re.search(r'<pre id="RESULT">(.*?)</pre>', d, re.S)
if not m:
    sys.exit("The click test didn't finish (the page may not have loaded).")
out = html.unescape(m.group(1))
for line in out.splitlines():
    if line.startswith("clicked") or "ERROR" in line:
        print(line)
sys.exit(1 if re.search(r"ERRORS: \S", out) or "  ERROR" in out else 0)
PY
echo "Click test passed."
rm -rf "$TMP"
