// Lane 3: the lead (you), with camera, keys, E and the belt hop. Replaces the Blueprints BP_Lead and BP_PlantMode.
// Lane 5: set the map's game mode to SLGameMode. Lane 4 needs nothing from here: everything it reads is in SLShift.h.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/GameModeBase.h"
#include "SLShared.h"
#include "SLPlayer.generated.h"

class UStaticMeshComponent;
class USLPersonAnim;

UENUM() enum class ESLJob : uint8 { None, Station, Hopper, Pallet, Dose, Spill, Tote, Motor };
struct FSLJob { ESLJob Kind = ESLJob::None; int32 Index = -1; bool bAct = false; FString Text; };   // bAct: E does something here

UCLASS()
class SHIFTLEADGAME_API ASLLead : public ACharacter
{
	GENERATED_BODY()
public:
	ASLLead();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void CalcCamera(float Dt, FMinimalViewInfo& Out) override;
	virtual void FellOutOfWorld(const UDamageType& Type) override;
	void Control(APlayerController& PC, float Dt);   // called by the controller once a frame, after it has read the keys
	FSLJob FindJob(FSLState& S) const;               // what E would do from here
	void Use(FSLState& S);                           // presses E
	bool TryHop(const FVector& Dir);                 // Dir: the way the keys push, flat and unit length
	bool HopAhead();                                 // tests: sprint and hop the way the camera looks
	bool IsHopping() const { return bHop; }
private:
	bool GrabBad(FSLState& S, APlayerController& PC);
	ESLStation Pick(APlayerController& PC) const;
	void SetBox(bool bShow);
	void Animate(const FSLState* S);                 // tells the body what the lead is doing
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Box;
	UPROPERTY() TObjectPtr<USLPersonAnim> Person;    // empty: the grey stand-in with its own animation
	float Dist = 420, CurDist = 420, Side = 1; bool bFirstPerson = false; float Fov = 70;
	bool bHop = false; float HopT = 0, HopLen = 1; FVector HopFrom = FVector::ZeroVector, HopTo = FVector::ZeroVector;
	float TakeLeft = 0, LoadLeft = 0, FallT = 0; bool bSprint = false; ESLStation Selected = ESLStation::Num;
};

UCLASS()
class SHIFTLEADGAME_API ASLController : public APlayerController
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override;
	virtual void PlayerTick(float Dt) override;
};

UCLASS()
class SHIFTLEADGAME_API ASLGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ASLGameMode();
};
