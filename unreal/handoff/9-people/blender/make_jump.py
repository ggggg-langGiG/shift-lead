"""Makes the Jump clip on the lead's own skeleton and writes ../next/A_Lead_Jump.glb and ../A_Lead_Jump.glb (armature, low shape, one clip).
blender -b --python make_jump.py -- [folder for the single pictures; the strip goes to jump-new.png]
0 to .70 s in the air (.35 = top), .70 touches the floor, 1.00 back in Idle. In place: the game moves the body."""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from rig9 import *; import rig9, shutil, jump_hem
if not getattr(rig9, 'ar', None): load()
ar = rig9.ar; sc = rig9.sc; IDLE = sample('Idle', 0); jump_hem.learn(); HEM = .7; T = 1.0; N = 30
# time: hips up/down, hips fwd, lean, [left foot fwd, up, toe down], [right foot ...], arm swing fwd L, R, elbow bend, arms out
K = [(0.00, .00, .00,  2, (.00, .00,  6), (.00, .00,  6),  3,  3,  6,  2),
     (0.09, .03, .02,  3, (-.04, .06, 38), (-.10, .08, 44), 28, 20, 34,  6),
     (0.24, .02, .00,  9, (-.20, .22, 40), (.12, .27, 14), 34, 14, 56, 12),
     (0.38, .00, .00, 10, (-.16, .24, 34), (.15, .25,  6), 28, 16, 52, 16),
     (0.54, .00, .00,  6, (.00, .11, 12), (.13, .10, -4), 16, 14, 38, 17),
     (0.70, .00, .00,  5, (.02, .00,  6), (.05, .00,  2),   8,  8, 28, 14),
     (0.80, -.17, -.03, 19, (.02, .00,  0), (.05, .00,  0), 2,  4, 36, 11),
     (0.90, -.09, -.015, 10, (.01, .00, 0), (.025, .00, 0), 3,  3, 18,  5),
     (1.00, .00, .00,  0, (.00, .00,  0), (.00, .00,  0),  0,  0,  0,  0)]
flat = lambda k: [k[1], k[2], k[3], *k[4], *k[5], *k[6:]]
def at(t):                                           # smooth curve through the keys (slopes from the neighbours)
    X = [k[0] for k in K]; Y = [flat(k) for k in K]; i = max(0, min(len(X)-2, sum(x <= t for x in X)-1)); h = X[i+1]-X[i]; u = (t-X[i])/h; o = []
    for c in range(len(Y[0])):
        def slope(j):
            if j in (0, len(X)-1): return 0
            a, b = (Y[j][c]-Y[j-1][c])/(X[j]-X[j-1]), (Y[j+1][c]-Y[j][c])/(X[j+1]-X[j]); return 0 if a*b <= 0 else 2*a*b/(a+b)
        o.append(Y[i][c]*(1+2*u)*(1-u)**2+slope(i)*h*u*(1-u)**2+Y[i+1][c]*u*u*(3-2*u)+slope(i+1)*h*u*u*(u-1))
    return o
def pose(t):
    hz, hy, lean, lf, lu, lt, rf, ru, rt, al, arr, el, out = at(t); p = IDLE.copy(); F = {s: (p.pos(s+'Foot'), p.cs(s+'Foot').to_quaternion()) for s in ('Left', 'Right')}
    p.shift('Hips', UP*hz+FWD*hy)
    for b, k in (('Spine', .4), ('Spine1', .35), ('Spine2', .25)): p.turn(b, rot(LEFT, lean*k))        # + leans forward
    p.turn('Neck', rot(LEFT, -lean*.6))
    for s, f, u, d in (('Left', lf, lu, lt), ('Right', rf, ru, rt)):
        o, q = F[s]; ball = p.l[s+'ToeBase'].translation; toe = o+q@ball; q2 = rot(LEFT, d)@q                # toes down pivots on the ball of the foot, so the toes stay out of the floor
        p.face(s+'Foot', q2); p.ik(s+'UpLeg', s+'Leg', s+'Foot', toe-q2@ball+FWD*f+UP*u); p.turn(s+'ToeBase', rot(LEFT, -d*.5 if u < .05 else 0))
    for s, a, sg in (('Left', al, 1), ('Right', arr, -1)):
        p.turn(s+'Arm', rot(FWD, out*sg)@rot(LEFT, -a)); p.turn(s+'ForeArm', rot(LEFT, -el))
    for b, v in jump_hem.guess(p, IDLE).items(): jump_hem.put(p, b, v*HEM)      # .7 of what the run does: clear of the thighs on all three levels
    return p
if __name__ == '__main__':
    P = [pose(i/N*T) for i in range(N+1)]
    act = bpy.data.actions.new('Jump'); ar.animation_data.action = act
    for i, p in enumerate(P): p.show(i)
    low = min(min(p.pos(s+'ToeBase').z for s in ('Left', 'Right')) for p in P); print('JUMP toe joint lowest', round(low, 3), 'rest', round(IDLE.pos('LeftToeBase').z, 3))
    v = max((P[i+1].pos(b)-P[i].pos(b)).length*30 for i in range(N) for b in ('LeftFoot', 'RightFoot', 'LeftHand', 'RightHand', 'Head')); print('JUMP fastest joint m/s', round(v, 2))
    e = max((P[-1].pos(b)-IDLE.pos(b)).length for b in rig9.B); print('JUMP ends in idle, off by', round(e, 5))
    tr = ar.animation_data.nla_tracks; [tr.remove(t) for t in list(tr)]; t = tr.new(); t.name = 'Jump'; s = t.strips.new('Jump', 0, act); s.name = 'Jump'; ar.animation_data.action = None
    ar.name = rig9.NAME; bpy.ops.object.select_all(action='DESELECT'); lo = bpy.data.objects[rig9.NAME+'_lo']; lo.hide_set(False); ar.select_set(True); lo.select_set(True)
    keep = list(lo.data.materials); lo.data.materials.clear()                                                   # a clip file: no pictures in it
    OUT = os.path.join(HERE, '..', 'next', f'A_{rig9.NAME}_Jump.glb')
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_influence_nb=4, export_all_influences=False, export_morph=False, export_optimize_animation_size=True, export_def_bones=False, export_rest_position_armature=True, export_extras=False, export_cameras=False, export_lights=False)
    shutil.copyfile(OUT, os.path.join(HERE, '..', f'A_{rig9.NAME}_Jump.glb'))
    if '--' in sys.argv:
        out = sys.argv[sys.argv.index('--')+1]; stage(); sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.use_nodes = False; sc.world.color = (.35, .37, .4); sc.display.shadow_focus = .5; sc.display.shading.shadow_intensity = .25; sc.view_settings.exposure = 1; fs = []; t.mute = True
        for m in keep: lo.data.materials.append(m)
        for yaw in (90, 20, 205):
            cam(yaw)
            for tt in (0, .09, .24, .38, .54, .70, .80, .90, 1.0):
                U = min(1, tt/.7); up = 1.225*4*U*(1-U)*.45/1.257 if tt < .7 else 0; ar.location.z = up          # less than the real height, to fit the picture
                pose(tt).show(); f = f'{out}/j_{yaw}_{tt}.png'; shoot(f); fs.append(f)
        sheet(fs, 9, os.path.join(HERE, 'jump-new.png'))
