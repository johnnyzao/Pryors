#pragma once

#include "CoreMinimal.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Sound/SoundWave.h"

class USoundAttenuation;
enum class EPryorsSetting : uint8;

namespace PryorsSfx
{
    // Fixed gain before compression. The cues keep their relative
    // balance; the master limiter catches overlapping shots and collisions.
    inline constexpr float MasterGain=2.f;

    // Applies the player's linear 0-100 setting after the compressor and
    // master limiter on the active device.
    void ApplyMaster(UWorld* World,int32 Percent);
    // Applies the stored volume setting when no player has loaded it yet.
    void ApplyStoredMaster(UWorld* World);

    inline bool CanPlay(const UWorld* World)
    {
        return World && World->GetNetMode()!=NM_DedicatedServer && GEngine && GEngine->UseSound()
            && !FParse::Param(FCommandLine::Get(),TEXT("NoSound"));
    }

    void Route(USoundBase* Sound);
    int32 CategoryVolume(EPryorsSetting Setting);
    // Changes the level heard now. The settings file is written by PryorsSettings::Save.
    bool SetCategory(EPryorsSetting Setting,int32 Level);
    bool StepCategory(EPryorsSetting Setting,int32 Direction);

    // Direction of a sound in the world. Without it Unreal plays the sound centred, on stereo and surround alike.
    // The caller's gain carries the distance. Far also dulls the highs of shots beyond 40 m.
    USoundAttenuation* Direction(bool bFar=false);
    // Direction plus a level that follows the camera while the sound rings: full within Near, silent at Reach (cm).
    // Squared falls faster at first. For anything that rings long enough to walk away from. The caller's gain leaves the distance out.
    USoundAttenuation* Fading(float Near,float Reach,bool bSquared=false);

    FString WavePath(const TCHAR* Name);
    USoundWave* HitConfirmation(bool bHead,bool bArmorHit=false,bool bArmorBreak=false);
    void PlayHitConfirmation(const UObject* Owner,bool bHead,bool bArmorHit=false,bool bArmorBreak=false);

    inline USoundWave* Load(const TCHAR* Name)
    {
        const FString Path=WavePath(Name);
        auto* Wave=LoadObject<USoundWave>(nullptr,*Path,nullptr,LOAD_NoWarn);
        Route(Wave);
        return Wave;
    }

    // The stereo version of a sound that others also hear in the world. Only for 2D: placed in the world, Unreal folds it to mono.
    // Stereo files carry half the level, because the engine splits a mono sound in two halves. Gains are the same for both.
    FString OwnPath(const FString& Path);
    inline USoundWave* LoadOwn(const TCHAR* Name)
    {
        auto* Wave=LoadObject<USoundWave>(nullptr,*OwnPath(WavePath(Name)),nullptr,LOAD_NoWarn);
        Route(Wave);
        return Wave ? Wave : Load(Name);
    }
    // Whoever rides hears a running layer in stereo, everybody else hears the mono one at the vehicle.
    void SetInside(UAudioComponent* Layer,bool bInside);

    inline void PurchaseCue(const UObject* Owner)
    {
        if (!CanPlay(Owner->GetWorld())) return;
        if (auto* Cue=Load(TEXT("Purchase"))) UGameplayStatics::PlaySound2D(Owner,Cue,.28f);
    }

    // In the basement the bar and the Settings panel have quieter takes, fitted to its music. A match and My Base keep theirs.
    void SetBasement(bool bInside);
    // Plays one sound of the menu. The music steps back for the heavy ones.
    void PlayMenu(const UObject* Owner,const TCHAR* Name,float Gain,bool bTravelling=false);

    // Menu sounds (Tools/build_drum_audio.py). Shared by the menu, Settings, map and shops.
    enum class EMenu : uint8 { None, Move, Tab, Value, Latch, Back, Place, Fire, DeleteWarning, Count };
    void Menu(const UObject* Owner,EMenu Cue,bool bTravelling=false);
    void WarmMenu(UWorld* World);
    inline void MenuCue(const UObject* Owner,bool bConfirm) { Menu(Owner,bConfirm ? EMenu::Latch : EMenu::Move); }
}
