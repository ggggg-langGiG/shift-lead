// Lane 5: the light the pale floor throws back up onto people. The lamps hang straight above, so eyes, jaws and faces under a cap got almost nothing.
// Three far-off lights from a little below the floor, all round, so it is the same wherever somebody stands or turns: no torch, no jumps.
// They are on lighting channel 2: people (SLPeople.cpp) and the hall's floor are on it, and light from below never reaches the top of a floor.
// The other way round, the floor's Shine spots (tools/light_plant.py, highlights only) are on channels 1 and 2 too, so people get a faint highlight (.1) from them.
// The lead is pale and stands in the picture all the time: he has a weaker set of his own on channel 1. The close-ups use channel 1 too, so his set is off while one is open.
#include "SLShared.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

namespace
{
	// ---- numbers to tune ----
	float Strength = .55f;                                           // sl.PeopleFill: 0 turns it off
	float LeadStrength = .22f;                                       // sl.PeopleFillLead
	float Below = 12;                                                // sl.PeopleFillBelow: degrees below the horizon
	constexpr int32 Around = 3; constexpr float FirstYaw = 30, Far = 100000;
	const FLinearColor Warm(1, .9f, .76f);                           // the plant's own soft light, off a grey floor
	FAutoConsoleVariableRef V1(TEXT("sl.PeopleFill"), Strength, TEXT("Floor light on people"));
	FAutoConsoleVariableRef V3(TEXT("sl.PeopleFillLead"), LeadStrength, TEXT("Floor light on the lead"));
	FAutoConsoleVariableRef V2(TEXT("sl.PeopleFillBelow"), Below, TEXT("Floor light on people: degrees below the horizon"));
}

class FSLPeopleLight : public ISLSystem
{
	TWeakObjectPtr<AActor> Holder; TArray<TWeakObjectPtr<UPointLightComponent>> Lights; float Was = -1, WasLead = -1, WasBelow = -1;
	void Set(float Lead)
	{
		if (Was == Strength && WasLead == Lead && WasBelow == Below) return;
		Was = Strength; WasLead = Lead; WasBelow = Below;
		for (int32 i = 0; i < Lights.Num(); i++) if (UPointLightComponent* L = Lights[i].Get())
		{
			const float Cd = i < Around ? Strength : Lead;
			L->SetWorldLocation(FRotator(-Below, FirstYaw + i * 360.f / Around, 0).Vector() * Far); L->SetIntensity(Cd); L->SetVisibility(Cd > 0);
		}
	}
public:
	virtual void Begin(UWorld& W) override
	{
		FActorSpawnParameters P; P.ObjectFlags |= RF_Transient; AActor* A = W.SpawnActor<AActor>(P); if (!A) return;
		Holder = A; Lights.Reset(); Was = WasLead = WasBelow = -1; USceneComponent* Root = NewObject<USceneComponent>(A); A->SetRootComponent(Root); Root->RegisterComponent();
		for (int32 i = 0; i < Around * 2; i++)
		{
			UPointLightComponent* L = NewObject<UPointLightComponent>(A); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(Root);
			L->bUseInverseSquaredFalloff = false; L->LightFalloffExponent = .001f; L->SetIntensityUnits(ELightUnits::Unitless); L->SetAttenuationRadius(Far * 3); L->SetLightColor(Warm);
			L->SetCastShadows(false); L->SetSpecularScale(0); L->SetIndirectLightingIntensity(0); L->SetVolumetricScatteringIntensity(0); L->SetAffectTranslucentLighting(false);
			L->bAffectGlobalIllumination = false; L->bAffectReflection = false; L->SetLightingChannels(false, i >= Around, i < Around);
			L->RegisterComponent(); Lights.Add(L);
		}
		Set(LeadStrength);
	}
	virtual void Draw(FSLState&, float) override             // the close-ups stand far below the map; their system (order 40) changes the view while the screen is black, so his light goes and comes unseen
	{
		const AActor* A = Holder.Get(); const APlayerController* C = A ? A->GetWorld()->GetFirstPlayerController() : nullptr;
		const AActor* V = C ? C->GetViewTarget() : nullptr; Set(V && V->GetActorLocation().Z < -1500 ? 0 : LeadStrength);
	}
	virtual void End() override { Lights.Reset(); if (AActor* A = Holder.Get()) A->Destroy(); }
};
SL_REGISTER(61, FSLPeopleLight)
