// Lane 1, the line: belts, decapper, sniffer, leak tester, visual, washer, filler, capper, reject lane, and every bottle on them.
// Other lanes only READ from here:  const FSLLineMotion& M = SLLineMotion();
// It is refreshed at the end of every rules step. All progress values are plain time, 0..1; ease them with SLEase when drawing.
#pragma once
#include "SLShared.h"

enum class ESLDecapPhase : uint8 { Fill, Down, Grip, Up, Side, Drop, Back, Out };      // Fill: waiting for bottles, claws up. Out: bottles leaving, claws up
enum class ESLSlotPhase : uint8 { Wait, Push, Ret, Down, Test, Up };                   // Test is the filling step in the filler
enum class ESLWashPhase : uint8 { Dwell, Index, Wait };                                // Index: every row moves on one place

struct FSLSlotMotion                       // leak tester and filler: same machine
{
	ESLSlotPhase Phase = ESLSlotPhase::Wait;
	float P = 0;                           // 0..1 through the phase (0 while waiting)
	float Pusher = 0;                      // 0 at rest beside the infeed .. 1 fully over the plate (already eased)
	float Heads = 0;                       // 0 up .. 1 down on the necks (already eased)
	float Fill = 0;                        // filler: 0..1 water in the 12 on the plate
	bool bInfeedMoving = false, bOutfeedMoving = false;
	bool bTested = false;                  // the 12 on the plate are done
	uint16 Present = 0;                    // bit k: a bottle stands on plate slot k. Slot k is at (k-5.5)*0.36 m along the flow, 0 = nearest the infeed door
	uint16 Bad = 0;                        // bit k: that bottle was found leaking (red lamp), only once tested
};

struct FSLLineMotion
{
	bool bLive = false;                    // false until the line has run a step: draw everything at rest

	// Decapper: 3 claws, 0 = front (downstream) .. 2 = back, 0.4 m apart
	ESLDecapPhase Decap = ESLDecapPhase::Fill;
	float DecapP = 0;                      // 0..1 through the phase
	float ClawDown = 0;                    // 0 up .. 1 on the caps (eased)
	float ClawGrip = 0;                    // 0 open .. 1 closed
	float ClawSide = 0;                    // 0 over the belt .. 1 over the chute (eased)
	bool bClawCap[3] = {};                 // claw k is holding a cap now. Lane 2 draws that cap, on the claw (mesh SM_####_Jug_Cap_mid); lane 1 stops drawing it on the bottle the same step
	bool bDecapGate = true;                // the front stop is holding the bottles

	// Sniffer
	float SniffHead = 0;                   // 0 up .. 1 on the neck (eased, down and up again within the 0.3 s sample)
	float SniffKick = 0;                   // 0 at rest, 0..1 through a kick (0.45 s): the bottle goes sideways into the bin
	bool bSniffPurge = false;

	FSLSlotMotion Leak, Filler;

	// Visual window
	bool bVisualHolding = false;           // a bottle is being held at the window

	// Washer
	ESLWashPhase Wash = ESLWashPhase::Wait;
	float WashP = 0;                       // 0..1 through the phase (0 while waiting)
	float WashPusher = 0;                  // infeed pusher: 0 at rest .. 1 the row is through the door (eased, returns in the dwell)
	bool bWashOutMoving = false;           // discharge table running

	// Capper and reject kicker
	int32 CapsPut = 0;                     // goes up by one each time a cap is pressed on
	float CapWheel = 0;                    // 1 when a cap has just been put on, falls to 0 in 0.25 s
	float RejectKick = 0;                  // 0 at rest, 0..1 through a kick (0.35 s, out and back)

	// Belts. Belt section k is number k of belt.pieces in the layout file (16 of them)
	bool bBelt[16] = {};                   // the chain of this section is moving
	bool bBeltEye[16] = {};                // a bottle stands in the photo eye at its end
	float BeltSpeed = 0;                   // m/s before the filler (at the filler /1.3, after it *1.1/1.3); 0 while nothing runs
	bool bDropLane[2] = {}, bPickLane[2] = {};   // the short lane belts at the two robots
};

SHIFTLEADGAME_API const FSLLineMotion& SLLineMotion();

// Where things are, in Unreal cm. S is metres along the belt (0 .. 113.582). OutDir: the way the bottles go there.
SHIFTLEADGAME_API FVector SLBeltAt(float S, FVector* OutDir = nullptr);

// Where the base of bottle K stands at the robots, in Unreal cm. K 0..3 = lane 1 (in line with the belt), 4..7 = lane 2 (beside it).
// Unload: DropRequest[0] and [4] are the front (downstream) bottles. Load: PickZone[0] and [4] are the front ones.
SHIFTLEADGAME_API FVector SLDropSpot(int32 K);
SHIFTLEADGAME_API FVector SLPickSpot(int32 K);

// For tests: where every bottle is drawn after the last step, Unreal cm, W = its number (below 0: in a bin or on the floor).
SHIFTLEADGAME_API void SLLineSpots(TArray<FVector4>& Out);

inline float SLEase(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
