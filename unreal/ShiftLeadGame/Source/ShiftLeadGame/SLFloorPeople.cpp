// Lane 5: the people who are on the floor from the start: two of the crew standing in the loop, and the driver in the forklift by the returns dock.
// They do no work yet. Models and clips: SLPeople. Numbers for the seat: handoff/9-people/src/parts.json.
#include "SLShared.h"
#include "SLPeople.h"
#include "ShiftLeadGame.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace
{
	// ---- numbers to tune: cm, degrees, seconds into the Idle clip ----
	struct FStand { const TCHAR* Who; double X, Y; float Yaw, Idle; const TCHAR* Model; };
	const FStand Stands[] = {                                        // open floor between the start and the washer, clear of every E spot, belt and robot cell
		{ TEXT("Crew, Blue Vest"), -240, -580, 120, 0, TEXT("Helper") },
		{ TEXT("Crew, Green Vest"), 860, -520, 165, 2.6f, TEXT("Crew") } };
	constexpr float Body = 40, Half = 112.5f;                        // the capsule the player bumps into
	const FVector Forklift(-1170, 2360, 0), Seat(0, -47, 44);         // the forklift he sits in, and his place in its own space (browser x 0, y .44, z -.47)
}

class FSLFloorPeople : public ISLSystem
{
	TArray<TWeakObjectPtr<AActor>> People;

	AActor* NewPerson(UWorld& W, USkeletalMeshComponent*& Mesh, UCapsuleComponent** Capsule)
	{
		FActorSpawnParameters P; P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; P.ObjectFlags |= RF_Transient;
		AActor* A = W.SpawnActor<AActor>(P); if (!A) return nullptr;
		Mesh = NewObject<USkeletalMeshComponent>(A); Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		if (Capsule)
		{
			UCapsuleComponent* C = *Capsule = NewObject<UCapsuleComponent>(A); C->InitCapsuleSize(Body, Half); C->SetCollisionProfileName(TEXT("BlockAllDynamic")); C->CanCharacterStepUpOn = ECB_No; C->SetCanEverAffectNavigation(false);
			A->SetRootComponent(C); C->RegisterComponent(); Mesh->SetupAttachment(C);
		}
		else A->SetRootComponent(Mesh);
		Mesh->RegisterComponent(); People.Add(A); return A;
	}

public:
	virtual void Begin(UWorld& W) override
	{
		// the driver first: no forklift in this map means it is not the plant, and nobody belongs here
		const UInstancedStaticMeshComponent* Truck = nullptr; FTransform At;
		for (TActorIterator<AActor> It(&W); It && !Truck; ++It)
		{
			TInlineComponentArray<UInstancedStaticMeshComponent*> Cs(*It);
			for (const UInstancedStaticMeshComponent* C : Cs)
				if (C->GetStaticMesh() && C->GetStaticMesh()->GetName().EndsWith(TEXT("Forklift_Body")))
					for (int32 i = 0; i < C->GetInstanceCount() && !Truck; i++) if (C->GetInstanceTransform(i, At, true) && FVector::Dist(At.GetLocation(), Forklift) < 50) Truck = C;
		}
		if (!Truck) return;
		USkeletalMeshComponent* Mesh = nullptr;
		if (AActor* A = NewPerson(W, Mesh, nullptr))
		{
			if (USLPersonAnim::Loop(Mesh, TEXT("Driver"), TEXT("Driver"), TEXT("Forklift"))) A->SetActorTransform(FTransform(FQuat::Identity, Seat, FVector(USLPersonAnim::Scale)) * At);
			else A->Destroy();
			UE_LOG(LogShiftLead, Log, TEXT("People: Driver At %s, Forklift Turned %.1f, Forklift Scale %.3f"), *A->GetActorLocation().ToString(), At.Rotator().Yaw, At.GetScale3D().X);
		}
		for (const FStand& S : Stands)
		{
			UCapsuleComponent* C = nullptr; AActor* A = NewPerson(W, Mesh, &C); if (!A) continue;
			A->SetActorLocationAndRotation(FVector(S.X, S.Y, Half), FRotator(0, S.Yaw, 0));
			USLPersonAnim* Anim = USLPersonAnim::Dress(Mesh, S.Model, S.Model, -Half); if (!Anim) { A->Destroy(); continue; }
			Anim->SetIdle(S.Idle);
			UE_LOG(LogShiftLead, Log, TEXT("People: %s At %.0f %.0f"), S.Who, S.X, S.Y);
		}
	}
	virtual void End() override { People.Reset(); }
};
SL_REGISTER(60, FSLFloorPeople)
