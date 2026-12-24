r"""Drives the packaged game without the real mouse, keyboard or screen: it runs on its own hidden Windows desktop, gets window messages to its own handle, and only that window is photographed.
drive.py <steps.txt> [--dir folder with "Shift Lead.exe"] [--flags "..."]
steps: wait s | shot name | down KEY | up KEY | key KEY [s] | click x y (part of the window, 0..1) | move x y | info | close | quit(kill)"""
import ctypes as C, ctypes.wintypes as W, sys, time, struct, zlib, os, subprocess, csv
R='C:/Users/justi/Desktop/Shift Lead Unreal'; u=C.WinDLL('user32',use_last_error=True); k=C.WinDLL('kernel32',use_last_error=True); g=C.WinDLL('gdi32',use_last_error=True); u.SetProcessDpiAwarenessContext(C.c_void_p(-4))
class SI(C.Structure): _fields_=[('cb',W.DWORD),('a',W.LPWSTR),('lpDesktop',W.LPWSTR),('t',W.LPWSTR)]+[(f'd{i}',W.DWORD) for i in range(8)]+[('w',W.WORD),('w2',W.WORD),('p',C.c_void_p),('i',W.HANDLE),('o',W.HANDLE),('e',W.HANDLE)]
class PI(C.Structure): _fields_=[('hp',W.HANDLE),('ht',W.HANDLE),('pid',W.DWORD),('tid',W.DWORD)]
u.CreateDesktopW.restype=W.HANDLE; u.CreateDesktopW.argtypes=[W.LPCWSTR,W.LPCWSTR,C.c_void_p,W.DWORD,W.DWORD,C.c_void_p]; u.SetThreadDesktop.argtypes=[W.HANDLE]; u.CloseDesktop.argtypes=[W.HANDLE]
for f in ('GetDC','CreateCompatibleDC','CreateCompatibleBitmap','SelectObject'): getattr(u if f=='GetDC' else g,f).restype=W.HANDLE
u.GetDC.argtypes=[W.HWND]; g.CreateCompatibleDC.argtypes=[W.HDC]; g.CreateCompatibleBitmap.argtypes=[W.HDC,C.c_int,C.c_int]; g.SelectObject.argtypes=[W.HDC,W.HANDLE]; u.PrintWindow.argtypes=[W.HWND,W.HDC,W.UINT]; g.GetDIBits.argtypes=[W.HDC,W.HANDLE,W.UINT,W.UINT,C.c_void_p,C.c_void_p,W.UINT]; g.DeleteObject.argtypes=[W.HANDLE]; g.DeleteDC.argtypes=[W.HDC]; u.ReleaseDC.argtypes=[W.HWND,W.HDC]
u.SetWindowPos.argtypes=[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT]; u.ClientToScreen.argtypes=[W.HWND,C.c_void_p]; u.GetWindowRect.argtypes=[W.HWND,C.c_void_p]; u.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]; u.SendMessageTimeoutW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM,W.UINT,W.UINT,C.c_void_p]
CB=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM); u.EnumDesktopWindows.argtypes=[W.HANDLE,CB,W.LPARAM]
def procs(): return {int(r[1]):r[0] for r in csv.reader(subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,errors='replace').stdout.splitlines()) if len(r)>1 and r[0].lower().startswith(('unrealeditor','shiftleadgame','shift lead'))}
VK=dict(ENTER=13,ESC=27,SPACE=32,LEFT=37,UP=38,RIGHT=39,DOWN=40,SHIFT=0x10,TAB=9)
def windows(desk):
    o=[]
    def f(h,_):
        n=C.create_unicode_buffer(200); c=C.create_unicode_buffer(200); p=W.DWORD(); u.GetWindowTextW(h,n,200); u.GetClassNameW(h,c,200); u.GetWindowThreadProcessId(h,C.byref(p)); r=W.RECT(); u.GetClientRect(h,C.byref(r)); o.append((h,c.value,n.value,p.value,bool(u.IsWindowVisible(h)),r.right,r.bottom)); return True
    u.EnumDesktopWindows(desk,CB(f),0); return o
def picture(h,path):
    r=W.RECT(); u.GetClientRect(h,C.byref(r)); w,hh=r.right,r.bottom; dc=u.GetDC(h); m=g.CreateCompatibleDC(dc); b=g.CreateCompatibleBitmap(dc,w,hh); g.SelectObject(m,b); ok=u.PrintWindow(h,m,3)      # client only + full content
    bi=struct.pack('<IiiHHIIiiII',40,w,-hh,1,32,0,0,0,0,0,0)+b'\0'*16; buf=C.create_string_buffer(w*hh*4); bb=C.create_string_buffer(bi); g.GetDIBits(m,b,0,hh,buf,bb,0); g.DeleteObject(b); g.DeleteDC(m); u.ReleaseDC(h,dc)
    raw=bytearray(buf.raw); raw[0::4],raw[2::4]=raw[2::4],raw[0::4]; raw[3::4]=b'\xff'*(w*hh); rows=b''.join(b'\0'+bytes(raw[y*w*4:(y+1)*w*4]) for y in range(hh))
    ch=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); os.makedirs(os.path.dirname(path),exist_ok=True); open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,hh,8,6,0,0,0))+ch(b'IDAT',zlib.compress(rows,3))+ch(b'IEND',b''))
    s=buf.raw[1::4*997]; print(f'   picture {os.path.basename(path)} {w}x{hh} PrintWindow {ok} mean {sum(s)/max(1,len(s)):.1f} spread {max(s)-min(s)}',flush=True)
if __name__=='__main__':
    A=sys.argv; opt=lambda n,d: A[A.index(n)+1] if n in A else d
    if procs(): print('NOT STARTED, open already',procs()); sys.exit(9)
    D=opt('--dir',R+'/build/standalone/out/Windows'); flags=opt('--flags','-saveddirsuffix=Test -nosound -windowed -ResX=1920 -ResY=1080')
    desk=u.CreateDesktopW('SLTest',None,None,0,0x10000000,None); assert desk and u.SetThreadDesktop(desk),C.get_last_error()
    si=SI(); si.cb=C.sizeof(SI); si.lpDesktop='SLTest'; pi=PI(); cl=C.create_unicode_buffer(f'"{D}/{opt("--exe","Shift Lead.exe")}" {flags}'); assert k.CreateProcessW(None,cl,None,None,False,0,None,D,C.byref(si),C.byref(pi)),C.get_last_error(); t0=time.time(); print('started',pi.pid,flush=True); win=None
    while time.time()-t0<90 and not win:
        time.sleep(1); L=[x for x in windows(desk) if x[1]=='UnrealWindow' and x[4]]; win=L[-1] if L else None
    print('window',win,f'after {time.time()-t0:.0f} s',flush=True)
    if not win: print(windows(desk))
    h=win[0] if win else 0; pid=win[3] if win else 0; post=lambda m,w=0,l=0: u.PostMessageW(h,m,w,l)
    if h: post(0x1C,1); post(6,1); post(7)            # tells the window it is the active one
    code=lambda n: VK.get(n,ord(n[0])); lp=lambda v,up: (1|(u.MapVirtualKeyW(v,0)<<16)|((1<<24) if 37<=v<=40 else 0)|(0xC0000000 if up else 0))
    def at(x,y):
        r=W.RECT(); u.GetClientRect(h,C.byref(r)); return (int(float(y)*r.bottom)<<16)|int(float(x)*r.right)
    for s in open(A[1],encoding='utf-8').read().splitlines():
        s=s.split('#')[0].strip()
        if not s: continue
        a=s.split(); print(f'{time.time()-t0:6.1f} {s}',flush=True)
        if not procs() : print('   GAME HAS ENDED'); break
        if a[0]=='wait': time.sleep(float(a[1]))
        elif a[0]=='shot': picture(h,f'{R}/build/shots/standalone/{a[1]}.png')
        elif a[0]=='down': post(0x100,code(a[1]),lp(code(a[1]),0))
        elif a[0]=='up': post(0x101,code(a[1]),lp(code(a[1]),1))
        elif a[0]=='key': v=code(a[1]); post(0x100,v,lp(v,0)); time.sleep(float(a[2]) if len(a)>2 else .08); post(0x101,v,lp(v,1)); time.sleep(.15)
        elif a[0]=='keys':                                # keys A+B s1 C s2: holds A and B, after s1 taps C, lets go after s2
            V=[code(x) for x in a[1].split('+')]; [post(0x100,v,lp(v,0)) for v in V]; time.sleep(float(a[2])); v=code(a[3]); post(0x100,v,lp(v,0)); time.sleep(.1); post(0x101,v,lp(v,1)); time.sleep(float(a[4])); [post(0x101,v,lp(v,1)) for v in V]
        elif a[0] in('click','move'):
            q=at(a[1],a[2]); c=W.POINT(); ok=u.GetCursorPos(C.byref(c)); o=W.POINT(q&0xffff,q>>16); u.ClientToScreen(h,C.byref(o)); r=W.RECT(); u.GetWindowRect(h,C.byref(r))
            if a[0]=='click': u.SetWindowPos(h,None,r.left+(c.x if ok else 0)-o.x,r.top+(c.y if ok else 0)-o.y,0,0,0x15); print('   pointer of this desktop',ok,c.x,c.y,'window moved under it'); time.sleep(.5)      # a button only counts a click with the pointer over it: the hidden window goes to the pointer, the pointer stays
            post(0x200,0,q); time.sleep(.2)
            if a[0]=='click': post(0x201,1,q); time.sleep(.08); post(0x202,0,q); time.sleep(.2)
        elif a[0]=='info': print('  ',windows(desk),procs())
        elif a[0]=='alive': print('   still running, answers messages:',bool(u.SendMessageTimeoutW(h,0,0,0,2,3000,C.byref(C.c_size_t()))))
        elif a[0]=='close': post(0x10)
        elif a[0]=='quit': break
    P=procs(); print('processes at the end',P)
    if P and 'keep' not in A:
        for p in ([pid,pi.pid] if pid else [pi.pid]): subprocess.run(['taskkill','/PID',str(p),'/F'],capture_output=True)
        time.sleep(1); print('stopped ours; left',procs())
    ec=W.DWORD(); k.GetExitCodeProcess(W.HANDLE(pi.hp),C.byref(ec)); print('exit code of the starter',ec.value)
