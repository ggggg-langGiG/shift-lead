"""The electric walk-behind pallet jack (js/crew.js jackModel). Forks point +z; origin on the floor in the middle of the forks; the operator
walks at -z."""
import lib as L
from lib import *
Y, K, D, ST = 'JackOrange', 'BlackPaint', 'PaintedSteelDarkGrey', 'BrightSteel'
def build():
    HI = L.HI; part('PalletJack_Body'); q = lambda i, h: (-.35 + i, .35 - i, .67, 1.13 - i, h, .1 - i * .5)
    # drive unit: rounded cover in two shells, bumper skirt, battery lid
    loops([q(.02, .075), q(0, .10), q(0, .19)], '+y', (0, 0, 0), K, .1, 6 if HI else 3)
    loops([q(.006, .19), q(.006, .20), q(.006, .44), q(.016, .45), q(.016, .46), q(.006, .47), q(.006, .63), q(.02, .67), q(.05, .69)], '+y', (0, 0, 0), Y, .1, 6 if HI else 3, cap=True)
    prism([(-.36, -1.15, .11), (.36, -1.15, .11), (.36, -1.05), (-.36, -1.05)], 'y', .085, .165, 'BlackRubber', .012)
    sub('PalletJack_BatteryLid', (0, .69, -.92)); prism([(-.27, -.88, .03), (.27, -.88, .03), (.27, -.71, .03), (-.27, -.71, .03)], 'y', .685, .725, K, .01); box(.14, .018, .03, D, 0, .73, -.80, .005)
    for k in range(6 if HI else 4): box(.34, .014, .006, 'BlackRubber', 0, .30 + k * .03, -1.125, .001)
    if HI: [bolt(s * .29, y, -1.10, '-z', .008, .006) for s in (-1, 1) for y in (.52, .6)]
    sub('PalletJack_Panel', (.2, .7, -.96)); lathe([(.03, 0), (.03, .006)], 'YellowPaint', .22, .688, -.96, s=12); lathe([(.028, .006), (.012, .0065), (.012, .02), (.024, .022), (.024, .032), (0, .037)], 'RedHandle', .22, .688, -.96, s=12)
    box(.09, .012, .055, 'BlackPlastic', -.22, .692, -.95, .003); box(.07, .003, .035, 'ScreenGlow', -.22, .699, -.95, 0); lathe([(.011, 0), (.011, .008), (0, .009)], ST, -.13, .688, -.95, s=8)
    sub('PalletJack_Casters', (0, .05, -.8))
    for s in (-1, 1): box(.07, .02, .08, K, s * .27, .105, -.80, .003); box(.008, .07, .05, K, s * .305, .07, -.80, 0); box(.008, .07, .05, K, s * .235, .07, -.80, 0); tyre(.05, .045, s * .27, .05, -.80, lugs=8, groove=False); rod(.02, .06, ST, s * .27, .05, -.80, 'x', 8)
    sub('PalletJack_LiftFrame', (0, .3, -.66)); [box(.05, .42, .04, D, s * .22, .33, -.665, .005) for s in (-1, 1)]; rod(.03, .34, ST, 0, .30, -.665, s=12); rod(.042, .20, K, 0, .20, -.665, s=12)
    P = 'PalletJack_Body'; part('Wheel_Drive', (0, .11, -.92), P); tyre(.11, .08, 0, .11, -.92, lugs=10, groove=False); [rod(.068, .012, ST, s * .036, .11, -.92, 'x', 12) for s in (-1, 1)]
    for s, n in ((1, 'Left'), (-1, 'Right')): part(f'Wheel_Load_{n}', (s * .28, .035, .5), P); tyre(.035, .095, s * .28, .035, .5, 'GreyPlastic', 8, False, .015); rod(.016, .1, ST, s * .28, .035, .5, 'x', 8)
    part('Fork_Lift', (0, 0, 0), P)
    for s in (-1, 1):
        x = s * .28
        prism([(x - .08, -.60), (x + .08, -.60), (x + .08, .50, .03), (x + .045, .575, .03), (x - .045, .575, .03), (x - .08, .50, .03)], 'y', .062, .080, D, .004)       # top plate (forks are upside-down channels)
        for t in (-1, 1): box(.012, .035, 1.03, D, x + t * .073, .048, -.085, .003)
        prism([(-.60, .05), (-.60, .24, .02), (-.565, .24, .02), (-.47, .078), (-.47, .05)], 'x', x - .012, x + .012, D, .003)
        for t in (-1, 1): box(.01, .03, .12, K, x + t * .056, .045, .50, .002)
        box(.06, .003, .28, 'YellowPaint', x, .081, .30, 0)
    prism([(-.37, .05, .02), (.37, .05, .02), (.37, .43, .05), (-.37, .43, .05)], 'z', -.642, -.60, K, .008)
    for s in (-1, 0, 1): box(.04, .32, .016, D, s * .25, .25, -.594, .004)
    piv = (0, .74, -1.0); rt = R(-.65, 'X'); part('Tiller', piv, P, rt)
    with T(*piv, rt):
        rod(.045, .16, K, 0, 0, 0, 'x', 14); box(.07, .10, .06, K, 0, .04, 0, .012); lathe([(.030, .06), (.030, .45), (.026, .60)], K, 0, 0, 0, s=12); tube([(.018, .03, .035), (.018, .30, .036), (.02, .56, .03)], .006, RUB, 6, .05)
        prism([(-.115, .585, .03), (.115, .585, .03), (.15, .665, .03), (.09, .715, .03), (-.09, .715, .03), (-.15, .665, .03)], 'z', -.055, .05, Y, .018)
        for s in (-1, 1): bar([(s * .12, .665, -.03), (s * .285, .665, -.03), (s * .275, .60, -.02), (s * .11, .60, -.005)], .03, .024, 'BlackRubber', (0, 0, 1), .035, .010); rod(.026, .11, 'BlackRubber', s * .205, .665, -.03, 'x', 12)
        box(.05, .035, .012, 'BlackPlastic', 0, .655, -.058, .003)
        part('Tiller_BellyButton', XF[-1] @ V((0, .715, 0)), 'Tiller', rt); box(.10, .022, .06, 'RedHandle', 0, .722, 0, .008)
        for s, n in ((1, 'Left'), (-1, 'Right')): part(f'Tiller_Throttle_{n}', XF[-1] @ V((s * .14, .665, -.03)), 'Tiller', rt); rod(.034, .032, 'GreyPlastic', s * .15, .665, -.03, 'x', 10); box(.03, .05, .012, 'GreyPlastic', s * .15, .69, -.052, .004)
        part('Horn_Button', XF[-1] @ V((.05, .655, -.055)), 'Tiller', rt); lathe([(.012, 0), (.011, .008), (0, .009)], 'YellowPaint', .055, .655, -.055, rot=R(-math.pi / 2, 'X'), s=10)
        for n in ('Lift', 'Lower'): s = 1 if n == 'Lift' else -1; sub(f'Tiller_{n}', XF[-1] @ V((0, .69, -.055))); box(.018, .012, .008, 'GreenButton' if s > 0 else 'GreyPlastic', -.05, .655 + s * .011, -.057, .002)
        for s, n in ((1, 'Left'), (-1, 'Right')): empty(f'GRIP_{n}Hand', XF[-1] @ V((s * .2, .66, -.03)), 'Tiller', rt)
    empty('STAND_Operator', (0, 0, -1.8), P); empty('MOUNT_Pallet', (0, .081, 0), 'Fork_Lift')
