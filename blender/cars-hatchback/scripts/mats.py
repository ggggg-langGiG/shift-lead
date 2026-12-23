"""Plain material values: colour (linear), roughness, metallic."""
MAT = dict(LensGlass=((.42, .48, .56), .06, 0), Paint=((.074, .078, .083), .30, 0), Cladding=((.017, .017, .018), .55, 0), GlossBlack=((.007, .007, .008), .14, 0), SatinDark=((.10, .105, .11), .35, .9), SteelDark=((.30, .30, .31), .25, 1), Steel=((.5, .5, .51), .3, 1), Black=((.007, .007, .007), .8, 0), CabinDark=((.022, .022, .024), .85, 0), Seat=((.035, .034, .034), .6, 0),
 LampBlack=((.012, .012, .013), .3, 0), LampWhite=((.9, .92, .95), .3, 0), LampRedInner=((.16, .006, .008), .22, 0), LampRedLit=((.85, .03, .03), .3, 0), LampClear=((.75, .75, .76), .2, .4), LampRed=((.35, .012, .014), .15, 0), MirrorGlass=((.80, .83, .87), .05, 1), Glass=((.012, .014, .015), .06, 0), GlassDark=((.006, .007, .008), .06, 0),
 Tyre=((.018, .018, .0185), .78, 0), RimFace=((.075, .078, .084), .30, 1), RimLip=((.32, .33, .345), .24, 1), RimDark=((.018, .0185, .020), .42, .5), Disc=((.42, .42, .43), .34, 1), Caliper=((.22, .012, .012), .35, 0), PlateF=((.86, .87, .88), .35, 0), PlateR=((.86, .87, .88), .35, 0), Ink=((.02, .05, .16), .5, 0))
SW = [m for m in MAT if m not in ('PlateF', 'PlateR', 'Ink', 'LensGlass', 'Glass', 'GlassDark')]
A = 1024      # picture size; charts as x, y, w, h from the bottom left
RC = dict(side=(6, 6, 660, 152), top=(6, 166, 660, 147), glasshouse=(6, 321, 660, 87), front=(676, 6, 160, 135), rear=(844, 6, 172, 235), WHEEL=(6, 416, 300, 300), IN=(316, 416, 290, 132), GR=(316, 556, 290, 78), PLATE=(616, 416, 256, 128), FOG=(676, 250, 150, 141), LF=(6, 726, 500, 119), LR=(516, 726, 480, 116))
def chart(n, uv): x, y, w, h = RC[n]; return (uv * [w, h] + [x, y]) / A
def swatch(m): i = SW.index(m); return ((i * 32 + 16 + 6) / A, 1000 / A)
