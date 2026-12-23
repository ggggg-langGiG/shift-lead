#include "SLShared.h"
#include "Engine/World.h"
#include "Engine/Engine.h"

static TArray<TPair<int32, USLSim::FMake>>& SLMakers() { static TArray<TPair<int32, USLSim::FMake>> A; return A; }

void USLSim::Register(int32 Order, FMake Make) { SLMakers().Emplace(Order, MoveTemp(Make)); }

USLSim* USLSim::Get(const UObject* C)
{
	UWorld* W = GEngine ? GEngine->GetWorldFromContextObject(C, EGetWorldErrorMode::ReturnNull) : nullptr;
	return W ? W->GetSubsystem<USLSim>() : nullptr;
}

bool USLSim::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* W = Cast<UWorld>(Outer);
	return W && W->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
}

void USLSim::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	TArray<TPair<int32, FMake>> Sorted = SLMakers();
	Sorted.StableSort([](const TPair<int32, FMake>& A, const TPair<int32, FMake>& B) { return A.Key < B.Key; });
	for (auto& M : Sorted) Parts.Add(M.Value());
	for (auto& P : Parts) P->Begin(World);
}

void USLSim::Deinitialize() { for (auto& P : Parts) P->End(); Parts.Empty(); Super::Deinitialize(); }

void USLSim::StartShift() { Left = 0; for (auto& P : Parts) P->ResetShift(S); S.bRunning = true; }

void USLSim::StepOnce(float Dt) { for (auto& P : Parts) P->Step(S, Dt); }

void USLSim::StepFor(float Seconds) { for (float t = 0; t < Seconds && S.bRunning; t += 1.f / 60) StepOnce(1.f / 60); }

void USLSim::Tick(float Dt)
{
	Super::Tick(Dt);
	if (S.bRunning && !S.bPaused)
	{
		Left = FMath::Min(Left + Dt, 0.25f);
		while (Left >= 1.f / 60 && S.bRunning) { StepOnce(1.f / 60); Left -= 1.f / 60; }
	}
	for (auto& P : Parts) P->Draw(S, Dt);
}
