#include "SLScreens.h"
#include "SLMini.h"
#include "SLShared.h"
#include "AudioDevice.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/Console.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "Scalability.h"
#include "HAL/IConsoleManager.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SNullWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

// ------------------------------------------------------------------------------------------------ the shared look
namespace SLUi
{
FString Caps(const FString& In)
{
	FString Out = In; TCHAR Prev = TEXT(' ');
	for (TCHAR& C : Out) { const TCHAR Was = C; if (!FChar::IsAlnum(Prev) && Prev != TEXT('\'') && Prev != TCHAR(0x2019)) C = FChar::ToUpper(C); Prev = Was; }
	return Out;
}
FText Txt(const FString& In) { return FText::FromString(Caps(In)); }
FSlateFontInfo Font(float Size, bool bBold) { return FCoreStyle::GetDefaultFontStyle(bBold ? TEXT("Bold") : TEXT("Regular"), Size); }

static FLinearColor Col(uint8 R, uint8 G, uint8 B, uint8 A = 255) { return FLinearColor(FColor(R, G, B, A)); }
const FSlateBrush* Box(EBox Kind)
{
	static const FSlateRoundedBoxBrush Hud(Col(13, 15, 17, 217), 8.f, Col(61, 69, 78), 1.f), Card(Col(30, 34, 39), 14.f, Col(61, 69, 78), 2.f), Yell(Yellow, 8.f), Key(Col(46, 52, 59), 5.f, Col(154, 163, 173), 1.f);
	static const FSlateRoundedBoxBrush Al(Col(120, 22, 16, 235), 6.f, Red, 1.f), AlW(Col(96, 70, 8, 235), 6.f, Yellow, 1.f), AlO(Col(13, 15, 17, 200), 6.f, Col(61, 69, 78), 1.f), Wu(Col(250, 236, 190), 6.f, Red, 4.f);
	static const FSlateColorBrush Bar(Col(13, 15, 17, 235)), Black(FLinearColor::Black), Dim(Col(0, 0, 0, 165)), White(FLinearColor::White), Clear(FLinearColor::Transparent);
	switch (Kind)
	{
	case EBox::Hud: return &Hud; case EBox::Card: return &Card; case EBox::Bar: return &Bar; case EBox::Black: return &Black; case EBox::Yellow: return &Yell; case EBox::Key: return &Key;
	case EBox::Alert: return &Al; case EBox::AlertWarn: return &AlW; case EBox::AlertOk: return &AlO; case EBox::WriteUp: return &Wu; case EBox::Dim: return &Dim; case EBox::White: return &White; default: return &Clear;
	}
}
TSharedRef<STextBlock> Text(const FString& In, float Size, FLinearColor Colour, bool bBold, bool bWrap, bool bCentre)
{
	return SNew(STextBlock).Text(Txt(In)).Font(Font(Size, bBold)).ColorAndOpacity(FSlateColor(Colour)).AutoWrapText(bWrap).Justification(bCentre ? ETextJustify::Center : ETextJustify::Left);
}
static const FButtonStyle& Style(EBtn Look)
{
	auto Make = [](FLinearColor A, FLinearColor B, FLinearColor C, FLinearColor Edge)
	{
		return FButtonStyle().SetNormal(FSlateRoundedBoxBrush(A, 8.f, Edge, 1.f)).SetHovered(FSlateRoundedBoxBrush(B, 8.f, Edge, 1.f)).SetPressed(FSlateRoundedBoxBrush(C, 8.f, Edge, 1.f))
			.SetDisabled(FSlateRoundedBoxBrush(Col(35, 39, 44), 8.f, Col(46, 52, 59), 1.f)).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, -1));
	};
	static const FButtonStyle Normal = Make(Col(46, 52, 59), Col(61, 69, 78), Col(38, 43, 49), Col(80, 90, 101)), Go = Make(Yellow, Col(255, 211, 90), Col(222, 166, 14), Col(255, 226, 140));
	static const FButtonStyle Bad = Make(Col(190, 45, 34), Col(222, 62, 50), Col(150, 34, 26), Red), On = Make(Col(74, 62, 20), Col(92, 77, 26), Col(60, 50, 16), Yellow);
	return Look == EBtn::Go ? Go : Look == EBtn::Red ? Bad : Look == EBtn::On ? On : Normal;
}
TSharedRef<SWidget> Button(const FString& Label, TFunction<void()> Do, EBtn Look, float Size, TAttribute<bool> Enabled)
{
	return SNew(SButton).ButtonStyle(&Style(Look)).IsFocusable(false).IsEnabled(Enabled).HAlign(HAlign_Center).VAlign(VAlign_Center).ContentPadding(FMargin(Size * .9f, Size * .45f))
		.OnClicked_Lambda([Do] { const TFunction<void()> Fn = Do; if (Fn) Fn(); return FReply::Handled(); })       // a copy: the click may take the button away
		[SNew(STextBlock).Text(Txt(Label)).Font(Font(Size, true)).Justification(ETextJustify::Center)
			.ColorAndOpacity_Lambda([Enabled, C = Look == EBtn::Go ? FLinearColor(.01f, .01f, .01f) : Look == EBtn::On ? Yellow : Ink] { return FSlateColor(Enabled.Get() ? C : Grey); })];     // grey words on a button that is off
}
void SetInput(UWorld* World, EInput Mode)
{
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr; if (!PC || !PC->IsLocalController()) return;
	if (Mode == EInput::Game) { PC->SetInputMode(FInputModeGameOnly()); PC->bShowMouseCursor = false; }
	else if (Mode == EInput::Menu) { PC->FlushPressedKeys(); PC->SetInputMode(FInputModeUIOnly()); PC->bShowMouseCursor = true; }   // flushed: nobody keeps walking on a held key
	else { FInputModeGameAndUI M; M.SetHideCursorDuringCapture(false); PC->SetInputMode(M); PC->bShowMouseCursor = true; }
	if (Mode != EInput::Menu && FSlateApplication::IsInitialized()) FSlateApplication::Get().SetUserFocusToGameViewport(0);
}
}

#if __has_include("SLShift.h")
#include "SLShift.h"
using namespace SLUi;

namespace
{
enum class EPage : uint8 { None, Start, Pause, Controls, Settings, Saves, NewGame, Credits, Report, Quit };
struct FMark { FVector At; bool bShow = false, bRed = false; FVector2D Px{ 0, 0 }; };
struct FAlertLine { FString T; int32 Level = 0; };       // 0 fine, 1 soon, 2 now
constexpr int32 NumMarks = 17;                           // 13 machines, the cap hopper, 3 motors
constexpr float LowTank = 35;

class FSLScreensSystem;
FSLScreensSystem* GScreens = nullptr;

FString Dollars(int32 N) { return FString::Printf(TEXT("$%s"), *FString::FormatAsNumber(N)); }

class FSLScreenKeys : public IInputProcessor
{
public:
	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) override;
	virtual const TCHAR* GetDebugName() const override { return TEXT("SLScreens"); }
};

class FSLScreensSystem : public ISLSystem
{
public:
	TWeakObjectPtr<UWorld> World; EPage Page = EPage::Start; bool bDrawer = false, bDirty = true, bFps = false, bAutoStart = false, bBuilt = false;
	TSharedPtr<SOverlay> Root; TSharedPtr<SBox> PageBox, DrawerBox; TSharedPtr<SVerticalBox> AlertBox; TSharedPtr<SScrollBox> LogBox; TSharedPtr<FSLScreenKeys> Keys;
	FDelegateHandle Ended; int32 Applied = -1; FMark Marks[NumMarks]; FString AlertKey, LogKey; FSLSettings Set, Draft; int32 Muted = -1; float Clock = 0, Fps = 60;
	int32 AutoLevel = 3, AutoSize = 100; bool bAutoDone = false; float AutoWarm = 0, AutoT = 0; int32 AutoN = 0;

	UWorld* W() const { return World.Get(); }
	USLSim* Sim() const { UWorld* X = W(); return X ? X->GetSubsystem<USLSim>() : nullptr; }
	FSLState* St() const { USLSim* X = Sim(); return X ? &X->S : nullptr; }
	APlayerController* PC() const { UWorld* X = W(); return X ? X->GetFirstPlayerController() : nullptr; }
	UGameViewportClient* View() const { UWorld* X = W(); return X ? X->GetGameViewport() : nullptr; }
	bool Running() const { FSLState* S = St(); return S && S->bRunning; }
	bool InMini() const { return SLMini::IsOpen(W()); }
	bool Playing() const { return Running() && Page == EPage::None && !InMini(); }

	virtual void Begin(UWorld& InWorld) override
	{
		World = &InWorld; GScreens = this; SLShift::ScreensReady(&InWorld); Set = SLShift::Settings(&InWorld); Mute();      // before the sound part starts (it comes later), so a muted game makes no blip
		Ended = SLShift::OnShiftEnded(&InWorld).AddLambda([](const FSLResults&) { if (GScreens) { GScreens->bDrawer = false; GScreens->Go(EPage::Report); } });
		bAutoStart = FParse::Param(FCommandLine::Get(), TEXT("SLAutoStart"));
		if (FSlateApplication::IsInitialized()) { Keys = MakeShared<FSLScreenKeys>(); FSlateApplication::Get().RegisterInputPreProcessor(Keys); }
		Quality(Set.Graphics > 0 ? Set.Graphics : AutoLevel);        // Auto too: the engine remembers the last level by itself, so an old Medium stayed on under "Auto (High)"
		FillScreen(InWorld);
	}
	virtual void End() override
	{
		if (UWorld* X = W()) SLShift::OnShiftEnded(X).Remove(Ended);
		if (Keys.IsValid() && FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(Keys);
		if (GIsEditor) for (const TCHAR* N : LensStuff) if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N)) C->Unset(ECVF_SetByCode); if (GIsEditor) if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Tonemapper.Sharpen"))) C->Unset(ECVF_SetByCode);      // the editor gets its own values back after Play
		Keys.Reset(); if (Root.IsValid()) { if (UGameViewportClient* V = View()) V->RemoveViewportWidgetContent(Root.ToSharedRef()); Root.Reset(); } if (GScreens == this) GScreens = nullptr;
	}
	virtual void ResetShift(FSLState&) override { bDrawer = false; Go(EPage::None); }

	// ---- moving between pages (the widgets are rebuilt in Draw, never inside a click)
	void Go(EPage P) { Page = P; bDirty = true; if (P == EPage::Settings) Draft = SLShift::Settings(W()); }
	EPage Home() const { return Running() ? EPage::Pause : SLShift::Results(W()).bValid ? EPage::Report : EPage::Start; }
	void Resume() { SLShift::SetPaused(W(), false); Go(EPage::None); }
	void PauseNow() { bDrawer = false; SLShift::SetPaused(W(), true); Go(EPage::Pause); }
	void ClockIn() { SLShift::SetPaused(W(), false); SLShift::StartShift(W()); }
	void AskQuit() { if (Running()) { SLShift::SetPaused(W(), true); Go(EPage::Quit); } else { Save(SLShift::Settings(W())); Leave(); } }      // between shifts the career is already saved; this writes the file once more
	void Leave() { UKismetSystemLibrary::QuitGame(W(), PC(), EQuitPreference::Quit, false); }                                               // in the editor this only stops Play
	void Click() { if (USLSim* X = Sim()) X->OnSound.Broadcast(ESLSound::Click); }
	void Save(const FSLSettings& New) { SLShift::SetSettings(W(), New); Set = SLShift::Settings(W()); }

	bool Key(const FKeyEvent& E)                          // true: the game does not see it
	{
		if (InMini() || !bBuilt) return false; if (const UGameViewportClient* V = View()) if (V->ViewportConsole && V->ViewportConsole->ConsoleActive()) return false;
		const FKey K = E.GetKey(); const bool bFirst = !E.IsRepeat();
		if (K == EKeys::C && E.IsControlDown() && E.IsAltDown()) { if (bFirst && !Running()) { SLShift::SetCreator(W(), !Set.bCreator); bDirty = true; } return true; }
		if (E.IsControlDown() || E.IsAltDown() || E.IsCommandDown()) return false;
		if (K == EKeys::Escape)
		{
			if (!bFirst) return true;
			if (Page == EPage::Pause || (Page == EPage::Quit && Running())) Resume(); else if (Page == EPage::None) { if (bDrawer) { bDrawer = false; bDirty = true; } else if (Running()) PauseNow(); } else if (Page != EPage::Start && Page != EPage::Report) Go(Home());
			return true;
		}
		if (K == EKeys::P) { if (bFirst && Playing()) { bDrawer = !bDrawer; bDirty = true; } return true; }
		if (K == EKeys::H) { if (bFirst) { FSLSettings New = SLShift::Settings(W()); New.bHudHidden = !New.bHudHidden; Save(New); } return true; }
		if (K == EKeys::M) { if (bFirst) { FSLSettings New = SLShift::Settings(W()); New.bMute = !New.bMute; Save(New); } return true; }
		if (K == EKeys::F) { if (bFirst) bFps = !bFps; return true; }
		return false;
	}

	EInput Want() const { return Page != EPage::None || !Running() ? EInput::Menu : bDrawer ? EInput::Both : EInput::Game; }
	void Input(bool bAgain) { if (InMini() || !PC()) return; const EInput N = Want(); if (!bAgain && Applied == (int32)N) return; Applied = (int32)N; SetInput(W(), N); }

	// ---- graphics: Low, Medium, High are the engine's own quality levels 1, 2, 3 (level 0 looks broken here)
	void Mute() { if (Muted == (int32)Set.bMute) return; Muted = Set.bMute; if (FAudioDeviceHandle A = W()->GetAudioDevice()) A->SetTransientPrimaryVolume(Set.bMute ? 0.f : 1.f); }
	static constexpr const TCHAR* LensStuff[] = { TEXT("r.MotionBlurQuality"), TEXT("r.DepthOfFieldQuality"), TEXT("r.FilmGrain"), TEXT("r.LensFlareQuality"), TEXT("r.SceneColorFringeQuality") };
	void Quality(int32 Level)
	{
		UGameUserSettings* G = UGameUserSettings::GetGameUserSettings(); if (!G) return; Level = FMath::Clamp(Level, 1, 3); G->SetOverallScalabilityLevel(Level);
		float Size = Level == 3 ? 100.f : float(G->ScalabilityQuality.ResolutionQuality); if (Set.Graphics == 0) Size = FMath::Min(Size, float(AutoSize));      // percent of the window; Medium and Low: the engine's own
		G->ScalabilityQuality.ResolutionQuality = Size; G->ApplyNonResolutionSettings(); Scalability::SetQualityLevels(G->ScalabilityQuality, true);
		IConsoleManager& M = IConsoleManager::Get(); if (IConsoleVariable* C = M.FindConsoleVariable(TEXT("r.ScreenPercentage"))) C->Set(Size, ECVF_SetByScalability);      // weak on purpose: a value typed in the console wins
		for (const TCHAR* N : LensStuff) if (IConsoleVariable* C = M.FindConsoleVariable(N)) C->Set(0, ECVF_SetByCode);                                                    // stronger than the quality levels, so they stay off
		if (IConsoleVariable* C = M.FindConsoleVariable(TEXT("r.Tonemapper.Sharpen"))) C->Set(.4f, ECVF_SetByCode);                                                        // a light sharpen: crisper signs and grilles, no halos
		UE_LOG(LogTemp, Display, TEXT("SL Quality: Level %d, Size %.0f%%"), Level, Size);
	}
	void AutoQuality(float Dt)                            // starts on High at full size; under 45 frames a second first the size goes down (100, 85, 75), then the level; never up
	{
		if (Set.Graphics != 0 || bAutoDone) return; if (!Playing()) { AutoWarm = AutoT = 0; AutoN = 0; return; }
		if (AutoWarm < 5) { AutoWarm += Dt; return; } AutoT += FMath::Min(Dt, .25f); AutoN++; if (AutoT < 8) return;
		if (AutoN / AutoT >= 45) bAutoDone = true; else if (AutoSize > 75) { AutoSize = AutoSize > 85 ? 85 : 75; Quality(AutoLevel); } else if (AutoLevel > 1) Quality(--AutoLevel); else bAutoDone = true;
		AutoWarm = AutoT = 0; AutoN = 0;
	}
	static void FillScreen(const UWorld& In)              // the game's own window covers the main monitor at its own size, unless the command line asks for something else
	{
		static bool bDone = false; if (bDone || GIsEditor || In.WorldType != EWorldType::Game) return; bDone = true;
		const TCHAR* L = FCommandLine::Get(); FString V; for (const TCHAR* N : { TEXT("Windowed"), TEXT("FullScreen"), TEXT("SimMobile"), TEXT("RenderOffScreen") }) if (FParse::Param(L, N)) return;
		for (const TCHAR* N : { TEXT("Res="), TEXT("ResX="), TEXT("ResY=") }) if (FParse::Value(L, N, V)) return;
		UGameUserSettings* G = UGameUserSettings::GetGameUserSettings(); if (!G) return; G->SetDisplayProperties(FString(), INDEX_NONE); const FIntPoint D = G->GetDesktopResolution(); if (D.X <= 0 || D.Y <= 0) return;
		G->SetFullscreenMode(EWindowMode::WindowedFullscreen); G->SetScreenResolution(D); G->ApplyResolutionSettings(false); G->ConfirmVideoMode(); G->SaveSettings();
		UE_LOG(LogTemp, Display, TEXT("SL Window: Borderless %d x %d"), D.X, D.Y);
	}

	virtual void Draw(FSLState& S, float Dt) override
	{
		if (!bBuilt) { if (!View() || !PC()) return; Build(); bBuilt = true; }
		if (bAutoStart) { bAutoStart = false; if (!S.bRunning) ClockIn(); }
		if (S.bRunning && Page == EPage::Start) Go(EPage::None);                                                // clocked in from the console
		if (!S.bRunning && Page == EPage::None) Go(Home());
		if (bDrawer && InMini()) { bDrawer = false; bDirty = true; }
		Clock += Dt; Fps += (1 / FMath::Max(Dt, .001f) - Fps) * .05f; Set = SLShift::Settings(W()); AutoQuality(Dt);
		Mute();
		if (bDirty) { bDirty = false; LogKey.Empty(); PageBox->SetContent(MakePage()); DrawerBox->SetContent(bDrawer ? MakeDrawer() : SNullWidget::NullWidget); }
		Input(false); Alerts(S); Mark(S); if (bDrawer) FillLog();
	}

	// ---- "!" over the machines that need you
	void Mark(FSLState& S)
	{
		static const FVector At[NumMarks] = { SLPos(1, 3.2, 9.465), SLPos(-16.4, 3.4, 5.25), SLPos(-4.925, 3.2, -1.4), SLPos(-17.4, 3.4, -8.5), SLPos(-12.15, 4, -12.5), SLPos(-4.5, 4.2, -12.5), SLPos(.5, 4.2, -12.5), SLPos(5.5, 4.2, -12.5), SLPos(10.5, 4.2, -12.5),
			SLPos(14.725, 3.8, -8), SLPos(15, 3.6, -3.5), SLPos(14.05, 2.3, 3), SLPos(15, 3.2, 9.465), SLPos(18.625, 3.2, -6.4), SLPos(-5.8, 1.5, 14.96), SLPos(7.11, 1.5, 11.9), SLPos(19.9, 1.5, 15.08) };
		APlayerController* P = PC(); const float Scale = Root->GetTickSpaceGeometry().Scale; const bool bOn = Running() && Page == EPage::None && !InMini();
		for (int32 k = 0; k < NumMarks; k++)
		{
			FMark& M = Marks[k]; bool bRed = false, bAmber = false;
			if (k < 13) { const ESLMachState X = S.M[k].State; bRed = X == ESLMachState::Trip || X == ESLMachState::Jam; bAmber = X == ESLMachState::Drift; }
			if (k == (int32)ESLStation::Decap) bAmber |= S.ScrapBin >= 100;
			if (k == (int32)ESLStation::Sniff) bAmber |= SLShift::BinPct(S, ESLStation::Sniff) >= 100;
			if (k == (int32)ESLStation::Reject) { bRed |= S.Spilled > 0; bAmber |= S.M[k].Held.Num() >= 3 || SLShift::BinPct(S, ESLStation::Reject) >= 100; }
			if (k == (int32)ESLStation::Chem) { bRed |= S.ChemTank <= 0 || S.RinseTank <= 0; bAmber |= S.ChemTank < LowTank || S.RinseTank < LowTank; }
			if (k == 13) { bRed = S.CapHopper <= 0; bAmber = S.CapHopper < LowTank; }
			if (k > 13) bRed = S.MotorDown[k - 14];
			FVector2D Px(0, 0); M.bRed = bRed; M.bShow = bOn && (bRed || bAmber) && P && Scale > 0 && P->ProjectWorldLocationToScreen(At[k], Px, true); if (M.bShow) M.Px = Px / Scale;
		}
	}
	float MarkSize(int32 k) const { return (Marks[k].bRed ? 58 : 46) * (1 + .12f * FMath::Sin(Clock * 6)); }

	// ---- the lines on the left
	void Alerts(FSLState& S)
	{
		TArray<FAlertLine> L; auto Add = [&L](int32 Level, const FString& T) { L.Add({ T, Level }); };
		if (Running())
		{
			for (int32 k = 0; k < 13; k++)
			{
				const FSLMachine& M = S.M[k]; const ESLStation X = (ESLStation)k; const FString N = SLShift::StationName(X);
				if (M.State == ESLMachState::Jam) Add(2, N + TEXT(" Is Down")); if (M.State == ESLMachState::Drift) Add(1, N + (M.Purge > 0 ? TEXT(" Is Purging") : TEXT(" Out Of Calibration")));
				if (M.State != ESLMachState::Trip) continue;
				switch (X)
				{
				case ESLStation::Decap: Add(2, TEXT("Decapper Missed Caps: Pull Them")); break; case ESLStation::Visual: Add(2, TEXT("Visual Window Tripped: Check The Bottles")); break;
				case ESLStation::Leak: Add(2, M.bLeakMode ? TEXT("Leak Tester Found A Leaker: Pull It") : TEXT("Leak Tester Slots Jammed: Seat The Bottles")); break; case ESLStation::Fill: Add(2, TEXT("Filler Slots Jammed: Seat The Bottles")); break;
				case ESLStation::Reject: Add(2, TEXT("Reject Lane Backed Up To Its Eye: Filler Stopped")); break; case ESLStation::Unload: Add(2, TEXT("Unload Robot Stopped: Check Its Bottles")); break; case ESLStation::Load: Add(2, TEXT("Load Robot Stopped: Check Its Bottles")); break;
				case ESLStation::Chem: case ESLStation::Rinse: Add(2, TEXT("Washer Stopped: Dose It")); break; default: Add(2, N + TEXT(" Tripped")); break;
				}
			}
			const int32 Lane = S.Mach(ESLStation::Reject).Held.Num(), Tote = SLShift::BinPct(S, ESLStation::Reject), Sn = SLShift::BinPct(S, ESLStation::Sniff), Scrap = SLShift::BinPct(S, ESLStation::Decap); int32 Down = 0;
			for (bool b : S.MotorDown) Down += b;
			if (Lane >= 3 && S.Mach(ESLStation::Reject).State != ESLMachState::Trip) Add(1, FString::Printf(TEXT("Reject Lane: %d Bottles"), Lane));
			if (Down) Add(2, Down == 1 ? FString(TEXT("Rack Conveyor Motor Stopped: Fix It")) : FString::Printf(TEXT("%d Rack Conveyor Motors Stopped"), Down));
			if (S.Spilled > 0) Add(2, FString::Printf(TEXT("%d Reject Jug%s On The Floor: Pick %s Up (E)"), S.Spilled, S.Spilled == 1 ? TEXT("") : TEXT("s"), S.Spilled == 1 ? TEXT("It") : TEXT("Them")));
			if (S.ChemTank <= 0) Add(2, TEXT("Chemical Wash Tank Empty: Dose It At The Washer")); if (S.RinseTank <= 0) Add(2, TEXT("Chemical Rinse Tank Empty: Dose It At The Washer"));
			if (S.CapHopper <= 0) Add(2, TEXT("Cap Hopper Empty: Bottles Going To Reject"));
			if (!S.WasherSays.IsEmpty() && S.WasherSays != TEXT("Running")) Add(1, S.WasherSays);      // "Running" is not a warning
			auto Bin = [&Add](const TCHAR* N, int32 Pct, int32 From) { if (Pct >= From) Add(Pct > 100 ? 2 : 1, FString::Printf(TEXT("%s %d%%%s"), N, Pct, Pct > 100 ? TEXT(": Overflowing") : TEXT(""))); };
			Bin(TEXT("Reject Tote"), Tote, 75); Bin(TEXT("Sniffer Reject Bin"), Sn, 50); Bin(TEXT("Decapper Scrap Bin"), Scrap, 60);
			auto Tank = [&Add](const TCHAR* N, float V) { Add(V < LowTank ? 1 : 0, FString::Printf(TEXT("%s %d%%"), N, FMath::RoundToInt(V))); };
			Tank(TEXT("Chemical Wash Tank"), S.ChemTank); Tank(TEXT("Chemical Rinse Tank"), S.RinseTank); Tank(TEXT("Cap Hopper"), S.CapHopper);
			if (S.bOvertime) Add(1, TEXT("Overtime")); if (S.Luck < 1) Add(0, TEXT("Lucky Streak"));
		}
		if (InMini()) L.RemoveAll([](const FAlertLine& A) { return A.Level < 2; });                             // over a close-up only what is broken: the list would cover the bottles
		FString K; for (const FAlertLine& A : L) K += A.T + TEXT("|"); if (K == AlertKey) return; AlertKey = K; AlertBox->ClearChildren();
		for (const FAlertLine& A : L) AlertBox->AddSlot().AutoHeight().Padding(0, 0, 0, 6)[SNew(SBorder).BorderImage(Box(A.Level == 2 ? EBox::Alert : A.Level == 1 ? EBox::AlertWarn : EBox::AlertOk)).Padding(FMargin(12, 6))[Text(A.T, 17, Ink, true, true)]];
	}

	// ---- building blocks
	using FStr = TFunction<FString(const FSLState&)>; using FCol = TFunction<FLinearColor(const FSLState&)>;
	TSharedRef<STextBlock> Live(FStr F, float Size, FCol C = nullptr)
	{
		return SNew(STextBlock).Font(Font(Size)).Text_Lambda([this, F] { const FSLState* S = St(); return S ? Txt(F(*S)) : FText::GetEmpty(); }).ColorAndOpacity_Lambda([this, C] { const FSLState* S = St(); return FSlateColor(S && C ? C(*S) : Ink); });
	}
	TSharedRef<SWidget> Bar(TFunction<float(const FSLState&)> F, FCol C)
	{
		auto V = [this, F] { const FSLState* S = St(); return S ? FMath::Clamp(F(*S), .001f, .999f) : .001f; };
		return SNew(SBox).HeightOverride(12.f)[SNew(SBorder).BorderImage(Box(EBox::Key)).Padding(FMargin(2))[SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(TAttribute<float>::CreateLambda(V))[SNew(SImage).Image(Box(EBox::White)).ColorAndOpacity_Lambda([this, C] { const FSLState* S = St(); return FSlateColor(S ? C(*S) : Ink); })]
			+ SHorizontalBox::Slot().FillWidth(TAttribute<float>::CreateLambda([V] { return 1 - V(); }))[SNullWidget::NullWidget]]];
	}
	TSharedRef<SWidget> Panel(TSharedRef<SWidget> In) { return SNew(SBorder).BorderImage(Box(EBox::Hud)).Padding(FMargin(16, 10))[In]; }
	TSharedRef<SWidget> Pair(const FString& Name, TSharedRef<SWidget> Value) { return SNew(SHorizontalBox) + SHorizontalBox::Slot().FillWidth(1)[Text(Name, 17, Grey)] + SHorizontalBox::Slot().AutoWidth()[Value]; }
	static EVisibility Vis(bool b) { return b ? EVisibility::HitTestInvisible : EVisibility::Collapsed; }
	TSharedRef<SWidget> Btn(const FString& Label, TFunction<void()> Do, EBtn Look = EBtn::Normal, float Size = 20, TAttribute<bool> On = true) { return Button(Label, [this, Do] { Click(); Do(); }, Look, Size, On); }

	void Build()
	{
		TSharedRef<SVerticalBox> Right = SNew(SVerticalBox); auto R = [&Right](TSharedRef<SWidget> X) { Right->AddSlot().AutoHeight().Padding(0, 0, 0, 8)[X]; };
		R(Panel(SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[Pair(TEXT("Quota"), Live([](const FSLState& S) { return FString::Printf(TEXT("%d / %d"), S.Racked, S.Quota); }, 22))]
			+ SVerticalBox::Slot().AutoHeight()[Bar([](const FSLState& S) { return float(S.Racked) / FMath::Max(1, S.Quota); }, [](const FSLState& S) { return S.Racked >= S.Quota ? Green : Yellow; })]));
		R(Panel(Pair(TEXT("Write-Ups"), Live([](const FSLState& S) { return FString::Printf(TEXT("%d / 3"), S.WriteUps); }, 22, [](const FSLState& S) { return S.WriteUps >= 2 ? Red : S.WriteUps ? Yellow : Ink; }))));
		R(SNew(SBorder).BorderImage(Box(EBox::Alert)).Padding(FMargin(16, 8)).Visibility_Lambda([this] { return Vis(St() && St()->bEyeOpen); })[Text(TEXT("Watcher Eye Open"), 18)]);
		auto More = [this, &R](TSharedRef<SWidget> X) { X->SetVisibility(TAttribute<EVisibility>::CreateLambda([this] { return Vis(!InMini()); })); R(X); };      // away during a close-up: they covered the last test lamp
		More(Panel(SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[Pair(TEXT("Morale"), Live([](const FSLState& S) { return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(S.Morale)); }, 22))]
			+ SVerticalBox::Slot().AutoHeight()[Bar([](const FSLState& S) { return S.Morale / 100; }, [](const FSLState& S) { return S.Morale < 40 ? Red : S.Morale < 65 ? Yellow : Green; })]));
		More(Panel(Pair(TEXT("Defects"), Live([](const FSLState& S) { return FString::FromInt(S.Defects); }, 22, [](const FSLState& S) { return S.Defects > 5 ? Red : Ink; }))));
		R(SNew(SBorder).BorderImage(Box(EBox::AlertWarn)).Padding(FMargin(16, 8)).Visibility_Lambda([this] { return Vis(St() && St()->RushLeft > 0); })[Live([this](const FSLState& S) { return FString::Printf(TEXT("Rush: %d / %d  ·  %ds"), SLShift::RushDone(W()), S.RushNeed, FMath::CeilToInt(S.RushLeft)); }, 19)]);

		TSharedRef<SCanvas> Canvas = SNew(SCanvas).Visibility(EVisibility::HitTestInvisible);
		for (int32 k = 0; k < NumMarks; k++)
			Canvas->AddSlot().Position(TAttribute<FVector2D>::CreateLambda([this, k] { return Marks[k].Px - FVector2D(MarkSize(k) / 2, MarkSize(k)); })).Size(TAttribute<FVector2D>::CreateLambda([this, k] { return FVector2D(MarkSize(k)); }))
			[SNew(SBorder).Visibility_Lambda([this, k] { return Vis(Marks[k].bShow); }).BorderImage_Lambda([this, k] { return Box(Marks[k].bRed ? EBox::Alert : EBox::AlertWarn); }).HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(FMargin(0))[Text(TEXT("!"), 28)]];

		TSharedRef<SHorizontalBox> Top = SNew(SHorizontalBox); auto T = [&Top](TSharedRef<SWidget> X) { Top->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 34, 0)[X]; };
		T(Text(TEXT("Shift Lead"), 26, Yellow)); T(Live([](const FSLState& S) { return FString::Printf(TEXT("Shift %d"), S.Shift); }, 20)); T(Live([](const FSLState& S) { return SLShift::ClockText(S); }, 22));
		T(Live([](const FSLState& S) { return TEXT("Bank ") + (S.bCreator ? FString::Chr(TCHAR(0x221E)) : Dollars(S.Cash)); }, 20, [](const FSLState&) { return Green; }));
		T(Live([](const FSLState& S) { return S.bCreator ? FString(TEXT("Creator Mode")) : FString(); }, 18, [](const FSLState&) { return Yellow; }));
		Top->AddSlot().FillWidth(1)[SNullWidget::NullWidget];
		T(Live([this](const FSLState&) { return bFps ? FString::Printf(TEXT("%d FPS"), FMath::RoundToInt(Fps)) : FString(); }, 17)); T(Live([this](const FSLState&) { return FString(Set.bMute ? TEXT("Sound Off (M)") : TEXT("Sound On (M)")); }, 17, [](const FSLState&) { return Grey; }));
		T(Text(TEXT("Panels (P)"), 17, Grey)); T(Text(TEXT("Menu (Esc)"), 17, Grey));

		auto Hud = [this] { return Vis(Running() && !Set.bHudHidden && Page == EPage::None); };
		SAssignNew(Root, SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		+ SOverlay::Slot()[Canvas]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(16, 72, 0, 0)[SNew(SBox).WidthOverride(430.f).Visibility_Lambda(Hud)[SAssignNew(AlertBox, SVerticalBox)]]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0, 72, 16, 0)[SNew(SBox).WidthOverride(300.f).Visibility_Lambda([this, Hud] { return bDrawer ? EVisibility::Collapsed : Hud(); })[Right]]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(SBox).WidthOverride(6.f).HeightOverride(6.f).Visibility_Lambda([this] { return Vis(Playing() && !bDrawer); })[SNew(SImage).Image(Box(EBox::White)).ColorAndOpacity(FSlateColor(FLinearColor(1, 1, 1, .75f)))]]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 90)
		[
			SNew(SVerticalBox).Visibility_Lambda([this] { return Vis(Playing()); })
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 8)[SNew(SBorder).BorderImage(Box(EBox::Hud)).Padding(FMargin(16, 8)).Visibility_Lambda([this] { return Vis(SLShift::Selected(W()) != ESLStation::Num); })[Live([this](const FSLState& S) { return Chosen(S); }, 18)]]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(SBorder).BorderImage(Box(EBox::Yellow)).Padding(FMargin(22, 10)).Visibility_Lambda([this] { return Vis(!SLShift::Prompt(W()).IsEmpty()); })[Live([this](const FSLState&) { return SLShift::Prompt(W()); }, 24, [](const FSLState&) { return FLinearColor(.01f, .01f, .01f); })]]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, 90, 0, 0)
		[
			SNew(SBox).WidthOverride(620.f).Visibility_Lambda([this] { return Vis(Running() && Page == EPage::None && SLShift::WriteUpCard(W()).bShow); })[SNew(SBorder).BorderImage(Box(EBox::WriteUp)).Padding(FMargin(26, 18))[SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Live([this](const FSLState&) { return FString::Printf(TEXT("Write-Up %d / 3"), SLShift::WriteUpCard(W()).Number); }, 32, [](const FSLState&) { return FLinearColor(.5f, .02f, .01f); })]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 8)[Wrapped([this] { return SLShift::WriteUpCard(W()).Line; }, 20)] + SVerticalBox::Slot().AutoHeight()[Wrapped([this] { return SLShift::WriteUpCard(W()).Reason; }, 18)]]]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Fill).Padding(0, 56, 0, 0)[SAssignNew(DrawerBox, SBox).Visibility(EVisibility::SelfHitTestInvisible).WidthOverride_Lambda([this] { return FOptionalSize(bDrawer ? 560.f : 0.f); })]
		+ SOverlay::Slot()[SAssignNew(PageBox, SBox).Visibility_Lambda([this] { return InMini() ? EVisibility::Collapsed : EVisibility::SelfHitTestInvisible; })]
		+ SOverlay::Slot().VAlign(VAlign_Top)[SNew(SBox).HeightOverride(56.f).Visibility(EVisibility::HitTestInvisible)[SNew(SBorder).BorderImage(Box(EBox::Bar)).VAlign(VAlign_Center).Padding(FMargin(22, 0))[Top]]];
		View()->AddViewportWidgetContent(Root.ToSharedRef(), 20);
	}
	TSharedRef<SWidget> Wrapped(TFunction<FString()> F, float Size) { return SNew(STextBlock).Font(Font(Size)).AutoWrapText(true).ColorAndOpacity(FSlateColor(FLinearColor(.02f, .02f, .02f))).Text_Lambda([F] { return Txt(F()); }); }
	FString Chosen(const FSLState& S) const
	{
		const ESLStation X = SLShift::Selected(W()); if (X >= ESLStation::Num) return FString(); const ESLMachState M = S.M[(int32)X].State;
		return SLShift::StationName(X) + (M == ESLMachState::Ok ? TEXT("  ·  Running") : M == ESLMachState::Drift ? TEXT("  ·  Out Of Calibration") : M == ESLMachState::Trip ? TEXT("  ·  Tripped") : TEXT("  ·  Down")) + TEXT("  ·  Walk Up And Press E");
	}

	// ---- the pages
	TSharedRef<SWidget> MakePage()
	{
		if (Page == EPage::None) return SNullWidget::NullWidget; float Wide = 560; TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
		auto Row = [&V](TSharedRef<SWidget> X, float Gap = 10) { V->AddSlot().AutoHeight().Padding(0, 0, 0, Gap)[X]; }; auto Title = [&Row](const FString& T) { Row(Text(T, 38, Yellow, true, false, true), 14); };
		const FSLState* S = St(); const int32 Shift = S ? S->Shift : 1, Cash = S ? S->Cash : 0; const bool bRun = Running(), bCreator = Set.bCreator; auto Back = [this] { Go(Home()); };
		switch (Page)
		{
		case EPage::Start:
			Wide = 680; Title(TEXT("Shift Lead")); Row(Text(TEXT("You Run The Night Shift At A 5-Gallon Water Plant. Keep The Line Moving From Empty Jugs To Full Racks, Fix What Breaks, Keep The Caps And Chemicals Topped Up, And Hit Your Quota Before 6:00 AM."), 20, Ink, false, true, true), 8);
			Row(Text(TEXT("Three Write-Ups In One Shift And You're Fired."), 18, Red, true, true, true), 16); if (bCreator) Row(Text(TEXT("Creator Mode: Free Upgrades, No Write-Ups, Nothing Saved"), 17, Yellow, true, true, true));
			Row(Btn(FString::Printf(TEXT("Start Game  ·  Shift %d"), Shift), [this] { ClockIn(); }, EBtn::Go, 28), 14); Menu(Row); break;
		case EPage::Pause:
			Title(TEXT("Paused")); Row(Text(FString::Printf(TEXT("Shift %d  ·  %s"), Shift, S ? *SLShift::ClockText(*S) : TEXT("")), 20, Grey, true, false, true), 16);
			Row(Btn(TEXT("Resume"), [this] { Resume(); }, EBtn::Go, 24)); Menu(Row); Row(Text(TEXT("Esc To Resume"), 16, Grey, false, false, true), 0); break;
		case EPage::Controls: Wide = 1240; Title(TEXT("Controls")); Row(MakeControls(), 14); Row(Btn(TEXT("Back"), Back, EBtn::Go, 22)); break;
		case EPage::Settings: Wide = 1000; Title(TEXT("Settings")); MakeSettings(Row); Row(Btn(TEXT("Back"), Back, EBtn::Go, 22)); break;
		case EPage::Saves:
			Wide = 860; Title(TEXT("Save / Load")); Row(Text(FString::Printf(TEXT("You're On Shift %d With %s. Loading A Save Puts You At The Beginning Of Its Shift."), Shift, *Dollars(Cash)), 18, Ink, false, true));
			if (bRun) Row(Text(TEXT("Saving And Loading Work Between Shifts, Not While The Line Is Running."), 18, Yellow, true, true)); if (bCreator) Row(Text(TEXT("Saving Is Off In Creator Mode."), 18, Yellow));
			for (int32 k = 0; k < 3; k++)
			{
				const FSLCareer C = SLShift::SlotInfo(W(), k); const bool bFull = C.Saved.GetTicks() != 0; const FString What = bFull ? FString::Printf(TEXT("Shift %d  ·  %s  ·  %s"), C.Shift, *Dollars(C.Cash), *C.Saved.ToString(TEXT("%Y-%m-%d %H:%M"))) : FString(TEXT("Empty"));
				Row(Panel(SNew(SHorizontalBox) + SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Text(FString::Printf(TEXT("Slot %d"), k + 1), 20)] + SVerticalBox::Slot().AutoHeight()[Text(What, 17, Grey, false)]]
					+ SHorizontalBox::Slot().AutoWidth().Padding(8, 0)[Btn(TEXT("Save"), [this, k] { SLShift::SaveToSlot(W(), k); bDirty = true; }, EBtn::Normal, 18, !bRun && !bCreator)]
					+ SHorizontalBox::Slot().AutoWidth()[Btn(TEXT("Load"), [this, k] { if (SLShift::LoadFromSlot(W(), k)) Go(EPage::Start); }, EBtn::Normal, 18, bFull && !bRun)]));
			}
			Row(Btn(TEXT("Back"), Back, EBtn::Go, 22)); break;
		case EPage::NewGame:
			Wide = 680; Title(TEXT("New Game?")); Row(Text(FString::Printf(TEXT("Are You Sure? This Wipes Your Career (Shift %d, %s And Your Upgrades) And Starts Over At Shift 1. Your Saves And Settings Stay."), Shift, *Dollars(Cash)), 20, Ink, false, true, true), 16);
			if (bRun) Row(Text(TEXT("Finish This Shift First: A New Game Can Only Start Between Shifts."), 18, Yellow, true, true, true));
			Row(Btn(TEXT("Yes, Wipe It And Start Over"), [this] { SLShift::NewGame(W()); Go(EPage::Start); }, EBtn::Red, 22, !bRun)); Row(Btn(TEXT("Cancel"), Back, EBtn::Normal, 22)); break;
		case EPage::Credits:
			Wide = 760; Title(TEXT("Credits")); Row(Text(TEXT("Game"), 20, Yellow), 2); Row(Text(TEXT("Shift Lead, Made By Justin"), 18, Ink, false, true)); Row(Text(TEXT("Cars In The Parking Lot"), 20, Yellow), 2);
			Row(Text(TEXT("\"Generic Passenger Car Pack\" By Comrade1280, Licensed CC BY 4.0 (creativecommons.org/licenses/by/4.0), Changed: Scaled Up, And The Car You Arrive In Has A Door That Opens And A Cabin."), 18, Ink, false, true));
			Row(Text(TEXT("Worker Animations"), 20, Yellow), 2); Row(Text(TEXT("Mixamo"), 18, Ink, false, true), 16); Row(Btn(TEXT("Back"), Back, EBtn::Go, 22)); break;
		case EPage::Quit:
			Wide = 680; Title(TEXT("Quit Now?")); Row(Text(TEXT("This Shift Will Not Be Saved."), 20, Ink, false, true, true), 16);
			Row(Btn(TEXT("Quit"), [this] { Leave(); }, EBtn::Red, 22)); Row(Btn(TEXT("Keep Playing"), [this] { if (Running()) Resume(); else Go(Home()); }, EBtn::Go, 22)); break;
		default: Wide = 1560; MakeReport(Row); break;
		}
		return SNew(SBorder).BorderImage(Box(EBox::Dim)).HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(FMargin(0, 66, 0, 10))
			[SNew(SBox).WidthOverride(Wide).MaxDesiredHeight(990.f)[SNew(SBorder).BorderImage(Box(EBox::Card)).Padding(FMargin(34, 26))[SNew(SScrollBox) + SScrollBox::Slot()[V]]]];
	}
	using FRow = TFunctionRef<void(TSharedRef<SWidget>, float)>;
	void Menu(FRow Row)
	{
		Row(Btn(TEXT("Save / Load Game"), [this] { Go(EPage::Saves); }), 10); Row(Btn(TEXT("Controls"), [this] { Go(EPage::Controls); }), 10); Row(Btn(TEXT("Settings"), [this] { Go(EPage::Settings); }), 10);
		Row(Btn(TEXT("New Game"), [this] { Go(EPage::NewGame); }), 10); Row(Btn(TEXT("Credits"), [this] { Go(EPage::Credits); }), 10); Row(Btn(TEXT("Quit Game"), [this] { AskQuit(); }), 10);
	}
	TSharedRef<SWidget> MakeControls()
	{
		struct FOne { const TCHAR* K; const TCHAR* T; }; struct FPart { const TCHAR* H; TArray<FOne> R; };
		const TArray<FPart> Parts = {
			{ TEXT("Moving"), { { TEXT("W A S D"), TEXT("Walk") }, { TEXT("Shift"), TEXT("Sprint (Hold)") }, { TEXT("Space"), TEXT("Jump, Or Vault A Belt You Sprint At") }, { TEXT("Mouse"), TEXT("Look Around") }, { TEXT("Scroll"), TEXT("Zoom The Camera") }, { TEXT("V"), TEXT("First / Third Person") } } },
			{ TEXT("Working"), { { TEXT("E"), TEXT("Use What You Stand Next To") }, { TEXT("Click"), TEXT("Inspect A Machine, Or Grab A Bad Jug") }, { TEXT("Stairs"), TEXT("The Yellow Stairs Go Over The Belt") } } },
			{ TEXT("In A Close-Up"), { { TEXT("Click / 1-9"), TEXT("Fix What's Wrong") }, { TEXT("Drag / Arrows"), TEXT("Turn The View (Robots)") }, { TEXT("Enter"), TEXT("Restart, Or Done") }, { TEXT("Esc / W A S D"), TEXT("Leave (The Machine Stays Down)") } } },
			{ TEXT("Menus And Sound"), { { TEXT("Esc"), TEXT("Pause Menu") }, { TEXT("P"), TEXT("Panels: Line Speed, Pep Talk, Chaos, Radio Log") }, { TEXT("M"), TEXT("Mute") }, { TEXT("H"), TEXT("Show / Hide The Boxes") }, { TEXT("F"), TEXT("FPS Counter") } } },
			{ TEXT("On The Floor"), { { TEXT("Red !"), TEXT("Down: Walk Up, Press E") }, { TEXT("Amber !"), TEXT("Needs You Soon") }, { TEXT("Watcher Eye"), TEXT("Hopping Belts, Machines Left Down, Full Bins And Spilled Jugs Get You A Write-Up") }, { TEXT("Write-Ups"), TEXT("3 In One Shift And You're Fired") } } } };
		TSharedRef<SVerticalBox> A = SNew(SVerticalBox), B = SNew(SVerticalBox);
		for (int32 k = 0; k < Parts.Num(); k++)
		{
			TSharedRef<SVerticalBox> C = k < 3 ? A : B; C->AddSlot().AutoHeight().Padding(0, 8, 0, 6)[Text(Parts[k].H, 22, Yellow)];
			for (const FOne& O : Parts[k].R) C->AddSlot().AutoHeight().Padding(0, 0, 20, 6)[SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top)[SNew(SBox).WidthOverride(170.f)[SNew(SBorder).BorderImage(Box(EBox::Key)).HAlign(HAlign_Center).Padding(FMargin(8, 3))[Text(O.K, 16)]]] + SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center).Padding(12, 0, 0, 0)[Text(O.T, 17, Ink, false, true)]];
		}
		return SNew(SHorizontalBox) + SHorizontalBox::Slot().FillWidth(1)[A] + SHorizontalBox::Slot().FillWidth(1)[B];
	}
	TSharedRef<SWidget> SliderRow(const FString& Name, float Min, float Max, TFunction<float()> Get, TFunction<void(float)> Put, TFunction<FString()> Say)      // works at once, saved when the handle is let go
	{
		return SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(300.f)[Text(Name, 19)]]
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[SNew(SSlider).MinValue(Min).MaxValue(Max).IsFocusable(false).SliderBarColor(FSlateColor(Grey)).SliderHandleColor(FSlateColor(Yellow)).Value_Lambda([Get] { return Get(); }).OnValueChanged_Lambda([this, Put](float X) { Put(X); SLShift::SetSettings(W(), Draft, false); Set = SLShift::Settings(W()); }).OnMouseCaptureEnd_Lambda([this] { Save(Draft); })]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(80.f).HAlign(HAlign_Right)[SNew(STextBlock).Font(Font(19)).Text_Lambda([Say] { return Txt(Say()); })]];
	}
	TSharedRef<SWidget> Choice(const FString& Name, const TArray<FString>& Names, int32 Now, TFunction<void(int32)> Pick, bool bOn = true)
	{
		TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(300.f)[Text(Name, 19)]];
		for (int32 k = 0; k < Names.Num(); k++) H->AddSlot().FillWidth(1).Padding(0, 0, 6, 0)[Btn(Names[k], [this, Pick, k] { Pick(k); bDirty = true; }, k == Now ? EBtn::On : EBtn::Normal, 17, bOn)];
		return H;
	}
	void MakeSettings(FRow Row)
	{
		auto Pct = [](float V) { return FString::FromInt(FMath::RoundToInt(V * 100)); };
		Row(SliderRow(TEXT("Music Volume"), 0, 1, [this] { return Draft.Music; }, [this](float X) { Draft.Music = X; }, [this, Pct] { return Pct(Draft.Music); }), 12); Row(SliderRow(TEXT("Sound Effects"), 0, 1, [this] { return Draft.Effects; }, [this](float X) { Draft.Effects = X; }, [this, Pct] { return Pct(Draft.Effects); }), 12);
		Row(SliderRow(TEXT("Mouse Sensitivity"), 0, 1, [this] { return (Draft.Sensitivity - .05f) / 1.95f; }, [this](float X) { Draft.Sensitivity = .05f + 1.95f * X; }, [this] { return FString::Printf(TEXT("%.2f"), (Draft.Sensitivity - .05f) / 1.95f); }), 12);
		Row(SliderRow(TEXT("First-Person View (FOV)"), 50, 120, [this] { return Draft.Fov; }, [this](float X) { Draft.Fov = FMath::RoundToFloat(X); }, [this] { return FString::FromInt(FMath::RoundToInt(Draft.Fov)); }), 12);
		static const TCHAR* Lv[] = { TEXT(""), TEXT("Low"), TEXT("Medium"), TEXT("High") };
		Row(Choice(TEXT("Graphics Quality"), { Draft.Graphics == 0 ? FString::Printf(TEXT("Auto (%s)"), Lv[AutoLevel]) : FString(TEXT("Auto")), TEXT("Low"), TEXT("Medium"), TEXT("High") }, Draft.Graphics, [this](int32 k) { Draft.Graphics = k; Save(Draft); if (k) Quality(k); else { AutoLevel = 3; AutoSize = 100; bAutoDone = false; AutoWarm = AutoT = 0; AutoN = 0; Quality(3); } }), 12);
		Row(Choice(TEXT("Camera"), { TEXT("Third Person"), TEXT("First Person") }, Draft.bFirstPerson ? 1 : 0, [this](int32 k) { Draft.bFirstPerson = k == 1; Save(Draft); }), 12);
		Row(Choice(TEXT("Creator Mode"), { TEXT("Off"), TEXT("On") }, Set.bCreator ? 1 : 0, [this](int32 k) { SLShift::SetCreator(W(), k == 1); Set = SLShift::Settings(W()); }, !Running()), 12);
		Row(Text(TEXT("Creator Mode: No Write-Ups, Free Upgrades, Nothing Saved. It Can Only Change Between Shifts. Settings Save By Themselves."), 16, Grey, false, true), 14);
	}
	void MakeReport(FRow Row)
	{
		const FSLResults& R = SLShift::Results(W()); const FLinearColor C = R.Grade == TEXT('S') || R.Grade == TEXT('A') ? Green : R.Grade == TEXT('B') || R.Grade == TEXT('C') ? Yellow : Red;
		TSharedRef<SVerticalBox> L = SNew(SVerticalBox), Shop = SNew(SVerticalBox); auto Add = [](TSharedRef<SVerticalBox> To, TSharedRef<SWidget> X, float Gap) { To->AddSlot().AutoHeight().Padding(0, 0, 0, Gap)[X]; };
		Add(L, Text(R.Title, 36, R.bFired || !R.bPassed ? Red : Green), 2); Add(L, Text(R.Text, 18, Ink, false, true), 10);
		for (const TPair<FString, FString>& P : R.Lines) Add(L, Pair(P.Key, Text(P.Value, 18)), 4);
		if (R.WriteUps.Num()) { Add(L, Text(TEXT("Write-Ups"), 20, Red), 2); for (const FString& X : R.WriteUps) Add(L, Text(X, 16, Ink, false, true), 3); }
		Add(Shop, Pair(TEXT("Shop"), Live([](const FSLState& S) { return TEXT("Bank ") + (S.bCreator ? FString(TEXT("Unlimited")) : Dollars(S.Cash)); }, 22, [](const FSLState&) { return Green; })), 10);
		TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(5)); int32 k = 0;
		for (const FSLShopItem& I : SLShift::Shop(W()))
		{
			const ESLUpgrade Id = I.Id; const FString Name = I.Max > 1 ? FString::Printf(TEXT("%s  %d\u00A0/\u00A0%d"), *I.Name, I.Level, I.Max) : I.Name;
			Grid->AddSlot(k % 2, k / 2)[SNew(SBorder).BorderImage(Box(EBox::Hud)).Padding(FMargin(14, 10))[SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Text(Name, 18, Ink, true, true)] + SVerticalBox::Slot().AutoHeight()[Text(I.Text, 15, Grey, false, true)]]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(10, 0, 0, 0)[Btn(I.Button, [this, Id] { SLShift::Buy(W(), Id); bDirty = true; }, I.bCanBuy ? EBtn::Go : EBtn::Normal, 17, I.bCanBuy)]]]; k++;
		}
		Add(Shop, Grid, 0);
		Row(SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 30, 0)[Text(FString::Chr(R.Grade), 130, C)] + SHorizontalBox::Slot().FillWidth(.8f).Padding(0, 0, 34, 0)[L] + SHorizontalBox::Slot().FillWidth(1.3f)[Shop], 16);
		Row(Btn(R.bFired ? FString::Printf(TEXT("Try Again  ·  Shift %d"), R.NextShift) : FString::Printf(TEXT("Clock In For Shift %d"), R.NextShift), [this] { ClockIn(); }, EBtn::Go, 26), 10);
		TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox); auto M = [this, &H](const TCHAR* N, EPage P) { H->AddSlot().FillWidth(1).Padding(4, 0)[Btn(N, [this, P] { Go(P); }, EBtn::Normal, 17)]; };
		M(TEXT("Save / Load Game"), EPage::Saves); M(TEXT("Controls"), EPage::Controls); M(TEXT("Settings"), EPage::Settings); M(TEXT("New Game"), EPage::NewGame); M(TEXT("Credits"), EPage::Credits); H->AddSlot().FillWidth(1).Padding(4, 0)[Btn(TEXT("Quit Game"), [this] { AskQuit(); }, EBtn::Normal, 17)]; Row(H, 0);
	}

	// ---- the Panels drawer
	TSharedRef<SWidget> MakeDrawer()
	{
		TSharedRef<SVerticalBox> V = SNew(SVerticalBox); auto Row = [&V](TSharedRef<SWidget> X, float Gap = 12) { V->AddSlot().AutoHeight().Padding(0, 0, 0, Gap)[X]; };
		const float Now = St() ? St()->Speed : 1; TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox); static const float Sp[] = { 1, 1.3f, 1.6f }; static const TCHAR* Sn[] = { TEXT("Normal"), TEXT("1.3x"), TEXT("1.6x") };
		for (int32 k = 0; k < 3; k++) H->AddSlot().FillWidth(1).Padding(0, 0, 6, 0)[Btn(Sn[k], [this, k] { SLShift::SetLineSpeed(W(), Sp[k]); bDirty = true; }, FMath::IsNearlyEqual(Now, Sp[k], .05f) ? EBtn::On : EBtn::Normal, 18)];
		Row(Text(TEXT("Line Speed"), 22, Yellow), 6); Row(H);
		Row(SNew(SOverlay) + SOverlay::Slot()[Btn(TEXT(" "), [this] { SLShift::PepTalk(W()); }, EBtn::Normal, 19, TAttribute<bool>::CreateLambda([this] { return SLShift::PepTalkLeft(W()) <= 0; }))]
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(SBox).Visibility(EVisibility::HitTestInvisible)[Live([this](const FSLState&) { const float L = SLShift::PepTalkLeft(W()); return L > 0 ? FString::Printf(TEXT("Pep Talk In %ds"), FMath::CeilToInt(L)) : FString(TEXT("Pep Talk (+15 Morale)")); }, 19)]]);
		Row(Text(TEXT("Chaos"), 22, Yellow), 6); struct FC { const TCHAR* Id; const TCHAR* Name; }; static const FC Cs[] = { { TEXT("break"), TEXT("Break A Machine") }, { TEXT("rush"), TEXT("Rush Order") }, { TEXT("batch"), TEXT("Bad Batch") }, { TEXT("inspect"), TEXT("Surprise Inspection") }, { TEXT("pizza"), TEXT("Pizza Party") }, { TEXT("motor"), TEXT("Break A Motor") } };
		TSharedRef<SUniformGridPanel> G = SNew(SUniformGridPanel).SlotPadding(FMargin(3));
		for (int32 k = 0; k < 6; k++) { const FString Id = Cs[k].Id; G->AddSlot(k % 2, k / 2)[Btn(Cs[k].Name, [this, Id] { SLShift::Chaos(W(), Id); }, EBtn::Normal, 17)]; }
		Row(G); Row(Text(TEXT("Radio"), 22, Yellow), 6); V->AddSlot().FillHeight(1)[SAssignNew(LogBox, SScrollBox)];
		return SNew(SBorder).BorderImage(Box(EBox::Card)).Padding(FMargin(22, 18))[V];
	}
	void FillLog()                                        // newest first
	{
		if (!LogBox.IsValid()) return; const TArray<FString>& L = SLShift::Log(W()); const FString K = FString::Join(L, TEXT("|")) + TEXT("#"); if (K == LogKey) return; LogKey = K; LogBox->ClearChildren();
		for (int32 k = L.Num() - 1; k >= 0; k--) LogBox->AddSlot().Padding(0, 0, 0, 5)[Text(L[k], 16, k == L.Num() - 1 ? Ink : Grey, false, true)];
	}
};
SL_REGISTER(40, FSLScreensSystem)

bool FSLScreenKeys::HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) { return GScreens && GScreens->Key(E); }

FAutoConsoleCommandWithWorldAndArgs CmdScreen(TEXT("SL.Screen"), TEXT("Show a page: none start pause controls settings saves new credits report quit drawer hud"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!GScreens || GScreens->W() != W || !A.Num()) return; const FString K = A[0].ToLower(); FSLScreensSystem& G = *GScreens;
	if (K == TEXT("drawer")) { if (G.Playing()) { G.bDrawer = !G.bDrawer; G.bDirty = true; } return; }
	if (K == TEXT("none")) { if (G.Running()) G.Resume(); return; }
	if (K == TEXT("pause")) { if (G.Running()) G.PauseNow(); return; }
	static const TCHAR* N[] = { TEXT("none"), TEXT("start"), TEXT("pause"), TEXT("controls"), TEXT("settings"), TEXT("saves"), TEXT("new"), TEXT("credits"), TEXT("report"), TEXT("quit") };
	for (int32 k = 0; k < UE_ARRAY_COUNT(N); k++) if (K == N[k]) { if (G.Running()) SLShift::SetPaused(W, true); G.Go((EPage)k); }
}));
}

bool SLScreens::MenuOpen(const UObject* W) { return GScreens && W && GScreens->W() == W->GetWorld() && (GScreens->Page != EPage::None || GScreens->bDrawer); }
void SLScreens::RestoreInput(UWorld* World) { if (GScreens && GScreens->W() == World) GScreens->Input(true); else SLUi::SetInput(World, SLUi::EInput::Game); }

#else   // without the shift lane there is nothing to show; the close-ups still need these two
bool SLScreens::MenuOpen(const UObject*) { return false; }
void SLScreens::RestoreInput(UWorld* World) { SLUi::SetInput(World, SLUi::EInput::Game); }
#endif
