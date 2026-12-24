"""Every fault of the visual inspection in front of four wall colours, on the same bottles. wall.py [round]"""
import sys; sys.path.insert(0, 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/10-fixes/5-unreal')
import run as r
COL = dict(old='aab4be', A='7a838c', mid='6c757e', B='5f6871')
KIND = ['candy', 'butt', 'cap', 'leaf', 'bug', 'straw', 'coin', 'tape']
F = {i: k for i, k in enumerate(KIND)} | {8: 'sticker'} | {10 + i: k + '_side' for i, k in enumerate(KIND)}
def steps(rnd):
    s = r.START + ['SL.Go 300 -200 90', 'wait .5']
    for n, name in F.items():
        s += ['SL.Set T 60', 'SL.Set Luck 0', 'SL.Set CapHopper 100', f'SL.VisualShow {n}', 'SL.VisualWall aab4be', 'SL.Mini visual', 'until Play 4', 'wait .5']
        for t in range(4 if n == 8 else 1):
            for c, h in COL.items(): s += [f'SL.VisualWall {h}', 'wait .3', f'shot fixes1/wall/{name}{t or ""}_r{rnd}_{c}']
            if n == 8: s += ['wait 1.2']
        s += [f'SL.Audit {name} all', 'SL.Tap Escape', 'until Off 5', 'wait .1']
    return s
def control():
    s = r.START + ['SL.Go 300 -200 90', 'wait .5', 'SL.VisualShow 3']
    for c, h in COL.items():
        s += ['SL.Set T 60', f'SL.VisualWall {h}', 'SL.Mini visual', 'until Play 4', 'wait .5', 'SL.Right', 'SL.Right', 'wait .4', f'shot fixes1/wall/marked_{c}', 'SL.MiniSolve', 'wait .35', f'shot fixes1/wall/solved_{c}', 'until Result 6', 'until Off 6', 'wait .1']
    return s + ['SL.VisualShow -1', 'SL.VisualWall 5f6871', 'SL.Set CapHopper 100', 'SL.Mini reject', 'until Play 4', 'wait .5', 'shot fixes1/after_kickout', 'SL.Tap Escape', 'until Off 4']
if __name__ == '__main__':
    import os; os.makedirs(r.OUT + '/wall', exist_ok=True)
    for a in sys.argv[1:]:
        L = r.run('wall_' + a, (control() if a == 'control' else steps(a)) + ['wait .3', 'quit'], extra=r.FIX, limit=400)
        for l in L:
            if 'Bottle 1' in l: print(l[:220])
    if r.TROUBLE: print('TROUBLE', r.TROUBLE); sys.exit(1)
