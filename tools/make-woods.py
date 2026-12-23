"""Packs the woods' models for the browser game: blender/landscape/trees.glb + ground.glb -> models/woods.glb.js
(window.WOODS_GLB_B64, read by js/woods.js). Only what the game draws: every tree, juniper, rock and grass tuft at each
distance, and the forest floor, lawn and far tree line pictures (as small planes: the game makes those meshes itself).
Normals and colours are stored in one byte each. Plain Python, no Blender:   python tools/make-woods.py"""
import base64, json, os, struct
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, '..', 'blender', 'landscape')
KIND = ('pine-', 'spruce', 'sapling', 'bush-', 'rock-', 'grass-short', 'grass-tall', 'grass-dry', 'grass-patch')
PICT = {'forest-floor': 'ForestFloor', 'grass-field': 'Grass', 'treeline-ring-near': 'TreeLine'}      # only their pictures
out = dict(asset={'version': '2.0', 'generator': 'make-woods.py'}, scene=0, scenes=[{'nodes': []}], nodes=[], meshes=[], accessors=[], bufferViews=[],
           materials=[], textures=[], images=[], samplers=[], extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization']); blob = bytearray()

def view(data, **k):
    while len(blob) % 4: blob.append(0)
    out['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data), **k)); blob.extend(data); return len(out['bufferViews'])-1
def acc(data, ct, ty, n, norm=False, mm=None, **k):
    a = dict(bufferView=view(data, **k), componentType=ct, type=ty, count=n)
    if norm: a['normalized'] = True
    if mm: a['min'], a['max'] = mm
    out['accessors'].append(a); return len(out['accessors'])-1

for f in ('trees', 'ground'):
    raw = open(os.path.join(SRC, f+'.glb'), 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; j = json.loads(raw[20:20+n]); bin_ = raw[28+n:]; mats = {}
    def rd(i, fmt, size):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); return struct.unpack('<%d%s' % (a['count']*size, fmt), bin_[o:o+a['count']*size*struct.calcsize(fmt)]), a
    def tex(t):
        q = j['textures'][t]; im = j['images'][q['source']]; v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); name = im['name']
        for i, x in enumerate(out['images']):
            if x['name'] == name: return i
        out['images'].append(dict(name=name, mimeType=im['mimeType'], bufferView=view(bin_[o:o+v['byteLength']]))); out['samplers'].append(dict(j['samplers'][q['sampler']]) if 'sampler' in q else {}); out['textures'].append(dict(sampler=len(out['samplers'])-1, source=len(out['images'])-1)); return len(out['textures'])-1
    def mat(i):
        if i not in mats:
            m = json.loads(json.dumps(j['materials'][i])); m.pop('extensions', None); p = m['pbrMetallicRoughness']
            if 'baseColorTexture' in p: p['baseColorTexture']['index'] = tex(p['baseColorTexture']['index'])
            if 'normalTexture' in m: m['normalTexture']['index'] = tex(m['normalTexture']['index'])
            out['materials'].append(m); mats[i] = len(out['materials'])-1
        return mats[i]
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        name = nd['name']; pr = []
        if not (name in PICT or (name.startswith(KIND) and name.endswith(('_near', '_mid', '_far')))): continue
        for p in j['meshes'][nd['mesh']]['primitives']:
            if name in PICT:      # one tiny triangle that carries the picture
                pr.append(dict(material=mat(p['material']), attributes=dict(POSITION=acc(struct.pack('<9f', 0, 0, 0, 1, 0, 0, 0, 1, 0), 5126, 'VEC3', 3, mm=([0, 0, 0], [1, 1, 0])), TEXCOORD_0=acc(struct.pack('<6f', 0, 0, 1, 0, 0, 1), 5126, 'VEC2', 3)))); continue
            A = p['attributes']; pos, a = rd(A['POSITION'], 'f', 3); c = a['count']; nor, _ = rd(A['NORMAL'], 'f', 3)
            pos = [round(x*1024)/1024 for x in pos]; at = dict(POSITION=acc(struct.pack('<%df' % len(pos), *pos), 5126, 'VEC3', c, mm=([min(pos[i::3]) for i in range(3)], [max(pos[i::3]) for i in range(3)])))
            at['NORMAL'] = acc(b''.join(struct.pack('<4b', *(max(-127, min(127, round(x*127))) for x in nor[i*3:i*3+3]), 0) for i in range(c)), 5120, 'VEC3', c, True, byteStride=4)
            if 'TEXCOORD_0' in A: uv, _ = rd(A['TEXCOORD_0'], 'f', 2); at['TEXCOORD_0'] = acc(struct.pack('<%df' % len(uv), *(round(x*8192)/8192 for x in uv)), 5126, 'VEC2', c)
            if 'COLOR_0' in A: col, _ = rd(A['COLOR_0'], 'H', 4); at['COLOR_0'] = acc(bytes(min(255, round(x/257)) for x in col), 5121, 'VEC4', c, True)
            ix, a = rd(p['indices'], 'H', 1); pr.append(dict(material=mat(p['material']), attributes=at, indices=acc(struct.pack('<%dH' % len(ix), *ix), 5123, 'SCALAR', len(ix))))
        out['meshes'].append(dict(name=name, primitives=pr)); out['nodes'].append(dict(name=name, mesh=len(out['meshes'])-1)); out['scenes'][0]['nodes'].append(len(out['nodes'])-1)
while len(blob) % 4: blob.append(0)
out['buffers'] = [dict(byteLength=len(blob))]; s = json.dumps(out, separators=(',', ':')).encode(); s += b' '*(-len(s) % 4)
glb = struct.pack('<III', 0x46546C67, 2, 28+len(s)+len(blob))+struct.pack('<II', len(s), 0x4E4F534A)+s+struct.pack('<II', len(blob), 0x004E4942)+bytes(blob)
dst = os.path.join(HERE, '..', 'models', 'woods.glb.js'); open(dst, 'w').write('window.WOODS_GLB_B64="'+base64.b64encode(glb).decode()+'"\n')
print('models/woods.glb.js', os.path.getsize(dst)//1000, 'kB;', len(out['nodes']), 'models,', len(out['images']), 'pictures')
