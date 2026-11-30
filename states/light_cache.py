"""Reading one document a bill for a light session's "What it does" (states/light.py's what() hooks, 2026-11-30), so a
run that stops resumes: each answer is kept in the hook's scratch folder (under LIGHT_KEEP in the workflow, cached
between runs), only what isn't kept is asked for, and the hook returns None (not finished: nothing written, the next run
goes on) while too many failed. Used by states/tx, mn, wa and ut/light.py.

    got = read(folder, "analyses", {"HB1": url, ...}, one, threads=6)   # {key: text ("" for none)} or None
one(arg) returns the text, "" when the bill has none, or None when it couldn't be read (asked again next run)."""
import json, os
from concurrent.futures import ThreadPoolExecutor

MAY_FAIL = 0.02  # a session is written when at most this share couldn't be read (asked again only on a redo)
STOP_AFTER = 25  # failures in a row: the site has stopped answering (or refuses us); don't press it, the next run goes on
SAVE_EVERY = 50


def read(folder, name, items, one, threads=1, label=""):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{name}.json")
    try:
        kept = json.load(open(path))
    except (OSError, ValueError):
        kept = {}

    def save():
        with open(path + ".tmp", "w") as f:
            json.dump(kept, f, ensure_ascii=False)
        os.replace(path + ".tmp", path)

    todo = [(k, a) for k, a in sorted(items.items()) if k not in kept]
    print(f"{label}: {len(items)} documents, {len(items) - len(todo)} kept from before, {len(todo)} to read", flush=True)
    failed = in_row = 0
    stopped = False
    with ThreadPoolExecutor(threads) as pool:
        for i in range(0, len(todo), SAVE_EVERY):
            batch = todo[i:i + SAVE_EVERY]
            for (k, _), text in zip(batch, pool.map(lambda x: one(x[1]), batch)):
                if text is None:
                    failed += 1
                    in_row += 1
                else:
                    kept[k] = text
                    in_row = 0
            save()
            print(f"{label}: {min(i + SAVE_EVERY, len(todo))} of {len(todo)} read, {failed} failed", flush=True)
            if in_row >= STOP_AFTER:
                stopped = True
                print(f"{label}: {in_row} failures in a row; stopping here (the next run goes on)", flush=True)
                break
    missing = len(items) - sum(1 for k in items if k in kept)
    if stopped or missing > MAY_FAIL * len(items):
        print(f"{label}: {missing} of {len(items)} not read yet; not finished", flush=True)
        return None
    return {k: kept[k] for k in items if k in kept}
