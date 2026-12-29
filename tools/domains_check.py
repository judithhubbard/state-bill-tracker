#!/usr/bin/env python3
"""The domains and the email records (monthly-checks.yml, 2026-12-29, the owner's yes): what would fail silently.

1. Each domain's registration (RDAP, the registries' own answer): fails when one expires within 60 days. Porkbun renews
   them if auto-renew is on and the card works; this says so before a lapse would take the site or the old site's
   forwarding down. statebilltracker.org and .com, albanybilltracker.org (it forwards old visitors, CLAUDE.md).
2. The records the bill emails need (alerts_worker/src/mail.js sends from bills@statebilltracker.org through Resend):
   Resend's DKIM key (resend._domainkey), and on its bounce subdomain send.statebilltracker.org the SPF record and MX. A
   missing one sends the emails to spam or has them refused: fails. DMARC (_dmarc) is recommended (Gmail and Yahoo
   require it of bulk senders): a note while it's missing, not a failure.

Read through Cloudflare's DNS-over-HTTPS. Nothing here needs a key.

Usage: python3 tools/domains_check.py"""
import json, sys, urllib.parse, urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "statebilltracker.org", "Accept": "application/rdap+json, application/json"}
DOMAINS = {"statebilltracker.org": "https://rdap.publicinterestregistry.org/rdap/domain/",
           "statebilltracker.com": "https://rdap.verisign.com/com/v1/domain/",
           "albanybilltracker.org": "https://rdap.publicinterestregistry.org/rdap/domain/"}
WARN_DAYS = 60


def get(url, headers=UA):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30).read())


def records(name, kind):
    d = get("https://cloudflare-dns.com/dns-query?" + urllib.parse.urlencode({"name": name, "type": kind}),
            {"User-Agent": "statebilltracker.org", "Accept": "application/dns-json"})
    return [a.get("data", "").replace('" "', "").strip('"') for a in d.get("Answer") or []]


def main():
    fails, notes = [], []
    now = datetime.now(timezone.utc)
    for dom, base in DOMAINS.items():
        try:
            ev = [e["eventDate"] for e in get(base + dom).get("events", []) if e.get("eventAction") == "expiration"]
        except Exception as e:
            fails.append(f"{dom}: registration not read ({type(e).__name__}: {e})")
            continue
        if not ev:
            fails.append(f"{dom}: no expiration date in the registry's answer")
            continue
        when = datetime.fromisoformat(ev[0].replace("Z", "+00:00"))
        left = (when - now).days
        print(f"{dom}: registered until {when.date()} ({left} days)")
        if left < WARN_DAYS:
            fails.append(f"{dom}: expires {when.date()}, in {left} days: check Porkbun's auto-renew and card")
    want = [("resend._domainkey.statebilltracker.org", "TXT", lambda v: v.startswith("p="), "Resend's DKIM key"),
            ("send.statebilltracker.org", "TXT", lambda v: v.startswith("v=spf1") and "include:" in v, "SPF on the bounce subdomain"),
            ("send.statebilltracker.org", "MX", lambda v: bool(v), "MX on the bounce subdomain")]
    for name, kind, ok, what in want:
        try:
            got = records(name, kind)
        except Exception as e:
            fails.append(f"{what} ({name} {kind}) not read: {type(e).__name__}: {e}")
            continue
        good = [v for v in got if ok(v)]
        print(f"{what}: {'present' if good else 'MISSING'}")
        if not good:
            fails.append(f"{what} is missing ({name} {kind}): the bill emails may go to spam or be refused")
    try:
        dmarc = [v for v in records("_dmarc.statebilltracker.org", "TXT") if v.startswith("v=DMARC1")]
    except Exception:
        dmarc = None
    if dmarc is not None:
        print(f"DMARC: {dmarc[0] if dmarc else 'none'}")
        if not dmarc:
            notes.append('No DMARC record: add a TXT record _dmarc.statebilltracker.org = "v=DMARC1; p=none;" in Cloudflare\'s DNS')
    for n in notes:
        print("NOTE " + n)
    for f in fails:
        print("FAIL " + f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
