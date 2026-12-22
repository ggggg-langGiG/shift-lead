"""Bottle rack geometry. All sizes are written in the GAME's frame (x across, y up, z depth; front = -z, origin on the
floor in the middle, as rackShellG in js/scene.js) and turned to Blender's Z-up when the mesh is made."""
import bpy, math
from mathutils import Vector as V

# --- the game's numbers (js/scene.js)
HOLE = .35; Y0 = .152 + HOLE/2; W = 4*HOLE + .06; D = 1.1; H = .152 + 5*HOLE + .018
PITCH = H + .02                       # stacking pitch (whLevelY, buildRackStacks)
FRONT_Z, BACK_Z = -.365, .27          # jug middles
PX, PW, PY0, PY1 = .34, .36, .02, .10 # fork pockets: middle +-x, width, bottom, top
HW, HD = W/2, D/2                     # .73, .55
POST = .06; SIDE = .715               # corner posts; outer face of the side walls
CELLS = [((c-1.5)*HOLE, Y0+r*HOLE) for r in range(5) for c in range(4)]
SHELF = [.152+k*HOLE for k in range(6)]
ZW = HD - .006                        # the face web sits 6 mm behind the rims
BORE = .1405                          # jugs are .1386 in radius
BASE, WEAR, DEEP = .55, 1.0, .38       # vertex tint: body, scuffed edges, inside

class Geo:
    def __init__(s): s.v = {}; s.vl = []; s.f = []; s.n = []; s.c = []
    def vi(s, p):
        k = tuple(round(a, 6) for a in p)
        if k not in s.v: s.v[k] = len(s.vl); s.vl.append((k[0], -k[2], k[1]))
        return s.v[k]
    def face(s, P, N, C=BASE):
        """P corners; N one normal or one per corner; C tint, one or per corner. Winding is set from the normal."""
        P = [V(p) for p in P]
        N = [V(n).normalized() for n in N] if hasattr(N[0], '__len__') else [V(N).normalized()]*len(P)
        C = list(C) if hasattr(C, '__len__') else [C]*len(P)
        g = V((0, 0, 0))
        for i in range(1, len(P)-1): g += (P[i]-P[0]).cross(P[i+1]-P[0])
        assert g.length > 1e-10, P
        if g.dot(sum(N, V((0, 0, 0)))) < 0: P.reverse(); N.reverse(); C.reverse()
        s.f.append([s.vi(p) for p in P]); s.n += [(n.x, -n.z, n.y) for n in N]; s.c += [(c, c, c, 1) for c in C]
    def mesh(s, name, mat):
        m = bpy.data.meshes.new(name); m.from_pydata(s.vl, [], s.f); m.update()
        a = m.color_attributes.new('Tint', 'FLOAT_COLOR', 'CORNER')
        a.data.foreach_set('color', [x for c in s.c for x in c])
        m.color_attributes.active_color = a; m.color_attributes.render_color_index = 0
        m.polygons.foreach_set('use_smooth', [True]*len(m.polygons))
        m.normals_split_custom_set(s.n); m.materials.append(mat)
        o = bpy.data.objects.new(name, m); return o

def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)

def rect(g, ax, at, sgn, a0, a1, b0, b1, C=BASE):
    """Flat rectangle facing sgn along axis ax ('x','y','z') at position `at`; a, b = the other two axes in x,y,z order."""
    i = 'xyz'.index(ax); o = [k for k in range(3) if k != i]; n = [0, 0, 0]; n[i] = sgn; P = []
    for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
        p = [0, 0, 0]; p[i] = at; p[o[0]] = a; p[o[1]] = b; P.append(p)
    g.face(P, n, C)

def recess(g, ax, at, sgn, a0, a1, b0, b1, m, bv, dep):
    """A moulded panel: flat border m wide, a bevel bv wide going dep in, and the sunk floor."""
    i = 'xyz'.index(ax); o = [k for k in range(3) if k != i]; n = [0, 0, 0]; n[i] = sgn
    def loop(k, d):
        out = []
        for a, b in ((a0+k, b0+k), (a1-k, b0+k), (a1-k, b1-k), (a0+k, b1-k)):
            p = [0, 0, 0]; p[i] = at-sgn*d; p[o[0]] = a; p[o[1]] = b; out.append(p)
        return out
    L = [loop(0, 0), loop(m, 0), loop(m+bv, dep)]
    for k in range(4):
        q = (k+1) % 4
        g.face([L[0][k], L[0][q], L[1][q], L[1][k]], n)
        mid = (V(L[1][k])+V(L[1][q]))/2; ctr = sum((V(p) for p in L[1]), V((0, 0, 0)))/4
        nn = V(n)*bv + (ctr-mid).normalized()*dep
        g.face([L[1][k], L[1][q], L[2][q], L[2][k]], nn, (WEAR*.8, WEAR*.8, BASE, BASE))
    g.face(L[2], n)

def prism(g, x, z, hx, hz, c, y0, y1, ct, top=True, seg=1):
    """Upright bar with rounded corners (radius c, seg steps) and a rounded top edge (ct); shaded round."""
    R = []
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(seg+1):
            a = math.radians(a0+90*k/seg); R.append((sx*(hx-c), sz*(hz-c), math.cos(a), math.sin(a)))
    n = len(R); ring = lambda r, y: [(x+a+ca*r, y, z+b+sa*r) for a, b, ca, sa in R]
    N = [(ca, 0, sa) for *_, ca, sa in R]
    A, B = ring(c, y0), ring(c, y1-ct)
    corner = lambda k: k % (seg+1) != seg
    for k in range(n):
        q = (k+1) % n; t = .75 if corner(k) else BASE
        g.face([A[k], A[q], B[q], B[k]], [N[k], N[q], N[q], N[k]], t)
    if ct:
        T = ring(c-ct, y1)
        for k in range(n):
            q = (k+1) % n
            g.face([B[k], B[q], T[q], T[k]], [N[k], N[q], (0, 1, 0), (0, 1, 0)], .75)
    else: T = B
    if top: g.face(T, (0, 1, 0))

def rim(g, cx, cy, s, seg, prof, closed):
    """The rolled lip round one hole. prof = (r, depth behind the face, normal out of the face, normal away from the
    hole's middle, tint), from the outside of the lip inwards."""
    A = [2*math.pi*(k+.5)/seg for k in range(seg)]
    P = [[(cx+r*math.cos(a), cy+r*math.sin(a), s*(HD-d)) for a in A] for r, d, *_ in prof]
    N = [[(nr*math.cos(a), nr*math.sin(a), s*nz) for a in A] for _, _, nz, nr, _ in prof]
    for i in range(len(prof)-1):
        for k in range(seg):
            q = (k+1) % seg
            g.face([P[i][k], P[i][q], P[i+1][q], P[i+1][k]], [N[i][k], N[i][q], N[i+1][q], N[i+1][k]], [prof[i][4]]*2+[prof[i+1][4]]*2)
    if closed:
        for k in range(seg): q = (k+1) % seg; g.face([P[0][k], P[0][q], P[-1][q], P[-1][k]], (0, 0, -s), DEEP)

def rack(level):
    g = Geo(); src = level == 'src'; lo = level == 'lo'
    c = .008                                          # edge rounding of the base and posts
    # --- pallet base, 0 .. .14, with two real fork tunnels right through
    fl = 0 if lo else .008                            # flared mouth
    e = 0 if lo else c
    for s in (-1, 1):
        ym = [e, PY0-fl, PY1+fl, .14]; hx = PW/2+fl
        xm = [-HW+e, -PX-hx, -PX+hx, PX-hx, PX+hx, HW-e]
        if lo:
            rect(g, 'z', s*HD, s, xm[0], xm[5], ym[0], ym[1]); rect(g, 'z', s*HD, s, xm[0], xm[5], ym[2], ym[3])
            for i in (0, 2, 4): rect(g, 'z', s*HD, s, xm[i], xm[i+1], ym[1], ym[2])
        else:
            for i in range(5):
                for j in range(3):
                    if j == 1 and i in (1, 3): continue
                    if j == 1: recess(g, 'z', s*HD, s, xm[i], xm[i+1], ym[1], ym[2], .012 if i != 2 else .02, .005, .005)
                    else: rect(g, 'z', s*HD, s, xm[i], xm[i+1], ym[j], ym[j+1])
        for px in (-PX, PX):
            if fl:
                o = [(px-hx, ym[1]), (px+hx, ym[1]), (px+hx, ym[2]), (px-hx, ym[2])]
                n = [(px-PW/2, PY0), (px+PW/2, PY0), (px+PW/2, PY1), (px-PW/2, PY1)]
                for k, d in enumerate(((0, 1), (-1, 0), (0, -1), (1, 0))):
                    q = (k+1) % 4
                    g.face([(*o[k], s*HD), (*o[q], s*HD), (*n[q], s*(HD-fl)), (*n[k], s*(HD-fl))], (d[0], d[1], s), (WEAR, WEAR, BASE, BASE))
    for px in (-PX, PX):
        z = HD-fl
        rect(g, 'y', PY0, 1, px-PW/2, px+PW/2, -z, z, DEEP); rect(g, 'y', PY1, -1, px-PW/2, px+PW/2, -z, z, DEEP)
        rect(g, 'x', px-PW/2, 1, PY0, PY1, -z, z, DEEP); rect(g, 'x', px+PW/2, -1, PY0, PY1, -z, z, DEEP)
    rect(g, 'y', 0, -1, -HW+e, HW-e, -HD+e, HD-e, DEEP)
    for s in (-1, 1):
        if lo: rect(g, 'x', s*HW, s, 0, .14, -HD, HD)
        else:
            for a, b in ((-HD+c, -.02), (-.02, .02), (.02, HD-c)):
                (rect(g, 'x', s*HW, s, c, .14, a, b) if b-a < .1 else recess(g, 'x', s*HW, s, c, .14, a, b, .024, .005, .005))
            g.face([(s*(HW-c), 0, -HD+c), (s*(HW-c), 0, HD-c), (s*HW, c, HD-c), (s*HW, c, -HD+c)], [(0, -1, 0)]*2+[(s, 0, 0)]*2, .75)
            g.face([(-HW+c, 0, s*(HD-c)), (HW-c, 0, s*(HD-c)), (HW-c, c, s*HD), (-HW+c, c, s*HD)], [(0, -1, 0)]*2+[(0, 0, s)]*2, .75)
            for t in (-1, 1):                         # upright corners, running on into the posts
                sg = 3 if src else 1
                pts = [(math.cos(math.pi/2*k/sg), math.sin(math.pi/2*k/sg)) for k in range(sg+1)]
                X = lambda a: s*(HW-c+c*a); Z = lambda b: t*(HD-c+c*b)
                for (a, b), (a2, b2) in zip(pts, pts[1:]):
                    g.face([(X(a), c, Z(b)), (X(a2), c, Z(b2)), (X(a2), .14, Z(b2)), (X(a), .14, Z(b))], [(s*a, 0, t*b), (s*a2, 0, t*b2)]*1+[(s*a2, 0, t*b2), (s*a, 0, t*b)], .75)
                    g.face([(X(a), c, Z(b)), (X(a2), c, Z(b2)), (X(0), 0, Z(0))], (s, -1, t), .75)
        # the ledge outside the walls, where the base is wider than the cells
        rect(g, 'y', .14, 1, *sorted((s*(SIDE-.01), s*HW)), -HD+POST, HD-POST)
    # --- the cells' faces, front and back
    top = SHELF[5]+.012
    for s in (-1, 1):
        if lo:
            z = s*(HD-.004); a = .1385; t = math.tan(math.pi/8)*a; xe = HW-POST
            for k in range(6):
                y0 = .14 if k == 0 else SHELF[k]-HOLE/2+a; y1 = top if k == 5 else SHELF[k]+HOLE/2-a
                rect(g, 'z', z, s, -xe, xe, y0, y1, .42)
            for k in (-1, 0, 1): rect(g, 'z', z-s*.001, s, k*HOLE-HOLE/2+a, k*HOLE+HOLE/2-a, SHELF[0]+HOLE/2-a, SHELF[5]-HOLE/2+a, .42)
            for x, y in CELLS:
                for sx in (-1, 1):
                    xo = sx*xe if abs(x+sx*a) > .6 else x+sx*a
                    for sy in (-1, 1): g.face([(xo, y+sy*a, z), (x+sx*t, y+sy*a, z), (xo, y+sy*t, z)], (0, 0, s), (.22, .7, .7))
        else:
            if src:
                prof = [(.1630, .020, 0, 1, BASE), (.1630, .007, .2, 1, .7), (.1565, .0003, .95, .3, WEAR), (.1475, .0003, .95, -.3, WEAR), (BORE, .008, .2, -1, .7), (BORE, .020, 0, -1, BASE)]
                seg = 28
            else:
                prof = [(.1630, .018, .25, 1, BASE), (.1515, 0, 1, 0, WEAR), (BORE, .016, .25, -1, BASE)]; seg = 24
            for x, y in CELLS:
                rim(g, x, y, s, seg, prof, src)
                hx, hy = .167, .163; t = .150*math.sqrt(2)     # set-back corner gussets that carry the ring
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        T = lambda d: [(x+sx*hx, y+sy*hy, s*(HD-d)), (x+sx*(t-hy), y+sy*hy, s*(HD-d)), (x+sx*hx, y+sy*(t-hx), s*(HD-d))]
                        F, B = T(.018), T(.030); g.face(F, (0, 0, s), .16)
                        if src: g.face(B, (0, 0, -s), DEEP); g.face([F[1], F[2], B[2], B[1]], (-sx, -sy, 0), DEEP)
            # tier lines and uprights: slim raised ribs between the holes
            def rib(vert, at, h, zt, a0, a1):
                zb = HD-.005; b = .003
                p = (lambda u, w, z: (w, u, s*z)) if not vert else (lambda u, w, z: (u, w, s*z))
                d = (lambda k: (0, k, 0)) if not vert else (lambda k: (k, 0, 0))
                g.face([p(at-h+b, a0, zt), p(at+h-b, a0, zt), p(at+h-b, a1, zt), p(at-h+b, a1, zt)], (0, 0, s), .6)
                for k in (-1, 1):
                    g.face([p(at+k*(h-b), a0, zt), p(at+k*h, a0, zb), p(at+k*h, a1, zb), p(at+k*(h-b), a1, zt)], [(0, 0, s), d(k), d(k), (0, 0, s)], .6)
            for k in range(6): rib(False, SHELF[k], .012, HD-.001, -HW+POST, HW-POST)
            for k in (-1, 0, 1): rib(True, k*HOLE, .012, HD-.0025, .14, top)
    # --- inside: shelves, uprights and two cradle rails under every jug
    xi = .685; zi = HD-.005
    for k in range(6):
        if k < 5: rect(g, 'y', SHELF[k]+.012, 1, -xi, xi, -zi, zi, DEEP)
        if k: rect(g, 'y', SHELF[k]-.012, -1, -xi, xi, -zi, zi, DEEP)
    y0, y1 = SHELF[0]+.012, SHELF[5]-.012
    for k in (-1, 0, 1):
        for s in (-1, 1): rect(g, 'x', k*HOLE+s*.008, s, y0, y1, -zi, zi, DEEP)
    for s in (-1, 1): rect(g, 'x', s*xi, -s, y0, y1, -zi, zi, DEEP)
    if not lo:
        a = math.radians(33); rx, ry = .1402*math.sin(a), .1402*math.cos(a); zr = HD-.020; b = .012
        for x, y in CELLS:
            fl_ = y-HOLE/2+.012
            for s in (-1, 1):
                ax, ay = x+s*rx, y-ry
                for k in (-1, 1):
                    g.face([(ax, ay, -zr), (ax, ay, zr), (ax+k*b, fl_, zr), (ax+k*b, fl_, -zr)], [(-s*math.sin(a), math.cos(a), 0)]*2+[(k, .3, 0)]*2, (BASE, BASE, DEEP, DEEP))
                    if k == 1:
                        for e2 in (-1, 1): g.face([(ax, ay, e2*zr), (ax-b, fl_, e2*zr), (ax+b, fl_, e2*zr)], (0, 0, e2), DEEP)
    # --- side walls and top
    zp = HD-POST
    for s in (-1, 1):
        if lo: rect(g, 'x', s*SIDE, s, .14, top, -zp, zp)
        else:
            for r in range(5):
                a, b = (.14 if r == 0 else SHELF[r]), (top if r == 4 else SHELF[r+1])
                for z0, z1 in ((-zp, 0), (0, zp)): recess(g, 'x', s*SIDE, s, a, b, z0, z1, .022, .008, .010)
    if lo: rect(g, 'y', top, 1, -SIDE, SIDE, -HD+.004, HD-.004)
    else:
        for i in range(4):
            x0 = -SIDE if i == 0 else (i-2)*HOLE; x1 = SIDE if i == 3 else (i-1)*HOLE
            for z0, z1 in ((-ZW, 0), (0, ZW)): recess(g, 'y', top, 1, x0, x1, z0, z1, .05 if i in (0, 3) else .03, .008, .008)
    # --- corner posts and the stacking pads on them (they fill the game's 20 mm between stacked racks)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx*(HW-POST/2), sz*(HD-POST/2); h = POST/2
            if lo:
                for hh, a, b in ((h, .14, H), (.021, H, PITCH)):
                    for ax, m, q in (('x', x, z), ('z', z, x)):
                        for k in (-1, 1):
                            lohi = (a, b, q-hh, q+hh) if ax == 'x' else (q-hh, q+hh, a, b)
                            rect(g, ax, m+k*hh, k, *lohi)
                    rect(g, 'y', b, 1, x-hh, x+hh, z-hh, z+hh, .75)
            else:
                sg = 3 if src else 1
                prism(g, x, z, h, h, c, .14, H, .005, seg=sg)
                prism(g, x, z, .022, .022, .007, H, PITCH, .004, seg=sg)
    return g

def material():
    m = bpy.data.materials.new('BlackPlastic'); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    # the game's #141619 once the body tint is multiplied in; scuffed edges come out a little lighter. three r128 uses hex
    # colours as linear numbers without converting, so what the game draws is 0x14/255 linear: that is what goes in here
    p.inputs['Base Color'].default_value = (*(int('141619'[i:i+2], 16)/255/BASE for i in (0, 2, 4)), 1)
    p.inputs['Roughness'].default_value = .5; p.inputs['Metallic'].default_value = 0
    return m

def tint_nodes(m):
    """Multiply the tint into the colour (Cycles and the .blend; in the GLB three.js does it with COLOR_0)."""
    t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    a = t.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Tint'; a.location = (-500, 200)
    x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.location = (-250, 200)
    x.inputs[0].default_value = 1; x.inputs[6].default_value = p.inputs['Base Color'].default_value
    t.links.new(a.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], p.inputs['Base Color'])
