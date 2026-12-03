"""Bills whose provisions went into a Minnesota omnibus bill, as the Legislature's own summaries of that bill say
(2026-11-30, the owner: "find more bills absorbed into others").

House Research's and the Senate's (Counsel, Research and Fiscal Analysis) summaries of an omnibus bill name, after each
provision, the bill it came from: "Extends the statute of limitations for arson in the first degree to ten years. [H.F.
764]" (House Research on H.F. 2432 of 2025), "... records of attendance excuses. [SF2882, Cwodzinski]", "6. Minnesota Energy
Alley (SF 761)", "Program review. (HF3882, sec. 1)". The summaries are already downloaded (states/mn/fetch.py's
summaries(), data/mn/<year>/summaries/house/*.txt and senate/*.txt); only their whole text has these (the record's "What
it does" is cut at 4,000 characters).

part_of_cited(session) (the profile's hook, states/part_of.py's fixed_for()): {a cited bill's number: [the summarized
bill's number, the summary's own words, "cited"]}. states/part_of.py's find() then marks a cited bill "Passed as part of
H.F. 2432" only when the summarized bill became law, and the cited bill itself didn't reach the governor.

A summary describes one version of the bill, often as one house passed it, and a conference committee can drop a
provision. Read against the session laws on 2026-11-30 (Laws 2023, chapter 52, the public safety omnibus S.F. 2909, and
Laws 2025, chapter 35, H.F. 2432): of 30 cited provisions looked up in the enacted text, 28 were there (H.F. 764's arson
limit, H.F. 2023's automatic expungement, H.F. 55's office for missing and murdered Black women ...); not found: the
reward fund of H.F. 1376 (2023) and the license suspension of H.F. 750 (2025). A bill whose part was taken (H.F. 91 of
2023: only its repeal of old sex offenses, not its abortion provisions) reads "Passed as part of" too.
"""
import json, os, re

# A bill named in brackets or parentheses after a provision, alone or with its author or section: "[H.F. 1901]",
# "[SF2882, Cwodzinski]", "(Pérez-Vega, H.F. 2055)", "(HF3882, sec. 1)", "[H.F. 1662-2]".
CITE = re.compile(r"[\[(]\s*(?:[A-Z][\w'’.-]+(?: [A-Z][\w'’.-]+)?,\s*)?((?:H\.\s?F\.|S\.\s?F\.|HF|SF)\s?\d+)(?:-\d)?"
                  r"(?:\s*,\s*(?:sec\.?|section|art\.?|article)[^\])]{0,20}|\s*,\s*[A-Z][\w'’ .;-]{0,40})?\s*[\])]")
# "The provisions in this article originated in H.F. 2309".
ORIGIN = re.compile(r"\boriginated in ((?:H\.\s?F\.|S\.\s?F\.|HF|SF)\s?\d+)\b")
# A list after words saying the text came from those bills (the Senate's summaries, 2026-12-03): "This article includes
# provisions from S.F. 828 (Boldon), S.F. 1915 (Boldon), ...", "This section incorporates language from SF 1474", "Contains
# the language of HF1703", "(contents of S.F. 3407 1st Engrossment)".
NUMBER = r"(?:H\.\s?F\.|S\.\s?F\.|HF|SF)\s?\d+"
LISTED = re.compile(r"(?:\b(?:includes provisions from|incorporates (?:the )?language from|contains the language of|the contents of)|\(contents of)\s+"
                    rf"((?:{NUMBER}(?:\s*\([A-Z][\w'’.-]+(?: [A-Z][\w'’.-]+)?\))?(?:\s*,\s*(?:and\s+)?|\s+and\s+)?)+)", re.I)
key = lambda n: re.sub(r"[^A-Z0-9]", "", (n or "").upper())
# The words of a bill's description that say what it's about (not "omnibus", "finance", "bill").
GENERIC = {"omnibus", "bill", "finance", "policy", "provisions", "appropriations", "appropriation", "supplemental", "budget",
           "and", "the", "of", "for", "various", "modifications", "modified", "changes", "made", "certain", "miscellaneous"}
about = lambda d: {w for w in re.findall(r"[a-z0-9-]{3,}", (d or "").lower()) if w not in GENERIC}


def _load(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def summaries(folder):
    """[(the summarized bill's number, "House Research" or "the Senate", its text)] for a session folder."""
    out = []
    for k, v in _load(os.path.join(folder, "hrd.json")).items():
        out.append((key(v.get("bill")), "House Research", os.path.join(folder, "summaries", "house", f"{k}.txt")))
    for k, v in _load(os.path.join(folder, "senate_summaries.json")).items():
        out.append((key(f"{v.get('bill_type') or ''}{v.get('bill_number') or ''}"), "the Senate",
                    os.path.join(folder, "summaries", "senate", f"{k}.txt")))
    for n, who, path in out:
        try:
            yield n, who, open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue


def dated_old(raw):
    """The date of a House Research summary in its layout until 2018 (2026-12-01, the older years' light files): a "FILE
    NUMBER: H.F. 849" header (a joint House and Senate staff summary's too, "HOUSE & SENATE") whose "DATE:" label stands
    apart from its value, which follows the analysts' names: the header's first date. A match whose group(1) is the year,
    or None."""
    # (2017's opens "File Number:", its labels and values in another order; the special sessions' "House Research &
    # Senate Counsel Bill Summary".)
    head = re.match(r"\s*(?:.{0,80}?Bill Summary\s+)?FILE NUMBER:(.{0,1200})", raw, re.S | re.I)
    return head and re.search(r"\b[A-Z][a-z]+\.? \d{1,2}, (\d{4})\b", head.group(1).split("This publication")[0])


def cites(raw):
    """[(a cited number, the provision's words before it, the words around it)] in a summary's text. (House Research puts
    the number after the provision; the Senate's after a heading, "Section 3 (S.F. 1306)", with the provision after it.)"""
    out, last = [], 0
    for m in list(CITE.finditer(raw)) + list(ORIGIN.finditer(raw)):
        seg = raw[max(last, m.start() - 300):m.start()]
        out.append((key(m.group(1)), re.sub(r"\s+", " ", seg).strip(), raw[max(0, m.start() - 400):m.end() + 400]))
        last = m.end()
    for m in LISTED.finditer(raw):
        for n in re.finditer(NUMBER, m.group(1)):
            out.append((key(n.group(0)), re.sub(r"\s+", " ", raw[max(0, m.start() - 300):m.start()]).strip(),
                        raw[max(0, m.start() - 400):m.end() + 400]))
    return out


# Words too common in these summaries to tie a provision to a bill.
COMMON = {"requi", "provid", "establ", "modif", "amend", "commi", "depar", "secti", "subdi", "artic", "appro", "money", "minne",
          "state", "certa", "inclu", "offen", "chang", "autho", "progr", "repor", "makes", "confo", "effec", "fisca", "under",
          "grant", "fundi", "publi", "gover", "speci", "relat", "regar", "addit", "prohi", "allow", "speci", "gener"}
stems = lambda t: {w[:5] for w in re.findall(r"[a-z]{5,}", (t or "").lower())} - COMMON


def matches(desc, around):
    """Whether a cited bill's own description shares a word with the summary's words around the citation: House
    Research's summary of S.F. 2909 of 2023 names "[H.F. 1803]" after an expungement for mistaken identity, a slip for
    H.F. 1083 (cited just before it); H.F. 1803 is about state-owned historic sites."""
    return bool(stems(desc) & stems(around))


def part_of_cited(folder):
    """{a cited bill's number: [the summarized bill's number, where it's said, "cited"]} for a session's folder. A bill
    cited in several summaries takes the first that is a regular-session bill's; the profile's PART_OF wins over these."""
    found = {}
    for n, who, raw in summaries(folder):
        if not re.fullmatch(r"[HS]F\d+", n):
            continue
        # (A summarized bill with a chapter number, or whose companion has one, comes first: Minnesota's status record.)
        st = _load(os.path.join(folder, "bills", f"{n}.json"))
        mate = key(f"{st.get('COMPANION_TYPE') or ''}{st.get('COMPANION_NUMBER') or ''}")
        law = st if st.get("LAW_NUMBER") else _load(os.path.join(folder, "bills", f"{mate}.json")) if mate else {}
        rank = 0 if law.get("LAW_NUMBER") else 1
        # (A companion that became law with other contents: S.F. 200 of 2023, the Senate's judiciary policy bill, is
        # H.F. 447's companion, and H.F. 447 became Laws 2023, chapter 73, "Legislative enactments; miscellaneous
        # oversights ...". The two descriptions must share a word that says what they're about.)
        if law is not st and law.get("LAW_NUMBER") and not (about(st.get("DESCRIPTION")) & about(law.get("DESCRIPTION"))):
            continue
        # (A summary of another year's version: H.F. 2433's of May 2025, the education bill that passed instead in the
        # special session, while H.F. 2433 became a different law in 2026. Only a summary of the law's own year counts.)
        when = re.search(r"\bDate:?\s*\n+\s*[A-Z][a-z]+\.? \d{1,2}, (\d{4})", raw) or dated_old(raw)
        # (The law's year: its last dated action's, "Third reading Passed" 2026-05-16 for H.F. 2433's 2026 chapter 117; the
        # status record's SESSION_YEAR stays the bill's first, 2025. Its actions are a list, or one list per house.)
        acts = law.get("ACTIONS") or []
        acts = [a for v in (acts.values() if isinstance(acts, dict) else [acts]) for a in (v if isinstance(v, list) else [])]
        year = max((str(a.get("ACTION_DATE") or "")[:4] for a in acts if isinstance(a, dict) and a.get("ACTION_DATE")),
                   default=str(law.get("SESSION_YEAR") or ""))
        if law.get("LAW_NUMBER") and (not when or when.group(1) != year):
            continue
        for c, words, around in cites(raw):
            if c in (n, mate) or not re.fullmatch(r"[HS]F\d+", c):
                continue
            if not matches(_load(os.path.join(folder, "bills", f"{c}.json")).get("DESCRIPTION"), around):
                continue
            said = f"{who}'s summary of {n[:1]}.F. {n[2:]} names it after: “…{words[-120:]}”"
            if c not in found or rank < found[c][0]:
                found[c] = (rank, [n, said, "cited"])
    return {c: v for c, (_, v) in found.items()}
