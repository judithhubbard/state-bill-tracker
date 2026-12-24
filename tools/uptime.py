#!/usr/bin/env python3
"""Is statebilltracker.org up? Every hour (.github/workflows/uptime.yml; the owner, 2026-12-23: the daily checks would
find an outage only the next day). Loads one page of each kind and checks each answers 200 with words it must have:
the front page, a state's page and its script, a bill page (made by the Function on request), a legislators page,
Your bills, an issue page, the rules page, the status file the state pages read, and the two Workers (lists, emails).
A part that fails is tried again after RETRY seconds; only a second failure fails the run (GitHub emails the owner), so
a blip doesn't. Nothing is changed or posted.
Usage: python3 tools/uptime.py [--retry SECONDS]
"""
import json, os, re, sys, time, urllib.request

SITE = "https://statebilltracker.org/"
LISTS = "https://state-lists.lists-worker.workers.dev/health"
RETRY = int(sys.argv[sys.argv.index("--retry") + 1]) if "--retry" in sys.argv else 180


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org uptime check"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read().decode("utf-8", "replace")


def bill_page():
    """A bill page's address from the sitemap (each one is made by the Function when asked for)."""
    _, xml = get(SITE + "sitemap-bills-ny-2025.xml")
    return re.search(r"<loc>([^<]+)</loc>", xml).group(1)


def script_of(page):
    """The state page's main script (/assets/app.<hash>.js): a page whose script is missing shows only its frame."""
    _, html = get(SITE + page)
    return SITE + re.search(r'src="/(assets/app\.[0-9a-f]+\.js)"', html).group(1)


# (name, address or a function giving it, words the answer must have)
PARTS = [
    ("Front page", SITE, "State Bill Tracker"),
    ("A state's page", SITE + "mi/", "Michigan"),
    ("A state page's script", lambda: script_of("mi/"), "function"),
    ("A bill page", bill_page, "New York"),
    ("A legislators page", SITE + "us/legislators/", "Congress"),
    ("Your bills", SITE + "your-bills/", "Your bills"),
    ("An issue page", SITE + "issues/popularvote/", "National Popular Vote"),
    ("The rules page", SITE + "rules/", "Rules open for comment"),
    ("The status file", SITE + "status.json", '"ny"'),
    ("The lists Worker", LISTS, '"ok":true'),
    ("The email Worker", SITE + "emails/confirm", "<html"),
]


def check(part):
    name, url, words = part
    try:
        url = url() if callable(url) else url
        status, body = get(url)
        if status != 200:
            return f"{name}: {url} answered {status}"
        if words not in body:
            return f"{name}: {url} answered without \"{words}\""
        return None
    except Exception as e:
        return f"{name}: {url if isinstance(url, str) else '(address not found)'}: {type(e).__name__}: {e}"


def main():
    bad = [(p, why) for p in PARTS if (why := check(p))]
    if bad:
        print(f"Failed once, trying again in {RETRY} seconds:", *[w for _, w in bad], sep="\n  ")
        time.sleep(RETRY)
        bad = [(p, why) for p, _ in bad if (why := check(p))]
    report = ("## The site is down in part\n\n" + "\n".join(f"- {w}" for _, w in bad) + "\n") if bad else f"## Up: all {len(PARTS)} parts answered\n"
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(report)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
