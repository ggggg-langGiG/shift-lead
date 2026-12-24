#include "SLMini.h"
#include "SLScreens.h"
#include "SLShared.h"
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/Console.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SNullWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#if __has_include("SLShift.h")
#include "SLShift.h"
#define SL_HAS_SHIFT 1
#else
#define SL_HAS_SHIFT 0
#endif

// Inside this file every stage is laid out in the browser game's own metres: x right, y up, z toward the camera.
// SLPos turns that into Unreal cm, R3 turns its rotations (swapping y and z flips the sense, so the angle changes sign).
namespace
{
const FVector StageAt(0, 0, -20000);
constexpr float Tan19 = 0.344328f;                        // half of the 38 degree camera
constexpr float FadeT = 0.12f, ResultT = 1.6f;
const TCHAR* const JugBlue = TEXT("81c3f4");           // the hall's bottle plastic; the lighter one looked like solid white plastic under these lamps

FVector P3(const FVector& J) { return SLPos(J.X, J.Y, J.Z); }
FQuat R3(double X, double Y, double Z, double A) { return FQuat(FVector(X, Z, Y), -A); }
float Rr(float A, float B) { return FMath::FRandRange(A, B); }
float Ease(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
float Quick(float T) { return 1 - (1 - T) * (1 - T); }
template <typename T, int32 N> const T& Any(const T (&A)[N]) { return A[FMath::RandRange(0, N - 1)]; }
TArray<int32> Shuffled(int32 N)
{
	TArray<int32> A; for (int32 k = 0; k < N; k++) A.Add(k);
	for (int32 k = N - 1; k > 0; k--) A.Swap(k, FMath::RandRange(0, k));
	return A;
}
FLinearColor Hex(const TCHAR* H) { return FLinearColor(FColor::FromHex(H)); }
const TCHAR* S1(int32 N) { return N == 1 ? TEXT("") : TEXT("s"); }

// Plant pieces by the name after their number (the number can change when the plant is brought in again).
UStaticMesh* Plant(const TCHAR* Name)
{
	static TMap<FString, FSoftObjectPath> Known;
	if (!Known.Num())
	{
		IAssetRegistry* Reg = IAssetRegistry::Get(); if (!Reg) return nullptr;
		const FString Dir = TEXT("/Game/ShiftLead/Plant/Meshes"); TArray<FAssetData> Found;
		Reg->GetAssetsByPath(FName(*Dir), Found, false);
		if (!Found.Num()) { Reg->ScanPathsSynchronous({ Dir }); Reg->GetAssetsByPath(FName(*Dir), Found, false); }
		for (const FAssetData& A : Found) { const FString N = A.AssetName.ToString(); if (N.StartsWith(TEXT("SM_"))) Known.Add(N.RightChop(8), A.GetSoftObjectPath()); }
	}
	const FSoftObjectPath* Path = Known.Find(Name);
	return Path ? Cast<UStaticMesh>(Path->TryLoad()) : nullptr;
}

using FMat = UMaterialInstanceDynamic;
using FNode = USceneComponent;

struct FJug { FNode* Root = nullptr; UStaticMeshComponent* Body = nullptr; UStaticMeshComponent* Cap = nullptr; UStaticMeshComponent* Water = nullptr; };

// ------------------------------------------------------------------------------------------------ the little stage
struct FStage
{
	TWeakObjectPtr<AActor> Actor; TWeakObjectPtr<UWorld> World;
	FNode* Root = nullptr; UCameraComponent* Cam = nullptr;
	UStaticMesh *Cube = nullptr, *Cyl = nullptr, *Sphere = nullptr, *ConeM = nullptr;
	UMaterialInterface *Solid0 = nullptr, *Clear0 = nullptr; bool bOwnMats = false;
	TMap<const USceneComponent*, int32> Ids;               // what a click on this piece means
	float Aspect = 16.f / 9, TanV = Tan19, PanelFrac = 0;  // PanelFrac: how much of the picture the panel covers from below

	bool Build(UWorld* W)
	{
		World = W;
		FActorSpawnParameters Sp; Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; Sp.ObjectFlags |= RF_Transient;
		AActor* A = W->SpawnActor<AActor>(AActor::StaticClass(), FTransform(StageAt), Sp); if (!A) return false;
		Actor = A; Ids.Empty(); PanelFrac = 0; TanV = Tan19;
		Root = NewObject<USceneComponent>(A); Root->SetMobility(EComponentMobility::Movable); A->SetRootComponent(Root); Root->RegisterComponent(); A->SetActorLocation(StageAt);
		Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")); Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
		Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")); ConeM = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
		Solid0 = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/ShiftLead/Materials/M_Solid.M_Solid")); Clear0 = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/ShiftLead/Materials/M_Clear.M_Clear"));
		bOwnMats = Solid0 && Clear0;
		if (!Solid0) Solid0 = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		if (!Clear0) Clear0 = Solid0;

		Cam = NewObject<UCameraComponent>(A); Cam->SetupAttachment(Root); Cam->bUsePawnControlRotation = false; Cam->bConstrainAspectRatio = false;
		Cam->bOverrideAspectRatioAxisConstraint = true; Cam->SetAspectRatioAxisConstraint(AspectRatio_MaintainXFOV);
		FPostProcessSettings& PP = Cam->PostProcessSettings;    // the same fixed exposure as the hall, so the light numbers below hold
		PP.bOverride_AutoExposureMethod = true; PP.AutoExposureMethod = AEM_Manual;
		PP.bOverride_AutoExposureApplyPhysicalCameraExposure = true; PP.AutoExposureApplyPhysicalCameraExposure = false;
		PP.bOverride_AutoExposureBias = true; PP.AutoExposureBias = 0;
		PP.bOverride_BloomIntensity = true; PP.BloomIntensity = .15f; PP.bOverride_VignetteIntensity = true; PP.VignetteIntensity = 0;
		PP.bOverride_MotionBlurAmount = true; PP.MotionBlurAmount = 0;
		Cam->RegisterComponent();

		// its own lights, on lighting channel 1 only: the hall's lamps and the sun never touch the stage, nor these the hall
		USpotLightComponent* Key = NewObject<USpotLightComponent>(A); Key->SetInnerConeAngle(35); Key->SetOuterConeAngle(60);
		Light(Key, FVector(2.4, 4.3, 4.6), 150, Hex(TEXT("fff6e8")), true);
		Key->SetRelativeRotation((P3(FVector(0, .5, 0)) - P3(FVector(2.4, 4.3, 4.6))).Rotation());
		Light(NewObject<UPointLightComponent>(A), FVector(-4, 3, 4), 55, Hex(TEXT("dfe8ff")), false);
		Light(NewObject<UPointLightComponent>(A), FVector(0, 1.2, 6.5), 42, Hex(TEXT("ffffff")), false);
		return true;
	}
	void Light(UPointLightComponent* L, const FVector& J, float Cd, const FLinearColor& C, bool bShadow)
	{
		L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(Root); L->SetRelativeLocation(P3(J));
		L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(Cd); L->SetLightColor(C); L->SetAttenuationRadius(2500);
		L->SetSourceRadius(0); L->SetSoftSourceRadius(60); L->SetSpecularScale(.5f); L->SetCastShadows(bShadow); L->SetLightingChannels(false, true, false);
		L->RegisterComponent();
	}
	// a plain room round the stage, so no sky or hall light gets in
	void Room(const TCHAR* Colour, float Floor = -1.4f)
	{
		FMat* M = Solid(TEXT("000000"), 1); M->SetScalarParameterValue(TEXT("Metal"), 0); Glow(M, Hex(Colour) * 1.6f);      // an even backdrop: it shines by itself, so no black corners and no shadows on it
		for (UStaticMeshComponent* C : { Box(20, .2, 16, M, 0, Floor - .1, 2), Box(20, .2, 16, M, 0, 7, 2), Box(20, 10, .2, M, 0, 2.5, -4), Box(20, 10, .2, M, 0, 2.5, 10), Box(.2, 10, 16, M, -9.5, 2.5, 2), Box(.2, 10, 16, M, 9.5, 2.5, 2) }) NoHit(C);
	}
	void Destroy() { if (AActor* A = Actor.Get()) A->Destroy(); Actor = nullptr; Root = nullptr; Cam = nullptr; Ids.Empty(); }

	// ---- materials
	FMat* Solid(const FLinearColor& C, float Rough = .6f, float Metal = 0)
	{
		FMat* M = FMat::Create(Solid0, Actor.Get()); M->SetVectorParameterValue(bOwnMats ? TEXT("Colour") : TEXT("Color"), C);
		M->SetScalarParameterValue(TEXT("Rough"), Rough); M->SetScalarParameterValue(TEXT("Metal"), Metal); return M;
	}
	FMat* Solid(const TCHAR* H, float Rough = .6f, float Metal = 0) { return Solid(Hex(H), Rough, Metal); }
	FMat* Glass(const TCHAR* H, float See, float Rough = .1f)
	{
		FMat* M = FMat::Create(Clear0, Actor.Get()); M->SetVectorParameterValue(bOwnMats ? TEXT("Colour") : TEXT("Color"), Hex(H));
		M->SetScalarParameterValue(TEXT("Solid"), See); M->SetScalarParameterValue(TEXT("Rough"), Rough); return M;
	}
	FMat* Lamp(const TCHAR* H) { FMat* M = Solid(FLinearColor(.01f, .01f, .01f)); Glow(M, Hex(H)); return M; }
	static void Glow(FMat* M, const FLinearColor& C) { if (M) M->SetVectorParameterValue(TEXT("Glow"), C); }
	static void Opacity(FMat* M, float V) { if (M) M->SetScalarParameterValue(TEXT("Solid"), V); }

	// ---- pieces
	void Dress(UPrimitiveComponent* C, FNode* Parent, const FVector& J, bool bHit)
	{
		C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Parent ? Parent : Root); C->SetRelativeLocation(P3(J));
		C->SetCollisionEnabled(bHit ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
		C->SetCollisionResponseToAllChannels(ECR_Ignore); C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		C->SetLightingChannels(false, true, false); C->SetCanEverAffectNavigation(false);
	}
	UStaticMeshComponent* Put(UStaticMesh* Mesh, UMaterialInterface* M, const FVector& J, const FVector& Scale, FNode* Parent = nullptr, bool bHit = true)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Actor.Get()); C->SetStaticMesh(Mesh);
		if (M) for (int32 k = 0; k < FMath::Max(1, C->GetNumMaterials()); k++) C->SetMaterial(k, M);
		Dress(C, Parent, J, bHit); C->SetRelativeScale3D(Scale); C->RegisterComponent(); return C;
	}
	UStaticMeshComponent* Box(double W, double H, double D, UMaterialInterface* M, double X, double Y, double Z, FNode* Parent = nullptr) { return Put(Cube, M, FVector(X, Y, Z), FVector(W, D, H), Parent); }
	UStaticMeshComponent* CylY(double R, double L, UMaterialInterface* M, double X, double Y, double Z, FNode* Parent = nullptr) { return Put(Cyl, M, FVector(X, Y, Z), FVector(2 * R, 2 * R, L), Parent); }
	UStaticMeshComponent* CylZ(double R, double L, UMaterialInterface* M, double X, double Y, double Z, FNode* Parent = nullptr) { UStaticMeshComponent* C = CylY(R, L, M, X, Y, Z, Parent); C->SetRelativeRotation(R3(1, 0, 0, PI / 2)); return C; }
	UStaticMeshComponent* CylX(double R, double L, UMaterialInterface* M, double X, double Y, double Z, FNode* Parent = nullptr) { UStaticMeshComponent* C = CylY(R, L, M, X, Y, Z, Parent); C->SetRelativeRotation(R3(0, 0, 1, PI / 2)); return C; }
	UStaticMeshComponent* Ball(double R, UMaterialInterface* M, double X, double Y, double Z, FNode* Parent = nullptr) { return Put(Sphere, M, FVector(X, Y, Z), FVector(2 * R), Parent); }
	UStaticMeshComponent* HitBox(double W, double H, double D, double X, double Y, double Z, FNode* Parent = nullptr) { UStaticMeshComponent* C = Box(W, H, D, nullptr, X, Y, Z, Parent); C->SetHiddenInGame(true); C->SetCastShadow(false); return C; }
	FNode* Group(double X, double Y, double Z, FNode* Parent = nullptr)
	{
		FNode* N = NewObject<USceneComponent>(Actor.Get()); N->SetMobility(EComponentMobility::Movable); N->SetupAttachment(Parent ? Parent : Root); N->SetRelativeLocation(SLPos(X, Y, Z)); N->RegisterComponent(); return N;
	}
	// many small boxes in one go: rings, belts, chains. Transforms are in Unreal cm round the group's middle.
	UInstancedStaticMeshComponent* Many(const TArray<FTransform>& At, UMaterialInterface* M, const FVector& J, FNode* Parent = nullptr)
	{
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(Actor.Get()); C->SetStaticMesh(Cube); C->SetMaterial(0, M);
		Dress(C, Parent, J, false); C->RegisterComponent(); C->AddInstances(At, false); return C;
	}
	// a ring lying flat; turn the returned piece to stand it up
	UInstancedStaticMeshComponent* Ring(double R, double Wide, double High, UMaterialInterface* M, const FVector& J, FNode* Parent = nullptr)
	{
		const int32 N = 28; TArray<FTransform> At;
		for (int32 k = 0; k < N; k++) { const double A = 2 * PI * k / N; At.Add(FTransform(FQuat(FVector::UpVector, A), FVector(FMath::Cos(A), FMath::Sin(A), 0) * R * 100, FVector(Wide, 2 * PI * (R + Wide / 2) / N * 1.03, High))); }
		return Many(At, M, J, Parent);
	}
	UTextRenderComponent* Text(const FString& T, float SizeM, const FLinearColor& C, const FVector& J, FNode* Parent = nullptr)
	{
		UTextRenderComponent* X = NewObject<UTextRenderComponent>(Actor.Get()); Dress(X, Parent, J, false);
		X->SetText(SLUi::Txt(T)); X->SetWorldSize(SizeM * 100); X->SetTextRenderColor(C.ToFColor(true)); X->SetHorizontalAlignment(EHTA_Center); X->SetVerticalAlignment(EVRTA_TextCenter);
		X->SetRelativeRotation(FRotator(0, 90, 0)); X->SetCastShadow(false); X->RegisterComponent(); return X;   // faces the camera
	}
	// the 5-gallon bottle, standing on its group's middle
	FJug Jug(const FVector& J, double Scale, UMaterialInterface* Skin, bool bWater, bool bCap, FNode* Parent = nullptr)
	{
		FJug B; B.Root = Group(J.X, J.Y, J.Z, Parent); const FVector S(Scale);
		if (UStaticMesh* M = Plant(TEXT("Jug_Body_mid"))) B.Body = Put(M, Skin, FVector::ZeroVector, S, B.Root);
		else { B.Body = CylY(.16 * Scale, .42 * Scale, Skin, 0, .21 * Scale, 0, B.Root); CylY(.05 * Scale, .18 * Scale, Skin, 0, .51 * Scale, 0, B.Root); }
		B.Body->SetCastShadow(false);
		if (bWater) { if (UStaticMesh* M = Plant(TEXT("Jug_Water_mid"))) B.Water = Put(M, nullptr, FVector::ZeroVector, S, B.Root); else B.Water = CylY(.15 * Scale, .44 * Scale, Solid(TEXT("2a7fe0"), .2f), 0, .225 * Scale, 0, B.Root); }
		if (B.Water) B.Water->SetTranslucentSortPriority(1);      // painted after the bottle round it, or it goes missing from some sides
		if (bCap) B.Cap = CapPiece(FVector(0, .6 * Scale, 0), Scale, B.Root);
		return B;
	}
	UStaticMeshComponent* CapPiece(const FVector& J, double Scale, FNode* Parent = nullptr)
	{
		if (UStaticMesh* M = Plant(TEXT("Jug_Cap_mid"))) return Put(M, nullptr, J, FVector(Scale), Parent);
		return CylY(.056 * Scale, .07 * Scale, Solid(TEXT("f4f6f7"), .45f), J.X, J.Y, J.Z, Parent);
	}

	// ---- moving and clicking
	static void To(FNode* N, const FVector& J) { if (N) N->SetRelativeLocation(P3(J)); }
	static void Turn(FNode* N, const FQuat& Q) { if (N) N->SetRelativeRotation(Q); }
	static void NoHit(UPrimitiveComponent* C) { if (C) C->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
	static TArray<FNode*> All(FNode* N) { TArray<FNode*> A; if (N) { N->GetChildrenComponents(true, A); A.Add(N); } return A; }
	void Tag(FNode* N, int32 Id) { for (FNode* C : All(N)) Ids.Add(C, Id); }
	static void Hide(FNode* N) { for (FNode* C : All(N)) { C->SetVisibility(false); if (UPrimitiveComponent* P = Cast<UPrimitiveComponent>(C)) NoHit(P); } }
	static void Show(FNode* N, bool b) { for (FNode* C : All(N)) C->SetVisibility(b); }

	bool Trace(const FVector2D& Ndc, int32& OutId) const       // Ndc: -1..1, x right, y up
	{
		OutId = -1; UWorld* W = World.Get(); if (!W || !Cam) return false;
		const FTransform T = Cam->GetComponentTransform(); const FVector A = T.GetLocation();
		const FVector D = (T.GetUnitAxis(EAxis::X) + T.GetUnitAxis(EAxis::Y) * Ndc.X * TanV * Aspect + T.GetUnitAxis(EAxis::Z) * Ndc.Y * TanV).GetSafeNormal();
		FHitResult Hit; if (!W->LineTraceSingleByChannel(Hit, A, A + D * 4000, ECC_Visibility, FCollisionQueryParams(NAME_None, true))) return false;
		if (const int32* Id = Ids.Find(Hit.GetComponent())) OutId = *Id;
		return Hit.GetActor() == Actor.Get();
	}
	float Need(float HalfWidth) const { return HalfWidth / (Tan19 * Aspect); }   // how far back to stand to see this much each side
	// Aims the camera. Top and Bot must stay above the panel: if they do not, the view widens and tips until they do.
	void Aim(const FVector& Pos, const FVector& Look, const FVector* Top = nullptr, const FVector* Bot = nullptr)
	{
		if (!Cam) return;
		FVector F = (P3(Look) - P3(Pos)).GetSafeNormal(); const FVector R = FVector::CrossProduct(FVector::UpVector, F).GetSafeNormal(), U = FVector::CrossProduct(F, R);
		TanV = Tan19; float Tip = 0;
		if (Top && Bot)
		{
			auto Ang = [&](const FVector& J) { const FVector D = P3(J) - P3(Pos); return FMath::Atan2(float(D | U), float(D | F)); };
			const float Hi = Ang(*Top), Lo = Ang(*Bot);
			for (float H = 19; H <= 36; H += .5f)
			{
				TanV = FMath::Tan(FMath::DegreesToRadians(H)); const float MaxA = FMath::Atan(TanV * .94f), MinA = FMath::Atan(TanV * FMath::Clamp(2 * PanelFrac - .97f, -.94f, .6f));
				if (MaxA - MinA < Hi - Lo && H < 36) continue;
				if (Lo < MinA) Tip = MinA - Lo; else if (Hi > MaxA) Tip = MaxA - Hi;     // Tip > 0: the picture moves up, the camera tips down
				break;
			}
		}
		F = F * FMath::Cos(Tip) - U * FMath::Sin(Tip);
		Cam->SetRelativeLocationAndRotation(P3(Pos), FRotationMatrix::MakeFromXZ(F, FVector::UpVector).ToQuat());
		Cam->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(TanV * Aspect)));
	}
};

// ------------------------------------------------------------------------------------------------ what every game shares
struct FBtnInfo { FString Label; int32 N = 0; bool bRed = false; };
struct FPanelInfo
{
	FString Title, Text, State, Msg, Go, Note; TArray<FBtnInfo> Row; bool bGoOn = true;
	bool bRestart = false, bRestartOn = false;             // the big yellow Restart button above the panel
	FString Key() const { FString K = Title + Text + State + Msg + Go + Note + (bGoOn ? TEXT("1") : TEXT("0")) + (bRestart ? TEXT("1") : TEXT("0")) + (bRestartOn ? TEXT("1") : TEXT("0")); for (const FBtnInfo& B : Row) K += B.Label + (B.bRed ? TEXT("!") : TEXT(".")); return K; }
};
struct FResultInfo { FString Title; bool bGood = true; TArray<TPair<bool, FString>> Lines; void Add(bool b, const FString& T) { Lines.Emplace(b, T); } };

struct FGame
{
	FStage& G; FSLState& S; const ESLStation St; TArray<FSLBottle> Held;   // a copy of what the machine held when the close-up opened
	FSLFix Fix; FString Msg; float T = 0; bool bPlaying = false, bWantFinish = false, bOrbit = false, bClickSound = true;
	float Yaw = 0, Pitch = 0, Zoom = 1;
	FGame(FStage& InG, FSLState& InS, ESLStation InSt, const TArray<FSLBottle>& H) : G(InG), S(InS), St(InSt), Held(H) { Fix.Station = InSt; }
	virtual ~FGame() {}
	virtual void Start() = 0;
	virtual void Update(float Dt) = 0;
	virtual void Click(int32 Id) = 0;                      // Id -1: a piece that means nothing
	virtual void Act(int32 N) {}                           // number key N + 1, or a panel button
	virtual bool CanFinish() { return true; }
	virtual FString NotYet() { return FString(); }         // why it cannot restart yet
	virtual FPanelInfo Panel() { return FPanelInfo(); }    // empty title: no panel
	virtual FResultInfo Finish() = 0;                      // fills Fix
	virtual bool KeepsOnLeave() { return false; }          // true: Fix counts although the player walked out
	virtual void SolveStep() = 0;                          // tests: do one right thing
	virtual void Right(TArray<int32>& Out) const {}        // tests: which pieces still want a click
	bool Hard() const { return St != ESLStation::Num && S.M[(int32)St].bHard; }
	int32 Problems(int32 Max) const { static const int32 Base[] = { 1, 1, 2 }; return FMath::Min(Max, Any(Base) + (S.Shift - 1) / 2 + (Hard() ? 1 : 0)); }
};

// ------------------------------------------------------------------------------------------------ 10.2 visual window
// The lit wall behind the bottles. It was aab4be: as light as the bottles' own plastic, so they vanished into it.
FString GVisualWall = TEXT("7a838c");
FAutoConsoleVariableRef CVarVisualWall(TEXT("SL.VisualWall"), GVisualWall, TEXT("Colour of the wall behind the bottles in the visual inspection, as rrggbb. Changes at once"));
// Tests: -1 = by chance, as in the game. 0 to 7 = that trash on the bottom, 10 to 17 = the same up the side, 8 = a sticker
int32 GVisualShow = -1;
#if !UE_BUILD_SHIPPING
FAutoConsoleVariableRef CVarVisualShow(TEXT("SL.VisualShow"), GVisualShow, TEXT("Tests: which fault the next dirty bottle gets. 0-7 trash on the bottom, 10-17 trash up the side, 8 sticker, -1 by chance"));
#endif

struct FVisualGame : FGame
{
	using FGame::FGame;
	static constexpr double S5 = 1.6, R5 = .163 * S5;
	struct FB { FJug J; FNode* Spin = nullptr; FMat* Glass = nullptr; FNode* Ring = nullptr; FMat* RingM = nullptr; bool bTrash = false, bSticker = false, bSmell = false, bPulled = false; FString Trash; float V = 0, A = 0;
		TArray<UStaticMeshComponent*> Puff; TArray<float> Ph, Sd; TArray<FMat*> PuffM; int32 Id = 0; bool Bad() const { return bTrash || bSticker || bSmell; } };
	TArray<FB> B; float Span = 0; FMat* Lit = nullptr; FString Wall;

	FString MakeTrash(FNode* Into)
	{
		const int32 K = GVisualShow >= 0 ? GVisualShow % 10 % 8 : FMath::RandRange(0, 7); static const TCHAR* Bright[] = { TEXT("e53935"), TEXT("fdd835"), TEXT("43a047"), TEXT("8e24aa"), TEXT("fb8c00") };
		static const TCHAR* Names[] = { TEXT("A Candy Wrapper"), TEXT("A Cigarette Butt"), TEXT("A Loose Cap"), TEXT("A Leaf"), TEXT("A Dead Bug"), TEXT("A Straw"), TEXT("A Coin"), TEXT("A Piece Of Tape") };
		if (K == 0) { FMat* M = G.Solid(Any(Bright), .4f, .3f); G.Ball(.028, M, 0, .02, 0, Into); for (int32 s : { -1, 1 }) { UStaticMeshComponent* C = G.Put(G.ConeM, M, FVector(s * .04, .02, 0), FVector(.05, .05, .035), Into); G.Turn(C, R3(0, 0, 1, s * PI / 2)); } }
		if (K == 1) { G.CylX(.011, .07, G.Solid(TEXT("f2f2ee")), 0, .012, 0, Into); G.CylX(.0115, .026, G.Solid(TEXT("d9822b")), .047, .012, 0, Into); }
		if (K == 2) { static const TCHAR* C[] = { TEXT("1f6fd1"), TEXT("ff4a3d"), TEXT("f4f4f4") }; G.CylY(.034, .022, G.Solid(Any(C)), 0, .012, 0, Into); }
		if (K == 3) { static const TCHAR* C[] = { TEXT("7a8f2a"), TEXT("8a5a2b") }; FMat* M = G.Solid(Any(C), .8f); G.Put(G.Sphere, M, FVector(0, .012, 0), FVector(.1, .05, .006), Into); G.Box(.05, .003, .004, M, .06, .012, 0, Into); }
		if (K == 4) { FMat* M = G.Solid(TEXT("151515"), .4f); G.Put(G.Sphere, M, FVector(0, .014, 0), FVector(.05, .034, .024), Into); for (int32 k = 0; k < 6; k++) { UStaticMeshComponent* L = G.Box(.03, .003, .003, M, (k % 3 - 1) * .012, .012, k < 3 ? .02 : -.02, Into); G.Turn(L, R3(0, 1, 0, (k < 3 ? 1 : -1) * 1.0)); } }
		if (K == 5) { static const TCHAR* C[] = { TEXT("ff5a5a"), TEXT("e8e8e8"), TEXT("4aa8ff") }; G.Turn(G.CylY(.006, .125, G.Solid(Any(C)), 0, .025, 0, Into), R3(0, 0, 1, PI / 2 - .25)); }
		if (K == 6) G.CylY(.022, .004, G.Solid(TEXT("c9a23a"), .3f, .8f), 0, .004, 0, Into);
		if (K == 7) G.Box(.07, .003, .03, G.Solid(TEXT("b8b8b0")), 0, .004, 0, Into);
		return Names[K];
	}
	// a patch that follows the bottle's side: thin upright strips. Oval ones get shorter toward the ends.
	void Patch(FNode* Into, float Th, float Y, float Wide, float High, bool bOval, const FLinearColor& C, float Lift)
	{
		const int32 N = 17; TArray<FTransform> At; const double R = R5 + Lift;
		for (int32 k = 0; k < N; k++)
		{
			const double U = (k + .5) / N * 2 - 1, A = Th + U * Wide / 2 / R5, H = bOval ? High * FMath::Sqrt(1 - U * U) : High;
			At.Add(FTransform(FQuat(FVector::UpVector, A), FVector(FMath::Cos(A), FMath::Sin(A), 0) * R * 100, FVector(.004, Wide / N * 1.06, H)));
		}
		G.Many(At, G.Solid(C, .6f), FVector(0, Y, 0), Into)->SetCastShadow(false);
	}
	void MakeSticker(FNode* Into)
	{
		const float H = Rr(.18f, .24f), W = H * 1.5f, Th = Rr(0, 6.28f), Y = FMath::RandBool() ? .385f : .125f; const FLinearColor White(.9f, .9f, .9f), Black(.01f, .01f, .01f);
		static const TCHAR* Bright[] = { TEXT("ffeb3b"), TEXT("ff7043"), TEXT("4fc3f7"), TEXT("e91e63"), TEXT("8bc34a"), TEXT("b388ff"), TEXT("ffb74d"), TEXT("00e5ff") };
		auto Word = [&](const FString& Str, float Size, const FLinearColor& C, float Dy)
		{
			UTextRenderComponent* X = G.Text(Str, Size, C, FVector(0, Y + Dy, 0), Into); const FVector N(FMath::Cos(Th), FMath::Sin(Th), 0);
			X->SetRelativeLocation(N * (R5 + .012) * 100 + FVector(0, 0, (Y + Dy) * 100)); X->SetRelativeRotation(FRotationMatrix::MakeFromXZ(N, FVector::UpVector).ToQuat());
		};
		const int32 K = FMath::RandRange(0, 4);
		if (K == 0)                                                                                             // a smiley
		{
			Patch(Into, Th, Y, H, H, true, White, .001f); Patch(Into, Th, Y, H * .9f, H * .9f, true, Hex(FMath::RandBool() ? TEXT("ffd600") : TEXT("69f0ae")), .004f);
			for (int32 s : { -1, 1 }) Patch(Into, Th + s * H * .18f / R5, Y + H * .12f, H * .11f, H * .2f, true, Black, .007f);
			Patch(Into, Th, Y - H * .22f, H * .42f, H * .07f, true, Black, .007f);
		}
		if (K == 1)                                                                                             // a produce sticker
		{
			static const TCHAR* C[] = { TEXT("2e7d32"), TEXT("1565c0"), TEXT("c62828"), TEXT("ef6c00") }; static const TCHAR* Fr[] = { TEXT("BANANA"), TEXT("GALA"), TEXT("NAVEL"), TEXT("MELON"), TEXT("LEMON"), TEXT("KIWI") };
			Patch(Into, Th, Y, W, H, true, White, .001f); Patch(Into, Th, Y, W * .92f, H * .9f, true, Hex(Any(C)), .004f);
			Word(FString::FromInt(FMath::RandRange(4011, 4899)), H * .34f, FLinearColor::White, H * .1f); Word(Any(Fr), H * .2f, FLinearColor::White, -H * .2f);
		}
		if (K == 2)                                                                                             // a made-up band
		{
			static const TCHAR* Bands[] = { TEXT("RUSTY VALVES"), TEXT("NOISE PILOTS"), TEXT("DEAD BATTERY"), TEXT("NEON GOATS"), TEXT("FORKLIFT FURY"), TEXT("LOUD SODA"), TEXT("STATIC BLOOM") };
			const FLinearColor C = Hex(Any(Bright)); FString A, Bn; FString(Any(Bands)).Split(TEXT(" "), &A, &Bn);
			Patch(Into, Th, Y, W, H, false, C, .001f); Patch(Into, Th, Y, W * .92f, H * .88f, false, Black, .004f); Word(A, H * .3f, C, H * .18f); Word(Bn, H * .3f, C, -H * .18f);
		}
		if (K == 3) { Patch(Into, Th, Y, W, H * .8f, true, Hex(FMath::RandBool() ? TEXT("ff6d00") : TEXT("ffd600")), .001f); static const TCHAR* Pr[] = { TEXT("$1.99"), TEXT("SALE"), TEXT("2 FOR 1"), TEXT("NEW!") }; Word(Any(Pr), H * .36f, Black, 0); }
		if (K == 4) { Patch(Into, Th, Y, H, H, true, White, .001f); Patch(Into, Th, Y, H * .9f, H * .9f, true, Hex(Any(Bright)), .004f); static const TCHAR* Yo[] = { TEXT("RAD!"), TEXT("WOW"), TEXT("COOL"), TEXT("YUM"), TEXT("HI!"), TEXT("LOVE") }; Word(Any(Yo), H * .32f, Black, 0); }
	}
	virtual void Start() override
	{
		G.Room(TEXT("161a1f")); FMat* Fr = G.Solid(TEXT("ffc21a"), .5f); Wall = GVisualWall; Lit = G.Lamp(*Wall);
		G.Box(5.6, 2.4, .04, Lit, 0, .8, -.92);                                                              // the backlit panel, its frame, the belt and its back rail
		G.Box(6, .2, .2, Fr, 0, 2.05, -.85); G.Box(6, .2, .2, Fr, 0, -.45, -.85); for (int32 s : { -1, 1 }) G.Box(.2, 2.7, .2, Fr, s * 2.9, .8, -.85);
		G.Box(6, .06, .8, G.Solid(TEXT("2a2f35"), .8f), 0, -.03, 0); G.Box(6, .12, .05, G.Solid(TEXT("6c7782"), .4f, .5f), 0, .03, -.43);
		// one to three bottles, the one that tripped it first; never leave out a bad one lane 1 is holding
		auto IsBad = [](const FSLBottle& Q) { return Q.bDirty || Q.bSmelly || Q.Defect == ESLDefect::Smell || Q.Defect == ESLDefect::Dirt; };
		static const int32 Many3[] = { 1, 2, 2, 3, 3 }; int32 N = GVisualShow >= 0 ? 3 : Any(Many3);
		for (int32 k = 0; k < FMath::Min(3, Held.Num()); k++) if (IsBad(Held[k])) N = FMath::Max(N, k + 1);
		N = FMath::Min3(N, Held.Num(), 3); Span = N * .75f;
		for (int32 k = 0; k < N; k++)
		{
			const FSLBottle& H = Held[k]; FB X; X.Id = H.Id; X.Glass = G.Glass(JugBlue, .15f, .05f);
			X.J = G.Jug(FVector((k - (N - 1) / 2.0) * .75, 0, 0), S5, X.Glass, false, false); X.Spin = G.Group(0, 0, 0, X.J.Root); X.A = Rr(0, 6.28f); X.V = Rr(.35f, .6f) * (FMath::RandBool() ? 1 : -1);
			if (H.bDirty || H.Defect == ESLDefect::Dirt) { if (GVisualShow >= 0 ? GVisualShow != 8 : FMath::FRand() < .667f) X.bTrash = true; else X.bSticker = true; }
			X.bSmell = H.bSmelly || H.Defect == ESLDefect::Smell;
			if (FMath::FRand() < .35f) G.CylY(R5 * .85, .014, G.Glass(TEXT("7fb8e0"), .35f), 0, .012, 0, X.Spin);   // a little water left over: harmless
			if (X.bTrash)
			{
				const float A = Rr(0, 6.28f); const bool bFloor = GVisualShow >= 0 ? GVisualShow < 8 : FMath::FRand() < .7f; const double D = bFloor ? Rr(0, R5 * .6) : R5 * .8;
				FNode* O = G.Group(FMath::Cos(A) * D, bFloor ? .02 : Rr(.2f, .55f), FMath::Sin(A) * D, X.Spin); O->SetRelativeScale3D(FVector(1.8)); G.Turn(O, R3(0, 1, 0, Rr(0, 6.28f))); X.Trash = MakeTrash(O); if (X.Trash == TEXT("A Straw")) O->SetRelativeLocation(FVector(0, 0, 2));      // long: anywhere else it pokes out through the side
			}
			if (X.bSticker) MakeSticker(X.Spin);
			if (X.bSmell) for (int32 j = 0; j < 14; j++) { FMat* M = G.Glass(TEXT("d4ea5e"), 0, 1); UStaticMeshComponent* Pf = G.Ball(.05, M, 0, 1, 0, X.J.Root); FStage::NoHit(Pf); Pf->SetCastShadow(false); X.Puff.Add(Pf); X.PuffM.Add(M); X.Ph.Add(j / 14.f); X.Sd.Add(Rr(0, 6.28f)); }
			X.RingM = G.Lamp(TEXT("ff4a3d")); X.Ring = G.Ring(.34, .05, .01, X.RingM, FVector(0, .008, 0), X.J.Root); X.Ring->SetVisibility(false);
			G.Tag(X.J.Root, k); B.Add(MoveTemp(X));
		}
	}
	virtual void Update(float Dt) override
	{
		if (Wall != GVisualWall) { Wall = GVisualWall; G.Glow(Lit, Hex(*Wall)); }
		T += Dt; const FVector Top(0, 1.45, 0), Bot(0, -.06, .4); G.Aim(FVector(0, .45, FMath::Max(3.2f, G.Need(Span / 2 + .3f))), FVector(0, .2, 0), &Top, &Bot);
		for (FB& X : B)
		{
			X.A += X.V * Dt; G.Turn(X.Spin, R3(0, 1, 0, X.A)); G.Glow(X.RingM, Hex(TEXT("ff4a3d")) * (.6f + .4f * FMath::Sin(T * 6)));
			for (int32 j = 0; j < X.Puff.Num(); j++)
			{
				float& U = X.Ph[j]; U = FMath::Fmod(U + Dt * .35f, 1.f); G.To(X.Puff[j], FVector(FMath::Sin(U * 3 + X.Sd[j]) * .07, .6 * S5 - .02 + U * .75, FMath::Cos(U * 2 + X.Sd[j]) * .04));
				X.Puff[j]->SetRelativeScale3D(FVector(.07 + U * .3)); G.Opacity(X.PuffM[j], FMath::Min(1.f, FMath::Sin(U * PI) * 1.3f) * .4f);
			}
		}
	}
	void Toggle(int32 K)
	{
		if (!B.IsValidIndex(K)) return;
		FB& X = B[K]; X.bPulled = !X.bPulled; X.Ring->SetVisibility(X.bPulled); X.Glass->SetVectorParameterValue(TEXT("Colour"), Hex(X.bPulled ? TEXT("ff6a5a") : JugBlue)); G.Opacity(X.Glass, X.bPulled ? .3f : .15f);
	}
	virtual void Click(int32 Id) override { Toggle(Id); }
	virtual void Act(int32 N) override { Toggle(N); }
	virtual FPanelInfo Panel() override
	{
		FPanelInfo P; P.Title = TEXT("Visual Inspection");
		if (!B.Num()) { P.Text = TEXT("Nothing at the window. The sensor tripped on its own."); P.Go = TEXT("Reset And Release The Line"); return P; }
		bool bAny = false; for (int32 k = 0; k < B.Num(); k++) { bAny |= B[k].bPulled; P.Row.Add({ FString::Printf(TEXT("Bottle %d: %s"), k + 1, B[k].bPulled ? TEXT("Pull") : TEXT("Pass")), k, B[k].bPulled }); }
		P.Text = TEXT("Pull any bottle with trash or an object inside, a sticker on it, or vapor coming out the top. A little water in the bottom is normal. Nothing wrong? It's a false trip: release the line.");
		P.Go = bAny ? TEXT("Pull Marked Bottles, Release The Line") : TEXT("All Clean: Release The Line");
		P.Note = FString::Printf(TEXT("Click a bottle or press 1-%d. Enter releases the line. The bottles turn slowly, so watch the back side too."), B.Num()); return P;
	}
	virtual FResultInfo Finish() override
	{
		FResultInfo R; bool bBad = false;
		for (int32 k = 0; k < B.Num(); k++)
		{
			const FB& X = B[k]; const FString N = FString::Printf(TEXT("Bottle %d"), k + 1); TArray<FString> W; bBad |= X.Bad();
			if (X.bTrash) W.Add(FString::Printf(TEXT("trash inside (%s)"), *X.Trash)); if (X.bSticker) W.Add(TEXT("a sticker on the side")); if (X.bSmell) W.Add(TEXT("vapor coming out the top (bad smell)"));
			const FString What = FString::Join(W, TEXT(" and ")); if (X.bPulled) { Fix.PulledIds.Add(X.Id); G.Hide(X.J.Root); }
			if (X.Bad() && X.bPulled) R.Add(true, N + TEXT(": pulled. It had ") + What + TEXT("."));
			else if (X.Bad()) { R.bGood = false; R.Add(false, N + TEXT(" had ") + What + TEXT(". It went down the line.")); }
			else if (X.bPulled) { R.bGood = false; R.Add(false, N + TEXT(" was clean. A good bottle wasted (-$2).")); }
			else R.Add(true, N + TEXT(" was clean. Passed."));
		}
		R.Title = !R.bGood ? TEXT("Line Released, With Mistakes") : bBad ? TEXT("Good Call! Line Released.") : TEXT("False Trip. Nothing Wrong, Line Released."); return R;
	}
	virtual void SolveStep() override { for (int32 k = 0; k < B.Num(); k++) if (B[k].Bad() != B[k].bPulled) { Toggle(k); return; } bWantFinish = true; }
	virtual void Right(TArray<int32>& Out) const override { for (int32 k = 0; k < B.Num(); k++) if (B[k].Bad() != B[k].bPulled) Out.Add(k); }
};

// ------------------------------------------------------------------------------------------------ 10.3 leak tester and filler
struct FSlotGame : FGame
{
	enum EProb { None, Short, Between, Tipped, Leaker };
	static constexpr int32 N = 12; static constexpr double Pitch = .46, S6 = 1.15, R6 = .163 * S6;
	struct FB { FNode* Node = nullptr; UStaticMeshComponent* Water = nullptr; EProb Prob = None; bool bFixed = false, bPull = false; float A = -1; FVector P, P0; FQuat Q = FQuat::Identity, Q0 = FQuat::Identity; bool Jam() const { return Prob == Short || Prob == Between || Prob == Tipped; } };
	FB B[N]; FNode* Heads = nullptr; bool bFill, bLeak; float FillT = -1;
	FSlotGame(FStage& InG, FSLState& InS, ESLStation InSt, const TArray<FSLBottle>& H) : FGame(InG, InS, InSt, H), bFill(InSt == ESLStation::Fill), bLeak(InSt == ESLStation::Leak && InS.Mach(InSt).bLeakMode) {}
	static double SlotX(int32 K) { return (K - (N - 1) / 2.0) * Pitch; }
	int32 Left() const { int32 C = 0; for (const FB& X : B) C += bLeak ? X.Prob == Leaker && !X.bPull : X.Jam(); return C; }

	virtual void Start() override
	{
		G.Room(TEXT("1b2026")); FMat *Steel = G.Solid(TEXT("9aa6b2"), .35f, .55f), *Dark = G.Solid(TEXT("2a2f35"), .8f), *Body = G.Solid(bFill ? TEXT("3ddc84") : TEXT("4aa8ff"), .5f);
		const double L = N * Pitch;
		G.Box(L + .5, .04, .6, Steel, 0, -.02, -.05); for (int32 k = 0; k <= N; k++) G.Box(.03, .3, .42, Steel, (k - N / 2.0) * Pitch, .15, -.06);   // bed, dividers, back stop, infeed belt, pusher bar
		G.Box(L + .1, .35, .05, Steel, 0, .175, -.265); G.Box(L + .5, .03, .75, Dark, 0, -.018, .63); G.Box(L, .14, .06, G.Solid(TEXT("ffc21a"), .5f), 0, .07, 1.02);
		for (int32 s : { -1, 1 }) G.Box(.15, 1.35, .15, Body, s * (L / 2 + .25), .65, -.02);
		Heads = G.Group(0, 0, 0); G.Box(L + .6, .18, .25, Body, 0, 1.3, -.02, Heads);
		for (int32 k = 0; k < N; k++)
		{
			if (bFill) { G.Box(.05, .32, .05, Steel, SlotX(k), 1.05, -.02, Heads); G.Box(.1, .05, .1, Dark, SlotX(k), .88, -.02, Heads); }
			else G.CylY(.13, .16, Dark, SlotX(k), 1.1, -.02, Heads);
		}
		if (bLeak)
		{
			for (int32 K : S.Mach(St).BadSlots) if (K >= 0 && K < N) B[K].Prob = Leaker;
			if (!Left()) B[FMath::RandRange(0, FMath::Clamp(Held.Num(), 1, N) - 1)].Prob = Leaker;               // always something to pull
			for (int32 k = 0; k < N; k++) G.Ball(.045, G.Lamp(B[k].Prob == Leaker ? TEXT("ff2d20") : TEXT("36ff7a")), SlotX(k), 1.1, .14, Heads);
		}
		else { const TArray<int32> At = Shuffled(N); const int32 C = Problems(5); for (int32 k = 0; k < C; k++) B[At[k]].Prob = EProb(FMath::RandRange(Short, Tipped)); }
		const bool bSubtle = S.Shift >= 3; FMat* Blue = bFill ? G.Solid(TEXT("2a7fe0"), .2f) : nullptr;
		for (int32 k = 0; k < N; k++)
		{
			FB& X = B[k]; X.P = FVector(SlotX(k), 0, 0); X.Node = G.Jug(X.P, S6, G.Glass(JugBlue, .32f, .15f), false, false).Root;
			if (X.Prob == Short) X.P.Z = bSubtle ? Rr(.17f, .24f) : Rr(.3f, .4f);
			if (X.Prob == Between) { const int32 s = k < N - 1 ? 1 : -1; X.P.X += s * Pitch / 2; X.P.Z = .42; X.Q = R3(0, 0, 1, -s * .14); }
			if (X.Prob == Tipped) { X.P = FVector(SlotX(k), R6, .25); X.Q = R3(1, 0, 0, PI / 2); }
			if (bFill) { X.Water = G.CylY(R6 * .9, .01, Blue, 0, .01, 0, X.Node); X.Water->SetVisibility(false); }
			G.To(X.Node, X.P); G.Turn(X.Node, X.Q); G.Tag(X.Node, k);
		}
	}
	virtual void Update(float Dt) override
	{
		T += Dt; const double D = 5.21 * FMath::Max(5.1f, G.Need(N * Pitch / 2 + .6f)) / 5.1; const FVector Top(0, 2.1, -.02), Bot(0, 0, 1.06);
		G.Aim(FVector(0, -.15 + FMath::Sin(.49) * D, FMath::Cos(.49) * D), FVector(0, -.15, 0), &Top, &Bot);
		for (int32 k = 0; k < N; k++)
		{
			FB& X = B[k]; if (X.A < 0 || X.A >= 1) continue;
			if (X.bPull)                                                                                       // straight up out of its slot, then out toward you and gone
			{
				X.A = FMath::Min(1.f, X.A + Dt / .45f); G.To(X.Node, FVector(SlotX(k), .9 * Ease(X.A / .5f), 1.6 * Ease((X.A - .4f) / .6f))); if (X.A >= 1) G.Hide(X.Node);
			}
			else { X.A = FMath::Min(1.f, X.A + Dt / .22f); const float U = Quick(X.A); G.To(X.Node, FMath::Lerp(X.P0, FVector(SlotX(k), 0, 0), U)); G.Turn(X.Node, FQuat::Slerp(X.Q0, FQuat::Identity, U)); }
		}
		if (FillT >= 0)                                                                                        // nozzles drop, water rises, nozzles lift
		{
			FillT += Dt; G.To(Heads, FVector(0, -.3 * (Ease(FillT / .2f) - Ease((FillT - 1.1f) / .2f)), 0));
			for (FB& X : B) if (X.Water) { const double H = FMath::Max(.002, .44 * S6 * Ease((FillT - .2f) / .9f)); X.Water->SetVisibility(true); X.Water->SetRelativeScale3D(FVector(R6 * 1.8, R6 * 1.8, H)); G.To(X.Water, FVector(0, .01 + H / 2, 0)); }
		}
	}
	virtual void Click(int32 K) override
	{
		if (K < 0 || K >= N || FillT >= 0) return; FB& X = B[K];
		if (bLeak) { if (X.bPull) return; X.bPull = true; X.A = 0; Msg = X.Prob == Leaker ? TEXT("") : TEXT("That one passed the test (green lamp): a good bottle wasted (-$2)."); return; }
		if (X.Jam()) { X.Prob = None; X.bFixed = true; X.A = 0; X.P0 = X.P; X.Q0 = X.Q; Msg.Empty(); return; }
		Msg = TEXT("That bottle is seated fine.");
	}
	virtual bool CanFinish() override { return Left() == 0; }
	virtual FString NotYet() override { return bLeak ? TEXT("Pull the leaker first.") : TEXT("Clear the jams first."); }
	virtual FPanelInfo Panel() override
	{
		FPanelInfo P; const int32 L = Left(); P.Msg = Msg; P.bRestart = true; P.bRestartOn = L == 0;
		if (bLeak)
		{
			P.Title = TEXT("Leak Tester: Leaker Found"); P.Text = TEXT("The test head over a leaking bottle shows a red lamp; the good ones are green. Click the leaker to pull it out by hand.");
			P.State = L ? FString::Printf(TEXT("%d Leaker%s Still In The Slots."), L, S1(L)) : FString(TEXT("Leakers Pulled.")); P.Note = TEXT("Click the bottle under the red lamp. The yellow Restart button (or Enter) restarts once the leakers are out."); return P;
		}
		P.Title = bFill ? TEXT("Filler: Slot Jam") : TEXT("Leak Tester: Slot Jam"); P.Text = TEXT("Click any bottle that's pushed back, stuck between slots or tipped over to seat it.");
		P.State = L ? FString::Printf(TEXT("%d Slot%s Still Jammed."), L, S1(L)) : FString(TEXT("All 12 Slots Are Clear.")); P.Note = TEXT("Click the bottles. The yellow Restart button (or Enter) restarts once the slots are clear."); return P;
	}
	virtual FResultInfo Finish() override
	{
		FResultInfo R;
		if (bLeak)
		{
			int32 Bad = 0, Good = 0; for (int32 k = 0; k < N; k++) if (B[k].bPull) { (B[k].Prob == Leaker ? Bad : Good)++; if (Held.IsValidIndex(k)) Fix.PulledIds.Add(Held[k].Id); }
			R.bGood = !Good; R.Title = Good ? TEXT("Leaker Pulled, With Mistakes") : TEXT("Leaker Pulled. Leak Tester Restarted."); R.Add(true, FString::Printf(TEXT("Pulled %d leaking bottle%s by hand."), Bad, S1(Bad)));
			if (Good) R.Add(false, FString::Printf(TEXT("Pulled %d good bottle%s too (-$%d)."), Good, S1(Good), 2 * Good)); return R;
		}
		int32 C = 0; for (const FB& X : B) C += X.bFixed; if (bFill) FillT = 0;
		R.Title = FString::Printf(TEXT("Slots Clear. %s Restarted."), bFill ? TEXT("Filler") : TEXT("Leak Tester")); R.Add(true, FString::Printf(TEXT("Seated %d bottle%s. The %s come down and it runs again."), C, S1(C), bFill ? TEXT("fill nozzles") : TEXT("air heads"))); return R;
	}
	virtual void SolveStep() override { for (int32 k = 0; k < N; k++) if (bLeak ? B[k].Prob == Leaker && !B[k].bPull : B[k].Jam()) { Click(k); return; } bWantFinish = true; }
	virtual void Right(TArray<int32>& Out) const override { for (int32 k = 0; k < N; k++) if (bLeak ? B[k].Prob == Leaker && !B[k].bPull : B[k].Jam()) Out.Add(k); }
};

// ------------------------------------------------------------------------------------------------ 10.4 decapper
struct FDecapGame : FGame
{
	using FGame::FGame;
	enum EProb { Clean, CapOn, Tilt, Tamper };
	static constexpr double S7 = 1.5, Pitch = .95, Top7 = .6 * S7, Up = 1.75;
	struct FB { FNode *Root = nullptr, *Cap = nullptr, *Claw = nullptr; FNode* Finger[3] = {}; EProb Prob = Clean; bool bDone = false; float A = -1; double X = 0; };
	FB B[3]; int32 Count = 0; float ExitT = -1;
	int32 Left() const { int32 C = 0; for (const FB& X : B) C += X.Prob != Clean && !X.bDone; return C; }
	bool Busy() const { for (const FB& X : B) if (X.A >= 0) return true; return false; }

	virtual void Start() override
	{
		G.Room(TEXT("1b2026")); FMat *Steel = G.Solid(TEXT("9aa6b2"), .35f, .55f), *Dark = G.Solid(TEXT("2a2f35"), .8f), *Body = G.Solid(TEXT("4aa8ff"), .5f), *Red = G.Solid(TEXT("c0392b"));
		G.Box(6.4, .05, .7, Dark, 1.1, -.025, 0); for (double Z : { -.38, .38 }) G.Box(6.4, .12, .04, Steel, 1.1, .06, Z);
		for (int32 s : { -1, 1 }) G.Box(.18, 2.4, .18, Body, s * 1.75, 1.2, -.45); G.Box(3.7, .22, .3, Body, 0, 2.4, -.45); G.Box(3.3, .1, .5, Body, 0, 2.52, -.15);
		G.Box(.6, .04, .6, Red, -2.5, .02, .2); for (int32 s : { -1, 1 }) { G.Box(.04, .5, .6, Red, -2.5 + s * .28, .25, .2); G.Box(.52, .5, .04, Red, -2.5, .25, .2 + s * .28); }   // the open scrap bin
		static const EProb Early[] = { CapOn, CapOn, Tilt }, Late[] = { CapOn, CapOn, Tilt, Tamper };
		Count = Problems(3); const TArray<int32> At = Shuffled(3); for (int32 k = 0; k < Count; k++) B[At[k]].Prob = S.Shift >= 3 ? Any(Late) : Any(Early);
		for (int32 k = 0; k < 3; k++)
		{
			FB& X = B[k]; X.X = (k - 1) * Pitch; X.Root = G.Jug(FVector(X.X, 0, 0), S7, G.Glass(JugBlue, .3f), false, false).Root;
			if (X.Prob == CapOn) X.Cap = G.CapPiece(FVector(0, Top7, 0), S7, X.Root);
			if (X.Prob == Tilt) { const double A = Rr(.35f, .6f) * (FMath::RandBool() ? 1 : -1); X.Cap = G.CapPiece(FVector(A * -.05, Top7 + .05, 0), S7, X.Root); G.Turn(X.Cap, R3(0, 0, 1, A)); }
			if (X.Prob == Tamper) X.Cap = G.Ring(.078, .014, .03, G.Solid(TEXT("f4f6f7"), .45f), FVector(0, Top7 - .07, 0), X.Root);
			// the claw hangs on the gantry, not on the bottle
			X.Claw = G.Group(X.X, Up, 0); X.Claw->SetRelativeScale3D(FVector(S7)); UStaticMesh *Hand = Plant(TEXT("Claw1")), *Fi = Plant(TEXT("Claw1_Finger1"));
			if (Hand) G.Put(Hand, nullptr, FVector::ZeroVector, FVector(1), X.Claw); else G.CylY(.075, .1, Body, 0, .04, 0, X.Claw);
			G.CylY(.02, 1.4, Steel, 0, 1.0, 0, X.Claw);
			for (int32 f = 0; f < 3; f++)
			{
				const double A = f * 2 * PI / 3; X.Finger[f] = G.Group(FMath::Cos(A) * .05, 0, FMath::Sin(A) * .05, X.Claw);
				if (Fi) G.Put(Fi, nullptr, FVector::ZeroVector, FVector(1), X.Finger[f]); else G.Box(.017, .1, .03, Steel, .01, -.045, 0, X.Finger[f]);
			}
			Open(X, .45f); G.Tag(X.Root, k); G.Tag(X.Claw, k);
		}
	}
	void Open(FB& X, float A) { for (int32 f = 0; f < 3; f++) X.Finger[f]->SetRelativeRotation(FQuat(FVector::UpVector, f * 2 * PI / 3) * FQuat(FVector::RightVector, -A)); }
	virtual void Update(float Dt) override
	{
		T += Dt; const float K = FMath::Max(1.f, G.Need(2.9f) / 3.3f); const FVector Top(0, 1.95, 0), Bot(0, 0, .36); G.Aim(FVector(0, .55 + 1.2 * K, 3.3 * K), FVector(0, .75, 0), &Top, &Bot);
		for (FB& X : B)
		{
			if (X.A < 0) continue; X.A = FMath::Min(1.f, X.A + Dt / .55f); const float A = X.A;                    // drops, grips, lifts, throws the cap in the bin
			const double Dn = Top7 + (X.Prob == Tamper ? .055 : .08), Y = A < .35f ? FMath::Lerp(Up, Dn, A / .35) : A < .45f ? Dn : A < .75f ? FMath::Lerp(Dn, Up, (A - .45) / .3) : Up;
			G.To(X.Claw, FVector(X.X, Y, 0)); Open(X, A < .35f ? .45f : A < .45f ? .45f - .45f * (A - .35f) / .1f : A < .75f ? 0 : .45f);
			if (A >= .4f && A < .75f) { G.Turn(X.Cap, FQuat::Identity); G.To(X.Cap, FVector(0, Y - .08, 0)); }
			if (A >= .75f) { const double U = (A - .75) / .25; G.To(X.Cap, FVector((-2.5 - X.X) * U, Up - .08 - (Up - .35) * U * U, .2 * U)); }
			if (A >= 1) { G.Hide(X.Cap); X.A = -1; }
		}
		if (bPlaying && ExitT < 0 && !Left() && !Busy()) bWantFinish = true;                                    // restarts by itself
		if (ExitT >= 0 && !Busy()) { ExitT += Dt; const float U = FMath::Min(1.f, ExitT / .8f); for (FB& X : B) { const double At = X.X + U * U * 5; G.To(X.Root, FVector(At, 0, 0)); if (At > 4.2) G.Show(X.Root, false); } }
	}
	void Pull(int32 K)
	{
		if (K < 0 || K > 2 || ExitT >= 0 || B[K].A >= 0) return; FB& X = B[K];
		if (X.Prob == Clean || X.bDone) { Msg = FString::Printf(TEXT("Bottle %d is already clean."), K + 1); return; }
		X.bDone = true; X.A = 0; Msg.Empty();
	}
	virtual void Click(int32 Id) override { Pull(Id); }
	virtual void Act(int32 N) override { Pull(N); }
	virtual bool CanFinish() override { return !Left(); }
	virtual FString NotYet() override { return TEXT("Pull what's left first."); }
	virtual FPanelInfo Panel() override
	{
		FPanelInfo P; const int32 L = Left(); P.Title = TEXT("Decapper: Missed Caps"); P.Msg = Msg;
		P.Text = FString::Printf(TEXT("The claw missed. Look at the top of each bottle: a cap still on, a cap half pulled (crooked)%s. Click it to send the claw down and pull it."), S.Shift >= 3 ? TEXT(", or a torn tamper ring left around the neck") : TEXT(""));
		for (int32 k = 0; k < 3; k++) P.Row.Add({ FString::Printf(TEXT("Bottle %d: %s"), k + 1, B[k].bDone ? TEXT("Pulled") : TEXT("Claw")), k });
		P.State = L ? FString::Printf(TEXT("%d Still To Pull."), L) : FString(TEXT("All 3 Clean.")); P.Note = TEXT("Click a bottle or press 1-3. The decapper restarts by itself once all 3 are clean."); return P;
	}
	virtual FResultInfo Finish() override { FResultInfo R; ExitT = 0; Fix.CapsPulled = Count; R.Title = TEXT("Caps Pulled. Decapper Restarted."); R.Add(true, FString::Printf(TEXT("Pulled %d leftover cap%s into the scrap bin."), Count, S1(Count))); return R; }
	virtual void SolveStep() override { for (int32 k = 0; k < 3; k++) if (B[k].Prob != Clean && !B[k].bDone) { Pull(k); return; } }
	virtual void Right(TArray<int32>& Out) const override { for (int32 k = 0; k < 3; k++) if (B[k].Prob != Clean && !B[k].bDone) Out.Add(k); }
};

// ------------------------------------------------------------------------------------------------ 10.5 reject lane
struct FRejectGame : FGame
{
	using FGame::FGame;
	static constexpr double S8 = 1.1, Pitch = .46, Seat = .6 * S8;
	struct FB { FNode *Root = nullptr, *Cap = nullptr; bool bTilt = false, bOk = false; float A = -1; FVector P0; double R0 = 0; };
	TArray<FB> B; int32 N = 0; double Span = 3; FNode* Bar = nullptr; float PushT = -1; bool bWasDown = false;
	double X0(int32 K) const { return (K - (N - 1) / 2.0) * Pitch; }
	int32 Left() const { int32 C = 0; for (const FB& X : B) C += !X.bOk; return C; }
	bool Busy() const { for (const FB& X : B) if (X.A >= 0) return true; return false; }

	virtual void Start() override
	{
		N = FMath::Min(Held.Num(), 9); Span = FMath::Max(3.0, N * Pitch + .8); bWasDown = S.Mach(St).State != ESLMachState::Ok;
		G.Room(TEXT("1b2026")); FMat *Steel = G.Solid(TEXT("9aa6b2"), .35f, .55f), *Dark = G.Solid(TEXT("2a2f35"), .8f), *Body = G.Solid(TEXT("e0604a"), .5f);
		G.Box(Span, .05, .6, Dark, 0, -.025, 0); G.Box(Span, .14, .04, Steel, 0, .07, .33); G.Box(.06, .3, .6, Steel, Span / 2, .15, 0);   // lane, front rail, end stop
		G.Box(Span + 1, .05, .6, Dark, -.3, -.025, -1.1); G.Box(Span, .05, .5, Steel, 0, -.027, -.55); G.Box(.5, .7, .4, Body, -Span / 2 - .35, .35, -.55);          // main line, plate between, kicker
		Bar = G.Box(Span - .1, .26, .06, G.Solid(TEXT("ffc21a"), .5f), 0, .3, .39);
		const double Tx = -Span / 2 + .1; G.Box(.5, .12, .35, G.Solid(TEXT("c9a16a"), .8f), Tx, .06, .62); for (int32 k = 0; k < 6; k++) G.CapPiece(FVector(Tx - .15 + (k % 3) * .15, .18, .55 + k / 3 * .14), .8);
		for (int32 k = 0; k < N; k++)
		{
			FB X; X.Root = G.Jug(FVector(X0(k), 0, 0), S8, G.Glass(JugBlue, .25f), true, false).Root; X.bTilt = S.CapHopper > 0 && FMath::FRand() < .35f;     // with an empty hopper there is never a cap
			X.P0 = FVector(0, Seat + .5, 0);
			if (X.bTilt) { const int32 s = FMath::RandBool() ? 1 : -1; X.R0 = s * (S.Shift >= 3 ? Rr(.18f, .3f) : Rr(.35f, .55f)); X.P0 = FVector(-s * .03, Seat + .04, 0); }
			X.Cap = G.CapPiece(X.P0, S8, X.Root); G.Turn(X.Cap, R3(0, 0, 1, X.R0)); G.Tag(X.Root, k); if (!X.bTilt) { X.Cap->SetVisibility(false); FStage::NoHit(Cast<UPrimitiveComponent>(X.Cap)); }
			B.Add(X);
		}
	}
	virtual void Update(float Dt) override
	{
		T += Dt; const float K = FMath::Max(1.f, G.Need(Span / 2 + .4) / 3); const FVector Top(0, 1.02, 0), Bot(0, 0, .8); G.Aim(FVector(0, .3 + 1.2 * K, 3 * K), FVector(0, .3, 0), &Top, &Bot);
		for (FB& X : B) { if (X.A < 0) continue; X.A = FMath::Min(1.f, X.A + Dt / .25f); const float U = Quick(X.A); G.To(X.Cap, FMath::Lerp(X.P0, FVector(0, Seat, 0), U)); G.Turn(X.Cap, R3(0, 0, 1, X.R0 * (1 - U))); if (X.A >= 1) X.A = -1; }
		if (bPlaying && PushT < 0 && !Left() && !Busy()) bWantFinish = true;
		if (PushT >= 0 && !Busy())                                                                              // the bar shoves them across, they ride off, it pulls back
		{
			PushT += Dt; const double U = Ease(PushT / .45f), V = Ease((PushT - .45f) / .8f);
			for (int32 k = 0; k < N; k++) { const double X = X0(k) + V * V * (Span + 1.5); G.To(B[k].Root, FVector(X, 0, -1.1 * U)); if (X > Span / 2 + .8) G.Show(B[k].Root, false); }
			G.To(Bar, FVector(0, .3, .39 - 1.23 * U + 1.23 * Ease((PushT - .6f) / .5f)));
		}
	}
	void CapIt(int32 K) { if (!B.IsValidIndex(K) || PushT >= 0) return; FB& X = B[K]; if (X.bOk) { Msg = FString::Printf(TEXT("Bottle %d is capped already."), K + 1); return; } X.bOk = true; X.A = 0; X.Cap->SetVisibility(true); Msg.Empty(); }
	virtual void Click(int32 Id) override { CapIt(Id); }
	virtual void Act(int32 K) override { CapIt(K); }
	virtual bool CanFinish() override { return !Left(); }
	virtual FString NotYet() override { return TEXT("Cap them all first."); }
	virtual FPanelInfo Panel() override
	{
		FPanelInfo P; const int32 L = Left(); P.Title = bWasDown ? TEXT("Reject Lane: Backed Up, Filler Stopped") : TEXT("Reject Lane"); P.Msg = Msg;
		P.Text = TEXT("These bottles came off the capper without a seated cap. Click a bottle with no cap to put one on, or one with a crooked cap to press it down straight. Once they're all capped they go back onto the line by themselves.");
		P.State = L ? FString::Printf(TEXT("%d Of %d Still Need A Cap."), L, N) : FString::Printf(TEXT("All %d Capped."), N); P.Note = FString::Printf(TEXT("Click the bottles or press 1-%d."), N); return P;
	}
	virtual FResultInfo Finish() override
	{
		FResultInfo R; PushT = 0; for (int32 k = 0; k < N; k++) Fix.CappedIds.Add(Held[k].Id);
		R.Title = bWasDown ? TEXT("Reject Lane Cleared. Filler Running Again.") : TEXT("Reject Lane Cleared."); R.Add(true, FString::Printf(TEXT("Capped %d bottle%s and pushed %s back onto the line."), N, S1(N), N == 1 ? TEXT("it") : TEXT("them")));
		const int32 More = S.Mach(St).Held.Num() - N; if (More > 0) R.Add(false, FString::Printf(TEXT("%d more landed in the lane while you worked."), More));
		if (S.CapHopper <= 0) R.Add(false, TEXT("The cap hopper is still empty: load caps or the lane fills right back up.")); return R;
	}
	virtual void SolveStep() override { for (int32 k = 0; k < B.Num(); k++) if (!B[k].bOk) { CapIt(k); return; } }
	virtual void Right(TArray<int32>& Out) const override { for (int32 k = 0; k < B.Num(); k++) if (!B[k].bOk) Out.Add(k); }
};

// ------------------------------------------------------------------------------------------------ 10.6 robot heads
struct FRobotGame : FGame
{
	enum EProb { Fine, Crooked, Gap };
	static constexpr double S9 = 1.1, Px = .46, Pz = .62, H9 = .6 * S9, Hy = 1.75;
	struct FB { FNode* Bot = nullptr; EProb Prob = Fine; bool bFixed = false; float A = -1; FVector P, P0, Home; FQuat Q0 = FQuat::Identity; };
	FB B[8]; FNode* Head = nullptr; FMat* BeltM = nullptr; float BeltO = 1, Swing = -1; const bool bLoad;
	FRobotGame(FStage& InG, FSLState& InS, ESLStation InSt, const TArray<FSLBottle>& H) : FGame(InG, InS, InSt, H), bLoad(InSt == ESLStation::Load) { bOrbit = true; }
	int32 Left() const { int32 C = 0; for (const FB& X : B) C += X.Prob != Fine && !X.bFixed; return C; }
	bool Busy() const { for (const FB& X : B) if (X.A >= 0) return true; return false; }

	virtual void Start() override
	{
		G.Room(TEXT("1b2026")); FMat *Body = G.Solid(TEXT("ff8a3d"), .5f), *CupM = G.Solid(TEXT("c9ced4"), .3f, .5f);
		BeltM = G.Glass(TEXT("2a2f35"), 1, .8f); FStage::NoHit(G.Box(4.6, .08, 2.2, BeltM, 0, -.04, .1));       // clicks go through it to the bottles
		Head = G.Group(0, Hy, 0); G.Box(.3, 1.6, .3, Body, 0, .85, 0, Head); G.Box(4 * Px + .3, .14, 2 * Pz + .3, Body, 0, 0, 0, Head);
		const int32 C = Problems(4); const TArray<int32> At = Shuffled(8); static const EProb First[] = { Crooked, Gap }, Rest[] = { Crooked, Crooked, Gap };
		for (int32 k = 0; k < C; k++) B[At[k]].Prob = k ? Any(Rest) : Any(First);
		const bool bSubtle = S.Shift >= 3;
		for (int32 k = 0; k < 8; k++)                                                                          // 1-4 front row, 5-8 back row
		{
			FB& X = B[k]; const double Bx = (k % 4 - 1.5) * Px, Bz = (k < 4 ? 1 : -1) * Pz / 2; X.Home = X.P = FVector(Bx, -.15 - H9, Bz);
			UStaticMeshComponent* Cup = G.CylY(.105, .14, CupM, Bx, -.13, Bz, Head); G.Tag(Cup, k); FQuat Q = FQuat::Identity;
			if (X.Prob == Crooked)
			{
				const double A = (bSubtle ? Rr(.13f, .2f) : Rr(.3f, .45f)) * (FMath::RandBool() ? 1 : -1);        // tilts about the neck and slips down out of the cup
				if (FMath::FRand() < .6f) { Q = R3(0, 0, 1, A); X.P.X += FMath::Sin(A) * H9; } else { Q = R3(1, 0, 0, A); X.P.Z -= FMath::Sin(A) * H9; } X.P.Y -= bSubtle ? .04 : .09;
			}
			if (X.Prob == Gap) { X.P = FVector(Bx + Rr(-.2f, .2f), .163 * S9, Rr(.55f, .95f)); Q = R3(0, 1, 0, Rr(-.6f, .6f)) * R3(0, 0, 1, PI / 2); }   // lying on the belt below
			X.Bot = G.Jug(X.P, S9, G.Glass(JugBlue, bLoad ? .25f : .32f), bLoad, bLoad || FMath::FRand() < .85f, X.Prob == Gap ? nullptr : Head).Root; G.Turn(X.Bot, Q); X.Q0 = Q; G.Tag(X.Bot, k);
		}
	}
	virtual void Update(float Dt) override
	{
		T += Dt; const double K = FMath::Max(1.f, G.Need(2.6f) / 3.6f), D = FMath::Sqrt(1.6 * 1.6 + 3.6 * 3.6) * K * Zoom, El = FMath::Atan2(1.6, 3.6) + Pitch;
		const FVector C(FMath::Sin(Yaw) * FMath::Cos(El) * D, .95 + FMath::Sin(El) * D, FMath::Cos(Yaw) * FMath::Cos(El) * D); G.Aim(C, FVector(0, .95, 0));
		BeltO += ((C.Y < .1 ? .12f : 1.f) - BeltO) * FMath::Min(1.f, Dt * 10); G.Opacity(BeltM, BeltO);          // the belt fades when you look from below
		for (FB& X : B)
		{
			if (X.A < 0) continue; X.A = FMath::Min(1.f, X.A + Dt / .3f); const float U = Quick(X.A);
			if (X.Prob == Crooked) { G.To(X.Bot, FMath::Lerp(X.P, X.Home, U)); G.Turn(X.Bot, FQuat::Slerp(X.Q0, FQuat::Identity, U)); } else { G.To(X.Bot, X.P + FVector(U * 3.2, 0, 0)); if (X.A >= 1) G.Hide(X.Bot); }
			if (X.A >= 1) X.A = -1;
		}
		if (bPlaying && Swing < 0 && !Left() && !Busy()) bWantFinish = true;
		if (Swing >= 0) { Swing += Dt; const float R = FMath::Min(1.3f, FMath::Max(0.f, Swing - .35f) * 1.6f); G.To(Head, FVector(FMath::Sin(R) * 5, Hy + FMath::Min(1.f, Swing / .35f) * .45, 0)); G.Turn(Head, R3(0, 1, 0, -R * .6)); }
	}
	void FixIt(int32 K) { if (K < 0 || K > 7 || Swing >= 0) return; FB& X = B[K]; if (X.Prob == Fine || X.bFixed) return; X.bFixed = true; X.A = 0; }
	virtual void Click(int32 Id) override { FixIt(Id); }
	virtual void Act(int32 N) override { FixIt(N); }
	virtual bool CanFinish() override { return !Left(); }
	virtual FResultInfo Finish() override                                                                   // no panel while playing: it would cover the dropped bottles
	{
		FResultInfo R; Swing = 0; int32 C = 0, D = 0; for (const FB& X : B) { C += X.Prob == Crooked; D += X.Prob == Gap; }
		R.Title = bLoad ? TEXT("Load Robot Restarted.") : TEXT("Unload Robot Restarted."); if (C) R.Add(true, FString::Printf(TEXT("Reseated %d crooked bottle%s."), C, S1(C))); if (D) R.Add(true, FString::Printf(TEXT("Cleared %d dropped bottle%s."), D, S1(D)));
		R.Add(true, TEXT("The arm swings back into its cycle.")); return R;
	}
	virtual void SolveStep() override { for (int32 k = 0; k < 8; k++) if (B[k].Prob != Fine && !B[k].bFixed) { FixIt(k); return; } }
	virtual void Right(TArray<int32>& Out) const override { for (int32 k = 0; k < 8; k++) if (B[k].Prob != Fine && !B[k].bFixed) Out.Add(k); }
};

// ------------------------------------------------------------------------------------------------ 10.7 washer dose
struct FDoseGame : FGame
{
	using FGame::FGame;
	static constexpr float Flow = 1.4f, Drain = .35f, Low = 35;
	struct FTube { UStaticMeshComponent* In = nullptr; FVector A, D; double L = 0, R = 0; void Fill(double F) { F = FMath::Clamp(F, 0.0, 1.0); In->SetVisibility(F > .002); In->SetRelativeScale3D(FVector(1.44 * R, 1.44 * R, FMath::Max(.001, F * L / 100))); In->SetRelativeLocation(A + D * F * L / 2); } };
	struct FSide { FTube T1, T2; UStaticMeshComponent* Liq = nullptr; FMat *RingM = nullptr, *IndM = nullptr; UTextRenderComponent* Lab = nullptr; FString Shown; bool bDone = false; float F = -1, From = 0, Lv = 0; };
	FSide D[2]; FTube Feed; FMat* FeedM = nullptr; UStaticMeshComponent* Knob = nullptr; float KnobT = 0;
	static const TCHAR* Name(int32 k) { return k ? TEXT("Chemical Rinse") : TEXT("Chemical Wash"); }
	static const TCHAR* Colour(int32 k) { return k ? TEXT("35c2a8") : TEXT("3f7fe0"); }

	FTube Tube(const FVector& A, const FVector& B, double R, FMat* GlassM, FMat* LiqM)
	{
		FTube X; X.A = P3(A); X.R = R; const FVector V = P3(B) - X.A; X.L = V.Size(); X.D = V.GetSafeNormal(); const FQuat Q = FQuat::FindBetweenNormals(FVector::UpVector, X.D);
		UStaticMeshComponent* C = G.CylY(R, X.L / 100, GlassM, (A.X + B.X) / 2, (A.Y + B.Y) / 2, 0); C->SetRelativeRotation(Q); C->SetCastShadow(false);
		X.In = G.CylY(R * .72, .01, LiqM, A.X, A.Y, 0); X.In->SetRelativeRotation(Q); X.Fill(0);
		FMat* Rim = G.Solid(TEXT("b9c2ca"), .3f, .7f); for (const FVector& E : { A, B }) G.Ring(R + .012, .028, .028, Rim, E)->SetRelativeRotation(Q);
		return X;
	}
	virtual void Start() override
	{
		D[0].Lv = S.ChemTank; D[1].Lv = S.RinseTank; const FVector Split(0, 1.85, 0);
		G.Room(TEXT("1b2026"), -.06f); FMat *Steel = G.Solid(TEXT("9aa6b2"), .35f, .55f), *Dark = G.Solid(TEXT("2a2f35"), .8f), *Gl = G.Glass(TEXT("dfefff"), .28f, .05f);
		G.Box(4.4, .06, 1.6, Dark, 0, -.03, 0); for (double X : { -1.9, 1.9 }) G.Box(.12, 3.3, .12, Dark, X, 1.65, -.7); G.Box(3.9, .1, .12, Dark, 0, 3.25, -.7);
		FeedM = G.Solid(TEXT("d9e36a"), .2f); Feed = Tube(FVector(0, 2.9, 0), Split, .07, Gl, FeedM); G.CylY(.09, .4, Steel, 0, 3.1, 0); G.Ball(.12, Steel, 0, 1.85, 0);
		for (int32 k = 0; k < 2; k++)
		{
			FSide& Q = D[k]; const double X = k ? 1.15 : -1.15; const FVector Elbow(X, 1.15, 0); FMat* Liq = G.Solid(Colour(k), .15f); FStage::Glow(Liq, Hex(Colour(k)) * .1f);
			Q.T1 = Tube(Split, Elbow, .07, Gl, Liq); Q.T2 = Tube(Elbow, FVector(X, .67, 0), .07, Gl, Liq);
			G.CylY(.48, .7, G.Glass(TEXT("9fabb6"), .4f, .25f), X, .355, 0)->SetCastShadow(false); Q.Liq = G.CylY(.44, .1, Liq, X, .05, 0);
			Q.RingM = G.Lamp(TEXT("27d14a")); G.Ring(.51, .07, .07, Q.RingM, FVector(X, .7, 0)); Q.IndM = G.Lamp(TEXT("27d14a"));
			G.Ball(.08, Q.IndM, X / 2, 1.7, .12); G.Ring(.12, .05, .05, Q.IndM, FVector(X / 2, 1.5, 0))->SetRelativeRotation(FQuat::FindBetweenNormals(FVector::UpVector, (P3(Elbow) - P3(Split)).GetSafeNormal()));
			Q.Lab = G.Text(TEXT(" "), .15f, FLinearColor::White, FVector(X, 2.4, .1)); G.Tag(G.HitBox(1.85, 1.95, 1.3, k ? .925 : -.925, .975, 0), k);       // a click anywhere on that side counts
		}
		G.Tag(G.CylZ(.045, .62, Steel, 0, 1.85, .31), 2); G.Tag(G.CylZ(.2, .06, G.Solid(TEXT("3a3f46"), .4f, .5f), 0, 1.85, .66), 2);
		FMat* Gr = G.Solid(TEXT("2fbf5a"), .35f); FStage::Glow(Gr, Hex(TEXT("1f9a43")) * .5f); Knob = G.Put(G.Sphere, Gr, FVector(0, 1.85, .69), FVector(.34, .2, .34)); G.Tag(Knob, 2);
		G.Text(TEXT("Dose Both"), .12f, SLUi::Green, FVector(0, 1.2, .76));
	}
	void Dose(int32 k) { if (D[k].F < 0) { D[k].F = 0; D[k].From = D[k].Lv; Msg.Empty(); } }
	bool Pouring() const { return D[0].F >= 0 || D[1].F >= 0; }
	virtual void Update(float Dt) override
	{
		T += Dt; const double Z = FMath::Max(5.2f, G.Need(2.1f)); const FVector Top(0, 2.72, 0), Bot(0, 0, .5); G.Aim(FVector(0, 1.5 + .05 * Z, Z), FVector(0, 1.35, 0), &Top, &Bot);
		float Fd = 0; int32 Newer = -1; const bool bBoth = D[0].F >= 0 && D[1].F >= 0;
		for (int32 k = 0; k < 2; k++)
		{
			FSide& Q = D[k]; if (Q.F < 0) continue; Q.F += Dt; if (Newer < 0 || Q.F < D[Newer].F) Newer = k;
			if (Q.F < Flow) { const float U = Q.F / Flow; auto Seg = [U](float A, float B) { return FMath::Clamp((U - A) / (B - A), 0.f, 1.f); }; Fd = FMath::Max(Fd, Seg(0, .25f)); Q.T1.Fill(Seg(.25f, .5f)); Q.T2.Fill(Seg(.5f, .65f)); Q.Lv = Q.From + (100 - Q.From) * Seg(.65f, 1); }
			else
			{
				Q.Lv = 100; Q.bDone = true; const float U = FMath::Max(0.f, 1 - (Q.F - Flow) / Drain); Fd = FMath::Max(Fd, U); Q.T1.Fill(U); Q.T2.Fill(U);
				if (Q.F >= Flow + Drain) { Q.F = -1; if (!Pouring()) Msg = D[0].bDone && D[1].bDone ? FString(TEXT("Both Tubs Dosed To 100%.")) : FString::Printf(TEXT("%s Tub Dosed To 100%%."), Name(k)); }
			}
		}
		Feed.Fill(Fd); if (Newer >= 0) FeedM->SetVectorParameterValue(TEXT("Colour"), Hex(bBoth ? TEXT("8fa8b8") : Colour(Newer)));
		KnobT = FMath::Max(0.f, KnobT - Dt); G.To(Knob, FVector(0, 1.85, KnobT > 0 ? .64 : .69)); const bool bOn = FMath::FloorToInt(T * 3) % 2 != 0;
		for (int32 k = 0; k < 2; k++)
		{
			FSide& Q = D[k]; const double H = FMath::Max(.01, .66 * Q.Lv / 100); Q.Liq->SetRelativeScale3D(FVector(.88, .88, H)); G.To(Q.Liq, FVector(k ? 1.15 : -1.15, .02 + H / 2, 0));
			const FLinearColor Amber = Hex(TEXT("ffb020")), Gn = Hex(TEXT("27d14a")), Off(.02f, .02f, .02f); const bool bLow = Q.Lv < Low;
			FStage::Glow(Q.RingM, bLow ? (bOn ? Off : Q.Lv < 8 ? SLUi::Red : Amber) : Gn); FStage::Glow(Q.IndM, Q.F >= 0 ? Amber : bLow ? (bOn ? Off : Amber) : Gn);
			const FString L = FString::Printf(TEXT("%s<br>%d%%%s"), Name(k), FMath::RoundToInt(Q.Lv), bLow ? TEXT(" Low") : Q.bDone ? TEXT(" Dosed") : TEXT(""));
			if (L != Q.Shown) { Q.Shown = L; Q.Lab->SetText(FText::FromString(L)); Q.Lab->SetTextRenderColor((bLow ? SLUi::Yellow : SLUi::Green).ToFColor(true)); }
		}
	}
	virtual void Click(int32 Id) override { if (Id == 2) { Dose(0); Dose(1); KnobT = .18f; } else if (Id >= 0) Dose(Id); }
	virtual void Act(int32 N) override { if (N <= 2) Click(N); }
	virtual bool CanFinish() override { return !Pouring(); }
	virtual FPanelInfo Panel() override
	{
		FPanelInfo P; P.Title = TEXT("Washer Chemical Dosing"); P.Msg = Msg;
		P.Text = TEXT("Click the left tube to dose the chemical wash, the right tube for the chemical rinse. Each one fills its tub to 100%. You can do both before you leave. A blinking tub is low.");
		auto L = [&](int32 k) { return FString::Printf(TEXT("%s: %d%%%s"), Name(k), FMath::RoundToInt(D[k].Lv), D[k].Lv < Low ? TEXT(" (Low)") : TEXT("")); }; P.State = L(0) + TEXT("   ") + L(1);
		P.Row = { { TEXT("Dose Chemical Wash (1)"), 0 }, { TEXT("Dose Chemical Rinse (2)"), 1 }, { TEXT("Dose Both (3)"), 2 } }; P.bGoOn = !Pouring();
		P.Go = Pouring() ? TEXT("Dosing...") : D[0].Lv < Low || D[1].Lv < Low ? TEXT("Done (A Tank Is Still Low)") : TEXT("Done"); P.Note = TEXT("Click a tube or press 1 / 2. The green button in the middle (or 3) doses both. Enter when you're done."); return P;
	}
	void ToFix() { Fix.bDoseChem = D[0].bDone || D[0].F >= 0; Fix.bDoseRinse = D[1].bDone || D[1].F >= 0; }        // mid-pour counts as poured
	virtual bool KeepsOnLeave() override { ToFix(); return Fix.bDoseChem || Fix.bDoseRinse; }
	virtual FResultInfo Finish() override
	{
		FResultInfo R; ToFix(); int32 C = 0; for (int32 k = 0; k < 2; k++) { if (D[k].bDone) { C++; R.Add(true, FString::Printf(TEXT("%s tank dosed to 100%%."), Name(k))); } }
		for (int32 k = 0; k < 2; k++) if (D[k].Lv < Low) { R.bGood = false; R.Add(false, FString::Printf(TEXT("%s still low."), Name(k))); }
		if (!R.Lines.Num()) R.Add(true, TEXT("Nothing dosed. Both tanks were fine.")); R.Title = C ? TEXT("Washer Dosed") : TEXT("Washer Dosing"); return R;
	}
	virtual void SolveStep() override { if (Pouring()) return; if (!D[0].bDone || !D[1].bDone) { Click(2); return; } bWantFinish = true; }
	virtual void Right(TArray<int32>& Out) const override { for (int32 k = 0; k < 2; k++) if (!D[k].bDone && D[k].F < 0) Out.Add(k); }
};

// ------------------------------------------------------------------------------------------------ 11.1 conveyor motor
struct FMotorGame : FGame
{
	enum EKind { Belt, Coupling, Debris, Reset, KindNum };
	enum EPh { Bolts, Cover, Lift, Repair, CloseUp, Place, Screw, Run };
	enum EId { IdCover = 4, IdMotor = 10, IdBroken, IdBeltSpare, IdChainSpare, IdCoupling, IdDebris, IdReset };
	enum EBolt { In, Out1, Fly, Tray, In1, In2 };
	struct FBolt { FNode* O = nullptr; EBolt St = In; float A = 0; FVector Home, P0; };
	struct FProb { EKind K = Belt; int32 St = 0; bool bDone = false; };
	static constexpr double X0 = -.98, X1 = .72, Y0 = -.48, Y1 = .8, Zc = .24, Ax = -.05, Ay = -.15, Bx = .45, By = .52, Rz = .06, RA = .08, RB = .13;
	int32 Motor; EPh Ph = Bolts; float Pt = 0, MsgT = 0, Shake = 0, RunT = 0, FallT = -1, FlyT = -1, CoupT = 0, DebT = 0, ResetZ = 0, SpinA = 0; int32 Wrong = 0; bool bChain = false, bCapDebris = false; FVector DebP; float DebA = 0;
	FBolt Bo[4]; TArray<FProb> Pr; FNode *Rig = nullptr, *CoverN = nullptr, *Coup = nullptr, *PulA = nullptr, *PulB = nullptr, *Fan = nullptr, *Broken = nullptr, *NewLoop = nullptr, *Deb = nullptr; FNode* Spare[2] = {}; UStaticMeshComponent* Rst = nullptr; FMat* LampM = nullptr;

	FMotorGame(FStage& InG, FSLState& InS, int32 InMotor) : FGame(InG, InS, ESLStation::Num, TArray<FSLBottle>()), Motor(InMotor) { Fix.Motor = InMotor; }
	static FVector TrayAt(int32 K) { return FVector(1.12 + K * .13, -.47, .12); }
	static FQuat Rx(double A) { return R3(1, 0, 0, A); } static FQuat RzQ(double A) { return R3(0, 0, 1, A); }
	void Say(const FString& M) { Msg = M; MsgT = 2; }
	void Nope(const FString& M = TEXT("That's Not It")) { Say(M); Shake = .3f; Wrong++; }
	FProb* Prob(EKind K, bool bOpenOnly = true) { for (FProb& P : Pr) if (P.K == K && !(bOpenOnly && P.bDone)) return &P; return nullptr; }

	// round the outside of the two pulleys, as points in the plane of the drive
	static TArray<FVector2D> LoopPts(int32 N)
	{
		const FVector2D A(Ax, Ay), B(Bx, By); const double L = (B - A).Size(); const FVector2D U = (B - A) / L, V(-U.Y, U.X); const double Al = FMath::Acos((RA - RB) / L); TArray<FVector2D> P;
		auto At = [&](const FVector2D& C, double R, double Th) { return C + (U * FMath::Cos(Th) + V * FMath::Sin(Th)) * R; };
		for (int32 k = 0; k <= N; k++) P.Add(At(A, RA, Al + (2 * PI - 2 * Al) * k / N)); for (int32 k = 0; k <= N; k++) P.Add(At(B, RB, -Al + 2 * Al * k / N)); return P;
	}
	FNode* Loop(const TArray<FVector2D>& P, bool bClosed, FMat* M, const FVector& J)
	{
		TArray<double> Len; Len.Add(0); const int32 N = P.Num(), Segs = bClosed ? N : N - 1; for (int32 k = 0; k < Segs; k++) Len.Add(Len.Last() + (P[(k + 1) % N] - P[k]).Size());
		const double All = Len.Last(), Step = bChain ? .024 : .014; const int32 C = FMath::Max(8, FMath::RoundToInt32(All / Step)); TArray<FTransform> At; int32 k = 0;
		for (int32 i = 0; i < C; i++)
		{
			const double D = All * (i + .5) / C; while (k < Segs - 1 && Len[k + 1] < D) k++;
			const FVector2D A = P[k], B = P[(k + 1) % N]; const double F = (D - Len[k]) / FMath::Max(1e-6, Len[k + 1] - Len[k]); const FVector2D Q = FMath::Lerp(A, B, F), T2 = B - A;
			At.Add(FTransform(RzQ(FMath::Atan2(T2.Y, T2.X)), SLPos(Q.X, Q.Y, 0), bChain ? FVector(All / C * .72, .03, .016) : FVector(All / C * 1.15, .032, .014)));
		}
		return G.Many(At, M, J, Rig);
	}
	virtual void Start() override
	{
		bOrbit = false; const int32 Sh = FMath::Min(8, S.Shift - 1);
		G.Room(TEXT("1c2125"), -1.04f); Rig = G.Group(0, 0, 0);
		FMat *Grey = G.Solid(TEXT("8b9399"), .55f, .3f), *GreyD = G.Solid(TEXT("596168"), .55f, .3f), *Dark = G.Solid(TEXT("24282c"), .7f), *Steel = G.Solid(TEXT("b9c0c6"), .3f, .7f), *Galv = G.Solid(TEXT("9aa3aa"), .4f, .55f), *Yel = G.Solid(TEXT("f2c21b"), .5f, .1f), *BeltM = G.Solid(TEXT("1d1f22"), .85f), *ChainM = G.Solid(TEXT("6d747a"), .35f, .8f), *Orange = G.Solid(TEXT("d0581c"), .8f);
		// the conveyor's side rail with roller ends, legs and the motor's plate
		G.Box(3.6, .2, .08, Galv, .3, .78, -.18, Rig); for (int32 k = -5; k <= 6; k++) G.CylZ(.045, .1, Steel, .3 + k * .3, .86, -.12, Rig); for (double X : { -1.2, 1.75 }) G.Box(.08, 1.8, .06, Galv, X, -.12, -.2, Rig); G.Box(1.95, 1.4, .04, GreyD, -.15, .15, -.3, Rig);
		// gearbox, motor with fins and fan, output pulley, the roller shaft's sprocket
		auto Mine = [&](FNode* N) { G.Tag(N, IdMotor); return N; };
		Mine(G.Box(.34, .36, .32, Grey, Ax, Ay, -.1, Rig)); FNode* Bd = G.Group(0, 0, 0, Rig); G.CylX(.15, .5, Grey, -.64, Ay, -.1, Bd); for (int32 k = 0; k < 7; k++) G.CylX(.158, .015, GreyD, -.45 - k * .065, Ay, -.1, Bd); G.CylX(.035, .2, Steel, -.3, Ay, -.1, Bd); Mine(Bd);
		Fan = G.Group(-.92, Ay, -.1, Rig); G.CylX(.14, .06, Dark, 0, 0, 0, Fan); for (int32 k = 0; k < 3; k++) G.Turn(G.Box(.02, .24, .04, GreyD, -.035, 0, 0, Fan), Rx(k * PI / 3)); Mine(Fan); Mine(G.Box(.7, .06, .36, GreyD, -.45, Ay - .19, -.1, Rig));
		PulA = G.Group(Ax, Ay, Rz, Rig); G.CylZ(RA, .05, Steel, 0, 0, 0, PulA); G.CylZ(RA * .4, .07, Dark, 0, 0, .01, PulA); G.Box(.02, RA * 1.4, .054, Dark, 0, 0, 0, PulA); Mine(PulA); G.CylZ(.03, .2, Steel, Ax, Ay, -.04, Rig);
		PulB = G.Group(Bx, By, Rz, Rig); G.CylZ(RB, .04, ChainM, 0, 0, 0, PulB); G.CylZ(RB * .35, .06, Dark, 0, 0, .01, PulB); G.Box(.03, RB * 1.6, .046, Dark, 0, 0, 0, PulB); Mine(PulB); G.CylZ(.035, .4, Steel, Bx, By, -.12, Rig);
		Coup = G.Group(-.3, Ay, -.1, Rig); G.CylX(.1, .05, Steel, -.03, 0, 0, Coup); G.CylX(.1, .05, Steel, .03, 0, 0, Coup); G.CylX(.085, .02, Orange, 0, 0, 0, Coup); for (int32 s : { -1, 1 }) G.Box(.02, .025, .02, Dark, -.03, s * .1, 0, Coup); G.Tag(Coup, IdCoupling);
		Mine(G.Box(.22, .13, .2, GreyD, -.64, Ay + .21, -.1, Rig)); Rst = G.CylZ(.035, .05, G.Solid(TEXT("d8261c"), .4f), -.68, Ay + .21, 0, Rig); G.Tag(Rst, IdReset); G.Tag(G.CylZ(.045, .012, Yel, -.68, Ay + .21, -.001, Rig), IdReset);
		LampM = G.Lamp(TEXT("ff2a1a")); Mine(G.CylZ(.022, .02, LampM, -.58, Ay + .21, 0, Rig));
		// the yellow guard cover, held by four bolts
		CoverN = G.Group(0, 0, 0, Rig); const double W = X1 - X0, H = Y1 - Y0, Cx = (X0 + X1) / 2, Cy = (Y0 + Y1) / 2;
		G.Box(W, H, .02, Yel, Cx, Cy, Zc - .01, CoverN); G.Box(W, .02, .4, Yel, Cx, Y1 - .01, Zc - .22, CoverN); G.Box(W, .02, .4, Yel, Cx, Y0 + .01, Zc - .22, CoverN); G.Box(.02, H - .04, .4, Yel, X0 + .01, Cy, Zc - .22, CoverN); G.Box(.02, H - .04, .4, Yel, X1 - .01, Cy, Zc - .22, CoverN);
		for (int32 k = 0; k < 6; k++) G.Box(.5, .025, .006, Dark, Cx - .3, Y1 - .2 - k * .07, Zc + .001, CoverN); G.Box(.32, .1, .006, Dark, Cx + .42, Y1 - .18, Zc + .001, CoverN); G.Tag(CoverN, IdCover);
		// the bench: a bolt tray, a spare belt and a spare chain
		G.Box(.85, .06, .55, G.Solid(TEXT("3d4a55"), .5f, .5f), 1.38, -.56, .1, Rig); for (double X : { -.38, .38 }) for (double Z : { -.22, .22 }) G.Box(.04, .44, .04, Steel, 1.38 + X, -.81, .1 + Z, Rig); G.Box(.56, .03, .16, Dark, 1.31, -.515, .12, Rig);
		for (int32 c = 0; c < 2; c++)
		{
			FNode* N = Spare[c] = G.Group(c ? 1.56 : 1.2, -.48, -.05, Rig); G.Turn(N, Rx(-PI / 2 + .25)); TArray<FTransform> At; const int32 Cn = c ? 34 : 56;
			for (int32 k = 0; k < Cn; k++) { const double A = 2 * PI * k / Cn; At.Add(FTransform(RzQ(FMath::Atan2(.09 * FMath::Cos(A), -.14 * FMath::Sin(A))), SLPos(FMath::Cos(A) * .14, FMath::Sin(A) * .09, 0), c ? FVector(.016, .028, .012) : FVector(.016, .03, .014))); }
			G.Many(At, c ? ChainM : BeltM, FVector::ZeroVector, N); G.HitBox(.36, .26, .08, 0, 0, 0, N); G.Tag(N, c ? IdChainSpare : IdBeltSpare);
		}
		for (int32 k = 0; k < 4; k++)
		{
			FBolt& Q = Bo[k]; Q.Home = FVector(k % 2 ? X1 - .07 : X0 + .07, k < 2 ? Y0 + .07 : Y1 - .07, Zc); Q.O = G.Group(Q.Home.X, Q.Home.Y, Q.Home.Z, Rig);
			G.CylZ(.034, .03, Steel, 0, 0, .02, Q.O); G.CylZ(.042, .006, Steel, 0, 0, .004, Q.O); G.Box(.055, .01, .006, Dark, 0, 0, .034, Q.O); G.HitBox(.13, .13, .06, 0, 0, .025, Q.O); G.Tag(Q.O, k);
		}
		// what is wrong: random, never the same as last time; two at once on later shifts
		static int32 LastSig = -1; const int32 N = 1 + (Sh >= 2 && FMath::FRand() < FMath::Min(.85f, .3f * (Sh - 1)) ? 1 : 0); int32 Sig = 0; TArray<int32> Ks;
		for (int32 Try = 0; Try < 20; Try++) { Ks = Shuffled(KindNum); Ks.SetNum(N); Sig = 0; for (int32 K : Ks) Sig |= 1 << K; if (Sig != LastSig) break; } LastSig = Sig;
		for (int32 K : Ks) { FProb P; P.K = EKind(K); Pr.Add(P); } bChain = FMath::RandBool();
		const TArray<FVector2D> Pts = LoopPts(14); FMat* Dm = bChain ? ChainM : BeltM; const FVector Mid(0, 0, Rz + .035); NewLoop = Loop(Pts, true, Dm, Mid);
		if (Prob(Belt))                                                                                         // snapped: it hangs off the sprocket, both ends dangling
		{
			G.Show(NewLoop, false); TArray<FVector2D> H2 = { Pts[15] + FVector2D(.06, -.3), Pts[15] + FVector2D(.04, -.12) }; for (int32 k = 15; k < Pts.Num(); k++) H2.Add(Pts[k]); H2.Add(Pts.Last() + FVector2D(.05, -.18)); H2.Add(Pts.Last() + FVector2D(.02, -.38));
			Broken = Loop(H2, false, Dm, Mid); G.HitBox(.34, .62, .08, Bx + .02, By - .13, .02, Broken); G.Tag(Broken, IdBroken);
		}
		if (Prob(Coupling)) SetCoup(0, 0);
		if (Prob(Debris))
		{
			bCapDebris = FMath::RandBool(); DebP = FVector(Bx - .13, By - .12, .12); Deb = G.Group(DebP.X, DebP.Y, DebP.Z, Rig);
			if (bCapDebris) { G.Turn(G.CapPiece(FVector::ZeroVector, 1, Deb), Rx(1.2)); } else { FMat* Wr = G.Glass(TEXT("dfe9ef"), .75f, .3f); for (int32 k = 0; k < 5; k++) G.Turn(G.Put(G.Sphere, Wr, FVector(Rr(-.05f, .05f), Rr(-.03f, .03f), Rr(-.02f, .02f)), FVector(Rr(.1f, .2f), Rr(.06f, .1f), Rr(.04f, .1f)), Deb), RzQ(Rr(0, 3))); }
			G.Tag(Deb, IdDebris);
		}
		if (Prob(Reset)) { ResetZ = .035f; G.To(Rst, FVector(-.68, Ay + .21, ResetZ)); }
	}
	void SetCoup(float A, float Turn) { G.To(Coup, FVector(-.3 - .035 * (1 - A), Ay, -.1)); G.Turn(Coup, Rx(Turn) * RzQ(.22 * (1 - A))); }
	void Aside(float A) { G.To(CoverN, FVector(-.5 * A, -.9 * A + FMath::Sin(A * PI) * .35, .75 * A)); G.Turn(CoverN, Rx(-1.5 * A) * RzQ(.12 * A)); }   // laid down on the floor in front
	void BoltAct(int32 K)
	{
		FBolt& Q = Bo[K];
		if (Ph == Bolts) { if (Q.St == In) { Q.St = Out1; Q.A = 0; } return; }
		if (Ph == Screw) { if (Q.St == Tray) { Q.St = In1; Q.A = 0; Q.P0 = TrayAt(K); } return; }
		if (Ph == CloseUp) return Say(TEXT("Put The Cover Back On First"));
		Say(Ph == Cover || Ph == Lift ? TEXT("Lift The Cover Off") : TEXT("The Bolts Are Out: Fix What's Inside"));
	}
	bool AllBolts(EBolt A) const { for (const FBolt& Q : Bo) if (Q.St != A) return false; return true; }
	void CoverAct()
	{
		if (Ph == Bolts) return Nope(TEXT("Take Out All 4 Bolts First"));
		if (Ph == Cover) { if (!AllBolts(Tray)) return Say(TEXT("Wait For The Last Bolt")); Ph = Lift; Pt = 0; return; }
		if (Ph == Repair) return Nope(TEXT("Fix What's Wrong First"));
		if (Ph == CloseUp) { Ph = Place; Pt = 0; }
	}
	void FixClick(int32 Id)
	{
		if (Ph != Repair) { if (Ph == Bolts || Ph == Screw || Ph == CloseUp) Nope(Ph == Bolts ? TEXT("Unscrew The Bolts First") : Ph == CloseUp ? TEXT("Put The Cover Back On") : TEXT("Screw The Bolts Back In")); return; }
		if (Id == IdBroken) if (FProb* P = Prob(Belt)) if (P->St == 0) { P->St = 1; FallT = 0; return Say(TEXT("Old One Off: Grab The Right Spare From The Bench")); }
		if (Id == IdBeltSpare || Id == IdChainSpare) { FProb* P = Prob(Belt); if (P && P->St == 0) return Nope(TEXT("Take The Broken One Off First")); if (P && P->St == 1 && (Id == IdChainSpare) == bChain) { P->St = 2; FlyT = 0; return; } return Nope(); }
		if (Id == IdCoupling) if (FProb* P = Prob(Coupling)) if (!P->St) { P->St = 1; return; }
		if (Id == IdDebris) if (FProb* P = Prob(Debris)) if (!P->St) { P->St = 1; return; }
		if (Id == IdReset) if (FProb* P = Prob(Reset)) { P->bDone = true; return Say(TEXT("Overload Reset")); }
		Nope();
	}
	virtual void Update(float Dt) override
	{
		T += Dt; Pt += Dt; if (MsgT > 0 && (MsgT -= Dt) <= 0) Msg.Empty(); const FVector Top(.35, .95, 0), Bot(.35, -.62, .3); G.Aim(FVector(.35, .3, FMath::Max(3.2f, G.Need(1.8f))), FVector(.35, .02, 0), &Top, &Bot);
		if (Shake > 0) { Shake -= Dt; G.To(Rig, FVector(Shake > 0 ? FMath::Sin(Shake * 70) * .012 : 0, 0, 0)); }
		for (int32 k = 0; k < 4; k++)
		{
			FBolt& Q = Bo[k]; if (Q.St == In || Q.St == Tray) continue; const FVector Off = Q.Home + FVector(0, 0, .07); Q.A += Dt / (Q.St == Fly ? .3f : Q.St == In1 ? .25f : .38f); const float E = FMath::Min(1.f, Q.A);
			if (Q.St == Out1) { G.Turn(Q.O, RzQ(-E * PI * 5)); G.To(Q.O, Q.Home + FVector(0, 0, E * .07)); if (E >= 1) { Q.St = Fly; Q.A = 0; Q.P0 = Off; } }
			else if (Q.St == Fly) { G.To(Q.O, FMath::Lerp(Q.P0, TrayAt(k), Ease(E)) + FVector(0, FMath::Sin(E * PI) * .25, 0)); if (E >= 1) Q.St = Tray; }
			else if (Q.St == In1) { G.To(Q.O, FMath::Lerp(Q.P0, Off, Ease(E)) + FVector(0, FMath::Sin(E * PI) * .2, 0)); if (E >= 1) { Q.St = In2; Q.A = 0; } }
			else { G.Turn(Q.O, RzQ(-(1 - E) * PI * 5)); G.To(Q.O, Q.Home + FVector(0, 0, (1 - E) * .07)); if (E >= 1) Q.St = In; }
		}
		if (Ph == Bolts) { bool b = true; for (const FBolt& Q : Bo) b &= Q.St == Fly || Q.St == Tray; if (b) { Ph = Cover; Say(TEXT("Bolts Out: Lift The Cover")); } }
		if (Ph == Screw && AllBolts(In)) { Ph = Run; Pt = 0; }
		if (Ph == Lift) { const float A = FMath::Min(1.f, Pt / .4f); Aside(Ease(A)); if (A >= 1) { Ph = Repair; Say(Pr.Num() > 1 ? FString::Printf(TEXT("Find What's Wrong: %d Problems"), Pr.Num()) : FString(TEXT("Find What's Wrong"))); } }
		if (Ph == Place) { const float A = FMath::Min(1.f, Pt / .4f); Aside(1 - Ease(A)); if (A >= 1) { Ph = Screw; Say(TEXT("Screw The Bolts Back In")); } }
		if (FallT >= 0) { FallT += Dt; G.To(Broken, FVector(0, -FallT * FallT * 3, Rz + .035 + FallT * .6)); if (FallT > .6f) { G.Hide(Broken); FallT = -1; } }
		if (FlyT >= 0)
		{
			FlyT += Dt / .4f; const float E = FMath::Min(1.f, FlyT), A = Ease(E); FNode* N = Spare[bChain ? 1 : 0]; G.To(N, FMath::Lerp(FVector(bChain ? 1.56 : 1.2, -.48, -.05), FVector((Ax + Bx) / 2, (Ay + By) / 2, .2), A) + FVector(0, FMath::Sin(E * PI) * .3, 0)); G.Turn(N, Rx((-PI / 2 + .25) * (1 - A)));
			if (E >= 1) { FlyT = -1; G.Hide(N); G.Show(NewLoop, true); if (FProb* P = Prob(Belt)) P->bDone = true; Say(bChain ? TEXT("New Chain On") : TEXT("New Belt On")); }
		}
		if (FProb* P = Prob(Coupling)) if (P->St == 1) { CoupT += Dt / .5f; const float A = Ease(CoupT); SetCoup(A, A * 2 * PI); if (CoupT >= 1) { P->bDone = true; Say(TEXT("Coupling Tightened")); } }
		if (FProb* P = Prob(Debris)) if (P->St == 1) { DebT += Dt / .4f; DebP += FVector(1.2, 1.2 - FMath::Min(1.f, DebT) * 3, 1.4) * Dt; DebA += Dt * 8; G.To(Deb, DebP); G.Turn(Deb, Rx(DebA)); if (DebT >= 1) { G.Hide(Deb); P->bDone = true; Say(bCapDebris ? TEXT("Pulled Out A Cap") : TEXT("Pulled Out Shrink Wrap")); } }
		if (ResetZ > 0 && !Prob(Reset)) { ResetZ = FMath::Max(0.f, ResetZ - Dt * .3f); G.To(Rst, FVector(-.68, Ay + .21, ResetZ)); }
		if (Ph == Repair) { bool b = true; for (const FProb& P : Pr) b &= P.bDone; if (b) { Ph = CloseUp; Say(TEXT("Fixed: Put The Cover Back On")); } }
		const bool bBlink = FMath::FloorToInt(T * 3) % 2 != 0; FStage::Glow(LampM, Ph == Run ? Hex(TEXT("27d14a")) : Prob(Reset) ? Hex(bBlink ? TEXT("ff2a1a") : TEXT("4a0905")) : Hex(TEXT("7a1a10")));
		if (Ph == Run) { RunT += Dt; SpinA += Dt * 14; G.Turn(PulA, RzQ(-SpinA)); G.Turn(PulB, RzQ(-SpinA * RA / RB)); G.Turn(Fan, Rx(SpinA * 1.43)); SetCoup(1, SpinA); if (RunT > 1.1f && bPlaying) bWantFinish = true; }
	}
	virtual void Click(int32 Id) override { if (Id < 0) return; if (Id < 4) { if (Ph == Repair) Nope(); else BoltAct(Id); } else if (Id == IdCover) CoverAct(); else FixClick(Id); }
	virtual void Act(int32 N) override
	{
		if (N == 9) { for (int32 k = 0; k < 4; k++) if (Bo[k].St == (Ph == Bolts ? In : Tray)) { BoltAct(k); return; } return; }      // the panel's "a bolt" button
		if (N < 4) BoltAct(N); else if (N == 4) CoverAct();
	}
	virtual bool CanFinish() override { return Ph == Run && RunT > 1.1f; }
	virtual FPanelInfo Panel() override
	{
		FPanelInfo P; P.Title = TEXT("Conveyor Motor"); P.Msg = Msg; int32 I = 0, Tr = 0; for (const FBolt& Q : Bo) { I += Q.St == In; Tr += Q.St == Tray; }
		if (Ph == Bolts) { P.Text = FString::Printf(TEXT("Unscrew The 4 Guard Bolts (Click Them, Or 1-4). %d Left."), I); P.Row = { { TEXT("Unscrew A Bolt"), 9 }, { TEXT("Lift Cover (5)"), 4 } }; }
		else if (Ph == Cover || Ph == Lift) { P.Text = TEXT("Lift The Cover Off (Click It, Or 5)."); P.Row = { { TEXT("Lift Cover (5)"), 4 } }; }
		else if (Ph == Repair) P.Text = Pr.Num() > 1 ? FString::Printf(TEXT("Find What's Wrong And Fix It (%d Problems). Click The Part."), Pr.Num()) : FString(TEXT("Find What's Wrong And Fix It. Click The Part."));
		else if (Ph == CloseUp || Ph == Place) { P.Text = TEXT("Put The Cover Back On (Click It, Or 5)."); P.Row = { { TEXT("Cover On (5)"), 4 } }; }
		else if (Ph == Screw) { P.Text = FString::Printf(TEXT("Screw The 4 Bolts Back In (Click Them, Or 1-4). %d Left."), Tr); P.Row = { { TEXT("Screw In A Bolt"), 9 } }; }
		else P.Text = TEXT("Motor Running!");
		return P;
	}
	virtual FResultInfo Finish() override
	{
		FResultInfo R; R.Title = TEXT("Motor Running Again!");
		for (const FProb& P : Pr) R.Add(true, P.K == Belt ? (bChain ? TEXT("Replaced The Snapped Drive Chain") : TEXT("Replaced The Snapped Drive Belt")) : P.K == Coupling ? TEXT("Tightened The Loose Coupling") : P.K == Reset ? TEXT("Reset The Tripped Thermal Overload") : bCapDebris ? TEXT("Pulled A Cap Out Of The Drive") : TEXT("Pulled Shrink Wrap Out Of The Drive"));
		R.Add(true, TEXT("Cover Back On, 4 Bolts Tight")); if (Wrong) R.Add(false, FString::Printf(TEXT("%d Wrong Click%s (No Cost)"), Wrong, S1(Wrong))); return R;
	}
	virtual void Right(TArray<int32>& Out) const override
	{
		if (Ph == Bolts || Ph == Screw) { for (int32 k = 0; k < 4; k++) if (Bo[k].St == (Ph == Bolts ? In : Tray)) Out.Add(k); }
		else if ((Ph == Cover && AllBolts(Tray)) || Ph == CloseUp) Out.Add(IdCover);
		else if (Ph == Repair) for (const FProb& P : Pr) if (!P.bDone) { if (P.K == Belt) { if (P.St == 0) Out.Add(IdBroken); else if (P.St == 1) Out.Add(bChain ? IdChainSpare : IdBeltSpare); } else if (!P.St) Out.Add(P.K == Coupling ? IdCoupling : P.K == Debris ? IdDebris : IdReset); }
	}
	virtual void SolveStep() override
	{
		if (Ph == Bolts || Ph == Screw) Act(9); else if (Ph == Cover) { if (AllBolts(Tray)) CoverAct(); } else if (Ph == CloseUp) CoverAct();
		else if (Ph == Repair) { for (const FProb& P : Pr) if (!P.bDone) { if (P.K == Belt) { if (P.St == 0) FixClick(IdBroken); else if (P.St == 1) FixClick(bChain ? IdChainSpare : IdBeltSpare); } else if (!P.St) FixClick(P.K == Coupling ? IdCoupling : P.K == Debris ? IdDebris : IdReset); return; } }
	}
};
} // namespace

// ------------------------------------------------------------------------------------------------ the framework
class FSLMiniSystem;
static FSLMiniSystem* GMini = nullptr;

class SSLMiniRoot : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSLMiniRoot) {} SLATE_END_ARGS()
	void Construct(const FArguments&);
	void SetPanel(const FPanelInfo& P, const FResultInfo* R);
	float PanelFrac() const;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& Geo, const FPointerEvent& E) override { return OnMouseButtonDown(Geo, E); }
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& E) override;
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& E) override;
private:
	static FVector2D Ndc(const FGeometry& Geo, const FPointerEvent& E) { const FVector2D L(Geo.AbsoluteToLocal(E.GetScreenSpacePosition())), Z(Geo.GetLocalSize()); return FVector2D(L.X / FMath::Max(1.0, Z.X) * 2 - 1, 1 - L.Y / FMath::Max(1.0, Z.Y) * 2); }
	TSharedPtr<SBox> PanelBox, RestartBox; TSharedPtr<SVerticalBox> Stack; bool bDrag = false, bMoved = false; FVector2D Last{ 0, 0 };
};

class FSLMiniKeys : public IInputProcessor
{
public:
	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) override;
	virtual const TCHAR* GetDebugName() const override { return TEXT("SLMini"); }
};

class FSLMiniSystem : public ISLSystem
{
public:
	enum EPhase { Off, FadeIn, ShowUp, Play, Result, FadeOut, Back };
	TWeakObjectPtr<UWorld> World; EPhase Phase = Off; float T = 0; bool bView = false, bTest = false, bSolve = false; float SolveWait = 0;
	ESLStation Station = ESLStation::Num; int32 Motor = -1; FStage Stage; TUniquePtr<FGame> Game; FResultInfo Res; TArray<FSLBottle> TestHeld;
	TSharedPtr<SSLMiniRoot> Root; TSharedPtr<FSLMiniKeys> Keys; TWeakObjectPtr<AActor> Before; FString Shown; bool bFog = true, bAir = true;

	USLSim* Sim() const { UWorld* W = World.Get(); return W ? W->GetSubsystem<USLSim>() : nullptr; }
	APlayerController* PC() const { UWorld* W = World.Get(); return W ? W->GetFirstPlayerController() : nullptr; }
	UGameViewportClient* View() const { UWorld* W = World.Get(); return W ? W->GetGameViewport() : nullptr; }

	virtual void Begin(UWorld& W) override
	{
		World = &W; GMini = this;
		if (FSlateApplication::IsInitialized()) { Keys = MakeShared<FSLMiniKeys>(); FSlateApplication::Get().RegisterInputPreProcessor(Keys); }
#if SL_HAS_SHIFT
		SLShift::OnOpenCloseUp(&W).BindLambda([](ESLStation St, int32 Mo) { if (GMini) GMini->Open(St, Mo, false); });
#endif
	}
	virtual void End() override
	{
		if (Phase != Off) Shut();
		if (Keys.IsValid() && FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(Keys);
		Keys.Reset(); if (GMini == this) GMini = nullptr;
	}
	virtual void ResetShift(FSLState&) override { if (Phase != Off) Shut(); }

	bool Open(ESLStation St, int32 Mo, bool bInTest)
	{
		USLSim* Si = Sim(); if (Phase != Off || !Si || !PC() || !View()) return false;
		if (St == ESLStation::Pre || St == ESLStation::Rinse || St == ESLStation::Ozone) St = ESLStation::Chem;
		if (Mo < 0 && (St == ESLStation::Num || St == ESLStation::Sniff || St == ESLStation::Cap)) return false;
		if (St == ESLStation::Reject && !bInTest && !Si->S.Mach(St).Held.Num()) return false;                      // an empty lane: nothing to cap
		Station = Mo >= 0 ? ESLStation::Num : St; Motor = Mo; bTest = bInTest; bSolve = false; Phase = FadeIn; T = 0; Res = FResultInfo(); Shown.Empty(); Tell(true);
		SAssignNew(Root, SSLMiniRoot); View()->AddViewportWidgetContent(Root.ToSharedRef(), 60); SLUi::SetInput(World.Get(), SLUi::EInput::Menu); return true;
	}
	void Tell(bool bOpen)
	{
		if (USLSim* Si = Sim()) if (Station != ESLStation::Num) Si->S.Mach(Station).bCloseUp = bOpen;
#if SL_HAS_SHIFT
		if (!bTest) SLShift::SetCloseUp(World.Get(), Station, Motor, bOpen);
#endif
	}
	void Raise()                                                                                                // build the stage and look at it
	{
		USLSim* Si = Sim(); if (!Si || !Stage.Build(World.Get())) { Shut(); return; }
		const TArray<FSLBottle> H = bTest && Station != ESLStation::Num && !Si->S.Mach(Station).Held.Num() ? TestHeld : Station != ESLStation::Num ? Si->S.Mach(Station).Held : TArray<FSLBottle>();
		switch (Station)
		{
		case ESLStation::Visual: Game = MakeUnique<FVisualGame>(Stage, Si->S, Station, H); break;
		case ESLStation::Leak: case ESLStation::Fill: Game = MakeUnique<FSlotGame>(Stage, Si->S, Station, H); break;
		case ESLStation::Decap: Game = MakeUnique<FDecapGame>(Stage, Si->S, Station, H); break;
		case ESLStation::Reject: Game = MakeUnique<FRejectGame>(Stage, Si->S, Station, H); break;
		case ESLStation::Unload: case ESLStation::Load: Game = MakeUnique<FRobotGame>(Stage, Si->S, Station, H); break;
		case ESLStation::Chem: Game = MakeUnique<FDoseGame>(Stage, Si->S, Station, H); break;
		default: Game = MakeUnique<FMotorGame>(Stage, Si->S, Motor); break;
		}
		Game->Start(); bView = true;
		if (APlayerController* P = PC()) { Before = P->GetViewTarget(); P->SetViewTargetWithBlend(Stage.Actor.Get()); if (P->PlayerCameraManager) P->PlayerCameraManager->SetGameCameraCutThisFrame(); }
		if (UGameViewportClient* V = View()) { bFog = V->EngineShowFlags.Fog; bAir = V->EngineShowFlags.Atmosphere; V->EngineShowFlags.SetFog(false); V->EngineShowFlags.SetAtmosphere(false); }   // the haze gets thicker the deeper you go
	}
	void Lower()
	{
		if (!bView) return; bView = false;
		if (APlayerController* P = PC()) { AActor* A = Before.IsValid() ? Before.Get() : P->GetPawn(); if (A) P->SetViewTargetWithBlend(A); if (P->PlayerCameraManager) P->PlayerCameraManager->SetGameCameraCutThisFrame(); }
		if (UGameViewportClient* V = View()) { V->EngineShowFlags.SetFog(bFog); V->EngineShowFlags.SetAtmosphere(bAir); }
		Game.Reset(); Stage.Destroy();
	}
	void Shut()                                                                                                 // everything away, at once
	{
		if (Phase == FadeIn || Phase == ShowUp || Phase == Play) Early();
		Lower(); Phase = Off; Tell(false); if (Root.IsValid()) { if (UGameViewportClient* V = View()) V->RemoveViewportWidgetContent(Root.ToSharedRef()); Root.Reset(); }
		SLScreens::RestoreInput(World.Get());
	}
	void Push(const FSLFix& F) { if (USLSim* Si = Sim()) Si->S.Fixes.Add(F); }
	void Log(const FString& L) { if (USLSim* Si = Sim()) Si->OnLog.Broadcast(SLUi::Caps(L)); }
	void Sound(ESLSound X) { if (USLSim* Si = Sim()) Si->OnSound.Broadcast(X); }
	FString Where() const { static const TCHAR* N[] = { TEXT("Unload Robot"), TEXT("Decapper"), TEXT("Sniffer"), TEXT("Leak Tester"), TEXT("Visual Window"), TEXT("Washer"), TEXT("Washer"), TEXT("Washer"), TEXT("Washer"), TEXT("Filler"), TEXT("Capper"), TEXT("Reject Lane"), TEXT("Load Robot"), TEXT("Conveyor Motor") }; return N[(int32)Station]; }
	void Early()                                                                                                // walked out before it was done
	{
		if (Game && Game->KeepsOnLeave()) { Push(Game->Fix); Log(FString::Printf(TEXT("Dosed the washer: %s."), Game->Fix.bDoseChem && Game->Fix.bDoseRinse ? TEXT("chemical wash and chemical rinse") : Game->Fix.bDoseChem ? TEXT("chemical wash") : TEXT("chemical rinse"))); return; }
		USLSim* Si = Sim(); if (!Si || (!Si->S.bRunning && !bTest)) return;
		const bool bDown = Si && (Station == ESLStation::Num || Si->S.Mach(Station).State != ESLMachState::Ok);
		if (!bTest) Log(FString::Printf(TEXT("Left the %s for now.%s"), *Where(), bDown ? TEXT(" It stays down until you come back and clear it.") : TEXT("")));
	}
	void Leave() { if (Phase == FadeIn || Phase == ShowUp || Phase == Play) { Early(); Phase = bView ? FadeOut : Back; T = bView ? 0 : FMath::Max(0.f, FadeT - T); } }
	void Finish()
	{
		if (Phase != Play || !Game) return;
		if (!Game->CanFinish()) { const FString N = Game->NotYet(); if (!N.IsEmpty()) { Game->Msg = N; Sound(ESLSound::Bad); } return; }
		Res = Game->Finish(); Game->bPlaying = false; Phase = Result; T = 0; const FSLFix& F = Game->Fix;
		if (Station != ESLStation::Chem || F.bDoseChem || F.bDoseRinse) Push(F);
		Log(Station == ESLStation::Visual ? TEXT("Visual Window: ") + Res.Title : Res.Title); Sound(Res.bGood ? ESLSound::Good : ESLSound::Bad);
	}
	void Press(const FVector2D& Ndc)
	{
		if (Phase == Result) { T = ResultT; return; } int32 Id = -1; if (Phase != Play || !Game || !Stage.Trace(Ndc, Id)) return;
		if (Id >= 0) Sound(ESLSound::Click); Game->Click(Id);
	}
	void Do(int32 N) { if (Phase == Play && Game) { Sound(ESLSound::Click); Game->Act(N); } }
	void Turn(float Dy, float Dp) { if (Game && Game->bOrbit && Phase == Play) { Game->Yaw += Dy; Game->Pitch = FMath::Clamp(Game->Pitch + Dp, -.55f, .9f); } }

	bool Key(const FKeyEvent& E)                                                                                // true: nobody else sees it
	{
		if (Phase == Off) return false; const FKey K = E.GetKey();
		if (const UGameViewportClient* V = View()) if (V->ViewportConsole && V->ViewportConsole->ConsoleActive()) return false; if (E.IsAltDown() || E.IsCommandDown() || K == EKeys::Tilde || K.IsModifierKey()) return false;
		static const FKey Num[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine }, Pad[] = { EKeys::NumPadOne, EKeys::NumPadTwo, EKeys::NumPadThree, EKeys::NumPadFour, EKeys::NumPadFive, EKeys::NumPadSix, EKeys::NumPadSeven, EKeys::NumPadEight, EKeys::NumPadNine };
		if (K == EKeys::Left) { Turn(-.06f, 0); return true; } if (K == EKeys::Right) { Turn(.06f, 0); return true; } if (K == EKeys::Up) { Turn(0, .04f); return true; } if (K == EKeys::Down) { Turn(0, -.04f); return true; }
		if (E.IsRepeat()) return true;
		if (K == EKeys::W || K == EKeys::A || K == EKeys::S || K == EKeys::D) { Shut(); return true; }              // straight back to walking; the key is still held and repeats into the game
		if (Phase == Result) { T = ResultT; return true; } if (K == EKeys::Escape) { Leave(); return true; }
		if (K == EKeys::Enter) { Finish(); return true; }
		for (int32 k = 0; k < 9; k++) if (K == Num[k] || K == Pad[k]) { Do(k); return true; }
		return !K.ToString().StartsWith(TEXT("F")) || K == EKeys::F;                                            // F1-F12 pass
	}
	virtual void Draw(FSLState& S, float Dt) override
	{
		if (Phase == Off || S.bPaused) return; if (!S.bRunning && !bTest) { Shut(); return; }
		Dt = FMath::Min(Dt, .1f); T += Dt;
		if (Phase == FadeIn && T >= FadeT) { Raise(); if (Phase == Off) return; Phase = ShowUp; T = 0; }
		else if (Phase == ShowUp && T >= FadeT) { Phase = Play; T = 0; Game->bPlaying = true; }
		else if (Phase == Result && T >= ResultT) { Phase = FadeOut; T = 0; }
		else if (Phase == FadeOut && T >= FadeT) { Lower(); Phase = Back; T = 0; }
		else if (Phase == Back && T >= FadeT) { Shut(); return; }
		if (!bView || !Game || !Root.IsValid()) return;
		FVector2D Z(1920, 1080); if (UGameViewportClient* V = View()) V->GetViewportSize(Z); if (Z.X > 1 && Z.Y > 1) Stage.Aspect = Z.X / Z.Y;
		if (Phase == Play && bSolve && (SolveWait -= Dt) <= 0) { SolveWait = .3f; Game->SolveStep(); }
		if (Phase == ShowUp || Phase == Play) Stage.PanelFrac = FMath::Max(Stage.PanelFrac, Root->PanelFrac());   // the tallest so far: the picture does not jump
		Game->Update(Dt); if (Game->bWantFinish && Phase == Play) { Game->bWantFinish = false; Finish(); }
		FPanelInfo P; const bool bRes = Phase == Result || (Phase == FadeOut && !Res.Title.IsEmpty()); if (Phase == ShowUp || Phase == Play) P = Game->Panel();
		const FString K = bRes ? TEXT("R") + Res.Title : P.Key(); if (K != Shown) { Shown = K; Root->SetPanel(P, bRes ? &Res : nullptr); }
	}
	float Dark() const { switch (Phase) { case FadeIn: case FadeOut: return FMath::Min(1.f, T / FadeT); case ShowUp: case Back: return FMath::Max(0.f, 1 - T / FadeT); default: return 0; } }
};
SL_REGISTER(40, FSLMiniSystem)

bool FSLMiniKeys::HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) { return GMini && GMini->Key(E); }

void SSLMiniRoot::Construct(const FArguments&)
{
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SImage).Visibility(EVisibility::HitTestInvisible).Image(SLUi::Box(SLUi::EBox::White)).ColorAndOpacity_Lambda([] { return FSlateColor(FLinearColor(0, 0, 0, GMini ? GMini->Dark() : 0)); })]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 22)
		[
			SAssignNew(Stack, SVerticalBox).Visibility(EVisibility::SelfHitTestInvisible)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 14)[SAssignNew(RestartBox, SBox).Visibility(EVisibility::SelfHitTestInvisible)]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SAssignNew(PanelBox, SBox).WidthOverride(980).Visibility(EVisibility::SelfHitTestInvisible)]
		]
	];
}
float SSLMiniRoot::PanelFrac() const { const float H = GetTickSpaceGeometry().GetLocalSize().Y; return H > 1 && Stack.IsValid() ? FMath::Clamp((float(Stack->GetDesiredSize().Y) + 22) / H, 0.f, .6f) : 0; }

void SSLMiniRoot::SetPanel(const FPanelInfo& P, const FResultInfo* R)
{
	using namespace SLUi; RestartBox->SetContent(SNullWidget::NullWidget); PanelBox->SetContent(SNullWidget::NullWidget);
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox); auto Row = [&](TSharedRef<SWidget> W, float Gap = 6) { V->AddSlot().AutoHeight().Padding(0, 0, 0, Gap)[W]; };
	if (R)
	{
		Row(Text(R->Title, 26, R->bGood ? Green : Red)); for (const TPair<bool, FString>& L : R->Lines) Row(Text((L.Key ? TEXT("+  ") : TEXT("x  ")) + L.Value, 19, L.Key ? Green : Red, true, true), 3);
	}
	else
	{
		if (P.bRestart) RestartBox->SetContent(Button(TEXT("Restart"), [] { if (GMini) GMini->Finish(); }, P.bRestartOn ? EBtn::Go : EBtn::Normal, 36));
		if (P.Title.IsEmpty()) return;
		Row(Text(P.Title, 24, Yellow)); if (!P.Text.IsEmpty()) Row(Text(P.Text, 18, Ink, false, true), 8);
		if (P.Row.Num()) { TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox); for (const FBtnInfo& B : P.Row) { const int32 N = B.N; H->AddSlot().FillWidth(1).Padding(0, 0, 8, 0)[Button(B.Label, [N] { if (GMini) GMini->Do(N); }, B.bRed ? EBtn::Red : EBtn::Normal, 18)]; } Row(H, 8); }
		if (!P.State.IsEmpty() || !P.Msg.IsEmpty()) Row(SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 14, 0)[Text(P.State, 18)] + SHorizontalBox::Slot().FillWidth(1)[Text(P.Msg, 18, Yellow)]);
		if (!P.Go.IsEmpty()) Row(Button(P.Go, [] { if (GMini) GMini->Finish(); }, EBtn::Go, 22, P.bGoOn), 8);
		if (!P.Note.IsEmpty()) Row(Text(P.Note, 15, Grey, false, true), 4);
		Row(Text(TEXT("Esc Or W A S D: Leave For Now"), 15, Grey, false), 0);
	}
	PanelBox->SetContent(SNew(SBorder).BorderImage(Box(EBox::Hud)).Padding(FMargin(22, 16)).OnMouseButtonDown_Lambda([bRes = R != nullptr](const FGeometry&, const FPointerEvent&) { return bRes ? FReply::Unhandled() : FReply::Handled(); })[V]);
}
FReply SSLMiniRoot::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E)
{
	if (!GMini || E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Handled();
	if (GMini->Game && GMini->Game->bOrbit && GMini->Phase == FSLMiniSystem::Play) { bDrag = true; bMoved = false; Last = E.GetScreenSpacePosition(); return FReply::Handled().CaptureMouse(SharedThis(this)); }   // a view you can turn clicks on release
	GMini->Press(Ndc(Geo, E)); return FReply::Handled();
}
FReply SSLMiniRoot::OnMouseMove(const FGeometry&, const FPointerEvent& E)
{
	if (!bDrag || !GMini) return FReply::Unhandled(); const FVector2D P = E.GetScreenSpacePosition(), D = P - Last; if (!bMoved && D.Size() < 5) return FReply::Handled();
	bMoved = true; Last = P; GMini->Turn(-D.X * .0025f, D.Y * .002f); return FReply::Handled();
}
FReply SSLMiniRoot::OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& E)
{
	if (!bDrag) return FReply::Unhandled(); bDrag = false; if (!bMoved && GMini) GMini->Press(Ndc(Geo, E)); return FReply::Handled().ReleaseMouseCapture();
}
FReply SSLMiniRoot::OnMouseWheel(const FGeometry&, const FPointerEvent& E)
{
	if (GMini && GMini->Game && GMini->Game->bOrbit && GMini->Phase == FSLMiniSystem::Play) GMini->Game->Zoom = FMath::Clamp(GMini->Game->Zoom * FMath::Exp(-E.GetWheelDelta() * .1f), .4f, 1.6f); return FReply::Handled();
}

// ------------------------------------------------------------------------------------------------ the doors to it
static FSLMiniSystem* MiniOf(const UObject* W) { return GMini && W && GMini->World.Get() == W->GetWorld() ? GMini : nullptr; }
bool SLMini::Open(const UObject* W, ESLStation St, int32 Motor) { FSLMiniSystem* M = MiniOf(W); return M && M->Open(St, Motor, false); }
void SLMini::Leave(const UObject* W) { if (FSLMiniSystem* M = MiniOf(W)) M->Leave(); }
void SLMini::Close(const UObject* W) { FSLMiniSystem* M = MiniOf(W); if (M && M->Phase != FSLMiniSystem::Off) M->Shut(); }
bool SLMini::IsOpen(const UObject* W) { FSLMiniSystem* M = MiniOf(W); return M && M->Phase != FSLMiniSystem::Off; }
bool SLMini::Showing(const UObject* W) { FSLMiniSystem* M = MiniOf(W); return M && M->bView; }

// Tests. SL.Mini <unload|decap|leak|leaker|visual|fill|reject|load|dose|motor0..2> opens a close-up from anywhere (with made-up
// bottles if the machine holds none); add "solve" to have the right clicks done: SL.Mini decap solve. SL.MiniSolve does the right clicks. SL.MiniLeave is Esc. Fixes that come out are logged.
static FAutoConsoleCommandWithWorldAndArgs CmdMini(TEXT("SL.Mini"), TEXT("Open a close-up: unload decap leak leaker visual fill reject load dose motor0 motor1 motor2"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	FSLMiniSystem* M = MiniOf(W); USLSim* Si = M ? M->Sim() : nullptr; if (!Si || !A.Num()) return;
	const FString K = A[0].ToLower(); if (M->Phase != FSLMiniSystem::Off) M->Shut();
	const bool bDoIt = A.Num() > 1 && A[1].ToLower() == TEXT("solve");
	if (K.StartsWith(TEXT("motor"))) { M->Open(ESLStation::Num, FMath::Clamp(FCString::Atoi(*K.RightChop(5)), 0, 2), true); M->bSolve = bDoIt; return; }
	struct FName2 { const TCHAR* Key; ESLStation Value; }; static const FName2 Names[] = { { TEXT("unload"), ESLStation::Unload }, { TEXT("decap"), ESLStation::Decap }, { TEXT("leak"), ESLStation::Leak }, { TEXT("leaker"), ESLStation::Leak }, { TEXT("visual"), ESLStation::Visual }, { TEXT("fill"), ESLStation::Fill }, { TEXT("reject"), ESLStation::Reject }, { TEXT("load"), ESLStation::Load }, { TEXT("dose"), ESLStation::Chem } };
	for (const auto& N : Names) if (K == N.Key)
	{
		M->TestHeld.Empty(); const int32 C = N.Value == ESLStation::Visual ? 3 : N.Value == ESLStation::Reject ? 6 : 12;
		for (int32 k = 0; k < C; k++) { FSLBottle B; B.Id = -1 - k; if (N.Value == ESLStation::Visual) { B.bDirty = k == 0; B.bSmelly = k == 1; } M->TestHeld.Add(B); }
		if (N.Value == ESLStation::Leak) { FSLMachine& Ma = Si->S.Mach(ESLStation::Leak); if (Ma.State == ESLMachState::Ok) Ma.bLeakMode = K == TEXT("leaker"); }
		M->Open(N.Value, -1, true); M->bSolve = bDoIt; return;
	}
}));
static FAutoConsoleCommandWithWorldAndArgs CmdSolve(TEXT("SL.MiniSolve"), TEXT("Do the right clicks in the open close-up"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { if (FSLMiniSystem* M = MiniOf(W)) { M->bSolve = true; M->SolveWait = 0; } }));
static FAutoConsoleCommandWithWorldAndArgs CmdLeave(TEXT("SL.MiniLeave"), TEXT("Leave the open close-up, like Esc"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { SLMini::Leave(W); }));

#if !UE_BUILD_SHIPPING
// Tests (lane 5): where on the picture each piece that can be clicked is, in 0..1 from the top left, found by looking through the camera.
FString SLMiniSpots(const UObject* W, TArray<FSLMiniSpot>& Out)
{
	FSLMiniSystem* M = MiniOf(W); if (!M || M->Phase == FSLMiniSystem::Off) return TEXT("Off");
	static const TCHAR* P[] = { TEXT("Off"), TEXT("FadeIn"), TEXT("ShowUp"), TEXT("Play"), TEXT("Result"), TEXT("FadeOut"), TEXT("Back") };
	if (!M->bView || !M->Game) return P[M->Phase];
	constexpr int32 Nx = 160, Ny = 90; TArray<int32> Id; Id.Init(-1, Nx * Ny); const float Shown = 1 - M->Stage.PanelFrac;     // the panel covers the rest
	for (int32 y = 0; y < Ny; y++) for (int32 x = 0; x < Nx; x++) M->Stage.Trace(FVector2D((x + .5) / Nx * 2 - 1, 1 - (y + .5) / Ny * 2), Id[y * Nx + x]);
	TArray<int32> Right; M->Game->Right(Right); TSet<int32> All; for (const auto& K : M->Stage.Ids) All.Add(K.Value);
	for (int32 K : All)
	{
		FSLMiniSpot S; S.Id = K; S.bRight = Right.Contains(K); int32 Best = -1;
		for (int32 y = 0; y < Ny; y++) for (int32 x = 0; x < Nx; x++)
		{
			if (Id[y * Nx + x] != K || (y + .5f) / Ny > Shown) continue; S.Hits++; int32 Round = 0;            // the point with the most of the piece round it
			for (int32 b = -4; b <= 4; b++) for (int32 a = -4; a <= 4; a++) if (x + a >= 0 && x + a < Nx && y + b >= 0 && y + b < Ny) Round += Id[(y + b) * Nx + x + a] == K;
			if (Round > Best) { Best = Round; S.At = FVector2D((x + .5) / Nx, (y + .5) / Ny); }
		}
		Out.Add(S);
	}
	return FString::Printf(TEXT("%s \"%s\" \"%s\""), P[M->Phase], *(M->Phase == FSLMiniSystem::Play ? M->Game->Panel().Title : M->Res.Title), *M->Game->Msg);
}
#endif
