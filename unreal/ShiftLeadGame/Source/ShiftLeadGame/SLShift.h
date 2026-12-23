// Lane 3: the shift. Clock, quota, random faults, morale, supplies, chaos, the watcher, pay, shop, save.
// STABLE for lane 4: everything a screen needs is in struct SLShift below. Every call is safe when the shift part is missing.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "SLShared.h"
#include "SLShift.generated.h"

// ---------- saved data (one SaveGame object, slot name "ShiftLead") ----------
USTRUCT()
struct FSLCareer
{
	GENERATED_BODY()
	UPROPERTY() int32 Shift = 1;
	UPROPERTY() int32 Cash = 0;
	UPROPERTY() TArray<int32> Up;                 // level of every ESLUpgrade, in that order
	UPROPERTY() FDateTime Saved = FDateTime(0);   // 0 = this save slot is empty
};

USTRUCT()
struct FSLSettings
{
	GENERATED_BODY()
	UPROPERTY() float Sensitivity = 1;            // multiplier .05 to 2 (a screen may show 0.00 to 1.00: (m - .05) / 1.95)
	UPROPERTY() float Fov = 70;                   // first person, VERTICAL degrees, 50 to 120
	UPROPERTY() int32 Graphics = 0;               // 0 Auto, 1 Low, 2 Medium, 3 High (lane 4 applies it)
	UPROPERTY() float Music = .7f;
	UPROPERTY() float Effects = .7f;
	UPROPERTY() bool bMute = false;
	UPROPERTY() bool bFirstPerson = false;        // the V key writes this
	UPROPERTY() bool bHudHidden = false;
	UPROPERTY() bool bCreator = false;            // set it with SLShift::SetCreator, not here
};

UCLASS()
class USLSave : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() FSLCareer Career;
	UPROPERTY() TArray<FSLCareer> Slots;          // 3 manual saves
	UPROPERTY() FSLSettings Settings;
};

// ---------- what the screens read ----------
struct FSLResults                                 // the end-of-shift card
{
	bool bValid = false, bFired = false, bPassed = false;
	int32 Shift = 1;                              // the shift just worked
	int32 NextShift = 1;                          // the shift the next clock-in starts
	TCHAR Grade = TEXT('F');                      // S A B C F; X when fired
	int32 Racked = 0, Quota = 0, Defects = 0, DefectBy[6] = {}, Rejected = 0, WindowTrips = 0, Breakdowns = 0;
	int32 Spilled = 0, WrongPulls = 0, Fixed = 0, MotorsFixed = 0, RacksShipped = 0;
	int32 RushBonus = 0, Pay = 0, Bank = 0;       // Pay includes RushBonus; Bank is after pay
	TArray<FString> WriteUps;
	FString Title;                                // "Shift Complete", "Missed Quota", "You're Fired"
	FString Text;                                 // one line under the card
	TArray<TPair<FString, FString>> Lines;        // every report line, ready to print: label, value
};

struct FSLShopItem
{
	ESLUpgrade Id = ESLUpgrade::Num;
	FString Name, Text;
	int32 Level = 0, Max = 0, Price = 0;
	bool bCanBuy = false;
	FString Button;                               // "$120", "Free", "Maxed", "Bought", "Coming Later"
};

struct FSLWriteUpCard { bool bShow = false; int32 Number = 0; FString Reason, Line; };   // shown for 5.5 s

// A close-up has to open. Station is the machine; Motor is 0..2 for a rack conveyor motor (then Station is Num), else -1.
// Washer: Station is always Chem. Lane 4 binds this once, in its Begin.
DECLARE_DELEGATE_TwoParams(FSLOpenCloseUp, ESLStation /*Station*/, int32 /*Motor*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FSLShiftEnded, const FSLResults&);

struct SHIFTLEADGAME_API SLShift
{
	// --- lane 4: call this in your Begin. Without it the shift starts by itself after 1 second. ---
	static void ScreensReady(const UObject* W);
	static FSLOpenCloseUp& OnOpenCloseUp(const UObject* W);
	static FSLShiftEnded& OnShiftEnded(const UObject* W);
	// Call with true when a close-up opens and false when it closes: it writes FSLMachine::bCloseUp, stops the lead
	// walking, and stops that fault's 45 s clock. The shift itself keeps running.
	static void SetCloseUp(const UObject* W, ESLStation Station, int32 Motor, bool bOpen);
	static bool InCloseUp(const UObject* W);

	// --- shift ---
	static void StartShift(const UObject* W);              // also "clock in for the next shift"
	static void SetPaused(const UObject* W, bool bPaused);
	static const FSLResults& Results(const UObject* W);    // of the last shift; bValid false before the first
	static FString ClockText(const FSLState& S);           // "6:00 PM", in 15-minute steps
	static int32 QuotaFor(int32 Shift);

	// --- the panels drawer ---
	static void SetLineSpeed(const UObject* W, float Speed); // 1, 1.3 or 1.6; other numbers go to the nearest
	static bool PepTalk(const UObject* W);                 // +15 morale, false while cooling down
	static float PepTalkLeft(const UObject* W);            // seconds until the next one
	// "break", "rush", "batch", "inspect", "pizza", "motor". False when it could not happen now. Twitch calls this one too.
	static bool Chaos(const UObject* W, const FString& Kind);
	static const TArray<FString>& Log(const UObject* W);   // the last 40 radio lines, oldest first

	// --- for the HUD ---
	static FString Prompt(const UObject* W);               // "E Empty The Scrap-Cap Bin (72% Full)", empty when nothing is near
	static FSLWriteUpCard WriteUpCard(const UObject* W);
	static int32 BinPct(const FSLState& S, ESLStation Bin); // Decap = scrap caps, Sniff = its bin, Reject = the tote
	static int32 RushDone(const UObject* W);               // racked so far in this rush order (S.RushNeed is the goal)
	static ESLStation Selected(const UObject* W);          // the machine the lead clicked, Num for none
	static FString StationName(ESLStation Station);

	// --- shop ---
	static TArray<FSLShopItem> Shop(const UObject* W);
	static bool Buy(const UObject* W, ESLUpgrade Id);      // only between shifts

	// --- saves, all only between shifts except the settings ---
	static bool SaveToSlot(const UObject* W, int32 Slot);  // 0..2
	static bool LoadFromSlot(const UObject* W, int32 Slot);
	static FSLCareer SlotInfo(const UObject* W, int32 Slot);
	static void NewGame(const UObject* W);                 // shift 1, $0, no upgrades; settings and slots stay
	static void SetCreator(const UObject* W, bool bOn);
	static FSLSettings Settings(const UObject* W);
	static void SetSettings(const UObject* W, const FSLSettings& New, bool bWrite = true); // saves at once; bWrite false: only in use, not in the save file (a slider being dragged)

	// --- tests ---
	// Every fault is fixed at once, supplies are kept up, no chance events: the spec's 320-racked check. Console: SL.AutoFix 1
	static void SetAutoFix(const UObject* W, bool bOn);

	// --- used by SLPlayer.cpp ---
	static void WriteUp(const UObject* W, const FString& Reason);
	static void OpenCloseUp(const UObject* W, ESLStation Station, int32 Motor);
	static void HoppedBelt(const UObject* W);              // the watcher may have seen it
	static bool HasScreens(const UObject* W);
	static void SetPlayerText(const UObject* W, const FString& Prompt, ESLStation Selected);
};
