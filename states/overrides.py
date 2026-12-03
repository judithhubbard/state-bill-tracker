"""Vetoes the Legislature overrode, read from a bill's history lines (2026-12-03, docs/data-traps.md "A veto overridden
later, still shown as a veto").

Massachusetts 2021-22's older-years records showed 22 vetoes; 17 had been overridden and were chapters of the session
laws (H4005-H4018). Kansas 2015-16's SB 117 and Hawaii 2015-16's SB 2077 (LegiScan's datasets: no "veto overridden"
progress event, only the history's lines) and Idaho 2023's H 292 (the override's tally on the same line as the vote) were
the same trap. The readers that decide a stage from a source's status or classifications (states/legiscan_records.py,
states/openstates_records.py) call `overridden()` on the history itself; test/data_check.py calls `after_veto()` on every
vetoed record a converter wrote, and fails when its history shows the bill became law after all.

`overridden(lines, both)`: lines are (day, text, house) with house "H"/"S"/... or None; the day the last house needed
overrode a whole-bill veto after the last such veto (both=True: two different houses; False: one, Nebraska), else None.
`after_veto(actions, uni)`: for a record shown vetoed, the first history line after its last whole-bill veto that says it
became law anyway (a chapter or act number, a signing, "overridden by both"), or the override lines of two houses named in
the text; None when there is none."""
import re

# A whole-bill veto line (not an item or line-item veto, an override vote, or a message about one).
VETO = re.compile(r"\bveto(?:ed)?\b|without (?:his|her|the governor'?s?) (?:signature|approval)\b|"
                  r"returned (?:by|from) (?:the )?governor without", re.I)
NOT_WHOLE = re.compile(r"overrid|override|notwithstanding|line[- ]item|item veto|\bitems?\b|sustain|partial|"
                       r"amendatory|conditional|recommend|reconsider|message|consideration|postpone|motion|calendar|"
                       r"veto session|over veto", re.I)
# An override vote that carried, in one house.
DONE = re.compile(r"veto(?:es)? (?:was |were )?overridden|overrode|override (?:veto )?prevailed|motion to override veto prevailed|"
                  r"voted to override|override (?:passed|carried|adopted)|(?:^|\b)passed notwithstanding|"
                  r"passed,? the (?:veto|objections) of the governor notwithstanding|notwithstanding the (?:veto|objections)[^.]*\b(?:passed|carried)|"
                  r"passed over (?:the )?(?:governor'?s? )?veto|became law notwithstanding|"
                  r"repass\w* (?:the )?bill notwithstanding[^.]*\bcarried|"
                  # (Utah's line in each house, Open States' 2018 and 2022: "override Governor's veto", then "to Lieutenant
                  # Governor": HB 198 and SB 171 of 2018, HB 11 of 2022.)
                  r"^\s*override (?:the )?governor'?s veto\s*$", re.I)
NOT_DONE = re.compile(r"\bfail|sustain|\bnot\b|withdrawn|\bfiled\b|\blost\b|tabled|\blaid\b|postpone|reconsider|notice|"
                      r"pending|received|message|line[- ]item|item veto|\bitems?\b|partial|in-part|requires|shall the bill",
                      re.I)
# A line that can only come after the bill became law.
LAW = re.compile(r"\b(?:chapter|ch\.)\s*(?:no\.?\s*)?\d+|\bsession laws? (?:chapter )?\d|\bpublic act\s*(?:no\.?\s*)?\d|"
                 r"\bact (?:no\.?\s*)?\d+ of (?:the )?\d{4}|\bacts? (?:of \d{4},? )?ch(?:apter)?\.? ?\d|"
                 r"became (?:a )?law|signed by (?:the )?governor|approved by (?:the )?governor|governor (?:signed|approved)\b|"
                 r"overridden by both|both houses override|overridden by the legislature|veto overridden in the \d{4} session|"
                 r"^act \d+,",  # (Hawaii's "Act 006, 2021 Special Session, on 07-08-21": HB 54 of 2021, vetoed, passed again)
                 re.I)
NOT_LAW = re.compile(r"\bfail|sustain|\bnot\b|without (?:his|her|the governor'?s?) (?:signature|approval)|motion|"
                     r"line[- ]item|item veto|\bitems?\b|companion|see also|tie bar|identical|substitut|similar|"
                     r"amend(?:s|ing|ment)? (?:to )?chapter|enrolled|presented|delivered|sent to", re.I)
HOUSE_WORD = re.compile(r"^\W*(?:the )?(house|senate|assembly)\b(?!\s+message)", re.I)


def whole_veto(text):
    return bool(VETO.search(text or "")) and not NOT_WHOLE.search(text or "")


def override_line(text):
    return bool(DONE.search(text or "")) and not NOT_DONE.search(text or "")


def overridden(lines, both=True):
    """The day the needed houses had overridden the last whole-bill veto in `lines` [(day, text, house)], else None."""
    lines = sorted(lines, key=lambda x: x[0] or "")
    last = max((i for i, (d, t, h) in enumerate(lines) if whole_veto(t)), default=None)
    if last is None:
        return None
    houses, unknown, day = set(), 0, None
    for d, t, h in lines[last + 1:]:
        if override_line(t):
            if h:
                houses.add(h)
            else:
                unknown += 1
            day = d or day
    # (Lines that name no house, Utah's in Open States' files, count one house each, only where no line names one.)
    if (both and (len(houses) >= 2 or (not houses and unknown >= 2))) or (not both and (houses or unknown)):
        return day
    return None


def after_veto(actions, uni=False):
    """For a record shown vetoed: the line(s) after its last whole-bill veto that say it became law, else None."""
    acts = sorted(([str(a[0] or ""), str(a[1] or "")] for a in actions), key=lambda a: a[0])
    last = max((i for i, (d, t) in enumerate(acts) if whole_veto(t)), default=None)
    if last is None:
        return None
    # (A later day only: Minnesota numbers vetoed bills' chapters too, "CHAPTER 65" on the veto's day, HF 2369 of 2023.)
    later = [a for a in acts[last + 1:] if a[0] > acts[last][0]]
    law = [a for a in later if LAW.search(a[1]) and not NOT_LAW.search(a[1])]
    if law:
        return law[0]
    houses = {}
    for d, t in later:
        m = HOUSE_WORD.match(t)
        if override_line(t) and m:
            houses.setdefault(m.group(1).lower(), [d, t])
    if (uni and houses) or len(houses) >= 2:
        return sorted(houses.values())[-1]
    return None
