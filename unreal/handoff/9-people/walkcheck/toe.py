# tries another height for the first swing key of Walk; writes nothing but numbers. WHO=lead|crew
import sys,os; sys.dont_write_bytecode=True; sys.path.insert(0,'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/walk2')
import gaits; from gaits import *
def low(p,s): return sole(p,s)*125
for y,a,d in ((19.5,16.5,40),(22,16.5,40),(24,18,40),(22,18,34),(23,18,34)):
    g=dict(WALK); g['air']=[(.70,-31,y,d),(.80,-2,a,14),(.90,27,12.5,-10)]; f=make(g); L=[(u,low(f(u),'Left')) for u in np.arange(.58,1.0,.02)]; S=[f(i/30) for i in range(31)]
    print('TOE',(y,a,d),'height cm at', ' '.join('%.2f:%.1f'%x for x in L),'| ankle step max cm',round(max((S[i+1].pos('LeftFoot')-S[i].pos('LeftFoot')).length*100 for i in range(30)),1),'leg short',round(max(f.short),1))
