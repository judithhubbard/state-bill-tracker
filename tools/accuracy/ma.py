"""Massachusetts: the Legislature's API (states/ma/fetch.py's server, malegislature.gov/api, robots.txt allows all), one
request a bill: /GeneralCourts/<court>/Documents/<H1234>/DocumentHistoryActions. Our record of a bill redrafted
("Accompanied a new draft, see H4321") is the final draft's, under its number, with the earlier drafts' lines too; the
final draft's own history has the newest steps. The decisive outcome is read from the lines: "Signed by the Governor",
"Chapter N of the Acts", "Became law without", "Vetoed by the Governor", and "laid before the Governor" (sent), each as
states/ma/convert.py's decode() reads them."""
import re
from accuracy import _retry as R

PACE = 1.0
API = "https://malegislature.gov/api"
# Lines that aren't a step our pages show a new day for (none hidden by the converter; hearings are agendas).
ROUTINE = re.compile(r"^Hearing (?:scheduled|rescheduled|updated|location)|^For message, see|^Reporting date extended|"
                     r"^Rules suspended$|^Committee recommended .* reporting date|^New draft substituted, see",
                     re.I)


def court(session):
    return (int(session) - 1637) // 2


def official(session, num, ctx):
    if not re.match(r"[HS]\d+$", num):
        return None
    import json
    body = R.get(ctx, f"{API}/GeneralCourts/{court(session)}/Documents/{num}/DocumentHistoryActions",
                 missing=(400, 404), headers={"Accept": "application/json"}, timeout=120)
    if body is None:
        return None
    acts = json.loads(body)
    if not isinstance(acts, list):
        return None
    lines = [[(a.get("Date") or "")[:10], " ".join((a.get("Action") or "").split())] for a in acts]
    lines.sort(key=lambda x: x[0])
    stage = None
    kinds = []
    for d, t in lines:
        if re.match(r"Signed by the|Signed \(in part\)|Chapter \d+ of the Acts of \d+|Became law without", t, re.I) or \
                re.search(r"(?<!not )passed,? notwithstanding the objections", t, re.I):
            kinds.append("law")
        elif re.match(r"Vetoed by the Governor", t, re.I):
            kinds.append("veto")
        elif re.match(r"Governor returned", t, re.I):
            kinds.append("returned")
        elif re.search(r"laid before (?:t?he )?Governor", t, re.I):
            kinds.append("sent")
    if "law" in kinds:
        stage = 5
    elif "veto" in kinds:
        stage = 6
    elif kinds and kinds[-1] == "sent":
        stage = 4
    out = {"lines": lines, "url": f"https://malegislature.gov/Bills/{court(session)}/{num}"}
    if stage is not None:
        out["stage"] = stage
    return out
