"""The main How page, /how/: what every legislature's lawmaking shares and where states differ, with a link to each place's
own page (/<st>/how/, build_data.py's how_page()). Built after the states (build_site.sh), from the How pages they made:
a place without one isn't listed. 2026-12-21, the owner: "Should there be a main 'how' page that links to all of them?"

Usage: python3 how_site.py OUT_DIR
"""
import html, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_meta  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CITIES = ("nyc", "chi", "sea", "mke", "dc")  # (as the front page groups them: build_site.sh's "cities")

LAUNCHED = os.environ.get("LAUNCHED", "0") == "1"


def main(out):
    places = []
    for st in sorted(os.listdir(out)):
        f = os.path.join(out, st, "how", "index.html")
        if len(st) not in (2, 3) or not os.path.isdir(os.path.join(HERE, "states", st)) or not os.path.exists(f):
            continue
        m = re.search(r"<h1>How a bill becomes law in ([^<]+)</h1>", open(f, encoding="utf-8").read())
        if m:
            places.append((st, html.unescape(m.group(1))))
    if not places:
        print("how page: no state How pages; not built")
        return
    states = sorted([p for p in places if p[0] != "us" and p[0] not in CITIES], key=lambda p: p[1].removeprefix("the "))
    cities = sorted([p for p in places if p[0] in CITIES], key=lambda p: p[1].removeprefix("the "))
    us = [p for p in places if p[0] == "us"]
    item = lambda st, name: f'<li><a href="../{st}/how/">{html.escape(name.removeprefix("the "))}</a></li>'
    title = "How a bill becomes law in each state"
    desc = ("How a bill becomes law in every state legislature and in Congress: what they share, where they differ, and "
            "each one's steps.")
    robots = "" if LAUNCHED else '<meta name="robots" content="noindex, nofollow">\n'
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · State Bill Tracker</title>
{robots}<meta name="description" content="{site_meta.attr(desc)}">
{site_meta.tags(f"{title} · State Bill Tracker", desc, site_meta.root() + "how/")}
{site_meta.counter()}<style>
:root {{ --bg: #f5f7f8; --fg: #132a2e; --muted: #46575c; --link: #00777e; --rule: #dde4e7; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #0f1515; --fg: #e4eded; --muted: #a2b3b5; --link: #4cc3be; --rule: #2b3739; color-scheme: dark; }} }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 17px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 32px max(16px, env(safe-area-inset-left, 0px)); }}
main {{ max-width: 720px; margin: 0 auto; }} h1 {{ font-size: 28px; line-height: 1.25; margin: 12px 0 16px; }}
h2 {{ font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin: 32px 0 10px; padding-top: 14px; border-top: 1px solid var(--rule); }}
p {{ margin: 0 0 12px; }} a {{ color: var(--link); font-weight: 600; }}
ol.steps {{ padding-left: 1.3em; }} ol.steps li {{ margin: 0 0 8px; }}
ul.places {{ list-style: none; padding: 0; margin: 0; columns: 3 11em; column-gap: 24px; }} ul.places li {{ padding: 2px 0; break-inside: avoid; }}
</style></head><body><main>
<a href="../">&larr; State Bill Tracker</a>
<h1>{title}</h1>
<p>Every state legislature makes laws in much the same way:</p>
<ol class="steps">
<li>A legislator introduces a bill.</li>
<li>A committee holds a hearing on it and votes. Most bills stop here.</li>
<li>The full house votes on it, then the other house does the same.</li>
<li>Both houses pass the same text, and it goes to the governor, who signs it or vetoes it.</li>
<li>The legislature can override a veto with a larger vote.</li>
</ol>
<p>The details differ. Nebraska has one house. Some legislatures meet only every other year. How long the governor has to
decide, what happens to a bill the governor doesn't sign, and how many votes an override takes all vary from state to
state. Each page below explains one legislature's steps in plain words.</p>
<h2>The states</h2>
<ul class="places">
{chr(10).join(item(*p) for p in states)}
</ul>
{('<h2>Cities</h2><ul class="places">' + chr(10).join(item(*p) for p in cities) + "</ul>") if cities else ""}
{'<p style="margin-top:20px">And for federal laws: <a href="../us/how/">How a bill becomes law in Congress</a></p>' if us else ""}
</main></body></html>
"""
    os.makedirs(os.path.join(out, "how"), exist_ok=True)
    with open(os.path.join(out, "how", "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"how page: {len(places)} places")


if __name__ == "__main__":
    main(sys.argv[1])
