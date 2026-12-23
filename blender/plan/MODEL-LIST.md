# Model List

Every object the browser game shows, by area, and which folder under `blender/` holds its model. Each folder has the GLB files, a
`parts.json` (names, sizes, joints, colours, how parts are assembled) and pictures. `source` columns name the browser game's file.
Exact GLB names are in the `parts.json` files; names below were seen while the models were still being made and can change.

Kinds: **M** = model · **D** = decal or painted texture · **G** = drawn by the game engine (effect, light or HUD; no model) · **X** = not in the Blender set.

Folders: `jug` `rack` `washer` (finished first) · `caps` `robots` `cabinets` `conveyors` `vehicles` `building` `plantprops` `outside` `warehouse` `landscape` `dock` `baler` `smallparts` · `plan` (this one).

## 1. Things that move through the line
| Object | Kind | Folder | Source | Notes |
|---|---|---|---|---|
| Jug, all states (return, no cap, foam, teal, clean, full, capped, red defect) | M | jug | scene.js | one shape, several materials; hi / mid / lo versions |
| White new cap, blue old cap, tamper ring | M | jug (cap) / caps (ring, close-up) | scene.js, mg-decap.js | |
| Rack, 40 holes | M | rack | scene.js | hi / lo; stored stacks reuse it |
| Bale of crushed jugs, small and large | M | baler | baler.js | |

## 2. The line machines
| Object | Kind | Folder | Source |
|---|---|---|---|
| Unload robot and load robot (same arm, pedestal, 4×2 gripper head) | M | robots | machines.js mRobot |
| Drop zone and pick zone (two lanes, guide rails, merge/split, sensor bar, gate, stop pin) | M | robots | machines.js |
| Robot cell fences, low panel, light-curtain posts | M | conveyors | machines.js |
| Control box on a post by each robot | M | smallparts | machines.js |
| Decapper (body, 3 claws, carriage, chute) | M | caps | mDecap |
| Three yellow scrap-cap bins with cap piles | M | caps | mDecap |
| Sniffer (posts, box, head, beacon, kicker) | M | caps | mSniff |
| Sniffer's grey reject bin | M | baler | mSniff |
| Leak tester; filler (cabinet, doors, pusher, plate, heads / valves, tubes) | M | cabinets | mSlots |
| Visual window (white panel, hood, frame), glove box, inspector's stool | M | cabinets | mVis |
| Low yellow guards either side of the window | M | conveyors | mVis |
| Washer, 4 sections (housing, windows, tanks with level lamps, doors, row bed) | M | washer | mWash |
| Washer pumps | M | smallparts (pump skid) / washer | mWash |
| Dose panel with the small upside-down Y | M | cabinets | mWash, mg-dose.js |
| Capper (chute, press wheel) | M | caps | mCap |
| Reject lane (rollers, glass guard, kicker, stopper) and grey tote | M | cabinets | mRej, buildRBin |
| Touch panels, HMI screens, panel lamps, E-stops, stack lights, beacons | M | smallparts | parts.js |
| Screen pictures (washer cycle, panels) | G | – | render.js; draw as live UI textures, the text changes |

## 3. Belts and small machine parts
| Object | Kind | Folder | Source |
|---|---|---|---|
| Bottle belts: straight, 1.5 m bend, joints, legs, ends, brackets for photo eyes | M | conveyors | parts.js buildBelts |
| Belt motors, photo eyes, reflectors, eye posts, junction boxes, lockout switches | M | smallparts | parts.js |
| Two yellow crossover stairs | M | conveyors | plant.js makeStairs |
| Pole for each robot cell's stack light (`fence-kit`, LightPole_2050) | M | conveyors | machines.js mRobot |
| Cable trays, machine guards | M | conveyors | parts.js |
| Rack conveyor: roller sections, two turn tables, legs, bumpers, pusher frame | M | robots | scene.js buildRackLine |
| Its 3 gear motors with mounts, one per long section | M | smallparts | scene.js, mg-motor.js |

## 4. Cap supply corner
| Object | Kind | Folder | Source |
|---|---|---|---|
| Bulk cap hopper, riser, overhead cap conveyor, drop chute | M | caps | makeProp, buildCapFeed |
| Block pallet 1.25 × 1.05 with 4 cap boxes; both box designs (also carried by hand) | M | caps | makeProp |
| Wrapped spare cap pallet; stack of empty pallets | M | plantprops (reuses caps / dock) | hopdecor.js |
| Yellow cardboard bin | M | baler or plantprops | hopdecor.js |
| Broom, dustpan, step stand, extinguisher on a yellow post, red sign with clipboard | M | plantprops | hopdecor.js |
| Hand pallet jack (parked and used by the crew) | M | plantprops / vehicles | hopdecor.js, crew.js |
| Yellow floor tape and "CAPS ONLY" stencil | D | conveyors | hopdecor.js |

## 5. Production hall
| Object | Kind | Folder | Source |
|---|---|---|---|
| Walls, panel seams, plinth, windows, floor, yellow columns, girders, joists, roof | M | building | buildHall |
| High-bay lamps, two ceiling fans, catwalk | M | building | buildHall |
| Overhead pipes from the washer and the filler; supports, valves | M | building (pipes), smallparts (valves) | plant.js buildPipes, buildFillPipes |
| Front door, canopy, steps, landings, rails; side door; exit signs, door lamps | M | building | intro.js, scene.js |
| Watcher eye (ball, two lids, housing, lamp) | M | building | plant.js buildWatchers |
| "The Eye Is … Always Watching" wall paint | D | building | decor.js |
| Six posters and boards (safety, smile, team, days without accident, hard hat, water) | M + D | building / plantprops | decor.js |
| Hanging direction sign (Warehouse, Production Floor, Smoking Area, Exit) | M + D | plantprops | entrance.js |
| Hanging sign at the outfeed (Forklift Driver role) | M + D | plantprops | fkhelp.js |
| Punch clock, card rack, time card | M | plantprops | intro.js |
| Rack stacks and cap pallets along the walls | M | rack, caps | parts.js, plant.js buildDockWall |
| Forklift lane safety rail | M | conveyors | buildHall |
| All floor paint: walkway, crosswalks, lane lines, hatching, staging | D | conveyors | scene.js, whbuild.js |
| Baler, press stand, jug cart | M | baler | baler.js |

## 6. Dock and trucks
| Object | Kind | Folder | Source |
|---|---|---|---|
| Roll-up dock doors, frames, levelers with lip, bumpers, dock lights, wheel chocks | M | dock | scene.js, whbuild.js |
| Striped posts by the bay doors | M | dock | buildHall |
| Truck: tractor and trailer with opening doors | M | dock | plant.js buildTruck |
| Wooden pallets | M | dock | |

## 7. Warehouse
| Object | Kind | Folder | Source |
|---|---|---|---|
| Building shell, floor, foundation, columns, roof, drive opening, walk door | M | warehouse | whbuild.js |
| Racking frames, beams, lane tags, "Do Not Exceed 2" and dock-number signs | M + D | warehouse | whbuild.js |
| High-bay lamps | M | building (same lamp) | whbuild.js |
| Racks in storage (up to 560) | M | rack | instanced; use the lo version |

## 8. Vehicles and people
| Object | Kind | Folder | Source |
|---|---|---|---|
| AI forklift; player's forklift with cab, wheel, levers, mast, forks | M | vehicles | plant.js, fkcam.js |
| Motor-less hand pallet jack | M | vehicles / plantprops | crew.js |
| Lead, crew character (coworker and helper), forklift driver, and their motions | M | people | own designs with a 55-bone skeleton (Idle, Walk, Run, Drive, Push, Carry; the driver also has Forklift). Vests: lead orange, coworker green, helper blue, driver yellow; green is a second picture, see `people/parts.json`. Stairs, jumping, smoking and getting out of the car have no own motion yet. The browser game still uses the downloaded characters and Mixamo motions |
| Lead's SUV and the nine parked cars | M | cars-suv, cars-coupe, cars-sport, ... | own designs, spots in `plan/cars-in-the-lot.json`. Driver's door of the SUV opens (`DoorL`); the lead fits its seat (Drive motion); getting out is not tried yet. The browser game still uses "Generic Passenger Car Pack" by Comrade1280, CC BY 4.0 |
| Hard hat | M | plantprops | |

## 9. Outside
| Object | Kind | Folder | Source |
|---|---|---|---|
| Parking lot, stall lines, crosswalk, roads, truck court, paving, curbs | M + D | outside | intro.js buildLot, scene.js |
| Lot lights, wall lights, entrance sign, planters, bollards, benches, bike rack, door mat, notice board, trash can | M | outside | entrance.js |
| Smoking spot: shelter, ash stand, butt cans, milk crate, bucket, signs, weeds, AC unit, electrical box | M | outside | entrance.js |
| Cigarette pack, cigarette, butt, lighter | M | outside | crew.js |
| Ground, hills, grass, trees, bushes, rocks, flowers, far skyline | M | landscape | scene.js buildForest |
| Sky, sun, moon, stars, 12 clouds, fog | G | – | scene.js setDay; use Unreal's sky with the colours in HOW-THE-GAME-WORKS.md section 12 |

## 10. Close-up scenes (mini-games)
| Close-up | Folder | Needs |
|---|---|---|
| Visual window | cabinets | white panel; trash pieces (candy wrapper, cigarette butt, loose cap, leaf, dead bug, straw, coin, tape); stickers |
| Leak tester / filler slots | cabinets | 12 slots, pusher, heads or nozzles, yellow Restart button, red leaker lamp |
| Reject lane | cabinets | lane piece, caps |
| Washer dose | cabinets | Y-pipe, two tubes, green button |
| Decapper | caps | 3 claws, 3 jugs, crooked cap, tamper ring |
| Robot head | robots | the gripper head of the robot model, seen alone |
| Conveyor motor | smallparts | motor, cover, 4 bolts, belt, chain, coupling, spares, debris |
| Baler | baler | press chamber, gate, ram, gauge, button |

## 11. Drawn by the game, no model needed (G)
- Red "!" icons, red floor ring, selection ring, machine name tags, speech bubbles
- Tutorial: yellow floor arrows, bouncing cone, spotlight, dimming
- Forklift help: floor arrows, "FORKS IN" box, guide lines
- Smoke from motors and cigarettes, smell plume, washer spray and foam, water filling and pouring, sparks
- Glow round lamps, light pools, blob shadows
- Minimap, HUD, menus, radio wheel, report card
- Caps in flight, caps riding the overhead conveyor and spilled jugs (reuse the cap and jug models)

## 12. Edges between folders
Where two folders are named, take the model listed in `parts.json` of the first and drop the other so nothing stands twice.
Placement: `building`, `outside`, `landscape` and `warehouse` bring their own layout data; everything else is in `plan/layout-real-line.json`.
