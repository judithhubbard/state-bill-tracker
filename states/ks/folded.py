"""Bills whose contents became law inside a larger Kansas bill, as the Legislative Research Department's supplemental note
on that law says (2026-12-03, notes/todo.md item 16).

Kansas committees often put a whole bill's text into another that is already moving: "The Senate Committee on Federal
and State Affairs inserted the contents of SB 234 into HB 2313 while retaining the contents of HB 2313", "recommended a
substitute bill incorporating the provisions of SB 285", "amended the bill to add the provisions of SB 106, concerning
non-driver ID cards for homeless veterans, and SB 200, concerning Purple Heart recognition", "(amended provisions of SB
177)". The note on a law's last version before it was enrolled says so in its Background (data/ks/<year>/notes/<bill>.json).

Only where that note describes the bill as it passed: the note is the one on the version just before "Enrolled"
(bill_status.json's associated supp_note), and no conference committee report was adopted on the bill (a conference
often rewrites a bill, and the Research Department's conference report briefs aren't among the notes; most 2025-26 laws
whose notes name such bills went to conference, so they wait for those briefs). A sentence about what a bill "would have"
done, testimony, a companion or similar bill, or contents removed isn't read.

part_of_cited(folder) (the profile's hook, read by states/part_of.py's fixed_for()): {the bill named: [the law's number,
the note's words, "cited"]}.
"""
import json, os, re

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


def part_of_cited(folder):
    """{a bill named: [the law's number, where it's said, "cited"]} for a biennium's folder."""
    found = {}
    for b in (_load(os.path.join(folder, "bill_status.json")) or {}).get("bills") or []:
        n = b.get("BILLNO") or ""
        if not re.fullmatch(r"[HS]B\d+", n):
            continue
        codes = [h.get("action_code") or "" for h in b.get("HISTORY") or []]
        # (A law, signed or without signature or over a veto (states/part_of.py counts only stage 5), with no conference
        # report adopted, ccac_om_832; acceding to the other house's amendments, ccac_om_370, is no rewrite.)
        if not any(re.match(r"gov_mg_15[01]|gov_mg_378|gov_avm_88[57]", c) for c in codes) or "ccac_om_832" in codes:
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
