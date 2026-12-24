"""How each face changes. Head units are cm of the un-scaled head: x = their left, y = up from the middle of the eyes, z = forward."""
from lib import *
def nose(P,wx,wy,wz,z0,base=-4.3,xr=(3.9,2.5)):
    """width, height and reach of the lower nose, melting into bridge, cheeks and lip"""
    x,y,z=P.T; X=np.abs(x); side=ss(xr[0],xr[1],X)*ss(8.0,8.9,z); lo=ss(-6.2,-4.3,y)*side; W=lo*ss(-.6,-2.9,y); Z=lo*ss(.2,-2.6,y)
    zb=z0-.42*np.clip(X-.6,0,2)**1.1
    return np.stack([x*(1-(1-wx)*W),y-(1-wy)*(y-base)*lo*ss(.5,-2.2,y)*ss(-6.0,-4.3,y),z-(1-wz)*(.2*np.logaddexp(0,(z-zb)/.2))*Z],1)
def crew(P):
    P=nose(P,.785,.90,.80,9.3)
    P=push(P,(1.95,-3.15,9.7),(.55,.5,.9),(-.10,-.10,-.16))          # wings lower and set back from the tip
    P=push(P,(2.05,-4.15,9.4),(.50,.40,.9),(-.10,.12,-.05))         # round the lower outer corner of the wings
    P=push(P,(1.02,-3.0,10.9),(.30,.55,.8),(0,0,-.13))               # groove between tip and wing
    P=push(P,(0,-3.9,11.0),(.65,.55,.9),(0,-.17,0),False)            # tip a touch lower than the wings
    P=push(P,(0,-1.3,10.0),(.55,1.1,1.3),(0,0,.10),False)            # clearer bridge
    P=push(P,(0,-6.3,10.3),(3.0,1.7,2.2),(0,0,-.34),False)           # mouth area follows the smaller nose
    return P
def lead(P):
    P=lid(P,6.5,1.5)
    x,y,z=P.T; X=np.abs(x); f=ss(-5.,3.5,z)*ss(-14.5,-10.5,y)
    P=np.stack([x*(1-.075*ss(-1.0,-10.5,y)*f),y+.40*ss(-6.0,-11.5,y)*f*ss(1,6,z),z],1)       # lower face lighter, chin shorter
    P=nose(P,.91,.94,.76,9.55)
    P=push(P,(0,-3.7,11.6),(.8,.8,1.2),(0,-.14,0),False)
    P=push(P,(2.75,-6.6,8.6),(1.0,.9,1.6),(-.16,-.24,0))                       # the smirk: corners down and in
    P=push(P,(2.6,2.1,8.6),(2.4,1.0,2.),(0,.16,-.12))                         # brow higher and softer
    x,y,z=P.T; P=np.stack([x,y-.55*ss(3.0,6.5,y)*ss(12.0,8.0,y)*ss(-1,4,z),z],1)        # hairline lower
    return P
def driver(P):
    P=lid(P,7.,1.)
    P=nose(P,.83,.91,.80,9.6)
    return P
SHAPE=dict(crew=crew,lead=lead,driver=driver)
