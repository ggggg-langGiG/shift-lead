// Lane 2, moving parts: claws, heads, pushers, belts, lamps, fans, cap feed. The watcher eye is lane 3's. Drawing only: no rules live here.
// It reads lane 1's phases from SLLine.h when that file is there; without it those machines stand at rest.
#pragma once
#include "SLRobots.h"

namespace SLMoving
{
	// How many of the pieces it wanted were found in the map (console: SL.Pieces prints the missing ones).
	struct FFound { int32 Found = 0, Wanted = 0; TArray<FString> Missing; };
	SHIFTLEADGAME_API const FFound& Found();
}
