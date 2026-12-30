#!/usr/bin/env python3
"""A state's current legislators from Open States' people repository on GitHub (github.com/openstates/people, CC0, kept
up by volunteers and updated most days), in the same columns as data.openstates.org's people/current/<st>.csv, so every
reader of that file stays as it was.

Why (2026-12-29): Plural, which runs Open States, wrote that use of its bulk files on data.openstates.org "has increased
dramatically", costs are mounting and the offering will change. The repository is the same data, hosted by GitHub: no
key, no API quota, nothing on Plural's bill.

How: a shallow, sparse clone of data/<st>/legislature/ (git, a few seconds; reused for an hour by every script of the
same job, in the temporary folder), each person's file read with a small YAML reader (no YAML library on the runner).
Usage: python3 openstates_people.py <st> [out.csv]   (prints a summary; writes the CSV when given a path)
"""
import csv, io, os, re, shutil, subprocess, sys, tempfile, time
from datetime import date

REPO = "https://github.com/openstates/people.git"
COLUMNS = ["id", "name", "current_party", "current_district", "current_chamber", "given_name", "family_name", "gender",
           "email", "biography", "birth_date", "death_date", "image", "links", "sources", "capitol_address",
           "capitol_voice", "capitol_fax", "district_address", "district_voice", "district_fax", "twitter", "youtube",
           "instagram", "facebook", "wikidata"]
FRESH = 3600  # a clone younger than this is reused


def _unquote(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    if len(v) >= 2 and v[0] == v[-1] == '"':
        esc = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "/": "/", " ": " "}
        return re.sub(r'\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)',
                      lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] in "ux" and len(m.group(1)) > 1
                      else esc.get(m.group(1), m.group(1)), v[1:-1])
    return v


def _open_quote(v):
    """Whether a value starts a quoted string that goes on past this line."""
    v = v.strip()
    if not v or v[0] not in "'\"":
        return False
    body = v[1:]
    if v[0] == "'":  # closed by an odd run of quotes at the end ('' is a quote inside)
        n = len(body) - len(body.rstrip("'"))
        return n % 2 == 0
    if not body.endswith('"'):
        return True
    slashes = len(body[:-1]) - len(body[:-1].rstrip("\\"))
    return slashes % 2 == 1


def parse(text):
    """An Open States person file as {key: scalar | [dict | scalar] | {key: scalar}}: the repository's files are flat
    (top-level scalars; lists of small maps such as roles, offices, links; maps such as ids)."""
    lines = text.splitlines()
    out, i = {}, 0
    cur_key, cur_item = None, None  # the top-level key being filled, the list item or map being filled

    def value_from(i, v, indent):
        """The scalar starting with v on line i (block, quoted or wrapped over more lines); (value, next line)."""
        j = i + 1
        if v in (">", ">-", ">+", "|", "|-", "|+"):
            block = []
            while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > indent):
                block.append(lines[j].strip())
                j += 1
            if v.startswith("|"):
                return "\n".join(block).strip("\n"), j
            text_ = ""
            for b in block:
                text_ += ("\n" if not b else (" " if text_ and not text_.endswith("\n") else "")) + b
            return text_.strip(), j
        if _open_quote(v):
            while j < len(lines) and _open_quote(v):
                nxt = lines[j].strip()
                v = v + ("\n" if not nxt else " ") + nxt
                j += 1
            return _unquote(v), j
        # A plain value wrapped onto lines indented deeper that aren't "key: value" or "- " items.
        while j < len(lines) and lines[j].strip() and len(lines[j]) - len(lines[j].lstrip()) > indent \
                and not re.match(r"^\s*(-\s|\w[\w-]*:(\s|$))", lines[j]):
            v = v + " " + lines[j].strip()
            j += 1
        return _unquote(v), j

    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        indent = len(line) - len(line.lstrip())
        m = re.match(r"^(\w[\w-]*):(?:\s+(.*))?$", line)
        if indent == 0 and m:
            k, v = m.group(1), (m.group(2) or "").strip()
            cur_key, cur_item = k, None
            if v:
                out[k], i = value_from(i, v, 0)
            else:
                out[k] = None  # a list or a map follows
                i += 1
            continue
        if cur_key is None:
            i += 1
            continue
        m = re.match(r"^(\s*)-\s+(\w[\w-]*):(?:\s+(.*))?$", line)
        if m:  # a new list item that is a map
            if not isinstance(out.get(cur_key), list):
                out[cur_key] = []
            cur_item = {}
            out[cur_key].append(cur_item)
            k, v = m.group(2), (m.group(3) or "").strip()
            cur_item[k], i = value_from(i, v, len(m.group(1)) + 2) if v else ("", i + 1)
            continue
        m = re.match(r"^(\s*)-\s+(.*)$", line)
        if m:  # a list item that is a scalar
            if not isinstance(out.get(cur_key), list):
                out[cur_key] = []
            val, i = value_from(i, m.group(2).strip(), len(m.group(1)) + 1)
            out[cur_key].append(val)
            cur_item = None
            continue
        m = re.match(r"^(\s+)(\w[\w-]*):(?:\s+(.*))?$", line)
        if m:
            k, v = m.group(2), (m.group(3) or "").strip()
            val, i = value_from(i, v, len(m.group(1))) if v else ("", i + 1)
            if cur_item is not None and isinstance(out.get(cur_key), list):
                cur_item[k] = val
            else:  # a map at the top level (ids, extras)
                if not isinstance(out.get(cur_key), dict):
                    out[cur_key] = {}
                out[cur_key][k] = val
            continue
        i += 1
    return out


def _current(items, today):
    """The items in force today: begun (or with no start date) and not ended. (A member elected to the other house holds
    both roles until January, the new one starting later: the current one is the one begun.)"""
    return [x for x in items or [] if isinstance(x, dict) and (x.get("start_date") or "") <= today
            and (not x.get("end_date") or x["end_date"] >= today)]


def row(p, today=None):
    """One person's CSV row (data.openstates.org's columns)."""
    today = today or date.today().isoformat()
    roles = [r for r in _current(p.get("roles"), today) if r.get("type") in ("upper", "lower", "legislature")]
    role = roles[0] if roles else {}
    party = _current(p.get("party"), today)
    offices = [o for o in p.get("offices") or [] if isinstance(o, dict)]
    kind = lambda o: o.get("classification") or ""
    # Each kind's last office (as data.openstates.org's file has it when there are several): "capitol", else
    # "capitol-mail"; "district", else "district-mail".
    cap = next((o for o in reversed(offices) if kind(o) == "capitol"), None) or \
        next((o for o in reversed(offices) if kind(o).startswith("capitol")), {})
    dist = next((o for o in reversed(offices) if kind(o) == "district"), None) or \
        next((o for o in reversed(offices) if kind(o).startswith("district")), {})
    ids = p.get("ids") if isinstance(p.get("ids"), dict) else {}
    one = lambda v: re.sub(r"  +", " ", v or "")  # (an address's doubled spaces, as data.openstates.org's file has them)
    urls = lambda key: ";".join(x.get("url", "") for x in p.get(key) or [] if isinstance(x, dict) and x.get("url"))
    return {
        "id": p.get("id") or "", "name": p.get("name") or "", "current_party": party[0].get("name", "") if party else "",
        "current_district": role.get("district", ""), "current_chamber": role.get("type", ""),
        "given_name": p.get("given_name") or "", "family_name": p.get("family_name") or "", "gender": p.get("gender") or "",
        "email": p.get("email") or "", "biography": p.get("biography") or "", "birth_date": p.get("birth_date") or "",
        "death_date": p.get("death_date") or "", "image": p.get("image") or "", "links": urls("links"),
        "sources": urls("sources"), "capitol_address": one(cap.get("address", "")), "capitol_voice": cap.get("voice", ""),
        "capitol_fax": cap.get("fax", ""), "district_address": one(dist.get("address", "")),
        "district_voice": dist.get("voice", ""), "district_fax": dist.get("fax", ""),
        "twitter": ids.get("twitter", ""), "youtube": ids.get("youtube", ""), "instagram": ids.get("instagram", ""),
        "facebook": ids.get("facebook", ""),
        "wikidata": next((x.get("identifier", "") for x in p.get("other_identifiers") or []
                          if isinstance(x, dict) and x.get("scheme") == "wikidata"), ""),
    }


def folder(st):
    """A local copy of data/<st>/legislature/ (cloned, or reused when under an hour old); None if git fails."""
    root = os.path.join(tempfile.gettempdir(), f"openstates-people-{st}")
    path = os.path.join(root, "data", st, "legislature")
    if os.path.isdir(path) and time.time() - os.path.getmtime(root) < FRESH:
        return path
    shutil.rmtree(root, ignore_errors=True)
    try:
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", REPO, root],
                       check=True, timeout=300, capture_output=True)
        subprocess.run(["git", "-C", root, "sparse-checkout", "set", f"data/{st}/legislature"],
                       check=True, timeout=300, capture_output=True)
    except (subprocess.SubprocessError, OSError) as e:
        print(f"Open States people ({st}): GitHub's copy didn't download ({type(e).__name__})", file=sys.stderr, flush=True)
        shutil.rmtree(root, ignore_errors=True)
        return None
    os.utime(root)
    return path if os.path.isdir(path) else None


def rows(st):
    """Every current legislator's row, sorted by name; [] when the copy can't be had."""
    path = folder(st)
    if not path:
        return []
    out = []
    for fn in sorted(os.listdir(path)):
        if fn.endswith(".yml"):
            out.append(row(parse(open(os.path.join(path, fn), encoding="utf-8").read())))
    return sorted(out, key=lambda r: (r["name"], r["id"]))


def download(st):
    """The CSV as bytes, like data.openstates.org's people/current/<st>.csv (it starts "id,"); None when GitHub's copy
    can't be had or holds no one (the caller keeps its last copy)."""
    rs = rows(st)
    if not rs:
        return None
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\r\n")
    w.writeheader()
    w.writerows(rs)
    return buf.getvalue().encode("utf-8")


if __name__ == "__main__":
    body = download(sys.argv[1])
    if body is None:
        sys.exit(f"{sys.argv[1]}: no copy")
    if len(sys.argv) > 2:
        open(sys.argv[2], "wb").write(body)
    n = body.count(b"\r\n") - 1
    print(f"{sys.argv[1]}: {n} legislators")
