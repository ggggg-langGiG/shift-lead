// Lane 3: people. One animation class in C++ for the lead, the helper and the coworker; no Blueprint needed.
// Use: Dress() once, then once a frame SetMove(), SetAir() and SetCarry(). Everything else happens by itself, mostly off the game thread.
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "SLPeople.generated.h"

class UAnimSequence;
class USkeletalMeshComponent;

enum class ESLClip : uint8 { Idle, Walk, Run, Carry, Jump, Num };

// What the drawing of one frame needs. Worked out on the game thread, read on a worker thread.
struct FSLPersonFrame
{
	const UAnimSequence* Clip[(int32)ESLClip::Num] = {};
	float IdleT = 0, CarryT = 0, JumpT = 0, Phase = 0;              // seconds, seconds, seconds, 0 to 1 (left foot lands at 0, right at .5)
	float Move = 0, RunShare = 0, Air = 0, Carry = 0;               // 0 to 1
	float Stride = 1, LegYaw = 0, Size = 1;                         // step length against the clip, degrees to the right, game size against the model's
	FVector Box = FVector::ZeroVector; float BoxHalf = 0;           // middle of the box in the mesh's own space, half its width in game cm
};

UCLASS(Transient, NotBlueprintable)
class SHIFTLEADGAME_API USLPersonAnim : public UAnimInstance
{
	GENERATED_BODY()
public:
	// Puts a person on Me: /Game/ShiftLead/People/<Folder>/SK_<Name> with clips A_<Name>_Idle and so on. FeetZ: the floor, in cm against Me's parent.
	// Returns null and leaves Me as it was when the model is missing or is not a person standing up.
	static USLPersonAnim* Dress(USkeletalMeshComponent* Me, const FString& Folder, const FString& Name, float FeetZ);
	// Plays one clip of a person over and over, and nothing else (the driver in the seat). Where Me stands and how big it is stays the caller's.
	static bool Loop(USkeletalMeshComponent* Me, const FString& Folder, const FString& Name, const FString& Clip);
	static constexpr float Scale = 1.25f;                            // game size against the model's, for everybody

	void SetMove(const FVector& WorldVelocity) { Velocity = WorldVelocity; }              // cm/s; only the flat part counts
	void SetIdle(float Seconds) { F.IdleT = Seconds; }                                   // where in the Idle clip to begin, so two people do not move as one
	void SetAir(bool bInAir, float U) { bAir = bInAir; AirU = U; }                         // U: 0 just off the floor, .5 highest, 1 about to land
	void SetCarry(bool bOn, const FVector& Middle, float HalfWidth) { bCarry = bOn; BoxAt = Middle; BoxHalf = HalfWidth; }   // Middle against Me's parent

	virtual void NativeUpdateAnimation(float Dt) override;
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
private:
	UPROPERTY(Transient) TArray<TObjectPtr<UAnimSequence>> Clips;    // keeps them loaded
	FVector Velocity = FVector::ZeroVector, BoxAt = FVector::ZeroVector; float AirU = 0, BoxHalf = 0, Speed = 0, LandT = 0, WalkSpeed = 0, RunSpeed = 0; bool bAir = false, bCarry = false, bBack = false, bLanding = false;
	FSLPersonFrame F;
};
