"""blanks this machine's folder names out of the saved .blend (Blender stores the save path), then opens it again to check"""
import zstandard as z, re, io, bpy, os
p = os.path.abspath('../out/sedan-source.blend'); b = z.ZstdDecompressor().stream_reader(io.BytesIO(open(p, 'rb').read()), read_across_frames=True).read()
r = re.compile(('/(?:t' + 'mp|ho' + 'me|ro' + 'ot)/[\\x20-\\x7e]*').encode()); print('found', set(r.findall(b)))
b = r.sub(lambda m: b'\0' * len(m.group()), b); open(p, 'wb').write(z.ZstdCompressor(level=12).compress(b))
bpy.ops.wm.open_mainfile(filepath=p); print('reopened', len(bpy.data.objects), 'objects', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), os.path.getsize(p) / 1e6, 'MB', all(len(m.uv_layers) for m in bpy.data.meshes), sorted(m.name for m in bpy.data.materials)[:40])
