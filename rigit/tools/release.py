#!/usr/bin/env python3
"""Major releases and hotfixes. Used by .github/workflows/windows.yml.

rigit/VERSION says which major release we are on: "0.1". Raise it for a major release; while it stays the same every release is a
hotfix: 0.1, 0.1.1, 0.1.2 ... A major release comes as the whole installer. A hotfix has that too, for new players, and also a small
installer with only what changed since the major release; the game picks the small one when it fits (source/main/GameUpdater.cpp).

  release.py plan  <old manifest>                                 prints  version=, major=, kind=
  release.py split <old manifest> <dist> <out> <manifest>  puts what changed into <out>, writes the new manifest
The manifest lists what the major release was made of, and everything any hotfix since has touched: hotfixes are always
made against the major release, so it doesn't matter which of them a player has."""
import hashlib, io, json, os, shutil, sys, zipfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(HERE, "tools"))
from make_pak import EPOCH
PAK, FIX = "rigit.pak", "hotfix.pak"

def old_one(path):
    try: return json.load(open(path))
    except Exception: return None
def plan(old):
    major = open(os.path.join(HERE, "VERSION")).read().strip()
    if old and old.get("major") == major: n = old["hotfix"]+1; return dict(kind="hotfix", version="%s.%d" % (major, n), hotfix=n, major=major)
    return dict(kind="major", version=major, hotfix=0, major=major)
def digest(b): return hashlib.sha256(b).hexdigest()[:24]
def inside(b):
    """What is in an archive, however it was compressed"""
    with zipfile.ZipFile(io.BytesIO(b)) as z: return digest("".join(n+digest(z.read(n)) for n in sorted(z.namelist())).encode())
def files_of(dist):
    o = {}
    for root, _, fs in os.walk(dist):
        for f in fs:
            p = os.path.join(root, f); r = os.path.relpath(p, dist).replace(os.sep, "/")
            if r not in (PAK, FIX): o[r] = digest(open(p, "rb").read())
    return o
def split(old, dist, out, manifest):
    p = plan(old); F = files_of(dist)
    with zipfile.ZipFile(os.path.join(dist, PAK)) as z:
        said = z.read("version.txt").decode().strip(); assert said == p["major"], "rigit.pak says %s, not %s" % (said, p["major"])
        A = {n: inside(z.read(n)) for n in z.namelist() if n.endswith(".zip")}
        if p["kind"] == "major": new = dict(files=F, archives=A, files_touched=[], archives_touched=[])
        else:
            new = dict(old); new["files_touched"] = sorted(set(old["files_touched"]) | {f for f, h in F.items() if old["files"].get(f) != h}); new["archives_touched"] = sorted(set(old["archives_touched"]) | {a for a, h in A.items() if old["archives"].get(a) != h})
            shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
            for f in new["files_touched"]:
                if f in F: os.makedirs(os.path.dirname(os.path.join(out, f)) or out, exist_ok=True); shutil.copy2(os.path.join(dist, f), os.path.join(out, f))
            with zipfile.ZipFile(os.path.join(out, FIX), "w", zipfile.ZIP_STORED) as x:
                x.writestr(zipfile.ZipInfo("version.txt", EPOCH), p["major"])
                for a in new["archives_touched"]:
                    if a in A: x.writestr(zipfile.ZipInfo(a, EPOCH), z.read(a))
    new.update(major=p["major"], hotfix=p["hotfix"], version=p["version"]); json.dump(new, open(manifest, "w"), indent=0)
    whole = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(dist) for f in fs)
    if p["kind"] == "hotfix":
        part = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs); print("hotfix %s: %.1f of %.1f MB; %d files, %d archives: %s" % (p["version"], part/1e6, whole/1e6, len(new["files_touched"]), len(new["archives_touched"]), ", ".join(new["archives_touched"])))
        if part > whole*.6: shutil.rmtree(out); print("nearly everything changed, no small installer")
    else: print("major release %s, %.1f MB" % (p["version"], whole/1e6))
if __name__ == "__main__":
    old = old_one(sys.argv[2])
    if sys.argv[1] == "plan":
        for k, v in plan(old).items(): print("%s=%s" % (k, "" if v is None else v))
    else: split(old, *sys.argv[3:6])
