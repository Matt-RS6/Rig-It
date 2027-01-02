"""Builds the bikes: models -> meshes and truck files.   python3 rigit/tools/bike/export.py [skeeter ...]"""
import os, sys, math, shutil, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import bpy, shapes, build_bike as BB
import model as M, importlib.util
X = importlib.util.module_from_spec(q := importlib.util.spec_from_file_location('truck_export', os.path.join(HERE, '..', 'truck', 'export.py'))); q.loader.exec_module(X)
def main(names):
    X.PFX = BB.PFX; PK = os.path.join(HERE, '..', '..', 'content', 'pickup')
    for n in names:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        B = importlib.import_module(n); P = B.build(); T = 0; X.palette(os.path.join(BB.OUT, 'bike_palette.png'))
        for p, obs in P.items(): T += X.write(os.path.join(BB.OUT, f'{BB.PFX}{n}_{p}.mesh'), X.gather(obs, (lambda q: (-q[2], q[1], q[0])) if p[:4] == 'rim_' else None)) or 0
        for p in P: assert p[:4] == 'rim_' or p in B.ON, p
        BB.write(n); print(n, len(P), 'parts', T, 'triangles')
if __name__ == '__main__': main(sys.argv[1:] or list(BB.BIKES))
