// The sound lane: plays USLSim::OnSound, the plant hum and the lead's footsteps. Every sound is made in code (SLSound.cpp).
// One endless stream mixes them all, so nothing can stack up or be left hanging in the engine.
#pragma once
#include "CoreMinimal.h"
#include "Sound/SoundWaveProcedural.h"
#include "Templates/SharedPointer.h"
#include "SLSound.generated.h"

struct FSLMixer;

UCLASS(Transient)
class USLSoundStream : public USoundWaveProcedural
{
	GENERATED_BODY()
public:
	USLSoundStream(const FObjectInitializer& Init);
	virtual int32 OnGeneratePCMAudio(TArray<uint8>& OutAudio, int32 NumSamples) override;   // called on an audio thread
	TSharedPtr<FSLMixer> Mixer;                            // set once, before it plays
};
