"""Every bill as a plain link, for search engines: /<st>/bills/ (the place's sessions) and /<st>/bills/<session>/ (each
bill's number, linked to its own page, its title and where it stands), split into pages of PER bills.

Why (2026-12-21, the owner): Search Console listed 440,000 bill pages "Discovered - currently not indexed", never crawled
(Alaska's and Alabama's 2023 bills among the examples): they were in the sitemap only. Issue pages link only the bills
on an issue, legislators' pages only each member's five latest, so most bills had no link a crawler could follow. The
state page's footer links /<st>/bills/ ("All bills"). The addresses are the sitemap's (tools/sitemap.py): a session the
state's main page shows at /<st>/bill/<number>, the others at /<st>/bill/<session>/<number>.

Usage: python3 tools/bill_index.py OUT_DIR     (build_site.sh, after every place is built)
"""
import glob
import json
import os
import re
import sys
from html import escape, unescape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import site_meta  # noqa: E402

OUT = sys.argv[1]
PER = 2000
SITE_NAME = "State Bill Tracker"
STYLE = """:root { --bg: #f5f7f8; --fg: #132a2e; --muted: #46575c; --link: #00777e; --rule: #dde4e7; color-scheme: light; }
@media (prefers-color-scheme: dark) { :root { --bg: #0f1515; --fg: #e4eded; --muted: #a2b3b5; --link: #4cc3be; --rule: #2b3739; color-scheme: dark; } }
body { margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 32px max(16px, env(safe-area-inset-left, 0px)); }
main { max-width: 760px; margin: 0 auto; } h1 { font-size: 26px; line-height: 1.25; margin: 12px 0 8px; }
a { color: var(--link); font-weight: 600; } p { margin: 0 0 8px; } .muted, li span { color: var(--muted); font-size: 14px; }
ul { list-style: none; padding: 0; margin: 16px 0; } li { padding: 3px 0; border-bottom: 1px solid var(--rule); } li a { margin-right: 8px; }
nav.pages { margin: 16px 0; } nav.pages a { margin-right: 10px; }"""
NUM = re.compile(r"[A-Za-z]{1,7}\d{1,11}")


def page(title, desc, body, up, back):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · {SITE_NAME}</title>
<meta name="description" content="{escape(desc)}">
{site_meta.counter()}<style>
{STYLE}
</style></head><body><main>
<a href="{up}">&larr; {escape(back)}</a>
{body}
</main></body></html>
"""


def place_name(st):
    for f in sorted(glob.glob(os.path.join(OUT, st, "data", "issues_*.json"))):
        try:
            return json.load(open(f, encoding="utf-8"))["name"]
        except (OSError, ValueError, KeyError):
            pass
    return st.upper()


def short(t, n=140):
    t = re.sub(r"\s+", " ", unescape(str(t or ""))).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def main():
    n_pages = n_bills = 0
    for st in sorted(os.listdir(OUT)):
        try:
            index = json.load(open(os.path.join(OUT, st, "data", "status.json"), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        name, sess = place_name(st), []
        for session, one in sorted(index.items(), reverse=True):
            try:
                bills = json.load(open(os.path.join(OUT, st, "data", f"status_{session}.json"), encoding="utf-8"))["bills"]
            except (OSError, ValueError, KeyError):
                continue
            nums = sorted((n for n in bills if NUM.fullmatch(n)),
                          key=lambda n: [int(x) if x.isdigit() else x for x in re.findall(r"\d+|\D+", n)])
            if not nums:
                continue
            label = one.get("y") or session
            main_page = one.get("p") == "./"
            chunks = [nums[k:k + PER] for k in range(0, len(nums), PER)]
            sess.append((session, label, len(nums)))
            for i, part in enumerate(chunks, 1):
                folder = os.path.join(OUT, st, "bills", str(session), *([str(i)] if i > 1 else []))
                os.makedirs(folder, exist_ok=True)
                # (From /<st>/bills/<session>/[<i>/] to /<st>/bill/[<session>/]<number>.)
                to_st = "../../" + ("../" if i > 1 else "")
                where = to_st + "bill/" + ("" if main_page else f"{session}/")
                rows = "\n".join(f'<li><a href="{where}{n}">{escape(str(bills[n][0] if bills[n] else n))}</a>{escape(short(bills[n][1] if len(bills[n]) > 1 else ""))}'
                                 + (f' <span>{escape(str(bills[n][4]))}</span>' if len(bills[n]) > 4 and bills[n][4] else "") + "</li>"
                                 for n in part)
                nav = ""
                if len(chunks) > 1:
                    base = "../" if i > 1 else ""
                    nav = '<nav class="pages">' + "".join(
                        f'<span>{k}</span> ' if k == i else f'<a href="{base}{"" if k == 1 else f"{k}/"}">{k}</a>'
                        for k in range(1, len(chunks) + 1)) + "</nav>"
                first, last = part[0], part[-1]
                title = f"{name} bills, {label}" + (f" ({i} of {len(chunks)})" if len(chunks) > 1 else "")
                body = (f"<h1>{escape(title)}</h1><p class=\"muted\">{len(nums):,} bills"
                        + (f"; {escape(first)} to {escape(last)} here" if len(chunks) > 1 else "")
                        + f'. <a href="{"../" if i > 1 else ""}../">Other sessions</a></p>{nav}<ul>{rows}</ul>{nav}')
                open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(
                    page(title, f"All {len(nums):,} {name} bills of {label}"
                         + (f" ({first} to {last} on this page)" if len(chunks) > 1 else "")
                         + ", each with its title and where it stands: in committee, passed, signed into law or vetoed.", body, to_st, name))
                n_pages += 1
                n_bills += len(part)
        if sess:
            folder = os.path.join(OUT, st, "bills")
            os.makedirs(folder, exist_ok=True)
            items = "".join(f'<li><a href="{s}/">{escape(str(label))}</a><span>{n:,} bills</span></li>' for s, label, n in sess)
            open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(
                # (Descriptions long enough for search engines: Bing, 2026-12-30, found the 52-character ones too short.)
                page(f"{name} bills", f"Every {name} bill since {sess[-1][1]}, session by session: {sum(n for _, _, n in sess):,} bills in "
                     f"{len(sess)} sessions, each with its title and where it stands.", f"<h1>{escape(name)} bills</h1><ul>{items}</ul>", "../", name))
            n_pages += 1
    print(f"bill index: {n_bills:,} bills on {n_pages} pages")


if __name__ == "__main__":
    main()
