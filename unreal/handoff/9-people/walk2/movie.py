"""frames to mp4. blender -b --factory-startup --python movie.py -- frame-folder out.mp4"""
import bpy, sys, os
d, o = sys.argv[sys.argv.index('--')+1:][:2]; sc = bpy.context.scene; fs = sorted(os.listdir(d)); e = sc.sequence_editor_create(); st = e.strips.new_image('v', d+'/'+fs[0], 1, 1); [st.elements.append(f) for f in fs[1:]]; st.frame_final_duration = len(fs)
sc.frame_start, sc.frame_end = 1, len(fs); r = sc.render; r.fps = 60; r.resolution_x, r.resolution_y, r.resolution_percentage = 1520, 540, 100; sc.view_settings.view_transform = 'Standard'
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'; r.filepath = o; bpy.ops.render.render(animation=True); print('MOVIE', os.path.getsize(o))
