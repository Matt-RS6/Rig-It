#!/usr/bin/env python3
"""Packs everything the game needs into one file.
Usage: make_pak.py <built resources folder> <output rigit.pak>"""
import io, os, sys, zipfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPOCH = (2026, 1, 1, 0, 0, 0)  # fixed dates, so identical content gives an identical file

def pack(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, EPOCH); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, files[name])
    return buf.getvalue()

def folder(path):  # files directly in the folder, not deeper
    return {f: open(os.path.join(path, f), "rb").read() for f in os.listdir(path) if os.path.isfile(os.path.join(path, f))}

def main(resources, out):
    parts = {}
    for f in os.listdir(resources):
        if f.endswith(".zip") and f not in ("managed_materials.zip", "wallpapers.zip", "scripts.zip"):
            parts["resources/" + f] = open(os.path.join(resources, f), "rb").read()
    parts["resources/wallpapers.zip"] = pack(folder(os.path.join(HERE, "wallpapers")))
    with zipfile.ZipFile(os.path.join(resources, "scripts.zip")) as z:
        scripts = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    scripts = {n: d for n, d in scripts.items() if not n.startswith(("example_", "demo_"))}
    scripts.update(folder(os.path.join(HERE, "scripts")))
    parts["resources/scripts.zip"] = pack(scripts)
    mm = os.path.join(resources, "managed_materials")
    for root, _, _ in os.walk(mm):
        rel = os.path.relpath(root, mm).replace(os.sep, "_")
        files = folder(root)
        if files:
            parts["resources/managed_materials" + ("" if rel == "." else "_" + rel) + ".zip"] = pack(files)
    parts["resources/rigit_items.zip"] = pack(folder(os.path.join(HERE, "items")))
    content = os.path.join(HERE, "content")
    for name in sorted(os.listdir(content)):
        parts["content/" + name + ".zip"] = pack(folder(os.path.join(content, name)))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for name in sorted(parts):
            z.writestr(zipfile.ZipInfo(name, EPOCH), parts[name])
    print("%s: %d archives, %.1f MB" % (out, len(parts), os.path.getsize(out) / 1e6))

if __name__ == "__main__":
    main(*sys.argv[1:3])
