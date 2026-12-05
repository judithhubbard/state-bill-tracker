#!/usr/bin/env python3
"""The Arizona Legislature's web service, www.azleg.gov/xml/legservice.asmx (SOAP; states/az/NOTES.md, "The
Legislature's web service"). robots.txt disallows /xml/ for every program: the webmaster gave the site credentials on
2026-12-05, and that is the permission; their terms are one request every 10 seconds.

Credentials: AZLEG_USER and AZLEG_PASSWORD in the environment (GitHub secrets, passed by the az job), else
~/.azleg_service (line 1 the user, line 2 the password). They go only into the SOAP header; nothing here prints them,
and any text from an answer that is printed has them blanked first.

call(op, **params) -> the answer's result element (an xml.etree Element, e.g. <AGENDAS>), or raises Stop:
- a refusal (HTTP 401, 403, 429) or a SOAP fault stops every later call in the same run (`stopped`),
- any other failure (a timeout, a 5xx) raises Stop too, for that call only (the caller keeps its last copy).
Usage (a check by hand, one request): python3 states/az/legservice.py Sessions
"""
import gzip, os, sys, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

URL = "https://www.azleg.gov/xml/legservice.asmx"
NS = "http://azleg.gov/webservices/"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
PACE = 10  # seconds between requests (the webmaster's terms)
_last = [0.0]
stopped = [""]  # why the service was given up for this run ("" while it answers)


class Stop(Exception):
    pass


def credentials():
    user, pw = os.environ.get("AZLEG_USER") or "", os.environ.get("AZLEG_PASSWORD") or ""
    if not (user and pw):
        try:
            lines = open(os.path.expanduser("~/.azleg_service"), encoding="utf-8").read().splitlines()
            user, pw = (lines + ["", ""])[:2]
        except OSError:
            pass
    return user.strip(), pw.strip()


def available():
    return all(credentials())


def redact(text):
    for s in credentials():
        if s:
            text = text.replace(s, "[...]").replace(escape(s), "[...]")
    return text


def envelope(op, params):
    user, pw = credentials()
    body = "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in params.items())
    return ('<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
            f'<soap:Header><SOAPLegServiceHeader xmlns="{NS}"><UserName>{escape(user)}</UserName>'
            f'<Password>{escape(pw)}</Password></SOAPLegServiceHeader></soap:Header>'
            f'<soap:Body><{op} xmlns="{NS}">{body}</{op}></soap:Body></soap:Envelope>').encode("utf-8")


def call(op, timeout=300, **params):
    """One request, PACE seconds after the last; the element inside <OpResult> (None when the result is empty)."""
    if stopped[0]:
        raise Stop(stopped[0])
    if not available():
        raise Stop("no credentials (AZLEG_USER/AZLEG_PASSWORD or ~/.azleg_service)")
    wait = _last[0] + PACE - time.time()
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(URL, data=envelope(op, params), headers={
        "Content-Type": "text/xml; charset=utf-8", "SOAPAction": f'"{NS}{op}"', "User-Agent": AGENT,
        "Accept-Encoding": "gzip"})
    try:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data, enc = r.read(), r.headers.get("Content-Encoding")
        finally:
            _last[0] = time.time()
    except urllib.error.HTTPError as e:
        why = f"{op}: HTTP {e.code}"
        if e.code in (401, 403, 429):
            stopped[0] = why + " (refused: the service is left alone for the rest of this run)"
            raise Stop(stopped[0])
        if e.code == 500:  # a SOAP fault comes back as a 500 with <soap:Fault>
            try:
                body = e.read()
                body = gzip.decompress(body) if e.headers.get("Content-Encoding") == "gzip" else body
                fault = ET.fromstring(body).find(".//faultstring")
            except Exception:
                fault = None
            if fault is not None:
                stopped[0] = f"{op}: SOAP fault: {redact((fault.text or '').strip())[:200]}"
                raise Stop(stopped[0])
        raise Stop(why)
    except Exception as e:
        raise Stop(f"{op}: {type(e).__name__}: {redact(str(e))[:200]}")
    if enc == "gzip":
        data = gzip.decompress(data)
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        raise Stop(f"{op}: unreadable answer ({e})")
    if root.find(".//{http://schemas.xmlsoap.org/soap/envelope/}Fault") is not None:
        fault = root.find(".//faultstring")
        stopped[0] = f"{op}: SOAP fault: {redact((fault.text if fault is not None else '') or '')[:200]}"
        raise Stop(stopped[0])
    result = root.find(f".//{{{NS}}}{op}Result")
    if result is None:
        raise Stop(f"{op}: no {op}Result in the answer")
    return next(iter(result), None)


def session_id(year):
    """A regular session's id (apps.azleg.gov's and the service's): 127 = 2023, 130 = 2026, 131 = 2027."""
    return year - 1896


if __name__ == "__main__":
    el = call(sys.argv[1] if len(sys.argv) > 1 else "Sessions", **dict(a.split("=", 1) for a in sys.argv[2:]))
    print(redact(ET.tostring(el, encoding="unicode")[:2000]) if el is not None else "(empty)")
