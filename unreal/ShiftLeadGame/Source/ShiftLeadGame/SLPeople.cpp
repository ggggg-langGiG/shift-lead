// Lane 3: people. The maths was tried on the same skeleton in Blender first: handoff/9-people/blender/look_walk.py.
#include "SLPeople.h"
#include "ShiftLeadGame.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "ReferenceSkeleton.h"

namespace SLPeople
{
	// ---- numbers to tune ----
	struct FPace { const TCHAR* Name; float Walk, Run; };
	const FPace Paces[] = { { TEXT("Lead"), 140, 520 }, { TEXT("Crew"), 142.8f, 530.4f }, { TEXT("Helper"), 142.8f, 530.4f }, { TEXT("Driver"), 110.6f, 277.9f } };   // cm/s of each person's clips at the model's own size: lead, crew and helper from handoff/9-people/walk2 (Run is a work jog made for 650 in the game), driver from src/parts.json
	constexpr float RunFrom = 220, RunFull = 420;                    // cm/s in the game: walking turns into running
	constexpr float MostStride = 1.55f, LeastStride = .5f, MostRate = 1.65f;   // above these the feet slide a little instead
	constexpr float StrideShare = .4f;                               // of being faster than the clip: this much into longer steps, the rest into quicker ones
	constexpr float HipDrop = 10;                                    // cm lower hips for each 1.0 of extra stride, so the legs reach
	constexpr float HipShare = .6f, ChestShare = .15f;               // how much of a sideways turn the hips and the chest take
	constexpr float WristBack = 12, WristDown = 2, Palm = 3;         // game cm: the wrist against the middle of the box, and out from its side
	constexpr float Fly = .7f, Land = .3f;                           // seconds of the Jump clip in the air, and landing

	enum EBone { Hips, Spine, Spine1, Spine2, Neck, LThigh, LShin, LFoot, RThigh, RShin, RFoot, LArm, LFore, LHand, RArm, RFore, RHand, NumBones };
	const TCHAR* const Names[NumBones] = { TEXT("Hips"), TEXT("Spine"), TEXT("Spine1"), TEXT("Spine2"), TEXT("Neck"), TEXT("LeftUpLeg"), TEXT("LeftLeg"), TEXT("LeftFoot"), TEXT("RightUpLeg"), TEXT("RightLeg"), TEXT("RightFoot"),
		TEXT("LeftArm"), TEXT("LeftForeArm"), TEXT("LeftHand"), TEXT("RightArm"), TEXT("RightForeArm"), TEXT("RightHand") };
	typedef FCompactPoseBoneIndex FIdx;

	inline float Smooth(float A, float B, float X) { const float U = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return U * U * (3 - 2 * U); }
	inline FQuat YawTurn(float Deg) { return FQuat(FVector::UpVector, FMath::DegreesToRadians(Deg)); }

	// A pose with whole-body helpers: positions and turns are in the mesh's space, the pose itself stays bone by bone.
	struct FBody
	{
		FCompactPose& P;
		explicit FBody(FCompactPose& In) : P(In) {}
		FTransform At(FIdx B) const
		{
			FTransform T = P[B];
			for (FIdx Up = P.GetParentBoneIndex(B); Up.GetInt() != INDEX_NONE; Up = P.GetParentBoneIndex(Up)) T = T * P[Up];
			return T;
		}
		FQuat ParentTurn(FIdx B) const { const FIdx Up = P.GetParentBoneIndex(B); return Up.GetInt() == INDEX_NONE ? FQuat::Identity : At(Up).GetRotation(); }
		void Turn(FIdx B, const FQuat& Q)                               // the bone and everything below it, about its own joint
		{
			const FQuat Up = ParentTurn(B); FQuat N = Up.Inverse() * Q * Up * P[B].GetRotation(); N.Normalize(); P[B].SetRotation(N);
		}
		void Face(FIdx B, const FQuat& Q) { FQuat N = ParentTurn(B).Inverse() * Q; N.Normalize(); P[B].SetRotation(N); }
		void Shift(FIdx B, const FVector& D)
		{
			const FIdx Up = P.GetParentBoneIndex(B); P[B].AddToTranslation(Up.GetInt() == INDEX_NONE ? D : At(Up).InverseTransformVector(D));
		}
		void Reach(FIdx A, FIdx B, FIdx C, const FVector& Target, const FQuat& End)   // two bones: C ends at Target, the knee or elbow keeps its side
		{
			const FVector PA = At(A).GetLocation(), PB = At(B).GetLocation(), PC = At(C).GetLocation();
			const double L1 = (PB - PA).Size(), L2 = (PC - PB).Size(); if (L1 < .1 || L2 < .1) return;
			const FVector D = (Target - PA).GetSafeNormal(), Old = (PC - PA).GetSafeNormal(); if (D.IsZero() || Old.IsZero()) return;
			const double L = FMath::Clamp((Target - PA).Size(), FMath::Abs(L1 - L2) + 1, (L1 + L2) * .998);
			FVector K = PB - PA; K -= Old * (K | Old); K = FQuat::FindBetweenVectors(Old, D).RotateVector(K); K -= D * (K | D);
			if (!K.Normalize()) { Face(C, End); return; }                // a dead straight limb has no side to bend to: leave it
			const double X = (L1 * L1 - L2 * L2 + L * L) / (2 * L); const FVector Joint = PA + D * X + K * FMath::Sqrt(FMath::Max(0., L1 * L1 - X * X));
			Turn(A, FQuat::FindBetweenVectors(PB - PA, Joint - PA));
			Turn(B, FQuat::FindBetweenVectors(At(C).GetLocation() - At(B).GetLocation(), PA + D * L - Joint));
			Face(C, End);
		}
	};

	struct FProxy : public FAnimInstanceProxy
	{
		FSLPersonFrame F;
		uint16 Serial = 0; bool bWhole = false; TArray<FIdx, TInlineAllocator<NumBones>> Id; TArray<float> ArmShare; FVector Fwd = FVector::YAxisVector, Left = FVector::XAxisVector;
		explicit FProxy(UAnimInstance* In) : FAnimInstanceProxy(In) {}

		void FindBones(const FBoneContainer& C)                          // again only when the detail level changes
		{
			if (Serial == C.GetSerialNumber()) return;
			Serial = C.GetSerialNumber(); bWhole = true; Id.Reset();
			for (const TCHAR* N : Names)
			{
				const int32 Mesh = C.GetPoseBoneIndexForBoneName(FName(N)); FIdx I(INDEX_NONE); if (Mesh != INDEX_NONE) I = C.MakeCompactPoseIndex(FMeshPoseBoneIndex(Mesh));
				Id.Add(I); bWhole &= I.GetInt() != INDEX_NONE;
			}
			const int32 Num = C.GetCompactPoseNumBones(); ArmShare.Init(0, Num); if (!bWhole) return;
			for (int32 i = 0; i < Num; i++)                              // parents come first
			{
				const FIdx Up = C.GetParentBoneIndex(FIdx(i));
				if (i == Id[LArm].GetInt() || i == Id[RArm].GetInt() || (Up.GetInt() != INDEX_NONE && ArmShare[Up.GetInt()] == 1)) ArmShare[i] = 1;
			}
			for (const EBone B : { LArm, RArm }) { const FIdx Shoulder = C.GetParentBoneIndex(Id[B]); if (Shoulder.GetInt() != INDEX_NONE && Shoulder.GetInt() != Id[Spine2].GetInt()) ArmShare[Shoulder.GetInt()] = 1; }
			for (const EBone B : { Spine, Spine1, Spine2 }) ArmShare[Id[B].GetInt()] = .7f;   // less twist, so the box and the chest stay in line
			auto Rest = [&C](FIdx B) { FTransform T = C.GetRefPoseTransform(B); for (FIdx Up = C.GetParentBoneIndex(B); Up.GetInt() != INDEX_NONE; Up = C.GetParentBoneIndex(Up)) T = T * C.GetRefPoseTransform(Up); return T.GetLocation(); };
			Left = (Rest(Id[LThigh]) - Rest(Id[RThigh])).GetSafeNormal2D(); Fwd = FVector::CrossProduct(FVector::UpVector, Left);
		}
		void Sample(FPoseContext& Out, ESLClip K, double T) const
		{
			const UAnimSequence* A = F.Clip[(int32)K]; if (!A) { Out.ResetToRefPose(); return; }
			FAnimationPoseData D(Out); A->GetAnimationPose(D, FAnimExtractContext(FMath::Clamp(T, 0., double(A->GetPlayLength()))));
		}
		double Whole(ESLClip K) const { const UAnimSequence* A = F.Clip[(int32)K]; return A ? A->GetPlayLength() : 0; }
		static void Mix(FCompactPose& A, const FCompactPose& B, float W)  // W: how much of B
		{
			if (W <= 0) return;
			for (const FIdx I : A.ForEachBoneIndex()) A[I].BlendWith(B[I], FMath::Min(W, 1.f));
		}

		void Step(FCompactPose& P, const FTransform (&Shoe)[2]) const   // longer steps, and legs that point where the person goes
		{
			FBody B(P); const FQuat R = YawTurn(F.LegYaw); const FVector H = B.At(Id[Hips]).GetLocation(); FVector Foot[2]; FQuat FootTurn[2];
			for (int32 i = 0; i < 2; i++)
			{
				const FTransform& T = Shoe[i]; FVector D = T.GetLocation() - H; const double Z = D.Z; D.Z = 0; D += Fwd * ((D | Fwd) * (F.Stride - 1));
				Foot[i] = H + R.RotateVector(D) + FVector(0, 0, Z); FootTurn[i] = R * T.GetRotation();
			}
			B.Shift(Id[Hips], FVector(0, 0, -HipDrop * FMath::Max(0.f, F.Stride - 1)));
			if (FMath::Abs(F.LegYaw) > .5f)
			{
				B.Turn(Id[Hips], YawTurn(F.LegYaw * HipShare)); const FQuat Back = YawTurn(-F.LegYaw * (HipShare - ChestShare) / 3);
				B.Turn(Id[Spine], Back); B.Turn(Id[Spine1], Back); B.Turn(Id[Spine2], Back); B.Turn(Id[Neck], YawTurn(-F.LegYaw * ChestShare));
			}
			B.Reach(Id[LThigh], Id[LShin], Id[LFoot], Foot[0], FootTurn[0]); B.Reach(Id[RThigh], Id[RShin], Id[RFoot], Foot[1], FootTurn[1]);
		}

		virtual bool Evaluate(FPoseContext& Out) override
		{
			FindBones(Out.Pose.GetBoneContainer());
			const float Air = F.Clip[(int32)ESLClip::Jump] ? F.Air : 0;
			if (Air >= 1) Sample(Out, ESLClip::Jump, F.JumpT);
			else
			{
				if (F.Move > .001f)
				{
					Sample(Out, F.RunShare >= 1 ? ESLClip::Run : ESLClip::Walk, F.Phase * Whole(F.RunShare >= 1 ? ESLClip::Run : ESLClip::Walk));
					FTransform Shoe[2]; if (bWhole) { FBody B(Out.Pose); Shoe[0] = B.At(Id[LFoot]); Shoe[1] = B.At(Id[RFoot]); }
					if (F.RunShare > 0 && F.RunShare < 1)
					{
						FPoseContext Run(Out); Sample(Run, ESLClip::Run, F.Phase * Whole(ESLClip::Run));
						if (bWhole) { FBody B(Run.Pose); Shoe[0].BlendWith(B.At(Id[LFoot]), F.RunShare); Shoe[1].BlendWith(B.At(Id[RFoot]), F.RunShare); }   // the shoes go halfway too: mixing the joints alone puts them through the floor
						Mix(Out.Pose, Run.Pose, F.RunShare);
					}
					if (bWhole) Step(Out.Pose, Shoe);
					if (F.Move < .999f) { FPoseContext Idle(Out); Sample(Idle, ESLClip::Idle, F.IdleT); Mix(Out.Pose, Idle.Pose, 1 - F.Move); }
				}
				else Sample(Out, ESLClip::Idle, F.IdleT);
				if (Air > 0) { FPoseContext Jump(Out); Sample(Jump, ESLClip::Jump, F.JumpT); Mix(Out.Pose, Jump.Pose, Air); }
			}
			if (F.Carry > .001f && bWhole && F.Clip[(int32)ESLClip::Carry])
			{
				FPoseContext Carry(Out); Sample(Carry, ESLClip::Carry, F.CarryT);
				for (const FIdx I : Out.Pose.ForEachBoneIndex()) if (const float W = ArmShare[I.GetInt()] * F.Carry; W > 0) Out.Pose[I].BlendWith(Carry.Pose[I], W);
				FBody B(Out.Pose), C(Carry.Pose);
				auto Hold = [&](EBone Arm, EBone Fore, EBone Hand, float Side)
				{
					const FTransform Now = B.At(Id[Hand]); const FVector T = F.Box + (Fwd * -WristBack + Left * (Side * (F.BoxHalf + Palm)) - FVector(0, 0, WristDown)) / F.Size;
					B.Reach(Id[Arm], Id[Fore], Id[Hand], FMath::Lerp(Now.GetLocation(), T, double(F.Carry)), FQuat::Slerp(Now.GetRotation(), C.At(Id[Hand]).GetRotation(), F.Carry));
				};
				Hold(LArm, LFore, LHand, 1); Hold(RArm, RFore, RHand, -1);
			}
			Out.Pose.NormalizeRotations();
			return true;
		}
	};
}

FAnimInstanceProxy* USLPersonAnim::CreateAnimInstanceProxy() { return new SLPeople::FProxy(this); }

USLPersonAnim* USLPersonAnim::Dress(USkeletalMeshComponent* Me, const FString& Folder, const FString& Name, float FeetZ)
{
	if (!Me) return nullptr;
	const FString Base = TEXT("/Game/ShiftLead/People/") + Folder + TEXT("/");
	auto Path = [&Base](const FString& N) { return Base + N + TEXT(".") + N; };
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *Path(TEXT("SK_") + Name));
	static const TCHAR* const ClipNames[(int32)ESLClip::Num] = { TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Carry"), TEXT("Jump") };
	TArray<TObjectPtr<UAnimSequence>> Found;
	if (Mesh) for (const TCHAR* N : ClipNames)
	{
		UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, *Path(TEXT("A_") + Name + TEXT("_") + N));
		if (!A) UE_LOG(LogShiftLead, Warning, TEXT("People: No Clip A_%s_%s"), *Name, N);
		Found.Add(A);
	}
	if (!Mesh || !Found[(int32)ESLClip::Idle] || !Found[(int32)ESLClip::Walk] || !Found[(int32)ESLClip::Run]) { UE_LOG(LogShiftLead, Error, TEXT("People: %s Is Not Complete, Keeping The Stand-In"), *Name); return nullptr; }

	// size, feet and front come from the model, not from guesses about the import
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton(); const FBoxSphereBounds Bounds = Mesh->GetImportedBounds();
	auto Rest = [&Ref](const TCHAR* N) { FTransform T = FTransform::Identity; for (int32 i = Ref.FindBoneIndex(FName(N)); i != INDEX_NONE; i = Ref.GetParentIndex(i)) T = T * Ref.GetRefBonePose()[i]; return T.GetLocation(); };
	const FVector Left = (Rest(TEXT("LeftUpLeg")) - Rest(TEXT("RightUpLeg"))).GetSafeNormal2D(), Fwd = FVector::CrossProduct(FVector::UpVector, Left);
	const double High = Bounds.BoxExtent.Z * 2, Size = Scale, Bottom = Bounds.Origin.Z - Bounds.BoxExtent.Z, Yaw = -FMath::RadiansToDegrees(FMath::Atan2(Fwd.Y, Fwd.X)), Head = Rest(TEXT("Head")).Z;
	UE_LOG(LogShiftLead, Log, TEXT("People: %s High %.1f Bottom %.1f Head %.1f Size %.3f Yaw %.1f Bones %d"), *Name, High, Bottom, Head, Size, Yaw, Ref.GetNum());
	if (High < 150 || High > 210 || Left.IsZero() || Head < High * .7) { UE_LOG(LogShiftLead, Error, TEXT("People: %s Has The Wrong Size Or Lies Down, Keeping The Stand-In"), *Name); return nullptr; }

	const bool bLead = Name == TEXT("Lead"); Me->SetLightingChannels(true, bLead, !bLead);   // the lights in SLPeopleLight.cpp
	Me->SetAnimInstanceClass(nullptr); Me->SetSkeletalMeshAsset(Mesh); Me->SetAnimInstanceClass(USLPersonAnim::StaticClass());
	Me->SetRelativeLocationAndRotation(FVector(0, 0, FeetZ - Bottom * Size), FRotator(0, Yaw, 0)); Me->SetRelativeScale3D(FVector(Size));
	USLPersonAnim* A = Cast<USLPersonAnim>(Me->GetAnimInstance());
	const SLPeople::FPace* Pace = SLPeople::Paces; for (const SLPeople::FPace& P : SLPeople::Paces) if (Name == P.Name) Pace = &P;
	if (A) { A->WalkSpeed = Pace->Walk; A->RunSpeed = Pace->Run; A->Clips = Found; for (int32 i = 0; i < Found.Num(); i++) A->F.Clip[i] = Found[i]; }
	else UE_LOG(LogShiftLead, Error, TEXT("People: %s Has No Animation Instance"), *Name);
	return A;
}

bool USLPersonAnim::Loop(USkeletalMeshComponent* Me, const FString& Folder, const FString& Name, const FString& Clip)
{
	const FString Base = TEXT("/Game/ShiftLead/People/") + Folder + TEXT("/"), M = TEXT("SK_") + Name, C = TEXT("A_") + Name + TEXT("_") + Clip;
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *(Base + M + TEXT(".") + M)); UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, *(Base + C + TEXT(".") + C));
	if (!Me || !Mesh || !A) { UE_LOG(LogShiftLead, Error, TEXT("People: %s Or The Clip %s Is Missing"), *M, *C); return false; }
	Me->SetLightingChannels(true, false, true); Me->SetSkeletalMeshAsset(Mesh); Me->PlayAnimation(A, true); return true;
}

void USLPersonAnim::NativeUpdateAnimation(float Dt)
{
	using namespace SLPeople;
	Super::NativeUpdateAnimation(Dt);
	const USkeletalMeshComponent* Me = GetSkelMeshComponent(); const AActor* Who = Me ? Me->GetOwner() : nullptr;
	if (!Who || !F.Clip[0] || !F.Clip[1] || !F.Clip[2]) return;
	F.Size = FMath::Max(.01, Me->GetRelativeScale3D().Z);

	// ---- speed, steps and stride ----
	const FVector V = Who->GetActorRotation().UnrotateVector(FVector(Velocity.X, Velocity.Y, 0)); const float Fast = V.Size2D();
	Speed = FMath::FInterpTo(Speed, Fast, Dt, 14.f);
	const float Before = F.Move; F.Move = FMath::FInterpTo(F.Move, Smooth(10, 90, Fast), Dt, 12.f); if (F.Move < .002f) F.Move = 0; else if (F.Move > .998f) F.Move = 1;
	F.RunShare = Smooth(RunFrom, RunFull, Speed);
	const float WalkLen = F.Clip[1]->GetPlayLength(), RunLen = F.Clip[2]->GetPlayLength();
	const float Cover = FMath::Lerp(WalkSpeed * WalkLen, RunSpeed * RunLen, F.RunShare) * F.Size, Beat = FMath::Lerp(1 / WalkLen, 1 / RunLen, F.RunShare);   // cm in one cycle, cycles a second
	const float More = Speed / (Cover * Beat);                       // how much faster than the clip: shared between longer and quicker steps
	F.Stride = FMath::Clamp(FMath::Pow(More, StrideShare), LeastStride, MostStride);
	const float Rate = FMath::Min(More / F.Stride, MostRate);

	// ---- which way ----
	if (Fast > 20)
	{
		const float A = FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)), Off = FMath::Abs(A);   // 0 ahead, 90 to the right
		if (Before < .1f) bBack = Off > 95; else if (Off > 100) bBack = true; else if (Off < 80) bBack = false;
		const float Want = bBack ? FRotator::NormalizeAxis(A - 180) : A;
		F.LegYaw = Before < .1f ? Want : FMath::FInterpTo(F.LegYaw, Want, Dt, 12.f);
	}
	if (Before <= 0 && F.Move > 0) F.Phase = 0;
	F.Phase = FMath::Frac(F.Phase + (bBack ? -1 : 1) * Beat * Rate * Dt);

	// ---- jump and landing ----
	if (bAir) { F.Air = FMath::Min(1.f, F.Air + Dt / .08f); F.JumpT = FMath::Clamp(AirU, 0.f, 1.f) * Fly; bLanding = true; LandT = 0; }
	else if (bLanding)
	{
		LandT += Dt; F.JumpT = Fly + (F.Move > .3f ? 0 : FMath::Min(LandT, Land));   // the knees give only when he lands standing: on the move that presses the shoes into the floor
		if (F.Move > .3f) F.Air -= Dt / .15f; else if (LandT >= Land) F.Air -= Dt / .1f;   // on the move the landing is only a dip
		if (F.Air >= 1) F.IdleT = 0;                                 // the clip ends in the first pose of Idle
		if (F.Air <= 0) { F.Air = 0; bLanding = false; }
	}

	// ---- standing and the box ----
	F.IdleT = FMath::Fmod(F.IdleT + Dt, F.Clip[0]->GetPlayLength());
	if (const UAnimSequence* C = F.Clip[(int32)ESLClip::Carry]) F.CarryT = FMath::Fmod(F.CarryT + Dt, C->GetPlayLength());
	F.Carry = FMath::FInterpConstantTo(F.Carry, bCarry ? 1.f : 0.f, Dt, 5.f);
	if (bCarry) { F.Box = Me->GetRelativeTransform().InverseTransformPosition(BoxAt); F.BoxHalf = BoxHalf; }   // hands let go where the box was

	GetProxyOnGameThread<FProxy>().F = F;
}
