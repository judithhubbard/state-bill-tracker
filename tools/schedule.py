#!/usr/bin/env python3
"""The download chains' timing and the monthly deploy budget, from .github/schedule.json (2026-11-29).

download.yml's "next" job asks when a lane's next run should start; publish.yml asks whether an upload fits the month's
deploy budget and records each upload. Both read the config from main, so changing schedule.json changes the next run.

  python3 tools/schedule.py next LANE BEGAN         seconds to wait before starting LANE's next run (BEGAN: this run's
                                                    start, ISO 8601); a line saying why goes to stderr
  python3 tools/schedule.py month YYYY-MM [--on]    runs a month for each lane (--on: as if busy.on were true)
  python3 tools/schedule.py deploy-ok LOG           "yes" or "no": may a download's publish upload now? (LOG: one UTC
                                                    time per upload, publish.yml's deploy log); the reason to stderr
  python3 tools/schedule.py deploy-count LOG        this month's uploads so far
  python3 tools/schedule.py deploy-record LOG       add now to LOG (and drop lines older than last month)
Add --config FILE to read another config (tests).
"""
import json, os, sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(HERE, ".github", "schedule.json")


def load(path=None):
    with open(path or CONFIG) as f:
        return json.load(f)


def busy_at(cfg, when, force_on=False):
    """Is `when` (an aware datetime) inside the busy window?"""
    b = cfg.get("busy") or {}
    if not (b.get("on") or force_on):
        return False
    local = when.astimezone(ZoneInfo(b.get("zone", "America/New_York")))
    if not (date.fromisoformat(b["from"]) <= local.date() <= date.fromisoformat(b["until"])):
        return False
    if local.weekday() not in b.get("days", [0, 1, 2, 3, 4]):
        return False
    hm = local.strftime("%H:%M")
    return b.get("start", "00:00") <= hm <= b.get("end", "23:59")


def next_start(cfg, lane, began, force_on=False):
    """(when the lane's next run should start, why). A lane the busy window names runs busy.every minutes after this
    one began when that time falls in the window; otherwise (and always for other lanes) `every` minutes after."""
    b = cfg.get("busy") or {}
    every = timedelta(minutes=cfg.get("every", 120))
    if lane in b.get("lanes", []):
        soon = began + timedelta(minutes=b.get("every", 60))
        if busy_at(cfg, soon, force_on):
            return soon, f"busy hours: {b.get('every', 60)} minutes after this run began"
    return began + every, f"{cfg.get('every', 120)} minutes after this run began"


def month_runs(cfg, ym, force_on=False):
    """How many runs each lane would make in the month YYYY-MM, chaining from its first minute."""
    y, m = map(int, ym.split("-"))
    start = datetime(y, m, 1, tzinfo=timezone.utc)
    end = datetime(y + m // 12, m % 12 + 1, 1, tzinfo=timezone.utc)
    out = {}
    for lane in ("quick", "slow"):
        t, n = start, 0
        while t < end:
            n += 1
            t, _ = next_start(cfg, lane, t, force_on)
        out[lane] = n
    return out


def parse(t):
    return datetime.fromisoformat(t.strip().replace("Z", "+00:00"))


def read_log(path):
    try:
        with open(path) as f:
            return [parse(line) for line in f if line.strip()]
    except (OSError, ValueError):
        return []


def month_bounds(now):
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    end = start.replace(year=start.year + start.month // 12, month=start.month % 12 + 1)
    return start, end


def deploy_ok(cfg, log, now):
    """(ok, why): with no budget, always; else while this month's uploads stay under an even pace through the month, plus
    a day's share of slack (so a busy morning can use what the night saved)."""
    budget = cfg.get("deploys_per_month")
    start, end = month_bounds(now)
    done = sum(1 for t in log if start <= t < end)
    if not budget:
        return True, f"{done} uploads this month; no monthly limit set"
    days = (end - start).days
    pace = budget * (now - start).total_seconds() / (end - start).total_seconds() + budget / days
    if done < min(pace, budget):
        return True, f"{done} uploads this month, under the pace of {pace:.0f} (budget {budget})"
    return False, f"{done} uploads this month, at the pace of {pace:.0f} (budget {budget}): held back"


def main(argv):
    cfg_path = None
    if "--config" in argv:
        i = argv.index("--config")
        cfg_path = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    cfg = load(cfg_path)
    now = datetime.now(timezone.utc)
    cmd = argv[0]
    if cmd == "next":
        when, why = next_start(cfg, argv[1], parse(argv[2]))
        print(f"next {argv[1]}-lane run at {when.isoformat()}: {why}", file=sys.stderr)
        print(max(0, int((when - now).total_seconds())))
    elif cmd == "month":
        print(json.dumps(month_runs(cfg, argv[1], "--on" in argv)))
    elif cmd == "deploy-ok":
        ok, why = deploy_ok(cfg, read_log(argv[1]), now)
        print(why, file=sys.stderr)
        print("yes" if ok else "no")
    elif cmd == "deploy-count":
        start, end = month_bounds(now)
        print(sum(1 for t in read_log(argv[1]) if start <= t < end))
    elif cmd == "deploy-record":
        keep = month_bounds(month_bounds(now)[0] - timedelta(days=1))[0]
        log = [t for t in read_log(argv[1]) if t >= keep] + [now]
        os.makedirs(os.path.dirname(os.path.abspath(argv[1])), exist_ok=True)
        with open(argv[1], "w") as f:
            f.write("".join(t.strftime("%Y-%m-%dT%H:%M:%SZ") + "\n" for t in log))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
