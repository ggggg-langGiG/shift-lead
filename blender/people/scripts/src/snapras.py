from numba import njit
import math
@njit
def ras(p, f, s, col, Z, I):
    H, W = Z.shape
    for i in range(len(f)):
        a, b, c = p[f[i,0]], p[f[i,1]], p[f[i,2]]; ar = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar) < 1e-9: continue
        for y in range(max(0,int(math.ceil(min(a[1],b[1],c[1])))), min(H-1,int(max(a[1],b[1],c[1])))+1):
            for x in range(max(0,int(math.ceil(min(a[0],b[0],c[0])))), min(W-1,int(max(a[0],b[0],c[0])))+1):
                u = ((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/ar; v = ((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/ar
                if u >= -1e-6 and v >= -1e-6 and u+v <= 1.000001:
                    z = a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                    if z > Z[y,x]:
                        Z[y,x] = z
                        for k in range(3): I[y,x,k] = col[k]*s[i]
