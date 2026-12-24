// Lane 3: the shift. Numbers: HOW-THE-GAME-WORKS sections 3, 8, 9, 13, 14, 20, 24 and shift-lead/js/game.js.
#include "SLShift.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "UObject/StrongObjectPtr.h"

namespace SLShiftRules
{
	constexpr float Len = 270, Overtime = 180, FaultLimit = 45, BinLimit = 30, WriteUpGap = 30, PurgeTime = 3, NewPalletAfter = 45;
	constexpr int32 FireAt = 3, SniffBinHolds = 8, ToteHolds = 18, BoxesOnPallet = 4, NumSt = (int32)ESLStation::Num, NumUp = (int32)ESLUpgrade::Num;
	const TCHAR* SaveName = TEXT("ShiftLead");

	struct FUp { const TCHAR* Name; const TCHAR* Text; int32 Max, Base; };
	const FUp Ups[NumUp] = {
		{ TEXT("Preventive Maintenance"), TEXT("Machines Break Down Less Often"), 4, 120 },
		{ TEXT("Faster Conveyor"), TEXT("+8% Belt Speed"), 4, 120 },
		{ TEXT("Bigger Chemical Tank"), TEXT("Chemical Lasts Longer"), 3, 120 },
		{ TEXT("Cap Auto-Feeder"), TEXT("Caps Last Longer"), 3, 120 },
		{ TEXT("Good Work Boots"), TEXT("Walk 10% Faster"), 3, 120 },
		{ TEXT("Real Coffee"), TEXT("Morale Drains Slower"), 3, 120 },
		{ TEXT("Bigger Cap Hopper"), TEXT("One Fill Lasts The Whole Shift"), 1, 350 },
		{ TEXT("Hire A Helper"), TEXT("Comes With The Crew In A Later Version"), 1, 1500 } };

	const TCHAR* Names[NumSt] = { TEXT("Unload Robot"), TEXT("Decapper"), TEXT("Sniffer"), TEXT("Leak Tester"), TEXT("Visual Window"),
		TEXT("Washer"), TEXT("Washer"), TEXT("Washer"), TEXT("Washer"), TEXT("Filler"), TEXT("Capper"), TEXT("Reject Lane"), TEXT("Load Robot") };

	// base chance per second of a random fault, 0 = this machine never breaks by itself
	const float Chance[NumSt] = { .003f, .006f, .006f * .5f, .006f, .006f * .7f, 0, 0, 0, 0, .006f, 0, 0, .003f };
	const TCHAR* Say[NumSt] = {
		TEXT("Unload Robot Missed A Grab. Line Stopped: Go Fix The Head."), TEXT("Decapper Claw Missed Some Caps. Line Stopped: Go Pull Them."),
		TEXT("Sniffer Drifted Out Of Calibration. Bad Bottles Are Slipping By."), TEXT("Leak Tester Jammed Feeding The 12 Slots. Line Stopped: Go Clear It."),
		TEXT("Visual Window Tripped. Line Stopped: Go Check The Bottles."), nullptr, nullptr, nullptr, nullptr,
		TEXT("Filler Jammed In The 12 Slots. Line Stopped: Go Clear It."), nullptr, nullptr, TEXT("Load Robot Missed A Grab. Line Stopped: Go Fix The Head.") };

	inline int32 N(int32 Shift) { return FMath::Clamp(Shift - 1, 0, 8); }
	inline float Ramp(int32 Shift) { return 1 + .25f * N(Shift); }

	FSLCareer Clean(FSLCareer C)               // a damaged save put right
	{
		C.Shift = FMath::Clamp(C.Shift, 1, 9999); C.Cash = FMath::Clamp(C.Cash, 0, 1000000000);
		C.Up.SetNumZeroed(NumUp);
		for (int32 i = 0; i < NumUp; i++) C.Up[i] = FMath::Clamp(C.Up[i], 0, Ups[i].Max);
		return C;
	}
}
using namespace SLShiftRules;

// How the watcher's eye turns. The eyeball leads; the head (the ring and both lids) only swings round when the eyeball gets near the edge of the opening.
// The angles come from the real pieces (handoff/10-fixes/3-eye/measure_limits.py): an open lid starts to cover the iris 39.5 degrees off the head's front,
// and the ring runs into the fixed mount when the head is tipped down less than 28 degrees.
struct FSLWatcherAim
{
	static constexpr double Rad = UE_DOUBLE_PI / 180, Edge = 38 * Rad, Ease = 28 * Rad, Tip = 30 * Rad;      // the eyeball never goes past Edge; the head follows from Ease on; least tip down
	static constexpr double Fast = 200 * Rad, Slow = 60 * Rad, Gain = 10, Pick = 12, Level = 4, LevelMost = 115 * Rad;   // turning speeds a second (live / going back to rest), how hard it follows, how quickly it gets going, levelling the hinge
	const FQuat Hung = FQuat(-.064002, -.220688, .934762, .270964).GetNormalized();   // how the eye hangs in the map: front (+Y) into the loop, tipped down
	const FVector Rest = Tipped(Hung.GetAxisY());
	FQuat Head = FQuat::FindBetweenNormals(Hung.GetAxisY(), Rest) * Hung; FVector Gaze = Rest; double Speed = 0; bool bOver = false;

	static double Between(const FVector& A, const FVector& B) { return FMath::Atan2(FVector::CrossProduct(A, B).Size(), FVector::DotProduct(A, B)); }
	static FVector Toward(const FVector& A, const FVector& B, double By)      // A turned toward B by this angle, the short way, never past it
	{
		const FVector Ax = FVector::CrossProduct(A, B); const double S = Ax.Size(), Whole = FMath::Atan2(S, FVector::DotProduct(A, B));
		if (By >= Whole || S < 1e-9) return By > 0 ? B : A;
		return By > 0 ? FQuat(Ax / S, By).RotateVector(A).GetSafeNormal() : A;
	}
	static FVector Tipped(const FVector& A)    // the nearest way the head may point: at least Tip below level
	{
		if (A.Z <= -FMath::Sin(Tip)) return A;
		const FVector Flat = A.GetSafeNormal2D(); return Flat.IsZero() ? -FVector::UpVector : Flat * FMath::Cos(Tip) - FVector::UpVector * FMath::Sin(Tip);
	}
	void Step(const FVector& To, bool bLive, double Dt)
	{
		const FVector Goal = Tipped(To), Was = Head.GetAxisY();
		const double Want = FMath::Min(bLive ? Fast : Slow, Gain * FMath::Max(0., bLive ? Between(Was, To) - Ease : Between(Was, Goal)));
		Speed = FMath::Min(Want, Speed + Pick * Dt);
		const FVector Now = Toward(Was, Goal, Speed * Dt);
		Head = (FQuat::FindBetweenNormals(Was, Now) * Head).GetNormalized();

		// Turned the shortest way, so nothing spins round when the lead walks underneath; the hinge is then eased back to level. Both lids are alike, so upside down is level too.
		const FVector F = Head.GetAxisY(), X = Head.GetAxisX(), L = FVector::CrossProduct(F, FVector::UpVector) * (bOver ? -1 : 1); const double Flat = L.Size();
		if (Flat > 1e-4)
		{
			double Off = FMath::Atan2(FVector::DotProduct(F, FVector::CrossProduct(X, L)), FVector::DotProduct(X, L));
			if (FMath::Abs(Off) > 100 * Rad) { bOver = !bOver; Off -= UE_DOUBLE_PI * FMath::Sign(Off); }
			const double Most = LevelMost * Flat * Dt;
			Head = (FQuat(F, FMath::Clamp(Off * (1 - FMath::Exp(-Level * Flat * Dt)), -Most, Most)) * Head).GetNormalized();
		}

		const FVector Look = bLive ? To : Goal; Gaze = Toward(Gaze, Look, Between(Gaze, Look) * (1 - FMath::Exp(-6 * Dt)));
		if (Between(F, Gaze) > Edge) Gaze = Toward(F, Gaze, Edge);
	}
	void Tick(const FVector& To, bool bLive, double Dt)       // small even steps: the same at any frame rate, and a long hitch can't throw it
	{
		Dt = FMath::Min(Dt, .25); const int32 Bits = FMath::CeilToInt32(Dt * 60 - 1e-3); for (int32 i = 0; i < Bits; i++) Step(To, bLive, Dt / Bits);
	}
	FQuat Ball() const { return FQuat::FindBetweenNormals(Head.GetAxisY(), Gaze) * Head; }
	FQuat Lid(float Open) const { return Head * FQuat(FVector::XAxisVector, Open); }
};

class FSLShiftPart : public ISLSystem
{
public:
	static TMap<const UWorld*, FSLShiftPart*>& All() { static TMap<const UWorld*, FSLShiftPart*> M; return M; }
	static FSLShiftPart* Get(const UObject* C)
	{
		UWorld* W = GEngine && C ? GEngine->GetWorldFromContextObject(C, EGetWorldErrorMode::ReturnNull) : nullptr;
		FSLShiftPart** P = W ? All().Find(W) : nullptr;
		return P ? *P : nullptr;
	}

	UWorld* World = nullptr; USLSim* Sim = nullptr;
	TStrongObjectPtr<USLSave> Save; FSLCareer Cur;
	FSLOpenCloseUp Open; FSLShiftEnded Ended; FSLResults Res; FDelegateHandle LogHandle;
	TArray<FString> LogLines, Reasons; FSLWriteUpCard Card; float CardLeft = 0;
	FString PromptText; ESLStation Picked = ESLStation::Num;
	bool bScreens = false, bAuto = false, bTellEnd = false, bCloseUp = false; int32 CloseUpMotor = -1; float IdleFor = 0; bool bEverRan = false;

	// this shift
	bool bFirst = true; float PepLeft = 0, HopWait = 0, WuWait = 0, PalletWait = 0;
	int32 PrevRacked = 0, PrevDefects = 0, RushStart = 0, RushBonus = 0, SpilledTotal = 0, PrevSpilled = 0, WindowTrips = 0, Breakdowns = 0, FixedN = 0, MotorsFixed = 0;
	TArray<bool> Recent;                       // the last 15 racked, true = bad
	ESLMachState Prev[NumSt] = {}; bool bDownWu[NumSt] = {}; bool bPrevMotor[3] = {}, bMotorWu[3] = {}; float MotorClock[3] = {};
	float OverFor[3] = {}; bool bOverWu[3] = {}; bool bSpillWu = false;
	float EyeT = 0, EyeO = 0, Blink = 9; bool bEye = false;
	float PrevPurge = 0, PurgeStuck = 0; bool bMyPurge = false; int32 PrevFixes = 0; float FixStuck = 0;

	// things in the map this part moves
	TWeakObjectPtr<AStaticMeshActor> Ball, Ring, LidUp, LidLow; FSLWatcherAim Aim; TArray<TWeakObjectPtr<AStaticMeshActor>> Boxes; TWeakObjectPtr<UPointLightComponent> EyeLight; float LidA = 0;

	void Log(const FString& T) { if (Sim) Sim->OnLog.Broadcast(T); }
	void Sound(ESLSound K) { if (Sim) Sim->OnSound.Broadcast(K); }
	static float CalmFor(const FSLState& S) { return FMath::Max(8.f, 26.f - 2 * (S.Shift - 1)) * (S.T >= Overtime ? .7f : 1.f); }
	static bool AllFine(const FSLState& S)
	{
		for (const FSLMachine& M : S.M) if (M.State != ESLMachState::Ok) return false;
		return !S.MotorDown[0] && !S.MotorDown[1] && !S.MotorDown[2];
	}

	// ---------- save ----------
	void WriteSave()
	{
		if (!Save.IsValid() || bAuto) return;
		if (!Save->Settings.bCreator) Save->Career = Cur;
		UGameplayStatics::SaveGameToSlot(Save.Get(), SaveName, 0);
	}
	void Mirror(FSLState& S)                   // the career, as everybody else reads it
	{
		S.Shift = Cur.Shift; S.Cash = Cur.Cash; S.Quota = SLShift::QuotaFor(Cur.Shift); S.bCreator = Save.IsValid() && Save->Settings.bCreator;
		for (int32 i = 0; i < NumUp; i++) S.Up[i] = Cur.Up[i];
	}

	// ---------- the system ----------
	virtual void Begin(UWorld& W) override
	{
		World = &W; Sim = W.GetSubsystem<USLSim>(); All().Add(World, this);
		USLSave* Old = UGameplayStatics::DoesSaveGameExist(SaveName, 0) ? Cast<USLSave>(UGameplayStatics::LoadGameFromSlot(SaveName, 0)) : nullptr;
		if (!Old) Old = Cast<USLSave>(UGameplayStatics::CreateSaveGameObject(USLSave::StaticClass()));
		Save.Reset(Old);
		if (Old)
		{
			Old->Slots.SetNum(3); Old->Career = Clean(Old->Career); Cur = Old->Career;
			Old->Settings.Sensitivity = FMath::Clamp(Old->Settings.Sensitivity, .05f, 2.f); Old->Settings.Fov = FMath::Clamp(Old->Settings.Fov, 50.f, 120.f);
		}
		Cur = Clean(Cur);
		if (Sim)
		{
			LogHandle = Sim->OnLog.AddLambda([this](const FString& T) { LogLines.Add(T); if (LogLines.Num() > 40) LogLines.RemoveAt(0, LogLines.Num() - 40); });
			Mirror(Sim->S);
		}
		FindParts(W);
	}
	virtual void End() override
	{
		if (Sim) Sim->OnLog.Remove(LogHandle);
		All().Remove(World); Open.Unbind(); Ended.Clear(); Save.Reset(); World = nullptr; Sim = nullptr;
	}

	virtual void ResetShift(FSLState& S) override
	{
		Mirror(S);
		S.T = 0; S.Len = Len; S.bPaused = false; S.bOvertime = false; S.Morale = 80; S.Luck = 1; S.Calm = 20;
		S.WriteUps = 0; S.bFired = false; S.bEyeOpen = false; S.BatchLeft = S.CapMissLeft = 0; S.RushLeft = 0; S.RushNeed = 0;
		S.CapBoxes = BoxesOnPallet; S.bCarryingCaps = false; S.bDirtyNext = false; S.Fixes.Empty();
		for (FSLMachine& M : S.M) M = FSLMachine();     // this part resets first, so the owners can still fill theirs in
		bFirst = true; PepLeft = HopWait = WuWait = PalletWait = 0; RushStart = RushBonus = SpilledTotal = WindowTrips = Breakdowns = FixedN = MotorsFixed = 0;
		Recent.Reset(); Reasons.Reset(); Card = FSLWriteUpCard(); CardLeft = 0; bSpillWu = false; bCloseUp = false; CloseUpMotor = -1;
		for (int32 i = 0; i < NumSt; i++) { Prev[i] = ESLMachState::Ok; bDownWu[i] = false; }
		for (int32 i = 0; i < 3; i++) { bMotorWu[i] = false; MotorClock[i] = 0; OverFor[i] = 0; bOverWu[i] = false; }
		bEye = false; EyeO = 0; EyeT = EyeGap(); Blink = 9;
		PrevPurge = PurgeStuck = FixStuck = 0; bMyPurge = false; PrevFixes = 0; bEverRan = true; bTellEnd = false;
		Log(FString::Printf(TEXT("Shift %d Started. Quota Is %d Good Bottles Racked."), S.Shift, S.Quota));
	}

	virtual void Step(FSLState& S, float Dt) override
	{
		if (bFirst)                            // the other parts have reset their counters by now
		{
			bFirst = false; PrevRacked = S.Racked; PrevDefects = S.Defects; PrevSpilled = S.Spilled;
			for (int32 i = 0; i < 3; i++) bPrevMotor[i] = S.MotorDown[i];
		}
		S.T += Dt; PepLeft = FMath::Max(0.f, PepLeft - Dt);
		if (!S.bOvertime && S.T >= Overtime) { S.bOvertime = true; Log(TEXT("Overtime. The Crew Is Tired And Machines Act Up More Often.")); }

		Notice(S); Watch(S, Dt); Purge(S, Dt); LeftOverFixes(S, Dt);
		if (bAuto) AutoFix(S);

		// random faults: only with everything running, and never right after the last one
		if (AllFine(S))
		{
			S.Calm = FMath::Max(0.f, S.Calm - Dt);
			if (S.Calm <= 0)
			{
				const float K = S.Speed * S.Speed * (S.Morale < 40 ? 1.7f : 1.f) * (1 - .15f * S.Up[(int32)ESLUpgrade::Maintenance]) * Ramp(S.Shift) * (S.bOvertime ? 1.4f : 1.f) * S.Luck;
				for (int32 i = 0; i < NumSt; i++)
					if (Chance[i] > 0 && FMath::FRand() < Chance[i] * K * Dt) { Fault(S, (ESLStation)i, false); S.Calm = CalmFor(S); break; }
			}
		}

		const float Coffee = 1 - .2f * S.Up[(int32)ESLUpgrade::Coffee];
		S.Morale = FMath::Clamp(S.Morale + (S.Speed > 1.01f ? -(S.Speed - 1) * 1.4f * Coffee : .12f) * Dt, 0.f, 100.f);

		if (S.RushLeft > 0)
		{
			S.RushLeft = FMath::Max(0.f, S.RushLeft - Dt);
			if (S.Racked - RushStart >= S.RushNeed)
			{
				const int32 B = 20 + 5 * S.Shift; RushBonus += B; S.RushLeft = 0; S.RushNeed = 0;
				Log(FString::Printf(TEXT("Rush Order Done! +$%d Bonus."), B)); Sound(ESLSound::Good);
			}
			else if (S.RushLeft <= 0) { S.Morale = FMath::Max(0.f, S.Morale - 10); S.RushNeed = 0; Log(TEXT("Missed The Rush Order. Morale -10.")); Sound(ESLSound::Bad); }
		}
		if (!bAuto && FMath::FRand() < .007f * (1.1f + .25f * N(S.Shift)) * Dt)
		{
			const TCHAR* Kinds[] = { TEXT("rush"), TEXT("batch"), TEXT("inspect") };
			DoChaos(S, Kinds[FMath::RandRange(0, 2)]);
		}
		if (S.CapBoxes <= 0 && !S.bCarryingCaps)
		{
			PalletWait += Dt;
			if (PalletWait >= NewPalletAfter) { PalletWait = 0; S.CapBoxes = BoxesOnPallet; Log(TEXT("A New Pallet Of Cap Boxes Is In.")); }
		}
		if (S.bFired || S.T >= S.Len) EndShift(S);
	}

	// ---------- counting what the other parts did ----------
	void Notice(FSLState& S)
	{
		for (int32 i = 0; i < NumSt; i++)
		{
			FSLMachine& M = S.M[i]; const bool bWas = Prev[i] != ESLMachState::Ok, bIs = M.State != ESLMachState::Ok; const ESLStation St = (ESLStation)i;
			if (!bWas && bIs)
			{
				if (St == ESLStation::Visual) { WindowTrips++; S.Calm = FMath::Max(S.Calm, CalmFor(S)); }
				else if (M.State != ESLMachState::Drift && St != ESLStation::Reject && St != ESLStation::Chem) Breakdowns++;
				Sound(St == ESLStation::Chem ? ESLSound::TankEmpty : ESLSound::MachineDown);
			}
			if (bWas && !bIs) { FixedN++; M.JamHits = 0; M.bHard = false; Sound(ESLSound::Good); }
			Prev[i] = M.State;
		}
		for (int32 i = 0; i < 3; i++)
		{
			if (S.MotorDown[i] && !bPrevMotor[i]) { Breakdowns++; MotorClock[i] = 0; bMotorWu[i] = false; S.Calm = FMath::Max(S.Calm, CalmFor(S)); }
			if (!S.MotorDown[i] && bPrevMotor[i]) { FixedN++; MotorsFixed++; }
			bPrevMotor[i] = S.MotorDown[i];
		}
		for (; PrevRacked < S.Racked; PrevRacked++) Recent.Add(false);
		for (; PrevDefects < S.Defects; PrevDefects++) Recent.Add(true);
		PrevRacked = S.Racked; PrevDefects = S.Defects;
		if (Recent.Num() > 15) Recent.RemoveAt(0, Recent.Num() - 15);
		SpilledTotal += FMath::Max(0, S.Spilled - PrevSpilled); PrevSpilled = S.Spilled;
	}

	void Fault(FSLState& S, ESLStation St, bool bHard)
	{
		FSLMachine& M = S.Mach(St); if (M.State != ESLMachState::Ok) return;
		if (St == ESLStation::Visual)          // mostly a dirty bottle on its way, sometimes a false alarm right now
		{
			if (FMath::FRand() >= .3f) { S.bDirtyNext = true; return; }
			if (!S.Belt.ContainsByPredicate([](const FSLBottle& B) { return FMath::Abs(B.S - 65.501f) < 1.8f; })) return;
		}
		M.State = St == ESLStation::Sniff ? ESLMachState::Drift : ESLMachState::Trip;
		M.bHard = bHard; M.bLeakMode = false; M.JamHits = 0; M.DownFor = 0;
		if (Say[(int32)St]) Log(Say[(int32)St]);
	}

	// ---------- the watcher ----------
	static float EyeGap() { return 100 * FMath::Square(FMath::FRand()); }
	bool EyeSees() const { return bEye && EyeO > .6f && !(Blink < 0); }
	bool AddWriteUp(FSLState& S, const FString& Why, bool bQuiet = false)
	{
		if (S.bFired || S.bCreator || bAuto || WuWait > 0) return false;
		WuWait = WriteUpGap; Reasons.Add(Why); S.WriteUps = Reasons.Num();
		const TCHAR* Lines[] = { TEXT("Hey, You're Slipping. Time To Pick It Up."), TEXT("This Is Your Last Warning. Don't Make Me Tell You Again."), TEXT("You're Fired!") };
		if (!bQuiet) { Card.bShow = true; Card.Number = S.WriteUps; Card.Reason = Why; Card.Line = Lines[FMath::Clamp(S.WriteUps - 1, 0, 2)]; CardLeft = 5.5f; }
		Log(FString::Printf(TEXT("Write-Up %d/%d: %s"), S.WriteUps, FireAt, *Why)); Sound(ESLSound::WriteUp);
		if (S.WriteUps >= FireAt) S.bFired = true;
		return true;
	}
	void Watch(FSLState& S, float Dt)
	{
		WuWait = FMath::Max(0.f, WuWait - Dt); HopWait = FMath::Max(0.f, HopWait - Dt);
		if (CardLeft > 0 && (CardLeft -= Dt) <= 0) Card = FSLWriteUpCard();
		EyeT -= Dt;
		if (!bEye)
		{
			EyeO = FMath::Max(0.f, EyeO - Dt * 2.5f);
			if (EyeT <= 0 && EyeO <= 0) { bEye = true; EyeT = FMath::FRandRange(30.f, 60.f); Blink = FMath::FRandRange(1.5f, 4.5f); Log(TEXT("The Watcher Over The Rack Line Opened Its Eye.")); }
		}
		else
		{
			EyeO = FMath::Min(1.f, EyeO + Dt * 2.5f); Blink -= Dt; if (Blink < -.18f) Blink = FMath::FRandRange(2.f, 6.f);
			if (EyeT <= 0) { bEye = false; EyeT = EyeGap(); Log(TEXT("The Watcher Over The Rack Line Closed Its Eye.")); }
		}
		S.bEyeOpen = bEye;

		for (int32 i = 0; i < NumSt; i++)
		{
			FSLMachine& M = S.M[i];
			if (M.State == ESLMachState::Ok) { M.DownFor = 0; bDownWu[i] = false; continue; }
			if (!M.bCloseUp && M.Purge <= 0) M.DownFor += Dt;
			if (!bDownWu[i] && M.DownFor > FaultLimit && EyeSees())
			{
				bDownWu[i] = true;
				AddWriteUp(S, FString::Printf(TEXT("%s Sat %s For %d Seconds With Nobody On It."), Names[i], M.State == ESLMachState::Drift ? TEXT("Out Of Calibration") : TEXT("Down"), FMath::RoundToInt(M.DownFor)));
			}
		}
		for (int32 i = 0; i < 3; i++)
		{
			if (!S.MotorDown[i]) { MotorClock[i] = 0; bMotorWu[i] = false; continue; }
			if (!(bCloseUp && CloseUpMotor == i)) MotorClock[i] += Dt;
			if (!bMotorWu[i] && MotorClock[i] > FaultLimit && EyeSees()) { bMotorWu[i] = true; AddWriteUp(S, FString::Printf(TEXT("A Rack Conveyor Motor Sat Down For %d Seconds With Nobody On It."), FMath::RoundToInt(MotorClock[i]))); }
		}
		const ESLStation Bins[3] = { ESLStation::Decap, ESLStation::Sniff, ESLStation::Reject };
		const TCHAR* BinNames[3] = { TEXT("Decapper Scrap-Cap Bins"), TEXT("Sniffer Reject Bin"), TEXT("Reject Tote") };
		for (int32 i = 0; i < 3; i++)
		{
			const int32 Pct = SLShift::BinPct(S, Bins[i]);
			if (Pct <= 100) { OverFor[i] = 0; bOverWu[i] = false; continue; }
			OverFor[i] += Dt; if (bOverWu[i]) continue;
			if (EyeSees()) { bOverWu[i] = true; AddWriteUp(S, FString::Printf(TEXT("%s Overflowing Onto The Floor (%d%%)."), BinNames[i], Pct)); }
			else if (OverFor[i] > BinLimit) { bOverWu[i] = true; AddWriteUp(S, FString::Printf(TEXT("%s Left Overflowing For Over 30 Seconds."), BinNames[i])); }
		}
		if (S.Spilled <= 0) bSpillWu = false;
		else if (!bSpillWu && EyeSees() && AddWriteUp(S, TEXT("Reject Bottles Lying On The Floor By The Reject Lane."))) bSpillWu = true;
	}

	// ---------- stand-ins, only for when the lane that should do it is not there yet ----------
	void Purge(FSLState& S, float Dt)
	{
		FSLMachine& M = S.Mach(ESLStation::Sniff);
		if (bMyPurge) M.Purge = FMath::Max(0.f, M.Purge - Dt);
		else if (M.Purge > 0) { PurgeStuck = M.Purge >= PrevPurge - 1e-5f ? PurgeStuck + Dt : 0; if (PurgeStuck > .5f) bMyPurge = true; }
		if (PrevPurge > 0 && M.Purge <= 0)
		{
			if (M.State == ESLMachState::Drift) M.State = ESLMachState::Ok;
			bMyPurge = false; PurgeStuck = 0; Log(TEXT("Sniffer Purged And Back In Calibration."));
		}
		PrevPurge = M.Purge;
	}
	void LeftOverFixes(FSLState& S, float Dt)  // a fix nobody took for a whole second
	{
		const int32 Num = S.Fixes.Num();
		FixStuck = Num > 0 && Num >= PrevFixes ? FixStuck + Dt : 0; PrevFixes = Num;
		if (FixStuck < 1) return;
		const FSLFix F = S.Fixes[0]; S.Fixes.RemoveAt(0); FixStuck = 0; PrevFixes = S.Fixes.Num();
		if (F.Motor >= 0 && F.Motor < 3) { S.MotorDown[F.Motor] = false; S.MotorDownFor[F.Motor] = 0; return; }
		if (F.Station >= ESLStation::Num) return;
		if (F.bDoseChem) S.ChemTank = 100;
		if (F.bDoseRinse) S.RinseTank = 100;
		FSLMachine& M = S.Mach(F.Station); M.State = ESLMachState::Ok; M.bLeakMode = false; M.Held.Empty(); M.BadSlots.Empty();
	}
	static FSLFix PerfectFix(FSLState& S, ESLStation St, int32 Motor)
	{
		FSLFix F; F.Station = St; F.Motor = Motor;
		if (Motor >= 0) { F.Station = ESLStation::Num; return F; }
		FSLMachine& M = S.Mach(St);
		if (St == ESLStation::Visual) { for (const FSLBottle& B : M.Held) if (B.bDirty || B.bSmelly || B.bLeaking || B.Defect != ESLDefect::None) F.PulledIds.Add(B.Id); }
		else if (St == ESLStation::Leak) { if (M.bLeakMode) for (int32 k : M.BadSlots) if (M.Held.IsValidIndex(k)) F.PulledIds.Add(M.Held[k].Id); }
		else if (St == ESLStation::Reject) { for (const FSLBottle& B : M.Held) F.CappedIds.Add(B.Id); }
		else if (St == ESLStation::Decap) F.CapsPulled = 3;
		else if (St == ESLStation::Chem) F.bDoseChem = F.bDoseRinse = true;
		return F;
	}
	void PushFix(FSLState& S, ESLStation St, int32 Motor)
	{
		const FSLFix F = PerfectFix(S, St, Motor);
		if (!S.Fixes.ContainsByPredicate([&F](const FSLFix& X) { return X.Station == F.Station && X.Motor == F.Motor; })) S.Fixes.Add(F);
	}
	void AutoFix(FSLState& S)
	{
		for (int32 i = 0; i < NumSt; i++)
		{
			FSLMachine& M = S.M[i];
			if ((ESLStation)i == ESLStation::Sniff) { if (M.State != ESLMachState::Ok) { M.State = ESLMachState::Ok; M.Purge = 0; PrevPurge = 0; } }
			else if (M.State != ESLMachState::Ok || ((ESLStation)i == ESLStation::Reject && M.Held.Num() > 0)) PushFix(S, (ESLStation)i, -1);
		}
		for (int32 i = 0; i < 3; i++) if (S.MotorDown[i]) PushFix(S, ESLStation::Num, i);
		S.CapHopper = S.ChemTank = S.RinseTank = 100; S.ScrapBin = 0; S.SnifferBin = S.Tote = S.Spilled = 0; S.CapBoxes = BoxesOnPallet;
	}

	// ---------- chaos ----------
	bool DoChaos(FSLState& S, const FString& Kind)
	{
		if (!S.bRunning) return false;
		if (Kind == TEXT("break"))
		{
			TArray<int32> C;
			for (int32 i = 0; i < NumSt; i++) if ((Chance[i] > 0 || i == (int32)ESLStation::Cap) && i != (int32)ESLStation::Visual && S.M[i].State == ESLMachState::Ok) C.Add(i);
			if (!C.Num()) return false;
			const int32 i = C[FMath::RandRange(0, C.Num() - 1)]; S.Calm = FMath::Max(S.Calm, CalmFor(S));
			if (i == (int32)ESLStation::Cap)
			{
				const int32 K = 4 + S.Shift; S.CapMissLeft += K;
				Log(FString::Printf(TEXT("Chat Jammed The Cap Chute. The Next %d Bottles Come Out With No Cap: Watch The Reject Lane."), K));
			}
			else
			{
				Fault(S, (ESLStation)i, true);
				if (i == (int32)ESLStation::Sniff) S.M[i].State = ESLMachState::Jam;
				Log(FString(TEXT("Chat Jammed The ")) + Names[i] + (i == (int32)ESLStation::Sniff ? TEXT(". 12 Presses To Fix.") : TEXT(". Go Clear It.")));
			}
			return true;
		}
		if (Kind == TEXT("rush"))
		{
			if (S.RushLeft > 0) return false;
			S.RushNeed = 8 + 2 * S.Shift; S.RushLeft = 30; RushStart = S.Racked;
			Log(FString::Printf(TEXT("Rush Order! %d Extra Good Bottles In 30 Seconds."), S.RushNeed)); return true;
		}
		if (Kind == TEXT("batch")) { S.BatchLeft = 15; Log(TEXT("Nasty Return Batch Coming. Watch The Sniffer And The Window.")); return true; }
		if (Kind == TEXT("inspect"))
		{
			int32 Bad = 0; for (bool b : Recent) Bad += b;
			if (Bad)
			{
				const int32 Was = S.Racked; S.Racked = FMath::Max(0, Was - Bad * 3); RushStart -= Was - S.Racked; PrevRacked = S.Racked; S.Morale = FMath::Max(0.f, S.Morale - 10);
				Log(FString::Printf(TEXT("The Inspector Found %d Bad Bottles In The Last Racks. -%d Racked, Morale -10."), Bad, Bad * 3)); Sound(ESLSound::Bad);
			}
			else { S.Morale = FMath::Min(100.f, S.Morale + 5); Log(TEXT("The Inspector Checked The Last Racks. Clean. Morale +5.")); Sound(ESLSound::Good); }
			return true;
		}
		if (Kind == TEXT("pizza")) { S.Morale = FMath::Min(100.f, S.Morale + 20); Log(TEXT("Free Pizza In The Break Room. Morale +20.")); Sound(ESLSound::Good); return true; }
		if (Kind == TEXT("motor"))
		{
			if (S.MotorDown[0] || S.MotorDown[1] || S.MotorDown[2]) return false;
			const int32 i = FMath::RandRange(0, 2); S.MotorDown[i] = true; S.MotorDownFor[i] = 0;
			Log(TEXT("Chat Fried A Rack Conveyor Motor. That Section Stopped: Go Fix It.")); Sound(ESLSound::MotorDown); return true;
		}
		return false;
	}

	// ---------- the end of the shift ----------
	void EndShift(FSLState& S)
	{
		Notice(S);
		if (!S.bFired && S.Racked < S.Quota) AddWriteUp(S, FString::Printf(TEXT("Ended The Shift Under Quota (%d / %d)."), S.Racked, S.Quota), true);
		S.bRunning = false; Card = FSLWriteUpCard(); CardLeft = 0; bCloseUp = false; CloseUpMotor = -1; bEye = false; S.bEyeOpen = false;
		for (FSLMachine& M : S.M) M.bCloseUp = false;

		FSLResults R; R.bValid = true; R.bFired = S.bFired; R.Shift = S.Shift; R.Racked = S.Racked; R.Quota = S.Quota; R.Defects = S.Defects;
		for (int32 i = 0; i < 6; i++) R.DefectBy[i] = S.DefectBy[i];
		R.Rejected = S.Rejected; R.WrongPulls = S.WrongPulls; R.WindowTrips = WindowTrips; R.Breakdowns = Breakdowns; R.Spilled = SpilledTotal;
		R.Fixed = FixedN; R.MotorsFixed = MotorsFixed; R.RacksShipped = S.RacksShipped; R.RushBonus = RushBonus; R.WriteUps = Reasons;
		Money(R);
		if (!R.bFired) { Cur.Cash += R.Pay; if (R.bPassed) Cur.Shift++; }
		R.NextShift = Cur.Shift; R.Bank = Cur.Cash;
		if (R.bFired) { R.Title = TEXT("You're Fired"); R.Text = FString::Printf(TEXT("No Paycheck For This One. You Keep Your Cash And Upgrades, And You Can Try Shift %d Again."), R.NextShift); }
		else if (R.bPassed) { R.Title = TEXT("Shift Complete"); R.Text = TEXT("Next Shift The Quota Goes Up. Spend Some Cash First."); }
		else { R.Title = TEXT("Missed Quota"); R.Text = TEXT("Same Shift Again. Upgrades Might Help."); }
		auto Line = [&R](const TCHAR* L, const FString& V) { R.Lines.Emplace(FString(L), V); };
		auto Num = [](int32 V) { return FString::FromInt(V); };
		Line(TEXT("Good Bottles Racked"), FString::Printf(TEXT("%d / %d"), R.Racked, R.Quota));
		Line(TEXT("Defects Shipped"), Num(R.Defects) + (R.Defects > 5 && !R.bFired ? TEXT(" (Grade -1)") : TEXT("")));
		const TCHAR* Why[6] = { TEXT(""), TEXT("Defects: Smelly"), TEXT("Defects: Leaking"), TEXT("Defects: Chemical"), TEXT("Defects: Dirty"), TEXT("Defects: No Cap") };
		for (int32 i = 1; i < 6; i++) if (R.DefectBy[i]) Line(Why[i], Num(R.DefectBy[i]));
		Line(TEXT("Rejected"), Num(R.Rejected)); Line(TEXT("Visual Window Trips"), Num(R.WindowTrips)); Line(TEXT("Breakdowns"), Num(R.Breakdowns));
		Line(TEXT("Bottles Spilled On The Floor"), Num(R.Spilled)); Line(TEXT("Racks Shipped"), Num(R.RacksShipped));
		Line(TEXT("Good Bottles Pulled By Mistake"), Num(R.WrongPulls) + (R.WrongPulls ? FString::Printf(TEXT(" (-$%d)"), R.WrongPulls * 2) : FString()));
		Line(TEXT("Machines Fixed"), Num(R.Fixed)); Line(TEXT("Motors Fixed"), Num(R.MotorsFixed)); Line(TEXT("Write-Ups"), FString::Printf(TEXT("%d / %d"), R.WriteUps.Num(), FireAt));
		Line(TEXT("Rush Bonus"), FString::Printf(TEXT("$%d"), R.RushBonus)); Line(R.bPassed || R.bFired ? TEXT("Paycheck") : TEXT("Paycheck (Half Pay)"), FString::Printf(TEXT("$%d"), R.Pay));
		Line(TEXT("Bank"), FString::Printf(TEXT("$%d"), R.Bank));
		Res = R; bTellEnd = true; IdleFor = 0; S.Cash = Cur.Cash;
		WriteSave(); Log(FString::Printf(TEXT("%s. Grade %c."), *R.Title, R.Grade));
	}
	static void Money(FSLResults& R)           // grade and pay (section 20.1)
	{
		const float Q = R.Quota > 0 ? float(R.Racked) / R.Quota : 0;
		R.bPassed = !R.bFired && R.Racked >= R.Quota;
		if (R.bFired) { R.Grade = TEXT('X'); R.Pay = 0; return; }
		int32 G = Q >= 1.3f ? 0 : Q >= 1.1f ? 1 : R.Racked >= R.Quota ? 2 : Q >= .8f ? 3 : 4;
		if (R.Defects > 5 && G < 4) G++;
		R.Grade = TEXT("SABCF")[G];
		const int32 Base = R.Racked - 2 * R.Defects - 2 * R.WrongPulls;
		R.Pay = FMath::Max(0, R.bPassed ? Base : FMath::FloorToInt(Base * .5f + .5f)) + R.RushBonus;
	}

	// ---------- what this part moves in the map: the eye, and the boxes on the cap pallet ----------
	void FindParts(UWorld& W)
	{
		for (TActorIterator<AStaticMeshActor> It(&W); It; ++It)
		{
			AStaticMeshActor* A = *It; if (!A->ActorHasTag(TEXT("SLPart"))) continue;
			if (A->ActorHasTag(TEXT("WatcherEye_Ball"))) Ball = A;
			else if (A->ActorHasTag(TEXT("WatcherEye_Head"))) Ring = A;
			else if (A->ActorHasTag(TEXT("WatcherEye_LidUpper"))) LidUp = A;
			else if (A->ActorHasTag(TEXT("WatcherEye_LidLower"))) LidLow = A;
			else if (A->ActorHasTag(TEXT("CapBox")) && FVector::Dist2D(A->GetActorLocation(), SLPos(18.625, 0, -9.2)) < 100) Boxes.Add(A);
		}
	}
	virtual void Draw(FSLState& S, float FrameDt) override
	{
		if (bTellEnd) { bTellEnd = false; const FSLResults Copy = Res; Ended.Broadcast(Copy); }
		if (!bScreens && !S.bRunning && !bAuto)    // nobody has a start button yet
		{
			IdleFor += FrameDt;
			if (IdleFor > (bEverRan ? 10 : 1) && Sim) { IdleFor = 0; Sim->StartShift(); return; }
		}
		for (int32 i = 0; i < Boxes.Num(); i++) if (AStaticMeshActor* A = Boxes[i].Get()) A->SetActorHiddenInGame(i >= S.CapBoxes);

		if (AStaticMeshActor* B = Ball.Get())
		{
			const bool bShut = !bEye || Blink < 0; const float To = bShut ? 0 : 1.05f * EyeO;
			LidA += (To - LidA) * (1 - FMath::Exp(-FrameDt * (Blink < 0 ? 30 : 9)));
			const APawn* P = World ? UGameplayStatics::GetPlayerPawn(World, 0) : nullptr; const bool bLive = bEye && P;
			const FVector Way = bLive ? (P->GetActorLocation() + FVector(0, 0, 50) - B->GetActorLocation()).GetSafeNormal() : Aim.Rest;
			if (AStaticMeshActor* R = Ring.Get())
			{
				Aim.Tick(Way, bLive, FrameDt); R->SetActorRotation(Aim.Head); B->SetActorRotation(Aim.Ball());
				if (AStaticMeshActor* L = LidUp.Get()) L->SetActorRotation(Aim.Lid(LidA));
				if (AStaticMeshActor* L = LidLow.Get()) L->SetActorRotation(Aim.Lid(-LidA));
			}
			else                               // a map whose ring is still part of the scenery (tools/free_eye_head.py not run yet): the lids stay with the ring, only the eyeball turns
			{
				const FQuat Hung = Aim.Hung;
				if (AStaticMeshActor* L = LidUp.Get()) L->SetActorRotation(Hung * FQuat(FVector::XAxisVector, LidA));
				if (AStaticMeshActor* L = LidLow.Get()) L->SetActorRotation(Hung * FQuat(FVector::XAxisVector, -LidA));
				B->SetActorRotation(FQuat::Slerp(B->GetActorQuat(), bLive ? FRotationMatrix::MakeFromYZ(Way, FVector::UpVector).ToQuat() : Hung, FMath::Min(1.f, FrameDt * 6)));
			}
			if (!EyeLight.IsValid())
			{
				UPointLightComponent* L = NewObject<UPointLightComponent>(B); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(B->GetRootComponent());
				L->SetUsingAbsoluteLocation(true); L->SetLightColor(FLinearColor(1, .05f, .02f)); L->SetAttenuationRadius(500); L->SetCastShadows(false); L->RegisterComponent();
				L->SetWorldLocation(B->GetActorLocation() + FVector(0, 0, 265)); EyeLight = L;
			}
			if (UPointLightComponent* L = EyeLight.Get()) L->SetIntensity(bEye ? 3000 : 0);
		}
	}
};
SL_REGISTER(10, FSLShiftPart)

// ---------- the plain functions ----------
#define SLP FSLShiftPart* P = FSLShiftPart::Get(W)
#define SLPS SLP; if (!P || !P->Sim) return
void SLShift::ScreensReady(const UObject* W) { SLP; if (P) P->bScreens = true; }
bool SLShift::HasScreens(const UObject* W) { SLP; return P && P->bScreens; }
FSLOpenCloseUp& SLShift::OnOpenCloseUp(const UObject* W) { static FSLOpenCloseUp None; SLP; return P ? P->Open : None; }
FSLShiftEnded& SLShift::OnShiftEnded(const UObject* W) { static FSLShiftEnded None; SLP; return P ? P->Ended : None; }
void SLShift::SetCloseUp(const UObject* W, ESLStation St, int32 Motor, bool bOpen)
{
	SLPS; P->bCloseUp = bOpen; P->CloseUpMotor = bOpen ? Motor : -1;
	for (FSLMachine& M : P->Sim->S.M) M.bCloseUp = false;
	if (bOpen && Motor < 0 && St < ESLStation::Num) P->Sim->S.Mach(St).bCloseUp = true;
}
bool SLShift::InCloseUp(const UObject* W)
{
	SLPS false; if (P->bCloseUp) return true;
	for (const FSLMachine& M : P->Sim->S.M) if (M.bCloseUp) return true;
	return false;
}
void SLShift::StartShift(const UObject* W) { SLPS; if (!P->Sim->S.bRunning) P->Sim->StartShift(); }
void SLShift::SetPaused(const UObject* W, bool b) { SLPS; P->Sim->S.bPaused = b; }
const FSLResults& SLShift::Results(const UObject* W) { static const FSLResults None; SLP; return P ? P->Res : None; }
int32 SLShift::QuotaFor(int32 Shift) { return FMath::Clamp(185 + 22 * (FMath::Max(1, Shift) - 1), 1, 435); }
FString SLShift::ClockText(const FSLState& S)
{
	const int32 Quarter = FMath::Clamp(FMath::FloorToInt(S.T / FMath::Max(1.f, S.Len) * 48), 0, 48);       // 12 hours of 4 quarters
	const int32 Min = (18 * 60 + Quarter * 15) % 1440, H = Min / 60, H12 = H % 12 ? H % 12 : 12;
	return FString::Printf(TEXT("%d:%02d %s"), H12, Min % 60, H < 12 ? TEXT("AM") : TEXT("PM"));
}
void SLShift::SetLineSpeed(const UObject* W, float V) { SLPS; P->Sim->S.Speed = V < 1.15f ? 1.f : V < 1.45f ? 1.3f : 1.6f; }
bool SLShift::PepTalk(const UObject* W)
{
	SLPS false; FSLState& S = P->Sim->S; if (!S.bRunning || P->PepLeft > 0) return false;
	S.Morale = FMath::Min(100.f, S.Morale + 15); P->PepLeft = 30; P->Log(TEXT("You Gave The Crew A Pep Talk. Morale +15.")); return true;
}
float SLShift::PepTalkLeft(const UObject* W) { SLP; return P ? P->PepLeft : 0; }
bool SLShift::Chaos(const UObject* W, const FString& Kind) { SLPS false; return P->DoChaos(P->Sim->S, Kind.TrimStartAndEnd().ToLower()); }
const TArray<FString>& SLShift::Log(const UObject* W) { static const TArray<FString> None; SLP; return P ? P->LogLines : None; }
FString SLShift::Prompt(const UObject* W) { SLP; return P ? P->PromptText : FString(); }
FSLWriteUpCard SLShift::WriteUpCard(const UObject* W) { SLP; return P ? P->Card : FSLWriteUpCard(); }
int32 SLShift::BinPct(const FSLState& S, ESLStation Bin)
{
	return Bin == ESLStation::Decap ? FMath::RoundToInt(S.ScrapBin) : Bin == ESLStation::Sniff ? FMath::RoundToInt(100.f * S.SnifferBin / SniffBinHolds) : Bin == ESLStation::Reject ? FMath::RoundToInt(100.f * S.Tote / ToteHolds) : 0;
}
int32 SLShift::RushDone(const UObject* W) { SLPS 0; return P->Sim->S.RushLeft > 0 ? FMath::Max(0, P->Sim->S.Racked - P->RushStart) : 0; }
ESLStation SLShift::Selected(const UObject* W) { SLP; return P ? P->Picked : ESLStation::Num; }
FString SLShift::StationName(ESLStation St) { return St < ESLStation::Num ? FString(Names[(int32)St]) : FString(); }

TArray<FSLShopItem> SLShift::Shop(const UObject* W)
{
	TArray<FSLShopItem> Out; SLPS Out; const bool bFree = P->Sim->S.bCreator;
	for (int32 i = 0; i < NumUp; i++)
	{
		FSLShopItem I; I.Id = (ESLUpgrade)i; I.Name = Ups[i].Name; I.Text = Ups[i].Text; I.Level = P->Cur.Up[i]; I.Max = Ups[i].Max; I.Price = Ups[i].Base * (I.Level + 1);
		const bool bLater = I.Id == ESLUpgrade::Helper, bMax = I.Level >= I.Max;       // the helper needs the crew: not sold until there is one
		I.bCanBuy = !bLater && !bMax && !P->Sim->S.bRunning && (bFree || P->Cur.Cash >= I.Price);
		I.Button = bLater ? FString(TEXT("Coming Later")) : bMax ? FString(I.Max == 1 ? TEXT("Bought") : TEXT("Maxed")) : bFree ? FString(TEXT("Free")) : FString::Printf(TEXT("$%d"), I.Price);
		Out.Add(I);
	}
	return Out;
}
bool SLShift::Buy(const UObject* W, ESLUpgrade Id)
{
	SLPS false;
	for (const FSLShopItem& I : Shop(W)) if (I.Id == Id && I.bCanBuy)
	{
		if (!P->Sim->S.bCreator) P->Cur.Cash -= I.Price;
		P->Cur.Up[(int32)Id]++; P->Mirror(P->Sim->S); P->Res.Bank = P->Cur.Cash; P->WriteSave(); return true;
	}
	return false;
}
bool SLShift::SaveToSlot(const UObject* W, int32 Slot)
{
	SLPS false; if (!P->Save.IsValid() || P->Sim->S.bRunning || P->Sim->S.bCreator || !P->Save->Slots.IsValidIndex(Slot)) return false;
	P->Save->Slots[Slot] = P->Cur; P->Save->Slots[Slot].Saved = FDateTime::Now(); P->WriteSave(); return true;
}
bool SLShift::LoadFromSlot(const UObject* W, int32 Slot)
{
	SLPS false; if (!P->Save.IsValid() || P->Sim->S.bRunning || !P->Save->Slots.IsValidIndex(Slot) || P->Save->Slots[Slot].Saved.GetTicks() == 0) return false;
	P->Cur = Clean(P->Save->Slots[Slot]); P->Res = FSLResults(); P->Mirror(P->Sim->S); P->WriteSave(); return true;
}
FSLCareer SLShift::SlotInfo(const UObject* W, int32 Slot) { SLP; return P && P->Save.IsValid() && P->Save->Slots.IsValidIndex(Slot) ? Clean(P->Save->Slots[Slot]) : FSLCareer(); }
void SLShift::NewGame(const UObject* W) { SLPS; if (P->Sim->S.bRunning) return; P->Cur = Clean(FSLCareer()); P->Res = FSLResults(); P->Mirror(P->Sim->S); P->WriteSave(); }
void SLShift::SetCreator(const UObject* W, bool bOn)
{
	SLPS; if (!P->Save.IsValid() || P->Sim->S.bRunning || P->Save->Settings.bCreator == bOn) return;
	if (!bOn) P->Cur = Clean(P->Save->Career);          // back to the real career
	P->Save->Settings.bCreator = bOn; P->Mirror(P->Sim->S); P->WriteSave();
}
FSLSettings SLShift::Settings(const UObject* W) { SLP; return P && P->Save.IsValid() ? P->Save->Settings : FSLSettings(); }
void SLShift::SetSettings(const UObject* W, const FSLSettings& New, bool bWrite)
{
	SLPS; if (!P->Save.IsValid()) return;
	const bool bCreator = P->Save->Settings.bCreator; FSLSettings& T = P->Save->Settings; T = New; T.bCreator = bCreator;
	T.Sensitivity = FMath::Clamp(T.Sensitivity, .05f, 2.f); T.Fov = FMath::Clamp(T.Fov, 50.f, 120.f); T.Graphics = FMath::Clamp(T.Graphics, 0, 3);
	T.Music = FMath::Clamp(T.Music, 0.f, 1.f); T.Effects = FMath::Clamp(T.Effects, 0.f, 1.f);
	if (bWrite) UGameplayStatics::SaveGameToSlot(P->Save.Get(), SaveName, 0);
}
void SLShift::SetAutoFix(const UObject* W, bool bOn) { SLP; if (P) P->bAuto = bOn; }
void SLShift::WriteUp(const UObject* W, const FString& Why) { SLPS; if (P->Sim->S.bRunning) P->AddWriteUp(P->Sim->S, Why); }
void SLShift::HoppedBelt(const UObject* W)
{
	SLPS; if (P->Sim->S.bRunning && !P->Sim->S.bPaused && P->HopWait <= 0 && P->EyeSees()) { P->HopWait = 4; P->AddWriteUp(P->Sim->S, TEXT("Caught Hopping The Belt. Use The Crossover Stairs.")); }
}
void SLShift::OpenCloseUp(const UObject* W, ESLStation St, int32 Motor)
{
	SLPS; if (P->Open.ExecuteIfBound(St, Motor)) return;
	P->PushFix(P->Sim->S, St, Motor); P->Log(TEXT("Fixed Without A Close-Up: The Screens Are Not In Yet."));
}
void SLShift::SetPlayerText(const UObject* W, const FString& T, ESLStation Sel) { SLP; if (P) { P->PromptText = T; P->Picked = Sel; } }

// ---------- console, for lane 5 ----------
static void SLSay(const FString& T) { UE_LOG(LogTemp, Display, TEXT("SL %s"), *T); }
static FAutoConsoleCommandWithWorldAndArgs CmdSLStart(TEXT("SL.Start"), TEXT("Clock in"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { SLShift::StartShift(W); }));
static FAutoConsoleCommandWithWorldAndArgs CmdSLAuto(TEXT("SL.AutoFix"), TEXT("1: every fault is fixed at once"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W) { SLShift::SetAutoFix(W, !A.Num() || A[0] != TEXT("0")); }));
static FAutoConsoleCommandWithWorldAndArgs CmdSLChaos(TEXT("SL.Chaos"), TEXT("break rush batch inspect pizza motor"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W) { SLSay(A.Num() && SLShift::Chaos(W, A[0]) ? TEXT("Chaos Done") : TEXT("Chaos Not Possible Now")); }));
static FAutoConsoleCommandWithWorldAndArgs CmdSLSpeed(TEXT("SL.Speed"), TEXT("1, 1.3 or 1.6"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W) { if (A.Num()) SLShift::SetLineSpeed(W, FCString::Atof(*A[0])); }));
static FAutoConsoleCommandWithWorldAndArgs CmdSLFault(TEXT("SL.Fault"), TEXT("Station number 0 to 12"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	FSLShiftPart* P = FSLShiftPart::Get(W); const int32 i = A.Num() ? FCString::Atoi(*A[0]) : 1;
	if (P && P->Sim && i >= 0 && i < NumSt && Chance[i] > 0) P->Fault(P->Sim->S, (ESLStation)i, false);
}));
// SL.Eye 1: opens the watcher's eye for 10 minutes (a shift must be running), SL.Eye 0: shuts it, SL.Eye: only prints how it stands
static FAutoConsoleCommandWithWorldAndArgs CmdSLEye(TEXT("SL.Eye"), TEXT("1 opens the watcher's eye, 0 shuts it, nothing: prints how it stands"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	FSLShiftPart* P = FSLShiftPart::Get(W); if (!P) return;
	if (A.Num()) { P->bEye = A[0] != TEXT("0"); P->EyeT = 600; P->Blink = 4; }
	const FSLWatcherAim& E = P->Aim; const APawn* Me = UGameplayStatics::GetPlayerPawn(W, 0); const AStaticMeshActor* B = P->Ball.Get(); if (!Me || !B) return;
	const FVector To = (Me->GetActorLocation() + FVector(0, 0, 50) - B->GetActorLocation()).GetSafeNormal(), F = E.Head.GetAxisY(); const double D = 1 / E.Rad;
	SLSay(FString::Printf(TEXT("Eye open %d lids %.2f ring %s | eyeball off the lead %.1f deg, off the head's front %.1f (most %.0f) | head tipped %.1f, hinge off level %.1f"), P->bEye, P->LidA, P->Ring.IsValid() ? TEXT("moves") : TEXT("FIXED IN THE MAP"),
		E.Between(B->GetActorQuat().GetAxisY(), To) * D, E.Between(F, B->GetActorQuat().GetAxisY()) * D, E.Edge * D, FMath::Asin(FMath::Clamp(-F.Z, -1., 1.)) * D, FMath::Asin(FMath::Clamp(E.Head.GetAxisX().Z, -1., 1.)) * D));
}));
// Runs a whole shift at once with every fault fixed, prints the numbers, and puts the career back: SL.RunShift [speed]
static FAutoConsoleCommandWithWorldAndArgs CmdSLRun(TEXT("SL.RunShift"), TEXT("Whole shift at once, faults fixed: prints the numbers"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	FSLShiftPart* P = FSLShiftPart::Get(W); if (!P || !P->Sim) return;
	const FSLCareer Keep = P->Cur; const float WasSpeed = P->Sim->S.Speed; const bool bWas = P->bAuto;
	P->bAuto = true; SLShift::SetLineSpeed(W, A.Num() ? FCString::Atof(*A[0]) : 1); P->Sim->S.bRunning = false; P->Sim->StartShift(); P->Sim->StepFor(275);
	for (const TPair<FString, FString>& L : P->Res.Lines) SLSay(L.Key + TEXT(": ") + L.Value);
	P->Cur = Keep; P->Mirror(P->Sim->S); P->Res = FSLResults(); P->bTellEnd = false; P->bAuto = bWas; P->Sim->S.Speed = WasSpeed;
}));
