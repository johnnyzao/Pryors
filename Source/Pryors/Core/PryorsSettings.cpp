#include "PryorsSettings.h"
#include "PryorsBout.h"
#include "PryorsMinimap.h"
#include "PryorsArena.h"
#include "PryorsTide.h"
#include "PryorsLegacy.h"
#include "UObject/CoreRedirects.h"
#include "PryorsDumpster.h"
#include "PryorsOnline.h"
#include "PryorsVoiceComponent.h"
#include "PryorsNametags.h"
#include "PryorsText.h"
#include "PryorsDisplay.h"
#include "PryorsVideo.h"
#include "PryorsHomeMode.h"
#include "PryorsLobbyMode.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsSettingsPanel.h"
#include "PryorsSettingsWidget.h"
#include "PryorsSettingsWall.h"
#include "PryorsAdminMenu.h"
#include "PryorsPremiumStore.h"
#include "PryorsFlatMap.h"
#include "PryorsSCView.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsCar.h"
#include "PryorsBlock.h"
#include "PryorsChart.h"
#include "PryorsPaperMap.h"
#include "PryorsHeistMap.h"
#include "PryorsPings.h"
#include "Kismet/GameplayStatics.h"
#include "PryorsSfx.h"
#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GenericPlatform/ICursor.h"
#include "Null/NullPlatformApplicationMisc.h"
#include "GameFramework/PlayerInput.h"
#include "InputKeyEventArgs.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Paths.h"

namespace
{
    bool UseMatchSettingsConfig()
    {
#if !UE_BUILD_SHIPPING
        const TCHAR* CommandLine=FCommandLine::Get();
        FString TestFolder;
        if (FParse::Param(CommandLine,TEXT("PryorsWalkthrough")) &&
            !FParse::Param(CommandLine,TEXT("PryorsSettings")) &&
            !(FParse::Param(CommandLine,TEXT("IronTest")) && FParse::Value(CommandLine,TEXT("UserDir="),TestFolder))) return false;
#endif
        return GConfig && !GGameUserSettingsIni.IsEmpty();
    }

    void ApplyMasterVolume(UWorld& World,int32 Percent)
    {
        PryorsSfx::ApplyMaster(&World,Percent);
    }

    using PryorsSettings::EShoulderMode;

    EShoulderMode LoadShoulderMode()
    {
        using namespace PryorsSettings;
        if (!UseMatchSettingsConfig()) return EShoulderMode::Right;
        int32 Mode=INDEX_NONE;
        if (GConfig->GetInt(Section,ShoulderKey,Mode,GGameUserSettingsIni) &&
            Mode>=0 && Mode<ShoulderModeCount) return EShoulderMode(Mode);

        // Previous profiles stored 0=Automatic, 1=Right, 2=Left under ShoulderMode.
        int32 Legacy=INDEX_NONE;
        if (GConfig->GetInt(Section,TEXT("ShoulderMode"),Legacy,GGameUserSettingsIni) && Legacy==2)
            return EShoulderMode::Left;
        return EShoulderMode::Right;
    }

    EShoulderMode CycleShoulder(EShoulderMode Mode,int32 Direction)
    {
        const int32 Count=PryorsSettings::ShoulderModeCount;
        return EShoulderMode((int32(Mode)+Direction%Count+Count)%Count);
    }

    void SaveShoulderMode(EShoulderMode Mode)
    {
        using namespace PryorsSettings;
        if (!UseMatchSettingsConfig()) return;
        GConfig->SetInt(Section,ShoulderKey,int32(Mode),GGameUserSettingsIni);
        PryorsSettings::Commit();
    }

}

namespace
{
    using FStored=TMap<TPair<FString,FName>,FString>;
    FStored Known; // player values as this window last read or wrote them
    bool bProtected=false;

    FStored PlayerValues(const FConfigFile& File)
    {
        FStored Result;
        TArray<FString> Names;
        File.GetKeys(Names);
        for (const FString& Name : Names)
            if (const FConfigSection* Values=Name.StartsWith(TEXT("Pryors.")) ? File.FindSection(Name) : nullptr)
                for (FConfigSection::TConstIterator It(*Values);It;++It)
                    Result.Add({Name,It.Key()},It.Value().GetSavedValueForWriting());
        return Result;
    }

    // A test without its own -UserDir shares the player's file and must leave it alone.
    bool OwnsFile()
    {
        const TCHAR* Line=FCommandLine::Get();
        FString Folder;
        return FParse::Value(Line,TEXT("UserDir="),Folder) ||
            !(FApp::IsUnattended() || FParse::Param(Line,TEXT("RenderOffscreen")));
    }

    void PutValue(const TPair<FString,FName>& Key,const FString* Value)
    {
        const FString Name=Key.Value.ToString();
        if (Value) GConfig->SetString(*Key.Key,*Name,**Value,GGameUserSettingsIni);
        else GConfig->RemoveKey(*Key.Key,*Name,GGameUserSettingsIni);
    }

    // The game had another name until December 2026, and so had these sections. The first start copies them, before
    // anything reads a setting. The old ones stay in the file. Copies from before that date still exist: keep this.
    void AdoptOldSections()
    {
        const FString Previous=PryorsLegacy::Second()+TEXT(".");
        static constexpr TCHAR Mark[]=TEXT("Pryors.Adopted");
        FConfigFile* File=GConfig && !GGameUserSettingsIni.IsEmpty() ? GConfig->FindConfigFile(GGameUserSettingsIni) : nullptr;
        bool bDone=false;
        if (!File || (GConfig->GetBool(Mark,TEXT("Done"),bDone,GGameUserSettingsIni) && bDone)) return;
        TArray<FString> Names;
        File->GetKeys(Names);
        TArray<TTuple<FString,FString,FString>> Values;
        for (const FString& Name : Names)
            if (const FConfigSection* Old=Name.StartsWith(Previous) ? File->FindSection(Name) : nullptr)
                for (FConfigSection::TConstIterator It(*Old);It;++It)
                    Values.Emplace(TEXT("Pryors.")+Name.RightChop(Previous.Len()),It.Key().ToString(),It.Value().GetSavedValue());
        if (Values.IsEmpty()) return;
        int32 Copied=0;
        for (const auto& Value : Values)
        {
            FString Newer;
            if (GConfig->GetString(*Value.Get<0>(),*Value.Get<1>(),Newer,GGameUserSettingsIni)) continue;
            GConfig->SetString(*Value.Get<0>(),*Value.Get<1>(),*Value.Get<2>(),GGameUserSettingsIni);
            ++Copied;
        }
        GConfig->SetBool(Mark,TEXT("Done"),true,GGameUserSettingsIni);
        // Written now: Commit() would take values that are not on disk for values that another window removed.
        const bool bSaved=OwnsFile() && GConfig->Flush(false,GGameUserSettingsIni);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_ADOPTED values=%d copied=%d saved=%d"),Values.Num(),Copied,int32(bSaved));
    }
    FDelayedAutoRegisterHelper AdoptAtStart(EDelayedRegisterRunPhase::IniSystemReady,[](){ AdoptOldSections(); });

    // The workshop paint is a save game, and the file names the class that wrote it. Read the ones from before the change of name.
    FDelayedAutoRegisterHelper OldSaves(EDelayedRegisterRunPhase::ObjectSystemReady,[]()
    {
        FCoreRedirects::AddRedirectList({FCoreRedirect(ECoreRedirectFlags::Type_Package,TEXT("/Script/")+PryorsLegacy::Second(),TEXT("/Script/Pryors"))},TEXT("Pryors"));
    });

    // Servers skip the display subsystem but also save on exit.
    FDelayedAutoRegisterHelper ProtectAtStart(EDelayedRegisterRunPhase::EndOfEngineInit,[](){ PryorsSettings::Protect(); });
}

void PryorsSettings::Protect()
{
    if (bProtected || GIsEditor || !GConfig || GGameUserSettingsIni.IsEmpty()) return;
    FConfigFile* File=GConfig->FindConfigFile(GGameUserSettingsIni);
    if (!File) return;
    File->NoSave=true;
    Known=PlayerValues(*File);
    bProtected=true;
}

void PryorsSettings::Commit()
{
    if (!GConfig || GGameUserSettingsIni.IsEmpty()) return;
    Protect();
    if (!bProtected)
    {
        GConfig->Flush(false,GGameUserSettingsIni);
        return;
    }
    FConfigFile* File=GConfig->FindConfigFile(GGameUserSettingsIni);
    if (!File || !OwnsFile()) return;
    const FStored Mine=PlayerValues(*File);

    // Keep what another window saved in the meantime, except where this one changed the same value.
    FStored Merged;
    FConfigFile Disk;
    const FString Path=FConfigCacheIni::GetDestIniFilename(TEXT("GameUserSettings"),nullptr,*FPaths::GeneratedConfigDir());
    if (FPaths::FileExists(Path)) Disk.Read(Path);
    if (Disk.Num()>0)
    {
        const FStored Theirs=PlayerValues(Disk);
        TSet<TPair<FString,FName>> Keys;
        for (const auto& Entry : Mine) Keys.Add(Entry.Key);
        for (const auto& Entry : Theirs) Keys.Add(Entry.Key);
        const auto Same=[](const FString* A,const FString* B){ return A && B ? A->Equals(*B) : A==B; };
        for (const auto& Key : Keys)
        {
            const FString* Own=Mine.Find(Key);
            const FString* Other=Theirs.Find(Key);
            if (!Same(Own,Known.Find(Key)) || Same(Own,Other)) continue;
            Merged.Add(Key,Own ? *Own : FString());
            PutValue(Key,Other);
        }
    }
    File->NoSave=false;
    const bool bSaved=GConfig->Flush(false,GGameUserSettingsIni);
    File->NoSave=true;
    // This window keeps showing its own values, so a later save does not mistake them for a change.
    for (const auto& Entry : Merged) PutValue(Entry.Key,Mine.Find(Entry.Key));
    if (bSaved) Known=Mine;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_SETTINGS saved=%d merged=%d"),int32(bSaved),Merged.Num());
}

namespace
{
    struct FAimMultiplier
    {
        const TCHAR* Key;
        float Value=1.f;

        const float Maximum;

        float Clean(float Input) const
        {
            using namespace PryorsSettings;
            if (!FMath::IsFinite(Input)) return 1.f;
            return ScopeNotch*FMath::RoundToInt(FMath::Clamp(Input,ScopeLeast,Maximum)/ScopeNotch);
        }

        FAimMultiplier(const TCHAR* InKey,float InMaximum) : Key(InKey),Maximum(InMaximum)
        {
            if (UseMatchSettingsConfig()) GConfig->GetFloat(PryorsSettings::Section,Key,Value,GGameUserSettingsIni);
            Value=Clean(Value);
        }

        bool Set(float Input)
        {
            const float Next=Clean(Input);
            if (FMath::IsNearlyEqual(Next,Value,.001f)) return false;
            Value=Next;
            if (UseMatchSettingsConfig())
                GConfig->SetString(PryorsSettings::Section,Key,*FString::Printf(TEXT("%.2f"),Value),GGameUserSettingsIni);
            return true;
        }
    };

    FAimMultiplier& AimMultiplier(EPryorsSetting Setting)
    {
        static FAimMultiplier Ads(TEXT("AdsSensitivity"),PryorsSettings::AdsMost);
        static FAimMultiplier Scope(TEXT("ScopeSensitivity"),PryorsSettings::ScopeMost);
        return Setting==EPryorsSetting::AdsSensitivity ? Ads : Scope;
    }
}

float PryorsSettings::AdsSensitivity() { return AimMultiplier(EPryorsSetting::AdsSensitivity).Value; }
float PryorsSettings::ScopeSensitivity() { return AimMultiplier(EPryorsSetting::ScopeSensitivity).Value; }
bool PryorsSettings::SetScopeSensitivity(float Value) { return AimMultiplier(EPryorsSetting::ScopeSensitivity).Set(Value); }

void PryorsSettings::FValues::Load()
{
    if (UseMatchSettingsConfig())
    {
        GConfig->GetFloat(Section,PryorsSettings::Sensitivity,Sensitivity,GGameUserSettingsIni);
        GConfig->GetBool(Section,ConfirmDelete,bConfirmDelete,GGameUserSettingsIni);
        GConfig->GetBool(Section,Confirmation,bConfirm,GGameUserSettingsIni);
        GConfig->GetInt(Section,PryorsSettings::Volume,Volume,GGameUserSettingsIni);
        GConfig->GetBool(Section,AimToggle,bAimToggle,GGameUserSettingsIni);
        ShoulderMode=LoadShoulderMode();
        GConfig->GetBool(Section,PryorsSettings::AutoReload,bAutoReload,GGameUserSettingsIni);
    }
    Fov=PryorsSettings::FixedFov;
    Sensitivity=FMath::IsFinite(Sensitivity) ? FMath::Clamp(Sensitivity,MouseMin,MouseMax) : MouseDefault;
    Volume=FMath::Clamp(Volume,0,100);
}


namespace PryorsMinimap
{
    using E=EPryorsSetting;
    struct FOption
    {
        const TCHAR* Key;
        const TCHAR* Label;
        int32 Low, High, Step, Default;
        int32 Value=Default;
    };
    static FOption Options[]={
        {TEXT("MapRange"),TEXT("Visible distance"),150,800,25,450},
        {TEXT("MapSize"),TEXT("Minimap size"),75,150,5,100},
        {TEXT("MapOpacity"),TEXT("Minimap opacity"),20,100,5,90},
        {TEXT("MapRotation"),TEXT("Map rotation"),0,1,1,0},
        {TEXT("MapCenter"),TEXT("Centre player"),0,1,1,1},
        {TEXT("MapLocations"),TEXT("Location icons"),0,1,1,1},
        {TEXT("MapVisible"),TEXT("Show minimap"),0,1,1,1}
    };
    static_assert(UE_ARRAY_COUNT(Options)==int32(E::MapReset)-int32(E::MapRange));
    static bool Owns(E S) { return S>=E::MapRange && S<=E::MapReset; }
    static FOption& Option(E S)
    {
        static const bool Loaded=[] {
            if (PryorsSettings::UsesFile())
                for (auto& O:Options)
                {
                    int32 Saved=O.Default;
                    GConfig->GetInt(PryorsSettings::Section,O.Key,Saved,GGameUserSettingsIni);
                    O.Value=FMath::Clamp(Saved,O.Low,O.High);
                }
            return true;
        }();
        (void)Loaded;
        return Options[int32(S)-int32(E::MapRange)];
    }
    FOptions Read()
    {
        return {float(Option(E::MapRange).Value),Option(E::MapSize).Value*.01f,Option(E::MapOpacity).Value*.01f,
            Option(E::MapRotation).Value!=0,Option(E::MapCenter).Value!=0,Option(E::MapLocations).Value!=0,Option(E::MapVisible).Value!=0};
    }
    static bool Changed()
    {
        Option(E::MapRange);
        for (const auto& O:Options) if (O.Value!=O.Default) return true;
        return false;
    }
    static FString Text(E S)
    {
        if (S==E::MapReset) return Changed() ? TEXT("Reset") : TEXT("Default");
        const int32 V=Option(S).Value;
        if (S==E::MapRange) return FString::Printf(TEXT("%d m"),V);
        if (S<=E::MapOpacity) return FString::Printf(TEXT("%d%%"),V);
        if (S==E::MapRotation) return V ? TEXT("Follow character") : TEXT("North up");
        return V ? TEXT("On") : TEXT("Off");
    }
    static bool Change(E S,int32 Direction,float Position=-1.f)
    {
        const bool Store=PryorsSettings::UsesFile();
        const auto Set=[Store](FOption& O,int32 V){
            O.Value=V;
            if (Store) GConfig->SetInt(PryorsSettings::Section,O.Key,V,GGameUserSettingsIni);
        };
        if (S==E::MapReset)
        {
            if (!Changed()) return false;
            for (auto& O:Options) Set(O,O.Default);
        }
        else
        {
            auto& O=Option(S);
            const int32 Next=Position>=0 ? O.Low+O.Step*FMath::RoundToInt(Position*(O.High-O.Low)/O.Step) :
                S>E::MapRotation ? 1-O.Value : O.Value+Direction*O.Step;
            const int32 V=FMath::Clamp(Next,O.Low,O.High);
            if (V==O.Value) return false;
            Set(O,V);
        }
        if (Store) PryorsSettings::Commit();
        return true;
    }
}

const TCHAR* PryorsSettings::FValues::Label(EPryorsSetting Setting)
{
    if (Setting==EPryorsSetting::CustomCursor) return TEXT("Custom cursor");
    if (PryorsMinimap::Owns(Setting)) return Setting==EPryorsSetting::MapReset ? TEXT("Reset minimap") : PryorsMinimap::Option(Setting).Label;
    if (PryorsNametags::Owns(Setting)) return PryorsNametags::Label(Setting);
    if (Setting>=EPryorsSetting::VSync) return PryorsVideo::Label(Setting);
    switch (Setting)
    {
    case EPryorsSetting::Fov: return TEXT("Field of view");
    case EPryorsSetting::Sensitivity: return TEXT("Mouse sensitivity");
    case EPryorsSetting::AdsSensitivity: return TEXT("ADS sensitivity");
    case EPryorsSetting::ScopeSensitivity: return TEXT("Scope sensitivity");
    case EPryorsSetting::ConfirmDelete: return TEXT("Confirm item deletion");
    case EPryorsSetting::Confirmation: return TEXT("Confirmation sound");
    case EPryorsSetting::Volume: return TEXT("Master volume");
    case EPryorsSetting::Environment: return TEXT("Ambience");
    case EPryorsSetting::Weapons: return TEXT("Weapons");
    case EPryorsSetting::Impacts: return TEXT("Impacts");
    case EPryorsSetting::Eliminations: return TEXT("Eliminations");
    case EPryorsSetting::Effects: return TEXT("Other effects");
    case EPryorsSetting::Interface: return TEXT("Interface");
    case EPryorsSetting::Music: return TEXT("Music");
    case EPryorsSetting::AimBehavior: return TEXT("Aim mode");
    case EPryorsSetting::Shoulder: return TEXT("Shoulder");
    case EPryorsSetting::AutoReload: return TEXT("Auto reload");
    case EPryorsSetting::Resolution: return TEXT("Resolution");
    case EPryorsSetting::Borderless: return TEXT("Borderless fullscreen");
    case EPryorsSetting::Language: return TEXT("Language");
    case EPryorsSetting::DrivingCrosshair: return TEXT("Crosshair while driving");
    case EPryorsSetting::VisualSoundEffects: return TEXT("Visual sound effects");
    default: return TEXT("");
    }
}

bool PryorsSettings::FValues::Enabled(EPryorsSetting Setting) const
{
    if (Setting==EPryorsSetting::CustomCursor) return CustomCursor();
    if (PryorsMinimap::Owns(Setting)) return Setting==EPryorsSetting::MapReset ? !PryorsMinimap::Changed() : PryorsMinimap::Option(Setting).Value!=0;
    if (PryorsNametags::Owns(Setting)) return PryorsNametags::Enabled(Setting);
    if (Setting>=EPryorsSetting::VSync) return PryorsVideo::Enabled(Setting);
    if (Setting==EPryorsSetting::Borderless) return PryorsDisplay::Borderless();
    if (Setting==EPryorsSetting::AutoReload) return bAutoReload;
    if (Setting==EPryorsSetting::ConfirmDelete) return bConfirmDelete;
    if (Setting==EPryorsSetting::DrivingCrosshair) return DrivingCrosshair();
    if (Setting==EPryorsSetting::VisualSoundEffects) return VisualSoundEffects();
    return Setting==EPryorsSetting::Confirmation && bConfirm;
}

FString PryorsSettings::FValues::Text(EPryorsSetting Setting) const
{
    if (Setting==EPryorsSetting::CustomCursor) return CustomCursor() ? TEXT("On") : TEXT("Off");
    if (PryorsMinimap::Owns(Setting)) return PryorsMinimap::Text(Setting);
    if (PryorsNametags::Owns(Setting)) return PryorsNametags::Text(Setting);
    if (Setting>=EPryorsSetting::VSync) return PryorsVideo::Text(Setting);
    if (Setting>=EPryorsSetting::Environment && Setting<=EPryorsSetting::Music)
        return FString::Printf(TEXT("%d%%"),PryorsSfx::CategoryVolume(Setting));
    switch (Setting)
    {
    case EPryorsSetting::Resolution:
    {
        const FIntPoint Size=PryorsDisplay::Resolution();
        return FString::Printf(TEXT("%d × %d"),Size.X,Size.Y);
    }
    case EPryorsSetting::Fov: return FString::Printf(TEXT("%.0f°"),Fov);
    case EPryorsSetting::Sensitivity:
    case EPryorsSetting::AdsSensitivity:
    case EPryorsSetting::ScopeSensitivity:
    {
        const FString Value=FString::Printf(TEXT("%.2f"),Setting==EPryorsSetting::Sensitivity ? Sensitivity : AimMultiplier(Setting).Value);
        return PryorsText::Portuguese() ? Value.Replace(TEXT("."),TEXT(",")) : Value;
    }
    case EPryorsSetting::Language: return PryorsText::Name(PryorsText::Current());
    case EPryorsSetting::Volume: return FString::Printf(TEXT("%d%%"),Volume);
    case EPryorsSetting::AimBehavior: return bAimToggle ? TEXT("Toggle") : TEXT("Hold");
    case EPryorsSetting::Shoulder:
        return ShoulderMode==EShoulderMode::Left ? TEXT("Left") : TEXT("Right");
    case EPryorsSetting::VisualSoundEffects:
    {
        constexpr const TCHAR* Styles[]={TEXT("Off"),TEXT("Crosshair"),TEXT("Compass"),TEXT("Icons")};
        static_assert(UE_ARRAY_COUNT(Styles)==int32(ESoundStyle::Count));
        return Styles[int32(SoundStyle())];
    }
    default: return Enabled(Setting) ? TEXT("On") : TEXT("Off");
    }
}

bool PryorsSettings::FValues::AtLimit(EPryorsSetting Setting,int32 Direction) const
{
    if (Setting==EPryorsSetting::CustomCursor) return false;
    if (Setting>=EPryorsSetting::MapRange && Setting<=EPryorsSetting::MapOpacity) { const auto& O=PryorsMinimap::Option(Setting); return O.Value==(Direction<0 ? O.Low : O.High); }
    if (PryorsNametags::Owns(Setting)) return PryorsNametags::AtLimit(Setting,Direction);
    if (Setting>=EPryorsSetting::VSync) return PryorsVideo::AtLimit(Setting,Direction);
    if (Setting>=EPryorsSetting::Environment && Setting<=EPryorsSetting::Music)
        return PryorsSfx::CategoryVolume(Setting)==(Direction<0 ? 0 : 100);
    switch (Setting)
    {
    case EPryorsSetting::Resolution: return PryorsDisplay::AtLimit(Direction);
    case EPryorsSetting::Fov: return Direction<0 ? Fov<=82.f : Fov>=110.f;
    case EPryorsSetting::Sensitivity: return Direction<0 ? Sensitivity<=MouseMin+.0001f : Sensitivity>=MouseMax-.0001f;
    case EPryorsSetting::AdsSensitivity:
    case EPryorsSetting::ScopeSensitivity:
        return Direction<0 ? AimMultiplier(Setting).Value<=ScopeLeast+.001f : AimMultiplier(Setting).Value>=AimMultiplier(Setting).Maximum-.001f;
    case EPryorsSetting::Volume: return Direction<0 ? Volume<=0 : Volume>=100;
    default: return false;
    }
}

bool PryorsSettings::FValues::Range(EPryorsSetting Setting,int32& Index,int32& Last) const
{
    if (IsRange(Setting) || Setting==EPryorsSetting::CustomCursor) return false;
    if (PryorsMinimap::Owns(Setting))
    {
        if (Setting!=EPryorsSetting::MapRotation) return false;
        Index=PryorsMinimap::Option(Setting).Value;
        Last=1;
        return true;
    }
    if (PryorsNametags::Owns(Setting)) return PryorsNametags::Range(Setting,Index,Last);
    Last=1;
    switch (Setting)
    {
    case EPryorsSetting::AimBehavior: Index=int32(bAimToggle); return true;
    // From left to right, as on the screen.
    case EPryorsSetting::Shoulder: Index=ShoulderMode==EShoulderMode::Right ? 1 : 0; return true;
    case EPryorsSetting::Language: Index=int32(PryorsText::Portuguese()); return true;
    case EPryorsSetting::Resolution: PryorsDisplay::Range(Index,Last); return true;
    case EPryorsSetting::VisualSoundEffects: Index=int32(SoundStyle()); Last=int32(ESoundStyle::Count)-1; return true;
    default: break;
    }
    if (Setting<EPryorsSetting::VSync) return false;
    PryorsVideo::Range(Setting,Index,Last);
    return Last>1;
}

bool PryorsSettings::FValues::IsRange(EPryorsSetting Setting)
{
    return (Setting>=EPryorsSetting::MapRange && Setting<=EPryorsSetting::MapOpacity) || Setting==EPryorsSetting::Fov || Setting==EPryorsSetting::Sensitivity || Setting==EPryorsSetting::Volume ||
        Setting==EPryorsSetting::AdsSensitivity || Setting==EPryorsSetting::ScopeSensitivity ||
        (Setting>=EPryorsSetting::Environment && Setting<=EPryorsSetting::Music);
}

float PryorsSettings::FValues::Fraction(EPryorsSetting Setting) const
{
    if (Setting>=EPryorsSetting::MapRange && Setting<=EPryorsSetting::MapOpacity)
    {
        const auto& O=PryorsMinimap::Option(Setting);
        return float(O.Value-O.Low)/(O.High-O.Low);
    }
    switch (Setting)
    {
    case EPryorsSetting::Fov: return FMath::Clamp((Fov-82.f)/28.f,0.f,1.f);
    case EPryorsSetting::Sensitivity: return FMath::Clamp((Sensitivity-MouseMin)/(MouseMax-MouseMin),0.f,1.f);
    case EPryorsSetting::AdsSensitivity:
    case EPryorsSetting::ScopeSensitivity: {
        const auto& Multiplier=AimMultiplier(Setting);
        return (Multiplier.Value-ScopeLeast)/(Multiplier.Maximum-ScopeLeast);
    }
    case EPryorsSetting::Volume: return Volume*.01f;
    default: return PryorsSfx::CategoryVolume(Setting)*.01f;
    }
}

bool PryorsSettings::FValues::Slide(EPryorsSetting Setting,float Fraction,UWorld* World)
{
    if (!IsRange(Setting)) return false;
    if (PryorsMinimap::Owns(Setting)) return PryorsMinimap::Change(Setting,0,FMath::Clamp(Fraction,0.f,1.f));
    Fraction=FMath::Clamp(Fraction,0.f,1.f);
    const int32 Percent=FMath::RoundToInt(Fraction*100.f);
    if (Setting>=EPryorsSetting::Environment && Setting<=EPryorsSetting::Music) return PryorsSfx::SetCategory(Setting,Percent);
    const bool bStore=UseMatchSettingsConfig();
    if (Setting==EPryorsSetting::Volume)
    {
        if (Percent==Volume) return false;
        Volume=Percent;
        if (World) ApplyMasterVolume(*World,Volume);
        if (bStore) GConfig->SetInt(Section,PryorsSettings::Volume,Volume,GGameUserSettingsIni);
        return true;
    }
    if (Setting==EPryorsSetting::AdsSensitivity || Setting==EPryorsSetting::ScopeSensitivity)
    {
        auto& Multiplier=AimMultiplier(Setting);
        return Multiplier.Set(FMath::Lerp(ScopeLeast,Multiplier.Maximum,Fraction));
    }
    if (Setting!=EPryorsSetting::Sensitivity) return false;
    const float Next=.01f*(MouseMinStep+FMath::RoundToInt(Fraction*(MouseMaxStep-MouseMinStep)));
    if (FMath::IsNearlyEqual(Next,Sensitivity,.0001f)) return false;
    Sensitivity=Next;
    if (bStore) GConfig->SetString(Section,PryorsSettings::Sensitivity,*FString::SanitizeFloat(Sensitivity),GGameUserSettingsIni);
    return true;
}


namespace
{
    constexpr TCHAR SoundStyleKey[]=TEXT("VisualSoundStyle");
    PryorsSettings::ESoundStyle& SoundStyleValue()
    {
        using PryorsSettings::ESoundStyle;
        static ESoundStyle Value=[]
        {
            int32 Saved=0;
            if (UseMatchSettingsConfig() && !GConfig->GetInt(PryorsSettings::Section,SoundStyleKey,Saved,GGameUserSettingsIni))
            {
                // Whoever had the first version switched on keeps the arcs.
                bool bArcs=false;
                GConfig->GetBool(PryorsSettings::Section,TEXT("VisualSoundEffects"),bArcs,GGameUserSettingsIni);
                Saved=int32(bArcs);
            }
            return ESoundStyle(FMath::Clamp(Saved,0,int32(ESoundStyle::Count)-1));
        }();
        return Value;
    }

    constexpr TCHAR DrivingCrosshairKey[]=TEXT("DrivingCrosshair");
    bool& DrivingCrosshairValue()
    {
        static bool bValue=[]
        {
            bool bSaved=true;
            if (UseMatchSettingsConfig()) GConfig->GetBool(PryorsSettings::Section,DrivingCrosshairKey,bSaved,GGameUserSettingsIni);
            return bSaved;
        }();
        return bValue;
    }

    constexpr TCHAR CustomCursorKey[]=TEXT("CustomCursor");
    bool& CustomCursorValue()
    {
        static bool bValue=[]
        {
            bool bSaved=true;
            if (UseMatchSettingsConfig()) GConfig->GetBool(PryorsSettings::Section,CustomCursorKey,bSaved,GGameUserSettingsIni);
            return bSaved;
        }();
        return bValue;
    }
}

PryorsSettings::ESoundStyle PryorsSettings::SoundStyle() { return SoundStyleValue(); }

void PryorsSettings::SetSoundStyle(ESoundStyle Style)
{
    SoundStyleValue()=Style;
    if (UseMatchSettingsConfig()) GConfig->SetInt(Section,SoundStyleKey,int32(Style),GGameUserSettingsIni);
    Save();
}

bool PryorsSettings::DrivingCrosshair() { return DrivingCrosshairValue(); }

void PryorsSettings::SetDrivingCrosshair(bool bShow)
{
    DrivingCrosshairValue()=bShow;
    if (UseMatchSettingsConfig()) GConfig->SetBool(Section,DrivingCrosshairKey,bShow,GGameUserSettingsIni);
    Save();
}

bool PryorsSettings::CustomCursor() { return CustomCursorValue(); }

void PryorsSettings::ResetCustomCursor()
{
    if (!FSlateApplication::IsInitialized()) return;
    if (TSharedPtr<ICursor> PlatformCursor=FSlateApplication::Get().GetPlatformCursor())
    {
        for (const EMouseCursor::Type Shape : {EMouseCursor::Default,EMouseCursor::Hand,EMouseCursor::GrabHand,EMouseCursor::GrabHandClosed,EMouseCursor::TextEditBeam})
            PlatformCursor->SetTypeShape(Shape,nullptr);
    }
}

void PryorsSettings::ApplyCustomCursor()
{
    // Offscreen Slate can render frames but has no native cursor.
    if (!FApp::CanEverRender() || IsRunningDedicatedServer() || FNullPlatformApplicationMisc::IsUsingNullApplication()) return;
    UGameViewportClient* Viewport=GEngine ? GEngine->GameViewport : nullptr;
    if (!Viewport) return;
    if (CustomCursor())
    {
        Viewport->SetHardwareCursor(EMouseCursor::Default,FName(TEXT("Slate/Cursors/PryorsDefault")),FVector2D(5.f/32.f,5.f/32.f));
        Viewport->SetHardwareCursor(EMouseCursor::Hand,FName(TEXT("Slate/Cursors/PryorsHand")),FVector2D(12.f/32.f,4.f/32.f));
        Viewport->SetHardwareCursor(EMouseCursor::GrabHand,FName(TEXT("Slate/Cursors/PryorsHand")),FVector2D(12.f/32.f,4.f/32.f));
        Viewport->SetHardwareCursor(EMouseCursor::GrabHandClosed,FName(TEXT("Slate/Cursors/PryorsHand")),FVector2D(12.f/32.f,4.f/32.f));
        Viewport->SetHardwareCursor(EMouseCursor::TextEditBeam,FName(TEXT("Slate/Cursors/PryorsBeam")),FVector2D(.5f,.5f));
    }
    else
    {
        ResetCustomCursor();
    }
}

void PryorsSettings::SetCustomCursor(bool bEnable)
{
    CustomCursorValue()=bEnable;
    if (UseMatchSettingsConfig()) GConfig->SetBool(Section,CustomCursorKey,bEnable,GGameUserSettingsIni);
    Save();
    ApplyCustomCursor();
}

bool PryorsSettings::UsesFile() { return UseMatchSettingsConfig(); }

void PryorsSettings::Save()
{
    if (UseMatchSettingsConfig()) Commit();
}

bool PryorsSettings::FValues::Step(EPryorsSetting Setting,int32 Direction,UWorld* World)
{
    if (Setting==EPryorsSetting::VisualSoundEffects)
    {
        const auto Next=ESoundStyle(FMath::Clamp(int32(SoundStyle())+Direction,0,int32(ESoundStyle::Count)-1));
        if (Next==SoundStyle()) return false;
        SetSoundStyle(Next);
        return true;
    }
    if (Setting==EPryorsSetting::AdsSensitivity || Setting==EPryorsSetting::ScopeSensitivity)
    {
        if (!AimMultiplier(Setting).Set(AimMultiplier(Setting).Value+ScopeNotch*Direction)) return false;
        Save();
        return true;
    }
    if (Setting==EPryorsSetting::DrivingCrosshair) { PryorsSettings::SetDrivingCrosshair(!PryorsSettings::DrivingCrosshair()); return true; }
    if (Setting==EPryorsSetting::CustomCursor) { PryorsSettings::SetCustomCursor(!PryorsSettings::CustomCursor()); return true; }
    if (PryorsMinimap::Owns(Setting)) return PryorsMinimap::Change(Setting,Direction);
    if (PryorsNametags::Owns(Setting)) return PryorsNametags::Step(Setting,Direction);
    if (Setting>=EPryorsSetting::VSync) return PryorsVideo::Step(Setting,Direction);
    if (Setting>=EPryorsSetting::Environment) return PryorsSfx::StepCategory(Setting,Direction);
    if (Setting==EPryorsSetting::Resolution) return PryorsDisplay::StepResolution(Direction);
    if (Setting==EPryorsSetting::Borderless) { PryorsDisplay::ToggleBorderless(); return true; }
    if (Setting==EPryorsSetting::Language) { PryorsText::Step(Direction); return true; }
    const TCHAR* Name=nullptr;
    FString Value;
    switch (Setting)
    {
    case EPryorsSetting::Fov: return false;
    case EPryorsSetting::Sensitivity:
    {
        const float Next=.01f*FMath::Clamp(FMath::RoundToInt(Sensitivity*100.f)+Direction,MouseMinStep,MouseMaxStep);
        if (FMath::IsNearlyEqual(Next,Sensitivity)) return false;
        Sensitivity=Next;
        Name=PryorsSettings::Sensitivity;
        Value=FString::SanitizeFloat(Sensitivity);
        break;
    }
    case EPryorsSetting::ConfirmDelete:
        bConfirmDelete=!bConfirmDelete;
        Name=ConfirmDelete;
        Value=bConfirmDelete ? TEXT("True") : TEXT("False");
        break;
    case EPryorsSetting::Confirmation:
        bConfirm=!bConfirm;
        Name=Confirmation;
        Value=bConfirm ? TEXT("True") : TEXT("False");
        break;
    case EPryorsSetting::Volume:
    {
        const int32 Next=FMath::Clamp(Volume+5*Direction,0,100);
        if (Next==Volume) return false;
        Volume=Next;
        if (World) ApplyMasterVolume(*World,Volume);
        Name=PryorsSettings::Volume;
        Value=FString::FromInt(Volume);
        break;
    }
    case EPryorsSetting::Shoulder:
        ShoulderMode=CycleShoulder(ShoulderMode,Direction);
        SaveShoulderMode(ShoulderMode);
        return true;
    case EPryorsSetting::AimBehavior:
        bAimToggle=!bAimToggle;
        Name=AimToggle;
        Value=bAimToggle ? TEXT("True") : TEXT("False");
        break;
    case EPryorsSetting::AutoReload:
        bAutoReload=!bAutoReload;
        Name=PryorsSettings::AutoReload;
        Value=bAutoReload ? TEXT("True") : TEXT("False");
        break;
    default:
        return false;
    }
    if (UseMatchSettingsConfig())
    {
        GConfig->SetString(Section,Name,*Value,GGameUserSettingsIni);
        PryorsSettings::Commit();
    }
    return true;
}

void PryorsSettings::FPerspectiveOptions::Load()
{
    bShoulderFlipped=false;
    if (!UseMatchSettingsConfig()) return;
    ShoulderMode=LoadShoulderMode();
    GConfig->GetBool(Section,AimToggle,bAimToggle,GGameUserSettingsIni);
}

void APryorsCharacter::UpdateSightPreference(const FString& Profile,bool Toggle)
{
    if (!Toggle && SightProfile==Profile) return;
    const FString Key=TEXT("IronSight_")+Profile;
    if (SightProfile!=Profile)
    {
        SightProfile=Profile;
        bPreferIron=false;
        if (UseMatchSettingsConfig())
            GConfig->GetBool(PryorsSettings::Section,*Key,bPreferIron,GGameUserSettingsIni);
    }
    if (Toggle)
    {
        bPreferIron=!bPreferIron;
        if (UseMatchSettingsConfig())
        {
            GConfig->SetBool(PryorsSettings::Section,*Key,bPreferIron,GGameUserSettingsIni);
            PryorsSettings::Commit();
        }
    }
}

void APryorsCharacter::LoadMatchSettings()
{
    using namespace PryorsSettings;
    PerspectiveOptions.Load();
    Shoulder.Restore(PerspectiveOptions.PreferredSide());
    if (UseMatchSettingsConfig())
    {
        GConfig->GetFloat(Section,PryorsSettings::Sensitivity,Sensitivity,GGameUserSettingsIni);
        GConfig->GetBool(Section,ConfirmDelete,bConfirmDelete,GGameUserSettingsIni);
        GConfig->GetBool(Section,Confirmation,bConfirmSound,GGameUserSettingsIni);
        GConfig->GetInt(Section,Volume,MasterVolume,GGameUserSettingsIni);
        GConfig->GetBool(Section,AutoReload,bAutoReload,GGameUserSettingsIni);
    }
    BaseFov=FixedFov;
    Sensitivity=FMath::IsFinite(Sensitivity) ? FMath::Clamp(Sensitivity,MouseMin,MouseMax) : MouseDefault;
    MasterVolume=FMath::Clamp(MasterVolume,0,100);
    ApplyMasterVolume(*GetWorld(),MasterVolume);
}

bool APryorsCharacter::AdjustMatchSetting(EPryorsSetting Setting,int32 Direction)
{
    using namespace PryorsSettings;
    if (!IsLocallyControlled() || IsBot()) return false;
    if (Setting==EPryorsSetting::AdsSensitivity || Setting==EPryorsSetting::ScopeSensitivity ||
        Setting==EPryorsSetting::VisualSoundEffects) return FValues().Step(Setting,Direction,GetWorld());
    if (Setting==EPryorsSetting::DrivingCrosshair) { PryorsSettings::SetDrivingCrosshair(!PryorsSettings::DrivingCrosshair()); return true; }
    if (Setting==EPryorsSetting::CustomCursor) { PryorsSettings::SetCustomCursor(!PryorsSettings::CustomCursor()); return true; }
    if (PryorsMinimap::Owns(Setting)) return PryorsMinimap::Change(Setting,Direction);
    if (PryorsNametags::Owns(Setting)) return PryorsNametags::Step(Setting,Direction);
    if (Setting>=EPryorsSetting::VSync) return PryorsVideo::Step(Setting,Direction);
    if (Setting>=EPryorsSetting::Environment) return PryorsSfx::StepCategory(Setting,Direction);
    if (Setting==EPryorsSetting::Resolution) return PryorsDisplay::StepResolution(Direction);
    if (Setting==EPryorsSetting::Borderless) { PryorsDisplay::ToggleBorderless(); return true; }
    if (Setting==EPryorsSetting::Language) { PryorsText::Step(Direction); return true; }
    const TCHAR* Name=nullptr;
    FString Value;
    switch (Setting)
    {
    case EPryorsSetting::Fov: return false;
    case EPryorsSetting::Sensitivity:
    {
        const float Next=.01f*FMath::Clamp(FMath::RoundToInt(Sensitivity*100.f)+Direction,MouseMinStep,MouseMaxStep);
        if (FMath::IsNearlyEqual(Next,Sensitivity)) return false;
        Sensitivity=Next;
        Name=PryorsSettings::Sensitivity;
        Value=FString::SanitizeFloat(Sensitivity);
        break;
    }
    case EPryorsSetting::ConfirmDelete:
        bConfirmDelete=!bConfirmDelete;
        Name=ConfirmDelete;
        Value=bConfirmDelete ? TEXT("True") : TEXT("False");
        break;
    case EPryorsSetting::Confirmation:
        bConfirmSound=!bConfirmSound;
        Name=Confirmation;
        Value=bConfirmSound ? TEXT("True") : TEXT("False");
        break;
    case EPryorsSetting::Volume:
    {
        const int32 Next=FMath::Clamp(MasterVolume+5*Direction,0,100);
        if (Next==MasterVolume) return false;
        MasterVolume=Next;
        ApplyMasterVolume(*GetWorld(),MasterVolume);
        Name=Volume;
        Value=FString::FromInt(MasterVolume);
        break;
    }
    case EPryorsSetting::Shoulder:
        PerspectiveOptions.ShoulderMode=CycleShoulder(PerspectiveOptions.ShoulderMode,Direction);
        PerspectiveOptions.bShoulderFlipped=false;
        SaveShoulderMode(PerspectiveOptions.ShoulderMode);
        return true;
    case EPryorsSetting::AimBehavior:
        EndAim();
        PerspectiveOptions.bAimToggle=!PerspectiveOptions.bAimToggle;
        Name=AimToggle;
        Value=PerspectiveOptions.bAimToggle ? TEXT("True") : TEXT("False");
        break;
    case EPryorsSetting::AutoReload:
        bAutoReload=!bAutoReload;
        Name=AutoReload;
        Value=bAutoReload ? TEXT("True") : TEXT("False");
        break;
    default:
        return false;
    }
    if (UseMatchSettingsConfig())
    {
        GConfig->SetString(Section,Name,*Value,GGameUserSettingsIni);
        PryorsSettings::Commit();
    }
    return true;
}

static bool IsPing(const FKey& Key)
{
    return PryorsKeys::Is(EPryorsAction::Ping,Key) || PryorsKeys::Is(EPryorsAction::PingSecond,Key);
}

void APryorsPlayerController::SetMapOpen(bool bOpen)
{
    bMapOpen=bOpen;
    PryorsPaperMap::Reset(*this);
    if (bOpen) LetGoOfRecords();
    if (!bOpen) PryorsHUDCanvas::ResetHeistMap(*this);
    if (bOpen)
    {
        if (auto* PlayerPawn=Cast<APryorsCharacter>(GetPawn())) PlayerPawn->SuspendMatchInput();
        TArray<FKey> Held;
        EKeys::GetAllKeys(Held);
        for (const FKey& K : Held)
            if (!K.IsAnalog() && IsInputKeyDown(K)) MenuKeys.Add(K);
    }
    FlushPressedKeys();
    bShowMouseCursor=bOpen;
    if (bOpen)
        SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    else SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
}

bool APryorsPlayerController::InputKey(const FInputKeyEventArgs& Args)
{
    if (IsLocalController() && PryorsArena::Active(GetWorld()))
    {
        auto* Room=GetWorld()->GetGameState<APryorsGameState>();
        if (Room && !Room->ArenaWinner.IsEmpty())
        {
            if (Args.Event==IE_Released) return Super::InputKey(Args);
            if (!HasAuthority() || Room->bArenaLeaving || Args.Event!=IE_Pressed) return true;
            bool Yes=Args.Key==EKeys::Y;
            if (Args.Key==EKeys::LeftMouseButton)
            {
                int32 W=0,H=0;
                float X=0,Y=0;
                GetViewportSize(W,H);
                if (!GetMousePosition(X,Y) || W<=0 || H<=0) return true;
                const auto Layout=PryorsTide::ArenaResult(W,H);
                Yes=Layout.Button(true).Contains(FVector2D(X,Y));
                if (!Yes && !Layout.Button(false).Contains(FVector2D(X,Y))) return true;
            }
            else if (!Yes && Args.Key!=EKeys::N) return true;
            Room->bArenaLeaving=true;
            if (Yes)
            {
                if (!GetWorld()->ServerTravel(GetNetMode()==NM_Standalone ? TEXT("/Game/Pryors/Maps/FFA?Profile=1?Kit") : TEXT("/Game/Pryors/Maps/FFA?listen?Profile=1?Kit")))
                    Room->bArenaLeaving=false;
            }
            else
            {
                for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
                    if (auto* Guest=It->Get(); Guest && !Guest->IsLocalController())
                        Guest->ClientTravel(TEXT("/Game/Pryors/Maps/Menu"),TRAVEL_Absolute);
                GetWorldTimerManager().SetTimer(LeavingMatch,this,&APryorsPlayerController::LeaveMatch,.5f,false);
            }
            return true;
        }
    }
    if (IsLocalController() && bRoomOpen)
    {
        if (Args.Event==IE_Pressed || (Args.Event==IE_Repeat && Args.Key==EKeys::BackSpace)) RoomInput(Args.Key);
        return true;
    }
    if (IsLocalController() && PryorsPremiumStore::IsOpen()) return true;
    if (IsLocalController() && PryorsFlatMap::IsOpen())
    {
        if (Args.Event==IE_Pressed) PryorsFlatMap::Press(Args.Key);
        return true;
    }
    if (IsLocalController())
        if (auto* Bout=APryorsBout::Find(GetWorld()); Bout && Bout->Panel.Seated())
        {
            if (Args.Event==IE_Pressed || Args.Event==IE_DoubleClick) Bout->Panel.Key(*this,Args.Key);
            return true;
        }
    // Film cans own input until closed. Do not send Escape to settings or E back to the cans.
    if (IsLocalController())
        if (auto* Lobby=GetWorld()->GetAuthGameMode<APryorsLobbyMode>(); Lobby && Lobby->Modal())
        {
            // At a betting table every key belongs to the table.
            if (Lobby->Tables.Seated())
            {
                if (Args.Event==IE_Pressed || Args.Event==IE_DoubleClick) Lobby->Tables.Key(*this,Args.Key);
                return true;
            }
            if (Args.Key==EKeys::Escape || PryorsKeys::Is(EPryorsAction::Menu,Args.Key) ||
                PryorsKeys::Is(EPryorsAction::Use,Args.Key) || PryorsKeys::Is(EPryorsAction::Inventory,Args.Key))
            {
                if (Args.Event==IE_Pressed) Lobby->CloseStorage(*this);
                return true;
            }
            return Super::InputKey(Args);
        }
    if (IsLocalController() && Args.Event==IE_Pressed && PryorsSCView::Shortcut(*this,Args.Key)) return true;
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (IsLocalController())
    {
        const FKey& Key=Args.Key;
        if (Args.Event==IE_Released)
            if (auto* Voice=FindComponentByClass<UPryorsVoiceComponent>()) Voice->Release(Key);
        if (Args.Event==IE_Released) CashKey(Key,Args.Event);
        if (Runner && Runner->LockerKey && Args.Event==IE_Released &&
            PryorsKeys::Is(Runner->LockerKey==1 ? EPryorsAction::Use : EPryorsAction::Reload,Key))
        {
            const uint8 ReleasedKey=Runner->LockerKey;
            Runner->LockerKey=0;
            if (ReleasedKey==2) Runner->ServerLocker(0);
            MenuKeys.Remove(Key);
            return true;
        }
        if (Args.Event==IE_Released && Key==EKeys::LeftMouseButton) SettingsRelease();
        if (bMapOpen && Runner && PryorsMaps::IsTwin(GetWorld()))
        {
            const auto* CityState=GetWorld()->GetGameState<APryorsGameState>();
            if (CityState && CityState->bCity && !CityState->Block &&
                !PryorsKeys::Is(EPryorsAction::Map,Key) && Key!=EKeys::Escape)
            {
                if (Args.Event==IE_Released) MenuKeys.Remove(Key);
                else if (Args.Event==IE_Pressed && !Key.IsAnalog()) MenuKeys.Add(Key);
                PryorsPaperMap::Input(*this,*Runner,Key,Args.Event,IsPing(Key));
                return true;
            }
        }
        if (Args.Event==IE_Released && MenuKeys.Remove(Key)) return true;
        // Consume each wheel notch before hotbar shortcuts or remapped actions see it.
        if (Runner && (Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown) && Runner->ScopeView())
        {
            if (Args.Event==IE_Pressed) Runner->StepScopeZoom(Key==EKeys::MouseScrollUp ? 1 : -1);
            return true;
        }
        if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>(); GS && GS->Block && GS->Block->Shop.Open())
        {
            if (Args.Event==IE_Pressed || (Args.Event==IE_Repeat && (Key==EKeys::Down || Key==EKeys::Up || Key==EKeys::Left || Key==EKeys::Right)))
            {
                MenuKeys.Add(Key);
                GS->Block->Shop.Input(*this,Key);
            }
            return true;
        }
        if (Runner && Args.Event==IE_Pressed && !bSettingsOpen && !bMapOpen && !FieldOpen() &&
            !Trading() && PryorsArena::Active(GetWorld()))
        {
            const bool bUse=PryorsKeys::Is(EPryorsAction::Use,Key);
            if (Runner->Out() && (bUse || Key==EKeys::SpaceBar))
            {
                if (Runner->Clock()>=Runner->ReturnAt)
                    ServerArena(bUse ? PryorsArena::Repeat : PryorsArena::Vendor,INDEX_NONE);
                return true;
            }
            auto* ArenaState=GetWorld()->GetGameState<APryorsGameState>();
            if (bUse && ArenaState && ArenaState->Block)
            {
                auto& Desk=ArenaState->Block->Shop;
                switch (PryorsArena::Near(*Runner))
                {
                case PryorsArena::Kit: Desk.OpenKits(*this); return true;
                case PryorsArena::Drive:
                    if (RoomKit==INDEX_NONE) CityNotice(TEXT("Choose a kit first"),true);
                    else Desk.SetView(*this,FPryorsBlockShop::EView::Cars);
                    return true;
                case PryorsArena::Collect:
                    HoldDirectLoot(true);
                    ServerArena(PryorsArena::Collect,INDEX_NONE);
                    return true;
                case PryorsArena::Sell: return FieldInput(Args,*Runner);
                case PryorsArena::Deposit: return FieldInput(Args,*Runner);
                case PryorsArena::Walk: ServerArena(PryorsArena::Near(*Runner),INDEX_NONE); return true;
                default: break;
                }
            }
        }
        // The world stays live behind the admin menu: what it does not use goes on to the game.
        if (Admin && AdminMode() && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() && Admin->Input(*this,Key,Args.Event))
        {
            if (Args.Event!=IE_Repeat && Key!=EKeys::MouseScrollUp && Key!=EKeys::MouseScrollDown) MenuKeys.Add(Key);
            return true;
        }
        if (auto* Home=GetWorld()->GetAuthGameMode<APryorsHomeMode>())
        {
            if (Home->PlantationFloor.Modal() || Home->Raid.Modal()) return Super::InputKey(Args);
            if (Runner && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() &&
                PryorsKeys::Is(EPryorsAction::Use,Key) && (Home->Raid.IsOn() || Home->PlantationFloor.HasFocus()))
            {
                if (Args.Event==IE_Pressed) Home->PlantationFloor.Use();
                return Super::InputKey(Args);
            }
            // Existing doors, safes and raid actions keep priority over furnishings.
            if (Args.Event==IE_Pressed && Runner && Runner->OnFootNow() && !Trading() &&
                !bSettingsOpen && !bMapOpen && !FieldOpen() && (!Admin || !Admin->bOpen) &&
                PryorsKeys::Is(EPryorsAction::Use,Key) && Home->UseFurnishings())
            {
                if (!Key.IsAnalog() && Key!=EKeys::MouseScrollUp && Key!=EKeys::MouseScrollDown) MenuKeys.Add(Key);
                return true;
            }
        }
        if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>(); GS && GS->bLobby)
        {
            if (Runner && Args.Event==IE_Pressed && (!Admin || !Admin->bOpen) && !FieldOpen() && !bSettingsOpen)
            {
                // The menu key opens the settings as in a match, and from there the way to the main menu.
                if (PryorsKeys::Is(EPryorsAction::Map,Key))
                {
                    ServerLobbyLeave();
                    return true;
                }
                if (PryorsKeys::Is(EPryorsAction::Leave,Key))
                {
                    LeaveMatch();
                    return true;
                }
                // With nothing of the yard in front, the key still opens and leaves cars.
                if (PryorsKeys::Is(EPryorsAction::Use,Key) && APryorsLobbyMode::Spot(*this)!=INDEX_NONE)
                {
                    const auto* Link=GetGameInstance()->GetSubsystem<UPryorsConnection>();
                    ServerLobbyUse(Link ? Link->LastGarageCar : APryorsCar::DefaultCar,
                        Link ? Link->LastGarageCoat : 0,UPryorsConnection::CarSkin(APryorsCar::GarageSelection(Link ? Link->LastGarageCar : APryorsCar::DefaultCar)));
                    MenuKeys.Add(Key);
                    return true;
                }
            }
        }
        if (Args.Event==IE_Pressed && Runner && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() &&
            Key!=EKeys::Enter && PryorsKeys::Is(EPryorsAction::PushToTalk,Key))
        {
            if (auto* Voice=FindComponentByClass<UPryorsVoiceComponent>()) Voice->Press(Key);
        }
        if (Key==EKeys::Enter && Args.Event==IE_Pressed && Runner && !Trading() &&
            !bSettingsOpen && !bMapOpen && !FieldOpen() && OpenChat()) return true;
        if (AdminMode() && Runner && !Trading() && !bSettingsOpen && !bMapOpen &&
            PryorsKeys::Is(EPryorsAction::Admin,Key) && Args.Event==IE_Pressed)
        {
            MenuKeys.Add(Key);
            AdminMenu().SetOpen(*this,true);
            return true;
        }
        if (Runner && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() && Args.Event==IE_Pressed)
        {
            const auto* State=GetWorld()->GetGameState<APryorsGameState>();
            if (AdminMode() && State && (!State->Block || APryorsHomeMode::Raiding(GetWorld())) && PryorsKeys::Is(EPryorsAction::Flight,Key))
            {
                MenuKeys.Add(Key);
                if (!Runner->Ride && !Runner->Out()) ToggleAdminFlight(*Runner);
                return true;
            }
            if (GetWorld()->GetAuthGameMode<APryorsHomeMode>() && (PryorsKeys::Is(EPryorsAction::Menu,Key) || PryorsKeys::Is(EPryorsAction::Map,Key)))
            {
                UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("WorldMap"));
                return true;
            }
        }
        // Before the hotbar: with the seat picker open, the number keys choose a seat.
        if (Runner && Runner->Ride && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() &&
            (Args.Event==IE_Pressed || Args.Event==IE_DoubleClick) && Runner->SeatInput(Key))
        {
            MenuKeys.Add(Key);
            return true;
        }
        if (Runner && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() &&
            Args.Event==IE_Pressed && PryorsKeys::Is(EPryorsAction::Use,Key))
        {
            if (auto* Bout=APryorsBout::Find(GetWorld()))
            {
                const int32 PlaceIndex=Bout->PlaceFor(*Runner);
                if (PlaceIndex>=0) return Bout->Panel.JoinBoard(*this,*Bout,PlaceIndex);
                if (PlaceIndex==-2)
                {
                    if (auto* Desk=APryorsFightDesk::For(*this)) Desk->ServerSign();
                    return true;
                }
            }
        }
        if (Runner && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() &&
            Args.Event==IE_Pressed && CashKey(Key,Args.Event))
        {
            MenuKeys.Add(Key);
            return true;
        }
        if (Runner && !Trading() && !bSettingsOpen && !bMapOpen && !FieldOpen() && !bShowMouseCursor &&
            (Args.Event==IE_Pressed || Args.Event==IE_DoubleClick))
        {
            // Keep the real binding state (including release and focus loss) while the weapon is locked.
            if ((Runner->LockerMoving() || Runner->bInLocker) && PryorsKeys::Is(EPryorsAction::Fire,Key))
                return Super::InputKey(Args);
            if (Runner->LockerMoving()) return true;
            const bool UseLocker=PryorsKeys::Is(EPryorsAction::Use,Key);
            const bool CheckLocker=PryorsKeys::Is(EPryorsAction::Reload,Key);
            if (((UseLocker || CheckLocker) && (Runner->bInLocker || Runner->NearLocker())) ||
                (UseLocker && APryorsDumpster::Nearby(*Runner)))
            {
                if (!Runner->LockerKey && (!Runner->bInLocker || UseLocker))
                {
                    Runner->LockerKey=UseLocker ? 1 : 2;
                    Runner->ServerLocker(Runner->bInLocker ? 3 : Runner->LockerKey);
                }
                MenuKeys.Add(Key);
                return true;
            }
            if (Runner->bInLocker && !PryorsKeys::Is(EPryorsAction::Menu,Key))
            {
                if (FieldReady())
                {
                    for (int32 I=0; I<FieldShortcuts.Num(); ++I)
                    {
                        if (!FieldShortcuts[I] || !PryorsKeys::Is(PryorsKeys::Slot(I),Key)) continue;
                        for (const auto& Item : FieldEquipment)
                            if (Item.Id==FieldShortcuts[I] && PryorsFieldGrid::IsWeapon(Item.Kind))
                                SelectFieldItem(Item.Id);
                        break;
                    }
                }
                else if (PryorsKeys::Is(EPryorsAction::Slot1,Key)) Runner->SelectDesign(Runner->PrimaryDesign);
                else if (PryorsKeys::Is(EPryorsAction::Slot2,Key)) Runner->SelectDesign(Runner->SidearmDesign);
                return true;
            }
        }
        if (Runner && FieldInput(Args,*Runner)) return true;
        if (bMapOpen || (Runner && !FieldOpen() && !Trading() && !bSettingsOpen && PryorsKeys::Is(EPryorsAction::Map,Key) && Args.Event==IE_Pressed))
        {
            if (Args.Event==IE_Pressed || Args.Event==IE_DoubleClick)
            {
                MenuKeys.Add(Key);
                if (PryorsKeys::Is(EPryorsAction::Map,Key) || Key==EKeys::Escape) SetMapOpen(!bMapOpen);
                else if (Runner && (IsPing(Key) || Key==EKeys::LeftMouseButton))
                {
                    int32 W=0,H=0;
                    float MX=0,MY=0;
                    GetViewportSize(W,H);
                    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
                    if (State && W>0 && H>0 && GetMousePosition(MX,MY))
                    {
                        const FPryorsChart Map(W,H,State->Block.IsValid(),State->bCity,State->Block && State->Block->Shop.bLab,GetWorld());
                        if (Map.Bay && Key==EKeys::LeftMouseButton && Args.Event==IE_Pressed &&
                            PryorsHUDCanvas::ClickHeistMap(Map,*Runner,*this,MX,MY)) return true;
                        FVector Point;
                        if (Map.Unproject(MX,MY,Point)) PryorsPings::Mark(*Runner,Point);
                        else if (!Map.Dock && Key==EKeys::LeftMouseButton &&
                            MX/Map.Scale>=Map.L+743 && MX/Map.Scale<=Map.L+956 &&
                            MY/Map.Scale>=Map.T+522 && MY/Map.Scale<=Map.T+578) SetMapOpen(false);
                    }
                }
            }
            return true;
        }
        if (Trading())
        {
            if (Args.Event==IE_Pressed || (Args.Event==IE_Repeat && (Key==EKeys::Down || Key==EKeys::Up || Key==EKeys::Left || Key==EKeys::Right)))
            {
                MenuKeys.Add(Key);
                TradeInput(Key);
            }
            return true;
        }
        if (bSettingsOpen || (Runner && PryorsKeys::Is(EPryorsAction::Menu,Key) && Args.Event==IE_Pressed))
        {
            if (Args.Event==IE_Pressed || Args.Event==IE_DoubleClick) MenuKeys.Add(Key);
            if (!bSettingsOpen) SetSettingsOpen(true);
            else if (Runner && (Args.Event==IE_Pressed || Args.Event==IE_Repeat ||
                (Args.Event==IE_DoubleClick && Key==EKeys::LeftMouseButton)))
                SettingsInput(*Runner,Key,Args.Event==IE_Repeat);
            else if (Key==EKeys::Escape && Args.Event==IE_Pressed) SetSettingsOpen(false);
            return true;
        }
        if (Runner && PryorsKeys::Is(EPryorsAction::TestZoneRoom,Key) && Args.Event==IE_Pressed && GetNetMode()==NM_Standalone &&
            (PryorsArena::Active(GetWorld()) || GetWorld()->GetMapName().EndsWith(TEXT("TestZone"))) && GetWorld()->URL.HasOption(TEXT("Kit")))
        {
            RoomInput(Key);
            return true;
        }
        if (Runner && IsPing(Key))
        {
            if (Args.Event==IE_Pressed) PryorsPings::Aim(*Runner,*this);
            return true;
        }
        if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>(); GS && GS->bCity && Args.Event==IE_Pressed &&
            !APryorsHomeMode::Raiding(GetWorld())) // The raid reads its own leave key.
        {
            if (GS->Block && GS->Block->Input(*this,Key)) return true;
            if (PryorsKeys::Is(EPryorsAction::Leave,Key))
            {
                if (GetNetMode()==NM_ListenServer)
                    CityNotice(TEXT("The host is keeping the city open"),true);
                else UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("Base"));
                return true;
            }
            const int32 Choice=PryorsKeys::Is(EPryorsAction::CipherLeft,Key) ? 1 : PryorsKeys::Is(EPryorsAction::CipherUp,Key) ? 2 :
                PryorsKeys::Is(EPryorsAction::CipherRight,Key) ? 3 : PryorsKeys::Is(EPryorsAction::Report,Key) ? 4 : 0;
            if (Choice) { ServerCityAction(Choice); return true; }
        }
        // Loot handles the press and schedules its own holds. A keyboard repeat
        // reaching Enhanced Input without that press can start vehicle entry.
        if (Args.Event==IE_Repeat && PryorsKeys::Is(EPryorsAction::Use,Key)) return true;
        // A held key that was consumed by the menu only resumes on a fresh press.
        if (Args.Event==IE_Pressed) MenuKeys.Remove(Key);
        else if (MenuKeys.Contains(Key)) return true;
    }
    return Super::InputKey(Args);
}

void APryorsPlayerController::SetSettingsOpen(bool bOpen)
{
    const bool bWas=bSettingsOpen;
    bSettingsOpen=bOpen;
    if (bOpen) LetGoOfRecords();
    // The page stays as it is while the door shuts over it.
    if (bOpen) SettingsPanel.Open(PryorsSettingsPanel::EContext::Match);
    else SettingsPanel.Release();
    if (bOpen!=bWas) PryorsSettingsPanel::Play(this,bOpen ? TEXT("Latch") : TEXT("Shut"),.33f);
    if (bOpen && IsLocalController() && FApp::CanEverRender())
    {
        if (!SettingsView) SettingsView=CreateWidget<UPryorsSettingsWidget>(this,UPryorsSettingsWidget::StaticClass());
        if (SettingsView && !SettingsView->IsInViewport())
        {
            SettingsView->SetVisibility(ESlateVisibility::HitTestInvisible);
            SettingsView->AddToViewport(50);
        }
    }
    if (bOpen)
    {
        TArray<FKey> Keys;
        EKeys::GetAllKeys(Keys);
        for (const FKey& Key : Keys)
            if (!Key.IsAnalog() && IsInputKeyDown(Key)) MenuKeys.Add(Key);
        if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) Runner->SuspendMatchInput();
    }
    FlushPressedKeys();
    bShowMouseCursor=bOpen;
    if (bOpen)
        SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    else SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
}

PryorsSettings::FValues APryorsPlayerController::MatchPrefs() const
{
    PryorsSettings::FValues Prefs;
    if (const auto* Runner=Cast<APryorsCharacter>(GetPawn()))
    {
        Prefs.Fov=Runner->BaseFov;
        Prefs.Sensitivity=Runner->Sensitivity;
        Prefs.bConfirmDelete=Runner->bConfirmDelete;
        Prefs.bConfirm=Runner->bConfirmSound;
        Prefs.Volume=Runner->MasterVolume;
        Prefs.bAimToggle=Runner->PerspectiveOptions.bAimToggle;
        Prefs.ShoulderMode=Runner->PerspectiveOptions.ShoulderMode;
        Prefs.bAutoReload=Runner->bAutoReload;
    }
    return Prefs;
}

void APryorsPlayerController::SettingsResult(PryorsSettingsPanel::EResult Result)
{
    using PryorsSettingsPanel::EResult;
    switch (Result)
    {
    case EResult::Moved:
    case EResult::Changed:
    case EResult::Slid: PryorsSettingsPanel::Sound(this,SettingsPanel,Result); break;
    case EResult::Back: SetSettingsOpen(false); break;
    case EResult::ExitToMenu:
        // The breaker is seen and heard going off before the match ends.
        PryorsSettingsPanel::Sound(this,SettingsPanel,Result);
        GetWorldTimerManager().SetTimer(LeavingMatch,this,&APryorsPlayerController::LeaveMatch,.22f,false);
        break;
    default: break;
    }
}

void APryorsPlayerController::LeaveMatch()
{
    SetSettingsOpen(false);
    const auto* GS=GetWorld() ? GetWorld()->GetGameState<APryorsGameState>() : nullptr;
    if (GS && GS->bCity && !GS->Block)
    {
        if (GetNetMode()==NM_ListenServer)
            CityNotice(TEXT("The host is keeping the city open"),true);
        else UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("Base"));
    }
    else UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Menu"));
}

bool APryorsPlayerController::SettingsStep(int32 Row,int32 Direction)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    return Runner && Row>=0 && Row<PryorsSettingsPanel::SettingCount &&
        Runner->AdjustMatchSetting(PryorsSettingsPanel::General[Row],Direction);
}

bool APryorsPlayerController::SettingsSlide(int32 Row,float Fraction)
{
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    auto Prefs=MatchPrefs();
    if (!Runner || !Prefs.Slide(PryorsSettingsPanel::General[Row],Fraction,GetWorld())) return false;
    Runner->BaseFov=Prefs.Fov;
    Runner->Sensitivity=Prefs.Sensitivity;
    Runner->MasterVolume=Prefs.Volume;
    return true;
}

void APryorsPlayerController::SettingsRelease() { SettingsResult(SettingsPanel.Release()); }

void APryorsPlayerController::SettingsPoint(FVector2D MenuPosition,bool bClick)
{
    if (!bSettingsOpen) return;
    const auto Prefs=MatchPrefs();
    if (bClick && !SettingsPanel.Dragging() && PryorsSettingsWall::OnMatchBack(MenuPosition))
    {
        if (auto* Runner=Cast<APryorsCharacter>(GetPawn())) SettingsInput(*Runner,EKeys::Escape,false);
        else SetSettingsOpen(false);
        return;
    }
    SettingsResult(SettingsPanel.Point(PryorsSettingsPlane::FromMatch(MenuPosition),bClick,Prefs,[this](int32 Row,int32 Direction){ return SettingsStep(Row,Direction); },
        [this](int32 Row,float Fraction){ return SettingsSlide(Row,Fraction); }));
}

bool APryorsPlayerController::SettingsMouse(FVector2D& MenuPosition) const
{
    int32 W=0,H=0;
    float MouseX=0,MouseY=0;
    GetViewportSize(W,H);
    if (W<=0 || H<=0 || !GetMousePosition(MouseX,MouseY)) return false;
    MenuPosition=(FVector2D(MouseX,MouseY)-FVector2D(W,H)*.5)/FMath::Min(W/1280.,H/720.)+FVector2D(640,360);
    return true;
}

void APryorsPlayerController::SettingsInput(APryorsCharacter& Runner,const FKey& Key,bool bRepeat)
{
    if ((!SettingsPanel.Keys.bCapture || SettingsPanel.Keys.bConfirm) && !bRepeat)
    {
        if (Key==EKeys::LeftMouseButton)
        {
            FVector2D Position;
            if (SettingsMouse(Position)) SettingsPoint(Position,true);
            return;
        }
    }
    const auto Prefs=MatchPrefs();
    SettingsResult(SettingsPanel.Input(Key,bRepeat,Prefs,[this](int32 Row,int32 Direction){ return SettingsStep(Row,Direction); }));
}

void APryorsPlayerController::EndPlay(const EEndPlayReason::Type Reason)
{
    VaultSession.Reset();
    if (IsLocalController()) PryorsOnline::Leave();
    RemoveChat();
    if (Admin && Admin->bOpen) Admin->SetOpen(*this,false);
    if (bMapOpen) SetMapOpen(false);
    if (bSettingsOpen) SetSettingsOpen(false);
    if (SettingsView) SettingsView->RemoveFromParent();
    Super::EndPlay(Reason);
}
