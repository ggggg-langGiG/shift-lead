"""Read and patch a glb in place: only the bytes of head positions, normals and pictures change."""
import json, struct, numpy as np
CT={5126:('<f4',4),5123:('<u2',2),5121:('u1',1),5125:('<u4',4)}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
class Glb:
    def __init__(s,p):
        b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+n]); m=struct.unpack('<I',b[20+n:24+n])[0]; s.bin=bytearray(b[28+n:28+n+m])
        s.views=[bytes(s.bin[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]) for v in s.j['bufferViews']]
        s.prims={s.j['materials'][q['material']]['name']:q for me in s.j['meshes'] for q in me['primitives']}
    def acc(s,i):
        a=s.j['accessors'][i]; t,z=CT[a['componentType']]; c=NC[a['type']]; assert 'byteStride' not in s.j['bufferViews'][a['bufferView']]
        return np.frombuffer(s.views[a['bufferView']],t,a['count']*c,a.get('byteOffset',0)).reshape(a['count'],c)
    def setacc(s,i,v):
        a=s.j['accessors'][i]; v=np.asarray(v,CT[a['componentType']][0]); assert v.shape==(a['count'],NC[a['type']]); assert a.get('byteOffset',0)==0
        s.views[a['bufferView']]=v.tobytes()
        if 'min' in a: a['min']=[float(x) for x in v.min(0)]; a['max']=[float(x) for x in v.max(0)]
    def img(s,name): return s.views[[i for i in s.j['images'] if i['name']==name][0]['bufferView']]
    def setimg(s,name,data,mime):
        i=[i for i in s.j['images'] if i['name']==name][0]; s.views[i['bufferView']]=data; i['mimeType']=mime
    def save(s,p):
        out=bytearray()
        for v,d in zip(s.j['bufferViews'],s.views):
            while len(out)%4: out.append(0)
            v['byteOffset']=len(out); v['byteLength']=len(d); out+=d
        while len(out)%4: out.append(0)
        s.j['buffers'][0]['byteLength']=len(out); js=json.dumps(s.j,separators=(',',':')).encode()
        while len(js)%4: js+=b' '
        open(p,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(out))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(out),0x004E4942)+out)
