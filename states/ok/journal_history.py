#!/usr/bin/env python3
"""Each Oklahoma bill's floor history from the House and Senate Journals (2026-12-30; the texts: states/ok/house_journal.py
and senate_journal.py). The aim: an official copy of Oklahoma's history lines, in the words LegiScan's copy of the
Legislature's own history uses ("Second Reading referred to Education", "Engrossed to House", "Sent to Governor"), so
that the site can stop depending on LegiScan. Measured against LegiScan's lines first (`python3
states/ok/journal_history.py --compare 2025`): by kind of step, how many of LegiScan's the journals hold on the same day.

An event: {"bill": "SB1189", "ch": "S" (the house whose journal prints it), "date": "2026-02-03", "kind": "referred",
"action": the history line, ...}. Kinds: first (first reading: "authors", "title"), authors (an author change, the line
as printed), referred, reassigned, report, general_order, amended, advanced, passed, failed, engrossment, engrossed,
returned, enrollment, enrolled, governor_sent, governor, conference, amendments.
"""
import json, os, re, sys
from collections import Counter, defaultdict
from datetime import date, datetime

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from states.ok import senate_journal as SJ  # noqa: E402

PAGE = re.compile(r"^\s*(?:\d+\s+)?(?:Senate|House) Journal\s*$|^\s*(?:\d+\s+)?[\w-]+ (?:Legislative|Extraordinary Session) Day, "
                  r"\w+, \w+ \d+, \d{4}(?:\s+\d+)?\s*$|^\s*\d+\s*$", re.I)
B = r"(HB|SB|HJR|SJR)\s*(\d{1,4})"
# ("HBs 2947, 2951 and 4335", "SBs 392 and 546", "HB 1085", "SBs 65, ... 2154 and 2174 and SJR 39 and 47")
# (Resolutions too, so a list naming them goes on: "... 4431 and 4457 and HCR 1021 were reported correctly engrossed".)
KIND = r"(?:HJR|SJR|HCR|SCR|HB|SB|HR|SR)"
BILLS = r"((?:" + KIND + r"s?\s*\d{1,4}(?:(?:,\s*|,?\s+and\s+)\d{1,4}\b)*(?:,?\s+and\s+(?=" + KIND + r"s?\s*\d))?)+)"
S = r"\s+"
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}


def bills_in(s):
    """["HB2947", "HB2951", ...] from "HBs 2947, 2951 and 4335" (a list can change kind: "... and SJR 39 and 47")."""
    out, kind = [], None
    for m in re.finditer(r"(" + KIND + r")s?\b|\d{1,4}", s):
        if m.group(1):
            kind = m.group(1)
        elif kind:
            out.append(kind + m.group(0))
    return out


SPELLED = [(r"House\s+Bills?", "HBs"), (r"Senate\s+Bills?", "SBs"), (r"House\s+Joint\s+Resolutions?", "HJRs"),
           (r"Senate\s+Joint\s+Resolutions?", "SJRs")]
# (A section whose entries run over two lines: the next line joined to its entry, so each entry is one line.)
JOINED = ("CHANGE IN AUTHOR", "COMMITTEE REPORTS", "MEASURES REASSIGNED", "CHANGE IN COMMITTEE", "CHANGES IN COMMITTEE",
          "CHANGE IN COMMMITTEE", "POLICY COMMITTEE")


def clean(text):
    """The journal's lines without page headers; "Enrolled House Bills 1031 and 1032" as "Enrolled HBs 1031 and 1032";
    in a list section, an entry's second line joined to its first."""
    lines = [l for l in text.replace("\f", "\n").splitlines() if not PAGE.match(l)]
    out, sec = [], ""
    for l in lines:
        s = l.strip()
        if s and SJ.is_heading(s) and not re.match(B + r"\b", s):
            sec = s
        elif (sec.startswith(JOINED) and s and out and out[-1].strip() and not re.match(r"(?:CS for )?" + B + r"\b|(?:Co)?[Aa]uthored|Remove|DO\s|The following", s)
              and not SJ.is_heading(out[-1].strip()) and not re.match(r"(?:Ayes?|Nays?):", s)):
            out[-1] = out[-1].rstrip() + " " + s
            continue
        out.append(l)
    t = "\n".join(out)
    for rx, short in SPELLED:
        t = re.sub(r"\b" + rx + r"(?=\s+\d)", short, t)
    return t


def headings(t):
    """[(position, heading)] for the journal's section headings."""
    out, pos = [], 0
    for line in t.split("\n"):
        s = line.strip()
        if s and SJ.is_heading(s) and not re.match(B + r"\b", s):
            out.append((pos, s.rstrip(":")))
        pos += len(line) + 1
    return out


def section_at(heads, pos):
    last = ""
    for p, h in heads:
        if p > pos:
            break
        last = h
    return last


def us_date(s):
    m = re.match(r"(\w+)\s+(\d{1,2}),\s*(\d{4})", s)
    return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}" if m and m.group(1) in MONTHS else None


def other(ch):
    return "H" if ch == "S" else "S"


def events(text, ch, day):
    """The bills' steps one journal day prints. ch: "H" or "S"; day: "2026-03-05"."""
    t = clean(text)
    heads = headings(t)
    out = []
    oh = "House" if ch == "S" else "Senate"

    def add(bill, kind, action, pos, **kw):
        out.append(dict(bill=bill, ch=kw.pop("at", ch), date=kw.pop("on", day), kind=kind, action=action,
                        section=section_at(heads, pos), pos=pos, **kw))

    # First reading: "SB 1187 − By Jett." / "HB 1161 − By Adams of the House and Coleman of the Senate." then the title.
    # (A House bill's first reading in the Senate comes under the House's message transmitting it; a shell bill's title
    # can be a bracketed summary: "[ revenue and taxation - Oklahoma Advanced Manufacturing Incentive Act of 2025 ... ]".)
    for m in re.finditer(r"^\s*" + B + r"\s*[^\w\s]?\s*By\s+((?:(?!\n\s*\n).){1,300}?)\.[ \t]*\n\s*(?=An Act|A Joint|AN ACT|A JOINT|\[)", t, re.M | re.S):
        bill, who = m.group(1) + m.group(2), re.sub(r"\s+", " ", m.group(3))
        add(bill, "first", "First Reading", m.start(), authors=who)
        # (A bill's own house: "Authored by Senator Jett", LegiScan's line for its first author.)
        own = "S" if bill.startswith("S") else "H"
        if own == ch:
            first = re.split(r",|\s+and\s+|\s+et al\.?|\s+of the\s+", who)[0].strip()
            add(bill, "authors", f"Authored by {'Senator' if ch == 'S' else 'Representative'} {first}", m.start(), derived=True)
    # Second reading: "SB 1189 − Education then to Appropriations" (one a line).
    for m in re.finditer(r"^\s*" + B + r"\s*[−–—-]\s*(.+?)\s*$", t, re.M):
        sec = section_at(heads, m.start())
        if sec.startswith("SECOND READING"):
            comms = [c.strip() for c in re.split(r"\s+then to\s+", m.group(3))]
            add(m.group(1) + m.group(2), "referred", "Second Reading referred to " + " then to ".join(comms), m.start(), committees=comms)
        elif sec.startswith("CHANGE IN AUTHOR"):
            add(m.group(1) + m.group(2), "authors", m.group(3), m.start())
        elif sec.startswith("POLICY COMMITTEE"):
            r = re.match(r"Referred to (.+?)\.?$", m.group(3))
            if r:
                add(m.group(1) + m.group(2), "reassigned", f"Referred to {r.group(1)}", m.start(), committees=[r.group(1)])
        elif sec.startswith("MEASURES REASSIGNED"):
            # ("HB 1098 − Withdrawn from Rules, referred to Energy and Natural Resources Oversight and referred to
            # Agriculture.": a line for each committee it's sent to.)
            for c in re.findall(r"referred to (.+?)(?=,|\s+and\s+referred|\.?$)", m.group(3)):
                add(m.group(1) + m.group(2), "reassigned", f"Referred to {c}", m.start(), committees=[c])
        elif sec.startswith(("CHANGE IN COMMITTEE", "CHANGES IN COMMITTEE", "CHANGE IN COMMMITTEE")):
            w = re.match(r"Withdrawn from (.+?) and referred to (.+)$", m.group(3))
            if w:
                add(m.group(1) + m.group(2), "reassigned", f"Withdrawn from {w.group(1)}; referred to {w.group(2)}", m.start(),
                    committees=[w.group(2)])
    # An author line run on under the bill before it ("SB 660 - Remove as author ...\n Coauthored by Senator Bergstrom").
    last = None
    for m in re.finditer(r"^\s*(?:" + B + r"\s*[−–—-]\s*)?((?:Co)?[Aa]uthored by .+|Remove .+)$", t, re.M):
        if not section_at(heads, m.start()).startswith("CHANGE IN AUTHOR"):
            continue
        if m.group(1):
            last = m.group(1) + m.group(2)
        elif last:
            add(last, "authors", m.group(3).strip(), m.start())
    # The House's committee reports: "HB 1066 − Criminal Judiciary − reported to Judiciary and Public Safety Oversight" (a
    # policy committee's recommendation to its oversight committee; a subcommittee's to Appropriations and Budget), "SB 987
    # − Commerce and Economic Development Oversight, Coauthored by Representative(s) Blancett" (the committee's report),
    # under "DO PASS:", "DO PASS, As Amended:", ...
    if ch == "H":
        for m in re.finditer(r"^\s*(CS for )?" + B + r"\s*[−–—-]\s*(.+?)\s*$", t, re.M):
            if not section_at(heads, m.start()).startswith("COMMITTEE REPORTS"):
                continue
            bill, rest = m.group(2) + m.group(3), m.group(4)
            note = re.search(r",\s*((?:Co)?[Aa]uthored by .+|Remove .+)$", rest)
            if note:
                rest = rest[:note.start()]
                for part in re.split(r";\s*", note.group(1)):
                    add(bill, "authors", part.strip().rstrip("."), m.start())
            motion = list(re.finditer(r"^\s*(DO (?:NOT )?PASS[^:\n]*):\s*$", t[:m.start()], re.M))
            how = motion[-1].group(1).strip() if motion else "DO PASS"
            how = "Do Pass" + how[7:].lower() if how.upper().startswith("DO PASS") else how.capitalize()
            parts = [x.strip() for x in re.split(r"\s+[−–—-]\s+reported to\s+", rest)]
            if len(parts) == 2:
                line = (f"Recommendation to the full committee; {how} {parts[0]}" if "Subcommittee" in parts[0]
                        else f"Policy recommendation to the {parts[1]} committee; {how} {parts[0]}")
                add(bill, "recommendation", line, m.start(), committee=parts[0], to=parts[1], motion=how)
            else:
                add(bill, "report", f"CR; {how} {parts[0]} Committee", m.start(), committee=parts[0], motion=how)
        # Author changes printed on their own line under a bill ("HB 2937 by Olsen ... was read and considered." then
        # "Coauthored by Representative(s) Adams"), or after one in a list ("HB 1462, Coauthored by Representative(s)
        # Williams").
        for m in re.finditer(r"^\s*(?:(?:CS for )?" + B + r"\b[^\n−–—]*?,\s*)?((?:Co)?[Aa]uthored by [^\n]+|Remove (?:Representative|Senator|as )[^\n]+?)\s*$", t, re.M):
            sec = section_at(heads, m.start())
            if sec.startswith(("CHANGE IN AUTHOR", "COMMITTEE REPORTS")):
                continue
            bill = m.group(1) + m.group(2) if m.group(1) else None
            if not bill:
                prev = list(re.finditer(B, t[max(0, m.start() - 700):m.start()]))
                bill = prev[-1].group(1) + prev[-1].group(2) if prev else None
            if bill:
                for part in re.split(r";\s*", m.group(3)):
                    add(bill, "authors", part.strip().rstrip("."), m.start())
    # General Order: "SB 540 by Stanley et al. of the Senate and Harris of the House was called up for consideration."
    # (the House: "HB 2937 by Olsen of the House and Hamilton of the Senate was read and considered.")
    for m in re.finditer(B + r"\s+by\s+[^\n]{0,200}?(?:\n[^\n]{0,200}?)?\s+was\s+(?:called\s+up\s+for\s+consideration|read\s+and\s+considered)", t):
        add(m.group(1) + m.group(2), "general_order", "General Order", m.start())
    # Floor amendments adopted.
    for m in re.finditer(r"moved\s+to\s+amend\s+" + B + r"\b((?:(?!moved).){0,3000}?)which\s+(?:amendment|motion)\s+was\s+declared\s+adopted", t, re.S):
        sub = re.search(r"floor\s+substitute", m.group(3))
        add(m.group(1) + m.group(2), "amended", "Amended by floor substitute" if sub else "Amended", m.start())
    for m in re.finditer(r"moved\s+that\s+" + B + r"\s+be\s+advanced(?:\s+from\s+General\s+Order)?,\s+which\s+motion\s+was\s+declared\s+adopted", t):
        add(m.group(1) + m.group(2), "advanced", "Advanced to Third Reading", m.start())
    # Referred for engrossment / enrollment.
    for m in re.finditer(B + r"\s+(?:was|were)\s+(?:each\s+)?referred\s+for\s+(engrossment|enrollment)", t):
        add(m.group(1) + m.group(2), m.group(3), "Referred for " + m.group(3), m.start())
    # The other house's messages, a paragraph each, and the referral printed after one ("Advising fourth reading of and
    # returning Enrolled SBs 397 and 398." then "The above-numbered enrolled measures were referred to the Governor.").
    paras = [(m.start(), re.sub(r"\s+", " ", m.group(0)).strip()) for m in re.finditer(r"(?:[^\n]+\n?)+", t)]
    # (Not "Representative ...": a list item's author note can go on after a page break, "...Mann and" / "Representative
    # Hefner".)
    STOP = ("Advising", "Announcing", "The above", "Senate amendments", "House amendments", "Returning", "Upon", "Pursuant",
            "Speaker", "The following")
    THEN = re.compile(r"The above(?:-numbered)? (?:enrolled )?(?:measures?|bills?|resolutions?) (?:was|were),? (?:(?:after fourth reading, )?"
                      r"(properly signed) and ordered returned to the Honorable (House|Senate)|referred (?:for (enrollment)|to the (Governor))|"
                      r"ordered transmitted to the Honorable (Governor))")
    for i, (pos, para) in enumerate(paras):
        if not para.startswith(("Advising", "Announcing")):
            continue
        # (The message runs on through its list, across a page, to the sentence saying what was done with the bills.)
        k, msg = i + 1, [para]
        while k < len(paras) and not paras[k][1].startswith(STOP) \
                and not (SJ.is_heading(paras[k][1]) and not re.match(KIND + r"s?\s*\d", paras[k][1])) \
                and not re.search(r"\bmoved\b|\bwas the order\b|\bpresiding\b", paras[k][1]):
            msg.append(paras[k][1])
            k += 1
        msg = " ".join(msg)
        nxt = paras[k][1] if k < len(paras) and paras[k][1].startswith(("The above", "Senate amendments", "House amendments")) else ""
        nxt2 = paras[k + 1][1] if nxt and k + 1 < len(paras) and paras[k + 1][1].startswith("The above") else ""
        listed = bills_in(" ".join(x.group(1) for x in re.finditer(BILLS, msg)))
        # ("Announcing the passage of and returning engrossed measures, as amended: HBs 1022, 1084, 1166, Coauthored by
        # Senators Murdock, Bullard and Sacchieri, 1257, ...": each number, and the author change printed after it.)
        # (A list can go on to another kind: "HBs 1017, Coauthored by ... and 1052, and HCR 1009, Coauthored by ...".)
        lm = re.search(r"\b" + KIND + r"s?\s+\d.*$", msg)
        if msg.startswith("Announcing") and lm:
            listed, kind = [], None
            for x in re.finditer(r"\b(" + KIND + r")s?\b|\b(\d{1,4})\b((?:(?!\b\d{1,4}\b|\b" + KIND + r"s?\b).)*)", lm.group(0)):
                if x.group(1):
                    kind = x.group(1)
                    continue
                if kind not in ("HB", "SB", "HJR", "SJR"):
                    continue
                listed.append(kind + x.group(2))
                note = re.sub(r"^[,\s]+|[,.\s]+(?:and)?\s*$", "", x.group(3))
                if re.match(r"(?:Co)?[Aa]uthored|Remove", note):
                    for part in re.split(r";\s*", note):
                        add(listed[-1], "authors", part, pos)
        if re.search(r"as amended", msg[:200]) and re.search(r"amendments were read", nxt):
            for b in listed:
                add(b, "amendments", "SA's received" if ch == "H" else "HAs read", pos)
        elif re.match(r"Advising (?:the )?passage of(?:, as amended,)? and returning", msg):
            for b in listed:
                add(b, "passed_other", f"Passed by the {oh}", pos, at=other(ch))
        for then in (THEN.search(nxt), THEN.search(nxt2), THEN.search(msg)):
            if not then:
                continue
            for b in listed:
                if then.group(1):
                    add(b, "returned", f"Signed, returned to {then.group(2)}" if ch == "H" else f"Enrolled measure signed, returned to {then.group(2)}", pos)
                elif then.group(3):
                    add(b, "enrollment", "Referred for enrollment", pos)
                else:
                    add(b, "governor_sent", "Sent to Governor", pos)
            break
    # An enrolled bill signed by this house's presiding officer, or an engrossed one with this house's amendments, back to
    # its own house: "Enrolled HB 1234 was properly signed and ordered returned to the Honorable House."; "... were,
    # after fourth reading, properly signed and ordered returned ..."; "HB 2786 together with the joint committee report
    # thereon, was ordered returned to the Honorable House."
    for m in re.finditer(r"(Enrolled\s+|Engrossed\s+)?" + BILLS + r"(?:\s+(?:was|were)(?:\s+each)?)?,?((?:(?!\.\s)[^.]){0,140}?)(?:properly\s+signed\s+and\s+)?"
                         r"ordered\s+returned\s+to\s+the\s+Honorable\s+(House|Senate)", t):
        if re.search(r"correctly\s+engrossed|correctly\s+enrolled", m.group(3)):
            continue  # (below)
        what = "Enrolled" if (m.group(1) or "").startswith("Enrolled") or "fourth reading" in m.group(3) else "Engrossed"
        for b in bills_in(m.group(2)):
            add(b, "returned", f"{what} measure signed, returned to {m.group(4)}", m.start())
    # Engrossed or enrolled, to the other house: "SB 540 was correctly engrossed, properly signed and ordered transmitted to
    # the Honorable House"; "HBs 1085 and 1484 were each correctly engrossed and, together with engrossed SAs, properly
    # signed and ordered returned to the Honorable House"; the House: "HBs 2947, ... were reported correctly engrossed,
    # properly signed, in open session, and ordered transmitted to the Honorable Senate."
    for m in re.finditer(BILLS + r"\s+(?:was|were)\s+(?:each\s+)?(?:reported\s+)?correctly\s+(engrossed|enrolled)((?:(?!\.\s).){0,250}?)ordered\s+"
                         r"(transmitted|returned|sent)\s+to\s+the\s+(?:Honorable\s+)?(House|Senate|Governor)", t, re.S):
        what, how, to = m.group(2), m.group(4), m.group(5)
        # (An engrossed bill with this house's amendments goes back to its own house: LegiScan's "Engrossed to House",
        # "Engrossed, signed, to Senate", the same as a bill passed as it came.)
        for b in bills_in(m.group(1)):
            if to == "Governor":
                add(b, "governor_sent", "Sent to Governor", m.start())
            elif what == "engrossed":
                add(b, "engrossed", "Engrossed, signed, to Senate" if ch == "H" else "Engrossed to House", m.start())
            else:
                add(b, "enrolled", "Enrolled, signed, to Senate" if ch == "H" else "Enrolled, to House", m.start())
    # ("The Presiding Officer signed, in open session, Engrossed SB 208 and ordered same returned to the Honorable Senate.")
    for m in re.finditer(r"Presiding\s+Officer\s+signed,\s+in\s+open\s+session,\s+(?:Engrossed|Enrolled)\s+" + BILLS + r"\s+and\s+ordered\s+(?:same\s+)?returned\s+to\s+the\s+Honorable\s+(House|Senate)", t):
        for b in bills_in(m.group(1)):
            add(b, "returned", f"Signed, returned to {m.group(2)}", m.start())
    # The Governor: "Advising his approval March 20, 2026, of Enrolled SBs 392 and 546." ("his veto", "her approval")
    # (Dated the day the Governor acted, as LegiScan's lines are; a message printed days later. After the session the
    # Governor's actions are in no journal: the Secretary of State's file has them, states/ok/sos.py.)
    def gov(b, what, when, pos):
        mmddyyyy = f" {when[5:7]}/{when[8:]}/{when[:4]}" if when else ""
        line = {"approval": "Approved by Governor", "veto": "Vetoed", "nosign": "Becomes law without Governor's signature"}[what]
        add(b, "governor", line + mmddyyyy, pos, governor=what, signed=when)
    for m in re.finditer(r"Advising\s+(?:his|her)\s+(approval|veto)\s*,?\s*(?:on\s+)?(\w+\s+\d{1,2},\s*\d{4})\s*,?\s+of\s+(?:Enrolled|enrolled|ENROLLED)\s+" + BILLS, t):
        for b in bills_in(m.group(3)):
            gov(b, m.group(1), us_date(m.group(2)), m.start())
    # (The House: "Advising of his approval of HBs 1103, 1270 and 1958 on April 23, 2025."; "In accordance with Article VI,
    # Section 11, of the Oklahoma Constitution, Enrolled HBs 1031 and 1032 have become law without the Governor's
    # signature on April 29, 2025.")
    for m in re.finditer(r"Advising\s+of\s+(?:his|her)\s+(approval|veto)\s+of\s+(?:Enrolled\s+|enrolled\s+)?" + BILLS + r"\s+on\s+(\w+\s+\d{1,2},\s*\d{4})", t):
        for b in bills_in(m.group(2)):
            gov(b, m.group(1), us_date(m.group(3)), m.start())
    for m in re.finditer(r"In\s+accordance\s+with\s+Article\s+VI,\s+Section\s+11,\s+of\s+the\s+Oklahoma\s+Constitution,\s+(?:Enrolled\s+)?" + BILLS +
                         r"\s+(?:has|have)\s+become\s+law\s+without\s+the\s+Governor.s\s+signature(?:\s+and\s+(?:has|have)\s+been\s+filed[^.]*?)?\s+on\s+(\w+\s+\d{1,2},\s*\d{4})", t):
        for b in bills_in(m.group(1)):
            gov(b, "nosign", us_date(m.group(2)), m.start())
    for m in re.finditer(r"Advising\s+that\s+on\s+(\w+\s+\d{1,2},\s*\d{4}),\s+in\s+accordance\s+with\s+Article\s+VI.{0,60}?Constitution,\s+"
                         r"(?:Enrolled\s+)?" + BILLS + r"\s+(?:has|have)?\s*(?:become|became)\s+law\s+without", t, re.S):
        for b in bills_in(m.group(2)):
            gov(b, "nosign", us_date(m.group(1)), m.start())
    # Floor votes: the Senate's from senate_journal.parse(); the House's here.
    if ch == "S":
        for v in SJ.parse(text)["floor"]:
            q = v.get("question") or ""
            if "notwithstanding" in q.lower():
                continue  # (read below, with the House's)
            res = v.get("result") or ""
            c = v.get("counts") or {}
            kind = "passed" if res in ("passed", "was adopted", "were adopted", "carried") else "failed"
            add(v["bill"], kind, f"Measure {res}: Ayes: {c.get('aye')} Nays: {c.get('nay')}", 0, question=q, counts=c)
        for r in SJ.parse(text)["comm"]:
            add(r["bill"], "report", f"Reported {r.get('motion')} {r.get('committee')} committee; CR filed", 0,
                committee=r.get("committee"), motion=r.get("motion"))
    else:
        for m in re.finditer(B + r"(?:,\s+as\s+amended[^,]{0,60},)?\s+was\s+read\s+at\s+length\s+for\s+the\s+(third|fourth)\s+time.{0,120}?"
                             r"(?:roll\s+call\s+was\s+as\s+follows|roll\s+was\s+called\s+on\s+the\s+measure(?:\s+and\s+emergency)?\s+as\s+follows):(.{0,4000}?)"
                             r"The\s+(measure(?:\s+and\s+emergency)?)\s+(passed|failed)", t, re.S):
            ay = re.search(r"Aye:.*?--\s*(\d+)\.", m.group(4), re.S)
            na = re.search(r"Nay:.*?--\s*(\d+)\.", m.group(4), re.S)
            what = "Measure and Emergency" if "emergency" in m.group(5) else "Measure"
            add(m.group(1) + m.group(2), "passed" if m.group(6) == "passed" else "failed",
                f"{m.group(3).capitalize()} Reading, {what} {m.group(6)}: Ayes: {ay.group(1) if ay else '?'} Nays: {na.group(1) if na else 0}",
                m.start(), reading=m.group(3))
    # Veto overrides: "Senator Weaver moved that HB 1137 become law notwithstanding the veto of the Governor, which motion
    # was declared adopted upon roll call as follows:"; the House: "Representative Kannady moved that HB 2769 become law
    # notwithstanding the veto of the Governor. The roll was ordered called and resulted as follows:". Without a result
    # printed, two-thirds of the members (68 of 101, 32 of 48) decide it.
    for m in re.finditer(r"moved\s+that\s+(?:Enrolled\s+)?" + B + r"\s+become\s+law\s+notwithstanding\s+the\s+(?:veto|objections?)\s+of\s+the\s+Governor"
                         r"(?:,\s+which\s+motion\s+was\s+(?:declared\s+)?(adopted|lost|failed))?.{0,120}?as\s+follows:(.{0,3500}?)(?:\n\s*\n(?=\s*(?:In accordance|The |Representative|Senator|[A-Z]{5,}))|\Z)", t, re.S):
        ay = re.search(r"Aye:.*?--\s*(\d+)\.", m.group(4), re.S)
        na = re.search(r"Nay:.*?--\s*(\d+)\.", m.group(4), re.S)
        if not ay:
            continue
        ayes, nays = int(ay.group(1)), int(na.group(1)) if na else 0
        res = m.group(3) or re.search(r"(?:motion|measure)\s+(?:was\s+)?(?:declared\s+)?(adopted|failed|lost)", t[m.end():m.end() + 300])
        res = res if isinstance(res, str) or res is None else res.group(1)
        won = res == "adopted" if res else ayes >= (68 if ch == "H" else 32)
        add(m.group(1) + m.group(2), "override", f"Veto {'overridden' if won else 'sustained'}: Ayes: {ayes} Nays: {nays}", m.start())
    # Conference and the other house's amendments.
    for m in re.finditer(r"moved\s+adoption\s+of\s+the\s+(Joint|Conference)\s+Committee\s+Report\s+on\s+" + B + r",?\s+which\s+motion\s+was\s+declared\s+adopted", t):
        add(m.group(2) + m.group(3), "conference", f"{'JCR' if m.group(1) == 'Joint' else 'CCR'} adopted", m.start())
    for m in re.finditer(r"[Tt]he\s+(JCR|CCR)\s+on\s+" + B + r"\s+was\s+adopted", t):
        add(m.group(2) + m.group(3), "conference", f"{m.group(1)} adopted", m.start())
    for m in re.finditer(r"[Cc]onference\s+committee\s+reports\s+were\s+(?:read|submitted)\s+on\s+the\s+following\s+(?:bills?|measures?):((?:\s*" + B + r"[^\n]*)+)", t):
        for b in re.findall(B, m.group(1)):
            add(b[0] + b[1], "conference", "CCR submitted", m.start())
    return out


# ---------------------------------------------------------------- LegiScan's lines, by kind

KINDS = [
    ("first", r"^First Reading$"),
    ("authors", r"^(?:Co)?[Aa]uthored by |^Remove "),
    ("referred", r"^Second Reading referred to "),
    ("reassigned", r"^Withdrawn from .*(?:referred|;)|^Referred to "),
    ("report", r"^(?:Reported Do|CR; Do|JCR; Do|Reported Do Not|CR; Do Not)"),
    ("recommendation", r"^(?:Policy recommendation|Recommendation to the full committee)"),
    ("amendments", r"^(?:SA's|SAs|HA's|HAs) (?:received|read)$"),
    ("general_order", r"^General Order\b"),
    ("amended", r"^Amended\b"),
    ("advanced", r"^Advanced to Third Reading"),
    ("passed", r"(?:Measure(?: and Emergency)? passed|Measure passed)"),
    ("failed", r"Measure failed"),
    ("engrossment", r"^Referred for engrossment"),
    ("enrollment", r"^Referred for enrollment"),
    ("engrossed", r"^Engrossed(?:, signed,)? to |^To (?:Senate|House)$"),
    ("returned", r"^(?:Engrossed measure )?[Ss]igned, returned to|^Enrolled measure signed, returned"),
    ("enrolled", r"^Enrolled(?:, signed,)? to "),
    ("governor_sent", r"^Sent to Governor"),
    ("governor", r"^(?:Approved by Governor|Vetoed|Becomes law without)"),
    ("override", r"^Veto (?:overridden|sustained)"),
    ("conference", r"^(?:\d+ )?(?:CCR|JCR) (?:adopted|submitted)"),
]


def kind_of(action):
    for k, rx in KINDS:
        if re.search(rx, action):
            return k
    return None


def legiscan_lines(session):
    """{bill: [(date, chamber, kind, action)]} from LegiScan's copy of the Legislature (session: its odd year)."""
    import glob
    from states.ok import convert as C
    folder = C.Oklahoma().session_folders().get(session)
    out = {}
    for f in glob.glob(os.path.join(folder, "bill", "*.json")):
        b = json.load(open(f))["bill"]
        if not re.match(r"(HB|SB|HJR|SJR)\d", b["bill_number"]):
            continue
        out[b["bill_number"]] = [(h["date"], h["chamber"], kind_of(h["action"]), h["action"]) for h in b["history"]]
    return out


def journal_events(session):
    from states.ok import house_journal as HJ
    out = defaultdict(list)
    for y in (session, session + 1):
        for day, d in SJ.load_texts(y).items():
            for e in events(d["text"], "S", f"{day[:4]}-{day[4:6]}-{day[6:]}"):
                out[e["bill"]].append(e)
        for n, d in HJ.load_texts(y).items():
            if d.get("date"):
                for e in events(d["text"], "H", d["date"]):
                    out[e["bill"]].append(e)
    return out


def next_committees(ev):
    """The Senate's referral to a bill's next committee, the day the one before it reports ("Second Reading referred to
    Education Committee then to Appropriations Committee", then "Reported Do Pass Education committee; CR filed":
    LegiScan's "Referred to Appropriations"), added to a bill's events."""
    key = lambda c: re.sub(r"\s+(?:Committee|committee)$", "", (c or "").strip()).lower()
    split = lambda cs: [key(c) for c in re.split(r"\s+then to\s+|\s+and\s+(?=Appropriations)", " then to ".join(cs))]
    queue, out, reported = [], [], set()
    for e in sorted(ev, key=lambda e: e["date"]):
        if e["ch"] != "S":
            continue
        new = split(e.get("committees") or [])
        if e["kind"] == "reassigned" and not e.get("derived") and new and set(new) <= reported:
            # ("SB 1192 – Withdrawn from Public Safety and Appropriations and referred to Public Safety", after Public
            # Safety reported: the bill skips Appropriations for the floor, LegiScan's "Withdrawn from Appropriations
            # committee" and "Placed on General Order".)
            w = re.match(r"Withdrawn from (.+?);", e["action"])
            rest = [c for c in split([w.group(1)]) if c not in reported] if w else []
            e["kind"], e["action"] = "withdrawn", f"Withdrawn from {' and '.join(c.title() for c in rest) or 'the committee'} committee"
            out.append(dict(e, kind="placed", action="Placed on General Order", derived=True))
            queue = []
            continue
        if e["kind"] in ("referred", "reassigned") and e.get("committees"):
            queue = new
        elif e["kind"] == "report":
            reported.add(key(e.get("committee")))
        if e["kind"] == "report" and queue and key(e.get("committee")) == queue[0]:
            queue = queue[1:]
            if queue:
                out.append(dict(e, kind="reassigned", action=f"Referred to {queue[0].title()}", derived=True))
    return ev + out


def enrollments(ev, bill):
    """"Referred for enrollment" the day a bill's own house passes it again after the other house did (the other house's
    amendments or the conference report adopted, the fourth reading): the Senate prints it, the House doesn't."""
    own, other_passed, out = bill[0], False, []
    have = {(e["date"], e["ch"]) for e in ev if e["kind"] == "enrollment"}
    for e in sorted(ev, key=lambda e: e["date"]):
        if e["kind"] == "passed" and e["ch"] != own:
            other_passed = True
        elif e["kind"] == "passed" and e["ch"] == own and other_passed and (e["date"], e["ch"]) not in have:
            out.append(dict(e, kind="enrollment", action="Referred for enrollment", derived=True))
            have.add((e["date"], e["ch"]))
    return ev + out


def derived(js):
    return {b: enrollments(next_committees(ev), b) for b, ev in js.items()}


def compare(session, show=0):
    ls, js = legiscan_lines(session), derived(journal_events(session))
    days = {y: set() for y in "HS"}
    for b, ev in js.items():
        for e in ev:
            days[e["ch"]].add(e["date"])
    have, total, miss_ex = Counter(), Counter(), defaultdict(list)
    for b, lines in ls.items():
        ev = js.get(b, [])
        for d, ch, k, a in lines:
            if not k or d not in days.get(ch, ()):  # (only days whose journal is kept)
                continue
            total[(ch, k)] += 1
            if any(e["kind"] == k and e["ch"] == ch and abs((date.fromisoformat(e["date"]) - date.fromisoformat(d)).days) <= 1 for e in ev):
                have[(ch, k)] += 1
            else:
                miss_ex[(ch, k)].append((b, d, a))
    extra = Counter()
    for b, ev in js.items():
        for e in ev:
            if not any(k == e["kind"] and ch == e["ch"] and abs((date.fromisoformat(e["date"]) - date.fromisoformat(d)).days) <= 1
                       for d, ch, k, a in ls.get(b, [])):
                extra[(e["ch"], e["kind"])] += 1
    print(f"{session}: journal days kept: House {len(days['H'])}, Senate {len(days['S'])}")
    for key in sorted(total, key=lambda k: -total[k]):
        print(f"  {key[0]} {key[1]:14} LegiScan {total[key]:5}  in the journals {have[key]:5} ({100 * have[key] // max(1, total[key])}%)  "
              f"journal-only {extra[key]:4}" + ("  e.g. " + "; ".join(f"{b} {d} {a[:50]}" for b, d, a in miss_ex[key][:show]) if show else ""))


if __name__ == "__main__":
    if "--compare" in sys.argv:
        compare(int(sys.argv[sys.argv.index("--compare") + 1]), 3 if "--show" in sys.argv else 0)
