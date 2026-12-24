import dev; r = dev.r; s = ['wait 2', 'SL.Set Luck 0', 'SL.Warm 58', 'wait 1']; M = 'unload decap leak leaker visual fill reject load dose motor0 motor1 motor2'.split()
for m in M: s += ['SL.Warm 1', 'SL.Set T 60', 'SL.Set Luck 0', 'SL.Mini ' + m, 'until Play 5', 'wait 1', 'shot standalone/dev/dev_mini_' + m, 'SL.Tap Escape', 'until Off 5', 'wait .3']
dev.run('dev_minipics', s + ['quit'], res=(1920, 1080), game_args=())
