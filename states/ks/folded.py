"""Bills whose contents became law inside a larger Kansas bill, as the Legislative Research Department's supplemental note
on that law says (2026-12-03, notes/todo.md item 16).

Kansas committees often put a whole bill's text into another that is already moving: "The Senate Committee on Federal
and State Affairs inserted the contents of SB 234 into HB 2313 while retaining the contents of HB 2313", "recommended a
substitute bill incorporating the provisions of SB 285", "amended the bill to add the provisions of SB 106, concerning
non-driver ID cards for homeless veterans, and SB 200, concerning Purple Heart recognition", "(amended provisions of SB
177)". The note on a law's last version before it was enrolled says so in its Background (data/ks/<year>/notes/<bill>.json).

Only where that note describes the bill as it passed: the note is the one on the version just before "Enrolled"
(bill_status.json's associated supp_note), and no conference committee report was adopted on the bill (a conference
often rewrites a bill). A sentence about what a bill "would have"
done, testimony, a companion or similar bill, or contents removed isn't read.

A law that did go to conference (2026-12-10): the Research Department's conference committee report brief, whose
"Conference Committee Action" section says which bills went in ("agreed to add the contents of HB 2018, as amended by the
House Committee on Elections ... and to add the contents of SB 231"; "remove the contents of HB 2042 and add the contents
of SB 407"). fetch.py's briefs() keeps that section of the last report's brief (data/ks/<year>/briefs/<bill>.json); only
the last report, adopted by both houses, counts. added() reads it. 2023-24's records name no briefs.

part_of_cited(folder) (the profile's hook, read by states/part_of.py's fixed_for()): {the bill named: [the law's number,
the note's words, "cited"]}.
"""
import json, os, re

from states.part_of import words

# A sentence saying the committee put another bill's contents in this one.
VERB = re.compile(r"\b(?:insert\w*|incorporat\w*|add\w*|plac\w*|contain\w*|includ\w*|replac\w*)\b[^.]{0,120}?\b(?:the )?"
                  r"(?:amended |original |above-described |further amended )?(?:provisions|contents)(?: of| originally contained in| contained in)\b", re.I)
NUM = re.compile(r"\b(?:(?:House|Senate) Sub(?:stitute)? for )?([HS]B) ?(\d{3,4})\b")
NOT = re.compile(r"would have|consider|not retained|not contained|similar|companion|were removed|was removed|deleted|testimony|"
                 r"subsequently|conference", re.I)


def _load(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


# What a brief says the conference put in: "add the contents of", "insert: ● The provisions of", "to include the
# provisions of", "replace its provisions ... with the provisions of", "add the following to the bill:".
PUT = re.compile(r"\b(?:add|insert|includ|incorporat|replac)(?:s|e|ed|es|ing)?\b(?:(?!\bremov)[^.;●:]){0,160}?(?:"
                 r"\b(?:contents|provisions|language) (?:of|contained in)\b|\bthe following[^.;●:]{0,20}:|\binsert:)"
                 r"|\b(?:insert|add|inserting):", re.I)
PART = re.compile(r"\b(?:portions?|parts?|some|certain|several) (?:of )?(?:the )?(?:contents|provisions|language)|\bexcept\b|with the exception", re.I)
# An item of a list that starts with a bill ("● HB 2119, as amended by ...", "● The provisions of SB 269", "● Sub. for SB 33").
ITEM = re.compile(r"\s*(?:and )?(?:the (?:contents|provisions) of )?(?:(?:House |Senate )?Sub(?:stitute)? for )*[HS]B \d", re.I)
# The conference's own changes to a bill it put in, or what it took out: bills named after these aren't what went in.
CUT = re.compile(r"with (?:the )?following|as further amended to|\bremov|○", re.I)


def law_report(b):
    """The conference report a law was enacted with: the last one, when both houses adopted it; else None."""
    codes = [h.get("action_code") or "" for h in b.get("HISTORY") or []]
    reports = sorted(b.get("conference_committee_reports") or [], key=lambda r: r.get("released") or "")
    if not reports or not any(re.match(r"gov_mg_15[01]|gov_mg_378|gov_avm_88[57]", c) for c in codes):
        return None
    adopted = {h.get("chamber") for h in b.get("HISTORY") or [] if h.get("action_code") == "ccac_om_832"
               and (h.get("occurred_datetime") or "")[:10] >= (reports[-1].get("released") or "")[:10]}
    return reports[-1] if len(adopted) == 2 else None


def action(text):
    """A brief's "Conference Committee Action" section, page numbers and footnotes dropped, or ""."""
    m = re.search(r"Conference Committee Action[ \t]*\n(.*?)(?:\n[ \t\f]*Background[^\n]{0,40}\n|\Z)", text, re.S | re.I)
    if not m or len(m.group(1)) > 20000:
        return ""
    t = re.sub(r"_{10,}.*?klrd\.gov/?", " ", m.group(1), flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"\n[ \t\f]*\d+ - \d+[ \t]*(?=\n|\Z)", "\n", t)).strip()


def added(text, n):
    """[the bills a brief's section says the conference put in the law n]."""
    out = []
    # (Its notes say where the contents it took out went; no sentence ends inside "Sub. for HB 2798".)
    text = re.sub(r"\bSub\. for", "Sub for", re.sub(r"\[Note:.*?\]", " ", text))
    for sent in re.split(r"(?<=\.)\s+(?=[A-Z])", text):
        m = PUT.search(sent)
        if not m or PART.search(sent):
            continue
        first, *items = sent[m.start():].split("●")
        pieces = [first] + [p for p in items if ITEM.match(p) or PUT.search(p)]
        for p in pieces:
            for k, x in NUM.findall(CUT.split(p)[0]):
                if f"{k}{x}" != n and f"{k}{x}" not in out:
                    out.append(f"{k}{x}")
    return out


def still_about(c, law):
    """Whether a bill put in a law is still the bill it was then: a later substitute or conference report can replace all
    of it (HB 2412 of 2026, about endangering a child, went into HB 2479 and became a bill about teaching on communism;
    SB 231 of 2025 into HB 2016, then a bill about city elections' dates). Its title now must share two in five of its
    distinctive words with the law's title (the real ones share nearly all, the replaced ones under 0.3)."""
    if not c:
        return False
    short = re.sub(r"^.{0,60}? by (?:House |Senate )?Committee on .{0,80}? ?- ?", "", c.get("SHORTTITLE") or "")
    mine = words(short)
    return bool(mine) and len(mine & words(law.get("LONGTITLE"))) >= 0.4 * len(mine)


def part_of_cited(folder):
    """{a bill named: [the law's number, where it's said, "cited"]} for a biennium's folder."""
    found, bills = {}, {}
    for b in (_load(os.path.join(folder, "bill_status.json")) or {}).get("bills") or []:
        bills[b.get("BILLNO") or ""] = b
    for b in (_load(os.path.join(folder, "bill_status.json")) or {}).get("bills") or []:
        n = b.get("BILLNO") or ""
        if not re.fullmatch(r"[HS]B\d+", n):
            continue
        codes = [h.get("action_code") or "" for h in b.get("HISTORY") or []]
        # (A law, signed or without signature or over a veto (states/part_of.py counts only stage 5), with no conference
        # report adopted, ccac_om_832; acceding to the other house's amendments, ccac_om_370, is no rewrite.)
        if not any(re.match(r"gov_mg_15[01]|gov_mg_378|gov_avm_88[57]", c) for c in codes):
            continue
        if "ccac_om_832" in codes:
            report = law_report(b)
            brief = _load(os.path.join(folder, "briefs", f"{n}.json"))
            if report and brief.get("apn") and (report.get("brief") or "").endswith(brief["apn"]):
                for c in added(brief.get("text") or "", n):
                    if not still_about(bills.get(c), b):
                        continue
                    found.setdefault(c, [n, f"The Legislative Research Department's brief on the conference report on {n[:2]} {n[2:]} says {c[:2]} {c[2:]}'s contents went in", "cited"])
            continue
        vers = b.get("versions") or []
        if len(vers) < 2 or (vers[0].get("VERSION") or "") != "Enrolled":
            continue
        note = _load(os.path.join(folder, "notes", f"{n}.json"))
        last = ((vers[1].get("associated_documents") or {}).get("supp_note") or "")
        if not note.get("apn") or not last.endswith(note["apn"]):
            continue
        text = re.sub(r"\s+", " ", note.get("text") or "")
        for sent in re.split(r"(?<=[.;])\s+", text):
            m = VERB.search(sent)
            if not m or NOT.search(sent):
                continue
            for k, x in NUM.findall(sent[max(0, m.end() - 40):]):
                c = f"{k}{x}"
                if c != n and c not in found:
                    found[c] = [n, f"The Legislative Research Department's supplemental note on {n[:2]} {n[2:]}: “{sent[:200]}”", "cited"]
    return found
