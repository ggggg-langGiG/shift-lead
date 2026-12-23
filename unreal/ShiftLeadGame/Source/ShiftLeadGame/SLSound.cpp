#include "SLSound.h"
#include "SLShared.h"
#include "Components/AudioComponent.h"
#include "Containers/Queue.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/StrongObjectPtr.h"
#include <atomic>
#if __has_include("SLShift.h")
#include "SLShift.h"
#define SL_SOUND_HAS_SHIFT 1
#else
#define SL_SOUND_HAS_SHIFT 0
#endif

namespace
{
constexpr int32 Rate = 48000;
constexpr float EffectsLevel = .55f;                      // the browser's SFX_LVL
constexpr float HumRun = .15f, HumIdle = .08f;            // the browser's hum at the open door, and heard from outside it
constexpr int32 MaxVoices = 8;

// ------------------------------------------------------------------------------------------------ making the sounds
enum EFilter { Low, High, Band };
struct FClip { FString Name; TArray<int16> Pcm; float Peak = 0; };
struct FBank { TArray<FClip> Clips; TArray<int16> Hum; float HumPeak = 0; double Ms = 0; int32 Find(const TCHAR* Name) const { return Clips.IndexOfByPredicate([Name](const FClip& C) { return C.Name == Name; }); } };

// The same filters as a browser's: Low and High take Q in decibels, Band takes it plain.
struct FBiquad
{
	double B0, B1, B2, A1, A2, X1 = 0, X2 = 0, Y1 = 0, Y2 = 0;
	FBiquad(EFilter Kind, double Hz, double Q)
	{
		const double Wo = 2 * UE_DOUBLE_PI * Hz / Rate, Co = FMath::Cos(Wo), Si = FMath::Sin(Wo), Al = Kind == Band ? Si / (2 * Q) : Si / (2 * FMath::Pow(10.0, Q / 20)), Ao = 1 + Al;
		if (Kind == Low) { B0 = (1 - Co) / 2; B1 = 1 - Co; B2 = B0; } else if (Kind == High) { B0 = (1 + Co) / 2; B1 = -(1 + Co); B2 = B0; } else { B0 = Al; B1 = 0; B2 = -Al; }
		B0 /= Ao; B1 /= Ao; B2 /= Ao; A1 = -2 * Co / Ao; A2 = (1 - Al) / Ao;
	}
	double Do(double X) { const double Y = B0 * X + B1 * X1 + B2 * X2 - A1 * Y1 - A2 * Y2; X2 = X1; X1 = X; Y2 = Y1; Y1 = Y; return Y; }
};
// a sine that turns by multiplication: far cheaper than calling Sin for every sample
struct FTurn
{
	double S, C, Ds, Dc;
	FTurn(double Hz, double StartSample = 0) { const double A = 2 * UE_DOUBLE_PI * Hz / Rate; S = FMath::Sin(A * StartSample); C = FMath::Cos(A * StartSample); Ds = FMath::Sin(A); Dc = FMath::Cos(A); }
	double Next() { const double Out = S, Ns = S * Dc + C * Ds; C = C * Dc - S * Ds; S = Ns; return Out; }
};

struct FBake
{
	FBank& Out; TArray<double> Buf; TArray<float> White; uint32 Seed = 2463534242u; FString Current;
	explicit FBake(FBank& InOut) : Out(InOut) { White.SetNumUninitialized(Rate * 2); for (float& V : White) V = float(Rand()); }
	double Rand() { Seed ^= Seed << 13; Seed ^= Seed >> 17; Seed ^= Seed << 5; return Seed / 4294967296.0 * 2 - 1; }
	static double Hz(double Midi) { return 440 * FMath::Pow(2.0, (Midi - 69) / 12); }
	double* Room(double At, double Len, int32& N) { const int32 From = FMath::RoundToInt32(At * Rate); N = FMath::RoundToInt32(Len * Rate); if (Buf.Num() < From + N) Buf.SetNumZeroed(From + N); return Buf.GetData() + From; }
	static double Fall(double From, double To, double Len) { return FMath::Pow(To / From, 1 / (Len * Rate)); }      // per sample
	// up to Peak in Rise seconds, then falling evenly in decibels to .001 at Len
	struct FEnv { double V = 0, Up, Down, Peak; int32 Turn, K = 0; FEnv(double P, double Rise, double Len) : Up(P / (Rise * Rate)), Down(Fall(P, .001, Len - Rise)), Peak(P), Turn(FMath::RoundToInt32(Rise * Rate)) {} double Next() { const double R = V; if (++K < Turn) V += Up; else if (K == Turn) V = Peak; else V *= Down; return R; } };

	static TArray<int16> Pcm16(const TArray<double>& In, float& OutPeak)
	{
		TArray<int16> P; P.SetNumUninitialized(In.Num()); OutPeak = 0;
		for (int32 k = 0; k < In.Num(); k++) { OutPeak = FMath::Max(OutPeak, float(FMath::Abs(In[k]))); P[k] = int16(FMath::RoundToInt32(FMath::Clamp(In[k], -1.0, 1.0) * 32767)); }
		return P;
	}
	void Flush()
	{
		if (Current.IsEmpty()) return; const int32 Fade = FMath::Min(Buf.Num(), Rate / 200);                // the last 5 ms go to nothing, so no click
		for (int32 k = 0; k < Fade; k++) Buf[Buf.Num() - 1 - k] *= double(k) / Fade;
		FClip& C = Out.Clips.AddDefaulted_GetRef(); C.Name = Current; C.Pcm = Pcm16(Buf, C.Peak); Buf.Reset(); Current.Empty();
	}
	void Clip(const char* Name) { Flush(); Current = FString(ANSI_TO_TCHAR(Name)); }

	void Bell(double At, double Midi, double Peak, double Len)                                                // two sines, the second one a little metal
	{
		int32 N; double* B = Room(At, Len + .1, N); FTurn A(Hz(Midi)), M(Hz(Midi) * 2.76); FEnv E(Peak, .008, Len); for (int32 k = 0; k < N; k++) B[k] += (A.Next() + .12 * M.Next()) * E.Next();
	}
	void Beep(double At, double Freq, double Peak)                                                            // a square wave, 0.13 s
	{
		int32 N; double* B = Room(At, .15, N); TArray<FTurn> H; for (int32 n = 1; n * Freq < 20000; n += 2) H.Emplace(n * Freq);
		for (int32 k = 0; k < N; k++) { double V = 0; for (int32 j = 0; j < H.Num(); j++) V += H[j].Next() / (2 * j + 1); const double T = double(k) / Rate; B[k] += V * 1.08 * Peak * (T < .01 ? T / .01 : T < .11 ? 1 : FMath::Max(0.0, (.13 - T) / .02)); }
	}
	void Buzz(double At, double Midi, double Peak, double Len)                                                // a saw wave through a low filter
	{
		int32 N; double* B = Room(At, Len + .05, N); TArray<FTurn> H; for (int32 n = 1; n * Hz(Midi) < 8000; n++) H.Emplace(n * Hz(Midi)); FBiquad F(Low, 900, 1); FEnv E(Peak, .01, Len);
		for (int32 k = 0; k < N; k++) { double V = 0; for (int32 j = 0; j < H.Num(); j++) V += H[j].Next() / ((j & 1) ? -(j + 1) : (j + 1)); B[k] += F.Do(V * .54) * E.Next(); }
	}
	void Hiss(double At, EFilter Kind, double Freq, double Q, double Peak, double Len, double From)           // filtered noise that dies away
	{
		int32 N; double* B = Room(At, Len + .05, N); FBiquad F(Kind, Freq, Q); double V = Peak; const double D = Fall(Peak, .0005, Len); const int32 Off = FMath::RoundToInt32(From * Rate);
		for (int32 k = 0; k < N; k++) { B[k] += F.Do(White[(Off + k) % White.Num()]) * V; if (V > .0005) V *= D; }
	}
	void Slide(double At, double Hz0, double Hz1, double Peak, double Len)                                    // a triangle wave gliding from one note to another
	{
		int32 N; double* B = Room(At, Len + .05, N); double V = Peak, P = .75, F = Hz0; const double D = Fall(Peak, .0005, Len), G = Fall(Hz0, Hz1, Len * .8); const int32 Stop = FMath::RoundToInt32(Len * .8 * Rate);
		for (int32 k = 0; k < N; k++) { B[k] += (4 * FMath::Abs(P - .5) - 1) * V; P += F / Rate; if (P >= 1) P -= 1; if (k < Stop) F *= G; if (V > .0005) V *= D; }
	}
	void Drone(double Len, double Cut, double Noise, double Chug, double ChugHz, double A60, double A120, double A180, double A94)   // whole turns in Len seconds, so it loops without a seam
	{
		const int32 N = FMath::RoundToInt32(Len * Rate), Warm = Rate / 2; TArray<double> W, B; W.SetNumUninitialized(N); B.SetNumUninitialized(N); for (double& X : W) X = Rand();
		FTurn T0(60, -Warm), T1(120, -Warm), T2(180, -Warm), T3(94, -Warm), L(ChugHz, -Warm); FBiquad F(Low, Cut, 1);
		for (int32 k = -Warm; k < N; k++) { const double V = F.Do(W[(k + N) % N] * (Noise + Chug * L.Next()) + A60 * T0.Next() + A120 * T1.Next() + A180 * T2.Next() + A94 * T3.Next()); if (k >= 0) B[k] = V * .5; }
		Out.Hum = Pcm16(B, Out.HumPeak);                                                                  // stored at half size, so its peaks fit
	}

	void All()
	{
		// check_sound.py reads the lines between the two marks and makes the same sounds from them: plain numbers only.
		// <recipes>
		Clip("unload"); Bell(0, 60, .35, 1.1); Bell(.16, 67, .35, 1.1);
		Clip("decap"); Bell(0, 62, .35, 1.1); Bell(.16, 69, .35, 1.1);
		Clip("sniff"); Bell(0, 64, .35, 1.1); Bell(.16, 71, .35, 1.1);
		Clip("leak"); Bell(0, 67, .35, 1.1); Bell(.16, 74, .35, 1.1);
		Clip("visual"); Bell(0, 69, .35, 1.1); Bell(.16, 76, .35, 1.1);
		Clip("fill"); Bell(0, 72, .35, 1.1); Bell(.16, 79, .35, 1.1);
		Clip("cap"); Bell(0, 74, .35, 1.1); Bell(.16, 81, .35, 1.1);
		Clip("reject"); Bell(0, 76, .35, 1.1); Bell(.16, 83, .35, 1.1);
		Clip("load"); Bell(0, 79, .35, 1.1); Bell(.16, 86, .35, 1.1);
		Clip("washer"); Bell(0, 57, .35, 1.1); Bell(.16, 64, .35, 1.1);
		Clip("motor"); Bell(0, 55, .35, 1.1); Bell(.16, 62, .35, 1.1);
		Clip("tank"); Beep(0, 1320, .12); Beep(.2, 1320, .12); Beep(.4, 1320, .12);
		Clip("writeup"); Buzz(0, 55, .22, .35); Buzz(.2, 52, .22, .35);
		Clip("good"); Bell(0, 84, .14, .5); Bell(.07, 88, .14, .5); Bell(.14, 91, .14, .5);
		Clip("bad"); Slide(0, 220, 220, .2, .2); Slide(.11, 174.6, 174.6, .2, .26);
		Clip("click"); Hiss(0, Band, 3200, 6, .2, .04, .3); Slide(.02, 900, 700, .06, .08);
		Clip("step1"); Hiss(0, Band, 1300, 1.1, .09, .07, .1);
		Clip("step2"); Hiss(0, Band, 1300, 1.1, .09, .07, .5);
		Clip("step3"); Hiss(0, Band, 1300, 1.1, .09, .07, .9);
		Clip("step4"); Hiss(0, Band, 1300, 1.1, .09, .07, 1.3);
		Drone(10, 900, .55, .12, 2.3, .3, .2, .06, .05);
		// </recipes>
		Flush();
	}
};

TSharedRef<const FBank> SharedBank()                      // made once, the first time a game world starts
{
	static TSharedPtr<const FBank> Kept;
	if (!Kept.IsValid()) { const double Start = FPlatformTime::Seconds(); TSharedRef<FBank> B = MakeShared<FBank>(); FBake(*B).All(); B->Ms = (FPlatformTime::Seconds() - Start) * 1000; Kept = B; }
	return Kept.ToSharedRef();
}
}

// ------------------------------------------------------------------------------------------------ mixing them (audio thread)
struct FSLMixer
{
	struct FVoice { int32 Clip = -1, Pos = 0; float Fade = 1; bool bGoing = false; uint32 Age = 0; };
	const TSharedRef<const FBank> Bank;
	TQueue<int32, EQueueMode::Spsc> Asked;                // clip numbers, from the game thread
	std::atomic<float> Effects{ 0 }, Hum{ 0 }, Peak{ 0 }; // what the two volumes should be; the loudest sample since last read
	std::atomic<int32> Voices{ 0 }; std::atomic<int64> Mixed{ 0 };
	FVoice V[MaxVoices + 4]; uint32 Ages = 0; float NowEffects = 0, NowHum = 0; int32 HumPos = 0;
	explicit FSLMixer(TSharedRef<const FBank> InBank) : Bank(InBank) {}

	void Start(int32 Clip)
	{
		int32 Busy = 0; FVoice *Free = nullptr, *Oldest = nullptr;
		for (FVoice& X : V) { if (X.Clip < 0) { if (!Free) Free = &X; } else if (!X.bGoing) { Busy++; if (!Oldest || X.Age < Oldest->Age) Oldest = &X; } }
		if (!Free) return; if (Busy >= MaxVoices && Oldest) Oldest->bGoing = true;                              // full: the oldest makes way, over 5 ms
		*Free = FVoice(); Free->Clip = Clip; Free->Age = ++Ages;
	}
	void Mix(int16* Out, int32 N)
	{
		int32 Clip; while (Asked.Dequeue(Clip)) if (Bank->Clips.IsValidIndex(Clip)) Start(Clip);
		const float ToEffects = Effects.load(), ToHum = Hum.load(), Ke = 1 - FMath::Exp(-1.f / (.05f * Rate)), Kh = 1 - FMath::Exp(-1.f / (.25f * Rate)); float Loud = 0;
		for (int32 k = 0; k < N; k++)
		{
			NowEffects += (ToEffects - NowEffects) * Ke; NowHum += (ToHum - NowHum) * Kh; float Sum = 0;
			for (FVoice& X : V)
			{
				if (X.Clip < 0) continue; const TArray<int16>& P = Bank->Clips[X.Clip].Pcm;
				if (X.bGoing) X.Fade -= 200.f / Rate; if (X.Pos >= P.Num() || X.Fade <= 0) { X = FVoice(); continue; }
				Sum += P[X.Pos++] * X.Fade;
			}
			if (Bank->Hum.Num()) { Sum += Bank->Hum[HumPos] * 2 * NowHum; if (++HumPos >= Bank->Hum.Num()) HumPos = 0; }
			Sum *= NowEffects / 32767; const float A = FMath::Abs(Sum); if (A > .8f) Sum = FMath::Sign(Sum) * (.8f + .2f * FMath::Tanh((A - .8f) / .2f));      // many at once: bends instead of cracking
			Loud = FMath::Max(Loud, FMath::Abs(Sum)); Out[k] = int16(Sum * 32767);
		}
		int32 Live = 0; for (const FVoice& X : V) Live += X.Clip >= 0; Voices = Live; if (Loud > Peak.load()) Peak = Loud; Mixed += N;
	}
};

USLSoundStream::USLSoundStream(const FObjectInitializer& Init) : Super(Init)
{
	NumChannels = 1; SetSampleRate(Rate); Duration = 10000; bLooping = true; bCanProcessAsync = true;   // 10000: the engine's "never ends"
	VirtualizationMode = EVirtualizationMode::PlayWhenSilent;                                                // muted is still playing: it comes back by itself
}
int32 USLSoundStream::OnGeneratePCMAudio(TArray<uint8>& OutAudio, int32 NumSamples)
{
	OutAudio.Reset(); OutAudio.AddZeroed(NumSamples * sizeof(int16)); if (Mixer.IsValid()) Mixer->Mix(reinterpret_cast<int16*>(OutAudio.GetData()), NumSamples); return NumSamples;
}

// ------------------------------------------------------------------------------------------------ the lane
namespace
{
int32 GSoundLog = 0;
class FSLSoundSystem;
FSLSoundSystem* GSound = nullptr;

class FSLSoundSystem : public ISLSystem
{
public:
	TWeakObjectPtr<UWorld> World; TSharedPtr<FSLMixer> Mixer; TStrongObjectPtr<USLSoundStream> Stream; TStrongObjectPtr<UAudioComponent> Player;
	FDelegateHandle Handle; bool Told[(int32)ESLStation::Num] = {}; TMap<int32, double> LastAt; TArray<int32> Line; float LineWait = 0, Retry = 0, HumTest = 0, Walked = 0, HumNow = -1; FVector Was = FVector::ZeroVector; int32 Foot = 0;

	virtual void Begin(UWorld& W) override
	{
		World = &W; GSound = this; Mixer = MakeShared<FSLMixer>(SharedBank()); Mixer->Effects = Gain(); Open();
		if (USLSim* Sim = W.GetSubsystem<USLSim>()) Handle = Sim->OnSound.AddRaw(this, &FSLSoundSystem::Heard);
		UE_LOG(LogTemp, Display, TEXT("SL Sound: %d Sounds And The Hum Made In %.1f Ms, Device %s"), Mixer->Bank->Clips.Num(), Mixer->Bank->Ms, Player.IsValid() ? TEXT("Yes") : TEXT("No"));
	}
	virtual void End() override
	{
		if (UWorld* W = World.Get()) if (USLSim* Sim = W->GetSubsystem<USLSim>()) Sim->OnSound.Remove(Handle);
		if (Player.IsValid()) Player->Stop(); Player.Reset(); Stream.Reset(); Mixer.Reset(); if (GSound == this) GSound = nullptr;
	}
	virtual void ResetShift(FSLState&) override { for (bool& b : Told) b = false; }
	virtual void Step(FSLState& S, float) override { for (int32 k = 0; k < (int32)ESLStation::Num; k++) if (S.M[k].State == ESLMachState::Ok) Told[k] = false; }

	void Open()                                           // one endless 2D sound; does nothing when the game runs without audio
	{
		UWorld* W = World.Get(); if (!W || !GEngine || !GEngine->UseSound()) return;
		if (!Stream.IsValid()) { Stream.Reset(NewObject<USLSoundStream>()); Stream->Mixer = Mixer; }
		if (!Player.IsValid()) Player.Reset(UGameplayStatics::CreateSound2D(W, Stream.Get(), 1, 1, 0, nullptr, false, false));
		if (Player.IsValid()) Player->Play();
	}
	float Gain() const
	{
		float E = .7f;
#if SL_SOUND_HAS_SHIFT
		if (UWorld* W = World.Get()) E = SLShift::Settings(W).Effects;
#endif
		return FMath::Square(FMath::Clamp(E, 0.f, 1.f)) * EffectsLevel;                                       // mute is not looked at: the screens already turn the whole game off
	}
	bool Play(int32 Clip, bool bAlways = false)
	{
		if (!Mixer.IsValid() || !Mixer->Bank->Clips.IsValidIndex(Clip)) return false;
		const double Now = FPlatformTime::Seconds(); double& Last = LastAt.FindOrAdd(Clip, -1.0); if (!bAlways && Now - Last < .12) return false; Last = Now;    // never the same one on top of itself
		if (Player.IsValid()) Mixer->Asked.Enqueue(Clip);                                                    // without a device nobody would ever empty the queue
		if (GSoundLog) UE_LOG(LogTemp, Display, TEXT("SL Sound: Play %s, Gain %.3f, Device %s"), *Mixer->Bank->Clips[Clip].Name, Gain(), Player.IsValid() ? TEXT("Yes") : TEXT("No"));
		return true;
	}
	void Say(const TCHAR* Name) { if (Mixer.IsValid()) Play(Mixer->Bank->Find(Name)); }
	void Heard(ESLSound K)
	{
		switch (K)
		{
		case ESLSound::MachineDown: Say(Which()); break;
		case ESLSound::MotorDown: Say(TEXT("motor")); break;
		case ESLSound::TankEmpty: Told[(int32)ESLStation::Chem] = true; Say(TEXT("tank")); break;
		case ESLSound::WriteUp: Say(TEXT("writeup")); break;
		case ESLSound::Good: Say(TEXT("good")); break;
		case ESLSound::Bad: Say(TEXT("bad")); break;
		case ESLSound::Click: Say(TEXT("click")); break;
		}
	}
	const TCHAR* Which()                                  // the signal does not say which machine: the first one down that has not rung yet
	{
		static const TCHAR* Names[] = { TEXT("unload"), TEXT("decap"), TEXT("sniff"), TEXT("leak"), TEXT("visual"), TEXT("washer"), TEXT("washer"), TEXT("washer"), TEXT("washer"), TEXT("fill"), TEXT("cap"), TEXT("reject"), TEXT("load") };
		static_assert(UE_ARRAY_COUNT(Names) == (int32)ESLStation::Num);
		UWorld* W = World.Get(); if (USLSim* Sim = W ? W->GetSubsystem<USLSim>() : nullptr) for (int32 k = 0; k < (int32)ESLStation::Num; k++) if (Sim->S.M[k].State != ESLMachState::Ok && !Told[k]) { Told[k] = true; return Names[k]; }
		return Names[0];
	}
	virtual void Draw(FSLState& S, float Dt) override
	{
		if (!Mixer.IsValid()) return; Mixer->Effects = Gain(); HumTest = FMath::Max(0.f, HumTest - Dt);
		const float H = HumTest > 0 ? HumRun : S.bRunning && S.bPaused ? 0.f : S.bRunning ? HumRun : HumIdle; Mixer->Hum = H;
		if (H != HumNow) { HumNow = H; if (GSoundLog) UE_LOG(LogTemp, Display, TEXT("SL Sound: Hum To %.2f"), H); }
		if ((Retry += Dt) > 2) { Retry = 0; if (!Player.IsValid() || !Player->IsPlaying()) Open(); }            // the engine dropped it (another device, say): start again
		Feet(S); if (Line.Num() && (LineWait -= Dt) <= 0) { LineWait = 1.6f; const int32 C = Line[0]; Line.RemoveAt(0); Play(C, true); }
	}
	void Feet(const FSLState& S)
	{
		UWorld* W = World.Get(); APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr; const ACharacter* Me = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr; const UCharacterMovementComponent* Mv = Me ? Me->GetCharacterMovement() : nullptr; if (!Mv) return;
		const FVector At = Me->GetActorLocation(); const float Moved = FVector::Dist2D(At, Was) / 100, Speed = Mv->Velocity.Size2D() / 100; Was = At;                                  // metres
		const float Stride = FMath::Max(1.21f, .95f + .185f * Speed);                                       // the browser's 1.21 m at a walk, longer when running
		if (S.bPaused || !Mv->IsMovingOnGround() || Speed < .8f || Moved > 2) { Walked = Stride / 2; return; }  // still, in the air, or put somewhere else
		if ((Walked += Moved) < Stride) return; Walked = FMath::Fmod(Walked, Stride);
		Foot = (Foot + FMath::RandRange(1, 3)) % 4; static const TCHAR* Names[] = { TEXT("step1"), TEXT("step2"), TEXT("step3"), TEXT("step4") }; Say(Names[Foot]);   // never the same one twice running
	}
};
SL_REGISTER(50, FSLSoundSystem)

#if !UE_BUILD_SHIPPING
FAutoConsoleVariableRef CVarSoundLog(TEXT("SL.SoundLog"), GSoundLog, TEXT("1: a log line for every sound played"));
FAutoConsoleCommandWithWorldAndArgs CmdSound(TEXT("SL.Sound"), TEXT("SL.Sound <name|all|hum|list>"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
{
	if (!GSound || GSound->World.Get() != W || !GSound->Mixer.IsValid()) { UE_LOG(LogTemp, Display, TEXT("SL Sound: Not Running")); return; }
	FSLMixer& M = *GSound->Mixer; const FString K = A.Num() ? A[0].ToLower() : FString(TEXT("list"));
	if (K == TEXT("list"))
	{
		for (const FClip& C : M.Bank->Clips) UE_LOG(LogTemp, Display, TEXT("SL Sound: %s, %.3f S, Peak %.3f"), *C.Name, float(C.Pcm.Num()) / Rate, C.Peak);
		UE_LOG(LogTemp, Display, TEXT("SL Sound: Hum Loop %.1f S, Now %.2f"), float(M.Bank->Hum.Num()) / Rate, M.Hum.load());
		UE_LOG(LogTemp, Display, TEXT("SL Sound: Device %s, Mixed %.1f S, Voices %d, Gain %.3f, Loudest Since Last List %.4f, Made In %.1f Ms"), GSound->Player.IsValid() && GSound->Player->IsPlaying() ? TEXT("Yes") : TEXT("No"), double(M.Mixed.load()) / Rate, M.Voices.load(), M.Effects.load(), M.Peak.exchange(0), M.Bank->Ms);
		return;
	}
	if (K == TEXT("all")) { GSound->Line.Reset(); for (int32 k = 0; k < M.Bank->Clips.Num(); k++) GSound->Line.Add(k); GSound->LineWait = 0; return; }
	if (K == TEXT("hum")) { GSound->HumTest = 4; return; }
	const int32 C = M.Bank->Find(*K); if (C < 0) { UE_LOG(LogTemp, Display, TEXT("SL Sound: No Sound Called %s"), *K); } else GSound->Play(C, true);
}));
#endif
}
