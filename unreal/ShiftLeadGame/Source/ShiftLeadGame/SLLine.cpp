// Lane 1, the line. All numbers in metres and seconds at 1x; x and z are the floor, y is up (SLPos turns them into Unreal cm).
// sl_line_check.py is the same flow, function by function: change both together.
#include "SLLine.h"
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace SLLineNS
{
using St = ESLStation;

// ---------------------------------------------------------------- the belt: x, z, distance along it
struct FPt { double X, Z, S; };
static const FPt Pts[] = {
	{1,9,0},{-14.9,9,15.9},{-15.252,8.977,16.252},{-15.556,8.906,16.565},{-15.814,8.789,16.848},{-16.025,8.625,17.115},{-16.189,8.414,17.383},{-16.306,8.156,17.666},{-16.377,7.852,17.979},
	{-16.4,7.5,18.331},{-16.4,3,22.831},{-16.377,2.648,23.183},{-16.306,2.344,23.496},{-16.189,2.086,23.779},{-16.025,1.875,24.046},{-15.814,1.711,24.314},{-15.556,1.594,24.597},{-15.252,1.523,24.91},
	{-14.9,1.5,25.262},{-6.375,1.5,33.787},{-6.035,1.477,34.127},{-5.741,1.409,34.43},{-5.491,1.296,34.703},{-5.287,1.138,34.962},{-5.129,.934,35.22},{-5.016,.684,35.494},{-4.948,.39,35.796},
	{-4.925,.05,36.137},{-4.925,-2.85,39.037},{-4.948,-3.19,39.377},{-5.016,-3.484,39.68},{-5.129,-3.734,39.953},{-5.287,-3.937,40.212},{-5.491,-4.096,40.47},{-5.741,-4.209,40.744},{-6.035,-4.277,41.046},
	{-6.375,-4.3,41.387},{-16.375,-4.3,51.387},{-16.68,-4.32,51.692},{-16.944,-4.381,51.963},{-17.167,-4.483,52.208},{-17.35,-4.625,52.44},{-17.492,-4.808,52.672},{-17.594,-5.031,52.917},{-17.655,-5.295,53.188},
	{-17.675,-5.6,53.493},{-17.675,-11.4,59.293},{-17.658,-11.658,59.552},{-17.606,-11.881,59.781},{-17.52,-12.07,59.989},{-17.4,-12.225,60.185},{-17.245,-12.345,60.381},{-17.056,-12.431,60.588},{-16.833,-12.483,60.818},
	{-16.575,-12.5,61.076},{13.5,-12.5,91.151},{13.852,-12.477,91.503},{14.156,-12.406,91.816},{14.414,-12.289,92.099},{14.625,-12.125,92.367},{14.789,-11.914,92.634},{14.906,-11.656,92.917},{14.977,-11.352,93.23},
	{15,-11,93.582},{15,9,113.582}};
static const double Sections[16][2] = {{1.45,7.16},{7.16,12.871},{12.871,18.581},{18.581,24.65},{24.65,30.718},{30.718,36.787},{36.787,42.389},{42.389,47.991},{47.991,53.593},
	{59.193,63.201},{63.201,66.926},{66.926,70.651},{90.651,93.782},{99.382,102.932},{102.932,106.482},{106.482,112.132}};

constexpr double sDecap = 20.581, sSniff = 37.587, sLeak = 56.393, sVis = 65.501, sFill = 96.582, sCap = 101.082, sRej = 107.582, sLoad = 113.582;
constexpr double Gap = 1.2, TP = .33, DCP = .4;                 // spacing: loose bottles, inside a train, under the decapper claws
constexpr double S0 = .525, ML = .6, LW = .35;                  // robot lanes: half length, merge piece, lane 2 beside lane 1
constexpr double HL = 2.8, PT = .36, XO = .42, LeadIn = .64;    // leak tester / filler: half length, slot pitch, side belts, angled lead-in
constexpr double UPF = 1.3, DNF = 1.1, FillRate = 1.33, PaceK = .65 / 1.33;
constexpr double AccS = sLeak + HL, wIn = 70.651, wOut = 90.651, wStop = wIn - .2, wLen = 20, PickEnd = sLoad - S0 - ML;
constexpr double WashT = 8.1, WIdx = 1.4, WZP = .29, WOutV = 2.5, WCorner = .15, WLeadIn = .25;
constexpr int32 WRows = 20, WCols = 12, LaneMax = 6, SBin = 8;
constexpr double LaneStop = 2.505, LaneEye = .5, KickTime = .35, ScrapPerCap = .75 * PaceK, LaneTilt = .0559416, HeadClear = .32;
static const double Zone[4] = {.525, .175, -.175, -.525};
static const int32 WOrder[WCols] = {11, 0, 10, 1, 9, 2, 8, 3, 7, 4, 6, 5};   // which column the 1st, 2nd .. of a new row takes: far ones first, so nobody is crossed
static const double DecapT[8] = {0, .30, .15, .30, .25, .15, .25, 0};         // ESLDecapPhase order
static const double SlotT[2][6] = {{0, .55, .4, .4, 1.6, .4}, {0, .55, .4, .4, 12 / FillRate - 1.75, .4}};   // leak tester, filler; ESLSlotPhase order

static double Ez(double V) { V = FMath::Clamp(V, 0., 1.); return V * V * (3 - 2 * V); }
static double SlotZ(int32 K) { return (K - 5.5) * PT; }
constexpr double SEnd = 5.5 * PT + PT / 2;
static double WSlotX(int32 R) { return (R + .5) * wLen / (WRows + 1); }
static double WSlotZ(int32 J) { return (J - 5.5) * WZP; }
static int32 WSec(int32 R) { return FMath::Min(3, FMath::FloorToInt32((R + .5) / (WRows + 1) * 4)); }
static double LaneSpot(int32 K) { return FMath::Max(.05, LaneStop - .17 - .36 * K); }

struct FB                                   // a bottle and what the machine that holds it needs to know
{
	FSLBottle B;
	double S = 0, Mv = 0, Dw = 0, Ko = 0, Off = 0;     // belt: place, moved this step, sniffer dwell, sniffer kick 0..1, still sliding on from the side
	double Mz = 0, L = 0;                               // leak tester / filler: along the flow; 0 infeed .. 1 plate .. 2 outfeed
	double Wx = 0, Wz = 0, X0 = 0, Z0 = 0, Path = 0;    // washer
	double U = 0, V = 0;                                // robot lanes; reject lane
	int32 Tr = 0, Wj = 0;                               // train it rides in; washer column
	bool bDecapped = false, bHold = false, bSmellKick = false, bGone = false, bExit = false, bFresh = false;
};
using FBs = TArray<FB>;

struct FSlots { FBs In, Plate, New, Old, Out; ESLSlotPhase Ph = ESLSlotPhase::Wait; double Tm = 0; bool bTested = false, bInMv = false, bOutMv = false; };
struct FRow { FBs B; int32 Sec = -1; };
struct FSpill { FVector From = FVector::ZeroVector, To = FVector::ZeroVector; double F = 0, Yaw = 0; bool bTip = false; };

enum ELook : uint8 { LkClear, LkChem, LkRinse, LkRed, LkDirty, NumLooks };
struct FDrawn { int32 Id; FVector P; FVector Up; double Scale; uint8 Look; bool bCap; double Water; };

static FSLLineMotion Motion;
static const TArray<FDrawn>* Shown = nullptr;               // for tests

static FVector BeltXZ(double Dist, FVector* Dir = nullptr)       // x, height, z in metres
{
	int32 I = 0, Hi = UE_ARRAY_COUNT(Pts) - 2;
	while (I < Hi) { const int32 Mid = (I + Hi + 1) / 2; if (Pts[Mid].S <= Dist) I = Mid; else Hi = Mid - 1; }
	const FPt& A = Pts[I]; const FPt& C = Pts[I + 1]; const double F = FMath::Clamp((Dist - A.S) / (C.S - A.S), 0., 1.);
	if (Dir) *Dir = FVector(C.X - A.X, 0, C.Z - A.Z).GetSafeNormal();
	return FVector(A.X + (C.X - A.X) * F, 1.03, A.Z + (C.Z - A.Z) * F);
}
static FVector DropAt(double U, bool bLane2) { return FVector(1 - U, 1.03, 9 + (bLane2 ? LW * (1 - Ez((U - S0) / ML)) : 0)); }
static FVector PickAt(double U, bool bLane2) { return FVector(15 + (bLane2 ? LW * Ez((U + S0 + ML) / ML) : 0), 1.03, 9 + U); }
static FVector LaneAt(double V) { return FVector(14.55 - V * FMath::Cos(LaneTilt), 1.003 - V * FMath::Sin(LaneTilt), 3); }
static FVector Cm(const FVector& M) { return SLPos(M.X, M.Y, M.Z); }

class FSLLine : public ISLSystem
{
	TWeakObjectPtr<USLSim> Sim; TWeakObjectPtr<AActor> Actor;
	int32 NextId = 1, NextTr = 1, Published = 0; double Now = 0;
	FBs Belt, Drop[2], Pick, Lane, Back;                // Belt is kept front (most downstream) first
	FSlots Slot[2];                                     // 0 leak tester, 1 filler
	int32 DropTr = 0; double DropWait = 0, PickHold = 0;
	ESLDecapPhase DPh = ESLDecapPhase::Fill; double DTm = 0; TArray<int32> DSet; bool DCaps[3] = {};
	enum class EW : uint8 { Dwell, Index, Ready, Wait };
	EW WPh = EW::Ready; double WTm = 0, WLongest = 0; TArray<FRow> Rows; FBs WLoad, WOutB; int32 WTr = 0; const TCHAR* Why = TEXT("");
	double Kick = 0, WheelT = 0; bool bRejFix = false, bRejDone = false; FSLFix RejFix;      // bRejDone: capped, the close-up only still shows its result
	TArray<FSpill> Spill;
	bool bRobots = false; double LastFeed = -99, LastTake = -99;           // stand-in for lane 2
	bool bWasVisTrip = false;
	TArray<FDrawn> Cur; TMap<int32, FVector> Prev; double Ahead = 0; int32 Steps = 0;
	UInstancedStaticMeshComponent* Body[NumLooks] = {}; UInstancedStaticMeshComponent* CapMesh = nullptr; UInstancedStaticMeshComponent* Water = nullptr;    // owned by Actor

	// ------------------------------------------------------------ small helpers
	static bool Stopped(const FSLState& S, St K)
	{
		const ESLMachState M = S.M[(int32)K].State;
		return ((M == ESLMachState::Trip || M == ESLMachState::Jam) && K != St::Reject) || (K == St::Fill && S.M[(int32)St::Reject].State == ESLMachState::Trip);
	}
	void Say(const TCHAR* Text) { if (Sim.IsValid()) Sim->OnLog.Broadcast(FString(Text)); }
	void Trip(FSLState& S, St K, const TCHAR* Text)     // lane 3 sees the change and rings the bell
	{
		FSLMachine& M = S.Mach(K); if (M.State != ESLMachState::Ok) return;
		M.State = ESLMachState::Trip; M.bHard = false; M.bLeakMode = false; Say(Text);
	}
	static void SetOk(FSLMachine& M) { M.State = ESLMachState::Ok; M.bHard = M.bLeakMode = false; M.JamHits = 0; M.Held.Reset(); M.BadSlots.Reset(); }
	FB Make() { FB B; B.B.Id = NextId++; return B; }
	static double Ramp(const FSLState& S, double Per) { return 1 + Per * FMath::Clamp(S.Shift - 1, 0, 8); }
	double RoomAt(double At) const { double R = 9; for (const FB& Q : Belt) if (Q.S >= At - .025) R = FMath::Min(R, Q.S - At); return R; }     // free belt after a machine's exit
	void Insert(FB B) { B.bGone = false; int32 I = Belt.Num(); while (I > 0 && Belt[I - 1].S < B.S) --I; Belt.Insert(MoveTemp(B), I); }
	const FB* OnBelt(int32 Id) const { return Belt.FindByPredicate([Id](const FB& B) { return B.B.Id == Id; }); }

	// ------------------------------------------------------------ unload side
	void TakeDrop(FSLState& S, const TArray<FSLBottle>& Set)       // the 8 just set down get an id and their faults
	{
		Drop[0].Reset(); Drop[1].Reset(); DropTr = NextTr++; DropWait = -.4;
		for (int32 K = 0; K < FMath::Min(Set.Num(), 8); ++K)
		{
			FB B = Make(); const int32 Id = B.B.Id; B.B = Set[K]; B.B.Id = Id; B.B.S = 0;
			const double M = (S.BatchLeft > 0 ? 3 : 1) * S.Luck;
			B.B.bOldCap = FMath::FRand() < .85f;
			B.B.bSmelly = FMath::FRand() < .06 * PaceK * M;
			B.B.bLeaking = FMath::FRand() < .004 * PaceK * M;
			B.B.bDirty = S.BatchLeft > 0 && FMath::FRand() < .03 * S.Luck;
			if (S.bDirtyNext) { B.B.bDirty = true; S.bDirtyNext = false; }
			if (S.BatchLeft > 0) --S.BatchLeft;
			B.U = Zone[K % 4]; Drop[K / 4].Add(MoveTemp(B));
		}
	}
	void StepDrop(FSLState& S, double Dt, double V)
	{
		Motion.bDropLane[0] = Motion.bDropLane[1] = false;
		if (Stopped(S, St::Unload) || (Drop[0].IsEmpty() && Drop[1].IsEmpty())) return;
		DropWait += Dt; if (DropWait < 0) return;
		const int32 L = Drop[0].Num() ? 0 : 1; FBs& Ln = Drop[L]; const double End = L ? S0 + ML : S0;
		double Go = V * UPF * Dt;
		if (Belt.Num()) Go = FMath::Min(Go, Belt.Last().S - (Belt.Last().Tr == DropTr ? TP : Gap) - Ln[0].U);
		if (Go <= 0) return;
		Motion.bDropLane[L] = true;
		for (FB& B : Ln) B.U += Go;
		while (Ln.Num() && Ln[0].U >= End) { FB B = Ln[0]; Ln.RemoveAt(0); B.S = B.U; B.Tr = DropTr; B.Mv = Go; Insert(MoveTemp(B)); }
	}

	// ------------------------------------------------------------ decapper
	void StepDecap(FSLState& S, double Dt)
	{
		if (Stopped(S, St::Decap)) return;
		if (DPh == ESLDecapPhase::Fill)
		{
			int32 Ids[3] = {}; bool Old[3] = {}; int32 N = 0;
			for (int32 K = 0; K < 3; ++K)
			{
				const double W = sDecap + DCP * (1 - K);
				for (const FB& B : Belt) if (!B.bDecapped && FMath::Abs(B.S - W) < .0025 && B.Mv <= 5e-6) { Ids[K] = B.B.Id; Old[K] = B.B.bOldCap; ++N; break; }
			}
			if (!Ids[0]) return;
			bool bComing = false;
			for (const FB& B : Belt) if (!B.bDecapped && B.S < sDecap + DCP && B.S > sDecap - DCP - 2 && B.B.Id != Ids[0] && B.B.Id != Ids[1] && B.B.Id != Ids[2]) { bComing = true; break; }
			if (N == 3 || !bComing) { DPh = ESLDecapPhase::Down; DTm = 0; DSet.Reset(); for (int32 K = 0; K < 3; ++K) { DCaps[K] = Old[K]; if (Ids[K]) DSet.Add(Ids[K]); } }
			return;
		}
		if (DPh == ESLDecapPhase::Out)
		{
			for (int32 Id : DSet) { const FB* B = OnBelt(Id); if (B && B->S <= sDecap + DCP + TP) return; }
			DPh = ESLDecapPhase::Fill; DSet.Reset(); DCaps[0] = DCaps[1] = DCaps[2] = false; return;
		}
		DTm += Dt; if (DTm < DecapT[(int32)DPh]) return;
		if (DPh == ESLDecapPhase::Grip) { for (FB& B : Belt) if (DSet.Contains(B.B.Id)) B.B.bOldCap = false; }
		if (DPh == ESLDecapPhase::Up) { for (FB& B : Belt) if (DSet.Contains(B.B.Id)) B.bDecapped = true; }
		if (DPh == ESLDecapPhase::Side)
		{
			const float Was = S.ScrapBin; S.ScrapBin += float(ScrapPerCap * ((DCaps[0] ? 1 : 0) + (DCaps[1] ? 1 : 0) + (DCaps[2] ? 1 : 0)));
			if (Was <= 100 && S.ScrapBin > 100) Say(TEXT("Decapper Scrap Bins Are Overflowing Onto The Floor! Empty Them Before Somebody Notices."));
		}
		DTm -= DecapT[(int32)DPh]; DPh = (ESLDecapPhase)((int32)DPh + 1);
	}

	// ------------------------------------------------------------ leak tester and filler
	bool SlotTake(const FSLState& S, int32 M, const FB& B, double U)
	{
		FSlots& Q = Slot[M]; if (Stopped(S, M ? St::Fill : St::Leak) || Q.In.Num() >= 12) return false;
		const double Z = FMath::Min(-HL + U, Q.In.Num() ? Q.In.Last().Mz - PT : 9.); if (Z < -HL - 1e-6) return false;
		FB& N = Q.In.Add_GetRef(B); N.Mz = Z; N.L = 0; N.bFresh = true; N.Mv = 0; N.bGone = false; return true;
	}
	void StepSlots(FSLState& S, int32 M, double Dt, double Vm, double Sp)
	{
		FSlots& Q = Slot[M]; Q.bInMv = Q.bOutMv = false; const St K = M ? St::Fill : St::Leak;
		if (Stopped(S, K)) return;
		const double* Len = SlotT[M];
		double Lim = Q.Ph == ESLSlotPhase::Push || Q.Ph == ESLSlotPhase::Ret ? SlotZ(0) - PT : SlotZ(11);      // the pusher is across the infeed
		for (FB& B : Q.In) { const double Z = FMath::Max(B.Mz, FMath::Min(B.Mz + (B.bFresh ? 0 : Vm * Dt), Lim)); if (Z > B.Mz + 1e-6) Q.bInMv = true; B.Mz = Z; B.bFresh = false; Lim = Z - PT; }
		Q.Tm += Dt * Sp;                                          // what is left over of a phase goes to the next, so a cycle is exactly as long as it should be
		if (Q.Ph == ESLSlotPhase::Up && Q.Tm >= Len[5]) { Q.Ph = ESLSlotPhase::Wait; Q.Tm -= Len[5]; }
		if (Q.Ph == ESLSlotPhase::Wait)
		{
			bool bGo = Q.In.Num() >= 12 && (Q.Plate.IsEmpty() || Q.bTested);
			for (int32 I = 0; bGo && I < 12; ++I) bGo = Q.In[I].Mz >= SlotZ(11 - I) - .002;
			for (const FB& B : Q.Out) bGo = bGo && B.Mz > SEnd + .02;
			if (bGo)
			{
				Q.New.Reset(); Q.New.Append(Q.In.GetData(), 12); Q.In.RemoveAt(0, 12);
				Q.Old = MoveTemp(Q.Plate); Q.Plate.Reset(); if (M) for (FB& B : Q.Old) B.B.bFull = true;
				Q.Ph = ESLSlotPhase::Push; Q.Tm = FMath::Min(Q.Tm, Dt * Sp);
			}
		}
		else if (Q.Ph == ESLSlotPhase::Push)
		{
			const double F = FMath::Min(1., Q.Tm / Len[1]), E = Ez(F);
			for (FB& B : Q.New) B.L = E;
			for (FB& B : Q.Old) B.L = 1 + E;
			if (F >= 1)
			{
				Q.Plate.Reset(); for (int32 I = Q.New.Num() - 1; I >= 0; --I) Q.Plate.Add(Q.New[I]);      // Plate[k] stands on slot k
				const int32 Train = NextTr++; for (FB& B : Q.Old) { B.Tr = Train; Q.Out.Add(B); }
				Q.Out.StableSort([](const FB& X, const FB& Y) { return X.Mz > Y.Mz; });
				Q.New.Reset(); Q.Old.Reset(); Q.bTested = false; Q.Ph = ESLSlotPhase::Ret; Q.Tm -= Len[1];
			}
		}
		else if (Q.Ph != ESLSlotPhase::Up && Q.Tm >= Len[(int32)Q.Ph])
		{
			if (Q.Ph == ESLSlotPhase::Test)
			{
				Q.bTested = true;
				if (!M && Q.Plate.ContainsByPredicate([](const FB& B) { return B.B.bLeaking; }))
				{
					Trip(S, K, TEXT("Leak Tester Found A Leaker. Line Stopped: Pull It Out By Hand.")); S.Mach(K).bLeakMode = true;
				}
			}
			Q.Tm -= Len[(int32)Q.Ph]; Q.Ph = (ESLSlotPhase)((int32)Q.Ph + 1);
		}
		const double Exit = (M ? sFill : sLeak) + HL; Lim = HL + FMath::Min(0., RoomAt(Exit) - TP);
		for (FB& B : Q.Out) { const double Z = FMath::Max(B.Mz, FMath::Min(B.Mz + Vm * Dt, Lim)); if (Z > B.Mz + 1e-6) Q.bOutMv = true; B.Mz = Z; Lim = Z - PT; }
		if (Q.Out.Num() && Q.Out[0].Mz >= HL - 1e-4) { FB B = Q.Out[0]; Q.Out.RemoveAt(0); B.S = Exit; B.Mv = 0; Insert(MoveTemp(B)); }
	}

	// ------------------------------------------------------------ washer
	void StepWasher(FSLState& S, double Dt, double Sp)
	{
		FSLMachine& Mc = S.Mach(St::Chem); Motion.bWashOutMoving = false;
		if (Mc.State != ESLMachState::Ok)
		{
			if (S.ChemTank > 0 && S.RinseTank > 0) { SetOk(Mc); Say(TEXT("Washer Dosed. It Starts Up Again.")); }
			else { Why = TEXT("Chemical Tank Empty: Dose It To Restart"); return; }
		}
		WTm += Dt * Sp;
		if (WPh == EW::Index)
		{
			const double F = FMath::Min(1., WTm / WIdx), Inside = Ez(F / .6), Train = Ez((F - WLeadIn) / (1 - WLeadIn)) * WLongest;
			for (int32 R = 0; R < Rows.Num(); ++R) for (FB& B : Rows[R].B) B.Wx = WSlotX(R) + Inside * wLen / (WRows + 1);      // the rows inside move on first
			for (FB& B : WLoad)                                                                                                   // then the 12 come in, in single file, and fan out
			{
				const double D = FMath::Min(Train, B.Path), C = WCorner - B.X0;
				if (D <= C) { B.Wx = B.X0 + D; B.Wz = 0; }
				else { const double Part = (D - C) / (B.Path - C); B.Wx = WCorner + (WSlotX(0) - WCorner) * Part; B.Wz = WSlotZ(B.Wj) * Part; }
			}
			if (F >= 1)
			{
				FRow Done = MoveTemp(Rows.Last()); Rows.Pop();
				FRow First; First.B = MoveTemp(WLoad); WLoad.Reset(); Rows.Insert(MoveTemp(First), 0);
				if (Done.B.Num()) { WOutB = MoveTemp(Done.B); WTr = NextTr++; }
				const double Use = .3 * 1.4 / 1.33 * (1 - .2 * S.Up[(int32)ESLUpgrade::ChemTank]) * Ramp(S, .06);
				for (int32 R = 0; R < Rows.Num(); ++R)                          // a row entering a section uses that section's chemical
					while (Rows[R].B.Num() && Rows[R].Sec < WSec(R))
					{
						const int32 Sec = ++Rows[R].Sec; const float Used = float(Use * Rows[R].B.Num());
						if (Sec == 1) S.ChemTank = FMath::Max(0.f, S.ChemTank - Used);
						if (Sec == 2) S.RinseTank = FMath::Max(0.f, S.RinseTank - Used);
					}
				if (S.ChemTank <= 0 || S.RinseTank <= 0)
					Trip(S, St::Chem, S.ChemTank <= 0 ? TEXT("The Chemical Wash Tank Ran Empty! The Washer Stopped. Dose It To Restart.") : TEXT("The Chemical Rinse Tank Ran Empty! The Washer Stopped. Dose It To Restart."));
				WPh = EW::Dwell; WTm -= WIdx;
			}
		}
		else if (WPh == EW::Dwell && WTm >= WashT - WIdx) { WPh = EW::Ready; WTm -= WashT - WIdx; }
		if (WPh == EW::Ready || WPh == EW::Wait)
		{
			TArray<int32> Front; bool bEye = false;                            // the 12 standing at the door, and the photo eye 17 bottles back
			for (int32 I = 0; I < Belt.Num(); ++I)
			{
				const FB& B = Belt[I]; if (B.Mv > 5e-6) continue;
				if (B.S >= wStop - (WCols - .5) * TP && B.S <= wStop + .0005 && !B.bHold) Front.Add(I);
				if (FMath::Abs(B.S - (wStop - 17 * TP)) < TP * .55) bEye = true;
			}
			const bool bFull = Front.Num() >= WCols && Belt[Front[0]].S >= wStop - .025 && bEye;
			Why = WOutB.Num() ? TEXT("Outfeed Full: Filler Busy") : !bFull ? TEXT("Infeed Eye Clear: Not Enough Bottles Queued") : TEXT("");
			if (*Why) WPh = EW::Wait;
			else
			{
				WLoad.Reset(); WLongest = 0;
				for (int32 J = 0; J < WCols; ++J)
				{
					FB& N = WLoad.Add_GetRef(Belt[Front[J]]); Belt[Front[J]].bGone = true;
					N.Wj = WOrder[J]; N.Wx = N.X0 = N.S - wIn; N.Wz = 0; N.Mv = 0;
					N.Path = WCorner - N.X0 + FMath::Sqrt(FMath::Square(WSlotX(0) - WCorner) + FMath::Square(WSlotZ(N.Wj))); WLongest = FMath::Max(WLongest, N.Path);
				}
				Belt.RemoveAll([](const FB& B) { return B.bGone; });
				WPh = EW::Index; WTm = FMath::Min(WTm, Dt * Sp);
			}
		}
		if (WOutB.IsEmpty()) return;
		// discharge table: the innermost bottle rolls out to the exit lane while the others close in behind it
		const double V = WOutV * Sp * Dt; Motion.bWashOutMoving = true;
		int32 Ex = WOutB.IndexOfByPredicate([](const FB& B) { return B.bExit; }); const bool bHadExit = Ex != INDEX_NONE;
		if (bHadExit)
		{
			FB& E = WOutB[Ex];
			E.Wx = FMath::Max(E.Wx, FMath::Min(wLen + FMath::Min(0., RoomAt(wOut) - TP), E.Wx + V)); E.Wz = E.Z0 * (1 - (E.Wx - E.X0) / (wLen - E.X0));
			if (E.Wx >= wLen - 1e-4) { FB B = E; WOutB.RemoveAt(Ex); Ex = INDEX_NONE; B.bExit = false; B.S = wOut; B.Mv = 0; B.Tr = WTr; Insert(MoveTemp(B)); }
		}
		TArray<int32> Half[2];
		for (int32 I = 0; I < WOutB.Num(); ++I) if (!WOutB[I].bExit) Half[WOutB[I].Wz >= 0 ? 1 : 0].Add(I);
		for (TArray<int32>& A : Half) A.Sort([this](int32 X, int32 Y) { return FMath::Abs(WOutB[X].Wz) < FMath::Abs(WOutB[Y].Wz); });
		const int32 Nx = Half[0].IsEmpty() ? 1 : Half[1].IsEmpty() ? 0 : FMath::Abs(WOutB[Half[0][0]].Wz) <= FMath::Abs(WOutB[Half[1][0]].Wz) ? 0 : 1;
		if (Ex == INDEX_NONE || WOutB[Ex].Wx - WOutB[Ex].X0 > .25)
			for (int32 K = 0; K < 2; ++K)
			{
				double Lim = WZP / 2;
				for (int32 I : Half[K]) { const double A = FMath::Max(Lim, FMath::Abs(WOutB[I].Wz) - V); WOutB[I].Wz = K ? A : -A; Lim = A + WZP; }
			}
		if (!bHadExit && Half[Nx].Num()) { FB& B = WOutB[Half[Nx][0]]; if (FMath::Abs(B.Wz) < WZP / 2 + .003) { B.bExit = true; B.X0 = B.Wx; B.Z0 = B.Wz; } }
	}

	// ------------------------------------------------------------ reject lane
	bool RejectGate(const FSLState& S) const { return Back.Num() || bRejFix || (S.M[(int32)St::Reject].bCloseUp && !bRejDone); }        // holds the belt half a metre before the kicker
	void StepReject(FSLState& S, double Dt)
	{
		FSLMachine& M = S.Mach(St::Reject); Kick = FMath::Max(0., Kick - Dt);
		for (int32 K = 0; K < Lane.Num(); ++K) Lane[K].V = FMath::Min(LaneSpot(K), Lane[K].V + 1.8 * Dt);
		if (bRejFix && Kick <= 0 && !Belt.ContainsByPredicate([](const FB& B) { return B.S > sRej - .5 + 1e-6 && B.S < sRej; })) { bRejFix = false; ApplyRejectFix(S); }
		if (M.State == ESLMachState::Ok && !bRejFix)
			for (int32 K = 0; K < Lane.Num(); ++K) if (Lane[K].V >= LaneSpot(K) - 1e-3 && FMath::Abs(Lane[K].V - LaneEye) < .17)
				{ Trip(S, St::Reject, TEXT("Reject Lane Backed Up To Its Photo Eye. Filler Stopped: Cap Those Bottles And Push Them Back.")); break; }
		// capped ones go back up the lane, the nearest first, and slide onto the belt one at a time
		double Lim = 0; for (FB& B : Back) { B.V = FMath::Max(Lim, B.V - 1.8 * Dt); Lim = B.V + .36; }
		if (Back.Num() && Back[0].V <= 1e-6 && !Belt.ContainsByPredicate([](const FB& B) { return B.S > sRej - .45 && B.S < sRej + .39; }))
		{ FB B = Back[0]; Back.RemoveAt(0); B.S = sRej + .05; B.Off = .45; B.Mv = 0; B.Tr = 0; Insert(MoveTemp(B)); }
		for (FSpill& P : Spill) P.F = FMath::Min(1., P.F + Dt / .8);
	}
	void ApplyRejectFix(FSLState& S)
	{
		const int32 Was = Lane.Num(); Lane.RemoveAll([this](const FB& B) { return RejFix.PulledIds.Contains(B.B.Id); }); S.Tote += Was - Lane.Num(); S.Rejected += Was - Lane.Num();
		// CappedIds is always the whole lane; one that rolled in after the look is capped with the rest, or it would block the way back
		while (Lane.Num()) { Lane.Last().B.bCapped = true; Back.Add(Lane.Last()); Lane.Pop(); }
		SetOk(S.Mach(St::Reject)); bRejDone = true;
	}
	void SpillOne(FSLState& S)
	{
		FSpill P; P.From = LaneAt(.2); P.bTip = FMath::FRand() < .55f; P.Yaw = FMath::FRand() * 2 * UE_DOUBLE_PI;
		for (int32 K = 0; K < 16; ++K)
		{
			const double Along = LaneStop - .7 + FMath::FRand() * 2.1;
			const double Across = Along < LaneStop + .45 ? (FMath::RandBool() ? 1 : -1) * (1.05 + FMath::FRand() * .6) : (FMath::FRand() * 2 - 1) * 1.1;
			P.To = FVector(14.55 - Along, 0, 3 + Across);
			const bool bTote = FMath::Abs(P.To.X - 12.653) < .89 && FMath::Abs(P.To.Z - 4.65) < .89;
			if (!bTote && !Spill.ContainsByPredicate([&P](const FSpill& Q) { return FVector::Dist(Q.To, P.To) < .36; })) break;
		}
		Spill.Add(P);
		if (++S.Spilled == 1) { Say(TEXT("Reject Lane Is Full: Bottles Are Spilling Onto The Floor! Cap The Lane And Pick Them Up.")); if (Sim.IsValid()) Sim->OnSound.Broadcast(ESLSound::Bad); }
	}

	// ------------------------------------------------------------ what a station does to a bottle passing it on the belt
	void Process(FSLState& S, St K, FB& B)
	{
		FSLMachine& M = S.Mach(K);
		if (K == St::Sniff && B.B.bSmelly)
		{
			if (M.State == ESLMachState::Drift) B.B.Defect = ESLDefect::Smell;
			else
			{
				B.bSmellKick = true;
				if (FMath::FRand() < .06 * S.Luck) { M.State = ESLMachState::Drift; Say(TEXT("Sniffer Has Memory Effect After A Nasty Bottle. Purge It Or Contaminated Bottles Slip Through.")); }
			}
		}
		if (K == St::Visual)
		{
			if (!B.B.bInspected && (B.B.bDirty || B.B.Defect == ESLDefect::Smell) && M.State == ESLMachState::Ok) { B.bHold = true; Trip(S, K, TEXT("Visual Window Tripped. Line Stopped: Go Check The Bottles.")); }
			else B.B.bInspected = true;
		}
		if (K == St::Cap && !B.B.bCapped)
		{
			bool bMiss = S.CapHopper <= 0;
			if (!bMiss && S.CapMissLeft > 0) { --S.CapMissLeft; bMiss = true; }
			if (!bMiss) bMiss = FMath::FRand() < .02 * PaceK * Ramp(S, .25) * (S.bOvertime ? 1.3 : 1) * S.Luck;
			if (!bMiss)
			{
				const double Use = 100 / (FillRate * 135 * .85) * (1 - .2 * S.Up[(int32)ESLUpgrade::CapFeeder]) * (S.Up[(int32)ESLUpgrade::BigHopper] ? .5 : 1) * Ramp(S, .06);
				S.CapHopper = FMath::Max(0.f, S.CapHopper - (float)Use); B.B.bCapped = true; ++Motion.CapsPut; WheelT = .25;
				if (S.CapHopper <= 0) Say(TEXT("Cap Hopper Is Empty! Every Bottle Now Goes To The Reject Lane. Load Caps Fast."));
			}
		}
		if (K == St::Reject && !B.B.bCapped)
		{
			B.bGone = true; Kick = KickTime;
			if (Lane.Num() + Back.Num() >= LaneMax) SpillOne(S); else { FB& N = Lane.Add_GetRef(B); N.V = -.45; N.bGone = false; }
		}
	}

	// ------------------------------------------------------------ the belt
	void StepBelt(FSLState& S, double Dt, double V)
	{
		const bool bPickFull = Pick.Num() >= 8 || PickHold > 0 || Stopped(S, St::Load); const double Sp = S.Speed, dF = sDecap + DCP;
		Motion.bPickLane[0] = Motion.bPickLane[1] = false;
		for (int32 K = 0; K < Pick.Num(); ++K) { const double U = FMath::Min(Zone[K % 4], Pick[K].U + V * DNF * Dt); if (U > Pick[K].U) Motion.bPickLane[K / 4] = true; Pick[K].U = U; }
		const bool bDecapHalt = Stopped(S, St::Decap), bSample = S.Mach(St::Sniff).Purge <= 0 && !Stopped(S, St::Sniff), bGate = RejectGate(S);
		static const St PostSt[4] = {St::Sniff, St::Visual, St::Cap, St::Reject}; static const double PostS[4] = {sSniff, sVis, sCap, sRej};
		const bool bTail = WLoad.Num() && WLoad.Last().Wx < TP; const double Tail = bTail ? wIn + WLoad.Last().Wx : 0;
		double Front = 1e9; int32 FrontTr = 0;
		for (FB& B : Belt)
		{
			if (bTail && B.S <= wStop + .01 && Front > Tail) { Front = Tail; FrontTr = 0; }                                       // the row being pushed into the washer
			if (B.S < sRej && Front > sRej && Lane.Num() && Lane.Last().V < -.1) { Front = sRej; FrontTr = B.Tr; }                // one is still being kicked off the belt
			double Space = (B.Tr && B.Tr == FrontTr) || B.S >= AccS ? TP : Gap;
			if (!B.bDecapped && Front <= dF + .0005 && Front >= sDecap - DCP - .0005) Space = DCP;
			const double Zf = B.S < sFill - HL ? UPF : B.S >= sFill + HL - .025 ? DNF : 1;
			double To = FMath::Min(B.S + V * Zf * Dt, Front - Space);
			if (B.bHold) To = B.S;
			if (B.Dw > 0) { B.Dw -= Dt * Sp * UPF; To = B.S; }
			else if (bSample && B.S < sSniff && To >= sSniff) { To = sSniff; B.Dw = .3; }
			if (B.bSmellKick)
			{
				const double Pk = sSniff + .7; const bool bStart = B.Ko <= 0 && B.S <= Pk && To >= Pk;
				if (bStart) To = Pk; else if (B.Ko > 0) To = B.S;
				if (bStart || B.Ko > 0)
				{
					B.Ko += Dt * Sp * UPF / .45;
					if (B.Ko >= 1) { B.bGone = true; ++S.Rejected; if (++S.SnifferBin == SBin + 1) Say(TEXT("Sniffer Reject Bin Is Overflowing Onto The Floor! Empty It Before Somebody Notices.")); }
				}
			}
			if (!B.bDecapped && B.S <= dF + .0005 && To > dF) To = dF;                       // the front stop of the decapper
			if (B.S <= wStop + .0005 && To > wStop) To = wStop;                              // the washer door
			if (bDecapHalt && B.S >= sDecap - DCP - .025 && B.S <= dF + 2 * DCP) To = B.S;
			for (int32 K = 0; K < 3; ++K) if (Stopped(S, PostSt[K]) && B.S <= PostS[K] - .05 && To > PostS[K] - .05) To = PostS[K] - .05;
			if (bGate && B.S <= sRej - .5 && To > sRej - .5) To = sRej - .5;
			if (B.S < sRej && To >= sRej && !B.B.bCapped && Kick > 0) To = sRej - .01;       // the kicker is still out
			bool bTook = false;
			for (int32 M = 0; M < 2 && !bTook; ++M)
			{
				const double Door = (M ? sFill : sLeak) - HL;
				if (B.S < Door && Slot[M].In.Num()) To = FMath::Min(To, FMath::Max(B.S, Door + Slot[M].In.Last().Mz + HL - PT));   // one place behind the last one inside
				if (B.S < Door && To >= Door) { if (SlotTake(S, M, B, To - Door)) bTook = true; else To = Door - .0005; }
			}
			if (bTook) { B.bGone = true; B.Mv = 0; continue; }
			if (B.Off > 0) B.Off = FMath::Max(0., B.Off - 1.6 * Dt * Sp);
			if ((bPickFull || Pick.Num() >= 8) && To > PickEnd - .0005) To = PickEnd - .0005;
			To = FMath::Max(To, B.S);
			for (int32 K = 0; K < 4; ++K) if (!B.bGone && B.S < PostS[K] && To >= PostS[K]) Process(S, PostSt[K], B);
			if (!B.bGone && To >= PickEnd && !bPickFull && Pick.Num() < 8)
			{
				if (!B.B.bCapped && B.B.Defect == ESLDefect::None) B.B.Defect = ESLDefect::Uncapped;
				FB& N = Pick.Add_GetRef(B); N.U = To - PickEnd - (S0 + ML); N.S = To; B.bGone = true;
				if (B.B.Defect == ESLDefect::None) ++S.Racked;
				else
				{
					static const TCHAR* Cause[6] = {TEXT(""), TEXT("Smelly Bottle"), TEXT("Leaker"), TEXT("Weak Wash"), TEXT("Dirty Bottle"), TEXT("No Cap")}; const int32 C = (int32)B.B.Defect;
					++S.Defects; if (++S.DefectBy[C] == 1) Say(*(FString(TEXT("Defect Racked: ")) + Cause[C] + TEXT(".")));
				}
			}
			B.Mv = To - B.S; B.S = To; if (B.bGone) continue;
			Front = B.S; FrontTr = B.Tr;
		}
		Belt.RemoveAll([](const FB& B) { return B.bGone; });
	}

	// ------------------------------------------------------------ what the close-ups did
	void ApplyFixes(FSLState& S)
	{
		for (int32 I = 0; I < S.Fixes.Num();)
		{
			const FSLFix F = S.Fixes[I];
			if (F.Motor >= 0 || F.Station < St::Decap || F.Station > St::Reject) { ++I; continue; }
			S.Fixes.RemoveAt(I); FSLMachine& M = S.Mach(F.Station);
			switch (F.Station)
			{
			case St::Decap: S.ScrapBin += float(ScrapPerCap * F.CapsPulled); SetOk(M); break;
			case St::Sniff: if (M.State == ESLMachState::Drift) { if (M.Purge <= 0) M.Purge = 3; } else SetOk(M); break;
			case St::Leak:
				for (int32 K = Slot[0].Plate.Num() - 1; K >= 0; --K)
				{
					FB& B = Slot[0].Plate[K];
					if (F.PulledIds.Contains(B.B.Id)) { if (B.B.bLeaking) ++S.Rejected; else ++S.WrongPulls; ++S.Tote; Slot[0].Plate.RemoveAt(K); }
					else if (B.B.bLeaking && M.bLeakMode) B.B.Defect = ESLDefect::Leak;
				}
				SetOk(M); break;
			case St::Visual:
				for (const FSLBottle& H : M.Held)
				{
					const int32 At = Belt.IndexOfByPredicate([&H](const FB& Q) { return Q.B.Id == H.Id; }); if (At == INDEX_NONE) continue;
					FSLBottle& B = Belt[At].B; const bool bBad = B.bDirty || B.bSmelly || B.Defect != ESLDefect::None;
					if (F.PulledIds.Contains(H.Id)) { if (bBad) ++S.Rejected; else ++S.WrongPulls; ++S.Tote; Belt.RemoveAt(At); continue; }
					B.bInspected = true; if (B.bDirty && B.Defect == ESLDefect::None) B.Defect = ESLDefect::Dirt;
				}
				for (FB& B : Belt) B.bHold = false;
				SetOk(M); break;
			case St::Pre: case St::Chem: case St::Rinse: case St::Ozone:
				if (F.bDoseChem) S.ChemTank = 100;
				if (F.bDoseRinse) S.RinseTank = 100;
				break;                                                         // StepWasher starts it again once both tanks have something
			case St::Reject: RejFix = F; bRejFix = true; break;
			default: SetOk(M); break;
			}
		}
	}
	void TakenByOthers(FSLState& S)                               // between two steps: a red bottle grabbed off the belt, spilled ones picked up (lane 3)
	{
		if (S.Belt.Num() < Published)
		{
			TSet<int32> Still; for (const FSLBottle& B : S.Belt) Still.Add(B.Id);
			Belt.RemoveAll([&Still](const FB& B) { return !Still.Contains(B.B.Id); });
		}
		while (Spill.Num() > FMath::Max(0, S.Spilled)) Spill.RemoveAt(0);
	}

	// ------------------------------------------------------------ what the others read
	void FillHeld(FSLState& S)
	{
		FSLMachine& Vis = S.Mach(St::Visual);
		if (Vis.State == ESLMachState::Trip && !Vis.bCloseUp)
		{
			if (!Belt.ContainsByPredicate([](const FB& B) { return B.bHold; }))            // a false alarm: hold the bottle nearest the window
				for (FB& B : Belt) if (B.S <= sVis + .1 && B.S > sVis - 1.8) { B.bHold = true; break; }
			Vis.Held.Reset();
			for (const FB& B : Belt) if (B.bHold) Vis.Held.Add(B.B);
			for (const FB& B : Belt) if (!B.bHold && B.S <= sVis + .1 && B.S > sVis - 3.12 && Vis.Held.Num() < 3) Vis.Held.Add(B.B);
		}
		else if (Vis.State == ESLMachState::Ok) { Vis.Held.Reset(); if (bWasVisTrip) for (FB& B : Belt) B.bHold = false; }
		bWasVisTrip = Vis.State == ESLMachState::Trip;
		for (int32 M = 0; M < 2; ++M)
		{
			FSLMachine& Mc = S.Mach(M ? St::Fill : St::Leak); if (Mc.bCloseUp) continue;
			Mc.Held.Reset(); Mc.BadSlots.Reset(); if (Mc.State != ESLMachState::Trip) continue;
			if (Slot[M].Plate.Num()) { for (const FB& B : Slot[M].Plate) { if (Mc.bLeakMode && B.B.bLeaking) Mc.BadSlots.Add(Mc.Held.Num()); Mc.Held.Add(B.B); } }
			else for (int32 K = Slot[M].New.Num() - 1; K >= 0; --K) Mc.Held.Add(Slot[M].New[K].B);
		}
		FSLMachine& Rj = S.Mach(St::Reject); if (!Rj.bCloseUp) bRejDone = false;
		Rj.Held.Reset(); for (const FB& B : Lane) Rj.Held.Add(B.B);      // also during the close-up: it works on a copy and counts late arrivals here
	}
	void Lamps(FSLState& S)
	{
		auto Set = [&S](St K, bool bAmber) { FSLMachine& M = S.Mach(K); M.Lamp = M.State == ESLMachState::Trip || M.State == ESLMachState::Jam ? ESLLamp::Red : bAmber || M.State == ESLMachState::Drift ? ESLLamp::Amber : ESLLamp::Green; };
		Set(St::Decap, S.ScrapBin >= 60); Set(St::Sniff, S.SnifferBin >= SBin / 2); Set(St::Leak, false); Set(St::Visual, false);
		Set(St::Chem, S.ChemTank < 35); Set(St::Rinse, S.RinseTank < 35); Set(St::Pre, false); Set(St::Ozone, false);
		if (S.Mach(St::Chem).Lamp == ESLLamp::Red) S.Mach(St::Pre).Lamp = S.Mach(St::Rinse).Lamp = S.Mach(St::Ozone).Lamp = ESLLamp::Red;      // one machine
		Set(St::Fill, S.Mach(St::Reject).State == ESLMachState::Trip); Set(St::Cap, S.CapHopper < 35); Set(St::Reject, Lane.Num() >= 3);
	}
	static void FillSlotMotion(FSLSlotMotion& O, const FSlots& Q, int32 M)
	{
		const double P = Q.Ph == ESLSlotPhase::Wait ? 0 : FMath::Clamp(Q.Tm / SlotT[M][(int32)Q.Ph], 0., 1.);
		O.Phase = Q.Ph; O.P = float(P); O.bInfeedMoving = Q.bInMv; O.bOutfeedMoving = Q.bOutMv; O.bTested = Q.bTested;
		O.Pusher = float(Q.Ph == ESLSlotPhase::Push ? Ez(P) : Q.Ph == ESLSlotPhase::Ret ? 1 - Ez(P) : 0);
		O.Heads = float(Q.Ph == ESLSlotPhase::Down ? Ez(P) : Q.Ph == ESLSlotPhase::Test ? 1 : Q.Ph == ESLSlotPhase::Up ? 1 - Ez(P) : 0);
		O.Fill = float(!M ? 0 : Q.bTested ? 1 : Q.Ph == ESLSlotPhase::Test ? P : 0);
		O.Present = O.Bad = 0;
		for (const FB& B : Q.Plate)
		{
			const uint16 Bit = uint16(1 << FMath::Clamp(FMath::RoundToInt32(B.Mz / PT + 5.5), 0, 11));
			O.Present |= Bit; if (Q.bTested && B.B.bLeaking && !M) O.Bad |= Bit;
		}
	}
	void FillMotion(FSLState& S, double V)
	{
		FSLLineMotion& O = Motion; O.bLive = true; using EDc = ESLDecapPhase;
		const double P = DecapT[(int32)DPh] > 0 ? FMath::Clamp(DTm / DecapT[(int32)DPh], 0., 1.) : 0;
		O.Decap = DPh; O.DecapP = float(P);
		O.ClawDown = float(DPh == EDc::Down ? Ez(P) : DPh == EDc::Grip ? 1 : DPh == EDc::Up ? 1 - Ez(P) : 0);
		O.ClawGrip = float(DPh == EDc::Grip ? P : DPh == EDc::Up || DPh == EDc::Side ? 1 : DPh == EDc::Drop ? 1 - P : 0);
		O.ClawSide = float(DPh == EDc::Side ? Ez(P) : DPh == EDc::Drop ? 1 : DPh == EDc::Back ? 1 - Ez(P) : 0);
		for (int32 K = 0; K < 3; ++K) O.bClawCap[K] = DCaps[K] && (DPh == EDc::Up || DPh == EDc::Side);
		O.bDecapGate = DPh <= EDc::Up;
		O.SniffHead = O.SniffKick = 0;
		for (const FB& B : Belt) { if (B.Dw > 0) { const double Q = 1 - B.Dw / .3; O.SniffHead = float(Ez(FMath::Min(Q, 1 - Q) / .35)); } if (B.Ko > 0) O.SniffKick = float(FMath::Min(1., B.Ko)); }
		O.bSniffPurge = S.Mach(St::Sniff).Purge > 0;
		FillSlotMotion(O.Leak, Slot[0], 0); FillSlotMotion(O.Filler, Slot[1], 1);
		O.bVisualHolding = Belt.ContainsByPredicate([](const FB& B) { return B.bHold; });
		O.Wash = WPh == EW::Index ? ESLWashPhase::Index : WPh == EW::Dwell ? ESLWashPhase::Dwell : ESLWashPhase::Wait;
		O.WashP = float(WPh == EW::Index ? FMath::Clamp(WTm / WIdx, 0., 1.) : WPh == EW::Dwell ? FMath::Clamp(WTm / (WashT - WIdx), 0., 1.) : 0);
		O.WashPusher = float(WPh == EW::Index ? Ez((WTm / WIdx - WLeadIn) / (1 - WLeadIn)) : WPh == EW::Dwell ? 1 - Ez(WTm / .8) : 0);
		O.CapWheel = float(WheelT / .25); O.RejectKick = float(Kick > 0 ? 1 - Kick / KickTime : 0); O.BeltSpeed = float(V * UPF);
		for (int32 K = 0; K < 16; ++K)
		{
			bool bEye = false, bStall = false; const double End = Sections[K][1];
			for (const FB& B : Belt) { if (FMath::Abs(B.S - End) < .45) bEye = true; if (B.S > End - Gap && B.S <= End + .1 && B.Mv <= 5e-6) bStall = true; }
			O.bBeltEye[K] = bEye; O.bBelt[K] = !bStall;
		}
	}

	// ------------------------------------------------------------ drawing: where every bottle is after this step
	void Put(int32 Id, const FVector& M, uint8 Look, bool bCap, double Wat, double Scale = 1, const FVector& Up = FVector::UpVector) { Cur.Add(FDrawn{Id, Cm(M), Up, Scale, Look, bCap, Wat}); }
	void PutPlain(const FB& B, const FVector& M) { Put(B.B.Id, M, B.B.Defect != ESLDefect::None ? LkRed : LkClear, B.B.bCapped || B.B.bOldCap, B.B.bFull ? 1 : 0); }
	void PutWashed(const FB& B)
	{
		const int32 Sec = FMath::FloorToInt32(B.Wx / 5);
		Put(B.B.Id, FVector(-7 + B.Wx, 1.03, -12.5 + B.Wz), B.B.Defect != ESLDefect::None ? LkRed : Sec == 1 ? LkChem : Sec == 2 ? LkRinse : LkClear, false, 0,
			1 - .12 * FMath::Clamp(FMath::Min((B.Wx + .9) / .7, (wLen - B.Wx) / .4), 0., 1.));      // a little smaller inside, so 12 fit across
	}
	static FVector BinSpot(int32 K)                               // where bottle K lies in the sniffer bin (its base, neck toward +x); from 8 on the floor beside it
	{
		if (K < SBin) return FVector(-4.36, .18 + (K >> 2) * .27, -2.52 + (K % 4) * .28);
		const int32 N = K - SBin; return FVector(-3.46 + (N >> 2) * .5, .14, -2.6 + (N % 4) * .34);
	}
	void Places(const FSLState& S)
	{
		Prev.Reset(); for (const FDrawn& D : Cur) Prev.Add(D.Id, D.P);
		Cur.Reset();
		for (const FB& B : Belt)
		{
			FVector P = BeltXZ(B.S); P.X -= B.Off; const bool bPast = B.S > sVis + .05;
			const uint8 Look = B.B.Defect != ESLDefect::None && bPast ? LkRed : B.B.bDirty && !bPast ? LkDirty : LkClear;
			if (B.Ko <= 0) { Put(B.B.Id, P, Look, B.B.bCapped || B.B.bOldCap, B.B.bFull ? 1 : 0); continue; }
			const FVector To = BinSpot(FMath::Min(S.SnifferBin, SBin + 11)); const double Out = Ez(B.Ko / .75), Down = Ez((B.Ko - .35) / .65), Lean = Down * UE_DOUBLE_HALF_PI;      // pushed off, tips over, drops into its place
			Put(B.B.Id, FVector(FMath::Lerp(P.X, To.X, Out), FMath::Lerp(P.Y, To.Y, Down), FMath::Lerp(P.Z, To.Z, Down)), Look, false, 0, 1 - .15 * Down, FVector(FMath::Sin(Lean), 0, FMath::Cos(Lean)));
		}
		for (int32 L = 0; L < 2; ++L) for (const FB& B : Drop[L]) PutPlain(B, DropAt(B.U, L == 1));
		for (int32 K = 0; K < Pick.Num(); ++K) PutPlain(Pick[K], PickAt(Pick[K].U, K > 3));
		for (int32 M = 0; M < 2; ++M)                             // the water rising on the filler's plate is lane 2's (JugWater); it is ours again from the push on
		{
			const FSlots& Q = Slot[M]; const double Cx = M ? 15 : -17.675, Cz = M ? -8 : -8.5, Flow = M ? 1 : -1, Inward = M ? -1 : 1;
			const FBs* const All[5] = {&Q.In, &Q.New, &Q.Old, &Q.Plate, &Q.Out};
			for (const FBs* Part : All) for (const FB& B : *Part)
			{
				const double L = B.L == 0 && B.Mz < -SEnd ? 1 - (B.Mz + HL) / LeadIn : B.L == 2 && B.Mz > SEnd ? 2 - (B.Mz - SEnd) / LeadIn : B.L;       // the angled lead-in and lead-out
				PutPlain(B, FVector(Cx + Inward * XO * (L - 1), 1.03, Cz + Flow * B.Mz));
			}
		}
		for (const FRow& R : Rows) for (const FB& B : R.B) PutWashed(B);
		for (const FB& B : WLoad) PutWashed(B);
		for (const FB& B : WOutB) PutWashed(B);
		for (const FB& B : Lane) PutPlain(B, LaneAt(B.V));
		for (const FB& B : Back) PutPlain(B, LaneAt(B.V));
		// bins and floor
		for (int32 K = 0; K < FMath::Min(S.SnifferBin, SBin + 12); ++K) Put(-1000 - K, BinSpot(K), LkClear, false, 0, .85, FVector(1, 0, 0));
		for (int32 K = 0; K < FMath::Min(S.Tote, 28); ++K)         // three layers of 6, each across the one below; from 18 on the floor
		{
			FVector C, D;                                         // middle of the lying bottle from the tote's middle (x, height, z); the way its neck points (Unreal x, y)
			if (K < 18)
			{
				const int32 J = K % 6; const double U = (J % 3 - 1) * .36, W = J > 2 ? .3 : -.3, H = .33 + K / 6 * .3, Sg = J > 2 ? 1 : -1;
				if ((K / 6) & 1) { C = FVector(W, H, U); D = FVector(Sg, 0, 0); } else { C = FVector(U, H, W); D = FVector(0, Sg, 0); }
			}
			else { const int32 N = K - 18; const double A = (N % 5) / 4. * UE_DOUBLE_PI, R = 1.25 + .4 * (N / 5); C = FVector(R * FMath::Cos(A), .16, R * FMath::Sin(A)); D = FVector(-FMath::Sin(A), FMath::Cos(A), 0); }
			Put(-2000 - K, FVector(12.653 + C.X - D.X * .285, C.Y, 4.65 + C.Z - D.Y * .285), LkClear, false, 0, .95, D);
		}
		for (int32 K = 0; K < Spill.Num(); ++K)
		{
			const FSpill& P = Spill[K]; const double E = Ez(P.F), Lie = P.bTip ? UE_DOUBLE_HALF_PI * E : FMath::Sin(UE_DOUBLE_PI * P.F) * .7;
			FVector C = FMath::Lerp(P.From, P.To, E); C.Y += FMath::Sin(UE_DOUBLE_PI * P.F) * .55 + (P.bTip ? .163 * FMath::Sin(Lie) : 0);
			Put(-3000 - K, C, LkClear, false, 1, 1, FVector(FMath::Sin(Lie) * FMath::Cos(P.Yaw), FMath::Sin(Lie) * FMath::Sin(P.Yaw), FMath::Cos(Lie)));
		}
	}

	static UStaticMesh* FindMesh(const TCHAR* NameEnd)            // the 4-digit number may change: look by the end of the name
	{
		const FString Folder(TEXT("/Game/ShiftLead/Plant")); IAssetRegistry& Reg = IAssetRegistry::GetChecked();
		TArray<FString> Folders; Folders.Add(Folder); Reg.ScanPathsSynchronous(Folders);
		TArray<FAssetData> Found; Reg.GetAssetsByPath(FName(*Folder), Found, true);
		for (const FAssetData& A : Found) if (A.AssetName.ToString().EndsWith(NameEnd)) if (UStaticMesh* M = Cast<UStaticMesh>(A.GetAsset())) return M;
		UE_LOG(LogTemp, Error, TEXT("SLLine: No Mesh Ending In %s"), NameEnd); return nullptr;
	}
	static UInstancedStaticMeshComponent* AddPart(AActor* A, UStaticMesh* Mesh, bool bShadow)
	{
		if (!Mesh) return nullptr;
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(A);
		C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(A->GetRootComponent()); C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCanEverAffectNavigation(false); C->SetCastShadow(bShadow);
		C->bAffectDistanceFieldLighting = false; C->SetHasPerInstancePrevTransforms(true);                  // small moving things: not worth redrawing the hall's light map for; and the picture must know how each one moved, or it smears
		C->RegisterComponent(); A->AddInstanceComponent(C); return C;
	}
	static void Show(UInstancedStaticMeshComponent* C, TArray<FTransform>& X)
	{
		if (!C) return;
		const FTransform Spare(FQuat::Identity, FVector(0, 0, -5000), FVector(.001));                     // spare copies wait far below the floor
		int32 Have = C->GetInstanceCount();
		if (X.Num() > Have) { TArray<FTransform> More; More.Init(Spare, X.Num() - Have + 32); C->AddInstances(More, false, true, false); Have = C->GetInstanceCount(); }
		if (!Have) return;
		while (X.Num() < Have) X.Add(Spare);
		TArray<FTransform> Was; Was.SetNum(X.Num());                                                      // a jump over 15 cm is another bottle in this place, not a move
		for (int32 K = 0; K < X.Num(); ++K) if (!C->GetInstanceTransform(K, Was[K], true) || FVector::DistSquared(Was[K].GetLocation(), X[K].GetLocation()) > 225) Was[K] = X[K];
		C->BatchUpdateInstancesTransforms(0, X, Was, true, true, true);
	}

	void Publish(FSLState& S, double V)
	{
		FillHeld(S); Lamps(S); FillMotion(S, V);
		S.WasherSays = *Why ? Why : TEXT("Running");
		S.Belt.Reset(Belt.Num()); for (const FB& B : Belt) S.Belt.Add_GetRef(B.B).S = float(B.S);
		Published = S.Belt.Num();
		bool bStill = Pick.Num() == 8; S.PickZone.Reset(8);
		for (int32 K = 0; K < Pick.Num(); ++K) { S.PickZone.Add_GetRef(Pick[K].B).S = float(Pick[K].S); bStill = bStill && Pick[K].U >= Zone[K % 4]; }
		S.bPickReady = bStill; S.bDropZoneFree = Drop[0].IsEmpty() && Drop[1].IsEmpty() && S.DropRequest.IsEmpty();
		Places(S); Shown = &Cur;
	}

public:
	virtual void Begin(UWorld& World) override
	{
		Motion = FSLLineMotion(); Sim = World.GetSubsystem<USLSim>(); if (!Sim.IsValid()) return;
		AActor* A = World.SpawnActor<AActor>(); Actor = A;
		if (A)
		{
			USceneComponent* Root = NewObject<USceneComponent>(A, TEXT("Root")); A->SetRootComponent(Root); Root->RegisterComponent(); A->Tags.Add(FName(TEXT("SLLine")));
			UStaticMesh* Jug = FindMesh(TEXT("_Jug_Body_mid"));
			const FColor Tone[NumLooks] = {FColor::White, FColor(0x3f, 0x7f, 0xe0), FColor(0x35, 0xc2, 0xa8), FColor(0xe0, 0x55, 0x3f), FColor(0x7a, 0x5a, 0x2a)};
			const float Solid[NumLooks] = {0, .8f, .8f, .75f, .85f};
			const FLinearColor Shine[NumLooks] = {FLinearColor::Black, FLinearColor(.004f, .023f, .102f), FLinearColor(.003f, .044f, .032f), FLinearColor(.102f, .004f, .002f), FLinearColor::Black};
			for (int32 K = 0; K < NumLooks; ++K)
			{
				Body[K] = AddPart(A, Jug, false); if (!Body[K] || K == LkClear) continue;                     // clear bottles keep the plant's own material
				if (UMaterialInstanceDynamic* M = Body[K]->CreateDynamicMaterialInstance(0))
				{
					M->SetVectorParameterValue(FName(TEXT("Colour")), FLinearColor(Tone[K])); M->SetScalarParameterValue(FName(TEXT("Solid")), Solid[K]); M->SetVectorParameterValue(FName(TEXT("Glow")), Shine[K]);
				}
			}
			CapMesh = AddPart(A, FindMesh(TEXT("_Jug_Cap_mid")), true); Water = AddPart(A, FindMesh(TEXT("_Jug_Water_mid")), false);
			if (Water) Water->SetTranslucentSortPriority(1);      // see-through things are painted by distance: without this the bottle is sometimes painted over its own water
		}
		ResetShift(Sim->S);                                     // so the full line stands there before the first shift
	}

	virtual void ResetShift(FSLState& S) override
	{
		Now = 0; Belt.Reset(); Pick.Reset(); Lane.Reset(); Back.Reset(); Drop[0].Reset(); Drop[1].Reset(); WLoad.Reset(); WOutB.Reset(); Rows.Reset(); Spill.Reset(); Cur.Reset();
		Slot[0] = FSlots(); Slot[1] = FSlots(); DPh = ESLDecapPhase::Fill; DTm = 0; DSet.Reset(); DCaps[0] = DCaps[1] = DCaps[2] = false;
		WPh = EW::Ready; WTm = 0; Why = TEXT(""); Kick = WheelT = PickHold = 0; bRejFix = bRejDone = false; LastFeed = LastTake = -99; NextTr = 2; bWasVisTrip = false;
		// the line was running before clock-in: washer full, its queue backed up to the leak tester, 24 in the leak tester
		auto Clean = [this](bool bSeen) { FB B = Make(); B.bDecapped = true; B.B.bInspected = bSeen; return B; };
		for (double P = wStop; P >= AccS + TP; P -= TP) { FB B = Clean(true); B.S = P; B.Tr = 1; Belt.Add(B); }
		for (int32 K = 0; K < 12; ++K) { FB B = Clean(false); B.Mz = SlotZ(11 - K); Slot[0].In.Add(B); }
		for (int32 K = 0; K < 12; ++K) { FB B = Clean(false); B.Mz = SlotZ(K); B.L = 1; Slot[0].Plate.Add(B); }
		Slot[0].bTested = true;
		for (int32 R = 0; R < WRows; ++R)
		{
			FRow& Row = Rows.AddDefaulted_GetRef(); Row.Sec = WSec(R);
			for (int32 J = 0; J < WCols; ++J) { FB B = Clean(true); B.Wj = J; B.Wx = WSlotX(R); B.Wz = WSlotZ(J); Row.B.Add(B); }
		}
		S.ChemTank = S.RinseTank = 70; S.CapHopper = 60; S.ScrapBin = 0; S.SnifferBin = S.Tote = S.Spilled = S.Racked = S.Defects = S.Rejected = S.WrongPulls = 0;
		for (int32& D : S.DefectBy) D = 0;
		S.PickZone.Reset(); S.bPickReady = S.bPickTaken = false;
		for (int32 K = (int32)St::Decap; K <= (int32)St::Reject; ++K) { SetOk(S.M[K]); S.M[K].Purge = 0; }
		S.Fixes.RemoveAll([](const FSLFix& F) { return F.Motor < 0 && F.Station >= St::Decap && F.Station <= St::Reject; });
		Motion = FSLLineMotion(); Publish(S, 0); Motion.bLive = false;
	}

	virtual void Step(FSLState& S, float DtF) override
	{
		const double Dt = DtF, Sp = S.Speed; Now += Dt; ++Steps;
		const double V = 4.25 * Sp * (1 + .08 * S.Up[(int32)ESLUpgrade::Conveyor]) * (.75 + S.Morale / 400);
		TakenByOthers(S); ApplyFixes(S);
		FSLMachine& Sn = S.Mach(St::Sniff);
		if (Sn.Purge > 0) { Sn.Purge -= DtF; if (Sn.Purge <= 0) { Sn.Purge = 0; SetOk(Sn); } }      // lane 3 tells the player
		PickHold = FMath::Max(0., PickHold - Dt * Sp);
		if (S.bPickTaken) { bRobots = true; Pick.Reset(); S.bPickTaken = false; PickHold = HeadClear; }      // empty until the head has lifted clear
		const bool bFree = Drop[0].IsEmpty() && Drop[1].IsEmpty();
		if (S.DropRequest.Num()) { bRobots = true; if (bFree) { TakeDrop(S, S.DropRequest); S.DropRequest.Reset(); } }
		if (!bRobots && Now >= 8)                                // no robots yet: 8 every 4.6 s from a stand-in, after waiting 8 s for a real one
		{
			if (bFree && Now - LastFeed >= 4.6 / Sp && !Stopped(S, St::Unload)) { LastFeed = Now; TArray<FSLBottle> Eight; Eight.SetNum(8); TakeDrop(S, Eight); }
			if (S.bPickReady && Now - LastTake >= 4.6 / Sp && !Stopped(S, St::Load)) { LastTake = Now; Pick.Reset(); PickHold = HeadClear; }
		}
		WheelT = FMath::Max(0., WheelT - Dt);
		StepReject(S, Dt); StepBelt(S, Dt, V); StepDrop(S, Dt, V); StepDecap(S, Dt * Sp * UPF); StepWasher(S, Dt, Sp);
		StepSlots(S, 0, Dt, V * UPF, Sp * UPF); StepSlots(S, 1, Dt, V, Sp);
		Publish(S, V);
	}

	virtual void Draw(FSLState& S, float FrameDt) override
	{
		if (!Actor.IsValid()) return;
		// the rules run in 1/60 s steps: show the moment between the last two, so motion is smooth at any frame rate
		constexpr double Tick = 1. / 60; Ahead = FMath::Clamp(Ahead + FrameDt - Steps * Tick, 0., Tick); Steps = 0; const double Part = Ahead / Tick;
		TArray<FTransform> XB[NumLooks], XC, XW;
		for (const FDrawn& D : Cur)
		{
			FVector P = D.P; if (const FVector* Q = Prev.Find(D.Id)) if (FVector::DistSquared(*Q, P) < 60 * 60) P = FMath::Lerp(*Q, P, Part);
			const FQuat R = FQuat::FindBetweenNormals(FVector::UpVector, D.Up);
			XB[D.Look].Add(FTransform(R, P, FVector(D.Scale)));
			if (D.bCap) XC.Add(FTransform(R, P + D.Up * 62 * D.Scale, FVector(D.Scale)));
			if (D.Water > .02) XW.Add(FTransform(R, P, FVector(D.Scale, D.Scale, D.Scale * D.Water * .93)));      // .93: the level the filler leaves them at
		}
		for (int32 K = 0; K < NumLooks; ++K) Show(Body[K], XB[K]);
		Show(CapMesh, XC); Show(Water, XW);
	}

	virtual void End() override { Motion = FSLLineMotion(); Shown = nullptr; }
};
SL_REGISTER(30, FSLLine)
} // namespace SLLineNS

const FSLLineMotion& SLLineMotion() { return SLLineNS::Motion; }
void SLLineSpots(TArray<FVector4>& Out) { Out.Reset(); if (SLLineNS::Shown) for (const SLLineNS::FDrawn& D : *SLLineNS::Shown) Out.Add(FVector4(D.P, D.Id)); }
FVector SLBeltAt(float S, FVector* OutDir)
{
	FVector D; const FVector P = SLLineNS::BeltXZ(S, &D); if (OutDir) *OutDir = FVector(D.X, D.Z, 0); return SLLineNS::Cm(P);
}
FVector SLDropSpot(int32 K) { K = FMath::Clamp(K, 0, 7); return SLLineNS::Cm(SLLineNS::DropAt(SLLineNS::Zone[K % 4], K > 3)); }
FVector SLPickSpot(int32 K) { K = FMath::Clamp(K, 0, 7); return SLLineNS::Cm(SLLineNS::PickAt(SLLineNS::Zone[K % 4], K > 3)); }
