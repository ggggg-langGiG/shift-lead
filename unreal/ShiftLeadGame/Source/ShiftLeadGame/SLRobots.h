// Lane 2, robots: the rack conveyor, its racks, both robot arms and the 3 conveyor motors.
// Other lanes only READ from here. Drawing helpers at the bottom are shared with SLRobotsMoving.cpp.
#pragma once
#include "SLShared.h"

class AActor;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPrimitiveComponent;
class UStaticMesh;

// What the arms and racks are doing, refreshed at the end of every rules step.
struct FSLRobotMotion
{
	bool bArmLow[2] = {};          // [0] unload, [1] load: the head is over the belt or on its way there
	bool bPickHold = false;        // the pick zone is full, or the load head has not lifted clear yet: the stop pin is down
	int32 Step[2] = {};            // 0..15, step of the arm cycle (spec 7.3, minus one)
	int32 Held[2] = {};            // bottles on the head
	float SectionSpeed[3] = {};    // m/s of the fastest rack in motor section 0 (infeed), 1 (straight), 2 (outfeed)
	int32 RacksIn = 0;             // racks on the conveyor
	int32 Cycles[2] = {};          // set-downs (unload) and pick-ups (load) this shift
	int32 Unloaded = 0, Loaded = 0;// bottles taken out of racks, bottles put into racks, this shift
	double UnloadRackU = -1, LoadRackU = -1; // metres along the conveyor of the rack at each robot's slot, -1 for none
};
SHIFTLEADGAME_API const FSLRobotMotion& SLRobotMotion();

// Breaks one of the 3 rack conveyor motors now (chat event "motor"). Index -1 = any. False if one is already down.
// Setting FSLState::MotorDown[k] = true from lane 3 does the same.
SHIFTLEADGAME_API bool SLBreakMotor(const UObject* WorldContext, int32 Index = -1);

namespace SLRobots
{
	inline double Ease(double T) { T = FMath::Clamp(T, 0.0, 1.0); return T * T * (3 - 2 * T); }

	// True once lane 1 is there and has run a step. Without it the arms hold what they carry and wait.
	bool LineIsLive();

	// The mesh called SM_####_<Name>, whatever its number is today.
	UStaticMesh* FindMesh(const TCHAR* Name);

	// Every actor tagged SLPart, looked up by name and place (x and y only). "_001" style endings are ignored.
	class FPieces
	{
	public:
		void Collect(UWorld& World);
		AActor* Near(const TCHAR* Name, const FVector& At, double Within = 40) const;
		const TArray<TWeakObjectPtr<AActor>>& All(const TCHAR* Name) const;
		int32 Num() const { return Total; }
	private:
		TMap<FString, TArray<TWeakObjectPtr<AActor>>> ByName;
		int32 Total = 0;
	};

	// One moving piece and where it stood in the map.
	struct FPiece
	{
		TWeakObjectPtr<AActor> Actor;
		FTransform Rest;
		void Take(AActor* A);
		void Put(const FTransform& World);                                             // no scale change
		void Shift(const FVector& Local, const FQuat& LocalTurn = FQuat::Identity);    // from its rest place, along its own axes
		void Show(bool bShow);
	private:
		FTransform Last;
		bool bPlaced = false;
	};

	// Many copies of one mesh, placed anew when Flush is called.
	struct FCopies
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> Comp;
		TArray<FTransform> T;
		void Make(AActor* Owner, UStaticMesh* Mesh, bool bShadow);
		void Flush();          // puts T on screen (only if something moved) and empties it
	private:
		TArray<FTransform> Shown; bool bMoved = false;
	};
	AActor* MakeHolder(UWorld& World, const TCHAR* Label);
}
