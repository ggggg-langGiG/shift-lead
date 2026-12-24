"""plain_glb.py in.glb out.glb   the same model without its pictures: Unreal refuses a GLB that insists on WebP, and the pictures come in as PNG anyway. Material names stay."""
import json, struct, sys
b = open(sys.argv[1], 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); rest = b[20 + n:]
for k in ('images', 'textures', 'samplers'): g.pop(k, None)
def strip(o):
    if isinstance(o, dict):
        for k in [k for k in o if k.endswith('Texture')]: del o[k]
        for v in o.values(): strip(v)
for m in g.get('materials', []): strip(m)
for k in ('extensionsRequired', 'extensionsUsed'):
    left = [e for e in g.get(k, []) if 'texture' not in e]
    if left: g[k] = left
    else: g.pop(k, None)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
open(sys.argv[2], 'wb').write(struct.pack('<III', 0x46546C67, 2, 20 + len(j) + len(rest)) + struct.pack('<II', len(j), 0x4E4F534A) + j + rest)
print('PLAIN', sys.argv[2], 'extensions', g.get('extensionsRequired', []))
