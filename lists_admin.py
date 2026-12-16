#!/usr/bin/env python3
"""Manage published watchlists: invite codes (one per group) and the lists themselves.

Usage:
  python3 lists_admin.py code-new "Office of Asm. Anna Kelles"   # issue a code for a group
  python3 lists_admin.py codes                                   # list codes and their groups
  python3 lists_admin.py code-revoke <code>                      # revoke a code (hides that group's lists)
  python3 lists_admin.py lists                                   # list published lists
  python3 lists_admin.py list-hide <slug>                        # hide a list (list-show <slug> shows it again)
  python3 lists_admin.py list-delete <slug> [<new slug>]         # take a list down (its address forwarding to the new one)
  python3 lists_admin.py list-short <slug> <short>               # a group list's short name, /by/<group>/<short> ("" clears it)
  python3 lists_admin.py by-backfill [--dry]                     # put lists made before the /by/ pages on their group's page

For statebilltracker.org's state-lists Worker (not the live NY site's albany-lists). The admin token is read from
LISTS_ADMIN_TOKEN, or else ~/.state_lists_admin. It is never printed. LISTS_API names another Worker (a local
`wrangler dev`, for a test)."""
import json, os, sys, urllib.parse, urllib.request

API = os.environ.get("LISTS_API", "https://state-lists.lists-worker.workers.dev").rstrip("/")


def token():
    t = os.environ.get("LISTS_ADMIN_TOKEN") or open(os.path.expanduser("~/.state_lists_admin")).read().strip()
    if not t:
        raise SystemExit("No admin token.")
    return t


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {token()}", "Content-Type": "application/json",
                                          "User-Agent": "statebilltracker-admin"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{e.code}: {json.loads(e.read() or b'{}').get('error', e.reason)}")


def main():
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    if cmd == "code-new" and len(args) == 2:
        r = call("POST", "/admin/codes", {"group": args[1]})
        print(f"Invite code for {r['group']}: {r['code']}")
    elif cmd == "codes":
        for c in sorted(call("GET", "/admin/codes"), key=lambda c: c["created"]):
            print(f"{c['code']}  {'active ' if c['active'] else 'REVOKED'}  {c['group']}  (issued {c['created'][:10]})")
    elif cmd == "code-revoke" and len(args) == 2:
        r = call("DELETE", f"/admin/codes/{args[1]}")
        print(f"Revoked {r['revoked']} ({r['group']}); its lists are now hidden.")
    elif cmd == "lists":
        for l in sorted(call("GET", "/admin/lists"), key=lambda l: l["updated"], reverse=True):
            v = l.get("views") or {}
            seen = f"  opened {v.get('total', 0)} times ({v.get('week', 0)} this week)" if v else ""
            print(f"{l['slug']}{'  /' + l['by'] if l.get('by') else ''}  {l['state']}  “{l['title']}”  {l['group']}  {l['bills']} bills  updated {l['updated'][:10]}{'  HIDDEN' if l['hidden'] else ''}{seen}")
    elif cmd in ("list-hide", "list-show") and len(args) == 2:
        r = call("PUT", f"/admin/lists/{args[1]}", {"hidden": cmd == "list-hide"})
        print(f"{r['slug']} is now {'hidden' if r['hidden'] else 'shown'}.")
    elif cmd == "list-short" and len(args) == 3:
        r = call("PUT", f"/admin/lists/{args[1]}", {"short": args[2]})
        print(f"{r['slug']}: short name {r['short'] or '(none)'}.")
    elif cmd == "by-backfill" and args[1:] in ([], ["--dry"]):
        # A page of the stored keys at a time (the Worker's limit), until the last.
        dry, cursor, added, groups, pages = len(args) == 2, "", [], set(), 0
        while True:
            q = "&".join(x for x in (f"cursor={urllib.parse.quote(cursor)}" if cursor else "", "dry=1" if dry else "") if x)
            r = call("POST", "/admin/by-backfill" + (f"?{q}" if q else ""))
            added += r["added"]; groups |= set(r["groups"]); pages += 1
            cursor = r["cursor"]
            if not cursor:
                break
        for a in added:
            print(f"{'would add' if dry else 'added'} {a['slug']} to /by/{a['gslug']}")
        print(f"{len(added)} list(s) {'would be ' if dry else ''}added; groups changed: {', '.join(sorted(groups)) or 'none'} ({pages} page(s)).")
    elif cmd == "list-delete" and len(args) in (2, 3):
        q = f"?moved={args[2]}" if len(args) == 3 else ""
        print(f"Deleted {call('DELETE', f'/admin/lists/{args[1]}{q}')['deleted']}{f', its address forwarding to {args[2]}' if q else ''}.")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
