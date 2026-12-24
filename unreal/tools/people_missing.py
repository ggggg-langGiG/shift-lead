"""A picture that is not packed in <who>-source.blend, or is packed there under the wrong name (the crew's blue vest holds the green one), is taken from <who>-hi.glb instead (1024 in place of 2048). python tools/people_missing.py src/lead-hi.glb tex"""
import json, os, struct, sys
f, out = sys.argv[1:3]; d = open(f, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; g = json.loads(d[20:20 + n])
for i in g['images']:
    p = f"{out}/{i['name'].split('.')[0]}"
    twin = p + '-green.png'
    if os.path.exists(p + '.png') and os.path.exists(twin) and open(p + '.png', 'rb').read() == open(twin, 'rb').read(): os.remove(p + '.png'); print('THE .blend HAS THE GREEN VEST UNDER THE BLUE NAME')
    if os.path.exists(p + '.png'): continue
    v = g['bufferViews'][i['bufferView']]; o = 28 + n + v.get('byteOffset', 0); e = {'image/jpeg': '.jpg', 'image/png': '.png'}[i['mimeType']]
    open(p + e, 'wb').write(d[o:o + v['byteLength']]); print('TAKEN FROM THE GLB:', os.path.basename(p + e))
