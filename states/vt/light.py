"""Vermont's light history (states/light.py, states/LIGHT.md): the bienniums before the shared window (2015-2022, named
by their first year), each from its LegiScan dataset (states/legiscan_light.py: one getDataset each, CC BY 4.0). The
Legislative Counsel's summaries (states/vt/texts.py) and contacts are left out."""
from states import legiscan_light as LL
from states import window as W

SOURCE = "LegiScan datasets (api.legiscan.com, CC BY 4.0)"
SESSIONS = LL.sessions_from(2015, W.first_year(), 2)


def fetch(session, data):
    return LL.fetch("vt", session, data)


# Special sessions (2026-12-10): 2018's (May and June, after the first budget's veto) and November 2021's (S.1, local
# mask rules), from the Legislature's own API (states/vt/fetch_api.py's, whose "Biennium" for one is "2018.1"): the list,
# then each bill. The converter reads them as bills only the API has, with no LegiScan records beside them.
SPECIALS = [2017, 2021]
SPECIALS_SOURCE = "legislature.vermont.gov/api/v1 (Vermont General Assembly)"
SPECIAL_CODES = {2017: "2018.1", 2021: "2021.1"}


def specials(session, data):
    import importlib, os, sys
    from states import special as SP
    from states.vt import fetch_api as F
    F.KEY = F.key()
    if not F.KEY:
        print("vt: no API key")
        return None
    code = SPECIAL_CODES[session]
    folder = os.path.join(data, "api", str(session + 1), "bills")
    for e in F.flat(F.get("bill/list", {"Biennium": code})):
        path = os.path.join(folder, f"{e['BillNumber']}.json")
        if not os.path.exists(path):
            got = F.flat(F.get("bill/id", {"Biennium": code, "billId": e["BillNumber"]}))
            if not got:
                return None
            F.write_json(path, {"listed": e, "bill": got[0]})
    sp = SP.Special(session, 1, code)
    empty = os.path.join(data, "legiscan", code)
    os.makedirs(os.path.join(empty, "bill"), exist_ok=True)
    F.write_json(os.path.join(empty, "meta.json"), {"session": {"year_start": session}})
    sys.modules.pop("states.vt.convert", None)
    C = importlib.import_module("states.vt.convert")  # (add_specials() uses this copy)
    C.RULES.session_folders = lambda: {sp: empty}
    return [sp]


def correct_special(sp, recs):
    for r in recs:
        for v in r["vers"]:
            v["link"] = f"https://legislature.vermont.gov/bill/status/{sp.code}/{v['p'][0]}.{int(v['p'][1:])}"
