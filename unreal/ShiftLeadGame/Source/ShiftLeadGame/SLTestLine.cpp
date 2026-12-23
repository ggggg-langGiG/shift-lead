// Lane 5: runs the line's rules at once, watches every bottle, and prints what happened.
// SL.Line <name> secs=150 speed=1 auto=0 luck=0 every=3   10:Trip3   30:Fix3   60-90:CapHopper=0   (a time, or from-to for every step between)
// Things to set: CapHopper ChemTank RinseTank Luck DirtyNext Batch CapMiss Morale CloseUp<n> ; to do: Trip<n> Fix<n> Flow (what moves now)
#include "SLShared.h"
#include "SLLine.h"
#include "SLShift.h"
#include "SLRobots.h"
#include "HAL/IConsoleManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

#if !UE_BUILD_SHIPPING
// Looks at the robots as they are drawn now: joints, bottles against rack holes and against the plant, racks against each other.
struct FSLRobotEyes
{
	AActor* Lower[2] = {}, *Upper[2] = {}, *Wrist[2] = {}, *Head[2] = {}; UInstancedStaticMeshComponent* Jugs = nullptr; UInstancedStaticMeshComponent* Shells = nullptr; UInstancedStaticMeshComponent* RackJugs = nullptr; double NeckIn = -99; int32 NeckHits = 0; FString NeckAt; UWorld* W = nullptr;
	double Elbow = 0, WristGap = 0, OffHole = 0, HeadStep = 0, TipStep = 0; int32 InRack = 0, RackHits = 0, Seen = 0; FString HoleAt, StepAt, RackAt; TMap<FString, int32> Bumps; TMap<FString, FString> BumpAt; FVector Was[2]; bool bWas = false;
	void Find(UWorld* World)
	{
		W = World;
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			const int32 A = It->GetActorLocation().X > 800;
			if (It->ActorHasTag(TEXT("SLPart"))) for (const FName& T : It->Tags) { const FString N = T.ToString(); AActor** To = N.StartsWith(TEXT("Robot_LowerArm")) ? Lower : N.StartsWith(TEXT("Robot_UpperArm")) ? Upper : N.StartsWith(TEXT("Robot_Wrist")) ? Wrist : N.StartsWith(TEXT("Robot_Head")) && !N.StartsWith(TEXT("Robot_HeadTurn")) ? Head : nullptr; if (To) To[A] = *It; }
			if (It->GetRootComponent() && It->GetRootComponent()->GetName() == TEXT("SLRobots")) for (UActorComponent* K : It->GetComponents()) if (UInstancedStaticMeshComponent* C = Cast<UInstancedStaticMeshComponent>(K))
			{ const FString N = C->GetStaticMesh() ? C->GetStaticMesh()->GetName() : FString(); if (N.EndsWith(TEXT("BottleRack_Lo"))) Shells = C; if (N.EndsWith(TEXT("Jug_Body_mid"))) Jugs = C; if (N.EndsWith(TEXT("Jug_Body_lo"))) RackJugs = C; }
		}
	}
	void Look(float T)
	{
		if (!Shells || !Jugs || !Lower[0] || !Lower[1]) return; Seen++;
		for (int32 A = 0; A < 2; A++)
		{
			for (AActor* P : { Upper[A], Wrist[A], Head[A] })
			{
				FVector O, E; P->GetActorBounds(false, O, E); FCollisionQueryParams Me; for (AActor* Z : { Lower[A], Upper[A], Wrist[A], Head[A] }) Me.AddIgnoredActor(Z);
				const FVector C = P == Upper[A] ? P->GetActorTransform().TransformPosition(FVector(0, 72, 0)) : P->GetActorLocation(); TArray<FOverlapResult> L; W->OverlapMultiByChannel(L, C, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(P == Head[A] ? 20 : 12), Me);
				for (const FOverlapResult& K : L) if (K.bBlockingHit && K.GetActor() && !Cast<APawn>(K.GetActor())) { const UStaticMeshComponent* M = Cast<UStaticMeshComponent>(K.GetComponent()); const FString N = TEXT("ARM on ") + (M && M->GetStaticMesh() ? M->GetStaticMesh()->GetName() : K.GetComponent()->GetName()); if (N.Contains(TEXT("Robot_")) || N.Contains(TEXT("RackConveyorWall"))) continue; if (!Bumps.FindOrAdd(N)++) BumpAt.Add(N, FString::Printf(TEXT("%.1f s %.0f %.0f %.0f"), T, C.X, C.Y, C.Z)); }
			}
			Elbow = FMath::Max(Elbow, FVector::Dist(Lower[A]->GetActorTransform().TransformPosition(FVector(0, 125, 0)), Upper[A]->GetActorLocation()));
			WristGap = FMath::Max(WristGap, FVector::Dist(Upper[A]->GetActorTransform().TransformPosition(FVector(0, 145, 0)), Wrist[A]->GetActorLocation()));
			const FVector H = Head[A]->GetActorLocation(); if (bWas && FVector::Dist(H, Was[A]) > HeadStep) { HeadStep = FVector::Dist(H, Was[A]); StepAt = FString::Printf(TEXT("%.2f s robot %d"), T, A); } Was[A] = H;
		}
		bWas = true; TArray<FVector> R; FTransform X;
		for (int32 i = 0; i < Shells->GetInstanceCount(); i++) { Shells->GetInstanceTransform(i, X, true); if (X.GetScale3D().X < .01) continue; R.Add(X.GetLocation()); }
		for (int32 i = 0; i < R.Num(); i++) for (int32 j = 0; j < i; j++) if (FMath::Abs(R[i].X - R[j].X) < 145 && FMath::Abs(R[i].Y - R[j].Y) < 109) { RackHits++; RackAt = FString::Printf(TEXT("%.1f s %.0f %.0f and %.0f %.0f"), T, R[i].X, R[i].Y, R[j].X, R[j].Y); }
		if (RackJugs)                              // carried bottles against the necks sticking out of the racks
		{
			TArray<FVector> Necks; for (int32 i = 0; i < RackJugs->GetInstanceCount(); i++) { RackJugs->GetInstanceTransform(i, X, true); if (X.GetScale3D().X < .01) continue; Necks.Add(X.TransformPosition(FVector(0, 0, 60))); }
			for (int32 i = 0; i < Jugs->GetInstanceCount(); i++)
			{
				Jugs->GetInstanceTransform(i, X, true); if (X.GetScale3D().X < .01) continue; const FVector A = X.TransformPosition(FVector(0, 0, 0)), B = X.TransformPosition(FVector(0, 0, 42)), Ax = (B - A).GetSafeNormal(); const double Len = FVector::Dist(A, B), Rad = 16.5 * X.GetScale3D().X; bool bHit = false;
				for (const FVector& K : Necks)
				{
					const double Al = FVector::DotProduct(K - A, Ax), Ac = FVector::Dist(K, A + Ax * Al), In = FMath::Min(FMath::Min(Al, Len - Al), Rad - Ac); if (In > 0) bHit = true;
					if (In > NeckIn) { NeckIn = In; NeckAt = FString::Printf(TEXT("%.2f s %.0f %.0f %.0f"), T, K.X, K.Y, K.Z); }
				}
				NeckHits += bHit;
			}
		}
		FCollisionQueryParams Q; for (int32 A = 0; A < 2; A++) for (AActor* P : { Lower[A], Upper[A], Wrist[A], Head[A] }) { Q.AddIgnoredActor(P); }
		for (int32 i = 0; i < Jugs->GetInstanceCount(); i++)
		{
			Jugs->GetInstanceTransform(i, X, true); if (X.GetScale3D().X < .01) continue;
			for (double Up : { 16., 30., 42., 60. })
			{
				const FVector P = X.TransformPosition(FVector(0, 0, Up)); const double Rad = (Up > 50 ? 3 : 14.5) * X.GetScale3D().X;
				for (const FVector& K : R) if (FMath::Abs(P.X - K.X) < 73 && FMath::Abs(P.Y - K.Y) < 55 && P.Z > 35 && P.Z < 235)
				{
					InRack++; const double Cx = (P.X - K.X) / 35 + 1.5, Cz = (P.Z - 67.7) / 35, D = 35 * FMath::Sqrt(FMath::Square(Cx - FMath::RoundToDouble(Cx)) + FMath::Square(Cz - FMath::RoundToDouble(Cz)));
					if (D > OffHole) { OffHole = D; HoleAt = FString::Printf(TEXT("%.2f s %.0f %.0f %.0f"), T, P.X, P.Y, P.Z); }
				}
				TArray<FOverlapResult> O; W->OverlapMultiByChannel(O, P, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(Rad), Q);
				for (const FOverlapResult& H : O) if (H.bBlockingHit && H.GetComponent() && !Cast<APawn>(H.GetActor())) { const UStaticMeshComponent* M = Cast<UStaticMeshComponent>(H.GetComponent()); const FString N = M && M->GetStaticMesh() ? M->GetStaticMesh()->GetName() : H.GetComponent()->GetName(); if (!Bumps.FindOrAdd(N)++) BumpAt.Add(N, FString::Printf(TEXT("%.1f s %.0f %.0f %.0f"), T, P.X, P.Y, P.Z)); }
			}
		}
	}
	FString Tell() const
	{
		FString B; for (const auto& K : Bumps) B += FString::Printf(TEXT(" %s x%d (first %s);"), *K.Key, K.Value, *BumpAt[K.Key]);
		return FString::Printf(TEXT("looked %d times: elbow gap %.2f cm, wrist gap %.2f cm, head moves at most %.1f cm a look (%s) | carried bottles in a rack %d, furthest from a hole's middle %.1f cm (%s) | racks in each other %d %s | necks in the racks inside a carried bottle: %d times, deepest %.1f cm (%s) | carried bottles touch:%s"), Seen, Elbow, WristGap, HeadStep, *StepAt, InRack, OffHole, *HoleAt, RackHits, *RackAt, NeckHits, NeckIn, *NeckAt, B.IsEmpty() ? TEXT(" nothing") : *B);
	}
};

struct FSLEvent { float From, To; FString What; float V; bool bDone = false; };

static FString SLRange(TArray<double> T)
{
	if (T.Num() < 3) return FString::Printf(TEXT("%d only"), T.Num());
	TArray<double> D; for (int32 i = 1; i < T.Num(); i++) D.Add(T[i] - T[i - 1]); D.Sort();
	return FString::Printf(TEXT("%.2f shortest, %.2f middle, %.2f longest (%d)"), D[0], D[D.Num() / 2], D.Last(), D.Num());
}

static FAutoConsoleCommandWithWorldAndArgs CmdSLLine(TEXT("SL.Line"), TEXT("Runs the line and watches every bottle, see SLTestLine.cpp"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	USLSim* Sim = USLSim::Get(W); if (!Sim || !A.Num()) return;
	FSLState& S = Sim->S; float Secs = 150, Speed = 1, Luck = 0; int32 Every = 3, Eyes = 0; bool bAuto = false; TArray<FSLEvent> Ev;
	for (int32 i = 1; i < A.Num(); i++)
	{
		FString L, R; if (!A[i].Split(TEXT(":"), &L, &R))
		{
			if (!A[i].Split(TEXT("="), &L, &R)) continue;
			const float V = FCString::Atof(*R);
			if (L == TEXT("secs")) Secs = V; else if (L == TEXT("speed")) Speed = V; else if (L == TEXT("luck")) Luck = V; else if (L == TEXT("every")) Every = FMath::Max(1, (int32)V); else if (L == TEXT("eyes")) Eyes = (int32)V; else if (L == TEXT("auto")) bAuto = V > 0;
			continue;
		}
		FSLEvent E; FString F, T, K, V; if (L.Split(TEXT("-"), &F, &T)) { E.From = FCString::Atof(*F); E.To = FCString::Atof(*T); } else E.From = E.To = FCString::Atof(*L);
		if (R.Split(TEXT("="), &K, &V)) { E.What = K; E.V = FCString::Atof(*V); } else { E.What = R; E.V = 1; }
		Ev.Add(E);
	}
	auto Say = [&](const FString& T) { UE_LOG(LogTemp, Display, TEXT("SL Line %s | %s"), *A[0], *T); };
	SLShift::SetAutoFix(W, bAuto); SLShift::SetLineSpeed(W, Speed); S.bRunning = false; Sim->StartShift(); S.bCreator = true;
	TArray<FVector4> Now; TMap<int32, FVector> Was; TMap<int32, FVector> FlowAt; double Jump = 0, Near = 1e9; FString JumpAt, NearAt; int32 Twice = 0, Most = 0;
	TArray<double> Fills, Rows, Picks; ESLSlotPhase Fp = ESLSlotPhase::Wait; ESLWashPhase Wp = ESLWashPhase::Wait; ESLMachState St[(int32)ESLStation::Num] = {}; int32 LaneMost = 0, FlowPick = 0, Racked8 = 0; TArray<FString> Told; float FlowT = -1; double FlowWash = 0, WashMoves = 0;
	FSLRobotEyes Eye; if (Eyes) Eye.Find(W); TArray<double> Downs, Ups; int32 Cy[2] = {}, HeldMost = 0, First = -1, LostMost = 0; double Rolled[3] = {}, RollAt[3] = {}; int32 CyAt[2] = {};
	const int32 N = FMath::RoundToInt(Secs * 60);
	for (int32 n = 0; n < N && S.bRunning; n++)
	{
		const float T = n / 60.f; S.Luck = Luck;
		for (FSLEvent& E : Ev)
		{
			if (T < E.From || (E.From == E.To ? E.bDone : T > E.To)) continue; E.bDone = true;
			const FString& K = E.What; const int32 Num = FCString::Atoi(*K.Right(K.Len() - K.FindLastCharByPredicate([](TCHAR C) { return !FChar::IsDigit(C); }) - 1));
			if (K == TEXT("CapHopper")) S.CapHopper = E.V; else if (K == TEXT("ChemTank")) S.ChemTank = E.V; else if (K == TEXT("RinseTank")) S.RinseTank = E.V; else if (K == TEXT("Luck")) S.Luck = E.V;
			else if (K == TEXT("DirtyNext")) S.bDirtyNext = true; else if (K == TEXT("Batch")) S.BatchLeft = E.V; else if (K == TEXT("CapMiss")) S.CapMissLeft = E.V; else if (K == TEXT("Morale")) S.Morale = E.V;
			else if (K.StartsWith(TEXT("CloseUp"))) S.M[Num].bCloseUp = E.V > 0;
			else if (K.StartsWith(TEXT("MotorFix"))) SLShift::OpenCloseUp(W, ESLStation::Num, Num);
			else if (K.StartsWith(TEXT("Motor"))) S.MotorDown[Num] = true;
			else if (K.StartsWith(TEXT("Trip"))) S.M[Num].State = Num == 2 ? ESLMachState::Drift : ESLMachState::Trip;
			else if (K.StartsWith(TEXT("Fix"))) SLShift::OpenCloseUp(W, (ESLStation)Num, -1);
			else if (K == TEXT("Note")) { const FSLMachine& R = S.Mach(ESLStation::Reject); int32 Full = 0, Bare = 0; for (const FSLBottle& B : S.Belt) if (B.S > 101.2f) { Full++; Bare += !B.bCapped; } Say(FString::Printf(TEXT("%.1f s: reject lane holds %d, state %d, close-up %d | after the capper %d on the belt, %d without a cap | spilled %d racked %d | chem %.0f rinse %.0f %s"), T, R.Held.Num(), (int32)R.State, R.bCloseUp, Full, Bare, S.Spilled, S.Racked, S.ChemTank, S.RinseTank, *S.WasherSays)); }
			else if (K == TEXT("Flow")) { FlowT = T; FlowAt.Reset(); for (const FVector4& P : Now) FlowAt.Add(P.W, FVector(P)); FlowPick = S.Racked; FlowWash = WashMoves; for (int32 m = 0; m < 3; m++) RollAt[m] = Rolled[m]; for (int32 a = 0; a < 2; a++) CyAt[a] = Cy[a]; }
		}
		Sim->StepFor(.001f); SLLineSpots(Now); Most = FMath::Max(Most, Now.Num());
		if (Eyes && n % Eyes == 0) { Sim->Tick(0); Eye.Look(T); }
		const FSLRobotMotion& Ro = SLRobotMotion(); for (int32 m = 0; m < 3; m++) Rolled[m] += Ro.SectionSpeed[m] / 60;
		if (Ro.Cycles[0] > Cy[0]) Downs.Add(T); if (Ro.Cycles[1] > Cy[1]) Ups.Add(T); Cy[0] = Ro.Cycles[0]; Cy[1] = Ro.Cycles[1]; HeldMost = FMath::Max3(HeldMost, Ro.Held[0], Ro.Held[1]);
		{	// every bottle: those of the first moment + set down - picked up - rejected must be those there now (spilled ones are counted on the floor)
			int32 There = 0; for (const FVector4& P : Now) There += P.W > 0; There += 8 * Cy[1] - 8 * Cy[0] + S.Rejected + S.WrongPulls + S.Spilled; if (First < 0) First = There; LostMost = FMath::Max(LostMost, FMath::Abs(There - First) % 8 + (FMath::Abs(There - First) > 8 ? 100 : 0)); }
		TSet<int32> Ids; const FSLLineMotion& M = SLLineMotion();
		for (const FVector4& P : Now)
		{
			const int32 Id = P.W; bool bHad; Ids.Add(Id, &bHad); if (bHad) Twice++;
			if (Id < 0) continue;
			if (const FVector* Q = Was.Find(Id)) { const double D = FVector::Dist(*Q, FVector(P)); if (D > Jump) { Jump = D; JumpAt = FString::Printf(TEXT("%.2f s, number %d, %.0f %.0f %.0f to %.0f %.0f %.0f"), T, Id, Q->X, Q->Y, Q->Z, P.X, P.Y, P.Z); } }
		}
		if (n % Every == 0)
		{
			TMap<FIntPoint, TArray<int32>> G; for (int32 i = 0; i < Now.Num(); i++) if (Now[i].W > 0) G.FindOrAdd(FIntPoint(FMath::FloorToInt(Now[i].X / 40), FMath::FloorToInt(Now[i].Y / 40))).Add(i);
			for (const auto& C : G) for (int32 a = -1; a < 2; a++) for (int32 b = -1; b < 2; b++) if (const TArray<int32>* O = G.Find(C.Key + FIntPoint(a, b))) for (int32 i : C.Value) for (int32 j : *O)
				if (Now[i].W < Now[j].W && FMath::Abs(Now[i].Z - Now[j].Z) < 50)
				{
					const FVector P(Now[i]), Q(Now[j]); const double D = FVector::Dist2D(P, Q); const bool bWasher = P.X > -740 && P.X < 1300 && P.Y < -1000 && Q.X > -740 && Q.X < 1300 && Q.Y < -1000; const double Gap = D - (bWasher ? 33.1 * .88 : 33.1);
					if (Gap < Near) { Near = Gap; NearAt = FString::Printf(TEXT("%.2f s, %d and %d, %.0f %.0f and %.0f %.0f"), T, (int32)Now[i].W, (int32)Now[j].W, P.X, P.Y, Q.X, Q.Y); }
				}
		}
		Was.Reset(); for (const FVector4& P : Now) Was.Add(P.W, FVector(P));
		if (M.Filler.Phase == ESLSlotPhase::Push && Fp != M.Filler.Phase) Fills.Add(T); Fp = M.Filler.Phase;
		if (M.Wash == ESLWashPhase::Index && Wp != M.Wash) Rows.Add(T); if (M.Wash == ESLWashPhase::Index) WashMoves += 1; Wp = M.Wash;
		LaneMost = FMath::Max(LaneMost, S.Mach(ESLStation::Reject).Held.Num());
		for (int32 i = 0; i < (int32)ESLStation::Num; i++) if (S.M[i].State != St[i])
		{
			St[i] = S.M[i].State;
			if (Told.Num() < 24) Told.Add(FString::Printf(TEXT("%.1f %s %s (held %d, bad %d)"), T, *SLShift::StationName((ESLStation)i), St[i] == ESLMachState::Ok ? TEXT("Ok") : St[i] == ESLMachState::Drift ? TEXT("Drift") : TEXT("Trip"), S.M[i].Held.Num(), S.M[i].BadSlots.Num()));
		}
		if (FlowT >= 0 && T >= FlowT + 6)
		{
			// moved in the last 6 s, by where it stands on the line (metres along the belt), and in the machines
			static const float Cut[] = {0, 20.98f, 37.587f, 53.593f, 65.501f, 70.651f, 93.782f, 101.082f, 107.582f, 113.6f}; static const TCHAR* Name[] = {TEXT("to decapper"), TEXT("to sniffer"), TEXT("to leak"), TEXT("to window"), TEXT("to washer"), TEXT("to filler"), TEXT("to capper"), TEXT("to reject"), TEXT("to load")};
			FString Out; TSet<int32> On; for (const FSLBottle& B : S.Belt) On.Add(B.Id);
			for (int32 c = 0; c < 9; c++) { int32 Go = 0, All = 0; for (const FSLBottle& B : S.Belt) if (B.S >= Cut[c] && B.S < Cut[c + 1]) { All++; const FVector* F = FlowAt.Find(B.Id); const FVector* P = Was.Find(B.Id); if (!F || (P && FVector::Dist(*F, *P) > 1)) Go++; } Out += FString::Printf(TEXT("%s %d/%d, "), Name[c], Go, All); }
			Say(FString::Printf(TEXT("%.0f-%.0f s moved: %swasher moving %.1f s, loaded %d"), FlowT, T, *Out, (WashMoves - FlowWash) / 60, S.Racked - FlowPick)); Say(FString::Printf(TEXT("   racks rolled %.1f / %.1f / %.1f m, set-downs %d, pick-ups %d, arms at step %d and %d, racks %d, motors down %.1f %.1f %.1f s"), Rolled[0] - RollAt[0], Rolled[1] - RollAt[1], Rolled[2] - RollAt[2], Cy[0] - CyAt[0], Cy[1] - CyAt[1], SLRobotMotion().Step[0], SLRobotMotion().Step[1], SLRobotMotion().RacksIn, S.MotorDownFor[0], S.MotorDownFor[1], S.MotorDownFor[2])); FlowT = -1;
		}
	}
	Say(FString::Printf(TEXT("%.0f s at %.1fx: racked %d defects %d rejected %d wrong %d spilled %d tote %d sniff bin %d scrap %.0f | reject lane most %d, now %d | bottles %d most, now %d | %s"), S.T, S.Speed, S.Racked, S.Defects, S.Rejected, S.WrongPulls, S.Spilled, S.Tote, S.SnifferBin, S.ScrapBin, LaneMost, S.Mach(ESLStation::Reject).Held.Num(), Most, Now.Num(), *S.WasherSays));
	Say(FString::Printf(TEXT("filler push every %s | washer row every %s"), *SLRange(Fills), *SLRange(Rows)));
	Say(FString::Printf(TEXT("largest step %.1f cm at %s | smallest gap %.1f cm at %s | same number twice %d"), Jump, *JumpAt, Near, *NearAt, Twice));
	{
		const FSLRobotMotion& Ro = SLRobotMotion();
		Say(FString::Printf(TEXT("robots: set-downs %d every %s | pick-ups %d every %s | out of racks %d = 8 x set-downs %d + on the head %d | into racks %d = 8 x pick-ups %d - on the head %d | racked %d = 8 x pick-ups + waiting %d | on the head at most %d | bottles unaccounted for at most %d | racks shipped %d"),
			Cy[0], *SLRange(Downs), Cy[1], *SLRange(Ups), Ro.Unloaded, 8 * Cy[0], Ro.Held[0], Ro.Loaded, 8 * Cy[1], Ro.Held[1], S.Racked, S.PickZone.Num(), HeldMost, LostMost, S.RacksShipped));
		if (Eyes) { TArray<FString> Bits; Eye.Tell().ParseIntoArray(Bits, TEXT(";")); for (const FString& B : Bits) Say(B); }
	}
	if (Told.Num()) Say(FString::Join(Told, TEXT("; ")));
	for (FSLMachine& M : S.M) M.bCloseUp = false;
	SLShift::SetAutoFix(W, true); SLShift::SetLineSpeed(W, 1); S.bCreator = false; S.bRunning = false; Sim->StartShift(); SLShift::SetAutoFix(W, false);
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLWarm(TEXT("SL.Warm"), TEXT("Runs the shift this many seconds at once, no faults, and lets it go on from there"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (USLSim* Sim = USLSim::Get(W)) { SLShift::SetAutoFix(W, true); for (int32 i = 0; A.Num() && i < FCString::Atoi(*A[0]) * 60; i++) { Sim->S.Luck = 0; Sim->StepFor(.001f); } SLShift::SetAutoFix(W, false); }
}));
static FAutoConsoleCommandWithWorldAndArgs CmdSLSet(TEXT("SL.Set"), TEXT("SL.Set CapHopper 0 (also ChemTank RinseTank Luck DirtyNext Smelly Creator)"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	USLSim* Sim = USLSim::Get(W); if (!Sim || A.Num() < 2) return; FSLState& S = Sim->S; const float V = FCString::Atof(*A[1]);
	if (A[0] == TEXT("CapHopper")) S.CapHopper = V; else if (A[0] == TEXT("ChemTank")) S.ChemTank = V; else if (A[0] == TEXT("RinseTank")) S.RinseTank = V; else if (A[0] == TEXT("Luck")) S.Luck = V; else if (A[0] == TEXT("DirtyNext")) S.bDirtyNext = V > 0; else if (A[0] == TEXT("ScrapBin")) S.ScrapBin = V; else if (A[0] == TEXT("T")) S.T = V; else if (A[0] == TEXT("Racked")) S.Racked = V; else if (A[0] == TEXT("Spilled")) S.Spilled = V; else if (A[0] == TEXT("WriteUps")) S.WriteUps = V; else if (A[0] == TEXT("Batch")) S.BatchLeft = V; else if (A[0].StartsWith(TEXT("Motor"))) S.MotorDown[FCString::Atoi(*A[0].Right(1))] = V > 0; else if (A[0] == TEXT("Creator")) S.bCreator = V > 0;
}));
static FAutoConsoleCommandWithWorldAndArgs CmdSLMach(TEXT("SL.Machines"), TEXT("Prints every machine"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	USLSim* Sim = USLSim::Get(W); if (!Sim) return; FSLState& S = Sim->S; FString O; for (int32 i = 0; i < (int32)ESLStation::Num; i++) if (S.M[i].State != ESLMachState::Ok) O += FString::Printf(TEXT("%s %d (held %d) "), *SLShift::StationName((ESLStation)i), (int32)S.M[i].State, S.M[i].Held.Num());
	UE_LOG(LogTemp, Display, TEXT("SL Machines %s | T %.1f racked %d defects %d rejected %d tote %d spilled %d sniff bin %d chem %.0f hopper %.0f lane %d | down: %s"), A.Num() ? *A[0] : TEXT(""), S.T, S.Racked, S.Defects, S.Rejected, S.Tote, S.Spilled, S.SnifferBin, S.ChemTank, S.CapHopper, S.Mach(ESLStation::Reject).Held.Num(), O.IsEmpty() ? TEXT("none") : *O);
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLUntil(TEXT("SL.Until"), TEXT("SL.Until 107 4: runs until 4 bottles stand within 1.5 m of this place on the belt, then stops the clock. SL.Until: lets it go on"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	USLSim* Sim = USLSim::Get(W); if (!Sim) return; FSLState& S = Sim->S; S.bPaused = false; if (A.Num() < 2) return;
	const float At = FCString::Atof(*A[0]); int32 N = 0, Need = FCString::Atoi(*A[1]);
	for (int32 i = 0; i < 3600 && N < Need; i++) { S.Luck = 0; Sim->StepFor(.001f); N = 0; for (const FSLBottle& B : S.Belt) N += FMath::Abs(B.S - At) < 1.5f; }
	S.bPaused = true; UE_LOG(LogTemp, Display, TEXT("SL Until %s: %d there at %.1f s"), *A[0], N, S.T);
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLWhen(TEXT("SL.When"), TEXT("SL.When arm0 6 0.2: runs until robot 0 begins step 6, 0.2 s more, then stops the clock (arm0 arm1 decap leak filler sniffhead sniffkick rejectkick). SL.When alone: lets it go on"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	USLSim* Sim = USLSim::Get(W); if (!Sim) return; FSLState& S = Sim->S; S.bPaused = false; if (A.Num() < 2) return; const int32 V = FCString::Atoi(*A[1]);
	auto Is = [&] { const FSLLineMotion& M = SLLineMotion(); const FSLRobotMotion& R = SLRobotMotion(); const FString& K = A[0];
		return K == TEXT("arm0") ? R.Step[0] == V : K == TEXT("arm1") ? R.Step[1] == V : K == TEXT("decap") ? (int32)M.Decap == V : K == TEXT("leak") ? (int32)M.Leak.Phase == V : K == TEXT("filler") ? (int32)M.Filler.Phase == V : K == TEXT("sniffhead") ? M.SniffHead > .9f : K == TEXT("sniffkick") ? M.SniffKick > .4f : K == TEXT("rejectkick") ? M.RejectKick > .25f : true; };
	const bool bLuck = S.Luck > 1; auto Go = [&] { if (!bLuck) S.Luck = 0; S.Calm = 20; Sim->StepFor(.001f); };
	int32 i = 0; for (; i < 6000 && Is(); i++) Go(); for (; i < 6000 && !Is(); i++) Go();
	for (int32 k = 0; A.Num() > 2 && k < FCString::Atof(*A[2]) * 60; k++) Go();
	S.bPaused = true; UE_LOG(LogTemp, Display, TEXT("SL When %s %s: at %.1f s, %s"), *A[0], *A[1], S.T, i < 6000 ? TEXT("there") : TEXT("NEVER CAME"));
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLSort(TEXT("SL.Sort"), TEXT("SL.Sort Jug_Water_mid 1: draw order of see-through copies, higher is later"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (A.Num() > 1) for (TActorIterator<AActor> It(W); It; ++It) for (UActorComponent* K : It->GetComponents()) if (UInstancedStaticMeshComponent* C = Cast<UInstancedStaticMeshComponent>(K)) if (C->GetStaticMesh() && C->GetStaticMesh()->GetName().EndsWith(A[0]))
	{ C->SetTranslucentSortPriority(FCString::Atoi(*A[1])); UE_LOG(LogTemp, Display, TEXT("SL Sort %s %d copies, bounds %s"), *C->GetStaticMesh()->GetName(), C->GetInstanceCount(), *C->Bounds.ToString()); }
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLGo(TEXT("SL.Go"), TEXT("SL.Go 300 -200 90: puts the lead there, looking that way"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr; APawn* P = PC ? PC->GetPawn() : nullptr; if (A.Num() < 3) return;
	if (P) { P->SetActorLocation(FVector(FCString::Atof(*A[0]), FCString::Atof(*A[1]), 115), false, nullptr, ETeleportType::TeleportPhysics); PC->SetControlRotation(FRotator(A.Num() > 3 ? FCString::Atof(*A[3]) : 0, FCString::Atof(*A[2]), 0)); }
	UE_LOG(LogTemp, Display, TEXT("SL Go: %s"), P ? *P->GetActorLocation().ToString() : TEXT("no lead yet"));
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLLamps(TEXT("SL.Lamps"), TEXT("Prints every lamp that is not green, and which belts and fans moved since the last time"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	static TMap<FString, float> Last; FString Out, Still; int32 Green = 0, Moved = 0, Chains = 0;
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		if (!It->ActorHasTag(TEXT("SLPart"))) continue; FString N; for (const FName& T : It->Tags) if (T != TEXT("SLPart") && T != TEXT("SL")) N = T.ToString();
		UPrimitiveComponent* C = Cast<UPrimitiveComponent>(It->GetRootComponent()); if (!C) continue; const FVector P = It->GetActorLocation(); const FString Id = FString::Printf(TEXT("%s@%.0f,%.0f"), *N, P.X, P.Y);
		auto Move = [&](float V) { Chains++; if (const float* L = Last.Find(Id)) { if (FMath::Abs(*L - V) > 1e-4f) Moved++; else Still += TEXT(" ") + Id; } Last.Add(Id, V); };
		if (N.StartsWith(TEXT("CeilingFan"))) Move(It->GetActorRotation().Yaw);
		for (int32 i = 0; i < C->GetNumMaterials(); i++) if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(C->GetMaterial(i)))
		{
			if (N.Contains(TEXT("Chain")) || N.Contains(TEXT("LaneBelt"))) { float V = 0; M->GetScalarParameterValue(FName(TEXT("ScrollU")), V); Move(V); break; }
			FLinearColor G; if (!M->GetVectorParameterValue(FName(TEXT("Glow")), G)) continue;
			const TCHAR* K = G.R > .9f && G.G < .3f ? TEXT("RED") : G.R > .9f && G.G > .5f ? TEXT("AMBER") : G.G > .7f ? TEXT("green") : G.B > .9f ? TEXT("BLUE") : nullptr;
			if (!K) continue; if (FCString::Strcmp(K, TEXT("green")) == 0) Green++; else Out += FString::Printf(TEXT(" %s %s;"), *Id.Replace(TEXT("StackLight_Lamp_"), TEXT("Stack_")), K);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("SL Lamps %s: green %d, others:%s"), A.Num() ? *A[0] : TEXT(""), Green, Out.IsEmpty() ? TEXT(" none") : *Out);
	UE_LOG(LogTemp, Display, TEXT("SL Moving %s: %d of %d belts and fans moved, still:%s"), A.Num() ? *A[0] : TEXT(""), Moved, Chains, *Still);
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLLeaker(TEXT("SL.Leaker"), TEXT("Runs the line, all else fixed, until a leaking bottle is on the belt"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	USLSim* Sim = USLSim::Get(W); if (!Sim) return; FSLState& S = Sim->S; SLShift::SetAutoFix(W, true); bool b = false; int32 n = 0;
	for (; n < 12000 && !b; n++) { S.Luck = 7; Sim->StepFor(.001f); if (S.T > 200) S.T = 100; b = S.Belt.ContainsByPredicate([](const FSLBottle& B) { return B.bLeaking && !B.bSmelly && B.S < 25; }); }
	S.Luck = 0; SLShift::SetAutoFix(W, false); UE_LOG(LogTemp, Display, TEXT("SL Leaker: %s after %d steps"), b ? TEXT("on the belt") : TEXT("none"), n);
}));

// What the line draws now, and any still bottle left standing near the line
static FAutoConsoleCommandWithWorldAndArgs CmdSLDrawn(TEXT("SL.Drawn"), TEXT("Counts the drawn bottles"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W)
{
	TArray<FVector4> Now; SLLineSpots(Now); int32 Left = 0;
	for (TActorIterator<AActor> It(W); It; ++It) for (UActorComponent* K : It->GetComponents()) if (UInstancedStaticMeshComponent* C = Cast<UInstancedStaticMeshComponent>(K))
	{
		if (!C->GetStaticMesh() || !C->GetStaticMesh()->GetName().Contains(TEXT("Jug_"))) continue;
		const bool bMine = It->ActorHasTag(TEXT("SLLine")); int32 On = 0; FTransform X;
		for (int32 i = 0; i < C->GetInstanceCount(); i++)
		{
			C->GetInstanceTransform(i, X, true); if (X.GetLocation().Z < -1000 || X.GetScale3D().X < .01) continue; On++;
			if (!bMine && C->GetStaticMesh()->GetName().Contains(TEXT("Body"))) for (const FVector4& P : Now) if (FVector::Dist(X.GetLocation(), FVector(P)) < 20) { Left++; break; }
		}
		UE_LOG(LogTemp, Display, TEXT("SL Drawn %s: %d of %d copies, %s"), *C->GetStaticMesh()->GetName(), On, C->GetInstanceCount(), bMine ? TEXT("by the line") : TEXT("still ones of the map"));
	}
	UE_LOG(LogTemp, Display, TEXT("SL Drawn: the line has %d bottles, %d still ones stand in the same place"), Now.Num(), Left);
}));
#endif
