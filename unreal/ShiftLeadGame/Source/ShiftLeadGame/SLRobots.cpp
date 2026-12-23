#include "SLRobots.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Modules/ModuleManager.h"
#if __has_include("SLLine.h")
#include "SLLine.h"
#define SLROBOTS_HAS_LINE 1
#else
#define SLROBOTS_HAS_LINE 0
#endif

// ====================================================================== shared helpers
namespace SLRobots
{
	bool LineIsLive()
	{
#if SLROBOTS_HAS_LINE
		return SLLineMotion().bLive;
#else
		return false;
#endif
	}

	UStaticMesh* FindMesh(const TCHAR* Name)
	{
		const FName Path(TEXT("/Game/ShiftLead/Plant"));
		IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
		TArray<FAssetData> Found;
		Registry.GetAssetsByPath(Path, Found, true);
		if (!Found.Num())      // not looked at yet (running uncooked)
		{
			Registry.ScanPathsSynchronous({ Path.ToString() });
			Registry.GetAssetsByPath(Path, Found, true);
		}
		for (const FAssetData& D : Found)
		{
			const FString N = D.AssetName.ToString();      // SM_0496_BottleRack_Lo
			if (N.Len() > 8 && N.StartsWith(TEXT("SM_")) && N.Mid(8) == Name) return Cast<UStaticMesh>(D.GetAsset());
		}
		UE_LOG(LogTemp, Warning, TEXT("SLRobots: No Mesh Called %s"), Name);
		return nullptr;
	}

	static FString BaseName(const FString& In)             // HeadCarriage_001 -> HeadCarriage
	{
		const int32 L = In.Len();
		if (L > 4 && In[L - 4] == TEXT('_') && In[L - 3] == TEXT('0') && FChar::IsDigit(In[L - 2]) && FChar::IsDigit(In[L - 1])) return In.Left(L - 4);
		return In;
	}

	void FPieces::Collect(UWorld& World)
	{
		ByName.Reset(); Total = 0;
		static const FName Part(TEXT("SLPart"));
		for (TActorIterator<AActor> It(&World); It; ++It)
		{
			if (!It->ActorHasTag(Part)) continue;
			for (const FName& Tag : It->Tags) if (Tag != Part) ByName.FindOrAdd(BaseName(Tag.ToString())).Add(*It);
			++Total;
		}
	}

	AActor* FPieces::Near(const TCHAR* Name, const FVector& At, double Within) const
	{
		AActor* Best = nullptr; double BestD = Within * Within;
		for (const TWeakObjectPtr<AActor>& W : All(Name))
			if (AActor* A = W.Get())
			{
				const double D = FVector::DistSquaredXY(A->GetActorLocation(), At);
				if (D < BestD) { BestD = D; Best = A; }
			}
		return Best;
	}

	const TArray<TWeakObjectPtr<AActor>>& FPieces::All(const TCHAR* Name) const
	{
		static const TArray<TWeakObjectPtr<AActor>> None;
		const TArray<TWeakObjectPtr<AActor>>* L = ByName.Find(BaseName(Name));
		return L ? *L : None;
	}

	void FPiece::Take(AActor* A)
	{
		Actor = A; bPlaced = false;
		if (!A) return;
		Rest = A->GetActorTransform();
		USceneComponent* Root = A->GetRootComponent();
		if (Root && Root->Mobility != EComponentMobility::Movable) Root->SetMobility(EComponentMobility::Movable);
	}

	void FPiece::Put(const FTransform& World)
	{
		AActor* A = Actor.Get();
		if (!A || (bPlaced && World.Equals(Last, 0.0001))) return;
		A->SetActorTransform(World);
		Last = World; bPlaced = true;
	}

	void FPiece::Shift(const FVector& Local, const FQuat& LocalTurn)
	{
		Put(FTransform(Rest.GetRotation() * LocalTurn, Rest.GetLocation() + Rest.GetRotation().RotateVector(Local), Rest.GetScale3D()));
	}

	void FPiece::Show(bool bShow)
	{
		AActor* A = Actor.Get();
		if (A && A->IsHidden() == bShow) A->SetActorHiddenInGame(!bShow);
	}

	AActor* MakeHolder(UWorld& World, const TCHAR* Label)
	{
		FActorSpawnParameters P;
		P.ObjectFlags |= RF_Transient;
		P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AActor* A = World.SpawnActor<AActor>(P);
		if (!A) return nullptr;
		USceneComponent* Root = NewObject<USceneComponent>(A, FName(Label));
		Root->SetMobility(EComponentMobility::Movable);
		A->SetRootComponent(Root);
		Root->RegisterComponent();
		return A;
	}

	void FCopies::Make(AActor* Owner, UStaticMesh* Mesh, bool bShadow)
	{
		if (!Owner || !Mesh) return;
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(Owner);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(bShadow);
		C->bAffectDistanceFieldLighting = false;           // small moving things: not worth redrawing the hall's light map for
		C->SetHasPerInstancePrevTransforms(true);          // the picture must know how each one moved, or it smears
		C->SetupAttachment(Owner->GetRootComponent());
		C->RegisterComponent();
		Owner->AddInstanceComponent(C);
		Comp = C;
	}

	void FCopies::Flush()
	{
		bool bSame = Shown.Num() == T.Num();
		for (int32 I = 0; bSame && I < T.Num(); ++I) bSame = T[I].Equals(Shown[I], 0.0001);
		UInstancedStaticMeshComponent* C = Comp.Get();
		if (C && (!bSame || bMoved))                       // once more after the last move, so the picture knows it has stopped
		{
			if (C->GetInstanceCount() != T.Num())
			{
				C->ClearInstances();
				if (T.Num()) C->AddInstances(T, false, true, false);
			}
			else if (T.Num())
			{
				TArray<FTransform> Was = Shown.Num() == T.Num() ? Shown : T;
				for (int32 I = 0; I < T.Num(); ++I) if (FVector::DistSquared(Was[I].GetLocation(), T[I].GetLocation()) > 225) Was[I] = T[I];      // over 15 cm: another piece in this place, not a move
				C->BatchUpdateInstancesTransforms(0, T, Was, true, true, false);
			}
			bMoved = !bSame;
			Shown = T;
		}
		T.Reset();
	}
}

// ====================================================================== numbers (metres, seconds; shift-lead/js/scene.js, layout.js, render.js)
namespace SLRobotsIn
{
	using SLRobots::Ease;

	// ---- the rack conveyor: a U from the lane, past both robots, back to the lane
	constexpr double InL = 7.5, T2S = 31.0, PathEnd = 38.5;            // metres along it: first turn, second turn, end
	constexpr double SlotU[6] = { 0.8, 5.6, 7.5, 9.4, 11.3, 13.2 };    // U5 = unload robot
	constexpr double SlotL[6] = { 23.4, 25.3, 27.2, 29.1, 31.0, 37.7 };// L2 = load robot
	constexpr double SecFrom[4] = { 0, 8.45, 30.05, 38.5 };        // what each motor drives
	constexpr double RackV = 2.75, RackA = 6, RackTop = .35;
	constexpr int32 RackN = 40;
	// Nobody walks on the rack conveyor. As in the browser game (scene.js, colliders every metre) the whole track is one
	// standing wall, .95 m to each side of its middle, racks or no racks: a rolling rack never leaves it, so it cannot
	// touch or trap anybody. x0, x1, z0, z1 in metres.
	constexpr double Walls[3][4] = { { -5.65, -3.75, 12.05, 21.45 }, { -5.65, 19.75, 12.05, 13.95 }, { 17.85, 19.75, 12.05, 21.1 } };
	constexpr double WallTop = 5;                                  // the browser's camera stays out up to here too
	constexpr double SeenWait = 8;                                 // stand-in for the forklifts, see Feed()

	// ---- a rack: 4 wide, 5 high, 2 deep
	constexpr double Hole = .35, HoleY0 = .327, FrontZ = -.365, BackZ = .27, SlideT = .5, JugS = .85;
	struct FPass { int32 A, B; bool bBack; };                      // rows A..B, the back layer
	constexpr FPass Passes[6] = { {0,1,true}, {0,1,false}, {2,3,true}, {2,3,false}, {4,4,true}, {4,4,false} };
	constexpr int32 PassSize(int32 K) { return K < 4 ? 8 : 4; }

	// ---- the arm
	constexpr double PedZ = 10.95, TurnY = 1.05, ShY = .82, L1 = 1.25, L2 = 1.45, HeadDrop = .55;
	constexpr double ArmT = 4.6, ArmIn = 1.35, ArmOut = .8, ArmSafe = .7, ArmDip = .4;
	constexpr double ArmLift = .75, ArmBack = .12;                 // clear of the necks: reach beside the rack with level bottles, extra pull back while they turn
	constexpr double SlimBy = .08, SlimEnd = 1.28;                 // carried bottles are this much thinner until they are through the rack's front frame
	enum EPose { PNone, PA, PTH, PT, PI_, PB };
	struct FStep { double D; EPose To; bool bRack, bBelt; };
	constexpr FStep Steps[16] = {
		{1.0, PA}, {.12, PNone}, {.45, PTH}, {.45, PT}, {.1, PNone}, {.45, PI_}, {.3, PNone, true}, {.45, PT},
		{.1, PNone}, {.45, PTH}, {.45, PA}, {.12, PNone}, {1.0, PB}, {.12, PNone}, {.55, PNone, false, true}, {.15, PNone} };
	constexpr double WeightSum = 6.26;                             // of the 16 above
	constexpr double ArmSlow = ArmT / WeightSum;
	constexpr int32 KSettle = 1, KTurnIn = 2, KTurnOut = 10, KBackIn = 3, KOut = 7, KAway = 12, KBelt = 14;

	struct FPose { double Yaw = 0, R = 0, Y = 0, Rot = 0, Hy = 0; };

	struct FRack
	{
		int32 Ret = 0, Full = 0;       // empties still in it, full bottles in it
		uint64 Capped = 0;             // bit k: full bottle k has its cap
		bool bU = true; int32 K = 0;   // the slot it is on or going to
		double S = 0, Tgt = 0, V = 0;
		bool bLeaving = false; bool bFromU = true; int32 FromK = 0; double From = 0, Need = 0;
		double Slide = -1; int32 SlideRow = 0;     // the back empties rolling forward (rows SlideRow and, below row 4, the one above)
		double FSlide = -1; int32 FK0 = 0, FN = 0; // full bottles rolling to the back
		bool bGone = false; double Wait = 0;       // past the last slot, on its way off the end
	};
	struct FSlot { FRack* R = nullptr; FRack* Out = nullptr; bool Free() const { return !R && !Out; } };

	struct FArm
	{
		bool bLoad = false;
		double X = 0;                  // pedestal
		FPose B, From, Cur;
		int32 K = 0; double T = 0; bool bActed = false; double TgtY = 0, Dip = 0;
		int32 Lo = 0, Hi = 0;          // bottles on the half over lane 1 (lower row in the rack), over lane 2 (upper row)
		bool Cap[8] = {}, Full = false;// [column], [4 + column]
		int32 N() const { return Lo + Hi; }
	};

	inline FVector2D PathAt(double U)
	{
		if (U <= InL) return FVector2D(-4.7, 20.5 - U);
		if (U <= T2S) return FVector2D(-4.7 + (U - InL), 13);
		return FVector2D(18.8, 13 + (U - T2S));
	}
	inline int32 SectionAt(double U) { return U < SecFrom[1] ? 0 : U <= SecFrom[2] ? 1 : 2; }
	inline bool Overlap(double Ua, double Ub)        // racks are 1.46 x 1.1 and never turn
	{
		const FVector2D D = PathAt(Ua) - PathAt(Ub);
		return FMath::Abs(D.X) < 1.46 && FMath::Abs(D.Y) < 1.1;
	}
	// game turns about x and y as Unreal turns (axes y and z swapped, so the sign flips)
	inline FQuat TurnX(double A) { return FQuat(FVector(1, 0, 0), -A); }
	inline FQuat TurnY_(double A) { return FQuat(FVector(0, 0, 1), -A); }

	static FSLRobotMotion Motion;
	static TWeakObjectPtr<UWorld> MotionWorld;
}

const FSLRobotMotion& SLRobotMotion() { return SLRobotsIn::Motion; }

bool SLBreakMotor(const UObject* Context, int32 Index)
{
	USLSim* Sim = USLSim::Get(Context);
	if (!Sim || !Sim->S.bRunning || Sim->S.MotorDown[0] || Sim->S.MotorDown[1] || Sim->S.MotorDown[2]) return false;
	Sim->S.MotorDown[Index < 0 || Index > 2 ? FMath::RandRange(0, 2) : Index] = true;
	Sim->OnLog.Broadcast(TEXT("A Rack Conveyor Motor Overheated And Tripped. That Section Stopped: Go Fix It."));
	Sim->OnSound.Broadcast(ESLSound::MotorDown);
	return true;
}

// ====================================================================== the system
class FSLRobotsSystem : public ISLSystem
{
	using FRack = SLRobotsIn::FRack;
	using FArm = SLRobotsIn::FArm;
	using FPose = SLRobotsIn::FPose;

	TWeakObjectPtr<UWorld> World;
	TArray<TUniquePtr<FRack>> Racks;
	SLRobotsIn::FSlot U[6], L[6];
	FArm Arms[2];                                  // 0 unload, 1 load
	double FeedWait = 0;

	// drawing
	SLRobots::FPiece Turntable[2], Lower[2], Upper[2], Wrist[2], HeadTurn[2], Head[2], PushRow[5];
	double PushZ[5] = { .61, .61, .61, .61, .61 };
	SLRobots::FCopies Shells, JugLo, CapLo, Water, JugMid, CapMid, Rollers;
	TArray<TPair<FTransform, int32>> RollerRest;   // place, motor section
	double RollerTurn[3] = {};
	bool bRollersDrawn = false;

public:
	virtual void Begin(UWorld& W) override
	{
		using namespace SLRobotsIn;
		World = &W; MotionWorld = &W; Motion = FSLRobotMotion();
		SLRobots::FPieces P; P.Collect(W);
		for (int32 A = 0; A < 2; ++A)
		{
			const double X = A ? 1500 : 100;
			Arms[A].bLoad = A == 1; Arms[A].X = X / 100;
			Turntable[A].Take(P.Near(TEXT("Robot_Turntable"), FVector(X, 1095, 105)));
			Lower[A].Take(P.Near(TEXT("Robot_LowerArm"), FVector(X, 1095, 187)));
			Upper[A].Take(P.Near(TEXT("Robot_UpperArm"), FVector(X, 1056.9, 306)));
			Wrist[A].Take(P.Near(TEXT("Robot_Wrist"), FVector(X, 917.5, 266)));
			HeadTurn[A].Take(P.Near(TEXT("Robot_HeadTurn"), FVector(X, 917.5, 211)));
			Head[A].Take(P.Near(TEXT("Robot_Head"), FVector(X, 917.5, 211)));
		}
		// parked poses over the middle of the two lanes (machines.js mRobot)
		Arms[0].B = { 0, 1.775, 1.61, 0, UE_DOUBLE_PI };
		Arms[1].B = { FMath::Atan2(-.175, 1.95), FMath::Sqrt(.175 * .175 + 1.95 * 1.95), 1.61, 0, -UE_DOUBLE_HALF_PI - FMath::Atan2(-.175, 1.95) };
		const TCHAR* RowName[5] = { TEXT("RackPusher_Row_1"), TEXT("RackPusher_Row_2"), TEXT("RackPusher_Row_3"), TEXT("RackPusher_Row_4"), TEXT("RackPusher_Row_5") };
		for (int32 R = 0; R < 5; ++R) PushRow[R].Take(P.Near(RowName[R], FVector(100, 1361, 67.7 + 35 * R)));

		AActor* Own = SLRobots::MakeHolder(W, TEXT("SLRobots"));
		Shells.Make(Own, SLRobots::FindMesh(TEXT("BottleRack_Lo")), true);
		JugLo.Make(Own, SLRobots::FindMesh(TEXT("Jug_Body_lo")), false);
		CapLo.Make(Own, SLRobots::FindMesh(TEXT("Jug_Cap_lo")), false);
		Water.Make(Own, SLRobots::FindMesh(TEXT("Jug_Water_mid")), false);
		if (UInstancedStaticMeshComponent* C = Water.Comp.Get()) C->SetTranslucentSortPriority(1);      // see-through things are painted by distance: without this the bottle is sometimes painted over its own water
		JugMid.Make(Own, SLRobots::FindMesh(TEXT("Jug_Body_mid")), true);
		CapMid.Make(Own, SLRobots::FindMesh(TEXT("Jug_Cap_mid")), false);
		Rollers.Make(Own, SLRobots::FindMesh(TEXT("Rack_Roller")), false);
		MakeRollers();
		MakeWalls(Own);
		Restart();
	}

	virtual void End() override { Racks.Empty(); if (SLRobotsIn::MotionWorld == World) SLRobotsIn::Motion = FSLRobotMotion(); }

	virtual void ResetShift(FSLState& S) override
	{
		Restart();
		for (int32 M = 0; M < 3; ++M) { S.MotorDown[M] = false; S.MotorDownFor[M] = 0; }
		S.DropRequest.Reset(); S.bPickTaken = false; S.RacksShipped = 0;
		Lamps(S);
	}

	virtual void Step(FSLState& S, float Dt) override
	{
		TakeFixes(S);
		Motors(S, Dt);
		MoveRacks(S, Dt);
		for (int32 A = 0; A < 2; ++A)
		{
			const ESLMachState St = S.Mach(A ? ESLStation::Load : ESLStation::Unload).State;
			if (St != ESLMachState::Trip && St != ESLMachState::Jam) StepArm(S, Arms[A], double(Dt) * S.Speed);
		}
		Lamps(S);
		Report(S);
	}

	// ------------------------------------------------------------------ faults
private:
	void Restart()
	{
		using namespace SLRobotsIn;
		Racks.Empty();
		for (int32 K = 0; K < 6; ++K) { U[K] = FSlot(); L[K] = FSlot(); }
		for (int32 K = 0; K < 6; ++K) NewRack(true, K, RackN, SlotU[K]);     // 6 racks of returns waiting
		NewRack(false, 2, 0, SlotL[2]);                                      // 1 empty rack at the load robot
		for (FArm& A : Arms)
		{
			A.K = A.bLoad ? KBelt : 0; A.T = 0; A.bActed = false; A.Dip = 0; A.Lo = A.Hi = 0; A.Full = A.bLoad;
			A.From = A.Cur = A.B; A.TgtY = Target(A);
			for (bool& C : A.Cap) C = true;
		}
		FeedWait = 0;
		for (double& Z : PushZ) Z = .61;
		Motion = FSLRobotMotion();
	}

	static void Lamps(FSLState& S)
	{
		for (ESLStation St : { ESLStation::Unload, ESLStation::Load })
			S.Mach(St).Lamp = S.Mach(St).State == ESLMachState::Ok ? ESLLamp::Green : ESLLamp::Red;
	}

	void TakeFixes(FSLState& S)
	{
		for (int32 I = S.Fixes.Num() - 1; I >= 0; --I)
		{
			const FSLFix& F = S.Fixes[I];
			if (F.Motor >= 0)
			{
				if (F.Motor < 3) { S.MotorDown[F.Motor] = false; Say(TEXT("Rack Conveyor Motor Running Again. The Racks Are Rolling.")); }
			}
			else if (F.Station == ESLStation::Unload || F.Station == ESLStation::Load)
			{
				S.Mach(F.Station).State = ESLMachState::Ok;      // the head carries on where it stopped
			}
			else continue;
			S.Fixes.RemoveAt(I);
		}
	}

	void Say(const TCHAR* Text) const
	{
		if (UWorld* W = World.Get()) if (USLSim* Sim = W->GetSubsystem<USLSim>()) Sim->OnLog.Broadcast(Text);
	}

	void Motors(FSLState& S, float Dt)
	{
		// lane 3 (chat) may set MotorDown too, and brings its own words and sound
		bool bAny = false;
		for (int32 M = 0; M < 3; ++M)
		{
			S.MotorDownFor[M] = S.MotorDown[M] ? S.MotorDownFor[M] + Dt : 0;
			bAny |= S.MotorDown[M];
		}
		if (bAny || S.Calm > 0) return;                                               // lane 3 keeps Calm, also after a motor
		for (const FSLMachine& M : S.M) if (M.State != ESLMachState::Ok) return;      // only when all is fine
		const double P = 1.6 / 270 * S.Speed * (1 + .25 * FMath::Clamp(S.Shift - 1, 0, 8)) * (S.bOvertime ? 1.4 : 1)
			* (1 - .15 * S.Up[(int32)ESLUpgrade::Maintenance]) * S.Luck;
		if (FMath::FRand() < P * Dt) SLBreakMotor(World.Get());
	}

	// ------------------------------------------------------------------ racks (scene.js updateRacks)
	FRack* NewRack(bool bU, int32 K, int32 Ret, double At)
	{
		FRack* R = Racks.Add_GetRef(MakeUnique<FRack>()).Get();
		R->bU = bU; R->K = K; R->Ret = Ret; R->S = At; R->Tgt = (bU ? SLRobotsIn::SlotU : SLRobotsIn::SlotL)[K];
		(bU ? U : L)[K].R = R;
		return R;
	}
	static FRack* Here(const SLRobotsIn::FSlot& Q) { return Q.R && Q.R->S == Q.R->Tgt ? Q.R : nullptr; }
	FRack* AtRobot(bool bLoad) const { return Here(bLoad ? L[2] : U[5]); }

	// a slot is free again once the rack that left it is .45 m on its way (on the straight) or 1.8 m (lane end and turns)
	void Leave(FRack* R)
	{
		SLRobotsIn::FSlot& Old = (R->bU ? U : L)[R->K];
		Old.R = nullptr; Old.Out = R;
		R->bLeaving = true; R->bFromU = R->bU; R->FromK = R->K; R->From = R->S;
		R->Need = (R->bU ? R->K >= 3 : R->K <= 3) ? .45 : 1.8;
	}
	void MoveTo(FRack* R, bool bU, int32 K)
	{
		Leave(R);
		R->bU = bU; R->K = K; R->Tgt = (bU ? SLRobotsIn::SlotU : SLRobotsIn::SlotL)[K];
		(bU ? U : L)[K].R = R;
	}
	bool ArmClear(bool bLoad) const
	{
		const FArm& A = Arms[bLoad];
		return A.K >= SLRobotsIn::KAway || (A.K <= SLRobotsIn::KSettle && A.T == 0);
	}

	// is the player's camera looking at this spot? (racks come and go only while nobody watches, or after SeenWait)
	bool Watched(double AlongU) const
	{
		const UWorld* W = World.Get();
		const APlayerController* C = W ? W->GetFirstPlayerController() : nullptr;
		if (!C || !C->PlayerCameraManager) return false;
		const FVector2D P = SLRobotsIn::PathAt(AlongU);
		const FVector D = SLPos(P.X, 1.3, P.Y) - C->PlayerCameraManager->GetCameraLocation();
		return D.SizeSquared() < FMath::Square(4500.0) && FVector::DotProduct(D.GetSafeNormal(), C->PlayerCameraManager->GetCameraRotation().Vector()) > .45;
	}

	void MoveRacks(FSLState& S, double Dt)
	{
		using namespace SLRobotsIn;
		for (const TUniquePtr<FRack>& Q : Racks)
		{
			FRack& R = *Q;
			const double Ad = FMath::Abs(R.Tgt - R.S);
			if (Ad > 0)
			{
				if (S.MotorDown[SectionAt(R.S)]) R.V = 0;
				else
				{
					R.V = FMath::Min(FMath::Min(RackV, FMath::Sqrt(2 * RackA * Ad)), R.V + RackA * Dt);
					const double Go = R.V * Dt, Next = Ad <= FMath::Max(Go, 5e-5) ? R.Tgt : R.S + FMath::Sign(R.Tgt - R.S) * Go;
					bool bHit = false;
					for (const TUniquePtr<FRack>& O : Racks) bHit |= O != Q && Overlap(Next, O->S) && !Overlap(R.S, O->S);
					if (bHit) R.V = 0;
					else { R.S = Next; if (Next == R.Tgt) R.V = 0; }
				}
			}
			if (R.bLeaving && (FMath::Abs(R.S - R.From) >= R.Need || (R.S == R.Tgt && !R.bGone)))
			{
				(R.bFromU ? U : L)[R.FromK].Out = nullptr; R.bLeaving = false;
			}
			if (R.Slide >= 0) { R.Slide += Dt; if (R.Slide >= SlideT) R.Slide = -1; }
			if (R.FSlide >= 0) { R.FSlide += Dt; if (R.FSlide >= SlideT) R.FSlide = -1; }
		}

		// Queues, front first. If the unload robot's empty rack has nowhere to go and the load arm waits with an empty head,
		// the load rack leaves part-full (rejected bottles never come back, so empty racks would pile up).
		FRack* At = Here(U[5]);
		const bool bStuck = At && At->Ret <= 0 && !L[0].Free() && Arms[1].N() == 0 && Arms[1].K == KBelt && Arms[1].T == 0;
		for (int32 K = 4; K >= 0; --K)
		{
			FRack* Q = Here(L[K]);
			if (Q && L[K + 1].Free() && (K != 2 || ((Q->Full >= RackN || bStuck) && Q->FSlide < 0 && ArmClear(true)))) MoveTo(Q, false, K + 1);
		}
		if (At && At->Ret <= 0 && At->Slide < 0 && ArmClear(false) && L[0].Free()) MoveTo(At, false, 0);
		for (int32 K = 4; K >= 0; --K) if (FRack* Q = Here(U[K])) if (U[K + 1].Free()) MoveTo(Q, true, K + 1);
		Feed(S, Dt);
	}

	// STAND-IN until the forklifts exist: a rack of 40 empties appears at the very start of the infeed leg (by the lane)
	// and rolls in; a rack at the last slot rolls to the end of the outfeed leg and is taken away there. Both only
	// while the camera looks elsewhere, or after 8 s so the line never waits on it.
	void Feed(FSLState& S, double Dt)
	{
		using namespace SLRobotsIn;
		if (U[0].Free() && !S.MotorDown[0])
		{
			FeedWait += Dt;
			if (!Watched(0) || FeedWait >= SeenWait) { FeedWait = 0; NewRack(true, 0, RackN, 0); }
		}
		if (FRack* R = Here(L[5])) { Leave(R); R->bGone = true; R->Tgt = PathEnd; R->Wait = 0; }
		for (int32 I = Racks.Num() - 1; I >= 0; --I)
		{
			FRack* R = Racks[I].Get();
			if (!R->bGone || R->S != PathEnd) continue;
			R->Wait += Dt;
			if (Watched(PathEnd) && R->Wait < SeenWait) continue;
			if (R->bLeaving) (R->bFromU ? U : L)[R->FromK].Out = nullptr;
			if (R->Full > 0) ++S.RacksShipped;
			Racks.RemoveAt(I);
		}
	}

	// ------------------------------------------------------------------ arms (render.js robotCycle, scene.js headPlan / robotPass)
	static bool PassAt(int32 Done, int32& K, int32& Left)
	{
		int32 C = 0;
		for (K = 0; K < 6; ++K) { C += SLRobotsIn::PassSize(K); if (Done < C) { Left = C - Done; return true; } }
		K = 0; Left = 0; return false;
	}
	// which rack row the lower half of the head lines up with, and which halves work
	static int32 HeadPlan(const FArm& A, int32 K, bool& bLo, bool& bHi)
	{
		bLo = bHi = true;
		if (K < 4) return SLRobotsIn::Passes[K].A;
		if (A.bLoad) { bLo = A.Lo > 0; bHi = !bLo; }
		else { bHi = A.Hi < 4; bLo = !bHi; }
		return bLo ? 4 : 3;
	}
	double Target(const FArm& A) const
	{
		using namespace SLRobotsIn;
		const FRack* R = AtRobot(A.bLoad);
		int32 K, Left; bool a, b;
		PassAt(R ? (A.bLoad ? R->Full : RackN - R->Ret) : 0, K, Left);
		return RackTop + HoleY0 + (HeadPlan(A, K, a, b) + .5) * Hole;
	}
	bool HasWork(const FArm& A) const
	{
		const FRack* R = AtRobot(A.bLoad);
		return R && (A.bLoad ? R->Full < SLRobotsIn::RackN : R->Ret > 0);
	}
	void RackPass(FArm& A)
	{
		using namespace SLRobotsIn;
		FRack* R = AtRobot(A.bLoad);
		int32 K, Left; bool bLo, bHi;
		if (!R || !PassAt(A.bLoad ? R->Full : RackN - R->Ret, K, Left)) return;
		HeadPlan(A, K, bLo, bHi);
		int32 N = 0;
		for (int32 Half = 0; Half < 2; ++Half)
		{
			if (!(Half ? bHi : bLo)) continue;
			int32& On = Half ? A.Hi : A.Lo;
			const int32 M = FMath::Min(A.bLoad ? On : 4 - On, Left - N);
			if (A.bLoad)
				for (int32 Col = 0; Col < M; ++Col)           // the head faces the rack turned round: its column 3 is the rack's column 0
				{
					const uint64 Bit = uint64(1) << (R->Full + N + Col);
					if (A.Cap[Half * 4 + 3 - Col]) R->Capped |= Bit; else R->Capped &= ~Bit;
				}
			On += A.bLoad ? -M : M; N += M;
		}
		if (A.bLoad)
		{
			if (N && Passes[K].bBack) { R->FSlide = 0; R->FK0 = R->Full; R->FN = N; }
			R->Full += N; Motion.Loaded += N; return;
		}
		R->Ret -= N; Motion.Unloaded += N;
		if (N && N == Left && K % 2 == 0) { R->Slide = 0; R->SlideRow = Passes[K].A; }   // front bottles gone: the back ones come forward
	}

	FPose PoseOf(SLRobotsIn::EPose P, const FArm& A) const
	{
		using namespace SLRobotsIn;
		const double Wy = A.TgtY + HeadDrop - TurnY, Top = FMath::Max(Wy + ArmSafe, A.B.Y);
		switch (P)
		{
		case PB: return A.B;
		case PA: return { UE_DOUBLE_PI, ArmOut, Top, 0, 0 };
		case PTH: return { UE_DOUBLE_PI, ArmLift, Top, UE_DOUBLE_HALF_PI, 0 };
		case PT: return { UE_DOUBLE_PI, ArmLift, Wy, UE_DOUBLE_HALF_PI, 0 };
		default: return { UE_DOUBLE_PI, ArmIn, Wy, UE_DOUBLE_HALF_PI, 0 };
		}
	}

	void StepArm(FSLState& S, FArm& A, double Dt)
	{
		using namespace SLRobotsIn;
		const FStep& St = Steps[A.K];
		if (A.T == 0)
		{
			if (A.K == KSettle) { if (!HasWork(A)) return; A.TgtY = Target(A); }       // waits up beside the rack
			if (A.K == KBelt)
			{
				if (A.bLoad ? !(S.bPickReady && S.PickZone.Num() >= 8 && !S.bPickTaken)
					: !(S.bDropZoneFree && S.DropRequest.Num() == 0 && SLRobots::LineIsLive())) return;
			}
		}
		A.T += Dt / ArmSlow;
		const double F = FMath::Min(1.0, A.T / St.D), E = Ease(F);
		if (St.To != PNone)
		{
			const FPose To = PoseOf(St.To, A);
			double WR = E, WHy = E, WYaw = E;
			if (St.To == PB) { WR = Ease((F - .25) / .6); WHy = Ease((F - .55) / .45); WYaw = Ease(F / .8); }
			else if (St.To == PA && A.K == 0) { WR = Ease(F / .6); WHy = Ease(F / .4); WYaw = Ease((F - .15) / .85); }
			A.Cur.Yaw = FMath::Lerp(A.From.Yaw, To.Yaw, WYaw); A.Cur.R = FMath::Lerp(A.From.R, To.R, WR);
			A.Cur.Y = FMath::Lerp(A.From.Y, To.Y, E); A.Cur.Rot = FMath::Lerp(A.From.Rot, To.Rot, E); A.Cur.Hy = FMath::Lerp(A.From.Hy, To.Hy, WHy);
			// turning the bottles level or upright swings their bases out toward the necks in the rack: pull back for it
			if (A.K == KTurnIn || A.K == KTurnOut) A.Cur.R -= ArmBack * FMath::Square(FMath::Sin(UE_DOUBLE_PI * F));
		}
		if ((St.bRack || St.bBelt) && !A.bActed && F >= (St.bBelt ? .5 : 1))
		{
			A.bActed = true;
			if (St.bRack) RackPass(A);
			else if (A.bLoad)
			{
				const int32 N = FMath::Min(8, S.PickZone.Num());
				A.Lo = FMath::Min(4, N); A.Hi = N - A.Lo;
				for (int32 I = 0; I < N; ++I) A.Cap[(I / 4) * 4 + 3 - I % 4] = S.PickZone[I].bCapped;   // 0 = front = the head's column 3
				S.bPickTaken = true; ++Motion.Cycles[1];
			}
			else
			{
				S.DropRequest.SetNum(A.N());           // plain empties; lane 1 gives them their ids and their troubles
				A.Lo = A.Hi = 0; ++Motion.Cycles[0];
			}
		}
		A.Dip = St.bBelt ? FMath::Sin(UE_DOUBLE_PI * F) * ArmDip : 0;
		if (F >= 1)
		{
			const double Over = A.T - St.D;            // what is left of this rules step goes to the next arm step
			A.From = A.Cur; A.bActed = false; A.Dip = 0;
			A.K = A.K == KOut && (A.bLoad ? A.N() > 0 : A.N() < 8) && HasWork(A) ? KBackIn : (A.K + 1) % 16;
			A.T = A.K == KSettle || A.K == KBelt ? 0 : Over;      // these two start by waiting
			if (A.K == 0 || A.K == KBackIn) A.TgtY = Target(A);
		}
	}

	void Report(const FSLState& S)
	{
		using namespace SLRobotsIn;
		for (int32 A = 0; A < 2; ++A)
		{
			Motion.bArmLow[A] = Arms[A].K >= KAway; Motion.Step[A] = Arms[A].K; Motion.Held[A] = Arms[A].N();
		}
		Motion.bPickHold = S.PickZone.Num() >= 8 || (Arms[1].K == KBelt && Arms[1].bActed) || Arms[1].K == KBelt + 1;
		for (float& V : Motion.SectionSpeed) V = 0;
		for (const TUniquePtr<FRack>& R : Racks) { float& V = Motion.SectionSpeed[SectionAt(R->S)]; V = FMath::Max(V, float(R->V)); }
		Motion.RacksIn = Racks.Num();
		Motion.UnloadRackU = AtRobot(false) ? SlotU[5] : -1; Motion.LoadRackU = AtRobot(true) ? SlotL[2] : -1;
	}

	// ------------------------------------------------------------------ drawing
	void MakeWalls(AActor* Own)
	{
		if (!Own) return;
		int32 I = 0;
		for (const auto& W : SLRobotsIn::Walls)
		{
			UBoxComponent* B = NewObject<UBoxComponent>(Own, FName(*FString::Printf(TEXT("RackConveyorWall%d"), ++I)));
			B->SetMobility(EComponentMobility::Movable);
			B->SetBoxExtent(FVector(W[1] - W[0], W[3] - W[2], SLRobotsIn::WallTop) * 50, false);
			B->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			B->SetCollisionObjectType(ECC_WorldStatic);
			B->SetCollisionResponseToAllChannels(ECR_Ignore);
			B->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);        // walking, jumping, landing a belt hop
			B->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
			B->SetGenerateOverlapEvents(false);
			B->CanCharacterStepUpOn = ECB_No;
			B->SetCanEverAffectNavigation(false);
			B->SetupAttachment(Own->GetRootComponent());
			B->SetRelativeLocation(SLPos((W[0] + W[1]) / 2, SLRobotsIn::WallTop / 2, (W[2] + W[3]) / 2));
			B->RegisterComponent();
			Own->AddInstanceComponent(B);
		}
	}
	void MakeRollers()
	{
		using namespace SLRobotsIn;
		auto Add = [this](double X, double Z, double RotY, int32 Sec) { RollerRest.Emplace(FTransform(TurnY_(RotY), SLPos(X, .3, Z)), Sec); };
		for (int32 I = 0; .1 + .17 * I <= PathEnd - .1 + 1e-9; ++I)
		{
			const double At = .1 + .17 * I;
			if (FMath::Abs(At - InL) < .95 - 1e-9 || FMath::Abs(At - T2S) < .95 - 1e-9) continue;
			const FVector2D P = PathAt(At);
			Add(P.X, P.Y, At < InL ? UE_DOUBLE_HALF_PI : At < T2S ? 0 : -UE_DOUBLE_HALF_PI, SectionAt(At));
		}
		for (int32 I = 0; I < 10; ++I) { Add(-4.7, 13.825 - .17 * I, UE_DOUBLE_HALF_PI, 0); Add(17.975 + .17 * I, 13, 0, 2); }
	}

public:
	virtual void Draw(FSLState& S, float Dt) override
	{
		using namespace SLRobotsIn;
		for (int32 I = 0; I < 2; ++I) DrawArm(I);
		for (const TUniquePtr<FRack>& R : Racks) DrawRack(*R);
		Shells.Flush(); JugLo.Flush(); CapLo.Flush(); Water.Flush(); JugMid.Flush(); CapMid.Flush();

		// the pushers behind the unload rack follow the back bottles as they come forward, then pull back
		const FRack* At = AtRobot(false);
		for (int32 R = 0; R < 5; ++R)
		{
			const bool bPush = At && At->Slide >= 0 && (R == At->SlideRow || (At->SlideRow < 4 && R == At->SlideRow + 1));
			PushZ[R] = bPush ? FMath::Min(.61, FMath::Lerp(BackZ, FrontZ, Ease(At->Slide / SlideT)) + .255) : FMath::Min(.61, PushZ[R] + 3.0 * Dt);
			PushRow[R].Shift(FVector(0, (PushZ[R] - .61) * 100, 0));
		}

		const bool bRoll = S.bRunning && !S.bPaused && (Motion.SectionSpeed[0] > 0 || Motion.SectionSpeed[1] > 0 || Motion.SectionSpeed[2] > 0);
		if (bRoll || !bRollersDrawn)
		{
			bRollersDrawn = true;
			for (int32 K = 0; K < 3; ++K) if (bRoll) RollerTurn[K] = FMath::Fmod(RollerTurn[K] + Motion.SectionSpeed[K] / .045 * Dt, UE_DOUBLE_TWO_PI);
			for (const TPair<FTransform, int32>& R : RollerRest)
				Rollers.T.Emplace(R.Key.GetRotation() * FQuat(FVector(0, 1, 0), RollerTurn[R.Value]), R.Key.GetLocation());
			Rollers.Flush();
		}
	}

private:
	void DrawArm(int32 I)
	{
		using namespace SLRobotsIn;
		const FArm& A = Arms[I];
		// two-bone IK in the arm's own plane: h along -z of the turning arm, v up
		const double Wv = A.Cur.Y - A.Dip, Dv = Wv - ShY, Dh = A.Cur.R;
		const double D = FMath::Clamp(FMath::Sqrt(Dh * Dh + Dv * Dv), FMath::Abs(L1 - L2) + .002, L1 + L2 - .002);
		const double Th = FMath::Atan2(Dv, Dh) + FMath::Acos(FMath::Clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1.0, 1.0));
		const double Ev = ShY + L1 * FMath::Sin(Th), Eh = L1 * FMath::Cos(Th);

		const FTransform Turn(TurnY_(A.Cur.Yaw), SLPos(A.X, TurnY, PedZ));
		auto Child = [](const FQuat& Q, double X, double Y, double Z, const FTransform& Parent) { return FTransform(Q, SLPos(X, Y, Z)) * Parent; };
		Turntable[I].Put(Turn);
		Lower[I].Put(Child(TurnX(-FMath::Atan2(Ev - ShY, -Eh)), 0, ShY, 0, Turn));
		Upper[I].Put(Child(TurnX(-FMath::Atan2(Wv - Ev, -(Dh - Eh))), 0, Ev, -Eh, Turn));
		const FTransform W = Child(FQuat::Identity, 0, Wv, -Dh, Turn), H = Child(TurnY_(A.Cur.Hy), 0, -HeadDrop, 0, W), Hd = Child(TurnX(A.Cur.Rot), 0, 0, 0, H);
		Wrist[I].Put(W); HeadTurn[I].Put(H); Head[I].Put(Hd);

		// the bottles on the head; they shrink to rack size as the head turns them level (they fit the holes at .85)
		const double Level = FMath::Clamp(A.Cur.Rot / UE_DOUBLE_HALF_PI, 0.0, 1.0), Sc = 1 - .15 * Level;
		const double Wide = Sc * (1 - SlimBy * Level * (1 - Ease((A.Cur.R - SlimEnd) / (ArmIn - SlimEnd))));
		for (int32 Half = 0; Half < 2; ++Half)
			for (int32 C = 0; C < (Half ? A.Hi : A.Lo); ++C)
			{
				const FTransform J = FTransform(FQuat::Identity, SLPos(-.525 + .35 * C, -.08 - .6 * Sc, Half ? -.175 : .175), FVector(Wide, Wide, Sc)) * Hd;
				JugMid.T.Add(J);
				if (A.bLoad) Water.T.Add(J);
				if (A.Cap[Half * 4 + C]) CapMid.T.Add(FTransform(FQuat::Identity, FVector(0, 0, 62)) * J);
			}
	}

	void DrawRack(const FRack& R)
	{
		using namespace SLRobotsIn;
		const FVector2D P = PathAt(R.S);
		Shells.T.Emplace(FQuat::Identity, SLPos(P.X, RackTop, P.Y));
		const FQuat Lie = TurnX(-UE_DOUBLE_HALF_PI);           // neck to the front, toward the robots
		auto Jug = [&](int32 Row, int32 Col, double Mid, bool bFull, bool bCap)
		{
			const FTransform T(Lie, SLPos(P.X + (Col - 1.5) * Hole, RackTop + HoleY0 + Row * Hole, P.Y + Mid + .3 * JugS), FVector(JugS));
			JugLo.T.Add(T);
			if (bFull) Water.T.Add(T);
			if (bCap) CapLo.T.Add(FTransform(FQuat::Identity, FVector(0, 0, 62)) * T);
		};
		// empties: 2 deep, then 1 at the front once the front one is out
		int32 Taken = RackN - R.Ret;
		for (int32 G = 0; G < 3 && R.Ret > 0; ++G)
		{
			const int32 Row0 = G * 2, Half = G < 2 ? 8 : 4, Tg = FMath::Clamp(Taken, 0, 2 * Half);
			Taken -= Tg;
			for (int32 J = 0; J < Half; ++J)
			{
				const int32 N = Tg >= Half ? (J < Tg - Half ? 0 : 1) : (J < Tg ? 1 : 2), Row = Row0 + J / 4, Col = J % 4;
				if (N == 2) { Jug(Row, Col, BackZ, false, true); Jug(Row, Col, FrontZ, false, true); }
				else if (N == 1) Jug(Row, Col, R.Slide >= 0 && R.SlideRow == Row0 ? FMath::Lerp(BackZ, FrontZ, Ease(R.Slide / SlideT)) : FrontZ, false, true);
			}
		}
		// full ones, in the order they went in
		int32 K = 0;
		for (const FPass& Ps : Passes)
			for (int32 Row = Ps.A; Row <= Ps.B; ++Row)
				for (int32 Col = 0; Col < 4; ++Col, ++K)
				{
					if (K >= R.Full) return;
					double Z = Ps.bBack ? BackZ : FrontZ;
					if (R.FSlide >= 0 && K >= R.FK0 && K < R.FK0 + R.FN) Z = FMath::Lerp(FrontZ, BackZ, Ease(R.FSlide / SlideT));
					Jug(Row, Col, Z, true, (R.Capped >> K) & 1);
				}
	}
};

SL_REGISTER(20, FSLRobotsSystem)
