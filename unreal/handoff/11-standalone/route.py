import dev, sys; r = dev.r
s = ['wait 3', 'SL.Click Start Game', 'wait 1', 'SL.AutoFix 1', 'SL.Set Luck 0']
for i, p in enumerate(['1000 -15', '1960 -15', '2300 -15', '2500 800', '2700 1650', '3900 1650', '4300 1885', '5400 1885']): s += ['goto ' + p, f'SL.State p{i}']
s += ['face 270', 'wait 1', 'shot standalone/dev/route_barcode', 'SL.Go 300 -200 270 -7', 'wait .5']
for i, p in enumerate(['-300 600', '-300 1200', '300 1900', '800 1950', '1335 1950']): s += ['goto ' + p, f'SL.State q{i}']
s += ['face 270', 'wait 1', 'SL.State eye', 'shot standalone/dev/route_eye']
L = dev.run('dev_route', s + ['wait .3', 'quit'], res=(1280, 720), game_args=())
for l in L:
    if 'SL State' in l or 'STUCK' in l: print(l[24:150])
