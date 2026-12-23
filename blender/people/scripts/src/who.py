"""Who is being made (WHO=lead|crew|driver) and every number that differs between the people. Lengths in cm, colours linear."""
import os
WHO = os.environ.get('WHO', 'lead'); SHAPE = f'../work/{WHO}/shape/'
LEAD = dict(name='Lead', scale=1.0,
  # ---- head shape
  skull=1.02, setback=1.10, jawx=5.42, jawr=1.35, chin=(-9.62, 8.4, 2.1, 1.45, 1.55), cheek=0., bone=0., muzzle=0., jowl=0., nosew=1.0, nosez=0., bridge=0., tip=0., lipfull=.64, lipout=1.18, brow=0.,
  lidu=.84, lidl=.86, hood=.17, bag=.035, fold=.17, ears=1.0, neck=(4.7, 5.5), adam=.7, browy=-.40,
  flen=0., fwid=.08, ftop=0., browz=0., soft=1.,
  mouw=1.09, smile=.32, liplow=1.18, earw=1.30, earx=.42, earo=.02, back=2.2, slope=.95, mlf=.10, straight=1., ridge=.26, chinw=.3,
  # ---- body
  torso=[(80,16.5,11,-1),(86,17.2,11.6,-1.2),(93,17.2,12,-1.2),(100,15.8,11,0),(108,15,10.6,.6),(116,15.4,11,.4),(124,16.4,11.6,-.3),(132,17.0,11.8,-.8),(138,16.4,11,-1.6),(144,14,8.5,-2.6),(150,8,6,-3)],
  arms=.86, legs=1.0, sleeve='short', vestx=21.5, armout=0., shw=.7, shb=1.0, cloth=1.0, sleever=0., neckhole=(1., 5.6),
  # ---- look
  skin=(.54,.305,.222), palm=(.60,.35,.27), nail=(.60,.37,.30), red=1.8, beard=.75, beardcol=(.045,.03,.024), beardhair=0, lines=.6, hair=(.132,.087,.057), grey=.2, hairstyle='crop', iris=(.054,.057,.055), whites=.72, haze=.28, lipcol=(.80,.44,.47), browfull=1., browden=1.0,
  shirt=(.115,.135,.165), shirtrib=(.095,.112,.14), collar=None, pants=(.036,.052,.088), fade=1.0, thread=(.36,.19,.055), boot=(.150,.072,.030), scuff=(.24,.15,.085),
  vest=(.86,.135,.012), trim=(.52,.66,.03), bind=(.022,.022,.025), vthread=(.55,.09,.01), extras=('watch','radio'), cap=None, gloves=None, cards=0, hairlum=.17, topshade=(.62,.55,.48), lash=.66, calm=(('jeans', (13.,63.,7.6), 2.4),))
PLAIN = dict(mouw=1., smile=0., liplow=1., earw=1., earx=0., earo=0., back=0., slope=0., mlf=0., straight=0., ridge=0., chinw=0., browfull=0., whites=1., haze=None, lipcol=(.80,.62,.60))      # the shift lead's own shapes switched off for the others
CREW = dict({**LEAD, **PLAIN}, name='Crew', lash=.66, topshade=(.62,.55,.48), calm=(), hood=0., bag=0., scale=1.02,
  skull=.975, setback=.42, jawx=5.0, jawr=1.25, chin=(-9.9, 8.35, 1.85, 1.35, 1.45), cheek=0., bone=0., muzzle=.20, nosew=1.32, nosez=-.10, bridge=-.38, tip=.10, lipfull=1.62, lipout=1.95, brow=-.24,
  lidu=1.22, lidl=1.10, fold=.03, ears=.94, neck=(4.45, 5.2), adam=.75, browy=.1, flen=-.45, fwid=-.03, ftop=.25,
  torso=[(80,15.6,10.4,-1),(86,16.2,11.0,-1.2),(93,16.0,11.0,-1.2),(100,14.6,9.8,-.2),(108,13.8,9.3,.3),(116,14.4,9.9,.2),(124,15.7,10.8,-.4),(132,16.4,11.2,-.9),(138,15.8,10.5,-1.6),(144,13.6,8.2,-2.6),(150,7.8,5.8,-3)],
  arms=.82, legs=.92, sleeve='long', shw=.6,
  skin=(.150,.072,.042), palm=(.36,.205,.145), nail=(.30,.165,.12), red=.45, beard=.45, beardcol=(.012,.009,.008), lines=0., hair=(.011,.009,.008), grey=0., hairstyle='curl', iris=(.030,.016,.009), browden=1.15,
  shirt=(.020,.030,.055), shirtrib=(.018,.027,.050), collar='shirt', pants=(.024,.025,.028), fade=.35, thread=(.045,.047,.052), boot=(.018,.016,.015), scuff=(.06,.055,.05),
  vest=(.018,.105,.52), trim=(.52,.66,.03), bind=(.018,.018,.022), vthread=(.02,.10,.45), vest2=(.030,.36,.060), vest2name='green', skinrough=.60, white=.80, extras=(), cards=0, hairlum=.045)
DRIVER = dict({**LEAD, **PLAIN}, name='Driver', lash=1., topshade=None, calm=(), soft=0., scale=.975,
  skull=1.02, setback=1.0, jawx=5.85, jawr=1.75, chin=(-9.85, 8.5, 2.1, 1.6, 1.7), cheek=.42, bone=-.05, muzzle=.10, jowl=.30, nosew=1.16, nosez=.18, bridge=.10, tip=.24, lipfull=.86, lipout=.85, brow=.16,
  lidu=.74, lidl=.92, hood=.16, bag=.14, fold=.20, ears=1.10, neck=(6.0, 6.9), adam=.8, browy=-.12, flen=.55, fwid=.07, ftop=-.2,
  torso=[(80,17.6,12,-1),(86,18.6,13,-.7),(93,19.2,14.4,.1),(100,19.2,15.6,1.3),(108,19.0,16.0,2.0),(116,18.6,15.2,1.7),(124,18.4,13.8,.6),(132,18.2,12.9,-.4),(138,17.2,11.8,-1.4),(144,14.6,9.2,-2.6),(150,8.6,6.6,-3)],
  arms=1.16, legs=1.12, sleeve='long', vestx=22.8, armout=6.5, shw=0., shb=0., cloth=1.5, sleever=.5, neckhole=(1.13, 7.6),
  skin=(.53,.285,.205), red=1.35, beard=.6, beardcol=(.20,.185,.17), beardhair=1, skinrough=.55, white=.92, lines=1.9, hair=(.215,.200,.185), grey=.0, hairstyle='sides', iris=(.10,.15,.19), browden=1.1,
  shirt=(.105,.068,.038), shirtrib=(.075,.048,.027), collar='jacket', pants=(.050,.052,.050), fade=.5, thread=(.10,.10,.095), boot=(.060,.034,.018), scuff=(.16,.11,.07),
  vest=(.50,.72,.020), trim=(.86,.14,.012), bind=(.40,.58,.018), vthread=(.42,.60,.02), extras=('radio',), cap=(.030,.040,.062), gloves=(.30,.215,.125), cards=0, hairlum=.0)
P = dict(lead=LEAD, crew=CREW, driver=DRIVER)[WHO]
