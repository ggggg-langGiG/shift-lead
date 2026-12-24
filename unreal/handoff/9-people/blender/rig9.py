"""A small copy of the maths in next/SLPeople.cpp, on the Blender skeleton: to make the jump clip and to look at the walk before Unreal does.
Blender: metres, front = -Y, left = +X, up = +Z."""
import bpy, math, os
from mathutils import Vector as V, Quaternion as Q, Matrix as M
HERE = os.path.dirname(os.path.abspath(__file__)); WHO = os.environ.get('WHO', 'lead').lower(); NAME = WHO.capitalize(); SRC = os.path.join(HERE, '..', 'src', WHO+'-source.blend')
FWD, LEFT, UP = V((0, -1, 0)), V((1, 0, 0)), V((0, 0, 1))
def load():
    global ar, B, REST, PAR, sc
    bpy.ops.wm.open_mainfile(filepath=SRC); sc = bpy.context.scene; ar = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    for t in ar.animation_data.nla_tracks: t.mute = True
    PAR = {b.name: b.parent.name if b.parent else None for b in ar.data.bones}
    REST = {b.name: ((b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()) for b in ar.data.bones}
    B = list(PAR); return ar
class Pose:
    """local transforms, parent first"""
    def __init__(s, l): s.l = l
    def copy(s): return Pose({k: m.copy() for k, m in s.l.items()})
    def cs(s, b):
        m = s.l[b]
        while PAR[b]: b = PAR[b]; m = s.l[b] @ m
        return m
    def pos(s, b): return s.cs(b).translation
    def turn(s, b, q):                               # turn a bone (and all below it) about its own joint, axes of the whole body
        p = s.cs(PAR[b]).to_quaternion() if PAR[b] else Q(); l = s.l[b]; n = p.inverted() @ q @ p @ l.to_quaternion(); s.l[b] = M.LocRotScale(l.translation, n, None)
    def face(s, b, q):                               # give a bone this whole-body rotation
        s.turn(b, q @ s.cs(b).to_quaternion().inverted())
    def shift(s, b, d): m = s.l[b].copy(); m.translation += d; s.l[b] = m     # Hips only: no parent
    def ik(s, a, b, c, t, reach=.998):               # thigh, shin, foot (or arm): puts the foot at t, knee stays on its own side
        A, K, C = s.pos(a), s.pos(b), s.pos(c); l1, l2 = (K-A).length, (C-K).length; d = t-A; L = min(max(d.length, abs(l1-l2)+.01), (l1+l2)*reach); d.normalize()
        o = (C-A).normalized(); k = K-A; k -= o*k.dot(o); k = o.rotation_difference(d) @ k
        k -= d*k.dot(d); k = k.normalized() if k.length > 1e-4 else FWD.copy(); x = (l1*l1-l2*l2+L*L)/(2*L); N = A+d*x+k*math.sqrt(max(0, l1*l1-x*x))
        foot = s.cs(c).to_quaternion(); s.turn(a, (K-A).rotation_difference(N-A)); s.turn(b, (s.pos(c)-s.pos(b)).rotation_difference(A+d*L-N)); s.face(c, foot)
    def show(s, frame=None):
        for b in B:
            pb = ar.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; m = REST[b].inverted() @ s.l[b]; q = m.to_quaternion()
            if frame is not None and b in LAST and LAST[b].dot(q) < 0: q.negate()
            LAST[b] = q; pb.rotation_quaternion = q; pb.location = m.translation
            if frame is not None:
                pb.keyframe_insert('rotation_quaternion', frame=frame)
                if b == 'Hips' or 'Vest' in b: pb.keyframe_insert('location', frame=frame)
LAST = {}
def sample(clip, u):
    for pb in ar.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)      # only Drive moves the vest bones: nothing of it may stay behind
    a = bpy.data.actions[clip]; ad = ar.animation_data; ad.action = a
    if a.slots: ad.action_slot = a.slots[0]
    f = a.frame_range[1]*u; sc.frame_set(int(f), subframe=f-int(f)); P = {b: ar.pose.bones[b].matrix.copy() for b in B}; ad.action = None
    return Pose({b: (P[PAR[b]].inverted() @ P[b]) if PAR[b] else P[b] for b in B})
def mix(a, b, w, only=None):
    o = {}
    for k in a.l:
        x = w if only is None or k in only else 0; o[k] = M.LocRotScale(a.l[k].translation.lerp(b.l[k].translation, x), a.l[k].to_quaternion().slerp(b.l[k].to_quaternion(), x), None)
    return Pose(o)
def rot(axis, deg): return Q(axis, math.radians(deg))
def stage(w=520, h=620):
    for lv in ('mid', 'lo'):
        o = bpy.data.objects.get(NAME+'_'+lv)
        if o: o.hide_render = True
    s = sc; s.render.engine = 'BLENDER_WORKBENCH'; s.display.shading.light = 'STUDIO'; s.display.shading.color_type = 'TEXTURE'; s.display.shading.show_shadows = True
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'PNG'
    bpy.ops.mesh.primitive_plane_add(size=12); bpy.context.object.color = (.5, .5, .5, 1); c = bpy.data.cameras.new('C'); c.type = 'ORTHO'; c.ortho_scale = 2.5; o = bpy.data.objects.new('C', c); sc.collection.objects.link(o); sc.camera = o
def cam(yaw, z=1.0, pitch=4):                         # 0 = from the front, 90 = from their left side, 180 = behind
    a, p = math.radians(yaw), math.radians(pitch); d = V((math.sin(a)*math.cos(p), -math.cos(a)*math.cos(p), math.sin(p))); o = sc.camera; o.location = V((0, 0, z))+d*6; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
def shoot(path): sc.render.filepath = path; bpy.ops.render.render(write_still=True)
def sheet(files, cols, out):                          # one picture out of many
    import numpy as np
    A = []
    for f in files: i = bpy.data.images.load(f); w, h = i.size; a = np.empty(w*h*4, 'f'); i.pixels.foreach_get(a); A.append(a.reshape(h, w, 4)[::-1]); bpy.data.images.remove(i)
    while len(A) % cols: A.append(A[0]*0+1)
    g = np.vstack([np.hstack(A[k:k+cols]) for k in range(0, len(A), cols)]); i = bpy.data.images.new('sheet', g.shape[1], g.shape[0]); i.pixels.foreach_set(g[::-1].ravel()); i.filepath_raw = out; i.file_format = 'PNG'; i.save()
