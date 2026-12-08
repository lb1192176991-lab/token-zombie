#!/usr/bin/env python3
"""Master ledger: status of every requested item, computed from repo evidence only.
Usage: tzledger.py [--md] [--json] [--sync] [--only STATUS]  (--sync records file hashes; later changes show as STALE)   exit 1 if any non-owner item has no evidence.
Statuses: NOT STARTED / BUILT (built checks pass) / MERGED (built + files committed, clean) / OWNER-ONLY.
WIRED column: Y if every 'wired' check passes, N if some fail, - if the item has none (cannot be proven wired)."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import glob, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "catalog", "ledger.json")
LOCK = os.path.join(ROOT, "catalog", "ledger.lock.json")  # item id -> hash of the files its checks cover, at the last --sync


def git(*a):
    r = subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


TRACKED = set(git("ls-files").split("\n"))
DIRTY = {l[3:].strip().strip('"') for l in git("status", "--porcelain").split("\n") if l}


def files_for(p):
    """Resolve 'a|b' alternatives and globs to repo-relative files; dirs searched recursively (not third_party)."""
    out = []
    for alt in p.split("|"):
        for m in glob.glob(os.path.join(ROOT, alt)):
            if os.path.isdir(m):
                for dp, dn, fn in os.walk(m):
                    dn[:] = [d for d in dn if d not in ("third_party", "__pycache__", ".git", "node_modules")]
                    out += [os.path.relpath(os.path.join(dp, f), ROOT) for f in fn]
            else:
                out.append(os.path.relpath(m, ROOT))
    return sorted(set(out))


def read(f):
    try:
        with open(os.path.join(ROOT, f), errors="replace", encoding='utf-8') as h:
            return h.read()
    except OSError:
        return ""


def run_check(c):
    """Return (ok, files_used)."""
    t = c["t"]
    if t == "absent":
        return not files_for(c["p"]), []
    if t == "cmd":
        try:
            return subprocess.run(c["c"], cwd=ROOT, capture_output=True, timeout=30).returncode == 0, []
        except Exception:
            return False, []
    fs = files_for(c["p"])
    if t == "file":
        return bool(fs), fs
    if t == "pysyntax":
        try:
            for f in fs:
                compile(read(f), f, "exec")
            return bool(fs), fs
        except Exception:
            return False, fs
    if t == "grep":
        rx = re.compile(c["re"])
        hit = [f for f in fs if rx.search(read(f))]
        return bool(hit), hit
    if t == "count":
        rx = re.compile(c["re"])
        n = sum(len(rx.findall(read(f))) for f in fs)
        return n >= c.get("min", 1), fs
    return False, []


def evaluate(it):
    built, wired, files = [], [], set()
    for c in it["check"]:
        ok, fs = run_check(c)
        (wired if c.get("lvl") == "wired" else built).append(ok)
        if ok and c["t"] in ("file", "grep", "pysyntax", "count"):
            files.update(fs)
    if it["kind"] == "owner-only":
        st = "OWNER-ONLY"
    elif not built or not all(built):
        st = "BUILT" if any(built) else "NOT STARTED"
        if st == "BUILT":
            st = "PARTIAL"
    elif all(f in TRACKED and f not in DIRTY for f in files):
        st = "MERGED"
    else:
        st = "BUILT"
    w = "-" if not wired else ("Y" if all(wired) else "N")
    return st, w, (all(built) if built else False)


def _tracked():
    """Repo files git tracks ("/"-separated), or None without git: a proof covers the repo, not local untracked notes."""
    try:
        r = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, timeout=30)
        return set(r.stdout.decode("utf-8", "replace").split("\0")) - {""} if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def item_hash(it, tracked=None):
    fs = set()
    for c in it["check"]:
        if c["t"] in ("file", "grep", "pysyntax", "count"):
            fs.update(f for f in files_for(c["p"]) if not f.startswith("handoffs/") and f != "catalog/ledger.lock.json")  # handoffs change every session
    if tracked is not None:
        fs = {f for f in fs if f.replace(os.sep, "/") in tracked}
    h = hashlib.sha256()
    for f in sorted(fs):
        h.update(f.replace(os.sep, "/").encode() + b"\0" + read(f).encode(errors="replace"))  # "/" so Windows paths hash the same; read() already maps CRLF to LF
    return h.hexdigest()[:16] if fs else ""


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    items = json.load(open(LEDGER, encoding='utf-8'))["items"]
    rows = [(i, *evaluate(i)) for i in items]
    if "--sync" in a:  # owner has read the changes and re-checked: record what each proof now covers
        tr = _tracked(); json.dump({i["id"]: item_hash(i, tr) for i in items}, open(LOCK, "w", encoding='utf-8'), indent=0, sort_keys=True)
        print("synced", LOCK)
        return 0
    try:
        lock = json.load(open(LOCK, encoding='utf-8'))
    except (OSError, ValueError):
        lock = {}
    tr = _tracked()
    stale = [r[0]["id"] for r in rows if r[1] in ("BUILT", "MERGED") and r[0]["id"] in lock and lock[r[0]["id"]] != item_hash(r[0], tr)]
    counts = {}
    for _, st, _, _ in rows:
        counts[st] = counts.get(st, 0) + 1
    nowired = [r for r in rows if r[2] != "Y" and r[1] != "OWNER-ONLY"]
    noevid = [r for r in rows if r[1] in ("NOT STARTED", "PARTIAL")]
    lines = ["| id | kind | status | wired | requirement |", "|---|---|---|---|---|"]
    for i, st, w, _ in rows:
        lines.append(f"| {i['id']} | {i['kind']} | {st} | {w} | {i['requirement'][:90]} |")
    summ = ["counts: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) + f", total={len(rows)}",
            f"wired Y={sum(r[2]=='Y' for r in rows)} N={sum(r[2]=='N' for r in rows)} none={sum(r[2]=='-' for r in rows)}",
            f"NOT WIRED (not proven wired): {len(nowired)}", f"NO/PARTIAL EVIDENCE: {len(noevid)}",
            f"STALE (covered files changed since last --sync): {len(stale)}" + (": " + ", ".join(stale) if stale else "")]
    if "--json" in a:
        print(json.dumps([{"id": i["id"], "status": st, "wired": w} for i, st, w, _ in rows])); return
    only = a[a.index("--only") + 1] if "--only" in a else None
    shown = [l for l, r in zip(lines[2:], rows) if r[1] == only] if only else lines[2:]
    body = "\n".join(lines[:2] + shown)
    tail = "\n".join(summ + ["", "No/partial evidence: " + (", ".join(r[0]["id"] for r in noevid) or "none"),
                             "", "Not WIRED: " + (", ".join(r[0]["id"] for r in nowired) or "none")])
    if "--md" in a:
        out = os.path.join(ROOT, "docs", "ledger", "MASTER-LEDGER.md")
        with open(out, "w", encoding='utf-8') as h:
            h.write("# MASTER LEDGER (generated by bin/tzledger.py; do not edit)\n\n" + "\n".join(summ) + "\n\n" + body
                    + "\n\n## No/partial evidence\n" + ("\n".join("- " + r[0]["id"] + ": " + r[0]["requirement"] for r in noevid) or "none")
                    + "\n\n## Not WIRED\n" + ("\n".join("- " + r[0]["id"] for r in nowired) or "none") + "\n")
        print("wrote", out)
    else:
        print(body + "\n\n" + tail)
    if "--md" in a:
        print("\n".join(summ))
    sys.exit(1 if noevid else 0)


if __name__ == "__main__":
    sys.exit(main())
