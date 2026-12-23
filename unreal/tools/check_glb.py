import json, struct, sys, collections
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n])
plan = json.load(open(sys.argv[2]))
c = collections.Counter(); miss = []
for m in g['meshes']:
    want = plan['meshes'][m['name']]['colours']
    for p in m['primitives']:
        a = p['attributes'].get('COLOR_0'); t = g['accessors'][a]['type'] + str(g['accessors'][a]['componentType']) if a is not None else None
        c[(bool(want), t)] += 1
        if want and not t: miss.append(m['name'])
print('has colour / exported as', dict(c)); print('lost', miss[:20]); print('nodes', len(g['nodes']), 'materials', len(g['materials']))
