// Shared by every part of the game. OWNER: the lead session. Do not edit: write wishes in your lane's NOTES.md.
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "SLShared.generated.h"

UENUM() enum class ESLStation : uint8 { Unload, Decap, Sniff, Leak, Visual, Pre, Chem, Rinse, Ozone, Fill, Cap, Reject, Load, Num };
UENUM() enum class ESLMachState : uint8 { Ok, Trip, Drift, Jam };
UENUM() enum class ESLLamp : uint8 { Green, Amber, Red };
UENUM() enum class ESLUpgrade : uint8 { Maintenance, Conveyor, ChemTank, CapFeeder, Boots, Coffee, BigHopper, Helper, Num };
UENUM() enum class ESLDefect : uint8 { None, Smell, Leak, Chem, Dirt, Uncapped };
UENUM() enum class ESLSound : uint8 { MachineDown, TankEmpty, WriteUp, Good, Bad, Click, MotorDown };

struct FSLBottle
{
	int32 Id = 0;
	float S = 0;                       // metres along the belt, while on the belt
	bool bOldCap = false, bSmelly = false, bLeaking = false, bDirty = false;
	bool bFull = false, bCapped = false, bInspected = false;
	ESLDefect Defect = ESLDefect::None;
};

struct FSLMachine
{
	ESLMachState State = ESLMachState::Ok;
	ESLLamp Lamp = ESLLamp::Green;     // written by the lane that owns the machine
	float DownFor = 0;                 // seconds not Ok (lane 3)
	float Purge = 0;                   // sniffer purge seconds left (lane 1)
	int32 JamHits = 0;
	bool bHard = false;                // tripped by a chat event
	bool bLeakMode = false;            // leak tester: tripped by a real leaker, not a slot jam
	bool bCloseUp = false;             // the player is in its close-up (lane 4)
	TArray<FSLBottle> Held;            // the bottles the close-up is about: visual, leak tester (12), reject lane (lane 1 fills)
	TArray<int32> BadSlots;            // leak mode: indexes into Held
};

// What a finished close-up did. Lane 4 pushes, the owner of the machine consumes and restarts it.
struct FSLFix
{
	ESLStation Station = ESLStation::Num;
	TArray<int32> PulledIds;           // bottles taken off the line (they go in the reject tote)
	TArray<int32> CappedIds;           // reject lane
	bool bDoseChem = false, bDoseRinse = false;
	int32 CapsPulled = 0;              // decapper
	int32 Motor = -1;                  // rack conveyor motor 0..2, otherwise -1
};

struct FSLState
{
	// --- lane 3 writes: the shift ---
	int32 Shift = 1; float T = 0; float Len = 270; bool bRunning = false; bool bPaused = false;
	float Speed = 1; float Morale = 80; float Luck = 1; float Calm = 20; bool bOvertime = false; bool bCreator = false;
	int32 Cash = 0; int32 Quota = 185; int32 Up[(int32)ESLUpgrade::Num] = {};
	int32 WriteUps = 0; bool bFired = false; bool bEyeOpen = false; int32 BatchLeft = 0; int32 CapMissLeft = 0;
	float RushLeft = 0; int32 RushNeed = 0; int32 CapBoxes = 4; bool bCarryingCaps = false; bool bDirtyNext = false;
	// --- lane 1 writes: the line (lane 3 may set levels when the player empties, loads or doses) ---
	TArray<FSLBottle> Belt;
	float ChemTank = 70, RinseTank = 70, CapHopper = 60, ScrapBin = 0; int32 SnifferBin = 0, Tote = 0, Spilled = 0;
	int32 Racked = 0, Defects = 0, Rejected = 0, WrongPulls = 0; int32 DefectBy[6] = {}; FString WasherSays;
	bool bDropZoneFree = true;         // lane 1: both lanes are empty, the unload arm may set 8 down
	TArray<FSLBottle> PickZone;        // lane 1 fills to exactly 8; bPickReady once all 8 stand still
	bool bPickReady = false;
	// --- lane 2 writes: robots and racks ---
	TArray<FSLBottle> DropRequest;     // the 8 just set down; lane 1 takes them and empties this
	bool bPickTaken = false;           // the load arm has lifted the 8; lane 1 clears PickZone and this
	bool MotorDown[3] = {}; float MotorDownFor[3] = {}; int32 RacksShipped = 0;
	// --- everyone ---
	FSLMachine M[(int32)ESLStation::Num];
	TArray<FSLFix> Fixes;              // lane 4 pushes; lane 1 or 2 removes its own after applying
	FSLMachine& Mach(ESLStation S) { return M[(int32)S]; }
};

// One part of the rules. Step runs at a fixed 1/60 s, in Order. Draw runs once a frame, after the steps.
class ISLSystem
{
public:
	virtual ~ISLSystem() {}
	virtual void Begin(UWorld& World) {}          // the map has loaded
	virtual void ResetShift(FSLState& S) {}       // a new shift starts
	virtual void Step(FSLState& S, float Dt) {}   // not called while paused or between shifts
	virtual void Draw(FSLState& S, float FrameDt) {}
	virtual void End() {}
};

DECLARE_MULTICAST_DELEGATE_OneParam(FSLOnSound, ESLSound);
DECLARE_MULTICAST_DELEGATE_OneParam(FSLOnLog, const FString&);

UCLASS()
class USLSim : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	using FMake = TFunction<TUniquePtr<ISLSystem>()>;
	static void Register(int32 Order, FMake Make);
	static USLSim* Get(const UObject* WorldContext);

	FSLState S;
	FSLOnSound OnSound;
	FSLOnLog OnLog;                    // radio log lines, Every Word Capitalised
	void StartShift();                 // calls ResetShift on every part, then runs
	void StepFor(float Seconds);       // tests: runs the rules without waiting

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float Dt) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(USLSim, STATGROUP_Tickables); }
private:
	void StepOnce(float Dt);
	TArray<TUniquePtr<ISLSystem>> Parts;
	float Left = 0;
};

// Put one at file scope in your .cpp. Order: 10 shift, 20 robots, 30 line, 40 screens.
#define SL_REGISTER(Order, Type) static const bool bReg_##Type = (USLSim::Register(Order, [] { return TUniquePtr<ISLSystem>(new Type()); }), true);

// Game metres (x, y up, z) to Unreal cm.
inline FVector SLPos(double X, double Y, double Z) { return FVector(X * 100, Z * 100, Y * 100); }
