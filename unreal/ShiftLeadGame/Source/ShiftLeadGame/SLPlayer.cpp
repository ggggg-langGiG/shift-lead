// Lane 3: the lead. Numbers: HOW-THE-GAME-WORKS section 15, tools/setup_walk.py, shift-lead/js/player.js and game.js (nearest).
#include "SLPlayer.h"
#include "SLPeople.h"
#include "SLShift.h"
#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Animation/AnimInstance.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Engine/Engine.h"
#include "Engine/HitResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/PlayerInput.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "InputCoreTypes.h"
#include "UObject/ConstructorHelpers.h"

namespace SLLeadPlace
{
	constexpr float Tall = 225, Half = Tall / 2, Body = 45, Eye = 210, Shoulder = 115;
	// footprints in game metres: middle x, z, half sizes, height
	struct FBoxAt { float X, Z, HX, HZ, H; };
	const FBoxAt St[(int32)ESLStation::Num] = {
		{ 1, 9.465f, 3.2f, 2.535f, 1.3f }, { -16.4f, 5.25f, 1.55f, 2.15f, 2.6f }, { -4.925f, -1.4f, 1.4f, 1.3f, 2.4f }, { -17.4f, -8.5f, 1.625f, 2.9f, 2.6f },
		{ -12.15f, -12.5f, 2.6f, 1.7f, 3.2f }, { -4.5f, -12.5f, 2.5f, 3, 3.4f }, { .5f, -12.5f, 2.5f, 3, 3.4f }, { 5.5f, -12.5f, 2.5f, 3, 3.4f }, { 10.5f, -12.5f, 2.5f, 3, 3.4f },
		{ 14.725f, -8, 1.625f, 2.9f, 3 }, { 15, -3.5f, 1.4f, 1.8f, 2.8f }, { 14.05f, 3, 2.3f, .8f, 1.4f }, { 15, 9.465f, 3.2f, 2.535f, 1.3f } };
	const FBoxAt Stairs[2] = { { 15, -.15f, 2.77f, .75f, 2.135f }, { -8.5f, 1.5f, .75f, 2.77f, 2.135f } };
	const FBoxAt Hopper = { 18.625f, -6.4f, 1.1f, 1.1f, 3 }, Pallet = { 18.625f, -9.2f, .65f, .65f, 1 }, Tote = { 12.653f, 4.65f, .665f, .665f, 1 };
	const FBoxAt Spill = { 11.7f, 3, 1.2f, 1.6f, .5f };     // where bottles land off the end of the reject lane
	const FBoxAt Dose = { 2.4f, -10.2f, 0, 0, 1 };
	const FBoxAt Motor[3] = { { -5.8f, 14.96f, .3f, .3f, .6f }, { 7.11f, 11.9f, .3f, .3f, .6f }, { 19.9f, 15.08f, .3f, .3f, .6f } };
	// the belt: x, z and metres along it
	const float Belt[][3] = {
		{ 1.f, 9.f, 0.f }, { -14.9f, 9.f, 15.9f }, { -15.252f, 8.977f, 16.252f }, { -15.556f, 8.906f, 16.565f }, { -15.814f, 8.789f, 16.848f }, { -16.025f, 8.625f, 17.115f },
		{ -16.189f, 8.414f, 17.383f }, { -16.306f, 8.156f, 17.666f }, { -16.377f, 7.852f, 17.979f }, { -16.4f, 7.5f, 18.331f }, { -16.4f, 5.25f, 20.581f }, { -16.4f, 3.f, 22.831f },
		{ -16.377f, 2.648f, 23.183f }, { -16.306f, 2.344f, 23.496f }, { -16.189f, 2.086f, 23.779f }, { -16.025f, 1.875f, 24.046f }, { -15.814f, 1.711f, 24.314f }, { -15.556f, 1.594f, 24.597f },
		{ -15.252f, 1.523f, 24.91f }, { -14.9f, 1.5f, 25.262f }, { -6.375f, 1.5f, 33.787f }, { -6.035f, 1.477f, 34.127f }, { -5.741f, 1.409f, 34.43f }, { -5.491f, 1.296f, 34.703f },
		{ -5.287f, 1.138f, 34.962f }, { -5.129f, 0.934f, 35.22f }, { -5.016f, 0.684f, 35.494f }, { -4.948f, 0.39f, 35.796f }, { -4.925f, 0.05f, 36.137f }, { -4.925f, -1.4f, 37.587f },
		{ -4.925f, -2.85f, 39.037f }, { -4.948f, -3.19f, 39.377f }, { -5.016f, -3.484f, 39.68f }, { -5.129f, -3.734f, 39.953f }, { -5.287f, -3.937f, 40.212f }, { -5.491f, -4.096f, 40.47f },
		{ -5.741f, -4.209f, 40.744f }, { -6.035f, -4.277f, 41.046f }, { -6.375f, -4.3f, 41.387f }, { -16.375f, -4.3f, 51.387f }, { -16.68f, -4.32f, 51.692f }, { -16.944f, -4.381f, 51.963f },
		{ -17.167f, -4.483f, 52.208f }, { -17.35f, -4.625f, 52.44f }, { -17.492f, -4.808f, 52.672f }, { -17.594f, -5.031f, 52.917f }, { -17.655f, -5.295f, 53.188f }, { -17.675f, -5.6f, 53.493f },
		{ -17.675f, -8.5f, 56.393f }, { -17.675f, -11.4f, 59.293f }, { -17.658f, -11.658f, 59.552f }, { -17.606f, -11.881f, 59.781f }, { -17.52f, -12.07f, 59.989f }, { -17.4f, -12.225f, 60.185f },
		{ -17.245f, -12.345f, 60.381f }, { -17.056f, -12.431f, 60.588f }, { -16.833f, -12.483f, 60.818f }, { -16.575f, -12.5f, 61.076f }, { -12.15f, -12.5f, 65.501f }, { -4.5f, -12.5f, 73.151f },
		{ 0.5f, -12.5f, 78.151f }, { 5.5f, -12.5f, 83.151f }, { 10.5f, -12.5f, 88.151f }, { 13.5f, -12.5f, 91.151f }, { 13.852f, -12.477f, 91.503f }, { 14.156f, -12.406f, 91.816f },
		{ 14.414f, -12.289f, 92.099f }, { 14.625f, -12.125f, 92.367f }, { 14.789f, -11.914f, 92.634f }, { 14.906f, -11.656f, 92.917f }, { 14.977f, -11.352f, 93.23f }, { 15.f, -11.f, 93.582f },
		{ 15.f, -8.f, 96.582f }, { 15.f, -3.5f, 101.082f }, { 15.f, 3.f, 107.582f }, { 15.f, 9.f, 113.582f } };
	constexpr int32 NumBelt = UE_ARRAY_COUNT(Belt);

	inline float Away(const FVector2D& P, const FBoxAt& B) { return FVector2D(FMath::Max(FMath::Abs(P.X - B.X) - B.HX, 0.), FMath::Max(FMath::Abs(P.Y - B.Z) - B.HZ, 0.)).Size(); }
	inline FVector2D Metres(const FVector& L) { return FVector2D(L.X / 100, L.Y / 100); }
	float FromBelt(const FVector2D& P)                       // metres from the middle of the belt
	{
		double Best = 1e9;
		for (int32 i = 0; i + 1 < NumBelt; i++)
		{
			const FVector2D A(Belt[i][0], Belt[i][1]), D = FVector2D(Belt[i + 1][0], Belt[i + 1][1]) - A;
			const double U = FMath::Clamp(FVector2D::DotProduct(P - A, D) / FMath::Max(D.SizeSquared(), 1e-9), 0., 1.);
			Best = FMath::Min(Best, (P - A - D * U).SizeSquared());
		}
		return FMath::Sqrt(Best);
	}
	inline bool OnBelt(const FVector2D& P) { return FromBelt(P) < .42f; }
	FVector BeltAt(float S)                                  // cm, on top of the belt
	{
		int32 i = 0; while (i + 2 < NumBelt && Belt[i + 1][2] < S) i++;
		const float U = FMath::Clamp((S - Belt[i][2]) / (Belt[i + 1][2] - Belt[i][2]), 0.f, 1.f);
		return SLPos(FMath::Lerp(Belt[i][0], Belt[i + 1][0], U), 1.02, FMath::Lerp(Belt[i][1], Belt[i + 1][1], U));
	}
	inline float Smooth(float U) { U = FMath::Clamp(U, 0.f, 1.f); return U * U * (3 - 2 * U); }
}

ASLLead::ASLLead()
{
	using namespace SLLeadPlace;
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(Body, Half);
	bUseControllerRotationYaw = true; bUseControllerRotationPitch = bUseControllerRotationRoll = false;
	JumpMaxHoldTime = 0;

	UCharacterMovementComponent* M = GetCharacterMovement();
	M->bOrientRotationToMovement = false; M->MaxWalkSpeed = 650; M->JumpZVelocity = 700; M->GravityScale = 2000.f / 980; M->MaxStepHeight = 50;
	M->MaxAcceleration = 6000; M->BrakingDecelerationWalking = 6000; M->BrakingDecelerationFalling = 1500; M->AirControl = .6f;

	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Man(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> Anim(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	USkeletalMeshComponent* Me = GetMesh();
	if (Man.Object) Me->SetSkeletalMeshAsset(Man.Object);
	if (Anim.Class) Me->SetAnimInstanceClass(Anim.Class);
	Me->SetRelativeLocationAndRotation(FVector(0, 0, -Half), FRotator(0, -90, 0)); Me->SetRelativeScale3D(FVector(Tall / 183));

	Box = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CapBoxInHands"));
	Box->SetupAttachment(GetCapsuleComponent()); Box->SetRelativeLocation(FVector(62, 0, 12)); Box->SetRelativeRotation(FRotator(0, 90, 0));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision); Box->SetVisibility(false);
	if (Cube.Object) { Box->SetStaticMesh(Cube.Object); Box->SetRelativeScale3D(FVector(.6f, .4f, .5f)); }
}

void ASLLead::BeginPlay()
{
	Super::BeginPlay();
	Person = USLPersonAnim::Dress(GetMesh(), TEXT("Lead"), TEXT("Lead"), -SLLeadPlace::Half - 2.2f);   // Unreal keeps a walker 2.2 cm above the floor: the shoes go down to it; the stand-in stays when this fails
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)   // carry the real cap box when the map has loose ones
		if (It->ActorHasTag(TEXT("SLPart")) && It->ActorHasTag(TEXT("CapBox")) && It->GetStaticMeshComponent() && It->GetStaticMeshComponent()->GetStaticMesh())
		{
			Box->SetStaticMesh(It->GetStaticMeshComponent()->GetStaticMesh()); Box->SetRelativeScale3D(FVector(1)); break;
		}
	if (Controller) Controller->SetControlRotation(FRotator(-FMath::RadiansToDegrees(.12f), GetActorRotation().Yaw, 0));
}

void ASLLead::SetBox(bool bShow) { if (Box && Box->IsVisible() != bShow) Box->SetVisibility(bShow); }

void ASLLead::FellOutOfWorld(const UDamageType& Type)        // never lose the player: back to the middle of the floor
{
	GetCharacterMovement()->StopMovementImmediately(); SetActorLocation(FVector(300, -200, SLLeadPlace::Half + 10), false, nullptr, ETeleportType::TeleportPhysics);
}

void ASLLead::Animate(const FSLState* S)
{
	if (!Person) return;
	const UCharacterMovementComponent* M = GetCharacterMovement(); const FVector V = M->Velocity;
	Person->SetMove(bHop ? (HopTo - HopFrom) / HopLen : V);
	const bool bFalling = !bHop && M->IsFalling(), bAir = bHop || (bFalling && (V.Z > 50 || FallT > .1f));   // not for a step down
	Person->SetAir(bAir, bHop ? HopT / HopLen : .5f - V.Z / (2 * M->JumpZVelocity));
	Person->SetCarry(S && S->bCarryingCaps, Box->GetRelativeLocation(), Box->CalcBounds(Box->GetRelativeTransform()).BoxExtent.Y);
}

// ---------- once a frame ----------
void ASLLead::Tick(float Dt)
{
	using namespace SLLeadPlace;
	Super::Tick(Dt);
	USLSim* Sim = USLSim::Get(this); FSLState* S = Sim ? &Sim->S : nullptr;
	FallT = !bHop && GetCharacterMovement()->IsFalling() ? FallT + Dt : 0;
	if (S && S->bPaused && S->bRunning) { Animate(S); return; }

	if (bHop)
	{
		HopT += Dt; const float U = FMath::Min(1.f, HopT / HopLen);
		SetActorLocation(FMath::Lerp(HopFrom, HopTo, U) + FVector(0, 0, 145 * FMath::Sin(PI * U)), false, nullptr, ETeleportType::TeleportPhysics);
		if (U >= 1)
		{
			bHop = false; UCharacterMovementComponent* M = GetCharacterMovement();
			M->SetComponentTickEnabled(true); M->SetMovementMode(MOVE_Walking); M->Velocity = (HopTo - HopFrom).GetSafeNormal2D() * M->MaxWalkSpeed;
		}
	}
	const FVector2D P = Metres(GetActorLocation()); const float Feet = GetActorLocation().Z - Half;
	if (bHop || (Feet > 50 && OnBelt(P) && Away(P, Stairs[0]) > 0 && Away(P, Stairs[1]) > 0)) SLShift::HoppedBelt(this);

	if (TakeLeft > 0) TakeLeft -= Dt;
	if (LoadLeft > 0 && (LoadLeft -= Dt) <= 0 && S && S->bCarryingCaps)
	{
		S->CapHopper = 100; S->bCarryingCaps = false; Sim->OnLog.Broadcast(TEXT("Loaded The Cap Hopper. The Overhead Conveyor Feeds The Capper.")); Sim->OnSound.Broadcast(ESLSound::Good);
	}
	SetBox(S && S->bCarryingCaps && TakeLeft < .25f);
	const FVector Hold = Person && !bFirstPerson ? FVector(46, 0, 20) : FVector(62, 0, 12);   // from behind: where the arms reach it
	if (Box && (Box->IsVisible() || Person))                 // up from the pallet, or up and into the hopper
		Box->SetRelativeLocation(Hold + FVector(0, 0, -60 * Smooth(TakeLeft / .25f) + (LoadLeft > 0 ? 90 * Smooth(1 - LoadLeft / .5f) : 0)));
	Animate(S);
}

void ASLLead::Control(APlayerController& PC, float Dt)
{
	USLSim* Sim = USLSim::Get(this); FSLState* S = Sim ? &Sim->S : nullptr;
	const bool bCloseUp = SLShift::InCloseUp(this), bStill = bCloseUp || (S && S->bPaused) || (S && !S->bRunning && SLShift::HasScreens(this));
	const bool bBusy = bHop || TakeLeft > 0 || LoadLeft > 0;

	FSLSettings Set = SLShift::Settings(this); Fov = Set.Fov; bFirstPerson = Set.bFirstPerson;
	if (!bStill && PC.WasInputKeyJustPressed(EKeys::V)) { bFirstPerson = Set.bFirstPerson = !bFirstPerson; SLShift::SetSettings(this, Set); }

	FRotator Look = PC.GetControlRotation(); float Pitch = FRotator::NormalizeAxis(Look.Pitch);
	const bool bMouse = !bStill && !PC.bShowMouseCursor && PC.PlayerInput;
	if (bMouse)
	{
		const float X = PC.PlayerInput->GetRawKeyValue(EKeys::MouseX), Y = PC.PlayerInput->GetRawKeyValue(EKeys::MouseY);
		if (FMath::Abs(X) < 400 && FMath::Abs(Y) < 400)      // drop the odd jump of the pointer
		{
			const float K = FMath::RadiansToDegrees(.0025f * Set.Sensitivity); Look.Yaw += X * K; Pitch += Y * K * .85f;
		}
		if (PC.WasInputKeyJustPressed(EKeys::MouseScrollUp)) Dist = FMath::Max(220.f, Dist - 50);
		if (PC.WasInputKeyJustPressed(EKeys::MouseScrollDown)) Dist = FMath::Min(800.f, Dist + 50);
	}
	Look.Pitch = bFirstPerson ? FMath::Clamp(Pitch, -68.75f, 68.75f) : FMath::Clamp(Pitch, -37.24f, 17.19f); Look.Roll = 0;
	PC.SetControlRotation(Look); FaceRotation(Look, Dt);

	auto Down = [&PC](const FKey& A, const FKey& B) { return PC.IsInputKeyDown(A) || PC.IsInputKeyDown(B); };
	const float F = float(Down(EKeys::W, EKeys::Up)) - float(Down(EKeys::S, EKeys::Down)), R = float(Down(EKeys::D, EKeys::Right)) - float(Down(EKeys::A, EKeys::Left));
	const FRotationMatrix Flat(FRotator(0, Look.Yaw, 0));
	const FVector Dir = (Flat.GetUnitAxis(EAxis::X) * F + Flat.GetUnitAxis(EAxis::Y) * R).GetSafeNormal();
	const bool bCarry = S && S->bCarryingCaps;
	bSprint = Down(EKeys::LeftShift, EKeys::RightShift) && !bCarry;
	GetCharacterMovement()->MaxWalkSpeed = 650 * (1 + .1f * (S ? S->Up[(int32)ESLUpgrade::Boots] : 0)) * (bSprint ? 1.6f : 1);

	if (!bStill && !bBusy)
	{
		if (!Dir.IsZero()) AddMovementInput(Dir);
		if (PC.WasInputKeyJustPressed(EKeys::SpaceBar) && !(GetCharacterMovement()->IsMovingOnGround() && TryHop(Dir))) Jump();
	}
	if (PC.WasInputKeyJustReleased(EKeys::SpaceBar) || bStill) StopJumping();

	FString Text;
	if (S && S->bRunning && !bStill && !bBusy)
	{
		if (PC.WasInputKeyJustPressed(EKeys::E)) Use(*S);
		if (bMouse && PC.WasInputKeyJustPressed(EKeys::LeftMouseButton) && !GrabBad(*S, PC)) Selected = Pick(PC);
		if (!SLShift::InCloseUp(this)) Text = FindJob(*S).Text;
	}
	SLShift::SetPlayerText(this, Text, Selected);
	if (GEngine && S && !SLShift::HasScreens(this))          // until lane 4's screens are in: plain debug text
	{
		GEngine->AddOnScreenDebugMessage(7301, .2f, FColor::Yellow, FString::Printf(TEXT("Shift %d   %s   Racked %d / %d   Defects %d   Morale %d   Write-Ups %d"), S->Shift, *SLShift::ClockText(*S), S->Racked, S->Quota, S->Defects, FMath::RoundToInt(S->Morale), S->WriteUps));
		GEngine->AddOnScreenDebugMessage(7302, .2f, FColor::White, Text);
	}
}

// ---------- camera ----------
void ASLLead::CalcCamera(float Dt, FMinimalViewInfo& Out)
{
	using namespace SLLeadPlace;
	const FRotator Look = Controller ? Controller->GetControlRotation() : GetActorRotation(); const FRotationMatrix M(Look);
	const FVector Pivot = GetActorLocation() + FVector(0, 0, Eye - Half);
	Out.Rotation = Look; Out.AspectRatio = 16.f / 9; Out.bConstrainAspectRatio = false; Out.AspectRatioAxisConstraint = AspectRatio_MaintainYFOV;
	const float Upright = bFirstPerson ? Fov : 55;            // the numbers are vertical, Unreal wants the width at 16:9
	Out.FOV = FMath::RadiansToDegrees(2 * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(Upright) / 2) * Out.AspectRatio));
	if (bFirstPerson) { Out.Location = Pivot; GetMesh()->SetOwnerNoSee(true); Box->SetOwnerNoSee(false); CurDist = Dist; return; }

	FCollisionQueryParams Q(FName(TEXT("SLCamera")), false, this); FHitResult Hit; const FCollisionShape Ball = FCollisionShape::MakeSphere(14);
	const FVector Right = M.GetUnitAxis(EAxis::Y), Back = -M.GetUnitAxis(EAxis::X);
	const float WantSide = GetWorld()->SweepSingleByChannel(Hit, Pivot, Pivot + Right * Shoulder, FQuat::Identity, ECC_Camera, Ball, Q) ? Hit.Time : 1;
	Side = WantSide < Side ? WantSide : FMath::Min(WantSide, Side + (WantSide - Side) * FMath::Min(1.f, 5 * Dt));
	const FVector From = Pivot + Right * Shoulder * Side;
	const float Want = GetWorld()->SweepSingleByChannel(Hit, From, From + Back * Dist, FQuat::Identity, ECC_Camera, Ball, Q) ? Dist * Hit.Time : Dist;
	CurDist = Want < CurDist ? Want : CurDist + (Want - CurDist) * FMath::Min(1.f, 5 * Dt);
	Out.Location = From + Back * CurDist;
	Out.Location.Z = FMath::Max(Out.Location.Z, GetActorLocation().Z - Half + 35);
	const bool bClose = CurDist < 90; GetMesh()->SetOwnerNoSee(bClose); Box->SetOwnerNoSee(bClose);
}

// ---------- the belt hop ----------
bool ASLLead::TryHop(const FVector& Dir)
{
	using namespace SLLeadPlace;
	if (!bSprint || Dir.IsZero() || !Controller) return false;
	if (FVector::DotProduct(Dir, FRotationMatrix(FRotator(0, Controller->GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::X)) < .3f) return false;   // you have to face the belt
	const FVector Here = GetActorLocation(); if (Here.Z - Half > 30) return false;
	auto At = [&](float M) { return Here + Dir * M * 100; };
	float Start = -1;
	for (float M = .2f; M <= 1.4f; M += .1f) if (OnBelt(Metres(At(M)))) { Start = M; break; }
	if (Start < 0) return false;
	FCollisionQueryParams Q(FName(TEXT("SLHop")), false, this); UWorld* W = GetWorld();
	auto Clear = [&](const FVector& V)                       // room to stand here, on the floor and off the belt
	{
		if (FromBelt(Metres(V)) < .42f + Body / 100) return false;
		const FVector C(V.X, V.Y, Half + 6);
		if (W->OverlapBlockingTestByChannel(C, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Body, Half), Q)) return false;
		FHitResult H; return W->LineTraceSingleByChannel(H, C, C - FVector(0, 0, Half + 40), ECC_Pawn, Q);
	};
	for (float M = .1f; M <= 5; M += .1f)
	{
		const FVector V = At(M); const FVector2D P = Metres(V);
		for (const FBoxAt& B : St) if (Away(P, B) < .3f) return false;          // a machine in the way: just a jump
		for (const FBoxAt& B : Stairs) if (Away(P, B) < .3f) return false;
		if (W->OverlapBlockingTestByChannel(FVector(V.X, V.Y, 175), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(28), Q)) return false;   // over the guide rails, which end at 142
		if (M > Start && Clear(V))
		{
			const FVector Further = At(M + .15f); HopTo = Clear(Further) ? Further : V;
			HopFrom = FVector(Here.X, Here.Y, Half + 3); HopTo.Z = Half + 3; HopT = 0; HopLen = FMath::Max(.62f, float(FVector::Dist2D(HopFrom, HopTo)) / 650);
			bHop = true; UCharacterMovementComponent* Move = GetCharacterMovement();
			Move->StopMovementImmediately(); Move->SetMovementMode(MOVE_Falling); Move->SetComponentTickEnabled(false);   // "falling" so the jump animation plays
			return true;
		}
	}
	return false;
}

bool ASLLead::HopAhead() { if (bHop) return false; bSprint = true; return TryHop(FRotationMatrix(FRotator(0, GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::X)); }

// ---------- E ----------
FSLJob ASLLead::FindJob(FSLState& S) const
{
	using namespace SLLeadPlace;
	const FVector2D P = Metres(GetActorLocation()); FSLJob Best; float BestScore = 1e9f;
	// First: how pressing it is. Broken 10, full bins 5, the rest 0 to 3, nothing to do here -5. Within one level the nearest wins.
	auto Offer = [&](float D, float Reach, float First, ESLJob Kind, int32 i, bool bAct, const FString& T)
	{
		if (D > Reach || D - First >= BestScore) return;
		BestScore = D - First; Best.Kind = Kind; Best.Index = i; Best.bAct = bAct; Best.Text = bAct ? TEXT("E ") + T : T;
	};
	const FString WashLevels = FString::Printf(TEXT(" (Wash %d%%, Rinse %d%%)"), FMath::RoundToInt(S.ChemTank), FMath::RoundToInt(S.RinseTank));
	const bool bWashDown = S.Mach(ESLStation::Chem).State != ESLMachState::Ok || S.Mach(ESLStation::Rinse).State != ESLMachState::Ok;
	const float WashFirst = bWashDown ? 10 : FMath::Min(S.ChemTank, S.RinseTank) < 35 ? 3 : 0;
	const FString WashText = (bWashDown ? TEXT("Washer Stopped: Dose It") : TEXT("Dose The Washer")) + WashLevels;

	for (int32 i = 0; i < (int32)ESLStation::Num; i++)
	{
		const ESLStation K = (ESLStation)i; const FSLMachine& M = S.M[i]; const float D = Away(P, St[i]), Reach = K == ESLStation::Decap ? 3.2f : 2;
		const FString Name = SLShift::StationName(K); const bool bDown = M.State != ESLMachState::Ok;
		auto Say = [&](float First, bool bAct, const FString& T) { Offer(D, Reach, First, ESLJob::Station, i, bAct, T); };
		if (K >= ESLStation::Pre && K <= ESLStation::Ozone) { Offer(D + .3f, Reach + .3f, WashFirst, ESLJob::Dose, (int32)ESLStation::Chem, true, WashText); continue; }
		if (K == ESLStation::Reject)
		{
			const int32 N = M.Held.Num();
			if (N) Say(bDown ? 10 : 2, true, FString::Printf(TEXT("Cap The %d Bottle%s In The Reject Lane%s"), N, N > 1 ? TEXT("s") : TEXT(""), bDown ? TEXT(" (Filler Stopped)") : TEXT("")));
			else Say(-5, false, TEXT("Reject Lane: Empty"));
			continue;
		}
		if (K == ESLStation::Sniff)
		{
			const int32 Pct = SLShift::BinPct(S, K); const FString Bin = FString::Printf(TEXT("Empty The Sniffer Reject Bin (%d%% Full)"), Pct);
			if (M.State == ESLMachState::Jam) Say(10, true, FString::Printf(TEXT("Fix The Sniffer (%d Left)"), FMath::Max(1, 12 - M.JamHits)));
			else if (S.SnifferBin >= 8) Say(5, true, Bin);
			else if (M.Purge > 0) Say(S.SnifferBin > 0 ? 1 : -4, S.SnifferBin > 0, S.SnifferBin > 0 ? Bin : FString::Printf(TEXT("Sniffer Purging: %d Seconds"), FMath::CeilToInt(M.Purge)));
			else if (bDown) Say(10, true, TEXT("Purge The Sniffer (3 Seconds)"));
			else if (S.SnifferBin > 0) Say(S.SnifferBin >= 4 ? 5 : 1, true, Bin);
			else Say(-5, false, TEXT("Sniffer: Running Fine"));
			continue;
		}
		if (bDown)
		{
			const TCHAR* T = K == ESLStation::Unload ? TEXT("Fix The Unload Robot Head") : K == ESLStation::Load ? TEXT("Fix The Load Robot Head") : K == ESLStation::Decap ? TEXT("Pull The Leftover Caps Out Of The Decapper")
				: K == ESLStation::Visual ? TEXT("Inspect The Bottles At The Window") : K == ESLStation::Leak ? (M.bLeakMode ? TEXT("Pull The Leaker Out Of The Leak Tester") : TEXT("Clear The Leak Tester Jam")) : TEXT("Clear The Filler Jam");
			Say(10, true, T); continue;
		}
		if (K == ESLStation::Decap && S.ScrapBin >= 60) { Say(5, true, FString::Printf(TEXT("Empty The Scrap-Cap Bin (%d%% Full)"), FMath::RoundToInt(S.ScrapBin))); continue; }
		if (K == ESLStation::Fill && S.Mach(ESLStation::Reject).State != ESLMachState::Ok) { Say(-4, false, TEXT("Filler Stopped: The Reject Lane Is Full. Clear The Lane.")); continue; }
		if (K == ESLStation::Cap && S.CapHopper < 35) { Say(-4, false, S.CapHopper <= 0 ? TEXT("Capper: Out Of Caps. Load The Hopper!") : TEXT("Capper: Caps Low. Load The Hopper From The Pallet.")); continue; }
		Say(-5, false, Name + TEXT(": Running Fine"));
	}
	{ const float D = FVector2D(P.X - Dose.X, P.Y - Dose.Z).Size(); Offer(D, 2.15f, WashFirst + 1, ESLJob::Dose, (int32)ESLStation::Chem, true, WashText); }

	const float DH = Away(P, Hopper), DP = Away(P, Pallet);
	if (S.bCarryingCaps) Offer(DH, 2, 12, ESLJob::Hopper, 0, true, TEXT("Load Caps Into The Hopper"));
	else Offer(DH, 2, -5, ESLJob::Hopper, 0, false, FString::Printf(TEXT("Cap Hopper: %d%% Full"), FMath::RoundToInt(S.CapHopper)));
	if (S.bCarryingCaps) Offer(DP, 2, -5, ESLJob::Pallet, 0, false, TEXT("Your Hands Are Full"));
	else if (S.CapBoxes > 0) Offer(DP, 3, 1, ESLJob::Pallet, 0, true, FString::Printf(TEXT("Grab A Box Of Caps (%d Left)"), S.CapBoxes));
	else Offer(DP, 2, -5, ESLJob::Pallet, 0, false, TEXT("Cap Pallet: A New One Is On The Way"));

	if (S.Spilled > 0) Offer(Away(P, Spill), 2, 5.5f, ESLJob::Spill, 0, true, FString::Printf(TEXT("Pick Up The %d Spilled Bottle%s"), S.Spilled, S.Spilled > 1 ? TEXT("s") : TEXT("")));
	if (S.Tote > 0) Offer(Away(P, Tote), 2, S.Tote >= 18 ? 5 : .5f, ESLJob::Tote, 0, true, FString::Printf(TEXT("Empty The Reject Tote (%d%% Full)"), SLShift::BinPct(S, ESLStation::Reject)));
	for (int32 i = 0; i < 3; i++) if (S.MotorDown[i]) Offer(Away(P, Motor[i]), 2, 10, ESLJob::Motor, i, true, TEXT("Fix The Rack Conveyor Motor"));
	return Best;
}

void ASLLead::Use(FSLState& S)
{
	USLSim* Sim = USLSim::Get(this); const FSLJob J = FindJob(S); if (!Sim || !J.bAct) return;
	auto Done = [Sim](const TCHAR* T) { Sim->OnLog.Broadcast(T); Sim->OnSound.Broadcast(ESLSound::Click); };
	switch (J.Kind)
	{
	case ESLJob::Hopper: LoadLeft = .5f; return;
	case ESLJob::Pallet: S.bCarryingCaps = true; S.CapBoxes--; TakeLeft = .5f; Done(S.CapBoxes ? TEXT("Grabbed A Box Of Caps.") : TEXT("Grabbed The Last Box Of Caps On The Pallet.")); return;
	case ESLJob::Spill: S.Tote += S.Spilled; S.Spilled = 0; Done(TEXT("Picked Up The Spilled Bottles And Put Them In The Reject Tote.")); return;
	case ESLJob::Tote: S.Tote = 0; Done(TEXT("Emptied The Reject Tote.")); return;
	case ESLJob::Motor: SLShift::OpenCloseUp(this, ESLStation::Num, J.Index); return;
	case ESLJob::Dose: SLShift::OpenCloseUp(this, ESLStation::Chem, -1); return;
	case ESLJob::Station: break;
	default: return;
	}
	const ESLStation K = (ESLStation)J.Index; FSLMachine& M = S.Mach(K);
	if (K == ESLStation::Sniff)
	{
		if (M.State == ESLMachState::Jam)
		{
			Sim->OnSound.Broadcast(ESLSound::Click);
			if (++M.JamHits >= 12) { M.JamHits = 0; M.State = ESLMachState::Ok; Done(TEXT("Sniffer Is Back Up.")); }
		}
		else if (S.SnifferBin >= 8 || (S.SnifferBin > 0 && (M.State == ESLMachState::Ok || M.Purge > 0))) { S.SnifferBin = 0; Done(TEXT("Emptied The Sniffer Reject Bin.")); }
		else if (M.State == ESLMachState::Drift && M.Purge <= 0) { M.Purge = 3; Done(TEXT("Purging The Sniffer.")); }
		return;
	}
	if (K == ESLStation::Decap && M.State == ESLMachState::Ok) { S.ScrapBin = 0; Done(TEXT("Emptied The Decapper Scrap-Cap Bins.")); return; }
	if (M.State == ESLMachState::Jam) M.State = ESLMachState::Trip;           // a machine with a close-up only clears through it
	SLShift::OpenCloseUp(this, K, -1);
}

// ---------- left click ----------
bool ASLLead::GrabBad(FSLState& S, APlayerController& PC)
{
	using namespace SLLeadPlace;
	if (!PC.PlayerCameraManager) return false;
	const FVector Eyes = PC.PlayerCameraManager->GetCameraLocation(), Way = PC.PlayerCameraManager->GetCameraRotation().Vector(), Me = GetActorLocation();
	int32 Hit = -1; float Near = 25;                         // cm from the middle of the bottle to the dot
	for (int32 i = 0; i < S.Belt.Num(); i++)
	{
		if (S.Belt[i].Defect == ESLDefect::None) continue;
		const FVector B = BeltAt(S.Belt[i].S) + FVector(0, 0, 25); if (FVector::Dist2D(B, Me) > 300) continue;
		const float T = FVector::DotProduct(B - Eyes, Way), D = FVector::Dist(B, Eyes + Way * T);
		if (T > 0 && D < Near) { Near = D; Hit = i; }
	}
	if (Hit < 0) return false;
	S.Belt.RemoveAt(Hit); S.Rejected++; S.Tote++;
	if (USLSim* Sim = USLSim::Get(this)) { Sim->OnLog.Broadcast(TEXT("Pulled A Bad Bottle Off The Line Before It Reached The Rack.")); Sim->OnSound.Broadcast(ESLSound::Good); }
	return true;
}

ESLStation ASLLead::Pick(APlayerController& PC) const        // the machine under the dot, for its details box
{
	using namespace SLLeadPlace;
	if (!PC.PlayerCameraManager) return ESLStation::Num;
	const FVector O = PC.PlayerCameraManager->GetCameraLocation() / 100, D = PC.PlayerCameraManager->GetCameraRotation().Vector();
	int32 Hit = (int32)ESLStation::Num; double Near = 60;
	for (int32 i = 0; i < (int32)ESLStation::Num; i++)
	{
		const FVector Lo(St[i].X - St[i].HX, St[i].Z - St[i].HZ, 0), Hi(St[i].X + St[i].HX, St[i].Z + St[i].HZ, St[i].H);
		double A = 0, B = Near;
		for (int32 k = 0; k < 3; k++)
		{
			const double V = FMath::Abs(D[k]) < 1e-9 ? 1e-9 : D[k], T0 = (Lo[k] - O[k]) / V, T1 = (Hi[k] - O[k]) / V;
			A = FMath::Max(A, FMath::Min(T0, T1)); B = FMath::Min(B, FMath::Max(T0, T1));
		}
		if (A < B) { Near = A; Hit = i; }
	}
	return (ESLStation)Hit;
}

// ---------- controller and game mode ----------
void ASLController::BeginPlay()
{
	Super::BeginPlay();
	if (!SLShift::HasScreens(this)) { bShowMouseCursor = false; SetInputMode(FInputModeGameOnly()); }   // with lane 4's screens in, they decide
}
void ASLController::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt);
	if (ASLLead* L = Cast<ASLLead>(GetPawn())) L->Control(*this, Dt);
}
ASLGameMode::ASLGameMode() { DefaultPawnClass = ASLLead::StaticClass(); PlayerControllerClass = ASLController::StaticClass(); }

// ---------- console, for lane 5: the same as the keys, from where the lead stands and looks ----------
static FAutoConsoleCommandWithWorldAndArgs CmdSLUse(TEXT("SL.Use"), TEXT("Press E"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W)
{
	ASLLead* L = Cast<ASLLead>(UGameplayStatics::GetPlayerPawn(W, 0)); USLSim* Sim = USLSim::Get(W); if (!L || !Sim) return;
	UE_LOG(LogTemp, Display, TEXT("SL Use: %s"), *L->FindJob(Sim->S).Text); L->Use(Sim->S);
}));
static FAutoConsoleCommandWithWorldAndArgs CmdSLHop(TEXT("SL.Hop"), TEXT("Sprint and hop straight ahead"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W)
{
	if (ASLLead* L = Cast<ASLLead>(UGameplayStatics::GetPlayerPawn(W, 0))) { const bool b = L->HopAhead(); UE_LOG(LogTemp, Display, TEXT("SL Hop: %s"), b ? TEXT("Yes") : TEXT("No")); }
}));
