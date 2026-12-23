// Lane 5: console commands that press real keys and print the state, so the game can be tested without a person at it.
#include "SLShared.h"
#include "SLShift.h"
#include "SLPlayer.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"

#if !UE_BUILD_SHIPPING
using FSLCmd = FConsoleCommandWithWorldAndArgsDelegate;

static void SLPress(UWorld* W, const FKey& Key, EInputEvent Event, float Amount)
{
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(W, 0))
		PC->InputKey(FInputKeyEventArgs(nullptr, INPUTDEVICEID_NONE, Key, Event, Amount, false, FPlatformTime::Cycles64()));
}

static FAutoConsoleCommandWithWorldAndArgs CmdSLKey(TEXT("SL.Key"), TEXT("SL.Key W 1 holds a key down, SL.Key W 0 lets it go"), FSLCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (A.Num() > 1) { const bool b = A[1] != TEXT("0"); SLPress(W, FKey(*A[0]), b ? IE_Pressed : IE_Released, b ? 1.f : 0.f); }
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLMouse(TEXT("SL.Mouse"), TEXT("Moves the mouse this many pixels: right, up"), FSLCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (A.Num() > 1) { SLPress(W, EKeys::MouseX, IE_Axis, FCString::Atof(*A[0])); SLPress(W, EKeys::MouseY, IE_Axis, FCString::Atof(*A[1])); }
}));

static FAutoConsoleCommandWithWorldAndArgs CmdSLState(TEXT("SL.State"), TEXT("Prints where the lead is and how the shift stands"), FSLCmd::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(W, 0); APawn* P = PC ? PC->GetPawn() : nullptr; USLSim* Sim = USLSim::Get(W);
	if (!P || !Sim) { UE_LOG(LogTemp, Display, TEXT("SL State: No Lead Or No Shift")); return; }
	const FSLState& S = Sim->S; const ASLLead* L = Cast<ASLLead>(P); const FVector At = P->GetActorLocation(), Cam = PC->PlayerCameraManager->GetCameraLocation();
	UE_LOG(LogTemp, Display, TEXT("SL State %s | %s at %.0f %.0f feet %.1f speed %.0f yaw %.1f pitch %.1f hop %d | camera %.0f %.0f %.0f, %.0f away, fov %.1f, first %d | running %d T %.2f %s racked %d/%d morale %.0f write-ups %d boxes %d carrying %d hopper %.0f decapper %d | \"%s\""),
		A.Num() ? *A[0] : TEXT("-"), *P->GetClass()->GetName(), At.X, At.Y, At.Z - P->GetSimpleCollisionHalfHeight(), P->GetVelocity().Size2D(), PC->GetControlRotation().Yaw, FRotator::NormalizeAxis(PC->GetControlRotation().Pitch), L && L->IsHopping(),
		Cam.X, Cam.Y, Cam.Z, FVector::Dist(Cam, At), PC->PlayerCameraManager->GetFOVAngle(), SLShift::Settings(W).bFirstPerson, S.bRunning, S.T, *SLShift::ClockText(S), S.Racked, S.Quota, S.Morale, S.WriteUps, S.CapBoxes, S.bCarryingCaps, S.CapHopper,
		(int32)S.M[(int32)ESLStation::Decap].State, *SLShift::Prompt(W));
}));
#endif
