"""Every surface of the car: colour, roughness, metal. The source uses them one by one, the game version puts all the small
ones into one 'Trim' material with a little colour table, plus Paint, Glass and Lamps."""
import scene as K
T = dict(  # name: colour, roughness, metal
 Cladding=((.017, .017, .018), .55, 0), GlossBlack=((.006, .006, .007), .12, 0), SatinSilver=((.42, .43, .44), .34, 1), SatinDark=((.10, .105, .11), .35, .9), Chrome=((.80, .81, .82), .09, 1), Steel=((.5, .5, .51), .3, 1),
 Black=((.007, .007, .007), .8, 0), CabinDark=((.050, .050, .053), .8, 0), Headliner=((.17, .168, .16), .95, 0), Carpet=((.034, .034, .035), .95, 0), Seat=((.055, .053, .051), .5, 0), SeatInsert=((.20, .185, .165), .65, 0), Screen=((.010, .013, .018), .08, 0),
 Reflector=((.36, .012, .014), .22, 0), LampBlack=((.012, .012, .013), .3, 0), LampRedInner=((.10, .004, .006), .25, .3), LampClear=((.75, .75, .76), .2, .4), MirrorGlass=((.85, .87, .9), .03, 1), Tyre=((.018, .018, .0185), .78, 0),
 RimFace=((.55, .56, .58), .24, 1), RimDark=((.03, .031, .034), .35, .6), Disc=((.42, .42, .43), .32, 1), Caliper=((.16, .165, .17), .4, .5), Plate=((.86, .87, .88), .35, 0), Ink=((.02, .05, .16), .5, 0))
LAMP = dict(LampWhite=((.9, .92, .95), (1, 1, 1), .9), LampRedLit=((.75, .02, .02), (1, .02, .02), .7))
GLASS = dict(Glass=(.22, .25, .24, .15), GlassDark=(.012, .013, .014, .62), LampGlass=(.45, .47, .49, .10), LensGlass=(.55, .62, .72, .35), LampRed=(.42, .012, .014, .62))   # game: colour + how solid
CLEAR = dict(Glass=(.86, .90, .885), GlassDark=(.30, .315, .32), LampGlass=(.96, .97, .98), LensGlass=(.75, .82, .92), LampRed=(.62, .03, .035))          # source: colour of the light let through
PAINT = (.0025, .0028, .0034)
ALIAS = dict(PlateF='Plate', PlateR='Plate')
def source():
    M = {k: K.pmat(k, *v[:2], v[2], coat=.5 if k == 'GlossBlack' else 0) for k, v in T.items()}
    M['Paint'] = K.pmat('PaintBlack', PAINT, .5, 0, 1, spec=.15)
    for k, (c, e, s) in LAMP.items(): M[k] = K.pmat(k, c, .3, emit=(*e, s))
    for k, c in CLEAR.items(): M[k] = K.glass(k, c)
    for a, b in ALIAS.items(): M[a] = M[b]
    return M
