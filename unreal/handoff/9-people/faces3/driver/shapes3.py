"""The polish on top of the faces2 shapes: lids, mouth. Every man has his own numbers."""
from shapes2 import *
C=np.array([3.2,0,6.85])
def lidskin(P,thick,mar,w=1.75):
    """thicker lids: the skin next to the opening stands further off the eyeball (cm), upper lid most"""
    d=P-C; d[:,0]=np.abs(P[:,0])-3.2; R=np.linalg.norm(d,axis=1)+1e-9; a=np.degrees(np.arctan2(d[:,1],d[:,2])); f=np.clip(1-(d[:,0]/w)**2,0,1)*ss(2.5,1.75,R)*ss(1.47,1.58,R)*ss(0,.5,d[:,2])
    g=f*(thick*ss(4,14,a)*ss(60,28,a)+mar*ss(-6,-14,a)*ss(-45,-24,a)); D=d/R[:,None]; D[:,0]*=np.sign(P[:,0]); return P+D*g[:,None]
def droop(P,deg):
    """outer half of the upper lid a little lower than the inner half (older, heavier eye)"""
    X=np.abs(P[:,0])-3.2; y,z=P[:,1],P[:,2]-6.85; R=np.sqrt(X*X+y*y+z*z); a=np.degrees(np.arctan2(y,z)); t=np.radians(-deg*np.exp(-((X-.75)/.65)**2)*ss(3.0,1.9,R)*ss(-.2,.6,z)*ss(-3,8,a)*ss(62,20,a)); c,s=np.cos(t),np.sin(t); return np.stack([P[:,0],y*c+z*s,z*c-y*s+6.85],1)
def skull(P):
    """the bought head has the volume of a thick cap of hair built in: sides and back of the skull in, so that the real hair has room"""
    x,y,z=P.T; X=np.abs(x); a=ss(-3.6,2.6,y)*ss(12.,7.5,y)*ss(6.2,1.5,z)*ss(1.5,6.5,X); b=ss(-3.5,2.,y)*ss(12.5,8.,y)*ss(-3.,-9.,z)
    return np.stack([x-np.sign(x)*.72*a,y,z+.95*b],1)
def lead3(P):
    P=lead(P); P=lid(P,-1.2,.2); P=lidskin(P,.075,.03)
    P=push(P,(2.55,-6.55,9.0),(.95,.85,1.6),(.02,-.205,0))              # corners level
    P=push(P,(3.3,-5.3,8.4),(1.0,1.3,1.8),(0,-.05,-.10))              # the fold of the half-smile flatter
    return skull(P)
def driver3(P):
    P=driver(P); P=lid(P,-1.6,-.4); P=droop(P,1.6); P=lidskin(P,.10,.045); return P
SHAPE=dict(lead=lead3,driver=driver3)
