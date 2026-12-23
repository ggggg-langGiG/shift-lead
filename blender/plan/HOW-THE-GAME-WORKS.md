# How The Game Works

An engine-independent description of the browser game "Shift Lead", taken from its code, for rebuilding it in Unreal Engine 5.
The code wins wherever an older note says something else. Read together with `layout-real-line.json` (where everything stands) and
`MODEL-LIST.md` (which model is which).

Conventions: seconds are real seconds unless "game time" is written. `n` = shift number − 1, capped at 8. "Line speed" `sp` = 1, 1.3 or 1.6.
A **map unit** is 1/20 m. File names in brackets are the browser game's source files in `js/`.
"The lead" is the player. "Bottle" and "jug" both mean the 5-gallon returnable water bottle.

Contents: 1 The idea · 2 Units and axes · 3 The shift · 4 Bottles · 5 Belts and flow · 6 Machines · 7 Racks and robots · 8 Supplies and bins ·
9 Faults · 10 Mini-games · 11 The motor job and the baler · 12 Day, light and looks · 13 The watcher and write-ups · 14 Chaos events and morale ·
15 The player · 16 Crew · 17 Smoke break · 18 Warehouse and AI forklifts · 19 Forklift Driver role · 20 Pay, grades, shop, career ·
21 HUD and menus · 22 Sound and radio · 23 Tutorial and intro · 24 Save data · 25 Layout editor · 26 The owner's design rules · 27 Build notes for Unreal

---

## 1. The idea

You run one night shift on a returnable 5-gallon water bottle line. There are two roles, picked on the start card:

| Role | You do | Shift ends with |
|---|---|---|
| **Shift Lead** | Walk the floor. Fix machines through hands-on close-ups, dose the washer, load caps, empty bins, beat the quota. | Grade by quota, paycheck, shop, next shift |
| **Forklift Driver** | Drive a forklift in the warehouse: take full racks off the line, store them, load trailers. The AI runs the line. | Grade by racks moved |

The line is one big loop. Real order, never to be changed:

`UNLOAD ROBOT → DECAPPER → SNIFFER → LEAK TESTER → VISUAL WINDOW → WASHER (pre-wash, chemical wash, chemical rinse, ozone rinse) → FILLER → CAPPER → REJECT LANE → LOAD ROBOT`

Racks of dirty empties come in on their own roller conveyor, are emptied by the unload robot, roll on to the load robot, are filled there and leave to the forklifts.

## 2. Units and axes

| Thing | Browser game | Unreal |
|---|---|---|
| Length | metres (layout editor: map units, 20 = 1 m) | cm (× 100) |
| Up | +Y | +Z |
| Handedness | right | left |
| Location | (x, y, z) | (x·100, z·100, y·100) |
| Rotation about up | rotY, radians, model front = +z | Yaw = −degrees(rotY), front = +Y after glTF import |
| Map → metres | x = (mapX − 500)/20, z = (mapY − 310)/20 | |

Swapping y and z changes handedness by itself: mirror no positions. The leak tester's insides are the mirror image of the filler's (its bottles run the other way past the open side); the `cabinets` folder has a separate model for each. Test with one sign: its text must read correctly.

## 3. The shift [config.js, game.js]

| Constant | Value | Meaning |
|---|---|---|
| LEN | 270 s | one shift = 12 game hours, 6 PM to 6 AM (1 game hour = 22.5 s) |
| Quota | 185 + 22 per shift after the first, never over 435 | good bottles racked; under quota at the end = one write-up |
| LINE_MAX | 320 | what the line racks in a shift at 1x with no breakdowns |
| HARD_UP / HARD_MAX | 0.25 / 8 | difficulty rises 25% a shift for 8 shifts |
| SHIFT RAMP | 1 + 0.25·n | multiplies fault chance and other bad luck |
| DRAIN RAMP | 1 + 0.06·n | multiplies chemical use |
| OVERTIME | after 180 s (2 AM) | faults × 1.4, capper misses × 1.3, motor trouble × 1.4, calm times × 0.7 |
| Line speeds | 1 / 1.3 / 1.6 | the lead picks in the Panels drawer |

Quota by shift: 185, 207, 229, 251, 273, 295, 317, 339, 361, 383, 405, 427, 435, then 435.

State at clock-in: morale 80, chemical wash 70%, chemical rinse 70%, capper hopper 60%, 4 cap boxes on the pallet, empty bins, no write-ups.
The washer is already full of bottles, bottles are queued before it, the leak tester has 12 tested bottles on its plate and 12 in its infeed.
The first 20 s are calm (no random faults).

The clock on the HUD moves in 15-minute steps. The simulation step is capped at 0.05 s. A pause stops everything. A close-up does **not**: the shift keeps running.

## 4. Bottles

### 4.1 What a bottle carries

| Property | Meaning |
|---|---|
| s, transport | distance along the belt, and which mover holds it (belt, slot machine, washer grid, robot, lane) |
| old cap | arrived with its old cap (85% of returns); the decapper removes it |
| smelly | contaminated; the sniffer should reject it |
| leaking | the leak tester finds it |
| dirty | trash, sticker or smell seen at the visual window |
| full, capped | set by the filler and the capper |
| inspected | passed the visual window |
| defect + cause | will ship as a defect (causes: smell, leak, chem, dirt, uncapped) |

### 4.2 New returns

PACE_K = 0.65/1.33 (≈ 0.49) keeps the per-bottle odds the same per minute after the line was sped up.

| Chance per bottle | Value |
|---|---|
| Old cap on | 85% |
| Smelly | 6% × PACE_K × m |
| Leaking | 0.4% × PACE_K × m |
| Dirty (nasty batch only) | 3% |
| m | 1 normally, 3 in a nasty batch (lasts 15 bottles) |

After a smoke break, `luck` multiplies the bad odds by 0.6 for 45 s.

### 4.3 How a bottle looks

| State | Look |
|---|---|
| Return | clear, light blue tint, empty, old blue cap |
| After the decapper | no cap |
| In the chemical wash section | blue foam (#3f7fe0) |
| In the chemical rinse section | teal (#35c2a8) |
| After the washer | clean and clear |
| After the filler | full of water |
| After the capper | white cap |
| Known defect (after the visual window) | red tint, so a sharp lead can pull it |

Base of a bottle on a belt is at 1.02 m; bottle height with cap is in the jug model.

## 5. Belts and flow [layout.js, game.js]

The path starts at the unload robot (s = 0) and ends at the load robot (s = 113.58 m). Measured distances along the belt:

| Station | s (m) | Station | s (m) |
|---|---|---|---|
| Unload | 0.00 | Rinse | 83.15 |
| Decapper | 20.58 | Ozone | 88.15 |
| Sniffer | 37.59 | Filler | 96.58 |
| Leak tester | 56.39 | Capper | 101.08 |
| Visual | 65.50 | Reject lane | 107.58 |
| Pre-wash / Chem wash | 73.15 / 78.15 | Load | 113.58 |

Belt speed in m/s = (85/20) × sp × (1 + 0.08·belt upgrade) × (0.75 + morale/400) × zone factor.

| Zone | Factor | Speed at clock-in, 1x |
|---|---|---|
| Before the filler (UPF) | 1.3 | 5.25 m/s |
| At the filler | 1.0 | 4.04 m/s |
| After the filler (DNF) | 1.1 | 4.44 m/s |
| Washer outfeed | fixed 2.5 m/s × sp | |

These speeds look fast because the shift is compressed. The **filler is the bottleneck**: FILL_RATE 1.33 bottles/s at 1x. Everything before it is faster, so bottles queue before the washer, never randomly.

Rules:
- Closest spacing in a train is TP = 0.33 m. A bottle never moves through the one ahead: it stops behind it (queue).
- A stopped machine stops only what is behind it. Belt sections (at most 7 m long, cut before each machine) each end in an orange photo eye and a small light. When the bottle at the end cannot go on, that section's chain stops and its light changes; the section behind keeps running until its own end fills.
- Belts bend with a 1.5 m radius. Machines always sit on a straight piece.
- Nothing teleports. Every move has a mover: belt, pusher, claw, arm, slide or gravity.

Walking over a belt is possible only by hopping it (vault) or by the two yellow crossover stairs.

## 6. Machines, one by one [game.js, machines.js, render.js]

Station list (order, fault, height of the housing, UI colour):

| # | Key | Name | Fault | Height (m) | Colour |
|---|---|---|---|---|---|
| 0 | unload | Unload Robot | trip | 1.3 (belt; the arm reaches ~3.4) | #ff8a3d |
| 1 | decap | Decapper | trip | 2.6 | #4aa8ff |
| 2 | sniff | Sniffer | drift | 2.4 | #b07cff |
| 3 | leak | Leak Test | trip | 2.6 | #4aa8ff |
| 4 | vis | Visual | trip | 3.2 | #ffc21a |
| 5–8 | pre, chem, rinse, ozone | Washer sections | none | 3.4 | #29c4d6 |
| 9 | fill | Filler | trip | 3.0 | #3ddc84 |
| 10 | cap | Capper | none | 2.8 | #3ddc84 |
| 11 | rej | Reject Lane | fills up | 1.4 | #e0604a |
| 12 | load | Load Robot | trip | 1.3 (as unload) | #ff8a3d |

Every machine shows its state on a three-lamp stack light and a small lamp on its control panel:

| Lamp | Means |
|---|---|
| Green | running |
| Amber | needs attention soon (bin filling, tank low, lane filling), or drifted |
| Red, blinking | stopped, needs the lead |

A machine that needs you also has a floating "!" icon above it (visible through walls) and a red ring on the floor.

### 6.1 Unload robot
Takes 8 empties (two rows of 4) from the front of the rack at its stop and sets them down as two lanes of 4. See section 7. It waits until the drop zone is empty. Lane 1 leaves first, lane 2 follows through an angled merge, so 8 bottles leave as one tight train.

### 6.2 Decapper
Works on **three bottles at a time** under three claws, 0.4 m apart. Phases at 1x (then divided by line speed and the 1.3 zone factor):

| Phase | s | What moves |
|---|---|---|
| fill | until 3 are in place, or nothing is coming within 2 m | belt indexes 3 bottles against the front stop |
| down | 0.30 | claws lower onto the caps |
| grip | 0.15 | claws close |
| up | 0.30 | caps lift off |
| side | 0.25 | claw carriage slides to the chute |
| drop | 0.15 | caps fall down the chute into the bins |
| back | 0.25 | carriage returns |
| out | until clear | the three leave together |

A bottle with no old cap passes untouched. Each cap adds SCRAP_CAP = 0.75% × PACE_K to the scrap bins (three yellow bins beside it, drawn as one level).

### 6.3 Sniffer
Each bottle stops 0.3 s while the head drops onto its neck. If it is smelly, it rides 0.7 m on to a kicker that pushes it (0.45 s) into the grey bin inside the loop. The bin holds 8; when full the line waits there until someone empties it.

- **Drifted:** the line keeps running but smelly bottles pass. They then trip the visual window.
- **Memory effect:** after a smelly bottle there is a 6% chance it drifts at once.
- **Repair:** one press of E starts a 3 s purge. The head stays up, a beacon flashes, bottles pass unsampled. Then it is back in calibration.

### 6.4 Leak tester
A cabinet with three parallel sections: **infeed belt**, **plate**, **outfeed belt**. 12 bottles at a time.

| Step | s at 1x | What moves |
|---|---|---|
| wait | until 12 are on the infeed and the outfeed is clear | photo eye sees the 12th |
| push | 0.55 | a long pusher shoves the 12 sideways onto the plate; the 12 already there are pushed onto the outfeed |
| ret | 0.40 | pusher returns |
| down | 0.40 | 12 test heads lower onto the necks |
| test | 1.60 | vacuum test, lamps on |
| up | 0.40 | heads lift |

A leaker found here trips the machine: the lead must pull the bottle under the red lamp.

### 6.5 Visual window
Bottles pass in front of a bright white backlit panel. A dirty bottle (or a smelly one a drifted sniffer let through) trips it and the line stops. Random trips come too: 30% of those are false alarms (nothing wrong); otherwise the next bottle is made dirty.

### 6.6 Washer
**One 20 m machine** with four 5 m sections: pre-wash, chemical wash, chemical rinse, ozone rinse. Never breaks. The only job is dosing its two tanks.

| Constant | Value |
|---|---|
| Rows inside | 20, each 12 bottles wide, 0.29 m apart across |
| Cycle WASH_T | 8.1 s at 1x: the whole bed indexes one row (1.4 s), then dwells |
| Infeed | 12 bottles line up in front of the door, then are pushed in as one row |
| Outfeed | a finished row leaves at 2.5 m/s in single file toward the filler |
| Infeed queue stop | 0.2 m before the door |

If the infeed eye does not see 12 bottles or the outfeed is full, the bed waits. Its screen says why: "Infeed Eye Clear: Not Enough Bottles Queued", outfeed full, or "Chemical Tank Empty: Dose It To Restart".

Tanks: chemical wash and chemical rinse, 0–100%.

| Rule | Value |
|---|---|
| Use per bottle | 0.3 × 1.4/1.33 ≈ 0.316% × drain ramp × (1 − 0.2·tank upgrade) |
| Low (amber lamp) | under 35% |
| Empty | 0%: the washer stops until **both** tanks are above 0. Triple beep. |

Through the windows bottles look normal in the pre-wash, blue in the chemical wash, teal in the chemical rinse and clean in the last section.

### 6.7 Filler
Same machine as the leak tester, with filling valves instead of test heads, on the belt that turns down out of the washer. The fill step is what is left of 12/1.33 = 9.02 s after the other four steps: 7.27 s at 1x. The next set pushes the full ones out. Water rises in the bottles while it fills. A **thin stream** (`FillStream_01..12`, 16 mm) runs from each nozzle into the bottle's neck and ends at the rising water (`JugWater_01..12`: the level inside the bottle, never the stream). Both show only while the heads are down and filling, and only in slots with a bottle.

### 6.8 Capper
Bottles run under a chute and pick up a cap, then a wheel presses it down. Never breaks.

| Rule | Value |
|---|---|
| Missed cap | 2% × PACE_K × shift ramp × (overtime 1.3) × luck |
| Hopper empty | every bottle goes on uncapped |
| Caps used | ≈ 0.655% of the hopper per cap: a full hopper lasts about half a shift (half of that use with the Bigger Hopper upgrade) |

### 6.9 Reject lane
Right after the capper a small kicker pushes every uncapped bottle onto a gravity roller lane that points into the loop.

| Constant | Value |
|---|---|
| Capacity | 6 (LANE) |
| Roll speed | 1.8 m/s |
| Stopper | 2.505 m down the lane; bottles queue 0.36 m apart |
| Photo eye | 0.5 m in: trips when the 6th bottle settles in it |
| Amber warning | from 3 bottles |

A tripped lane stops **the filler only**. If more bottles still come, they fall off the end onto the floor (an arc of 0.8 s) and must be picked up. Spilled bottles seen by the watcher are a write-up.

### 6.10 Load robot
Waits until exactly 8 bottles stand in the pick zone (4 + 4, lane 1 fills first), then racks them. A bottle counts as **racked** (made), or as a shipped **defect**, the moment it enters the pick zone.

## 7. Racks and robots [layout.js, scene.js, render.js]

### 7.1 The rack
Black rack, 1.46 × 1.1 m, 1.92 m high. Holds 40 bottles: 5 rows high, 4 wide, 2 deep. Empties sit in every hole when it arrives.
A robot fills or empties it in passes of 8: rows 0+1, rows 2+3, then row 4 (its front 4, then the back 4 slide forward 0.5 s).

### 7.2 The rack conveyor
Roller conveyor, top 0.35 m, 38.5 m long: infeed leg, 90° turn, straight past the unload robot and then the load robot, 90° turn, outfeed leg. Driven by 3 gear motors, one per long roller section.

| Constant | Value |
|---|---|
| Speed / acceleration | 2.75 m/s, 6 m/s² |
| Rack pitch in the queue | 1.9 m |
| Slots | 6 before and at the unload robot (U0 = forklift drop, U2 = turn, U5 = robot) and 6 at and after the load robot (L2 = robot, L4 = turn, L5 = forklift pick-up) |
| Start of a shift | 6 racks of returns waiting, 1 empty rack at the load robot |

A rack moves only when the slot ahead is free and the arm is clear of it.

### 7.3 The arm cycle
Two-link arm (1.25 m and 1.45 m), shoulder 0.82 m above the turntable, wrist hangs 0.55 m, on a pedestal 1.95 m from the belt toward the racks. The head has 8 ring grippers (4 × 2). Whole cycle ARM_T = **4.6 s** at 1x. Steps are scaled to that:

| # | Step | Weight |
|---|---|---|
| 1 | swing to the rack, high | 1.00 |
| 2 | settle | 0.12 |
| 3 | turn the head 90° so the bottles lie level | 0.45 |
| 4 | lower in front of the rows | 0.45 |
| 5 | settle | 0.10 |
| 6 | slide straight in (1.35 m) | 0.45 |
| 7 | grab (unload) or let go (load) | 0.30 |
| 8 | pull straight out (rack may leave from here on) | 0.45 |
| 9 | settle | 0.10 |
| 10 | turn the head back | 0.45 |
| 11 | rise to travel height | 0.45 |
| 12 | settle | 0.12 |
| 13 | swing to the belt | 1.00 |
| 14 | settle | 0.12 |
| 15 | dip 0.4 m, let go (unload) or grab (load) | 0.55 |
| 16 | lift | 0.15 |

Travel height is 0.7 m above the obstacles. The cell is fenced; the side to the walkway is a low 1.1 m panel so the robot is in plain view. Light curtains stand where belts pass through the fence.

## 8. Supplies and bins [game.js, player.js]

| Thing | Holds | Fills by | Lead's job |
|---|---|---|---|
| Cap hopper | 100% | drains with every cap | E at the pallet: take a box (0.5 s). E at the hopper: load it (0.5 s) = back to 100%, the pile rises to the top |
| Cap pallet | 4 boxes | the crew brings a new pallet with the hand jack when it is empty | – |
| Decapper scrap bins | 100% | each old cap | one press of E empties them. Below 60% they are not offered |
| Sniffer bin | 8 bottles | smelly bottles | one E |
| Reject tote (grey, 1.33 m square, by the reject lane) | 18 bottles | bottles the lead pulls by hand and in close-ups | one E; or take up to 10 to the baler |
| Spilled bottles | – | overfull reject lane | E beside them |
| Chemical tanks | 100% | drain with every washed bottle | dose close-up |

Hopper lamp: green from 35%, amber below, blinking red when empty.

How full the hopper looks (new model `cap-hopper.glb`; the browser game still draws its own plain block): one box always fills it to 100%, and the pile then reaches the top of the bin, just under the rim. It sinks as caps are used, and the bin is open and deep when low. Five heaps, one shown at a time by the cap percentage: `CapFill_100` above 87.5%, `CapFill_75` above 62.5%, `CapFill_50` above 37.5%, `CapFill_25` above 17.5%, `CapFill_10` above 0%, none at 0%. Between switches the shown heap slides up or down, so the surface never jumps in height (heights and slide: `capLevels` in the caps folder's `parts.json`). Pouring in a box must visibly raise the pile to the top, over about 0.6 s, not swap at once.

An overhead conveyor carries the caps from the hopper to the capper; its caps move only while the capper runs.
While carrying a cap box the lead cannot sprint, hop a belt or start a smoke break.

## 9. Faults [game.js]

Random faults are rolled every step, and only when **every** machine is fine.

| Factor | Value |
|---|---|
| Base chance per second per machine | 0.006 (robots 0.003) |
| Line speed | × sp² |
| Morale under 40 | × 1.7 |
| Preventive Maintenance upgrade | × (1 − 0.15 per level) |
| Shift | × (1 + 0.25·n) |
| Overtime | × 1.4 |
| Visual window / sniffer | × 0.7 / × 0.5 |
| After a smoke break | × 0.6 for 45 s |
| Calm time after a fault is fixed | max(8, 26 − 2·(shift − 1)) s, × 0.7 in overtime; it counts down only while everything runs |

So there is never more than one *random* fault at a time. Chat events and real causes (a leaker, a dirty bottle, a full lane, an empty tank) can add others.

| State | Line | Fix |
|---|---|---|
| trip | stops at that machine | its close-up |
| drift (sniffer) | runs, bad bottles pass | one E, 3 s purge |
| jam (sniffer, only by a chat "break") | stops | press E 12 times |
| lane full (reject) | filler stops | its close-up |
| tank empty | washer stops | dose |
| motor down | rack conveyor stretch stops | the motor job |

## 10. Mini-games (close-ups) [minigame.js, mg-*.js]

### 10.1 Common rules
- E next to a tripped machine fades (0.12 s) into a close-up of that machine: its own small scene, camera field of view 38° vertical.
- The shift clock, belts and other machines keep running.
- Click things, or use the panel's button / number keys / Enter.
- Done: a short result line (1.6 s, click or key skips), fade back, the machine restarts.
- **Esc or W/A/S/D** leaves at once. Nothing is applied, the machine stays down, the next E gives a fresh puzzle. (Dosing already poured counts.)
- Never the same twice: which bottles, how many and what is wrong are random.
- Later shifts add more problems and make them harder to see.
- Pulling a good bottle costs $2. Other wrong clicks cost nothing.

`count` below = min(max, random(1, 1, 2) + floor((shift − 1)/2) + 1 if a hard chat event caused it).

### 10.2 Visual window [mg-visual.js]
1. One to three bottles stand in front of the white panel and turn slowly. The one that tripped the window comes first.
2. Each may have a problem: **trash inside** (candy wrapper, cigarette butt, loose cap, leaf, dead bug, straw, coin, tape), a **sticker** outside, or a **smell** plume.
3. Click a bottle (or 1–3) to mark it for pulling; it turns red with a ring. Click again to unmark.
4. Press the release button (or Enter). Marked bottles are pulled, the rest go on.
5. Pulled bad = good catch. Missed bad = it ships as a defect. Pulled good = −$2. All bottles may be clean (false trip).

### 10.3 Leak tester and filler jam [mg-slots.js]
1. View into the 12 slots. `count` (max 5) bottles are not seated: **short** of the slot, **between** two slots, or **tipped**. From shift 3 they are harder to spot.
2. Click each to seat it (0.22 s).
3. Press the yellow Restart button (or Enter). If one is still wrong, it tells you.
4. Filler: the nozzles drop and fill for 1.3 s as proof.

Leak mode (the tester found a hole): a red lamp stands over each leaker. Click that bottle to pull it (0.45 s). A good one pulled costs $2.

### 10.4 Decapper [mg-decap.js]
1. Three bottles under three claws. `count` (max 3) have trouble: cap still **on**, cap **crooked**, or from shift 3 a **tamper ring** left on.
2. Click each (or 1–3): the claw comes down and pulls it (0.55 s).
3. When all are clean it restarts by itself. The caps land in the scrap bin.

### 10.5 Reject lane [mg-reject.js]
1. Close-up of the lane with every bottle on it (up to 9). Each has **no cap** or a **crooked** one.
2. Click each to seat a cap (0.25 s).
3. When all are capped they are pushed back onto the line by themselves.
4. It says so if more bottles landed meanwhile, or if the cap hopper is empty (the real cause).

### 10.6 Robots [mg-robot.js]
1. The 4 × 2 gripper head with 8 bottles. `count` (max 4) hang **crooked** or have **dropped** (a gap in the head, the bottle below).
2. Drag to look all the way round, wheel to zoom.
3. Click a crooked one (or 1–8) to reseat it, a dropped one to clear it.
4. When all are right the arm swings back in by itself.

### 10.7 Washer dose [mg-dose.js]
One Dose panel on the chemical wash section. A Y-shaped pipe: **left tube = chemical wash, right tube = chemical rinse**.
1. Click a tube (or 1 / 2), or the green button (3) for both.
2. Chemical pours 1.4 s and drains 0.35 s; that tank is at 100%.
3. A tank under 35% lights its tube. You may leave mid-pour; it counts.

E works at the panel or anywhere along the washer.

## 11. The motor job and the baler

### 11.1 Rack conveyor motors [mg-motor.js]
3 gear motors drive the rack conveyor, **one per long roller section** as in the real plant (`rack.motors[]`): in0 = infeed leg and first turn table, s0 = the whole straight, out0 = second turn table and outfeed leg. The turn tables have no motor of their own. The s0 motor sits in the middle between the robots, on the outside of the U (the robots' side), so it can be reached from the line. Sometimes one breaks: its whole section stops, and fixing that one motor starts it again. A red lamp blinks, it shakes and smokes, and a low chime plays. All 3 can be reached, so all can break.

| Rule | Value |
|---|---|
| Chance per second | 1.6/270 × sp × shift ramp × (overtime 1.4) × (1 − 0.15·PM level) × luck; only when all is fine and calm time is over |
| Two problems in one motor | from shift 3, chance 0.3·(shift − 1), at most 0.85 |
| Watcher | a write-up if it is seen down for over 45 s |

Steps in the close-up:
1. Take out the 4 cover bolts (click or 1–4). 2. Lift the cover (5).
3. Fix what is wrong, one of: **belt or chain broken** (take it off, pick the right spare of several, fit it), **coupling loose**, **debris** wound in (a cap or shrink wrap), **thermal reset** tripped.
4. Cover back on, bolts in. The motor runs 1.1 s as proof.

Who else fixes it: the coworker (only while the lead is on a break; 3.2 s of work). In the Forklift Driver role the line crew after 10 s. The helper never.

### 11.2 The baler [mg-baler.js]
A vertical baler (1.8 × 1.1 × 3.3 m) beside the warehouse walk door, for crushing rejected bottles. Optional: gives a line on the report card, no pay.
1. E at the reject tote takes up to 10 bottles. E at the baler opens it. (Empty-handed it uses 8–10 of its own.)
2. The bottles tumble in. Some lie **crooked**, at most min(half, 1 + random(0–2) + floor(shift/2)): click to push them down.
3. Close the gate.
4. **Hold** Space or the green button: pressure rises 0.5/s (+5% per shift), and falls 0.35/s when you let go.
5. Let go inside the green band (starts at 0.55–0.68, width max(0.09, 0.2 − 0.015·shift)). More than 0.07 over it jams: press Back Off and try again.

## 12. Day, light and looks [scene.js, parts.js]

| Time | What |
|---|---|
| Sunrise 6.0 h, sunset 17.75 h | sun height = 1.05·sin(π·(h − 6)/11.75) |
| A shift 18:00 → 06:00 | dusk glow fades, night with moon, 500 stars, lot lamps lit; it ends at first light |
| Day amount | clamp((height + 0.15)/0.45) |
| Lot lamps | on while day amount < 0.45 |
| Weather | none: clear sky, 12 drifting clouds. (Not planned in the code.) |

| Colour | Night | Day | Warm (low sun) |
|---|---|---|---|
| Sky top | #03050d | #2b66c6 | |
| Horizon and fog | #0b1228 | #abd0f0 | #ff9a5a |
| Sun disc | | #fff6d8 | #ffa04d |
| Fill light | #8796c4 (0.36) | #dfe8ff (0.48) | |

Indoors nothing changes with the hour: a dim, warm factory hall. One soft overhead light (#ffdba2, 0.5, soft shadows), square of round LED high-bays every 6 m at 10.6 m that glow but mostly do not light by themselves, hemisphere fill. ACES filmic tone mapping, exposure 0.52, light bloom only on lamps. Goal: real factory floor, darker and contrasty, not washed-out grey.

Graphics settings: High (pixel ratio 2, 4096 shadows), Medium (1.25, 2048), Low (0.8, 1024, no bloom), Auto (steps down under 45 FPS).

Movement to keep: two ceiling fans turning 0.9 rad/s, belts, rollers, motors, beacons, the washer's jugs seen through its windows, caps riding the overhead conveyor, screens on machines.

## 13. The watcher and write-ups [game.js, scene.js]

One huge eye hangs over the rack conveyor at 7.2 m (worn dark-red paint on the dock wall behind it reads "The Eye Is" [eye] "Always Watching", letters 2 m high). Closed most of the time.

| Constant | Value |
|---|---|
| Gap before it opens | random 0–100 s, short gaps more likely |
| Stays open | 30–60 s; follows the lead; blinks 0.18 s every 2–6 s |
| Seen offences | hopping a belt (4 s between two) · a machine or motor down over 45 s · a bin over 100% · spilled jugs |
| Always counts, open or not | a bin over 100% for 30 s · ending the shift under quota |
| After any write-up | 30 s in which no other can land; what would have counted is dropped |
| 3 write-ups | fired: shift over, no pay, same shift again |

No write-ups in creator mode, the tutorial, on a smoke break or as Forklift Driver.
A write-up shows a card with the supervisor's voice:
1. "Hey, you're slipping. Time to pick it up." 2. "This is your last warning. Don't make me tell you again." 3. "You're fired!"

## 14. Chaos events and morale [config.js, game.js]

Events come from the Panels drawer's chat buttons, from Twitch through one hook (`shift.chaos(kind)`), and by chance: 0.007 × (1.1 + 0.25·n) per second (only rush, batch or inspect). None during the tutorial.

| Kind | What happens |
|---|---|
| break | a random running machine breaks, harder than usual (never the visual window). Sniffer: jam (12 presses). Capper: the next 4 + shift bottles get no cap |
| rush | rush order: rack 8 + 2·shift more bottles in 30 s. Won: +$(20 + 5·shift). Missed: −10 morale |
| batch | nasty batch: the next 15 returns are three times as bad |
| inspect | surprise inspection of the last 15 racked bottles: each bad one takes 3 off the racked count, and −10 morale; all clean: +5 morale |
| pizza | pizza party: +20 morale |
| motor | a rack conveyor motor breaks |

Morale 0–100: at 1x it recovers 0.12/s; above 1x it drops (sp − 1) × 1.4 × (1 − 0.2·coffee) per second. **Pep Talk** +15, once per 30 s. Morale changes belt speed (section 5) and fault chance (under 40).

## 15. The player [player.js, game.js]

### 15.1 Moving
| Constant | Value |
|---|---|
| Walk | 6.5 m/s × (1 + 0.1·boots). Fast on purpose |
| Sprint | × 1.6, not while carrying |
| Body | round, radius 0.45 m; steps up to 0.5 m |
| Jump / gravity | 7 m/s, 20 m/s² |
| Belt hop | only sprinting toward a belt at most 1.4 m ahead. One smooth arc 1.45 m high, max(0.62 s, distance/6.5), always lands on clear floor, never on a belt or machine |
| Crossover stairs | 7 steps, top 2.135 m; you can jump off |
| Stuck | eased out at 3 m/s; if forklifts pen you in you can walk through one after 0.6 s |

### 15.2 Camera
Third person by default, V toggles first person (remembered).

| | Third person | First person |
|---|---|---|
| Field of view (vertical) | 55° | 70° (settings 50–120°) |
| Where | pivot 2.1 m above the feet, 1.15 m to the right, 4.2 m back (wheel 2.2–8) | eyes at 2.1 m |
| Pitch | −0.3 to 0.65 rad | ±1.2 rad |
| Walls | pulls in at once, eases out at 5/s; the shoulder shift eases to 0 if blocked; the lead fades when very close | – |

Mouse 0.0025 rad per pixel × sensitivity (0.05–2). The lead always faces where the camera looks.

### 15.3 E, the only way to work
**E works only next to a thing.** Reach from its footprint edge: 2 m; decapper 3.2 m; cap pallet 1 m. The nearest valid job is shown in a prompt ("E Empty The Scrap-Cap Bin (72% Full)").
Priority: a broken machine first, then full bins, then the rest.

Left click never fixes anything. It selects a machine to show its details, or, within 3 m, grabs a red-tinted bad bottle off the belt (counts as a reject, goes in the tote).

### 15.4 Controls

| Key | Lead | Forklift Driver |
|---|---|---|
| W A S D / arrows | walk, strafe | drive, steer (steers like a real one: rear wheels) |
| Mouse | look | look ±35° / ±15°, drifts back after 0.6 s |
| Shift | sprint | – |
| Space | jump / hop / baler press | horn |
| Wheel | camera distance | forks up/down, 0.06 m a notch |
| Page Up / Down | – | forks up/down |
| E | interact | pick up / set down (lines itself up) |
| V | first / third person | same |
| B | smoke break; again = come back early | – |
| Q (hold) | radio wheel | same |
| M | mute | same |
| P | Panels drawer | same |
| H | hide HUD boxes | same |
| F | frame rate | same |
| Esc | pause; leaves a close-up | pause |
| 1–9, Enter | in close-ups | – |
| Ctrl+Alt+C / Ctrl+Alt+T | creator mode / replay tutorial | |

Touch: left 40% of the screen is a joystick (push to the rim = sprint), drag right to look, buttons for Use, Jump, Smoke, View, HUD, Pause; forklift: Pick/Drop, Forks Up, Forks Down, Honk, Pause.

## 16. Crew [crew.js]

| Person | Vest | When | Does |
|---|---|---|---|
| Helper (shop, $1,500) | blue #3d7dd8 | always, once hired | empties bins from 35%, loads the hopper under 50%, picks up spilled bottles, brings new cap pallets. Never touches faults |
| Coworker | green #2f9e5b | only while the lead is on a smoke break | everything: all faults (work × 1.6), motor (3.2 s), dosing under 35%, reject lane from 3, bins from 50% (scrap 60%), caps under 35% |
| The lead | orange #ff7a1a, yellow hat #ffc21a | | |

Walk 3.4 m/s. One job takes 1.6 s. Idle 1.5–3.5 s, then stroll near the middle of the loop. They find their way on a 0.5 m grid and **never hop belts**: they use the stairs. They step round each other and the lead, wait at most 2.2 s, and move out of the lead's way.

**New cap pallet:** 5 s after the pallet is empty someone fetches a hand pallet jack, takes the empty away, brings a full one (4 boxes): 2.2 m/s, turns 1.6 rad/s, 2 s for the swap. If no way is clear it is restocked anyway.

## 17. Smoke break (B) [crew.js]

1. Call: the coworker walks over (up to 14 s). 2. They mumble 4.1 s with speech bubbles. 3. The lead walks to the side door, opens it, leans on the wall outside.
4. 14 s outside: takes out the pack (1.2 s), cigarette (2.5 s), lighter (3.85 s), lit (5.0 s), then a drag every 4 s; at the end flicks the butt away.
5. B again after 6.2 s ends it early. Walks back in.

The line keeps running, the coworker covers it. No write-ups. Camera may look 30° either way. Afterwards: 45 s of luck (bad luck × 0.6), next break after 22.5 s. Not possible while carrying something.

## 18. Warehouse and AI forklifts [whlayout.js, warehouse.js]

### 18.1 The building
48 × 54 m beside the hall, 11 m high, joined by a drive opening (8 m wide, 4.8 m high) and a walk door (1.8 × 3 m). Frame: `a` = metres from the shared wall, `d` = metres in from the dock wall.
8 dock doors, 4 on the near wall and 4 on the far wall (a = 10, 19, 28, 37; 4.6 m wide). Storage: 14 lanes, 2.6 m apart, 20 racks deep, 2 high = **560 racks**. Lanes are filled from the back and emptied from the front.

### 18.2 Trucks
| Constant | Value |
|---|---|
| Outbound trailer | holds 8 racks, two abreast |
| First arrives | after 15–30 s; then one every 95–140 s |
| At the dock | 130–160 s, then it leaves, full or not. Not full = "shipped short" |
| At most docked | 3 |
| Backing in / pulling out | 8 s / 7 s; no new run starts in its last 12 s |
| Returns trailer (hall) | holds 23 racks of empties, arrives with 4–11 at clock-in, leaves when empty, a new one comes |

### 18.3 AI forklifts
One in the hall takes returns from its trailer to the first rack slot (3.2 m/s). Four in the warehouse:

| Constant | Value |
|---|---|
| Forward / reverse / turn / lift | 6 m/s, 4.5 m/s, 4 rad/s, 3 m/s |
| Footprint | 1.45 m ahead, 1.35 m behind, 0.82 m each side; turning circle 1.68 m |
| Carriage while driving | 0.40 m loaded, 0.12 m empty |
| Stops for the lead | 1.6 m ahead |

Jobs, in order:
1. A full rack is at the outfeed (or will be within 24 bottles): fetch it.
2. A trailer needs racks: load it straight away ("live load").
3. No trailer: put it in the first free lane from the back.
4. No rack off the line for 15 s and a trailer waits: pull the **oldest** rack from storage (first in, first out).
5. Nothing: park between two dock doors.

They drive on a road graph (in the layout file), reserve the stretch ahead in 3 m pieces, one truck per lane, and back off if two block each other. Stock at clock-in: 106–213 racks.

## 19. Forklift Driver role [fkplay.js, fkcam.js, fkhelp.js]

The player gets warehouse truck number 0. First-person seat view. The AI drives the other three and runs the line (supplies topped up every 1.5 s, breakdowns repaired).

| Constant | Value |
|---|---|
| Forward / reverse | 4.2 / 2.8 m/s |
| Speed up / brake | 3.4 / 8 m/s² |
| Steering | 1.45 rad/s, pivots 0.52 m ahead of the middle |
| Forks | 1.1 m/s, from −0.10 to 2.6 m |
| Body / forks box | z −1.35…0.97, half width 0.67 / z 0.97…2.25, half width 0.44 |
| Overhead | over 2.64 m does not fit into a trailer: "Lower The Forks To Fit In The Trailer" |
| Loaded with forks above 0.5 m | crawls, 0.8 m/s |
| Eye | 2.0 m up, 0.36 m behind the middle |

**The forks are worked by hand.** To pick up: line up with the rack, forks low (inside the pocket within 6 cm sideways, 0.06 rad), drive in until they are under it, lift. The rack comes along only if the forks are really under it; otherwise the truck pushes against it and stops. To set down: lower until it stands, back out.
**E helps:** within 2 m and 0.75 rad, standing still (< 0.6 m/s), it lines the truck up in 0.5 s and picks up or sets down.
Going into a lane or trailer a soft funnel (0.35 m / 15°, 3.4 m before it) steers you straight.

Where racks may go: outfeed → a free trailer spot or the back of a lane; front of the **oldest** lane → a trailer. Wrong place gives a reason ("Oldest First: Pull From Lane 5", "Another Forklift Is Working That Lane", "That Trailer Can't Take It").
Each rack set down in a right place = 1 **rack moved**. If nobody clears the outfeed for 40 s an AI truck helps.

Help on screen: arrows on the floor every 1.6 m along the best route, a "FORKS IN" box on the floor (green when the forks are in), a hanging sign at the outfeed "OUTFEED · FULL RACKS / FORKS IN · LIFT · BACK OUT", a direction line in the HUD, and the live list of docks.

## 20. Pay, grades, shop, career [main.js, config.js]

### 20.1 Shift Lead
| Grade | Racked ÷ quota |
|---|---|
| S | ≥ 1.30 |
| A | ≥ 1.10 |
| B | ≥ 1.00 |
| C | ≥ 0.80 |
| F | below |

More than 5 defects shipped: one grade lower.
Pay = (racked − 2·defects − 2·good bottles pulled) × (1 if quota met, else ½), at least 0, plus rush bonuses.
Quota met → next shift number. Missed → same shift again. Fired → $0, same shift; cash and upgrades stay.

Report card lines: good bottles racked / quota, defects shipped (and by cause), rejected, window trips, breakdowns, bottles kicked to the reject lane, spilled, baled, smoke breaks, racks shipped / put away / pulled / trailers short, bad bottles pulled / missed, good ones pulled, motors fixed, write-ups, paycheck, bank. Then the shop, the role picker and the clock-in button.

### 20.2 Forklift Driver
| Grade | Racks moved | |
|---|---|---|
| S / A / B / C / F | ≥ 12 / 9 / 6 / 3 / fewer | $15 a rack, −$10 per trailer shipped short |

No quota, no write-ups; does not move the shift number. Same bank account.

### 20.3 Shop
Price = base × the next level (base $120 unless given).

| Upgrade | Levels | Effect per level |
|---|---|---|
| Preventive Maintenance | 4 | −15% breakdowns |
| Faster Conveyor | 4 | +8% belt speed |
| Bigger Chemical Tank | 3 | −20% chemical use |
| Cap Auto-Feeder | 3 | −20% cap use |
| Good Work Boots | 3 | +10% walking |
| Real Coffee | 3 | −20% morale loss |
| Bigger Cap Hopper ($350) | 1 | half the cap use |
| Hire A Helper ($1,500) | 1 | see section 16 |

**Creator mode** (Ctrl+Alt+C, or in settings): everything in the shop is free, no write-ups, nothing is saved; a tag shows in the header.

## 21. HUD and menus [index.html, render.js, pause.js]

**Every word on screen starts with a capital letter.** Dark translucent boxes; yellow #ffc21a, green #3ddc84, blue #4aa8ff, red as signal colours.

| Place | Shows |
|---|---|
| Top bar | game name, shift, clock, bank, Panels, mute, volume, Creator Mode tag |
| Top left | quota bar (yellow, green once met) · write-ups n/3 · "Watcher Eye Open" · crew morale bar (red < 40, yellow < 65) · defects shipped (red > 5) · rush order with countdown |
| Top right (alerts) | machines down or drifted · reject lane count · spilled jugs · motor down · warehouse stock n/560 · each dock "n/8 Leaves In m:ss" · next trailer · Outfeed Backed Up (after 10 s) · tanks low or empty · washer waiting · tote ≥ 75% · sniffer bin ≥ 50% · hopper · scrap ≥ 60% · overtime · lucky streak |
| Bottom left | minimap: belts, machines coloured by state, lead, crew, forklifts, warehouse |
| Bottom middle | prompt with the key; what you carry |
| Middle | small dot crosshair (first person or mouse grabbed) |
| In the world | machine name tags fade in within 3.5–5.5 m; "!" icons show through walls at a constant size |
| Cards | write-up card, radio station toast, selected machine box |

**Panels drawer (P):** line speed 1x/1.3x/1.6x, Pep Talk, layout editor, chat chaos buttons, radio log (last 40 lines).
**Start card:** Shift Lead title, role picker, Start Game, Controls, Save/Load (3 slots), Settings, New Game, over a slow aerial view of the building at sunrise.
**Pause menu (Esc):** Resume, Save / Load Game, Controls, Settings (mouse sensitivity, field of view, graphics, sound volumes), New Game, Credits.
**Credits** to carry over: "Generic Passenger Car Pack" by Comrade1280 (CC BY 4.0; only if its cars are used), Mixamo animations, three.js (browser version only).

## 22. Sound and radio [audio.js, radio.js]

Volumes 0–100, default 70/70, applied squared. Music level 0.22, effects 0.55.

| Radio (hold Q: a four-way wheel; 1–4) | Direction | Note |
|---|---|---|
| Classic Rock | top | recorded tracks |
| Deep House | right | recorded tracks |
| Jazz | bottom | vinyl crackle 0.10 |
| Lo-Fi | left | default station; crackle 0.22 |

Tracks are shuffled, start mid-song when you tune in, crossfade 3 s, 1.6 s of tuning static. If the files are missing a soft lo-fi loop is generated (72 BPM, F – Em – Dm – C). The music tracks are in the browser game's `Music/` folder; check their licences before shipping.

Every machine has its own two-note chime when it stops (second note a fifth higher, 0.16 s later). First note, MIDI:

| Unload 60 | Decapper 62 | Sniffer 64 | Leak 67 | Visual 69 | Filler 72 | Capper 74 | Reject 76 | Load 79 | Washer 57 | Motor 55 |
|---|---|---|---|---|---|---|---|---|---|---|

Other sounds: three 1320 Hz beeps for an empty tank; low buzz (E♭ to G down) and a deep "supervisor" voice for write-ups, music ducks; footsteps, plant hum, forklift horn (440 + 554 Hz), mumbling, lighter, punch clock "ka-CHUNK", car door, door latch.
The game makes nearly all effects in code, so in Unreal they need new sound files.

## 23. Tutorial and intro

### 23.1 Clock-in scene [intro.js] (about 30 s, plays at every clock-in, both roles)
| Part | What happens |
|---|---|
| 1 Wide (4.6 s) | parking lot at dusk, caption "5:52 PM / Shift 1", the plant glowing, the lead sits in an SUV |
| 2 Car | door opens, the lead gets out, shuts it |
| 3 Walk | 1.45 m/s across the lot, up the entry steps |
| 4 Door | the front door swings open (0.95 s) |
| 5 Inside | walks to the punch clock; picture brightens from half exposure to full |
| 6 Punch | takes the card (0.85 s), punches it (1.85 s: sound, small shake, red lamp), fade at 3.75 s |
| 7 | the shift starts; the lead stands at the clock |

Can be skipped (Space, Enter, Esc) after it has been seen once. No clear faces, no brands.

### 23.2 Tutorial [tutorial.js] (first shift; no write-ups, no breakdowns)
A card, a spotlight on the machine with the rest of the screen dimmed, bouncing yellow arrows on the floor and a cone over the target. **Enter** jumps the lead to the next machine; Backspace or Skip ends it. Order and text:

| Stop | Card says | Controls it lists |
|---|---|---|
| Welcome, Lead | Your first shift. Press Enter to jump to each machine on the line. | |
| Unload Robot | Pulls the empty return jugs out of the racks, 8 at a time, and sets them on the line. | E open the head · Click reseat or clear |
| Decapper | Pulls the old caps off, 3 jugs at a time, into the yellow bins beside it. | E open · Click each jug that still has a cap · E empty the bins |
| Sniffer | Sniffs every jug for contaminated smells and kicks the bad ones into its grey bin. | E once to purge · E empty the bin |
| Leak Tester | Vacuum-tests 12 jugs at a time for holes. | E open · Click stuck jugs · Click the jug under the red light |
| Visual Window | You check jugs by eye for trash, stickers or a smelly vapor inside. | E open · Click each bad jug · Release |
| Washer Dose | Its two chemical tanks run down as it works, and if one runs empty the washer stops. | E · Left tube wash · Right tube rinse |
| Filler | Fills 12 jugs at a time with water. | E open · Click stuck jugs |
| Capper | Presses a cap on every full jug. | nothing to do here |
| Cap Hopper | Feeds caps to the capper. If it runs empty, every jug goes to the reject lane. | E at the pallet · E at the hopper · yellow stairs · Space on the stairs |
| Reject Lane | Kicks any jug without a seated cap onto this side lane. A full lane stops the filler. | E · Click each jug to cap it |
| Load Robot | Puts the finished jugs back into the racks, 8 at a time. Full racks roll out to the forklifts. | E · Click |
| That's The Line | A red ! over a machine means it's down: walk up and press E. From now on the watcher eye counts; three write-ups and you're fired. | |

## 24. Save data

| Key | Holds |
|---|---|
| shiftlead.v2 | shift number, cash, upgrade levels |
| shiftlead.slots | 3 manual saves (same plus the date) |
| shiftlead.layout | station positions, belt corners, machine directions, rack side |
| shiftlead.settings | mouse sensitivity, field of view, graphics |
| shiftlead.audio | music volume, effects volume, mute, station |
| shiftlead.view / .hud / .role | camera view, HUD hidden, last role |
| shiftlead.tut / .intro | tutorial done, intro seen |
| shiftlead.creator | creator mode |

Nothing is saved in the middle of a shift. In Unreal: one SaveGame object with the same fields.

## 25. Layout editor [layout.js, main.js]

In the Panels drawer: a map where machines can be dragged (snaps to 0.5 m), turned a quarter turn, belt corners dragged; undo 40 steps; presets "Real Line", "Real Line (Wide)" and "Loop"; copy/paste a layout as a code. The hall, belts, racks and warehouse rebuild round it. The washer's four sections always move as one. **For the first Unreal version build only the fixed Real Line layout** and leave the editor out.

## 26. The owner's design rules (must stay true)

1. **E works only when standing next to the machine.** No fixing from a distance or from a menu.
2. The line order is the real one. Never reorder it, never add a machine that is not on the real line.
3. When the owner says how a machine works, that beats any general research.
4. **Nothing teleports or skips.** Bottles move only when something moves them; every pusher, claw, head and arm is seen moving and pausing.
5. A machine with a mini-game breaks only through its mini-game. No button mashing.
6. The washer is one long machine and never breaks down. It only stops for an empty chemical tank. No chemical jugs or drums on the floor.
7. Mini-games: simple but true to how the machine is really cleared; a few seconds; never the same twice; harder on later shifts; fades of half a second at most.
8. A wrong pull costs $2, no more.
9. Everything but the cap hopper and pallet is reachable from inside the loop without hopping a belt. The hopper is behind the filler, reached by the yellow stairs.
10. The crew never hop belts. The lead does, and may be written up for it.
11. There is **one** watcher eye, over the rack line.
12. The tutorial is calm: one machine at a time, no write-ups, no random faults.
13. The forklift's forks are worked by hand; E is only a help. Racks stay where they are put: no snapping away, no vanishing.
14. Storage is first in, first out. Trailers are loaded live when one is waiting.
15. **Every word on screen is capitalised.**
16. No things clipping through each other and no flickering surfaces (two faces in the same place).
17. Machines, racks and hall take their shapes and colours from photos of real plants. **No brand names, logos, maker names, bottle labels or real people.**
18. Look: a real, rather dark factory floor with contrast; not grey haze, not too much glow.
19. The floor inside the loop is open walking space. No clutter in it.
20. Robots must be seen from the walkway: thin mesh, low panel on that side.
21. Audio default 70/70, music soft in the background.
22. The game must also work as a stream: chat can trigger the chaos events.

Ideas the owner has parked for later: a work week with days off, a training day, chat sabotage, a "too much water" twist, character select, and this Unreal 5 version (project name ShiftLead).

## 27. Build notes for Unreal

Suggested order, each step playable:
1. **Hall and layout:** import models, place them from `layout-real-line.json`, walk around (third-person template, camera numbers from section 15).
2. **The line:** one manager that owns all bottles as data and moves them along a spline. Draw them with instanced meshes (a few hundred at once). Do not make each bottle a physics actor.
3. **Machine cycles** as timed state machines (section 6), then robots (two-bone IK) and racks.
4. **Faults, E, close-ups.** Close-ups can be small separate stages with their own camera.
5. **Quota, HUD, report card, shop, save.**
6. **Crew and AI forklifts:** use the road graph and slots in the layout file. 7. **Forklift Driver.** 8. **Intro, tutorial, radio.**

Traps:
- Bottles move up to 5 m/s at 1x and 8 m/s at 1.6x: advance by distance along the path with a queue check, not by collisions.
- Keep the game rules at a fixed step (at most 0.05 s), separate from the frame rate.
- Three.js field of view is vertical, Unreal's is horizontal: 55° → 85.6°, 70° → 102.4° at 16:9.
- Light numbers do not carry over. Match by eye against pictures of the browser game. Model colours were made as linear values and may need to be darker.
- People and cars are bought or downloaded models and not part of the Blender set (see MODEL-LIST.md).

### Checks that the rebuild behaves the same

| Test | Should give |
|---|---|
| A 270 s shift at 1x with every fault fixed at once and supplies kept up | about 320 racked (measured: 320, with 6 breakdowns; inspections off) |
| Walk the belt from unload to load | 113.58 m |
| Quota on shifts 1 / 2 / 10 / 13+ | 185 / 207 / 383 / 435 |
| Filler cycle at 1x | 9.02 s for 12 bottles |
| Washer cycle | 8.1 s per row of 12 |
| Robot cycle | 4.6 s per 8 bottles, 5 passes per rack |
