"""Rules check for lane 1, without Unreal. Same flow as SLLine.cpp, function by function (same names).
   python sl_line_check.py            all checks (under a minute)"""
import math, os, random, sys, time
PTS = [(1,9,0),(-14.9,9,15.9),(-15.252,8.977,16.252),(-15.556,8.906,16.565),(-15.814,8.789,16.848),(-16.025,8.625,17.115),(-16.189,8.414,17.383),(-16.306,8.156,17.666),(-16.377,7.852,17.979),(-16.4,7.5,18.331),(-16.4,3,22.831),(-16.377,2.648,23.183),(-16.306,2.344,23.496),(-16.189,2.086,23.779),(-16.025,1.875,24.046),(-15.814,1.711,24.314),(-15.556,1.594,24.597),(-15.252,1.523,24.91),(-14.9,1.5,25.262),(-6.375,1.5,33.787),(-6.035,1.477,34.127),(-5.741,1.409,34.43),(-5.491,1.296,34.703),(-5.287,1.138,34.962),(-5.129,.934,35.22),(-5.016,.684,35.494),(-4.948,.39,35.796),(-4.925,.05,36.137),(-4.925,-2.85,39.037),(-4.948,-3.19,39.377),(-5.016,-3.484,39.68),(-5.129,-3.734,39.953),(-5.287,-3.937,40.212),(-5.491,-4.096,40.47),(-5.741,-4.209,40.744),(-6.035,-4.277,41.046),(-6.375,-4.3,41.387),(-16.375,-4.3,51.387),(-16.68,-4.32,51.692),(-16.944,-4.381,51.963),(-17.167,-4.483,52.208),(-17.35,-4.625,52.44),(-17.492,-4.808,52.672),(-17.594,-5.031,52.917),(-17.655,-5.295,53.188),(-17.675,-5.6,53.493),(-17.675,-11.4,59.293),(-17.658,-11.658,59.552),(-17.606,-11.881,59.781),(-17.52,-12.07,59.989),(-17.4,-12.225,60.185),(-17.245,-12.345,60.381),(-17.056,-12.431,60.588),(-16.833,-12.483,60.818),(-16.575,-12.5,61.076),(13.5,-12.5,91.151),(13.852,-12.477,91.503),(14.156,-12.406,91.816),(14.414,-12.289,92.099),(14.625,-12.125,92.367),(14.789,-11.914,92.634),(14.906,-11.656,92.917),(14.977,-11.352,93.23),(15,-11,93.582),(15,9,113.582)]
S_DECAP,S_SNIFF,S_LEAK,S_VIS,S_CHEM,S_FILL,S_CAP,S_REJ,S_LOAD = 20.581,37.587,56.393,65.501,78.151,96.582,101.082,107.582,113.582
GAP,TP,DCP,S0,ML,LW = 1.2,.33,.4,.525,.6,.35
HL,PT,XO,LEAD = 2.8,.36,.42,.64
UPF,DNF,FILL_RATE = 1.3,1.1,1.33
PACE_K = .65/FILL_RATE
ACC = S_LEAK+HL; WIN = 70.651; WOUT = 90.651; WSTOP = WIN-.2; WLEN = 20.; PE = S_LOAD-S0-ML
WASH_T,W_IDX,WROWS,WCOLS,W_ZP,W_OUT = 8.1,1.4,20,12,.29,2.5
DCT = dict(down=.3,grip=.15,up=.3,side=.25,drop=.15,back=.25); DNEXT = dict(down='grip',grip='up',up='side',side='drop',drop='back',back='out')
SL = dict(push=.55,ret=.4,down=.4,test=1.6,up=.4); SF = dict(SL); SF['test'] = 12/FILL_RATE-1.75
ZONE = [.525,.175,-.175,-.525]; LANE,LANE_STOP,LANE_EYE = 6,2.505,.5
slotZ = lambda k:(k-5.5)*PT; SEND = slotZ(11)+PT/2
wSlot = lambda r,j:((r+.5)*WLEN/(WROWS+1),(j-5.5)*W_ZP); wSec = lambda r:min(3,int((r+.5)/(WROWS+1)*4))
laneSpot = lambda k:max(.05,LANE_STOP-.17-.36*k)
WORDER = [11,0,10,1,9,2,8,3,7,4,6,5]      # which column the 1st, 2nd .. bottle of a new row takes: the far ones first
def ease(f): f = min(1,max(0,f)); return f*f*(3-2*f)
class B:
    n = 0
    def __init__(s,S=0.,tr=0,**k):
        B.n += 1; s.id = B.n; s.s = S; s.tr = tr; s.old = s.bad = s.leak = s.dirty = s.full = s.cap = s.insp = s.dc = s.hold = s.sk = s.gone = False
        s.d = 0; s.dw = s.ko = s.mv = s.off = 0.; s.mz = s.mL = s.wx = s.wz = 0.; s.wj = 0; s.wex = s.fresh = False; s.w0 = s.z0 = 0.; s.__dict__.update(k)
class Slots:
    def __init__(s): s.inf = []; s.plate = None; s.new = None; s.oldp = None; s.out = []; s.ph = 'wait'; s.t = 0; s.tested = False; s.pushes = []
class Line:
    def __init__(s, sp=1, shift=1, morale=80, luck=1, feeder=True, cycle=4.6, autofix=True, delay=8):
        s.T = 0; s.sp = sp; s.morale = morale; s.shift = shift; s.luck = luck; s.cycle = cycle; s.feeder = feeder; s.autofix = autofix; s.delay = delay
        s.st = {k:'ok' for k in ('unload','decap','sniff','leak','vis','chem','fill','rej','load')}; s.leakmode = False; s.purge = 0
        s.chem = s.rinse = 70.; s.caps = 60.; s.scrap = 0.; s.sbin = s.tote = s.spilled = s.racked = s.defects = s.rejected = s.unloaded = 0
        s.capmiss = 0; s.train = 1; s.why = ''; s.trips = {}
        s.b = []; x = WSTOP
        while x >= ACC+TP: s.b.append(B(x,1,dc=True,insp=True)); x -= TP
        s.mc = {'leak':Slots(),'fill':Slots()}; m = s.mc['leak']
        m.inf = [B(dc=True,mz=slotZ(11-k),mL=0.) for k in range(12)]; m.plate = [B(dc=True,mz=slotZ(k),mL=1.) for k in range(12)]; m.tested = True
        s.rows = [[B(dc=True,insp=True,wx=wSlot(r,j)[0],wz=wSlot(r,j)[1],wj=j) for j in range(12)] for r in range(WROWS)]; s.sec = [wSec(r) for r in range(WROWS)]
        s.load = None; s.wph = 'ready'; s.wt = 0; s.wout = []; s.wtr = 0; s.idx = []
        s.drop = [[],[]]; s.spawn = 0; s.pick = []; s.dph = 'fill'; s.dt = 0; s.dset = []; s.dcaps = []
        s.lane = []; s.back = []; s.kick = 0; s.rejfix = False; s.lastfeed = -99; s.lasttake = -99
        s.req = 0; s.taken = False; s.hold = 0; s.lost = 0      # DropRequest.Num(), bPickTaken, the zone kept empty after a pick-up
        s.free = True; s.ready = False                         # bDropZoneFree, bPickReady as the arms see them
    def stopped(s,k): return s.st[k] in ('trip','jam') and k != 'rej' or k == 'fill' and s.st['rej'] == 'trip'
    def ntr(s): s.train += 1; return s.train
    def trip(s,k):
        s.st[k] = 'trip'; s.trips[k] = s.trips.get(k,0)+1
    # -- the 8 set down: ids, chances
    def TakeDrop(s,n=8):
        q = [B(old=random.random()<.85, bad=random.random()<.06*PACE_K*s.luck, leak=random.random()<.004*PACE_K*s.luck) for _ in range(n)]
        for k,b in enumerate(q): b.u = ZONE[k%4]
        s.drop = [q[:4],q[4:]]; s.dtr = s.ntr(); s.spawn = -.4
    def StepDrop(s,dt,v):
        if s.stopped('unload') or not (s.drop[0] or s.drop[1]): return
        s.spawn += dt
        if s.spawn < 0: return
        L = 0 if s.drop[0] else 1; ln = s.drop[L]; end = S0+ML if L else S0
        rear = s.b[-1] if s.b else None
        step = min(v*UPF*dt, rear.s-(TP if rear.tr == s.dtr else GAP)-ln[0].u if rear else 9)
        if step <= 0: return
        for b in ln: b.u += step
        while ln and ln[0].u >= end:
            b = ln.pop(0); b.s = b.u; b.tr = s.dtr; b.mv = step; s.unloaded += 1; s.b.append(b)
    def StepDecap(s,dt):
        if s.stopped('decap'): return
        pd = S_DECAP
        if s.dph == 'fill':
            st = [next((b for b in s.b if not b.dc and abs(b.s-w) < .0025 and not b.mv > 5e-6),None) for w in (pd+DCP,pd,pd-DCP)]
            if not st[0]: return
            coming = any(not b.dc and b not in st and pd-DCP-2 < b.s < pd+DCP for b in s.b)
            if all(st) or not coming: s.dph = 'down'; s.dt = 0; s.dset = [b for b in st if b]; s.dcaps = [bool(b and b.old) for b in st]
            return
        if s.dph == 'out':
            if all(b not in s.b or b.s > pd+DCP+TP for b in s.dset): s.dph = 'fill'; s.dset = []
            return
        s.dt += dt
        if s.dt < DCT[s.dph]: return
        if s.dph == 'grip':
            for b in s.dset: b.old = False
        if s.dph == 'side': s.scrap += .75*PACE_K*sum(s.dcaps)
        if s.dph == 'up':
            for b in s.dset: b.dc = True
        s.dt -= DCT[s.dph]; s.dph = DNEXT[s.dph]
    def SlotTake(s,k,b,u):
        m = s.mc[k]
        if s.stopped(k) or len(m.inf) >= 12: return False
        z = min(-HL+u, m.inf[-1].mz-PT if m.inf else 9)
        if z < -HL-1e-6: return False
        b.mz = z; b.mL = 0.; b.fresh = True; m.inf.append(b); return True
    def StepSlots(s,k,dt,vm,sp):
        m = s.mc[k]; fill = k == 'fill'; T = SF if fill else SL
        if s.stopped(k): return
        lim = slotZ(11)
        if m.ph in ('push','ret'): lim = slotZ(0)-PT        # the pusher is across the infeed
        for b in m.inf: b.mz = max(b.mz,min(b.mz+(0 if b.fresh else vm*dt),lim)); b.fresh = False; lim = b.mz-PT
        m.t += dt*sp
        if m.ph == 'up' and m.t >= T['up']: m.ph = 'wait'; m.t -= T['up']
        if m.ph == 'wait':
            if len(m.inf) >= 12 and all(b.mz >= slotZ(11-i)-.002 for i,b in enumerate(m.inf[:12])) and all(b.mz > SEND+.02 for b in m.out) and (not m.plate or m.tested):
                m.new = m.inf[:12]; m.inf = m.inf[12:]; m.oldp = m.plate; m.plate = None; m.ph = 'push'; m.t = min(m.t,dt*sp); m.pushes.append(s.T)
                if fill and m.oldp:
                    for b in m.oldp: b.full = True
        elif m.ph == 'push':
            f = min(1,m.t/T['push']); e = ease(f)
            for b in m.new: b.mL = e
            for b in m.oldp or []: b.mL = 1+e
            if f >= 1:
                m.plate = m.new[::-1]; tr = s.ntr()
                for b in m.oldp or []: b.tr = tr; m.out.append(b)
                m.out.sort(key=lambda b:-b.mz); m.new = m.oldp = None; m.tested = False; m.ph = 'ret'; m.t -= T['push']
        elif m.ph != 'up' and m.t >= T[m.ph]:
            if m.ph == 'test':
                m.tested = True
                if not fill and any(b.leak for b in m.plate): s.leakmode = True; s.trip('leak')
            m.t -= T[m.ph]; m.ph = dict(ret='down',down='test',test='up')[m.ph]
        so = (S_FILL if fill else S_LEAK)+HL; room = s.RoomAt(so); lim = HL+min(0,room-TP)
        for b in m.out: b.mz = max(b.mz,min(b.mz+vm*dt,lim)); lim = b.mz-PT
        if m.out and m.out[0].mz >= HL-1e-4:
            b = m.out.pop(0); b.s = so; b.mv = 0; s.Insert(b)
    def RoomAt(s,at): return min((q.s-at for q in s.b if q.s >= at-.025),default=9)      # free belt after a machine's exit
    def Insert(s,b):
        i = len(s.b); b.gone = False
        while i and s.b[i-1].s < b.s: i -= 1
        s.b.insert(i,b)
    def StepWasher(s,dt,sp):
        if s.st['chem'] == 'trip':
            if s.chem > 0 and s.rinse > 0: s.st['chem'] = 'ok'
            else: s.why = 'tank'; return
        s.wt += dt*sp
        if s.wph == 'idx':
            f = min(1,s.wt/W_IDX); e = ease(f/.6)
            for r,row in enumerate(s.rows):
                for b in row or []: b.wx = wSlot(r,0)[0]+e*WLEN/(WROWS+1)
            a = ease((f-W_LEADIN)/(1-W_LEADIN))*max(s.plen)
            for b,x0,D in zip(s.load,s.px,s.plen):
                d = min(a,D); c = WCORNER-x0
                if d <= c: b.wx = x0+d; b.wz = 0
                else: q = (d-c)/(D-c); b.wx = WCORNER+(wSlot(0,0)[0]-WCORNER)*q; b.wz = wSlot(0,b.wj)[1]*q
            if f >= 1:
                old = s.rows.pop(); s.rows.insert(0,s.load); s.load = None; s.sec.pop(); s.sec.insert(0,-1)
                if old: s.wout = old; s.wtr = s.ntr()
                for r,row in enumerate(s.rows):
                    while row and s.sec[r] < wSec(r):
                        s.sec[r] += 1
                        use = .3*1.4/1.33*(1+.06*min(8,s.shift-1))*len(row)
                        if s.sec[r] == 1:
                            s.chem = max(0,s.chem-use)
                        if s.sec[r] == 2: s.rinse = max(0,s.rinse-use)
                if (s.chem <= 0 or s.rinse <= 0) and s.st['chem'] == 'ok': s.trip('chem')
                s.wph = 'dwell'; s.wt -= W_IDX
        elif s.wph == 'dwell' and s.wt >= WASH_T-W_IDX: s.wph = 'ready'; s.wt -= WASH_T-W_IDX
        if s.wph in ('ready','wait'):
            q = [b for b in s.b if WSTOP-(WCOLS-.5)*TP <= b.s <= WSTOP+.0005 and not b.hold and not b.mv > 5e-6]
            eye = any(abs(b.s-(WSTOP-17*TP)) < TP*.55 and not b.mv > 5e-6 for b in s.b)
            s.why = 'out' if s.wout else 'in' if not (len(q) >= 12 and q[0].s >= WSTOP-.025 and eye) else ''
            if s.why: s.wph = 'wait'
            else:
                s.load = q[:12]; s.b = [b for b in s.b if b not in s.load]; s.px = []; s.plen = []
                for j,b in enumerate(s.load):
                    b.wj = WORDER[j]; b.wx = b.s-WIN; b.wz = 0; b.mv = 0; s.px.append(b.wx)
                    s.plen.append(WCORNER-b.wx+math.hypot(wSlot(0,0)[0]-WCORNER,wSlot(0,b.wj)[1]))
                s.wph = 'idx'; s.wt = min(s.wt,dt*sp); s.idx.append(s.T)
        if s.wout:
            v = W_OUT*sp*dt; ex = next((b for b in s.wout if b.wex),None)
            if ex:
                room = s.RoomAt(WOUT); ex.wx = max(ex.wx,min(WLEN+min(0,room-TP),ex.wx+v)); ex.wz = ex.z0*(1-(ex.wx-ex.w0)/(WLEN-ex.w0))
                if ex.wx >= WLEN-1e-4:
                    s.wout.remove(ex); ex.wex = False; ex.s = WOUT; ex.mv = 0; ex.tr = s.wtr; s.Insert(ex)
            sd = [sorted((b for b in s.wout if not b.wex and b.wz < 0),key=lambda b:-b.wz),sorted((b for b in s.wout if not b.wex and b.wz >= 0),key=lambda b:b.wz)]
            nx = 1 if not sd[0] else 0 if not sd[1] else 0 if abs(sd[0][0].wz) <= abs(sd[1][0].wz) else 1
            if not ex or ex.wx-ex.w0 > .25:
                for k in (0,1):
                    lim = W_ZP/2
                    for b in sd[k]: a = max(lim,abs(b.wz)-v); b.wz = (1 if k else -1)*a; lim = a+W_ZP
            if not ex and sd[nx] and abs(sd[nx][0].wz) < W_ZP/2+.003: b = sd[nx][0]; b.wex = True; b.w0 = b.wx; b.z0 = b.wz
    def StepReject(s,dt):
        s.kick = max(0,s.kick-dt)
        for k,x in enumerate(s.lane): x.v = min(laneSpot(k),x.v+1.8*dt)
        if s.st['rej'] == 'ok' and any(x.v >= laneSpot(k)-1e-3 and abs(x.v-LANE_EYE) < .17 for k,x in enumerate(s.lane)): s.trip('rej')
        if s.rejfix and s.kick <= 0 and not any(S_REJ-.5+1e-6 < b.s < S_REJ for b in s.b): s.rejfix = False; s.CapLane()
        # capped ones go back up the lane, the nearest first, and slide onto the belt when it is clear
        lim = 0
        for x in s.back: x.v = max(lim,x.v-1.8*dt); lim = x.v+.36
        if s.back and s.back[0].v <= 1e-6 and not any(S_REJ-.45 < q.s < S_REJ+.39 for q in s.b):
            b = s.back.pop(0); b.s = S_REJ+.05; b.off = .45; b.mv = 0; b.tr = 0; s.Insert(b)
    def GateRej(s): return bool(s.back) or s.rejfix
    def Process(s,k,b):
        if k == 'sniff' and b.bad:
            if s.st['sniff'] == 'drift': b.d = 1
            else:
                b.sk = True
                if random.random() < .06*s.luck: s.st['sniff'] = 'drift'; s.trips['sniff'] = s.trips.get('sniff',0)+1
        if k == 'vis' and not b.insp and (b.dirty or b.d == 1) and s.st['vis'] == 'ok': b.hold = True; s.trip('vis')
        if k == 'cap':
            miss = s.caps <= 0 or s.capmiss > 0 or random.random() < .02*PACE_K*(1+.25*min(8,s.shift-1))*(1.3 if s.T >= 180 else 1)*s.luck
            if s.caps > 0 and s.capmiss > 0: s.capmiss -= 1
            if not miss: s.caps = max(0,s.caps-100/(FILL_RATE*135*.85)); b.cap = True
        if k == 'rej' and not b.cap:
            b.gone = True; s.kick = .35
            if len(s.lane)+len(s.back) >= LANE: s.spilled += 1
            else: b.v = -.45; s.lane.append(b)
    def StepBelt(s,dt,v):
        pf = len(s.pick) >= 8 or s.hold > 0 or s.stopped('load')
        for k,p in enumerate(s.pick): p.u = min(ZONE[k%4],p.u+v*DNF*dt)
        s.b.sort(key=lambda b:-b.s); front = 1e9; ftr = 0; dF = S_DECAP+DCP; dHalt = s.stopped('decap'); samp = s.purge <= 0 and not s.stopped('sniff'); sp = s.sp
        tail = WIN+s.load[-1].wx if s.load and s.load[-1].wx < TP else None
        stops = [p for k,p in (('sniff',S_SNIFF),('vis',S_VIS)) if s.stopped(k)]
        st = (('sniff',S_SNIFF),('vis',S_VIS),('cap',S_CAP),('rej',S_REJ))
        for b in s.b:
            if tail is not None and b.s <= WSTOP+.01 and front > tail: front = tail; ftr = 0
            if b.s < S_REJ and front > S_REJ and s.lane and s.lane[-1].v < -.1: front = S_REJ; ftr = b.tr   # one is still being kicked off
            gp = TP if b.tr and b.tr == ftr or b.s >= ACC else GAP
            if not b.dc and S_DECAP-DCP-.0005 <= front <= dF+.0005: gp = DCP
            f = UPF if b.s < S_FILL-HL else DNF if b.s >= S_FILL+HL-.025 else 1
            t = min(b.s+v*f*dt,front-gp)
            if b.hold: t = b.s
            if b.dw > 0: b.dw -= dt*sp*UPF; t = b.s
            elif samp and b.s < S_SNIFF <= t: t = S_SNIFF; b.dw = .3
            if b.sk:
                pk = S_SNIFF+.7
                if b.s <= pk <= t and not b.ko: t = pk; b.ko = 1e-6
                if b.ko > 0:
                    t = b.s if b.ko > 1e-6 else t; b.ko += dt*sp*UPF/.45
                    if b.ko >= 1: b.gone = True; s.sbin += 1; s.rejected += 1
            if not b.dc and b.s <= dF+.0005 and t > dF: t = dF
            if b.s <= WSTOP+.0005 and t > WSTOP: t = WSTOP
            if dHalt and S_DECAP-DCP-.025 <= b.s <= dF+2*DCP: t = b.s
            for p in stops:
                if b.s <= p-.05 < t: t = p-.05
            if b.s <= S_REJ-.5 < t and s.GateRej(): t = S_REJ-.5
            if b.s < S_REJ <= t and not b.cap and s.kick > 0: t = S_REJ-.01
            took = False
            for k,p in (('leak',S_LEAK),('fill',S_FILL)):
                q = p-HL; inf = s.mc[k].inf
                if b.s < q and inf: t = min(t,max(b.s,q+inf[-1].mz+HL-PT))       # keep one place behind the last one in the infeed
                if b.s < q <= t:
                    if s.SlotTake(k,b,t-q): took = True
                    else: t = q-.0005
            if took: b.mv = 0; b.gone = True; continue
            if b.off > 0: b.off = max(0,b.off-1.6*dt*sp)
            if (pf or len(s.pick) >= 8) and t > PE-.0005: t = PE-.0005
            t = max(t,b.s)
            for k,p in st:
                if not b.gone and b.s < p <= t: s.Process(k,b)
            if not b.gone and t >= PE and not pf and len(s.pick) < 8:
                b.gone = True; b.u = t-PE-(S0+ML); s.pick.append(b)
                if b.d: s.defects += 1
                else: s.racked += 1
            b.mv = t-b.s; b.s = t
            if b.gone: continue
            front = b.s; ftr = b.tr
        s.b = [b for b in s.b if not b.gone]
    def Fix(s):          # the lead fixes everything at once, by the book
        s.scrap = 0 if s.scrap > 60 else s.scrap; s.sbin = 0 if s.sbin >= 8 else s.sbin
        if s.caps < 35: s.caps = 100.
        if min(s.chem,s.rinse) < 35: s.chem = s.rinse = 100.
        if s.st['leak'] == 'trip':
            m = s.mc['leak']; n = sum(b.leak for b in m.plate or []); m.plate = [b for b in m.plate or [] if not b.leak]; s.rejected += n; s.tote += n; s.st['leak'] = 'ok'; s.leakmode = False
        if s.st['vis'] == 'trip':
            s.tote += sum(b.hold for b in s.b); s.b = [b for b in s.b if not b.hold]; s.st['vis'] = 'ok'
        if s.st['sniff'] == 'drift' and s.purge <= 0: s.purge = 3
        if s.st['rej'] == 'trip': s.rejfix = True
    def CapLane(s):
        for b in s.lane: b.cap = True
        s.back = s.back+s.lane[::-1]; s.lane = []; s.st['rej'] = 'ok'
    def Step(s,dt):
        s.T += dt; sp = s.sp; v = 4.25*sp*(.75+s.morale/400)
        if s.purge > 0:
            s.purge -= dt
            if s.purge <= 0: s.st['sniff'] = 'ok'
        s.hold = max(0,s.hold-dt*sp)
        if s.taken: s.feeder = False; s.pick = []; s.taken = False; s.hold = .32
        if s.req:
            s.feeder = False
            if not s.drop[0] and not s.drop[1]: s.TakeDrop(s.req); s.req = 0
        if s.feeder and s.T >= s.delay and not s.drop[0] and not s.drop[1] and s.st['unload'] == 'ok' and s.T-s.lastfeed >= s.cycle/sp: s.lastfeed = s.T; s.TakeDrop()
        if s.feeder and len(s.pick) == 8 and all(p.u >= ZONE[k%4] for k,p in enumerate(s.pick)) and s.st['load'] == 'ok' and s.T-s.lasttake >= s.cycle/sp: s.lasttake = s.T; s.pick = []; s.hold = .32
        s.StepReject(dt); s.StepBelt(dt,v); s.StepDrop(dt,v); s.StepDecap(dt*sp*UPF); s.StepWasher(dt,sp)
        s.StepSlots('leak',dt,v*UPF,sp*UPF); s.StepSlots('fill',dt,v,sp)
        s.free = not s.drop[0] and not s.drop[1] and not s.req; s.ready = len(s.pick) == 8 and all(p.u >= ZONE[k%4] for k,p in enumerate(s.pick))
        if s.autofix: s.Fix()
    # -- where every bottle is drawn (x, z, y up, size), same as SLLine.cpp
    def Places(s):
        o = {}
        i = len(PTS)-2
        for b in s.b:
            while i and PTS[i][2] > b.s: i -= 1
            a,c = PTS[i],PTS[i+1]; f = (b.s-a[2])/(c[2]-a[2]); x = a[0]+(c[0]-a[0])*f-b.off; k = .565*ease(b.ko/.75)
            o[b.id] = (x+k,a[1]+(c[1]-a[1])*f,1.03-.85*ease((b.ko-.35)/.65),1)
        for l,ln in enumerate(s.drop):
            for b in ln: o[b.id] = (1-b.u,9+(LW*(1-ease((b.u-S0)/ML)) if l else 0),1.03,1)
        for k,b in enumerate(s.pick): o[b.id] = (15+(LW*ease((b.u+S0+ML)/ML) if k > 3 else 0),9+b.u,1.03,1)
        for k,(cx,cz,fl,n) in dict(leak=(-17.675,-8.5,-1,1),fill=(15,-8,1,-1)).items():
            m = s.mc[k]
            for b in m.inf+(m.new or [])+(m.oldp or [])+(m.plate or [])+m.out:
                L = 1-(b.mz+HL)/LEAD if b.mL == 0 and b.mz < -SEND else 2-(b.mz-SEND)/LEAD if b.mL == 2 and b.mz > SEND else b.mL
                o[b.id] = (cx+n*XO*(L-1),cz+fl*b.mz,1.03,1)
        for b in [b for r in s.rows for b in r or []]+(s.load or [])+s.wout: o[b.id] = (-7+b.wx,-12.5+b.wz,1.03,1-.12*min(1,max(0,min((b.wx+.9)/.7,(WLEN-b.wx)/.4))))
        for b in s.lane+s.back: a = math.atan(.14/2.5); o[b.id] = (15-.45-b.v*math.cos(a),3,1.003-b.v*math.sin(a),1)
        return o
WCORNER,W_LEADIN = .15,.25
def run(secs=270,every=8,dt=1/60,watch=False,events=None,**k):
    s = Line(**k); prev = {}; worst = (9,); jump = (0,); n = int(round(secs/dt))
    for i in range(n):
        if events: events(s)
        s.Step(dt)
        if watch:
            p = s.Places()
            for q,a in p.items():
                b = prev.get(q)
                if b:
                    d = math.dist(a[:3],b[:3])
                    if d > jump[0]: jump = (round(d,3),round(s.T,2),q,[round(t,2) for t in b],[round(t,2) for t in a])
            prev = p
            if i%every == 0:
                g = {}
                for q,a in p.items(): g.setdefault((int(a[0]//.5),int(a[1]//.5)),[]).append((q,a))
                for (cx,cz),L in g.items():
                    near = [e for dx in (-1,0,1) for dz in (-1,0,1) for e in g.get((cx+dx,cz+dz),())]
                    for q,a in L:
                        for r,c in near:
                            if r > q and abs(a[2]-c[2]) < .5:
                                d = math.hypot(a[0]-c[0],a[1]-c[1])-.331*(a[3]+c[3])/2
                                if d < worst[0]: worst = (round(d,3),round(s.T,2),(q,r),[round(t,2) for t in a],[round(t,2) for t in c])
    s.worst = worst; s.jump = jump; return s

class Arms:             # lane 2's own rules (check_robots.py) working on this line, through the shared state only
    def __init__(s,line): s.l = line; s.early = 0; s.sets = []; s.picks = []
    def free(s,t): return s.l.free and not s.l.req
    def ready(s,t): return s.l.ready and not s.l.taken
    def drop(s,t,n): s.early += bool(s.l.req or s.l.drop[0] or s.l.drop[1]); s.l.req = n; s.sets.append(t)
    def take(s,t): s.early += len(s.l.pick) != 8; s.l.taken = True; s.picks.append(t)
def with_robots(**k):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','2-robots','check_robots.py'); src = open(p,encoding='utf-8').read()
    ns = {'__file__':p,'__name__':'robots'}; exec(compile(src[:src.index("print('--- arm reach')")],p,'exec'),ns)
    l = []; box = {}
    def ev(s):
        if not l: l.append(1); s.arms = Arms(s); s.rob = ns['Sim'](s.arms)
        s.rob.step(sp=s.sp)                                                    # order 20, then lane 1 at order 30
        if s.pick and s.hold > 0 and not s.taken: s.arms.early += 1            # nobody may be in the zone while the head lifts clear
    return run(events=ev,**k)

def main():
    t0 = time.time(); random.seed(7); d = lambda a: sorted(y-x for x,y in zip(a,a[1:]))
    ok = lambda name,good,text: print(('PASS ' if good else 'MISS ')+name+': '+text)
    L = sum(math.dist(a[:2],b[:2]) for a,b in zip(PTS,PTS[1:])); ok('belt length',abs(L-113.58) < .02,f'{L:.2f} m (want 113.58)')
    s = run(luck=0,watch=True); f,w = d(s.mc['fill'].pushes),d(s.idx)
    ok('racked, faults off, 270 s at 1x',300 <= s.racked <= 345,f'{s.racked} (want about 320), defects {s.defects}')
    ok('filler cycle',abs(f[len(f)//2]-9.02) < .02,f'{f[len(f)//2]:.2f} s for 12 (want 9.02), range {f[0]:.2f} to {f[-1]:.2f}')
    ok('washer cycle',abs(w[0]-8.1) < .02,f'{w[0]:.2f} s a row when it need not wait (want 8.1), middle {w[len(w)//2]:.2f}')
    ok('nothing teleports',s.jump[0] < .2,f'largest move in one 1/60 s step {s.jump[0]} m'); ok('nothing overlaps',s.worst[0] > -.05,f'deepest overlap {-s.worst[0]:.3f} m at {s.worst[1]} s {s.worst[3]} {s.worst[4]}')
    n = [run() for _ in range(3)]; ok('racked, real chances, fixed at once',300 <= sum(x.racked for x in n)/3 <= 345,f'{[x.racked for x in n]}, defects {[x.defects for x in n]}, trips {[x.trips for x in n]}')
    s = run(luck=0,sp=1.6); print('     line speed 1.6: racked',s.racked)
    def nocaps(s): s.caps = 0 if 60 < s.T < 90 else s.caps
    s = run(150,luck=0,events=nocaps,watch=True); ok('hopper empty for 30 s',s.trips.get('rej',0) > 0 and s.racked > 100,f'racked {s.racked}, spilled {s.spilled}, trips {s.trips}, lane {len(s.lane)}, overlap {s.worst}, jump {s.jump}')
    def bad(s):
        if not hasattr(s,'did') and s.T > 30 and s.drop[1]: s.did = 1; s.drop[0][0].leak = s.drop[1][2].bad = s.drop[1][3].dirty = True
    s = run(120,luck=1e-9,events=bad,watch=True); ok('one leaking, one smelly, one dirty',s.trips == dict(leak=1,vis=1),f'trips {s.trips}, sniffer bin {s.sbin}, tote {s.tote}, defects {s.defects}, racked {s.racked}, overlap {s.worst[0]} at {s.worst[1]} {s.worst[3:]}, jump {s.jump}')
    for sp in (1,1.6):
        s = with_robots(luck=0 if sp == 1 else 1,sp=sp,watch=sp == 1); a = s.arms; g = lambda q: sum(y-x for x,y in zip(q,q[1:]))/(len(q)-1)
        ok(f'with lane 2 arms, {sp}x',a.early == 0 and s.racked >= 300,f'racked {s.racked}, set down {s.unloaded}, picks {len(a.picks)} every {g(a.picks):.2f} s, set-downs {len(a.sets)} every {g(a.sets):.2f} s, out of turn {a.early}, racks shipped {s.rob.shipped}'+(f', overlap {-s.worst[0]:.3f} m, jump {s.jump[0]}' if sp == 1 else f', trips {s.trips}'))
    print(f'{time.time()-t0:.0f} s')
if __name__ == '__main__': main()
