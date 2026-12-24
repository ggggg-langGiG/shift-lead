// Lane 5: plays the game through its window: real key presses, real mouse clicks on what is on screen, and a check of every text shown.
#include "SLShared.h"
#include "SLShift.h"
#include "AudioDevice.h"
#include "SLMini.h"
#include "SLScreens.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Layout/ArrangedChildren.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"
#include "Widgets/SViewport.h"
#include "Widgets/Text/STextBlock.h"

#if !UE_BUILD_SHIPPING
namespace
{
using FCmd = FConsoleCommandWithWorldAndArgsDelegate;
void Out(const FString& T) { UE_LOG(LogTemp, Display, TEXT("SL %s"), *T); }

struct FShown { TSharedPtr<SWidget> Widget; FGeometry Geo; FSlateRect Clip; int32 Order = 0; TSharedPtr<SWidget> Button; };
void Walk(const TSharedRef<SWidget>& Wi, const FGeometry& Geo, FSlateRect Clip, TSharedPtr<SWidget> Button, TArray<FShown>& Into)
{
	const FString Type = Wi->GetTypeAsString(); if (Type == TEXT("SButton")) Button = Wi;
	if (Type.StartsWith(TEXT("SScroll")) || Wi->GetClipping() != EWidgetClipping::Inherit) { bool bO = false; Clip = Clip.IntersectionWith(Geo.GetLayoutBoundingRect(), bO); }
	Into.Add({ Wi, Geo, Clip, Into.Num(), Button });
	FArrangedChildren Kids(EVisibility::Visible); Wi->ArrangeChildren(Geo, Kids); for (int32 k = 0; k < Kids.Num(); k++) Walk(Kids[k].Widget, Kids[k].Geometry, Clip, Button, Into);
}
TArray<FShown> Everything(UWorld* W)
{
	TArray<FShown> A; UGameViewportClient* V = W ? W->GetGameViewport() : nullptr; TSharedPtr<SViewport> P = V ? V->GetGameViewportWidget() : nullptr;
	if (P.IsValid()) { const FGeometry G = P->GetTickSpaceGeometry(); Walk(P.ToSharedRef(), G, G.GetLayoutBoundingRect(), nullptr, A); } return A;
}
FString TextOf(const FShown& X) { return X.Widget->GetTypeAsString() == TEXT("STextBlock") ? StaticCastSharedPtr<STextBlock>(X.Widget)->GetText().ToString() : FString(); }

void Mouse(const FVector2D& At, bool bDown, bool bUp, TArray<FVector2D> Drag = {})
{
	FSlateApplication& A = FSlateApplication::Get(); const FModifierKeysState No; static FVector2D Was(0, 0); const TSet<FKey> None, Left{ EKeys::LeftMouseButton };
	A.ProcessMouseMoveEvent(FPointerEvent(0, FSlateApplication::CursorPointerIndex, At, Was, None, EKeys::Invalid, 0, No)); Was = At;
	if (bDown) A.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, FSlateApplication::CursorPointerIndex, At, At, Left, EKeys::LeftMouseButton, 0, No));
	for (const FVector2D& P : Drag) { A.ProcessMouseMoveEvent(FPointerEvent(0, FSlateApplication::CursorPointerIndex, P, Was, Left, EKeys::Invalid, 0, No)); Was = P; }
	if (bUp) A.ProcessMouseButtonUpEvent(FPointerEvent(0, FSlateApplication::CursorPointerIndex, Was, Was, None, EKeys::LeftMouseButton, 0, No));
}
void Tap(const FKey& K, bool bDown, bool bUp)
{
	const FModifierKeysState No; const FKeyEvent E(K, No, 0u, false, 0u, 0u);
	if (bDown) FSlateApplication::Get().ProcessKeyDownEvent(E); if (bUp) FSlateApplication::Get().ProcessKeyUpEvent(E);
}
FVector2D OnScreen(UWorld* W, const FVector2D& Part) { const FGeometry G = W->GetGameViewport()->GetGameViewportWidget()->GetTickSpaceGeometry(); return FVector2D(G.LocalToAbsolute(FVector2D(G.GetLocalSize()) * Part)); }
bool Ready(UWorld* W) { return W && W->GetGameViewport() && W->GetGameViewport()->GetGameViewportWidget().IsValid() && FSlateApplication::IsInitialized(); }

FAutoConsoleCommandWithWorldAndArgs C1(TEXT("SL.Tap"), TEXT("SL.Tap Escape: a key press through the window. SL.Tap W 1 holds it, SL.Tap W 0 lets go"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!Ready(W) || !A.Num()) return; const FKey K(*A[0]); if (!K.IsValid()) { Out(TEXT("Tap: No Such Key ") + A[0]); return; } Tap(K, A.Num() < 2 || A[1] != TEXT("0"), A.Num() < 2 || A[1] == TEXT("0"));
}));
FAutoConsoleCommandWithWorldAndArgs C2(TEXT("SL.Click"), TEXT("SL.Click Clock In: a mouse click on the button with these words. SL.Click @0.5,0.4: on that part of the picture"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!Ready(W) || !A.Num()) return; const FString Want = FString::Join(A, TEXT(" "));
	if (Want.StartsWith(TEXT("@"))) { FString X, Y; Want.RightChop(1).Split(TEXT(","), &X, &Y); Mouse(OnScreen(W, FVector2D(FCString::Atof(*X), FCString::Atof(*Y))), true, true); return; }
	const TArray<FShown> All = Everything(W); const FShown* Hit = nullptr;
	for (int32 Exact = 1; Exact >= 0 && !Hit; Exact--) for (const FShown& X : All) { const FString T = TextOf(X); if (X.Button.IsValid() && (Exact ? T.Equals(Want, ESearchCase::IgnoreCase) : T.Contains(Want))) Hit = &X; }
	if (!Hit) { Out(TEXT("Click: No Button Says ") + Want); return; }
	const FVector2D At(Hit->Geo.GetAbsolutePositionAtCoordinates(FVector2D(.5, .5))); const bool bIn = Hit->Clip.ContainsPoint(At);
	Out(FString::Printf(TEXT("Click \"%s\"%s%s"), *TextOf(*Hit), bIn ? TEXT("") : TEXT(" OUT OF VIEW"), Hit->Button->IsEnabled() ? TEXT("") : TEXT(" (greyed out)"))); Mouse(At, true, true);
}));
FAutoConsoleCommandWithWorldAndArgs C3(TEXT("SL.Slide"), TEXT("SL.Slide 0 0.8: drags slider number 0 to 80%"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!Ready(W) || A.Num() < 2) return; int32 N = FCString::Atoi(*A[0]); for (const FShown& X : Everything(W)) if (X.Widget->GetTypeAsString() == TEXT("SSlider") && N-- == 0)
	{ const FString How = A.Num() > 2 ? A[2] : FString(); if (How == TEXT("drop")) { Mouse(FVector2D(X.Geo.GetAbsolutePositionAtCoordinates(FVector2D(FCString::Atof(*A[1]), .5))), false, true); return; } Mouse(FVector2D(X.Geo.GetAbsolutePositionAtCoordinates(FVector2D(.5, .5))), true, How != TEXT("hold"), { FVector2D(X.Geo.GetAbsolutePositionAtCoordinates(FVector2D(FCString::Atof(*A[1]), .5))) }); return; }
	Out(TEXT("Slide: No Such Slider"));
}));
FAutoConsoleCommandWithWorldAndArgs C4(TEXT("SL.Drag"), TEXT("SL.Drag 200 50: drags the picture this many pixels"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!Ready(W) || A.Num() < 2) return; const FVector2D P = OnScreen(W, FVector2D(.1, .5)), D(FCString::Atof(*A[0]), FCString::Atof(*A[1])); Mouse(P, true, true, { P + D * .5, P + D });
}));
FAutoConsoleCommandWithWorldAndArgs C3b(TEXT("SL.Loud"), TEXT("Prints the whole game's own volume and the settings that rule it"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	FAudioDeviceHandle D = W->GetAudioDevice(); const FSLSettings T = SLShift::Settings(W);
	Out(FString::Printf(TEXT("Loud %s | device %d, whole game at %.4f | mute %d effects %.2f music %.2f"), A.Num() ? *A[0] : TEXT(""), (bool)D, D ? D->GetPrimaryVolume() : -1.f, T.bMute, T.Effects, T.Music));
}));
// Every text on screen: is it whole, inside the picture, in capitals, and not on top of another
FAutoConsoleCommandWithWorldAndArgs C5(TEXT("SL.Audit"), TEXT("SL.Audit name [all]: checks every text on screen, all: prints them too"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!Ready(W)) return; const TArray<FShown> All = Everything(W); const FSlateRect Pic = W->GetGameViewport()->GetGameViewportWidget()->GetTickSpaceGeometry().GetLayoutBoundingRect(); struct FT { FString T; FSlateRect R; }; TArray<FT> Ts; FString Bad, List; int32 Behind = 0;
	int32 Page = 0; for (const FShown& X : All) if (X.Widget->GetTypeAsString() == TEXT("SBorder")) { const FSlateRect R = X.Geo.GetLayoutBoundingRect(); if (R.GetSize().X > (Pic.GetSize().X - 2) && R.GetSize().Y > (Pic.GetSize().Y - 2)) Page = X.Order; }     // a page over everything: what is under it does not count
	for (const FShown& X : All)
	{
		const FString T = TextOf(X); if (T.TrimStartAndEnd().IsEmpty()) continue; if (X.Order < Page) { Behind++; continue; } const FSlateRect R = X.Geo.GetLayoutBoundingRect(); const FVector2D Has(X.Geo.GetLocalSize()), Needs(X.Widget->GetDesiredSize());
		if (Needs.X > Has.X + 1.5 || Needs.Y > Has.Y + 1.5) Bad += FString::Printf(TEXT(" CUT[%s] needs %.0fx%.0f has %.0fx%.0f;"), *T.Left(50), Needs.X, Needs.Y, Has.X, Has.Y);
		if (R.Left < Pic.Left - 1 || R.Top < Pic.Top - 1 || R.Right > Pic.Right + 1 || R.Bottom > Pic.Bottom + 1) Bad += FString::Printf(TEXT(" OUTSIDE[%s];"), *T.Left(50));
		else if (R.Left < X.Clip.Left - 1 || R.Top < X.Clip.Top - 1 || R.Right > X.Clip.Right + 1 || R.Bottom > X.Clip.Bottom + 1) Bad += FString::Printf(TEXT(" SCROLL[%s];"), *T.Left(40));
		TCHAR Prev = TEXT(' '); for (TCHAR C : T) { if (!FChar::IsAlnum(Prev) && Prev != TEXT('\'') && Prev != TCHAR(0x2019) && FChar::IsLower(C)) { Bad += FString::Printf(TEXT(" SMALL[%s];"), *T.Left(50)); break; } Prev = C; }
		for (const FT& O : Ts) { const float Ow = FMath::Min(R.Right, O.R.Right) - FMath::Max(R.Left, O.R.Left), Oh = FMath::Min(R.Bottom, O.R.Bottom) - FMath::Max(R.Top, O.R.Top); if (Ow > 3 && Oh > 3) Bad += FString::Printf(TEXT(" OVER[%s|%s];"), *T.Left(30), *O.T.Left(30)); }
		Ts.Add({ T, R }); List += TEXT(" | ") + T;
	}
	Out(FString::Printf(TEXT("Audit %s: %d texts (%d behind a page), %s"), A.Num() ? *A[0] : TEXT("-"), Ts.Num(), Behind, Bad.IsEmpty() ? TEXT("all fine") : *Bad)); if (A.Num() > 1) Out(TEXT("Texts") + List);
}));
// The open close-up: SL.Right clicks one piece that wants it, or presses Enter when there is none left. SL.Right wrong / id 3 / list
FAutoConsoleCommandWithWorldAndArgs C6(TEXT("SL.Right"), TEXT("A real click on the next right piece of the open close-up; also: wrong, id 3, list, auto"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!Ready(W)) return; TArray<FSLMiniSpot> S; const FString Ph = SLMiniSpots(W, S), How = A.Num() ? A[0] : FString(); S.Sort([](const FSLMiniSpot& X, const FSLMiniSpot& Y) { return X.Id < Y.Id; });
	if (How == TEXT("list")) { FString L; for (const FSLMiniSpot& X : S) L += FString::Printf(TEXT(" %d%s %.2f,%.2f (%d)"), X.Id, X.bRight ? TEXT("!") : TEXT(""), X.At.X, X.At.Y, X.Hits); Out(TEXT("Mini ") + Ph + L); return; }
	if (!Ph.StartsWith(TEXT("Play"))) { Out(TEXT("Mini ") + Ph); return; }
	for (const FSLMiniSpot& X : S) if (How == TEXT("wrong") ? !X.bRight : How == TEXT("id") ? X.Id == FCString::Atoi(*A[1]) : X.bRight)
	{
		if (!X.Hits) { Out(FString::Printf(TEXT("Mini Piece %d CANNOT BE CLICKED"), X.Id)); if (How.IsEmpty()) continue; return; }
		Mouse(OnScreen(W, X.At), true, true); TArray<FSLMiniSpot> S2; const FString P2 = SLMiniSpots(W, S2); Out(FString::Printf(TEXT("Mini Clicked %d at %.2f %.2f, %d spots | %s"), X.Id, X.At.X, X.At.Y, X.Hits, *P2)); return;
	}
	if (How.IsEmpty()) { Tap(EKeys::Enter, true, true); TArray<FSLMiniSpot> S2; Out(TEXT("Mini Enter | ") + SLMiniSpots(W, S2)); }
}));
FAutoConsoleCommandWithWorldAndArgs C7(TEXT("SL.Info"), TEXT("What the screens and the save say"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	USLSim* Sim = USLSim::Get(W); if (!Sim) return; const FSLState& S = Sim->S; const FSLSettings T = SLShift::Settings(W); const FSLResults& R = SLShift::Results(W); APlayerController* P = W->GetFirstPlayerController(); FString Sl; for (int32 k = 0; k < 3; k++) { const FSLCareer C = SLShift::SlotInfo(W, k); Sl += C.Saved.GetTicks() ? FString::Printf(TEXT(" [%d $%d]"), C.Shift, C.Cash) : FString(TEXT(" [-]")); }
	FString Up; for (int32 k : S.Up) Up += FString::FromInt(k); const TArray<FString>& L = SLShift::Log(W); TArray<FSLMiniSpot> Sp;
	Out(FString::Printf(TEXT("Info %s | running %d paused %d T %.1f shift %d cash %d up %s quota %d racked %d defects %d rejected %d wrong %d | menu %d mini %s pointer %d walk ignored %d | report %d title \"%s\" grade %c pay %d next %d | sens %.2f fov %.0f gfx %d music %.2f fx %.2f mute %d first %d hud off %d creator %d | slots%s | prompt \"%s\" | log \"%s\""),
		A.Num() ? *A[0] : TEXT("-"), S.bRunning, S.bPaused, S.T, S.Shift, S.Cash, *Up, S.Quota, S.Racked, S.Defects, S.Rejected, S.WrongPulls, SLScreens::MenuOpen(W), *SLMiniSpots(W, Sp), P && P->bShowMouseCursor, P && P->IsMoveInputIgnored(),
		R.bValid, *R.Title, R.Grade ? R.Grade : TEXT('-'), R.Pay, R.NextShift, T.Sensitivity, T.Fov, T.Graphics, T.Music, T.Effects, T.bMute, T.bFirstPerson, T.bHudHidden, T.bCreator, *Sl, *SLShift::Prompt(W), L.Num() ? *L.Last() : TEXT("")));
}));

// SL.Cam 300 0 0 40: a camera that goes with the lead: cm to the right, ahead, up from the middle of the body, and the width it sees. SL.Cam alone: back to the usual one
FAutoConsoleCommandWithWorldAndArgs C9(TEXT("SL.Cam"), TEXT("SL.Cam right ahead up width [height it looks at]: looks at the lead from there"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	static TWeakObjectPtr<ACameraActor> Cam; APlayerController* P = W->GetFirstPlayerController(); APawn* Me = P ? P->GetPawn() : nullptr; if (!Me) return;
	if (A.Num() < 4) { P->SetViewTarget(Me); return; }
	if (!Cam.IsValid()) Cam = W->SpawnActor<ACameraActor>(); if (!Cam.IsValid()) return;
	const FVector At(FCString::Atof(*A[1]), FCString::Atof(*A[0]), FCString::Atof(*A[2])); Cam->GetRootComponent()->SetMobility(EComponentMobility::Movable); Cam->AttachToActor(Me, FAttachmentTransformRules::KeepRelativeTransform);
	Cam->SetActorRelativeLocation(At); Cam->SetActorRelativeRotation((FVector(0, 0, A.Num() > 4 ? FCString::Atof(*A[4]) : 0) - At).Rotation()); Cam->GetCameraComponent()->SetFieldOfView(FCString::Atof(*A[3])); Cam->GetCameraComponent()->SetConstraintAspectRatio(false); P->SetViewTarget(Cam.Get());
}));

// SL.Look x y z  tx ty tz  width: a camera that stands still at one place and looks at another. SL.Cam alone: back to the usual one
FAutoConsoleCommandWithWorldAndArgs C10(TEXT("SL.Look"), TEXT("SL.Look x y z tx ty tz width: looks from one place at another"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	static TWeakObjectPtr<ACameraActor> Cam; APlayerController* P = W->GetFirstPlayerController(); if (!P || A.Num() < 7) return;
	if (!Cam.IsValid()) Cam = W->SpawnActor<ACameraActor>(); if (!Cam.IsValid()) return;
	auto V = [&A](int32 i) { return FVector(FCString::Atof(*A[i]), FCString::Atof(*A[i + 1]), FCString::Atof(*A[i + 2])); }; Cam->GetRootComponent()->SetMobility(EComponentMobility::Movable);
	Cam->SetActorLocationAndRotation(V(0), (V(3) - V(0)).Rotation()); Cam->GetCameraComponent()->SetFieldOfView(FCString::Atof(*A[6])); Cam->GetCameraComponent()->SetConstraintAspectRatio(false); P->SetViewTarget(Cam.Get());
}));

// A list of steps from a text file: "wait 2", "shot name", "until result|off|report 5", "solve" (right clicks until the close-up is over), "fps start", "fps name", "quit", else a console command
struct FPlay
{
	TWeakObjectPtr<UWorld> W; TArray<FString> L; int32 I = 0; float Wait = 1, Limit = 0; int32 Idle = 0; FString Until; bool bSolve = false, bFps = false; TArray<float> Ms;
	// "goto x y": walks there as a person does, W held and the mouse turning the view. "face yaw": turns with the mouse
	FVector2D Aim; bool bGoing = false, bFacing = false; float FaceTo = 0, GoLeft = 0; int32 Fixed = 0; double WorkEnd = 0;
	bool Turn(UWorld* X, float To) const { APlayerController* P = X->GetFirstPlayerController(); const float E = FRotator::NormalizeAxis(To - P->GetControlRotation().Yaw), K = .1432f * SLShift::Settings(X).Sensitivity; if (FMath::Abs(E) > .5f) GEngine->Exec(X, *FString::Printf(TEXT("SL.Mouse %f 0"), FMath::Clamp(E, -12.f, 12.f) / K)); return FMath::Abs(E) < 3; }
	bool Walk(UWorld* X, float Dt)                 // true while busy
	{
		APawn* P = X->GetFirstPlayerController()->GetPawn(); if (!P) return false; const FVector2D D = Aim - FVector2D(P->GetActorLocation()); GoLeft -= Dt;
		if (bFacing) { if (!Turn(X, FaceTo) && GoLeft > 0) return true; bFacing = false; return false; }
		if (D.Size() < 45 || GoLeft <= 0) { Tap(EKeys::W, false, true); if (GoLeft <= 0) Out(FString::Printf(TEXT("Walk STUCK at %.0f %.0f on the way to %.0f %.0f"), P->GetActorLocation().X, P->GetActorLocation().Y, Aim.X, Aim.Y)); bGoing = false; Wait = .15f; return false; }
		if (Turn(X, FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)))) Tap(EKeys::W, true, false); else if (D.Size() < 200) Tap(EKeys::W, false, true); return true;
	}
	// "work 270": until then, goes to whatever is broken or running out, fixes it by hand and comes back
	void Work(UWorld* X)
	{
		USLSim* Sim = USLSim::Get(X); const FSLState& S = Sim->S; if (!S.bRunning || S.T > WorkEnd) { Out(FString::Printf(TEXT("Work done: %d jobs by hand"), Fixed)); return; }
		struct FSpot { int32 St; const TCHAR* Way; const TCHAR* Yaw; };
		static const FSpot Spots[] = { { 0, TEXT("-300,600;-275,800"), TEXT("0") }, { 1, TEXT("-300,600;-1400,525"), TEXT("180") }, { 2, TEXT("-300,-140"), TEXT("180") }, { 3, TEXT("-300,-800;-1200,-850;-1560,-850"), TEXT("180") }, { 4, TEXT("-300,-800;-1215,-1050"), TEXT("270") },
			{ 9, TEXT("900,-700;1280,-800"), TEXT("0") }, { 11, TEXT("800,300;1120,300"), TEXT("0") }, { 12, TEXT("800,300;800,900;1135,1095"), TEXT("0") }, { 101, TEXT("800,300;711,1070"), TEXT("90") }, { 200, TEXT("300,-900"), TEXT("270") },
			{ 201, TEXT("1000,-15;1960,-15;2080,-600;2080,-920"), TEXT("180") }, { 202, TEXT("-300,600;-1400,525"), TEXT("180") } };
		const FSpot* Best = nullptr; for (const FSpot& P : Spots) if (P.St < 13 ? S.M[P.St].State != ESLMachState::Ok : P.St == 101 ? S.MotorDown[1] : P.St == 200 ? FMath::Min(S.ChemTank, S.RinseTank) < 45 : P.St == 201 ? S.CapHopper < 40 : S.ScrapBin >= 75) { Best = &P; break; }
		TArray<FString> N; if (!Best) { N = { TEXT("wait .5"), TEXT("work") }; L.Insert(N, I); return; }
		Fixed++; Out(FString::Printf(TEXT("Work: T %.0f, job %d"), S.T, Best->St)); TArray<FString> Way; FString(Best->Way).ParseIntoArray(Way, TEXT(";")); for (const FString& Q : Way) N.Add(TEXT("goto ") + Q.Replace(TEXT(","), TEXT(" "))); N.Add(FString(TEXT("face ")) + Best->Yaw); N.Add(TEXT("wait .3")); N.Add(TEXT("prompt")); N.Add(TEXT("SL.Tap E"));
		if (Best->St == 201) N.Append({ TEXT("wait .8"), TEXT("goto 2080 -640"), TEXT("face 180"), TEXT("wait .2"), TEXT("prompt"), TEXT("SL.Tap E"), TEXT("wait 1") });
		else if (Best->St == 202) N.Add(TEXT("wait 1"));
		else if (Best->St == 2) { if (S.M[2].State == ESLMachState::Jam) for (int32 k = 0; k < 12; k++) N.Append({ TEXT("wait .15"), TEXT("SL.Tap E") }); N.Add(TEXT("wait 3.4")); }
		else N.Append({ TEXT("until Play 3"), TEXT("wait .4"), TEXT("solve"), TEXT("until Off 5") });
		N.Add(TEXT("wait .3")); for (int32 k = Way.Num() - 2; k >= 0; k--) N.Add(TEXT("goto ") + Way[k].Replace(TEXT(","), TEXT(" "))); N.Append({ TEXT("goto 300 -200"), TEXT("work") }); L.Insert(N, I);
	}
	// "strip name 12 4": a picture every 4th frame, 12 of them, while the steps go on. "trace name" .. "trace": where the body is, every frame, into build/shots/name.csv
	FString Strip, Trace; int32 StripN = 0, StripEvery = 1, StripAt = 0; TArray<FString> Rows;
	void Film(UWorld* X)
	{
		if (StripN > 0) { if (StripAt % StripEvery == 0) { FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("C:/Users/justi/Desktop/Shift Lead Unreal/build/shots/%s_%02d.png"), *Strip, StripAt / StripEvery), false, false); StripN--; } StripAt++; }
		APawn* P = X->GetFirstPlayerController() ? X->GetFirstPlayerController()->GetPawn() : nullptr; const USkeletalMeshComponent* M = P ? P->FindComponentByClass<USkeletalMeshComponent>() : nullptr; if (Trace.IsEmpty() || !M) return;
		FString R = FString::Printf(TEXT("%.4f"), X->GetTimeSeconds()); auto Add = [&R](const FVector& V) { R += FString::Printf(TEXT(",%.2f,%.2f,%.2f"), V.X, V.Y, V.Z); };
		Add(P->GetActorLocation()); Add(P->GetVelocity()); R += FString::Printf(TEXT(",%.2f"), P->GetActorRotation().Yaw); Add(X->GetFirstPlayerController()->PlayerCameraManager->GetCameraLocation());
		TArray<UStaticMeshComponent*> Bs; P->GetComponents(Bs); const UStaticMeshComponent* B = Bs.Num() ? Bs[0] : nullptr; Add(B ? B->Bounds.Origin : FVector::ZeroVector); R += FString::Printf(TEXT(",%d,%d"), B && B->IsVisible(), M->bOwnerNoSee);
		static const TCHAR* const Bones[] = { TEXT("Hips"), TEXT("Head"), TEXT("LeftFoot"), TEXT("LeftToeBase"), TEXT("RightFoot"), TEXT("RightToeBase"), TEXT("LeftHand"), TEXT("RightHand"), TEXT("LeftLeg"), TEXT("RightLeg"), TEXT("Spine2") }; for (const TCHAR* N : Bones) Add(M->GetBoneLocation(N)); Rows.Add(R);
	}
	bool Tick(float Dt)
	{
		UWorld* X = W.Get(); if (!X) return false; Film(X); if (bFps) Ms.Add(Dt * 1000); if ((Wait -= Dt) > 0) return true;
		if ((bGoing || bFacing) && Walk(X, Dt)) return true; if (Wait > 0) return true;
		if (bSolve) { TArray<FSLMiniSpot> S; const FString P = SLMiniSpots(X, S); Limit -= .45f; if (P.StartsWith(TEXT("Play")) && Limit > 0) { const bool bAny = S.ContainsByPredicate([](const FSLMiniSpot& Q) { return Q.bRight; }); Idle = bAny ? 0 : Idle + 1; if (bAny || Idle > 2) GEngine->Exec(X, TEXT("SL.Right")); Wait = .45f; return true; } bSolve = false; if (Limit <= 0) Out(TEXT("Solve TOOK TOO LONG")); }
		if (!Until.IsEmpty())
		{
			TArray<FSLMiniSpot> S; Limit -= .1f; USLSim* Sim = USLSim::Get(X); const bool bOk = Until == TEXT("report") ? !Sim->S.bRunning : Until.StartsWith(TEXT("down")) ? Sim->S.M[FCString::Atoi(*Until.RightChop(4))].State != ESLMachState::Ok : Until.StartsWith(TEXT("leaker")) ? Sim->S.Mach(ESLStation::Leak).bLeakMode && Sim->S.Mach(ESLStation::Leak).State != ESLMachState::Ok : Until.StartsWith(TEXT("held")) ? Sim->S.Mach(ESLStation::Reject).Held.Num() >= FCString::Atoi(*Until.RightChop(4)) : SLMiniSpots(X, S).StartsWith(Until);
			if (!bOk && Limit > 0) { Wait = .1f; return true; } if (!bOk) Out(TEXT("Until ") + Until + TEXT(" NEVER CAME")); Until.Empty();
		}
		while (I < L.Num())
		{
			const FString C = L[I++].TrimStartAndEnd(); if (C.IsEmpty() || C.StartsWith(TEXT("#"))) continue; FString K, R; if (!C.Split(TEXT(" "), &K, &R)) K = C;
			if (K == TEXT("wait")) { Wait = FCString::Atof(*R); return true; }
			if (K == TEXT("goto")) { FString A, B; R.Split(TEXT(" "), &A, &B); Aim = FVector2D(FCString::Atof(*A), FCString::Atof(*B)); bGoing = true; GoLeft = 9; return true; }
			if (K == TEXT("face")) { FaceTo = FCString::Atof(*R); bFacing = true; GoLeft = 4; return true; }
			if (K == TEXT("work")) { if (!R.IsEmpty()) WorkEnd = FCString::Atof(*R); Work(X); continue; }
			if (K == TEXT("prompt")) { const FVector P = X->GetFirstPlayerController()->GetPawn()->GetActorLocation(); Out(FString::Printf(TEXT("At %.0f %.0f: \"%s\""), P.X, P.Y, *SLShift::Prompt(X))); continue; }
			if (K == TEXT("shot")) { FScreenshotRequest::RequestScreenshot(TEXT("C:/Users/justi/Desktop/Shift Lead Unreal/build/shots/") + R + TEXT(".png"), true, false); Wait = .25f; return true; }
			if (K == TEXT("strip")) { TArray<FString> Q; R.ParseIntoArrayWS(Q); if (Q.Num() > 2) { Strip = Q[0]; StripN = FCString::Atoi(*Q[1]); StripEvery = FMath::Max(1, FCString::Atoi(*Q[2])); StripAt = 0; } continue; }
			if (K == TEXT("trace")) { if (!Trace.IsEmpty()) { FFileHelper::SaveStringArrayToFile(Rows, *(TEXT("C:/Users/justi/Desktop/Shift Lead Unreal/build/shots/") + Trace + TEXT(".csv"))); Rows.Reset(); } Trace = R; continue; }
			if (K == TEXT("until")) { FString T; R.Split(TEXT(" "), &Until, &T); Limit = FCString::Atof(*T); return Tick(0); }
			if (K == TEXT("solve")) { bSolve = true; Limit = 40; return Tick(0); }
			if (K == TEXT("fps")) { if (R == TEXT("start")) { bFps = true; Ms.Reset(); } else { bFps = false; Ms.Sort(); double Sum = 0; for (float M : Ms) Sum += M; const int32 N = Ms.Num(); if (N) Out(FString::Printf(TEXT("Frames %s: %d, average %.2f ms, middle %.2f, slowest 1%% %.2f, slowest %.1f"), *R, N, Sum / N, Ms[N / 2], Ms[N * 99 / 100], Ms.Last())); } continue; }
			if (K == TEXT("quit")) { Out(TEXT("play done")); FPlatformMisc::RequestExit(false); return false; }
			GEngine->Exec(X, *C);
		}
		Out(TEXT("play done")); return false;
	}
};
FAutoConsoleCommandWithWorldAndArgs C8(TEXT("SL.Play"), TEXT("Plays a list of steps from a text file"), FCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	TSharedRef<FPlay> P = MakeShared<FPlay>(); P->W = W; if (!FFileHelper::LoadFileToStringArray(P->L, *FString::Join(A, TEXT(" ")))) { Out(TEXT("Play: No File")); return; }
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([P](float Dt) { return P->Tick(Dt); }));
}));
}
#endif
