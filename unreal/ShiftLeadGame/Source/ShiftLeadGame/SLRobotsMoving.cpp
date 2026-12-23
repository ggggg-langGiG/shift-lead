#include "SLRobotsMoving.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#if __has_include("SLLine.h")
#include "SLLine.h"
#define SLMOVING_HAS_LINE 1
#else
#define SLMOVING_HAS_LINE 0
#endif

namespace SLMoving
{
	static FFound GFound;
	const FFound& Found() { return GFound; }

	static FAutoConsoleCommand PiecesCommand(TEXT("SL.Pieces"), TEXT("Lists the moving pieces that were not found in the map"),
		FConsoleCommandDelegate::CreateLambda([]
		{
			UE_LOG(LogTemp, Display, TEXT("SLMoving: Found %d Of %d Moving Pieces"), GFound.Found, GFound.Wanted);
			for (const FString& M : GFound.Missing) UE_LOG(LogTemp, Display, TEXT("SLMoving: Missing %s"), *M);
		}));

	// The part of lane 1's phases this file draws. Everything at rest while lane 1 is missing.
	struct FSlots { float Pusher = 0, Heads = 0, Fill = 0; bool bIn = false, bOut = false, bPush = false, bTest = false, bTested = false; uint16 Present = 0, Bad = 0; };
	struct FLine
	{
		bool bLive = false;
		float ClawDown = 0, ClawGrip = 0, ClawSide = 0, SniffHead = 0, SniffKick = 0, RejectKick = 0;
		bool bClawCap[3] = {}, bGate = true, bPurge = false, bWashIndex = false;
		FSlots Leak, Filler;
		bool bBelt[16] = {}, bEye[16] = {}, bDrop[2] = {}, bPick[2] = {};
	};

#if SLMOVING_HAS_LINE
	static void Copy(FSlots& To, const FSLSlotMotion& M)
	{
		To.Pusher = M.Pusher; To.Heads = M.Heads; To.Fill = M.Fill; To.bIn = M.bInfeedMoving; To.bOut = M.bOutfeedMoving;
		To.bPush = M.Phase == ESLSlotPhase::Push; To.bTest = M.Phase == ESLSlotPhase::Test; To.bTested = M.bTested;
		To.Present = M.Present; To.Bad = M.Bad;
	}
#endif
	static FLine ReadLine()
	{
		FLine L;
#if SLMOVING_HAS_LINE
		const FSLLineMotion& M = SLLineMotion();
		if (!M.bLive) return L;
		L.bLive = true;
		L.ClawDown = M.ClawDown; L.ClawGrip = M.ClawGrip; L.ClawSide = M.ClawSide; L.bGate = M.bDecapGate;
		L.SniffHead = M.SniffHead; L.SniffKick = M.SniffKick; L.bPurge = M.bSniffPurge; L.RejectKick = M.RejectKick;
		L.bWashIndex = M.Wash == ESLWashPhase::Index;
		Copy(L.Leak, M.Leak); Copy(L.Filler, M.Filler);
		for (int32 K = 0; K < 3; ++K) L.bClawCap[K] = M.bClawCap[K];
		for (int32 K = 0; K < 16; ++K) { L.bBelt[K] = M.bBelt[K]; L.bEye[K] = M.bBeltEye[K]; }
		for (int32 K = 0; K < 2; ++K) { L.bDrop[K] = M.bDropLane[K]; L.bPick[K] = M.bPickLane[K]; }
#endif
		return L;
	}

	// ---- colours, the same plain numbers the lamp materials were made with
	static const FLinearColor GreenOn(.212f, 1, .478f), GreenOff(.047f, .165f, .078f), AmberOn(1, .698f, .102f), AmberOff(.2f, .141f, .039f), RedOn(1, .176f, .125f), RedOff(.2f, .047f, .039f);
	static const FLinearColor LampDark(.106f, .122f, .141f), TestBlue(.165f, .424f, 1), LeakRed(1, .176f, .125f), PassGreen(.212f, 1, .478f);

	struct FLamp
	{
		TWeakObjectPtr<UMaterialInstanceDynamic> Mat;
		FLinearColor Now = FLinearColor(-1, -1, -1);
		void Take(AActor* A)
		{
			UPrimitiveComponent* C = A ? Cast<UPrimitiveComponent>(A->GetRootComponent()) : nullptr;
			if (!C || !C->GetNumMaterials()) return;
			Mat = C->CreateDynamicMaterialInstance(0);
		}
		// bLit: the light itself shines. Not lit: the bare dark lens.
		void Set(const FLinearColor& C, bool bLit = true)
		{
			const FLinearColor Key(C.R, C.G, C.B, bLit ? 1.f : 0.f);
			UMaterialInstanceDynamic* M = Mat.Get();
			if (!M || Key == Now) return;
			Now = Key;
			static const FName Colour(TEXT("Colour")), Glow(TEXT("Glow"));
			M->SetVectorParameterValue(Colour, bLit ? FLinearColor::Black : C);
			M->SetVectorParameterValue(Glow, bLit ? C : FLinearColor::Black);
		}
	};

	// A chain picture that runs. Needs the scalar ScrollU in M_Solid (see NOTES.md); without it the belts simply look still.
	struct FChain
	{
		TWeakObjectPtr<UMaterialInstanceDynamic> Mat;
		double PerMetre = 3.333;       // picture repeats per metre along the piece's own x (or y, on the leak tester and filler)
		double U = 0;
		void Add(AActor* A)
		{
			UPrimitiveComponent* C = A ? Cast<UPrimitiveComponent>(A->GetRootComponent()) : nullptr;
			if (!C) return;
			for (int32 I = 0; I < C->GetNumMaterials(); ++I)
			{
				UMaterialInterface* M = C->GetMaterial(I);
				if (!M || !M->GetName().Contains(TEXT("ChainBelt"))) continue;
				if (Mat.IsValid()) C->SetMaterial(I, Mat.Get());
				else Mat = C->CreateDynamicMaterialInstance(I);
			}
		}
		void Run(double Metres)        // forward along the piece
		{
			UMaterialInstanceDynamic* M = Mat.Get();
			if (!M || Metres == 0) return;
			U = FMath::Frac(U - Metres * PerMetre);
			static const FName ScrollU(TEXT("ScrollU"));
			M->SetScalarParameterValue(ScrollU, float(U));
		}
	};

	// belt pieces: Unreal x, y of their place in the map, belt section (0..15), and whether it is a bend / laid against the flow
	struct FBeltPiece { float X, Y; int32 Section; bool bBend, bBack; };
	static const FBeltPiece BeltPieces[] = {
		{-45,900,0}, {-165.4f,900,0}, {-285.8f,900,0}, {-406.3f,900,0}, {-526.7f,900,0}, {-647.1f,900,1}, {-767.5f,900,1}, {-887.9f,900,1}, {-1008.3f,900,1},
		{-1128.8f,900,2}, {-1249.2f,900,2}, {-1369.6f,900,2}, {-1490,900,2,true}, {-1640,750,3}, {-1640,637.5f,3}, {-1640,525,3}, {-1640,412.5f,3}, {-1640,300,3,true},
		{-1490,150,4}, {-1368.2f,150,4}, {-1246.4f,150,4}, {-1124.6f,150,4}, {-1002.9f,150,5}, {-881.1f,150,5}, {-759.3f,150,5}, {-492.5f,5,5,true,true},
		{-492.5f,5,6}, {-492.5f,-140,6}, {-637.5f,-430,6,true,true}, {-637.5f,-430,6}, {-762.5f,-430,7}, {-887.5f,-430,7}, {-1012.5f,-430,7}, {-1137.5f,-430,7},
		{-1262.5f,-430,8}, {-1387.5f,-430,8}, {-1512.5f,-430,8}, {-1637.5f,-430,8,true}, {-1767.5f,-560,8}, {-1767.5f,-1130,9}, {-1767.5f,-1140,9,true},
		{-1657.5f,-1250,9}, {-1551.2f,-1250,9}, {-1445,-1250,10}, {-1330,-1250,10}, {-1215,-1250,10}, {-1100,-1250,11}, {-985,-1250,11}, {-842.5f,-1250,11},
		{1300,-1250,12}, {1350,-1250,12,true}, {1500,-1100,12}, {1500,-520,13}, {1500,-350,13}, {1500,-220,14}, {1500,-90,14}, {1500,40,14},
		{1500,170,15}, {1500,300,15}, {1500,413.8f,15}, {1500,527.5f,15}, {1500,641.3f,15} };
	static const FVector2D BeltEyes[16] = { {-616,870.5}, {-1187.1,870.5}, {-1610.5,725}, {-1543.8,186.9}, {-944.4,179.5}, {-463,-60}, {-737.7,-459.5}, {-1297.9,-459.5},
		{-1738,-570}, {-1445,-1220.5}, {-1072.5,-1220.5}, {-700,-1220.5}, {1470.5,-1080}, {1470.5,-165}, {1470.5,190}, {1470.5,755} };

	// lamps on machines: x, y, station (Num = the cap hopper)
	struct FLampSpot { float X, Y; ESLStation Station; };
	static const FLampSpot Stacks[] = {
		{-1730,675,ESLStation::Decap}, {-447.5f,-170,ESLStation::Sniff}, {-1857.4f,-585,ESLStation::Leak}, {-1010,-1305,ESLStation::Visual}, {1590,-1065,ESLStation::Fill},
		{1580,-470,ESLStation::Cap}, {1595,335,ESLStation::Reject}, {-660,-1400,ESLStation::Pre}, {-160,-1400,ESLStation::Chem}, {340,-1400,ESLStation::Rinse}, {840,-1400,ESLStation::Ozone},
		{408,737,ESLStation::Unload}, {1808,737,ESLStation::Load}, {1957.5f,-545,ESLStation::Num} };
	enum { PanelWash = 11, PanelRinse = 12 };      // the two tank lamps on the dose station
	static const FLampSpot Panels[] = {
		{-1493,385,ESLStation::Decap}, {-389.5f,-97,ESLStation::Sniff}, {-1619.4f,-635.1f,ESLStation::Leak}, {-1010,-1288,ESLStation::Visual}, {1352,-1015,ESLStation::Fill},
		{1363,-227,ESLStation::Cap}, {1438,238,ESLStation::Reject}, {-235,-1033,ESLStation::Pre}, {240,-1035,ESLStation::Chem}, {350,695,ESLStation::Unload}, {1750,695,ESLStation::Load},
		{212,-1035,ESLStation::Chem}, {268,-1035,ESLStation::Rinse} };
}

class FSLMovingSystem : public ISLSystem
{
	using FPiece = SLRobots::FPiece;
	using FLamp = SLMoving::FLamp;
	using FChain = SLMoving::FChain;

	SLRobots::FPieces P;
	double Clock = 0;                                  // seconds of screen time, for blinking and fans

	FPiece Carriage, Claw[3], Finger[3][3], StopPin, Heap[3], HeapFill[3], Sampling, SniffKicker, RejectKicker;
	FPiece Pusher[2], Heads[2], HeadLampAt[12], Water[12], Level[2], CapFill, Fan[2], Paddle, PickPin, MotorBody[3], MotorLampAt[3];
	FLamp HeadLamp[12], Beacon, Rings[2], MotorLamp[3];
	FLamp Stack[UE_ARRAY_COUNT(SLMoving::Stacks)][3], Panel[UE_ARRAY_COUNT(SLMoving::Panels)];
	FLamp BeltEye[16], DecapEye[3], SniffEye[2], FullEye[2], RejectLaneEye, RejectBeltEye, DropEye[2], PickEye[2], Overhead[2];
	FChain Belt[16], BeltBack[16], InChain[2], OutChain[2], WashBed, DropLane[2], PickLane[2];
	SLRobots::FCopies Caps;                            // in the claws, falling into the scrap bin, on the overhead conveyor
	double Fall[3] = { -1, -1, -1 }; bool bHadCap[3] = {};
	double CapPhase = 0, PaddleT = 0, PinT = 0, KickShown = 0;

	AActor* Want(const TCHAR* Name, double X, double Y)
	{
		AActor* A = P.Near(Name, FVector(X, Y, 0));
		++SLMoving::GFound.Wanted;
		if (A) ++SLMoving::GFound.Found; else SLMoving::GFound.Missing.Add(FString::Printf(TEXT("%s At %.0f, %.0f"), Name, X, Y));
		return A;
	}

public:
	virtual void Begin(UWorld& W) override
	{
		using namespace SLMoving;
		GFound = FFound();
		P.Collect(W);
		// decapper
		Carriage.Take(Want(TEXT("Carriage"), -1640, 525));
		StopPin.Take(Want(TEXT("StopPin"), -1652, 465));
		const FVector2D FingerAt[3] = { {5, 0}, {-2.5, 4.33}, {-2.5, -4.33} };
		for (int32 K = 0; K < 3; ++K)
		{
			const double Y = 485 + 40 * K;
			Claw[K].Take(Want(*FString::Printf(TEXT("Claw%d"), K + 1), -1640, Y));
			for (int32 F = 0; F < 3; ++F) Finger[K][F].Take(Want(*FString::Printf(TEXT("Claw%d_Finger%d"), K + 1, F + 1), -1640 + FingerAt[F].X, Y + FingerAt[F].Y));
			Heap[K].Take(Want(TEXT("CapHeap"), -1458, Y)); HeapFill[K].Take(Want(TEXT("CapHeapFill"), -1458, Y));
			DecapEye[K].Take(Want(TEXT("PhotoEye_StatusLed"), -1669.5, Y));
		}
		// sniffer
		Sampling.Take(Want(TEXT("SamplingHead"), -492.5, -140)); SniffKicker.Take(Want(TEXT("KickerPlate"), -516.5, -210));
		Beacon.Take(Want(TEXT("BeaconAmber_Lamp"), -492.5, -115));
		SniffEye[0].Take(Want(TEXT("PhotoEye_StatusLed"), -522, -190)); SniffEye[1].Take(Want(TEXT("PhotoEye_StatusLed"), -450, -140));
		// leak tester [0], filler [1]
		const FVector2D PushAt[2] = { {-1830.5, -850}, {1563, -800} }, Mid[2] = { {-1767.5, -850}, {1500, -800} }, FullAt[2] = { {-1834.1, -1048}, {1566.5, -602} };
		for (int32 I = 0; I < 2; ++I)
		{
			Pusher[I].Take(Want(TEXT("Pusher"), PushAt[I].X, PushAt[I].Y));
			Heads[I].Take(Want(TEXT("HeadCarriage"), Mid[I].X, Mid[I].Y));
			InChain[I].Add(Want(TEXT("InfeedChain"), Mid[I].X, Mid[I].Y)); OutChain[I].Add(Want(TEXT("OutfeedChain"), Mid[I].X, Mid[I].Y));
			FullEye[I].Take(Want(TEXT("PhotoEye_StatusLed"), FullAt[I].X, FullAt[I].Y));
		}
		for (int32 K = 0; K < 12; ++K)
		{
			AActor* A = Want(TEXT("HeadLamp_01"), -1759.9, -652 - 36 * K);
			HeadLampAt[K].Take(A); HeadLamp[K].Take(A);
			AActor* Wet = Want(TEXT("JugWater_01"), 1500, -998 + 36 * K); Water[K].Take(Wet);
			if (UPrimitiveComponent* C = Wet ? Cast<UPrimitiveComponent>(Wet->GetRootComponent()) : nullptr) C->SetTranslucentSortPriority(1);      // painted after the bottle round it
		}
		// reject lane, washer, cap hopper, fans
		RejectKicker.Take(Want(TEXT("Kicker"), 1530, 300));
		RejectLaneEye.Take(Want(TEXT("PhotoEye_StatusLed"), 1404.6, 266.5)); RejectBeltEye.Take(Want(TEXT("PhotoEye_StatusLed"), 1530.5, 240));
		WashBed.Add(Want(TEXT("ChainBed"), 300, -1250)); WashBed.PerMetre = .2;
		Level[0].Take(Want(TEXT("LevelFill_ChemicalWash"), 50, -1198)); Level[1].Take(Want(TEXT("LevelFill_ChemicalRinse"), 550, -1198));
		// fill and rings of one tank share a colour, so they get one lamp each
		LevelLamp[0].Take(Level[0].Actor.Get()); LevelLamp[1].Take(Level[1].Actor.Get());
		Rings[0].Take(Want(TEXT("LevelRings_ChemicalWash"), 50, -1280)); Rings[1].Take(Want(TEXT("LevelRings_ChemicalRinse"), 550, -1280));
		CapFill.Take(Want(TEXT("CapFill"), 1862.5, -640));
		const TArray<TWeakObjectPtr<AActor>>& Rotors = P.All(TEXT("CeilingFan_Rotor"));
		GFound.Wanted += 2; GFound.Found += FMath::Min(2, Rotors.Num());
		for (int32 I = 0; I < 2; ++I) if (Rotors.IsValidIndex(I)) Fan[I].Take(Rotors[I].Get()); else GFound.Missing.Add(TEXT("CeilingFan_Rotor"));
		// robots' own zones, motors
		DropLane[0].Add(Want(TEXT("DropZone_LaneBelt_1"), 100, 900)); DropLane[1].Add(Want(TEXT("DropZone_LaneBelt_2"), 100, 935));
		PickLane[0].Add(Want(TEXT("PickZone_LaneBelt_1"), 1500, 900)); PickLane[1].Add(Want(TEXT("PickZone_LaneBelt_2"), 1535, 900));
		Paddle.Take(Want(TEXT("PickZone_SplitterPaddle"), 1517.5, 780.5)); PickPin.Take(Want(TEXT("PickZone_StopPin"), 1500, 763.5));
		DropEye[0].Take(Want(TEXT("PhotoEye_StatusLed"), 27.5, 869.5)); DropEye[1].Take(Want(TEXT("PhotoEye_StatusLed"), 27.5, 965.5));
		PickEye[0].Take(Want(TEXT("PhotoEye_StatusLed"), 1469.5, 960)); PickEye[1].Take(Want(TEXT("PhotoEye_StatusLed"), 1565.5, 970));
		Overhead[0].Take(Want(TEXT("OverheadSensor_StatusLed"), 189, 900)); Overhead[1].Take(Want(TEXT("OverheadSensor_StatusLed"), 189, 935));
		const FVector2D BodyAt[3] = { {-580, 1496}, {711, 1190}, {1990, 1508} }, LampAt[3] = { {-586, 1496}, {711, 1184}, {1996, 1508} };
		for (int32 M = 0; M < 3; ++M)
		{
			MotorBody[M].Take(Want(TEXT("GearMotor_Body"), BodyAt[M].X, BodyAt[M].Y));
			AActor* A = Want(TEXT("GearMotor_Lamp"), LampAt[M].X, LampAt[M].Y);
			MotorLampAt[M].Take(A); MotorLamp[M].Take(A);
		}
		// belts and their eyes
		for (const FBeltPiece& B : BeltPieces)
			(B.bBack ? BeltBack : Belt)[B.Section].Add(Want(B.bBend ? TEXT("BeltChain_Bend90") : TEXT("BeltChain_1200"), B.X, B.Y));
		for (int32 K = 0; K < 16; ++K) BeltEye[K].Take(Want(TEXT("PhotoEye_StatusLed"), BeltEyes[K].X, BeltEyes[K].Y));
		// machine lamps
		const TCHAR* Colour[3] = { TEXT("StackLight_Lamp_Green"), TEXT("StackLight_Lamp_Amber"), TEXT("StackLight_Lamp_Red") };
		for (int32 I = 0; I < (int32)UE_ARRAY_COUNT(Stacks); ++I) for (int32 C = 0; C < 3; ++C) Stack[I][C].Take(Want(Colour[C], Stacks[I].X, Stacks[I].Y));
		for (int32 I = 0; I < (int32)UE_ARRAY_COUNT(Panels); ++I) Panel[I].Take(Want(TEXT("PanelLamp_Lamp"), Panels[I].X, Panels[I].Y));

		Caps.Make(SLRobots::MakeHolder(W, TEXT("SLRobotsMoving")), SLRobots::FindMesh(TEXT("Jug_Cap_mid")), false);
		UE_LOG(LogTemp, Display, TEXT("SLMoving: Found %d Of %d Moving Pieces (Console: SL.Pieces)"), GFound.Found, GFound.Wanted);
	}

	virtual void Draw(FSLState& S, float Dt) override
	{
		const SLMoving::FLine L = SLMoving::ReadLine();
		Clock += Dt;
		const bool bRun = S.bRunning && !S.bPaused;
		const double Go = bRun ? double(Dt) * S.Speed : 0;     // the belts' picture runs at 1 m/s: at the real 5 m/s it would flicker
		Decapper(S, L, bRun ? Dt : 0);
		Machines(S, L, Dt);
		Belts(L, Go);
		Lamps(S, L);
		// caps riding over from the hopper to the capper
		if (L.bLive && S.CapHopper > 0 && S.Mach(ESLStation::Cap).State == ESLMachState::Ok) CapPhase = FMath::Frac(CapPhase + .12 * Go);
		for (int32 K = 0; K < 12; ++K)
			if (S.CapHopper > K * 8)
				Caps.T.Emplace(FQuat::Identity, FMath::Lerp(FVector(1764.5, -561.6, 510), FVector(1500, -350, 510), FMath::Frac(CapPhase + K / 12.0)), FVector(1.6));
		Caps.Flush();
	}

private:
	FLamp LevelLamp[2];

	static void Eye(FLamp& E, bool bBottle) { E.Set(bBottle ? SLMoving::AmberOn : SLMoving::GreenOn); }
	static bool BottleAt(const FSLState& S, float At)
	{
		for (const FSLBottle& B : S.Belt) if (FMath::Abs(B.S - At) < .15f) return true;
		return false;
	}
	static double Toward(double Now, double To, double Rate, double Dt) { return Now + (To - Now) * FMath::Min(1.0, Rate * Dt); }

	void Decapper(const FSLState& S, const SLMoving::FLine& L, double Dt)
	{
		const FVector Side(62 * L.ClawSide, 0, 0), Down(0, 0, -28 * L.ClawDown);
		Carriage.Shift(Side);
		StopPin.Shift(FVector(0, 0, L.bGate ? 0 : 30));
		const FQuat Open(FVector(0, 1, 0), -.45 * (1 - L.ClawGrip));      // fingers lean outward while open
		for (int32 K = 0; K < 3; ++K)
		{
			Claw[K].Shift(Side + Down);
			for (int32 F = 0; F < 3; ++F)
			{
				FPiece& X = Finger[K][F];                                 // moves with the claw in map directions, leans about its own axis
				X.Put(FTransform(X.Rest.GetRotation() * Open, X.Rest.GetLocation() + Side + Down, X.Rest.GetScale3D()));
			}
			const double Y = 485 + 40 * K;
			if (L.bClawCap[K]) Caps.T.Emplace(FQuat::Identity, FVector(-1640, Y, 193) + Side + Down);
			if (bHadCap[K] && !L.bClawCap[K] && L.ClawSide > .5f) Fall[K] = 0;
			bHadCap[K] = L.bClawCap[K];
			if (Fall[K] >= 0)                                             // down the chute, then into the bin
			{
				Fall[K] += Dt;
				const FVector A(-1578, Y, 190), B(-1475, Y, 114), C(-1458, Y, 55);
				if (Fall[K] < .5) Caps.T.Emplace(FQuat::Identity, FMath::Lerp(A, B, Fall[K] / .5));
				else if (Fall[K] < .8) Caps.T.Emplace(FQuat::Identity, FMath::Lerp(B, C, (Fall[K] - .5) / .3));
				else Fall[K] = -1;
			}
			const double Rise = .6 * FMath::Clamp(S.ScrapBin / 100.0, 0.0, 1.0) + .1 * FMath::Clamp((S.ScrapBin - 100.0) / 30, 0.0, 1.0);
			Heap[K].Show(Rise > .001); HeapFill[K].Show(Rise > .001);
			Heap[K].Shift(FVector(0, 0, 100 * Rise));
			HeapFill[K].Put(FTransform(HeapFill[K].Rest.GetRotation(), HeapFill[K].Rest.GetLocation(), FVector(1, 1, FMath::Max(.001, Rise))));
		}
	}

	void Machines(const FSLState& S, const SLMoving::FLine& L, double Dt)
	{
		using SLRobots::Ease;
		Sampling.Shift(FVector(0, 0, -35 * L.SniffHead));
		KickShown = L.SniffKick > 0 ? Ease(L.SniffKick / .6) : FMath::Max(0.0, KickShown - 4 * Dt);
		SniffKicker.Shift(FVector(42 * KickShown, 0, 0));
		const double R = L.RejectKick;
		RejectKicker.Shift(FVector(0, 50 * (R < .343 ? R / .343 : 1 - (R - .343) / .657), 0));

		const SLMoving::FSlots* Two[2] = { &L.Leak, &L.Filler };
		for (int32 I = 0; I < 2; ++I)
		{
			Pusher[I].Shift(FVector(-42 * Two[I]->Pusher, 0, 0));
			Heads[I].Shift(FVector(0, 0, -24 * Two[I]->Heads));
		}
		for (int32 K = 0; K < 12; ++K)
		{
			HeadLampAt[K].Shift(FVector(0, 0, -24 * L.Leak.Heads));
			const bool bWater = L.Filler.Fill > .01f && !L.Filler.bPush && ((L.Filler.Present >> K) & 1);
			Water[K].Show(bWater);
			if (bWater) Water[K].Put(FTransform(Water[K].Rest.GetRotation(), Water[K].Rest.GetLocation(), FVector(1, 1, .44 * L.Filler.Fill)));
		}

		const float Tank[2] = { S.ChemTank, S.RinseTank };
		for (int32 I = 0; I < 2; ++I)
			Level[I].Put(FTransform(Level[I].Rest.GetRotation(), Level[I].Rest.GetLocation(), FVector(1, 1, FMath::Clamp(Tank[I] / 100.0, .02, 1.0))));
		const double Lv = FMath::Clamp(S.CapHopper / 100.0, 0.0, 1.0), Sc = .35 + .65 * Lv;
		CapFill.Show(Lv > 0);
		CapFill.Put(FTransform(CapFill.Rest.GetRotation(), CapFill.Rest.GetLocation() + FVector(0, 0, -49 * (1 - Sc)), CapFill.Rest.GetScale3D() * Sc));
		for (FPiece& F : Fan) F.Shift(FVector::ZeroVector, FQuat(FVector(0, 0, 1), -FMath::Fmod(.9 * Clock, UE_DOUBLE_TWO_PI)));

		// load robot: bottles 5 to 8 are steered to lane 2, and the pin stops the belt while 8 are waiting
		const bool bHold = SLRobotMotion().bPickHold;
		PaddleT = Toward(PaddleT, S.PickZone.Num() >= 4 ? 1 : 0, 10, Dt);
		PinT = Toward(PinT, bHold ? 1 : 0, 12, Dt);
		Paddle.Shift(FVector::ZeroVector, FQuat(FVector(0, 0, 1), .5 * PaddleT));
		PickPin.Shift(FVector(0, 0, -25 * PinT));

		for (int32 M = 0; M < 3; ++M)
		{
			const FVector Shake = S.MotorDown[M] ? FVector(.8 * FMath::Sin(61 * Clock), .8 * FMath::Sin(57 * Clock), .5 * FMath::Sin(47 * Clock)) : FVector::ZeroVector;
			MotorBody[M].Shift(Shake); MotorLampAt[M].Shift(Shake);
		}
	}

	void Belts(const SLMoving::FLine& L, double Go)
	{
		for (int32 K = 0; K < 16; ++K) if (L.bBelt[K]) { Belt[K].Run(Go); BeltBack[K].Run(-Go); }
		const SLMoving::FSlots* Two[2] = { &L.Leak, &L.Filler };
		for (int32 I = 0; I < 2; ++I)
		{
			if (Two[I]->bIn) InChain[I].Run(Go);
			if (Two[I]->bOut) OutChain[I].Run(Go);
			if (L.bDrop[I]) DropLane[I].Run(Go);
			if (L.bPick[I]) PickLane[I].Run(Go);
		}
		if (L.bWashIndex) WashBed.Run(Go);
	}

	void Lamps(const FSLState& S, const SLMoving::FLine& L)
	{
		using namespace SLMoving;
		const bool bBlink = FMath::FloorToInt(Clock * 3) % 2 == 0, bFast = FMath::FloorToInt(Clock * 6) % 2 == 0;
		auto LampOf = [&S](ESLStation St)
		{
			if (St == ESLStation::Num) return S.CapHopper <= 0 ? ESLLamp::Red : S.CapHopper < 25 ? ESLLamp::Amber : ESLLamp::Green;   // the hopper
			const FSLMachine& M = S.M[(int32)St];
			// a stopped machine is red even if nobody set its lamp
			return M.State == ESLMachState::Trip || M.State == ESLMachState::Jam ? ESLLamp::Red : M.Lamp;
		};
		for (int32 I = 0; I < (int32)UE_ARRAY_COUNT(Stacks); ++I)
		{
			const ESLLamp C = LampOf(Stacks[I].Station);
			const bool bAlsoAmber = Stacks[I].Station == ESLStation::Decap && S.ScrapBin >= 100;
			Stack[I][0].Set(C == ESLLamp::Green ? GreenOn : GreenOff);
			Stack[I][1].Set(C == ESLLamp::Amber || (C == ESLLamp::Red && bAlsoAmber) ? AmberOn : AmberOff);
			Stack[I][2].Set(C == ESLLamp::Red && bBlink ? RedOn : RedOff);
		}
		auto Tank = [&](float V) { return V <= 0 ? (bBlink ? RedOn : RedOff) : V < 35 ? AmberOn : GreenOn; };
		for (int32 I = 0; I < (int32)UE_ARRAY_COUNT(Panels); ++I)
		{
			if (I == PanelWash || I == PanelRinse) { Panel[I].Set(Tank(I == PanelWash ? S.ChemTank : S.RinseTank)); continue; }
			const ESLLamp C = LampOf(Panels[I].Station);
			Panel[I].Set(C == ESLLamp::Green ? GreenOn : C == ESLLamp::Amber ? AmberOn : bBlink ? RedOn : RedOff);
		}
		LevelLamp[0].Set(Tank(S.ChemTank)); Rings[0].Set(Tank(S.ChemTank));
		LevelLamp[1].Set(Tank(S.RinseTank)); Rings[1].Set(Tank(S.RinseTank));

		Beacon.Set(L.bPurge && bFast ? AmberOn : AmberOff);
		for (int32 K = 0; K < 12; ++K)
		{
			const bool bHere = (L.Leak.Present >> K) & 1;
			if (bHere && L.Leak.bTested) HeadLamp[K].Set((L.Leak.Bad >> K) & 1 ? LeakRed : PassGreen);
			else if (bHere && L.Leak.bTest && bFast) HeadLamp[K].Set(TestBlue);
			else HeadLamp[K].Set(LampDark, false);
		}
		for (int32 M = 0; M < 3; ++M)
			MotorLamp[M].Set(!S.MotorDown[M] ? FLinearColor(.153f, .82f, .29f) : bBlink ? FLinearColor(1, .165f, .102f) : FLinearColor(.29f, .039f, .02f));

		// photo eyes: green, amber while a bottle stands in front
		for (int32 K = 0; K < 16; ++K) Eye(BeltEye[K], L.bEye[K]);
		const float ClawS[3] = { 20.981f, 20.581f, 20.181f };
		for (int32 K = 0; K < 3; ++K) Eye(DecapEye[K], BottleAt(S, ClawS[K]));
		Eye(SniffEye[0], BottleAt(S, 38.087f)); Eye(SniffEye[1], BottleAt(S, 37.587f));
		Eye(FullEye[0], L.Leak.bPush); Eye(FullEye[1], L.Filler.bPush);
		Eye(RejectLaneEye, S.M[(int32)ESLStation::Reject].State != ESLMachState::Ok); Eye(RejectBeltEye, BottleAt(S, 106.98f));
		for (int32 K = 0; K < 2; ++K)
		{
			Eye(DropEye[K], !S.bDropZoneFree); Eye(PickEye[K], S.PickZone.Num() >= 4 + 4 * K);
			Overhead[K].Set(SLRobotMotion().bArmLow[0] ? RedOn : GreenOn);
		}
	}
};

SL_REGISTER(20, FSLMovingSystem)
