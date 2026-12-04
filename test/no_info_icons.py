"""Explanations are dotted words (TERM() in tracker.html, infoTerm() in common.js), never ⓘ icons (the owner, 2026-11-28).

Fails when page code draws an ⓘ: the mark itself (&#9432; or an element holding only ⓘ), a call to TIP(, TIPI(, TIPR( or infoTip(/infoTipHtml(, or a class="tip" element, in
tracker.html, lists_pages/, home.html, issues_site.py or a state's profile.js. ALLOWED lists the few with no words to put
the explanation on (each with why). Run by test/check.sh.
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (file, a piece of the line): the search box's help, beside a text field with no words of its own.
ALLOWED = [
    ("tracker.html", 'class="tip" aria-label="How to search"'),
]
CALL = re.compile(r'(?<![\w.])(?:TIP|TIPI|TIPR|infoTip|infoTipHtml)\(')
CLS = re.compile(r'class=\\?"tip[\s"\\]')
# The ⓘ itself, written as a character or an entity (the issue pages' party menu had a bare &#9432; button until 2026-12-04).
MARK = re.compile(r'&#9432;|&#x24d8;|\\u24d8|>\s*\u24d8\s*<', re.I)
files = ["tracker.html", "home.html", "issues_site.py"] + sorted(glob.glob(os.path.join(HERE, "lists_pages", "*"))) + sorted(glob.glob(os.path.join(HERE, "states", "*", "profile.js")))
bad = []
for f in files:
    path = f if os.path.isabs(f) else os.path.join(HERE, f)
    if not os.path.isfile(path) or not path.endswith((".html", ".js", ".py")):
        continue
    rel = os.path.relpath(path, HERE)
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        code = line.split("//")[0] if path.endswith(".js") else line
        if re.match(r"\s*(?:#|//|/\*|\*)", line):
            continue
        hits = [m for m in CALL.finditer(code) if not re.search(r"(?:const|function|def)\s+$", code[:m.start()])]
        if (hits or CLS.search(line) or MARK.search(code)) and not any(rel == a and piece in line for a, piece in ALLOWED):
            bad.append(f"{rel}:{n}: {line.strip()[:120]}")
if bad:
    print("An ⓘ icon in page code (explanations are dotted words: TERM(html, text); test/no_info_icons.py lists the exceptions):")
    print("\n".join(bad))
    sys.exit(1)
print("No ⓘ icons: explanations are dotted words.")
