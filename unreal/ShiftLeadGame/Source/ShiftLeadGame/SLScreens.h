// Lane 4: every screen of the game (on-screen info, start, pause, report, shop, Panels drawer) and the look they share.
// Sizes are for a 1920 x 1080 picture. The engine's own interface scale shrinks or grows them (1280 x 720 gives 0.67).
#pragma once
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Misc/Attribute.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SWidget.h"

class STextBlock;

namespace SLUi
{
	enum class EBtn : uint8 { Normal, Go, Red, On };
	enum class EBox : uint8 { Hud, Card, Bar, Black, Yellow, Key, Alert, AlertWarn, AlertOk, WriteUp, Dim, White, Clear };
	enum class EInput : uint8 { Game, Menu, Both };       // Game: mouse looks. Menu: mouse pointer, keys stay out of the game. Both: pointer, keys still walk

	const FLinearColor Ink = FLinearColor(FColor(238, 240, 242)), Grey = FLinearColor(FColor(154, 163, 173)), Yellow = FLinearColor(FColor(255, 194, 26));
	const FLinearColor Red = FLinearColor(FColor(255, 74, 61)), Green = FLinearColor(FColor(61, 220, 132)), Blue = FLinearColor(FColor(74, 168, 255));

	FString Caps(const FString& In);                      // Every Word Starts With A Capital Letter
	FText Txt(const FString& In);                         // the same, as screen text
	FSlateFontInfo Font(float Size, bool bBold = true);
	const FSlateBrush* Box(EBox Kind);
	TSharedRef<STextBlock> Text(const FString& In, float Size, FLinearColor Colour = Ink, bool bBold = true, bool bWrap = false, bool bCentre = false);
	TSharedRef<SWidget> Button(const FString& Label, TFunction<void()> Do, EBtn Look = EBtn::Normal, float Size = 18, TAttribute<bool> Enabled = true);
	void SetInput(UWorld* World, EInput Mode);
}

struct SHIFTLEADGAME_API SLScreens
{
	static bool MenuOpen(const UObject* W);               // a card, the pause menu or the drawer is up
	static void RestoreInput(UWorld* World);              // after a close-up: back to whatever the screens need now
};
