"""Builds the whole Real Line plant in Blender from the finished parts, by the layout files alone.
   python assemble.py <blender folder> <out.blend> [--layout file] [--no-trees] [--report file.json]
Blender's Python module (bpy) is needed. Every model is loaded once; all copies share its mesh.
Small parts go on the models' PLACE_ empties exactly as those stand.
Game frame: metres, x right, y up, z toward the docks. Blender: (x, -z, y)."""
import bpy,sys,os,json,math,re
from mathutils import Matrix,Vector,Quaternion
A=sys.argv[1:]
def opt(n):
    if n in A:i=A.index(n);v=A[i+1];del A[i:i+2];return v
def flag(n):
    if n in A:A.remove(n);return True
    return False
LAY,REP=opt('--layout'),opt('--report');NOTREES=flag('--no-trees')
ROOT,OUT=A[0],A[1]
J=lambda p:json.load(open(os.path.join(ROOT,p)))
L=json.load(open(LAY)) if LAY else J('plan/layout-real-line.json')
C=Matrix.Rotation(math.pi/2,4,'X');Ci=C.inverted()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
PI=math.pi
# ---------------------------------------------------------------- library
LIB={};problems=[]
lib=bpy.data.collections.new('LIBRARY')
norm=lambda s:re.sub(r'[^a-z0-9]','',re.sub(r'\.\d+$','',s).lower())
def load(g):
    if g in LIB:return LIB[g]
    p=os.path.join(ROOT,g+'.glb')
    if not os.path.exists(p):problems.append('no file '+g+'.glb');LIB[g]=None;return None
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new=[o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    ob={}
    for o in new:
        for c in list(o.users_collection):c.objects.unlink(o)
        ob[re.sub(r'\.\d+$','',o.name) if o.name not in ob else o.name]=o
    names=[json_name for json_name in ob]
    LIB[g]={'obj':ob,'roots':[o for o in new if o.parent not in new],'world':{o:Ci@o.matrix_world@C for o in new}}
    return LIB[g]
def sub(o):
    out=[o]
    for c in o.children:out+=sub(c)
    return out
def find(e,piece):
    if piece is None:return None
    for n,o in e['obj'].items():
        if n==piece:return o
    for n,o in e['obj'].items():
        if norm(n)==norm(piece) or norm(n)==norm(piece)+'root':return o
COL={}
def col(n):
    if n not in COL:COL[n]=bpy.data.collections.new(n);scene.collection.children.link(COL[n])
    return COL[n]
def M(x,y,z,ry=0,s=None,q=None):
    m=Matrix.Translation((x,y,z))@(Quaternion((q[3],q[0],q[1],q[2])).to_matrix().to_4x4() if q else Matrix.Rotation(ry,4,'Y'))
    if s is not None:
        if isinstance(s,(int,float)):s=[s]*3
        m=m@Matrix.Diagonal((*s,1))
    return m
PLACED=[]   # one entry per placed part: group, glb, piece, matrix (game frame), objects
def place(group,g,m,piece=None,skip=(),only=None,fill=True,mesh=None,parent=None):
    e=load(g)
    if not e:return None
    r=find(e,piece) if piece else None
    if piece and r is None:
        if len(e['roots'])==1:r=e['roots'][0]
        else:problems.append(f'{g}.glb has no piece {piece}');return None
    objs=sub(r) if r else [q for a in e['roots'] for q in sub(a)]
    base=e['world'][r].inverted() if (r and (r.parent or len(e['roots'])>1)) else Matrix()
    rec={'group':group,'glb':g,'piece':piece or (e['roots'][0].name if len(e['roots'])==1 else ''),'m':m,'objs':[],'empties':{},'parent':parent}
    for o in objs:
        nm=re.sub(r'\.\d+$','',o.name);w=m@base@e['world'][o]
        if o.type=='EMPTY':rec['empties'][nm]=(base@e['world'][o]);continue
        if o.type!='MESH' or any(k in nm for k in (*skip,'JugWater','FillStream')) or (only and not any(k in nm for k in only)):continue
        n=bpy.data.objects.new(nm,mesh or o.data);n.matrix_world=C@w@Ci;col(group).objects.link(n);rec['objs'].append(n)
    PLACED.append(rec)
    if fill:fillEmpties(rec)
    return rec
# ---------------------------------------------------------------- PLACE_ empties: which part goes there
RULES=[(r'PLACE_StackLight|LIVE_StackLight','smallparts/stack-light'),(r'PLACE_(Kicker)?PhotoEye','smallparts/photo-eye'),(r'PLACE_(Kicker)?Reflector','smallparts/reflector'),
 (r'PLACE_GearMotor','smallparts/gear-motor'),(r'PLACE_EyePost_DropZone','smallparts/eye-post'),(r'PLACE_EyePost_Lane','smallparts/eye-post-short'),(r'PLACE_OverheadSensor','smallparts/overhead-sensor'),
 (r'PLACE_PanelLamp|LIVE_PanelLamp|LIVE_StatusLamp|LIVE_DoseLamp','smallparts/panel-lamp'),(r'PLACE_TouchPanel','smallparts/touch-panel'),(r'PLACE_StatusBox','smallparts/status-box'),(r'PLACE_ControlBox','smallparts/control-box-reject'),
 (r'PLACE_Beacon','smallparts/beacon-amber'),(r'PLACE_GloveBox','cabinets/glove-box'),(r'PLACE_Stool','cabinets/inspector-stool'),(r'PLACE_ScrapCapBin','caps/scrap-cap-bin'),(r'PLACE_SnifferRejectBin','baler/sniffer-reject-bin'),
 (r'PLACE_CapBox','caps/cap-box'),(r'PLACE_MotorMount',None),(r'PLACE_Roller',None),(r'PLACE_Fence',None),(r'PLACE_Feed',None),(r'PLACE_JugStop|PLACE_CapInClaw|PLACE_CapLanding',None)]
PANEL={'caps/decapper':'smallparts/panel-decapper','caps/sniffer':'smallparts/panel-sniffer','caps/capper':'smallparts/panel-capper-wide'}
def near(g,p,d=.13):
    return any(r['glb']==g and (r['m'].translation-p).length<d for r in PLACED)
def fillEmpties(rec):
    for nm,w in rec['empties'].items():
        if not re.match('PLACE_|LIVE_(StackLight|StatusLamp|PanelLamp|DoseLamp)',nm):continue
        if rec['glb']=='robots/rack-table' or rec['glb'].startswith('smallparts/motor-mount'):continue        # their rollers and motors are listed one by one in robots/placement.json
        g=PANEL.get(rec['glb']) if nm=='PLACE_Panel' else next((v for k,v in RULES if re.match(k,nm)),'?')
        if g is None:continue
        if g=='?':problems.append(f"{rec['glb']}: no rule for {nm}");continue
        s=1.3 if nm.endswith('1_3') else 1.1 if rec['glb']=='caps/cap-hopper' else 1.29 if 'DoseLamp' in nm else None
        m=rec['m']@w
        if s:m=m@Matrix.Diagonal((s,s,s,1))
        if near(g,m.translation):continue
        r=place(rec['group'],g,m,parent=rec,fill=not nm.endswith('EyePost_LaneB'))   # the reflector goes on post B, not a second eye
        if r:r['empty']=nm
def go(group,g,x,y,z,ry=0,s=None,q=None,**k):return place(group,g,M(x,y,z,ry,s,q),**k)
# ---------------------------------------------------------------- tighter belt bends: the same piece laid along a shorter curve
BENDS={}
def bendMesh(o,Lg):
    key=(o.name,round(Lg,3))
    if key in BENDS:return BENDS[key]
    me=o.data.copy();w=LIB['conveyors/belt-kit'];root=find(w,'Belt_Bend_90');loc=w['world'][root].inverted()@w['world'][o]
    def curve(t,q):return Vector((2*(1-t)*t*q+t*t*q,0,t*t*q)),Vector((2*(1-t)*q,0,2*t*q)).normalized()
    inv=loc.inverted()
    for v in me.vertices:
        p=loc@(Ci@v.co.to_4d()).to_3d();best=min((k/200 for k in range(201)),key=lambda t:(curve(t,1.5)[0]-Vector((p.x,0,p.z))).length)
        a,d=curve(best,1.5);n=Vector((-d.z,0,d.x));off=(Vector((p.x,0,p.z))-a);b,d2=curve(best,Lg);n2=Vector((-d2.z,0,d2.x))
        r=b+n2*off.dot(n)+d2*off.dot(d);v.co=(C@(inv@Vector((r.x,p.y,r.z))).to_4d()).to_3d()
    BENDS[key]=me;return me
# ================================================================ the plant
# building, warehouse shell
for p in J('building/layout.json')['pieces']:
    nm=p['piece'];b=nm.split('_')[0]
    g='structure' if b in('ColumnYellow','FloorSlab','FoundationWall','RoofDeck','RoofFascia','RoofGirder','RoofJoist') else 'catwalk' if b.startswith('Catwalk') else 'pipes' if b.startswith(('Pipe','Hanger')) else {'WallPanel':'walls','WallText':'wall-lettering','WindowUnit':'window','HighBayLight':'highbay-light','CeilingFan':'ceiling-fan','FrontEntrance':'front-entrance','SideDoor':'side-door','WatcherEye':'watcher-eye'}[b]
    grp='roof hall' if p['group'] in('roof','lights','fans') else 'walls hall' if p['group'].startswith(('wall','window')) else 'building'
    r=go(grp,'building/'+g,*p['pos'],math.radians(p['rotYDeg'] or 0),p['scale'],p['quat'],piece=nm)
    if r and p.get('headQuat'):
        h=[o for o in r['objs'] if 'Head' in o.name or 'Iris' in o.name or 'Pupil' in o.name]
        for o in h:
            q=p['headQuat'];w=Ci@o.matrix_world@C;t=w.translation.copy();o.matrix_world=C@(Matrix.Translation(t)@Quaternion((q[3],*q[:3])).to_matrix().to_4x4())@Ci
WG={'FloorSlab':'warehouse/floor-slab','Foundation':'warehouse/foundation','RackingCrossBeam':'warehouse/racking-cross-beam','RackingFrame':'warehouse/racking-frame','LaneTag':'warehouse/racking-lane-tag','RackingStepBeam':'warehouse/racking-step-beam','DriveOpening':'warehouse/drive-opening','WalkDoorway':'warehouse/walk-doorway','HighBayLight':'building/highbay-light','ColumnYellow':'building/structure'}
for p in J('warehouse/layout.json')['pieces']:
    nm=p['part'];b=nm.split('_')[0]
    g='warehouse/signs' if b.startswith('Sign') else 'warehouse/wall-pieces' if b.startswith('Wall') and b!='WalkDoorway' else 'building/structure' if b.startswith('Roof') else WG[b]
    go('roof warehouse' if b.startswith(('Roof','HighBay')) else 'warehouse',g,*p['pos'],math.radians(p['rotY']),p.get('scale'),piece=nm)
# stations and props
for k,v in L['models']['stations'].items():
    if isinstance(v,str):continue
    pos=v.get('pos') or next(s['pos'] for s in L['stations'] if s['key']==k)
    go('machines',v['glb'],*pos,v['rotY'])['station']=k
pr=L['models']['props']
for p in L['props']+L['capCorner']:
    x,z=p['pos'];r=go('props',pr[p['kind']],x,0,z,p['rotY'])
    if p['kind']=='wrap':
        for nm,w in r['empties'].items():
            if nm.startswith('PUT_Pallet'):place('props','dock/pallet',r['m']@w,parent=r)
            if nm.startswith('PUT_CapBox'):place('props','caps/cap-box',r['m']@w@Matrix.Diagonal((1,.98,1.25,1)),parent=r)
    if p['kind']=='bin':
        place('props','plantprops/broom',r['m']@Matrix.Translation((.825,0,.12))@Matrix.Rotation(-.22,4,'Z')@Matrix.Rotation(PI/2,4,'Y'),parent=r)
        place('props','plantprops/dustpan',r['m']@Matrix.Translation((.805,0,-.22)),parent=r)
go('machines','cabinets/reject-tote',L['rejectTote']['pos'][0],0,L['rejectTote']['pos'][1],-PI/2)
go('machines','baler/baler',L['baler']['pos'][0],0,L['baler']['pos'][1],L['baler']['rotY'])
for p in L['posters']:
    ry={'y0':0,'x0':PI/2,'x1':-PI/2}[p['wall']];w='Wide' if p['w']>3 else 'Tall'
    go('walls hall','plantprops/poster-boards',*p['boardBack'],ry,piece='PosterBoard_'+w);place('walls hall','plantprops/poster-boards',M(*p['boardBack'],ry)@Matrix.Translation((0,0,.015)),piece='PosterFace_'+w)
for f in L['forklifts']:go('vehicles','vehicles/forklift-ai',f['start'][0],0,f['start'][1],f['rotY'])
# robots and rack line
MOT={m['id'] for m in L['rack']['motors']}                         # one motor per roller section
for p in J('robots/placement.json')['pieces']:
    if 'motor' in p['part'] and p['id'] not in MOT:continue
    r=go('robots',p['part'] if '/' in p['part'] else 'robots/'+p['part'],p['x'],p['y'],p['z'],p['yaw'],p.get('scale'))
    if r:r['id']=p['id']
# belts, fences, rails, paint, doors, trailers, wall stacks
TR=[];WR=[]
for p in L['kitPieces']['list']:
    if p.get('only'):continue
    sk=[]
    if p.get('noRails'):sk.append('GuideRails')
    if str(p.get('curtain','')).startswith('up'):sk.append('Curtain')
    m=M(*p['pos'],p['rotY'],p.get('scale'))
    if p['group']=='wall racks':WR.append(m);continue
    gr='floor paint' if 'paint' in p['group'] else p['group'].replace('light curtain','fence')
    r=place(gr,p['glb'],m,piece=p['piece'],skip=sk)
    if not r:continue
    if p.get('bendTighter'):
        src=load(p['glb'])['obj']
        for o in r['objs']:o.data=bendMesh(src[re.sub(r'\.\d+$','',o.name)],p['legLength'])
    if p['piece']=='trailer':TR.append(r)
# outside
for p in J('outside/layout.json')['pieces']:
    rp=p.get('repeat') or {'count':1,'step':[0,0,0]}
    for k in range(rp['count']):
        go('outside','outside/'+p['piece'],*[p['pos'][i]+rp['step'][i]*k for i in(0,1,2)],p['ry'],p.get('scale'))
LS=J('landscape/layout.json')
TINTED=set()
BARK=[sum(int(t[7][q:q+2],16)/255*t[8] for t in LS['trees'])/len(LS['trees']) for q in(1,3,5)]
def tint(r,crown,k=1):      # every tree and tuft has its own shade: kept as the object's colour, which its material multiplies with. Trunks share one brown (a tree is one object)
    for o in r['objs'] if r else []:
        for m in o.data.materials:
            if m.name in TINTED:continue
            TINTED.add(m.name);nt=m.node_tree;b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if not b:continue
            i=b.inputs['Base Color'];x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1
            if i.links:nt.links.new(i.links[0].from_socket,x.inputs[6])
            else:x.inputs[6].default_value=i.default_value
            if m.name.startswith('Bark'):x.inputs[7].default_value=(*BARK,1)
            else:nt.links.new(nt.nodes.new('ShaderNodeObjectInfo').outputs['Color'],x.inputs[7])
            nt.links.new(x.outputs[2],i)
        o.color=(*[min(1,int(crown[q:q+2],16)/255*k) for q in(1,3,5)],1)
def land(kind,x,y,z,ry,s,lod='near',g='landscape/trees'):return place('landscape',g,M(x,y,z,ry,s),piece=kind+('_'+lod if lod else ''),fill=False)
G='landscape/ground'
go('landscape',G,0,LS['grassY'],0,piece='grass-field')
if not NOTREES:
    go('landscape',G,*LS['forestFloor']['position'],piece=LS['forestFloor']['piece'])
    for k,x,y,z,ry,sc,crown,bark,bright,w in LS['trees']:
        d=math.hypot(max(0,abs(x-24)-57),max(0,abs(z-3)-27))          # how far from the building
        tint(land(k,x,y,z,ry,[sc*w,sc,sc*w],'near' if d<60 else 'mid' if d<90 else 'far'),crown,bright)
    for k,x,y,z,ry,sx,sy,sz,crown,bright in LS['bushes']:tint(land(k,x,y,z,ry,[sx,sy,sz]),crown,bright)
    for k,x,y,z,ry,sc,c in LS['suggested']:tint(land(k,x,y,z,ry,sc,'near',G),c)
    for k,x,y,z,ry,sx,sy,sz,c in LS['hills']:tint(land(k,x,y,z,ry,[sx,sy,sz],'near',G),c)
    for t in LS['clouds']:land(t[0],*t[1:5],t[5],'near',G)
    for t in LS['treeLine']['pieces']:go('landscape',G,*LS['treeLine']['position'],piece=t)
# ================================================================ life: jugs and racks
def belt(s):
    for q in L['belt']['segments']:
        if s<=q['s0']+q['len']+1e-6:
            t=(s-q['s0'])/q['len'];return [q['a'][i]+(q['b'][i]-q['a'][i])*t for i in(0,1)]
SS={s['key']:s['sOnBelt'] for s in L['stations']}
def jug(m,full,cap,lo='mid',grp='jugs'):
    place(grp,'jug/jug-'+lo,m,skip=[k for k,v in(('Water',full),('Cap',cap)) if not v],fill=False)
s=L['belt']['pieces'][0]['s0']
while s<L['belt']['pieces'][-1]['s1']:
    if any(p['s0']<=s<=p['s1'] for p in L['belt']['pieces']) and not any(abs(s-SS[k])<d for k,d in(('decap',.2),('cap',.1))):
        x,z=belt(s);jug(M(x,1.03,z,s*1.7),s>SS['fill'],s<SS['decap'] or s>SS['cap'])
    s+=.62
for r in list(PLACED):
    em=r['empties']
    if 'LIVE_Slot_01' in em and 'close' not in r['glb']:
        a,b=em['LIVE_Slot_01'].translation,em['LIVE_Slot_12'].translation
        for k in range(12):p=r['m']@a.lerp(b,k/11);jug(M(p.x,p.y+.01,p.z),r['glb'].endswith('filler') and k<6,False)
    for nm,w in em.items():
        if nm.startswith('PLACE_JugStop'):jug(r['m']@w,'capper' in r['glb'],False)
        if nm.startswith('PLACE_CapInClaw'):place('jugs','jug/jug-mid',r['m']@w,piece='Jug_Cap_mid',fill=False)
for r in list(PLACED):                                              # the washer is always full: 20 rows of 12
    if r['glb']!='washer/washer':continue
    a,b=r['empties']['LIVE_BottleRow_First'].translation,r['empties']['LIVE_BottleRow_Last'].translation;n=19
    for k in range(n+1):
        p=a.lerp(b,k/n)
        for j in range(12):place('jugs','jug/jug-lo',r['m']@M(p.x,p.y,p.z+.29*(j-5.5),0,.88),skip=['Cap'],fill=False)
H=L['models']['other']['rackHoles'];RC={}
def rackCol(kind):                                                  # one filled rack = one collection, used as an instance
    if kind in RC:return RC[kind]
    c=bpy.data.collections.new('Rack_'+kind);e=load('rack/rack-lo');src=[o for o in e['obj'].values() if o.type=='MESH']
    for o in src:n=bpy.data.objects.new('Rack',o.data);n.matrix_world=C@e['world'][o]@Ci;c.objects.link(n)
    if kind!='empty':
        j=load('jug/jug-lo');jm=[o for o in j['obj'].values() if o.type=='MESH']
        for x in H['columnsX']:
            for y in H['rowsY']:
                for z in(H['frontZ'],H['backZ']):
                    m=M(x,y,z+.3*H['jugScale'])@Matrix.Rotation(-PI/2,4,'X')@Matrix.Scale(H['jugScale'],4)
                    for o in jm:n=bpy.data.objects.new(o.name,o.data);n.matrix_world=C@m@j['world'][o]@Ci;c.objects.link(n)
    RC[kind]=c;return c
def rack(kind,m,group='racks'):
    n=bpy.data.objects.new('Rack_'+kind,None);n.instance_type='COLLECTION';n.instance_collection=rackCol(kind);n.matrix_world=C@m@Ci;n.empty_display_size=.2;col(group).objects.link(n)
    PLACED.append({'group':group,'glb':'rack/rack-lo','piece':'Rack_'+kind,'m':m,'objs':[],'empties':{},'parent':None,'rack':kind})
for m in WR:rack('full',m,'wall racks')
RS=J('robots/placement.json')['rackSlots']
for k,kind in{'U0':'full','U1':'full','U2':'full','U3':'full','U4':'full','U5':'full','L2':'empty','L3':'full','L4':'full','L5':'full'}.items():
    q=RS[k];rack(kind,M(q['x'],q['y'],q['z'],q['yaw']))
W=J('warehouse/layout.json')
for q in W['storage']['slots']:
    if (q['lane'] in(1,2,3,6) and q['slot']<=9) or (q['lane']==9 and q['slot']<=14 and q['level']<=1):rack('full',M(*q['pos'],math.radians(W['storage']['slotRotY'])),'storage racks')
for r in TR[:1]+TR[1:2]:                                           # hall returns trailer, warehouse dock 1
    n=0
    for nm,w in sorted(r['empties'].items()):
        if nm.startswith('LIVE_Rack_') and n<16:rack('full',r['m']@w,'trailer racks');n+=1
# ---------------------------------------------------------------- cars in the lot
for q in J('plan/cars-in-the-lot.json')['cars']:
    m=M(*q['pos'],math.radians(q['rotYDeg']),q['scale'])
    for pc in q['pieces']:
        w=load(q['glb'])['world'][find(LIB[q['glb']],pc)]           # loose wheels keep their own spot under the car
        place('cars',q['glb'],m@w,piece=pc,fill=False)
# ================================================================ report, save
bpy.context.view_layer.update()
print('PROBLEMS',len(problems));[print(' ',p) for p in sorted(set(problems))]
print('placed',len(PLACED),'objects',len(scene.collection.all_objects),'meshes',len(bpy.data.meshes),'images',len(bpy.data.images))
if REP:
    out=[]
    ids={id(r):i for i,r in enumerate(PLACED)}
    for r in PLACED:
        bb=None
        for o in r['objs']:
            for c in o.bound_box:
                v=o.matrix_world@Vector(c);g=(v.x,v.z,-v.y)
                bb=[list(g),list(g)] if bb is None else [[min(a,b) for a,b in zip(bb[0],g)],[max(a,b) for a,b in zip(bb[1],g)]]
        t=r['m'].translation;d=(r['m'].to_3x3()@Vector((1,0,0)));f=(r['m'].to_3x3()@Vector((0,0,1)))
        out.append({'group':r['group'],'glb':r['glb'],'piece':r['piece'],'pos':[round(v,4) for v in t],'xdir':[round(v,3) for v in d],'zdir':[round(v,3) for v in f],'box':bb and [[round(v,3) for v in q] for q in bb],'empty':r.get('empty'),'parent':ids.get(id(r['parent'])) if r['parent'] else None,'station':r.get('station'),'objs':[o.name for o in r['objs']],
          'empties':{n:[round(v,3) for v in (r['m']@w).translation] for n,w in r['empties'].items()} if len(r['empties'])<60 else {}})
    json.dump({'problems':sorted(set(problems)),'placed':out},open(REP,'w'))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True)
print('saved',round(os.path.getsize(OUT)/1e6,1),'MB')
