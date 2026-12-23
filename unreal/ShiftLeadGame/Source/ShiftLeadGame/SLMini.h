// Lane 4: the close-ups (mini-games). One framework, eight games: visual window, leak tester, filler, decapper, reject lane,
// both robot heads, washer dose, rack conveyor motor. Each is a small stage far below the map with its own camera and lights.
// The result goes out as one FSLFix in FSLState::Fixes. Lane 3's SLShift::OnOpenCloseUp opens them; nothing else has to.
#pragma once
#include "CoreMinimal.h"
#include "SLShared.h"

struct SHIFTLEADGAME_API SLMini
{
	// Station Num with Motor 0..2 is the motor job. False when there is no game for it, or one is open already.
	static bool Open(const UObject* W, ESLStation Station, int32 Motor = -1);
	static void Leave(const UObject* W);                  // like Esc: nothing applied, except chemical already poured
	static void Close(const UObject* W);                  // the same, without the fade
	static bool IsOpen(const UObject* W);                 // from the first frame of the fade in to the last of the fade out
	static bool Showing(const UObject* W);                // the stage is on screen (the info boxes drop their dark backs)
};

#if !UE_BUILD_SHIPPING
// Tests (lane 5), only reads: the pieces of the open close-up, where they are on the picture (0..1 from the top left) and which ones still want a click.
struct FSLMiniSpot { int32 Id = -1; bool bRight = false; int32 Hits = 0; FVector2D At{ 0, 0 }; };
FString SLMiniSpots(const UObject* W, TArray<FSLMiniSpot>& Out);
#endif
