"""Pixels per metre of every picture as it lies on the placed shapes, and triangles per shape.  Blender's python, no Blender needed.
   python measure.py [<set folder>]   default build/full. Reads only."""
import json, struct, sys, os, collections, numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); SRC = sys.argv[1] if len(sys.argv) > 1 else R + '/build/full'
D = json.load(open(SRC + '/plant.json'))
def png(f):
    b = open(f, 'rb').read()
    if b[:4] == b'\x89PNG': return struct.unpack('>II', b[16:24]) + ('png%d' % b[25],)
    i = 2                                                       # several .png files are really jpegs: Blender saves a packed picture as it was
    while not (0xC0 <= b[i + 1] <= 0xC2): i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    h, w = struct.unpack('>HH', b[i + 5:i + 9]); return w, h, 'JPEG q-table %d' % b[b.find(b'\xff\xdb') + 5]
def glb(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); return j, b[28 + n:]
T = {5121: ('<u1', 255), 5123: ('<u2', 65535), 5125: ('<u4', 1), 5126: ('<f4', 1)}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(j, d, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t, m = T[a['componentType']]; c = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    s = v.get('byteStride'); w = np.dtype(t).itemsize * c
    if s and s != w: x = np.ndarray((a['count'], c), t, d, o, (s, np.dtype(t).itemsize))
    else: x = np.frombuffer(d, t, a['count'] * c, o).reshape(-1, c)
    return x / m if a.get('normalized') else x
def main():
    J, d = glb(SRC + '/meshes.glb'); size = {n[:-4]: png(f'{SRC}/textures/{n}') for n in os.listdir(SRC + '/textures')}
    places = collections.defaultdict(list)
    for p in D['places']: places[p[1]].append((p[0], float(np.prod(np.abs(p[4]))) ** (1 / 3)))
    rows = []
    for m in J['meshes']:
        for pr in m['primitives']:
            mat = J['materials'][pr['material']]['name']; M = D['materials'][mat]
            if not (M['tex'] or M['normal']) or 'TEXCOORD_0' not in pr['attributes']:
                if M['tex']: rows.append((m['name'], mat, M['tex'], None, 0))
                continue
            P = acc(J, d, pr['attributes']['POSITION']).astype(float); U = acc(J, d, pr['attributes']['TEXCOORD_0']).astype(float); I = acc(J, d, pr['indices']).reshape(-1, 3).astype(int)
            a = P[I]; u = U[I] * np.array(M.get('tile', (1, 1)))
            e1, e2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; f1, f2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; A = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
            det = f1[:, 0] * f2[:, 1] - f1[:, 1] * f2[:, 0]; ok = (np.abs(det) > 1e-12) & (A > 1e-10)
            if not ok.any(): continue
            du = (e1 * f2[:, 1:2] - e2 * f1[:, 1:2])[ok] / det[ok, None]; dv = (e2 * f1[:, 0:1] - e1 * f2[:, 0:1])[ok] / det[ok, None]       # metres per 1 U, per 1 V
            for t in {M['tex'], M['normal']} - {None}:
                w, h = size[t][:2]; ppu = w / np.linalg.norm(du, axis=1); ppv = h / np.linalg.norm(dv, axis=1); q = np.sqrt(ppu * ppv); o = np.argsort(q); c = np.cumsum(A[ok][o]); med = q[o][np.searchsorted(c, c[-1] / 2)]
                rows.append((m['name'], mat, t, med / np.mean([s for _, s in places[m['name']]]), A[ok].sum() * sum(s * s for _, s in places[m['name']])))
    by = collections.defaultdict(list)
    for r in rows: by[r[2]].append(r)
    for t in sorted(size, key=lambda t: min((r[3] for r in by[t] if r[3]), default=0)):
        w, h, c = size[t]; print(f'\n{t} {w}x{h} {c}', '(normal)' if t in D['normals'] else '')
        agg = collections.defaultdict(list)
        for r in by[t]: agg[r[1]].append(r)
        for mat, L in agg.items():
            q = [r[3] for r in L if r[3]]; g = sorted({x for r in L for x, _ in places[r[0]]})
            if q: print(f'   {mat:28s} px/m {min(q):7.0f}..{max(q):7.0f}  area {sum(r[4] for r in L):8.1f} m2  shapes {len(L)} {g[:4]} {L[0][0][8:]}')
if __name__ == '__main__': main()
