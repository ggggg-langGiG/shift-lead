"""python put_clips.py person-hi.glb person-walkrun.json out.glb    puts the new Walk and Run into any hi file with the same skeleton (also one with a new face); nothing else in it changes."""
import json, struct, sys, os
b = open(sys.argv[1], 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20+n]); m = struct.unpack_from('<I', b, 20+n)[0]; data = bytearray(b[28+n:28+n+m]); C = json.load(open(sys.argv[2])); node = {g['nodes'][j]['name']: j for j in g['skins'][0]['joints']}
if set(node) != set(C['bones']): sys.exit('not the same bones')
def add(rows, kind):
    while len(data) % 4: data.append(0)
    flat = [x for r in rows for x in (r if isinstance(r, list) else [r])]; g['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=4*len(flat))); data.extend(struct.pack(f'<{len(flat)}f', *flat)); a = dict(bufferView=len(g['bufferViews'])-1, componentType=5126, count=len(rows), type=kind)
    if kind == 'SCALAR': a.update(min=[struct.unpack('<f', struct.pack('<f', min(rows)))[0]], max=[struct.unpack('<f', struct.pack('<f', max(rows)))[0]])
    g['accessors'].append(a); return len(g['accessors'])-1
for a in g['animations']:
    c = C['clips'].get(a['name'])
    if not c: continue
    t = add(c['time'], 'SCALAR'); a['channels'], a['samplers'] = [], []
    for path, kind in (('translation', 'VEC3'), ('rotation', 'VEC4')):
        for bone, rows in c[path].items(): a['samplers'].append(dict(input=t, output=add(rows, kind), interpolation='LINEAR')); a['channels'].append(dict(sampler=len(a['samplers'])-1, target=dict(node=node[bone], path=path)))
while len(data) % 4: data.append(0)
g['buffers'][0]['byteLength'] = len(data); j = json.dumps(g, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
open(sys.argv[3], 'wb').write(struct.pack('<III', 0x46546C67, 2, 28+len(j)+len(data))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(data), 0x004E4942)+bytes(data)); print('PUT', [a['name'] for a in g['animations']], sys.argv[3], os.path.getsize(sys.argv[3]))
