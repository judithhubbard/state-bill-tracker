"""How different the two houses' versions are, for a state's bill both houses passed in different versions (the shared
"differ"; 2026-12-05, the owner). Congress compares the two texts itself (states/us/differ.py); a state gets:

- where each version's text is read (New York, California, Texas, Washington, New Jersey, Illinois:
  states/<st>/version_diffs.py's records), the amendments made after the first house passed it, up to the other house's passage: "rewrote" when one of
  them changed more than half the words (the records' "w", "Largely rewritten"), "small" when together they changed
  under a tenth (each record's "r", the share of words changed) and added or took out no section, else "substantial";
  with those amendments' own plain lines ("Now takes effect in 90 days instead of 30", "Section 4 added (the education
  law)") as what the other house changed;
- elsewhere, the amendment's own label in the history between the two passages ("amendment in the nature of a
  substitute", "strike everything", "strike-all amendment", Washington's "striking amendment", "substitute adopted",
  "committee substitute"): "rewrote";
- otherwise nothing (no level is shown).

of_record() sets r["differHow"]: {"lv": "small" | "substantial" | "rewrote", "add": [], "drop": [], "lines": [the
amendments' plain lines], "src": "text" | "label"}; build_data.py carries it to the page (row column 34).
"""
import gzip, importlib, json, os, re

TEXT_STATES = ("ny", "ca", "tx", "wa", "nj", "il")
LABEL = re.compile(r"amendments? in the nature of a substitute|strike[- ]everything|strike[- ]all\b|striking amendment|"
                   r"strik(?:e|ing) (?:out )?all after the enacting clause|\bsubstitute\b(?! bill for)|\bDPA?/SE\b|\bS/E\b", re.I)
_SAVED = {}


def _saved(state, session):
    key = (state, session)
    if key not in _SAVED:
        out = {}
        try:
            mod = importlib.import_module(f"states.{state}.version_diffs")
            p = mod.diffs_path(session)
            if os.path.exists(p):
                out = json.load(gzip.open(p)).get("bills", {})
        except Exception:  # noqa: BLE001  (a state without saved texts has no levels from them)
            out = {}
        _SAVED[key] = out
    return _SAVED[key]


def _days(r, k):
    kd = r.get("keyDates") or []
    return sorted(d for d in (kd[k] if len(kd) > k and kd[k] else "").split(";") if d)


def window(r):
    """(the first passage's day, the last passage's day): the other house's changes were made between them."""
    days = _days(r, 1) + _days(r, 2)
    return (min(days), max(days)) if days else (None, None)


def from_texts(r, state, session):
    saved = _saved(state, session)
    if not saved:
        return None
    first, last = window(r)
    if not first:
        return None
    for n in r.get("nums", []):
        rec = saved.get(n) or saved.get(re.sub(r"(?<=\d)[A-Z]$", "", n))
        if not rec:
            continue
        steps = [s for s in rec.get("steps", []) if first < (s.get("d") or "")[:10] <= last]
        if not steps:
            return None
        lines = [x for s in steps for x in (s.get("s") or [])]
        if any(s.get("w") for s in steps):
            lv = "rewrote"
        elif sum(s.get("r") or 0 for s in steps) < 0.1 and not any(e[0] in "ar" for s in steps for e in (s.get("x") or [])):
            lv = "small"
        else:
            lv = "substantial"
        return {"lv": lv, "add": [], "drop": [], "lines": lines[:6], "src": "text"}
    return None


def from_label(r):
    first, last = window(r)
    if not first:
        return None
    for v in r.get("vers", []):
        for a in v.get("actions", []):
            if first < (a[0] or "")[:10] <= last and LABEL.search(a[1] or ""):
                return {"lv": "rewrote", "add": [], "drop": [], "lines": [], "src": "label"}
    # (And a committee vote's own label: Arizona's "DPA/SE", do pass amended, strike everything.)
    for v in r.get("votes") or []:
        if len(v) > 3 and isinstance(v[2], str) and first < (v[3] or "")[:10] <= last and LABEL.search(v[2]):
            return {"lv": "rewrote", "add": [], "drop": [], "lines": [], "src": "label"}
    return None


def of_record(r, state, session):
    if not r.get("differ") or r.get("differHow"):
        return
    how = (from_texts(r, state, session) if state in TEXT_STATES else None) or from_label(r)
    if how:
        r["differHow"] = how
