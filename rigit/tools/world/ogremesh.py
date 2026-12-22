"""Writes Ogre meshes straight away (version 1.100), much quicker than going through XML."""
import struct, numpy as np
def chunk(id_, body): return struct.pack('<HI', id_, len(body)+6)+body
def write(path, subs):
    """subs: list of (material, positions n x 3, normals n x 3, colours n x 3 (0..1) or None, uvs n x 2, triangles m x 3)"""
    body = b'\x00'; lo = np.full(3, 1e9); hi = -lo
    for mat, P, Nn, Co, U, T in subs:
        n = len(P); T = np.asarray(T).ravel(); big = n > 65535; el = [('p', '<f4', 3), ('n', '<f4', 3)]+([('c', '<u4')] if Co is not None else [])+[('u', '<f4', 2)]; v = np.zeros(n, dtype=[(e[0], e[1], e[2]) if len(e) > 2 else (e[0], e[1]) for e in el]); v['p'] = P; v['n'] = Nn; v['u'] = U
        if Co is not None: c = np.clip(np.round(np.asarray(Co)*255), 0, 255).astype(np.uint32); v['c'] = 0xff000000 | (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]
        lo = np.minimum(lo, P.min(0)); hi = np.maximum(hi, P.max(0)); decl = b''; off = 0
        for name, typ, sem, size in [('p', 2, 1, 12), ('n', 2, 4, 12)]+([('c', 10, 5, 4)] if Co is not None else [])+[('u', 1, 7, 8)]: decl += chunk(0x5110, struct.pack('<5H', 0, typ, sem, off, 0)); off += size
        geo = struct.pack('<I', n)+chunk(0x5100, decl)+chunk(0x5200, struct.pack('<2H', 0, off)+chunk(0x5210, v.tobytes()))
        body += chunk(0x4000, mat.encode()+b'\n'+b'\x00'+struct.pack('<I?', len(T), big)+T.astype('<u4' if big else '<u2').tobytes()+chunk(0x5000, geo)+chunk(0x4010, struct.pack('<H', 4)))
    r = float(np.sqrt((np.maximum(np.abs(lo), np.abs(hi))**2).sum())); body += chunk(0x9000, struct.pack('<7f', *lo, *hi, r))
    open(path, 'wb').write(struct.pack('<H', 0x1000)+b'[MeshSerializer_v1.100]\n'+chunk(0x3000, body))
