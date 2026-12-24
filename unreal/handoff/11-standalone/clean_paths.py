r"""Blanks the private folder part of source and compiler paths inside the packaged Shipping exe.
clean_paths.py <exe> [write]     without "write" it only looks. Only strings with \Users\<this user>\ in them count; the file length never changes.
Prints offsets and file names, never the private part. Refuses everything if one of them is not a zero-ended path (or list of path=path)."""
import sys, re, os
p=sys.argv[1]; write='write' in sys.argv[2:]; user=os.environ['USERNAME']; b=bytearray(open(p,'rb').read()); n0=len(b); plan=[]; bad=0
for enc,w in(('utf-8',1),('utf-16',2)):
    z=b'\\x00' if w==2 else b''; C=lambda s: b''.join((b'[\\\\/]' if c in '\\/' else re.escape(c.encode()))+z for c in s); rx=re.compile(C('\\users\\'+user.lower()+'\\'),re.I); starts=set()
    for m in rx.finditer(bytes(b)):
        ok=lambda j: 0<=j<n0-w+1 and 32<=b[j]<127 and (w==1 or b[j+1]==0); s=m.start(); e=s
        while ok(s-w): s-=w
        while ok(e): e+=w
        if s in starts: continue
        starts.add(s); t=bytes(b[s:e:w]).decode('ascii'); fine=b[e:e+w]==b'\0'*w and '\\users\\'+user.lower()+'\\' in t.lower().replace('/','\\')
        parts=re.findall(r'[A-Za-z]:[\\/][^=;<>"|?*]*',t); rest=re.sub(r'[A-Za-z]:[\\/][^=;<>"|?*]*','',t); print(f'offset {s} {enc} length {len(t)}: {len(parts)} path(s), last name "{re.split(r"[\\/]",t)[-1] if len(parts)==1 else "-"}", other characters {len(rest)}')
        if not(fine and parts and len(rest)<=40): print('   NOT ONLY PATHS'); bad+=1; continue
        def blank(q):                                   # keeps drive letter, slashes and the file name
            q=q.group(0); i=max(q.rfind('\\'),q.rfind('/')); return q[:3]+''.join(c if c in '\\/' else 'x' for c in q[3:i])+q[i:]
        new=re.sub(r'[A-Za-z]:[\\/][^=;<>"|?*]*',lambda q: blank(q) if user.lower() in q.group(0).lower() else q.group(0),t); assert len(new)==len(t); plan.append((s,w,new))
if bad: print('nothing written'); sys.exit(1)
if write:
    for s,w,new in plan:
        for k,c in enumerate(new): b[s+k*w]=ord(c)
    assert len(b)==n0; open(p,'wb').write(b); print('changed',len(plan),'strings, length unchanged',n0)
