#include "PryorsSfx.h"
#include "TimerManager.h"
#include "PryorsPanelAudio.h"
#include "PryorsContact.h"
#include "PryorsMenuMusic.h"
#include "PryorsWindowsVolume.h"
#include "AudioDeviceManager.h"
#include "AudioMixerBlueprintLibrary.h"
#include "AudioMixerDevice.h"
#include "AudioMixerSubmix.h"
#include "PryorsSettings.h"
#include "AudioThread.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundClass.h"
#include "UObject/StrongObjectPtr.h"
#include "Misc/ConfigCacheIni.h"
#include "SubmixEffects/AudioMixerSubmixEffectDynamicsProcessor.h"
#if !UE_BUILD_SHIPPING
#include "Audio.h"
#include "ISubmixBufferListener.h"
#include "PryorsCar.h"
#include "PryorsDamageNet.h"
#include "PryorsCharacter.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "TimerManager.h"
namespace PryorsMaterialsTest { void Start(UWorld* World); }
#endif

namespace PryorsSfx
{
    namespace
    {
        USubmixEffectDynamicsProcessorPreset* MasterPreset(const TCHAR* Name,const FSubmixEffectDynamicsProcessorSettings& Settings)
        {
            // Reuse the running presets after Live Coding. Init() copies Settings into
            // the runtime copy on first instantiation, overwriting SetSettings alone.
            auto* Preset=FindObject<USubmixEffectDynamicsProcessorPreset>(GetTransientPackage(),Name);
            if (!Preset) Preset=NewObject<USubmixEffectDynamicsProcessorPreset>(GetTransientPackage(),Name,RF_Transient);
            if (!FSubmixEffectDynamicsProcessorSettings::StaticStruct()->CompareScriptStruct(&Preset->Settings,&Settings,0))
            {
                Preset->Settings=Settings;
                Preset->SetSettings(Settings);
            }
            return Preset;
        }

        void InstallLimiter(UWorld* World,Audio::FMixerDevice& Device,USoundSubmix& Main)
        {
            FSubmixEffectDynamicsProcessorSettings Glue;
            Glue.DynamicsProcessorType=ESubmixEffectDynamicsProcessorType::Compressor;
            Glue.PeakMode=ESubmixEffectDynamicsPeakMode::Peak;
            Glue.LinkMode=ESubmixEffectDynamicsChannelLinkMode::Peak;
            Glue.InputGainDb=6.f;
            Glue.Ratio=2.4f;
            Glue.ThresholdDb=-18.f;
            Glue.KneeBandwidthDb=6.f;
            Glue.LookAheadMsec=3.f;
            Glue.AttackTimeMsec=3.f;
            Glue.ReleaseTimeMsec=95.f;
            Glue.OutputGainDb=10.f;

            FSubmixEffectDynamicsProcessorSettings Limit;
            Limit.DynamicsProcessorType=ESubmixEffectDynamicsProcessorType::Limiter;
            Limit.PeakMode=ESubmixEffectDynamicsPeakMode::Peak;
            Limit.LinkMode=ESubmixEffectDynamicsChannelLinkMode::Peak;
            Limit.ThresholdDb=-1.5f;
            Limit.KneeBandwidthDb=0.f;
            Limit.LookAheadMsec=0.f;
            Limit.AttackTimeMsec=0.f;
            Limit.ReleaseTimeMsec=70.f;

            // Keep the presets on the submix for device reinitialisation. Only
            // replace a missing chain, so slider changes preserve the envelopes.
            Main.SubmixEffectChain.AddUnique(MasterPreset(TEXT("PryorsMasterGlue"),Glue));
            Main.SubmixEffectChain.AddUnique(MasterPreset(TEXT("PryorsMasterLimiter"),Limit));
            if (auto Running=Device.GetMainSubmix().Pin())
            {
                bool bOverride=false;
                TArray<USoundEffectSubmixPreset*> Chain;
                for (USoundEffectSubmixPreset* Preset : Main.SubmixEffectChain)
                    if (Preset) Chain.Add(Preset);
                if (Running->GetCurrentEffectChainPresets(bOverride)!=Chain)
                    UAudioMixerBlueprintLibrary::SetSubmixEffectChainOverride(World,&Main,Chain,0.f);
            }
        }

#if !UE_BUILD_SHIPPING
        // Unreal's StartRecordingOutput taps the signal before the output fader.
        // A buffer listener receives the actual scaled samples, including mute.
        struct FMasterProbe final : ISubmixBufferListener
        {
            FCriticalSection Mutex;
            TArray<float> Samples;
            int32 Channels=0,Rate=0;

            virtual bool IsRenderingAudio() const override { return true; }
            virtual void OnNewSubmixBuffer(const USoundSubmix*,float* Data,int32 Count,int32 NumChannels,int32 SampleRate,double) override
            {
                FScopeLock Lock(&Mutex);
                Channels=NumChannels;
                Rate=SampleRate;
                Samples.Append(Data,Count);
            }

            void Write(const FString& Folder)
            {
                TArray<float> Data;
                int32 NumChannels,SampleRate;
                {
                    FScopeLock Lock(&Mutex);
                    Data=MoveTemp(Samples);
                    NumChannels=Channels;
                    SampleRate=Rate;
                }
                float Peak=0.f;
                TArray<int16> PCM;
                PCM.Reserve(Data.Num());
                for (float Sample : Data)
                {
                    Peak=FMath::Max(Peak,FMath::Abs(Sample));
                    PCM.Add(int16(FMath::RoundToInt(FMath::Clamp(Sample,-1.f,1.f)*32767.f)));
                }
                TArray<uint8> Wav;
                if (!PCM.IsEmpty())
                    SerializeWaveFile(Wav,reinterpret_cast<const uint8*>(PCM.GetData()),PCM.Num()*sizeof(int16),NumChannels,SampleRate);
                if (!Wav.IsEmpty() && FFileHelper::SaveArrayToFile(Wav,*(Folder/TEXT("PryorsAudioProbe.wav"))))
                {
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_AUDIO_PROBE done %s peak=%.6f"),*Folder,Peak);
                }
                else
                    UE_LOG(LogTemp,Error,TEXT("PRYORS_AUDIO_PROBE no capture saved to %s"),*Folder);
            }
        };
#endif
    }

    namespace
    {
        using E=EPryorsSetting;
        struct FChannel { const TCHAR* Key; int32 Default; float Trim; };
        constexpr FChannel Channels[]={
            {TEXT("EnvironmentVolume"),25,.5f}, {TEXT("WeaponsVolume"),100,1.f},
            {TEXT("ImpactsVolume"),100,1.f}, {TEXT("EliminationsVolume"),100,1.f},
            {TEXT("EffectsVolume"),100,1.f}, {TEXT("InterfaceVolume"),75,1.f},
            // The same default as the interface, which keeps the approved balance.
            {TEXT("MusicVolume"),75,1.f}
        };
        constexpr int32 Index(E Setting) { return int32(Setting)-int32(E::Environment); }
        static_assert(Index(E::Music)+1==UE_ARRAY_COUNT(Channels));

        E Category(const FString& Name)
        {
            if (Name==TEXT("TF_Mark") || Name==TEXT("TF_Danger")) return E::Interface;
            if (Name==TEXT("TF_Fall")) return E::Impacts;
            if (Name.StartsWith(TEXT("TF_"))) return E::Effects;
            if (Name==TEXT("Fibra") || Name.StartsWith(TEXT("PlateV1_")) || Name.StartsWith(TEXT("Panel")) || Name.StartsWith(TEXT("Lamp")) ||
                Name.StartsWith(TEXT("Tyre")) || Name.StartsWith(TEXT("Brick"))) return E::Impacts;
            if (Name.StartsWith(TEXT("Music_"))) return E::Music;
            if (Name.StartsWith(TEXT("PP_"))) return Name==TEXT("PP_01") || Name==TEXT("PP_02") || Name==TEXT("PP_03") ? E::Interface : E::Environment;
            // Wind, leaves and animals of the street of My Base.
            if (Name.StartsWith(TEXT("Street_"))) return E::Environment;
            for (const TCHAR* Place : {TEXT("SFX_Harbour"),TEXT("Cave_Room"),TEXT("Cave_Steps"),TEXT("Cave_Door"),TEXT("Cave_Street")})
                if (Name==Place) return E::Environment;
            if (Name.StartsWith(TEXT("Series13_")) || Name==TEXT("Elimination")) return E::Eliminations;
            if (Name==TEXT("Purchase") || Name.StartsWith(TEXT("Menu_")) || Name.StartsWith(TEXT("Booking_")) || Name.StartsWith(TEXT("Cave_")) || Name.StartsWith(TEXT("SFX_Menu")) || Name==TEXT("Ping") || Name==TEXT("Chime") || Name.StartsWith(TEXT("Inv_"))) return E::Interface;
            for (const TCHAR* Material : {TEXT("Wall"),TEXT("Stone"),TEXT("Wood"),TEXT("Glass"),TEXT("Metal"),TEXT("Body"),TEXT("Head")})
                if (Name.StartsWith(Material) || Name.Contains(FString(TEXT("_"))+Material+TEXT("_"))) return E::Impacts;
            if (Name.StartsWith(TEXT("Swap_Key_")) || Name.StartsWith(TEXT("M12_Equip_")) || Name.StartsWith(TEXT("Lambda")) || Name.StartsWith(TEXT("Pulp")) ||
                Name.StartsWith(TEXT("Echoes")) || Name.StartsWith(TEXT("Reload_")) || Name.StartsWith(TEXT("Weapon_"))) return E::Weapons;
            for (const TCHAR* Cue : {TEXT("GR12"),TEXT("PX9S"),TEXT("KA47"),TEXT("AWX"),
                TEXT("MX7"),TEXT("R880"),TEXT("MK4A"),TEXT("Latch"),TEXT("Equip")})
                if (Name==Cue) return E::Weapons;
            return E::Effects;
        }

        USoundClass* ChannelClass(E Setting)
        {
            static TStrongObjectPtr<USoundClass> Classes[UE_ARRAY_COUNT(Channels)];
            auto& Class=Classes[Index(Setting)];
            if (!Class.IsValid())
            {
                Class.Reset(NewObject<USoundClass>(GetTransientPackage(),NAME_None,RF_Transient));
                Class->Properties.Volume=CategoryVolume(Setting)*.01f*Channels[Index(Setting)].Trim;
                // Transient classes do not run USoundClass::PostLoad.
                if (auto* Manager=GEngine ? GEngine->GetAudioDeviceManager() : nullptr)
                    Manager->RegisterSoundClass(Class.Get());
                UE_LOG(LogTemp,Display,TEXT("PRYORS_AUDIO %s gain=%.4f"),Channels[Index(Setting)].Key,Class->Properties.Volume);
            }
            return Class.Get();
        }
    }

    int32 CategoryVolume(E Setting)
    {
        if (Setting<E::Environment || Setting>E::Music) return 0;
        const auto& Channel=Channels[Index(Setting)];
        int32 Level=Channel.Default;
        if (GConfig && !GGameUserSettingsIni.IsEmpty())
            GConfig->GetInt(PryorsSettings::Section,Channel.Key,Level,GGameUserSettingsIni);
        return FMath::Clamp(Level,0,100);
    }

    bool SetCategory(E Setting,int32 Level)
    {
        if (Setting<E::Environment || Setting>E::Music || !GConfig || GGameUserSettingsIni.IsEmpty()) return false;
        const int32 Current=CategoryVolume(Setting);
        const int32 Next=FMath::Clamp(Level,0,100);
        if (Current==Next) return false;
        const auto& Channel=Channels[Index(Setting)];
        GConfig->SetInt(PryorsSettings::Section,Channel.Key,Next,GGameUserSettingsIni);
        USoundClass* Class=ChannelClass(Setting);
        FAudioThread::RunCommandOnAudioThread([Class,Gain=Next*.01f*Channel.Trim](){ Class->Properties.Volume=Gain; });
        return true;
    }

    bool StepCategory(E Setting,int32 Direction)
    {
        if (!SetCategory(Setting,CategoryVolume(Setting)+Direction*5)) return false;
        PryorsSettings::Commit();
        return true;
    }

    static constexpr const TCHAR* SeriesVoices[]={
        TEXT("Series13_1"),TEXT("Series13_2"),TEXT("Series13_3"),
        TEXT("Series13_4"),TEXT("Series13_5"),TEXT("Series13_6")
    };

    namespace
    {
        bool bBasement=false;
        bool HasQuietTake(const FString& Name)
        {
            for (const TCHAR* Start : {TEXT("Cave_Panel"),TEXT("Menu_Move")}) if (Name.StartsWith(Start)) return true;
            return false;
        }
    }
    void SetBasement(bool bInside) { bBasement=bInside; }

    FString WavePath(const TCHAR* Name)
    {
        if (bBasement && HasQuietTake(Name)) return FString::Printf(TEXT("/Game/Pryors/Audio/Menu/InMenu/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Music_"),6)==0) return FString::Printf(TEXT("/Game/Pryors/Audio/Music/%s.%s"),Name,Name);
        for (const TCHAR* Cue : SeriesVoices)
            if (FCString::Stricmp(Name,Cue)==0)
                return FString::Printf(TEXT("/Game/Pryors/Audio/Laura1/%s.%s"),Name,Name);
        static const TSet<FName> SupportV3={
            TEXT("Step1"),TEXT("Step2"),TEXT("Step3"),TEXT("Step4"),
            TEXT("Hard1"),TEXT("Hard2"),TEXT("Hard3"),TEXT("Hard4"),TEXT("Purchase")
        };
        if (SupportV3.Contains(FName(Name))) return FString::Printf(TEXT("/Game/Pryors/Audio/SupportV3/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Inv_"),4)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/Inventory/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Loot_"),5)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/Loot/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Cave_"),5)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/Menu/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Door_"),5)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/Doors/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Drawer_"),7)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/Furniture/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("House_"),6)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/House/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Auroch_Sturm_"),13)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/Engines/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Knock_"),6)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/Knock/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Hurt_"),5)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/HitTaken/%s.%s"),Name,Name);
        if (FCString::Strnicmp(Name,TEXT("Series13_Kill_"),14)==0 || FCString::Strnicmp(Name,TEXT("Series13_Knock_"),15)==0)
            return FString::Printf(TEXT("/Game/Pryors/Audio/KnockKill/%s.%s"),Name,Name);
        static const TSet<FName> Replacements={
            TEXT("GT_Crash"),TEXT("GT_Landing"),TEXT("GT_Skid"),
            TEXT("EngineLoop"),TEXT("Horn"),TEXT("Siren"),TEXT("SFX_Harbour"),
            TEXT("CatchBag"),TEXT("SFX_CaseThrow"),TEXT("SFX_CaseCatch"),TEXT("SFX_CaseBounce"),
            TEXT("SFX_MenuMove"),TEXT("SFX_MenuConfirm"),TEXT("Ping"),TEXT("Chime")
        };
        return FString::Printf(TEXT("/Game/Pryors/Audio/%s%s.%s"),
            Replacements.Contains(FName(Name)) ? TEXT("SupportV2/") : TEXT(""),Name,Name);
    }

    FString OwnPath(const FString& Path)
    {
        int32 Slash=INDEX_NONE;
        Path.FindLastChar(TEXT('/'),Slash);
        return Path.Left(Slash)+TEXT("/Own")+Path.Mid(Slash);
    }

    void SetInside(UAudioComponent* Layer,bool bInside)
    {
        auto* Wave=Layer ? Cast<USoundWave>(Layer->GetSound()) : nullptr;
        if (!Wave) return;
        // Every layer outside is mono, so the channels say which version is on.
        if ((Wave->NumChannels==2)==bInside) { Layer->bAllowSpatialization=!bInside; return; }
        const FString Path=Wave->GetPathName();
        auto* Next=LoadObject<USoundWave>(nullptr,*(bInside ? OwnPath(Path) : Path.Replace(TEXT("/Own/"),TEXT("/"))),nullptr,LOAD_NoWarn);
        if (!Next) return;
        Route(Next);
        const bool bPlaying=Layer->IsPlaying();
        // Restarting is not the end of a component that destroys itself, like the rotor.
        const bool bLeaves=Layer->bAutoDestroy;
        Layer->bAutoDestroy=false;
        Layer->Stop();
        Layer->bAutoDestroy=bLeaves;
        Layer->SetSound(Next);
        Layer->bAllowSpatialization=!bInside;
        // Layers that share a phase change in the same frame, so they still start together.
        if (bPlaying) Layer->FadeIn(.08f,1.f);
    }

    void Route(USoundBase* Sound)
    {
        if (!Sound || !IsInGameThread() || IsRunningDedicatedServer()) return;
        const E Setting=Sound->GetOutermost()->GetName().StartsWith(TEXT("/Game/Pryors/Audio/GlassBreaks/"))
            ? E::Impacts : Sound->GetOutermost()->GetName().StartsWith(TEXT("/Game/Pryors/Audio/BookingCinema/"))
            ? E::Interface : Category(Sound->GetName());
        auto* Class=ChannelClass(Setting);
        if (Sound->SoundClassObject==Class) return;
        Sound->SoundClassObject=Class;
        if (Setting==E::Environment || Sound->IsLooping())
            Sound->VirtualizationMode=EVirtualizationMode::PlayWhenSilent;
        // The street never takes a voice from steps or shots.
        if (Sound->GetName().StartsWith(TEXT("Street_"))) Sound->Priority=.1f;
        // The layers of a few engines can fill all 32 voices. A shot must not lose its own.
        if (Setting==E::Weapons) Sound->Priority=4.f;
    }

    USoundAttenuation* Direction(bool bFar)
    {
        static TStrongObjectPtr<USoundAttenuation> Spaces[2];
        auto& Space=Spaces[bFar];
        if (!Space.IsValid())
        {
            Space.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
            auto& Rules=Space->Attenuation;
            Rules.bAttenuate=false;
            Rules.bSpatialize=true;
            // The camera sits behind the player, so what happens at the body stays centred.
            Rules.NonSpatializedRadiusStart=600.f;
            Rules.NonSpatializedRadiusEnd=200.f;
            Rules.bAttenuateWithLPF=bFar;
            Rules.LPFRadiusMin=4000.f;
            Rules.LPFRadiusMax=15000.f;
            Rules.LPFFrequencyAtMin=20000.f;
            Rules.LPFFrequencyAtMax=4000.f;
        }
        return Space.Get();
    }

    USoundAttenuation* Fading(float Near,float Reach,bool bSquared)
    {
        static TMap<FIntVector,TStrongObjectPtr<USoundAttenuation>> Spaces;
        auto& Space=Spaces.FindOrAdd(FIntVector(FMath::RoundToInt(Near),FMath::RoundToInt(Reach),bSquared));
        if (!Space.IsValid())
        {
            Space.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
            auto& Rules=Space->Attenuation;
            Rules=Direction()->Attenuation;
            Rules.bAttenuate=true;
            Rules.AttenuationShapeExtents=FVector(Near,0.f,0.f);
            Rules.FalloffDistance=Reach-Near;
            if (bSquared)
            {
                // (1-x)^2, exact in one cubic segment.
                Rules.DistanceAlgorithm=EAttenuationDistanceModel::Custom;
                auto& Curve=*Rules.CustomAttenuationCurve.GetRichCurve();
                Curve.Reset();
                for (const float X:{0.f,1.f})
                {
                    auto& Key=Curve.GetKey(Curve.AddKey(X,1.f-X));
                    Key.InterpMode=RCIM_Cubic;
                    Key.TangentMode=RCTM_User;
                    Key.ArriveTangent=Key.LeaveTangent=2.f*X-2.f;
                }
            }
        }
        return Space.Get();
    }

    USoundWave* HitConfirmation(bool bHead,bool bArmorHit,bool bArmorBreak)
    {
        static TStrongObjectPtr<USoundWave> Body,Plate,Fracture;
        auto& Cue=bArmorBreak ? Fracture : bArmorHit ? Plate : Body;
        if (!Cue.IsValid()) Cue.Reset(Load(bArmorBreak ? TEXT("PlateV1_Break") : bArmorHit ? TEXT("PlateV1_Armor") : TEXT("PlateV1_Body")));
        return Cue.Get();
    }

    void PlayHitConfirmation(const UObject* Owner,bool bHead,bool bArmorHit,bool bArmorBreak)
    {
        // Local HUD cue. Only the separate world impact follows the target.
        if (auto* Cue=HitConfirmation(bHead,bArmorHit,bArmorBreak))
        {
            // HUD confirmations are mixed against the local weapon after Lighthouse.
            const float Gain=bArmorBreak ? .075f : bArmorHit ? 1.51f : 1.92f;
            // Network confirmation already arrives after the local shot.
            UWorld* World=Owner->GetWorld();
            if (World && World->GetNetMode()==NM_Standalone)
            {
                FTimerHandle Handle;
                World->GetTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(World,[World,Cue,Gain]()
                {
                    UGameplayStatics::PlaySound2D(World,Cue,Gain);
                }),.033f,false);
            }
            else UGameplayStatics::PlaySound2D(Owner,Cue,Gain);
        }
    }

    void ApplyMaster(UWorld* World,int32 Percent)
    {
        if (!CanPlay(World)) return;
        auto* Device=FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(World);
        if (!Device) return;
        USoundSubmix& Main=Device->GetMainSubmixObject();
        Device->SetTransientPrimaryVolume(MasterGain);
        InstallLimiter(World,*Device,Main);
        Main.SetSubmixOutputVolume(World,FMath::Clamp(Percent,0,100)*.01f);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_AUDIO master=%d%% chain=%d mix=categories profile=Lighthouse"),Percent,Main.SubmixEffectChain.Num());
    }

    void ApplyStoredMaster(UWorld* World)
    {
        if (CanPlay(World)) PryorsWindowsVolume::RestoreChannels();
        int32 Percent=100;
        if (GConfig && !GGameUserSettingsIni.IsEmpty())
            GConfig->GetInt(PryorsSettings::Section,PryorsSettings::Volume,Percent,GGameUserSettingsIni);
        ApplyMaster(World,Percent);
#if !UE_BUILD_SHIPPING
        // -PryorsAudioProbe=<folder> [-PryorsAudioProbeVolume=60] records a local shot.
        // Add -PryorsWardrobe -PryorsAudioProbeSuite for isolated UI, shot and harbour.
        FString Probe;
        static bool bProbed=false;
        if (CanPlay(World) && !bProbed && FParse::Value(FCommandLine::Get(),TEXT("PryorsAudioProbe="),Probe))
        {
            auto Device=World->GetAudioDevice();
            if (!Device.IsValid()) return;
            bProbed=true;
            const bool bCombat=FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeCombat"));
            const bool bSuite=!bCombat && FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeSuite"));
            if (FParse::Value(FCommandLine::Get(),TEXT("PryorsAudioProbeVolume="),Percent)) ApplyMaster(World,Percent);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_AUDIO_PROBE start master=%d%% gain=%.2f"),Percent,MasterGain);
            auto Capture=MakeShared<FMasterProbe,ESPMode::ThreadSafe>();
            Device->RegisterSubmixBufferListener(Capture,Device->GetMainSubmixObject());
            auto Play=[World](float Time,const TCHAR* Name,float Volume)
            {
                FTimerHandle Timer;
                World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,Name,Volume]()
                {
                    if (auto* Cue=Load(Name)) UGameplayStatics::PlaySound2D(World,Cue,Volume);
                }),Time,false);
            };
            const bool bSupport=FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeSupport"));
            const bool bRims=FParse::Param(FCommandLine::Get(),TEXT("PryorsRimProbe"));
            const bool bPanels=FParse::Param(FCommandLine::Get(),TEXT("PryorsPanelProbe"));
            const bool bPanelMix=FParse::Param(FCommandLine::Get(),TEXT("PryorsPanelMix"));
            const bool bTyreMix=FParse::Param(FCommandLine::Get(),TEXT("PryorsTyreMix"));
            const bool bLampMix=FParse::Param(FCommandLine::Get(),TEXT("PryorsLampMix"));
            if (FParse::Param(FCommandLine::Get(),TEXT("PryorsLampContacts")))
            {
                FTimerHandle Check;
                World->GetTimerManager().SetTimer(Check,FTimerDelegate::CreateWeakLambda(World,[World]()
                {
                    auto* Car=World->SpawnActor<APryorsCar>(FVector(0,0,5000),FRotator::ZeroRotator);
                    if (!Car) return;
                    for (int32 Model:APryorsCar::GarageCars)
                    {
                        if (!Car->SelectFleetCar(Model)) break;
                        const auto Pose=Car->GetActorTransform();
                        bool Found=false;
                        for (double Y=40.;Y<120. && !Found;Y+=5.)
                            for (double Z=-65.;Z<85. && !Found;Z+=4.)
                            {
                                FHitResult Hit;
                                uint8 Kind=0;
                                uint64 Anchor=0;
                                Found=Car->PanelContact(Pose.TransformPosition({550,Y,Z}),Pose.TransformPosition({0,Y,Z}),Hit,Anchor,Kind)
                                    && Car->IsAudioLamp(Anchor);
                            }
                        UE_LOG(LogTemp,Display,TEXT("PRYORS_LAMP_CONTACT %s found=%d"),Car->FleetName(),int(Found));
                    }
                    Car->Destroy();
                }),.1f,false);
            }
            const bool bSeries=FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeSeries"));
            const bool bHit=FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeHit"));
            const bool bDistance=FParse::Param(FCommandLine::Get(),TEXT("PryorsHitDistanceProbe")) &&
                World->GetNetMode()==NM_Standalone;
            const bool bConsume=FParse::Param(FCommandLine::Get(),TEXT("PryorsSliceTest"));
            const bool bMaterials=FParse::Param(FCommandLine::Get(),TEXT("PryorsMaterialsProbe"));
            const bool bLighthouse=FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeLighthouse"));
            const bool bMovement=FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeMovement"));
            const bool bKillCueBurst=FParse::Param(FCommandLine::Get(),TEXT("PryorsKillCueBurst"));
            const bool bKnockAudio=FParse::Param(FCommandLine::Get(),TEXT("KnockAudioProbe"));
            if (bKnockAudio)
            {
                auto Feet=MakeShared<FPryorsFootAudio>();
                Play(.5f,TEXT("Knock_Damage_A"),.15848932f);
                Play(.85f,TEXT("Knock_Damage_B"),.15848932f);
                Play(1.2f,TEXT("Knock_Damage_C"),.15848932f);
                for (int32 I=0;I<5;++I)
                    for (int32 Step=0;Step<5;++Step)
                    {
                        FTimerHandle Timer;
                        World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,Feet,I,Step]()
                        {
                            const auto Ground=EPryorsFloor(I);
                            Feet->Floor=Ground;
                            if (!Step) Feet->Play(World,FPryorsFootAudio::Run);
                            else Feet->UpdateKnock(World,I+1.,Step*.35,Step==1 ? 0.f : Step==4 ? .02f : .6f,Step!=3,Ground);
                        }),1.7f+2.f*I+.35f*Step,false);
                    }
            }
            else if (bKillCueBurst)
            {
                // Same five shots twice, with a confirmed elimination on shot four of the second burst.
                for (int32 I=0;I<10;++I)
                {
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,I]()
                    {
                        auto* Player=Cast<APryorsCharacter>(UGameplayStatics::GetPlayerPawn(World,0));
                        if (!Player) return;
                        auto* Shot=LoadObject<USoundWave>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/KA47/Weapon_KA47_Shot"));
                        if (!Shot) return;
                        Route(Shot);
                        UPryorsPanelAudio::NoteLocalShot(World);
                        UGameplayStatics::PlaySound2D(Player,Shot,1.05f);
                        if (I%5<4) PlayHitConfirmation(Player,false);
                        if (I==8)
                        {
                            Player->Feedback.Show(Player->Clock(),0,false,true);
                            Player->Feedback.Announce(Player);
                        }
                    }),2.f+3.f*(I/5)+.150f*(I%5),false);
                }
            }
            else if (FParse::Param(FCommandLine::Get(),TEXT("PryorsKillCueProbe")))
            {
                // Capture the same hit and elimination dispatch used in a match.
                for (int32 I=0;I<5;++I)
                {
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,I]()
                    {
                        if (auto* Player=Cast<APryorsCharacter>(UGameplayStatics::GetPlayerPawn(World,0)))
                        {
                            if (I==4)
                            {
                                Player->Feedback.Show(Player->Clock(),0,false,true);
                                Player->Feedback.Announce(Player);
                            }
                            else PlayHitConfirmation(Player,I==3,I==1 || I==2,I==2);
                        }
                    }),2.f+I*1.25f,false);
                }
            }
            else if (bMovement)
            {
                auto Feet=MakeShared<FPryorsFootAudio>();
                // Every cue on each of the five floors.
                for (int32 I=0;I<FPryorsFootAudio::Count*5;++I)
                {
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,Feet,I]()
                    {
                        Feet->Floor=EPryorsFloor(I/FPryorsFootAudio::Count);
                        Feet->Play(World,FPryorsFootAudio::ECue(I%FPryorsFootAudio::Count));
                    }),1.f+.72f*I,false);
                }
            }
            else if (bLighthouse)
            {
                // A steady bed with isolated triggers, then the approved overlap.
                Play(.1f,TEXT("EngineLoop"),.25f);
                Play(.6f,TEXT("Direct11_body_01"),.88f);
                Play(1.3f,TEXT("SFX_MenuConfirm"),.46f);
                Play(2.f,TEXT("Lambda0_shot0_0"),1.05f);
                Play(2.04f,TEXT("Cinema10_head_01"),1.05f);
                Play(2.118f,SeriesVoices[0],.59f);
                Play(2.13f,TEXT("GT_Crash"),.54f);
                Play(3.8f,TEXT("Hard1"),.21f);
                Play(4.2f,TEXT("Equip"),.68f);
            }
            else if (bMaterials) PryorsMaterialsTest::Start(World);
            else if (bDistance && World->GetMapName().EndsWith(TEXT("TestZone")))
            {
                // Body near/far, then head near/far. Repeat over the same shot.
                for (int32 I=0;I<8;++I)
                {
                    const float At=2.f+I*.8f;
                    if (I>=4) Play(At-.055f,TEXT("Lambda0_shot0_0"),1.05f);
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,I]()
                    {
                        auto* Player=Cast<APryorsCharacter>(UGameplayStatics::GetPlayerPawn(World,0));
                        if (!Player || !Player->IsLocallyControlled()) return;
                        for (TActorIterator<APryorsCharacter> It(World);It;++It)
                        {
                            if (It->BotNumber!=6+I%2) continue;
                            const FVector Point=Player->GetActorLocation()+Player->GetActorForwardVector()*(I%2 ? 6500.f : 300.f);
                            It->SetActorLocation(Point,false,nullptr,ETeleportType::TeleportPhysics);
                            It->HP=100;
                            It->Armor=0;
                            const int32 Before=It->HP;
                            Player->HitRunner(*It,MakeArrayView(&Point,1),(I%4>=2) ? 1 : 0);
                            UE_LOG(LogTemp,Display,TEXT("PRYORS_DISTANCE bot=%d metres=%.1f damage=%d confirm=%d"),It->BotNumber,
                                FVector::Distance(Player->GetActorLocation(),It->GetActorLocation())*.01,Before-It->HP,int32(Player->bConfirmSound));
                            break;
                        }
                    }),At,false);
                }
            }
            else if (bConsume)
            {
                // Capture only the actual gestures driven by FPryorsConsumeTest.
            }
            else if (bDistance)
            {
                for (int32 I=0;I<8;++I)
                {
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,I]()
                    {
                        auto* Player=Cast<APryorsCharacter>(UGameplayStatics::GetPlayerPawn(World,0));
                        if (!Player || !Player->IsLocallyControlled()) return;
                        if (I==0 || I==7) { PlayHitConfirmation(Player,false); return; }
                        const float Metres=I%2 ? 3.f : 65.f;
                        const FVector Point=Player->GetActorLocation()+Player->GetActorForwardVector()*Metres*100.f;
                        FActorSpawnParameters Params;
                        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                        auto* Target=World->SpawnActor<APryorsCharacter>(Point,FRotator::ZeroRotator,Params);
                        if (!Target) return;
                        Target->BotNumber=I;
                        Target->bBotEast=!Player->East();
                        Target->ShieldUntil=0;
                        TGuardValue<bool> Confirm(Player->bConfirmSound,I<=4);
                        Player->HitRunner(Target,MakeArrayView(&Point,1),0);
                        UE_LOG(LogTemp,Display,TEXT("PRYORS_DISTANCE i=%d metres=%.1f hp=%d confirm=%d"),I,
                            FVector::Distance(Player->GetActorLocation(),Target->GetActorLocation())*.01,Target->HP,int32(Player->bConfirmSound));
                        Target->Destroy();
                    }),2.f+I*.85f,false);
                }
            }
            else if (bHit)
            {
                for (float At : {.5f,1.5f,2.5f,2.615f,2.73f,3.5f})
                {
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World]()
                    {
                        PlayHitConfirmation(World,false);
                    }),At,false);
                }
                Play(3.578f,SeriesVoices[0],.59f);
            }
            else if (bSeries)
            {
                for (int32 I=0;I<UE_ARRAY_COUNT(SeriesVoices);++I)
                    Play(.5f+1.8f*I,SeriesVoices[I],.59f);
            }
            else if (bRims) FPryorsDamageNet::ProbeRims(World);
            else if (bPanelMix || bTyreMix || bLampMix)
            {
                // Reference, then the same shot with the actual panel playback path.
                for (int32 I=0;I<5;++I)
                {
                    const float At=.5f+1.4f*I;
                    Play(At,TEXT("Lambda0_shot0_0"),1.05f);
                    if (!I) continue;
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,bTyreMix,bLampMix]()
                    {
                        UPryorsPanelAudio::NoteLocalShot(World);
                        UPryorsPanelAudio::Play(World,PryorsContact::Metal,bTyreMix,bLampMix);
                    }),At,false);
                }
            }
            else if (bPanels)
            {
                for (int32 I=0;I<10;++I)
                {
                    FTimerHandle Timer;
                    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,I]()
                    {
                        UPryorsPanelAudio::Play(World,I<5 ? PryorsContact::Glass : PryorsContact::Metal);
                    }),.5f+1.55f*I,false);
                }
            }
            else if (bSupport)
            {
                Play(.4f,TEXT("SFX_MenuConfirm"),.46f);
                Play(1.f,TEXT("Equip"),.68f);
                Play(1.6f,TEXT("Step1"),.18f);
                Play(2.f,TEXT("Step2"),.18f);
                Play(4.85f,TEXT("Purchase"),.28f);
                Play(4.1f,TEXT("GT_Crash"),.6f);
                Play(6.6f,TEXT("EngineLoop"),.25f);
            }
            else
            {
                if (bSuite) Play(.4f,TEXT("SFX_MenuMove"),.36f);
                Play(bSuite ? 1.f : .4f,TEXT("Lambda0_shot0_0"),1.05f);
                if (bCombat)
                {
                    Play(1.7f,TEXT("Lambda0_wall_0"),.55f);
                    Play(2.7f,TEXT("Pulp_body_0"),.83f);
                    Play(3.7f,TEXT("Pulp_head_0"),.83f);
                    Play(4.7f,TEXT("Series13_1"),.59f);
                    Play(6.7f,TEXT("Pulp_reload0"),.75f);
                    Play(9.7f,TEXT("Lambda0_shot0_0"),1.05f);
                    Play(9.756f,TEXT("Pulp_head_0"),.83f);
                    Play(9.834f,TEXT("Series13_1"),.59f);
                }
            }
            FTimerHandle Stop;
            World->GetTimerManager().SetTimer(Stop,FTimerDelegate::CreateWeakLambda(World,[Device,Capture,Probe]() mutable
            {
                Device->UnregisterSubmixBufferListener(Capture,Device->GetMainSubmixObject());
                Capture->Write(Probe);
                FPlatformMisc::RequestExit(false);
            }),bKnockAudio ? 12.f : bKillCueBurst ? 7.5f : bRims ? 24.f : bMovement ? 31.f : bLighthouse ? 5.2f : bMaterials ? 24.f : bConsume ? 38.f : bDistance ? 9.f : bHit ? 5.f : bSeries ? 11.5f : bPanelMix ? 7.5f : bPanels ? 16.f : bSupport ? 8.f : bCombat ? 11.7f : (bSuite ? 3.8f : 1.8f),false);
        }
#endif
    }

    namespace
    {
        struct FMenuSound { const TCHAR* Name; int32 Takes; float Gain; };
        constexpr FMenuSound MenuSounds[]={
            {nullptr,0,0},
            {TEXT("Menu_Move"),4,.12f},
            // Tab, Value, Latch, Back, Place and Fire are silent since 24 December 2026.
            {nullptr,0,0},{nullptr,0,0},{nullptr,0,0},{nullptr,0,0},{nullptr,0,0},{nullptr,0,0},
            {TEXT("Menu_DeleteWarning"),1,.13f}
        };
        static_assert(UE_ARRAY_COUNT(MenuSounds)==int32(EMenu::Count));
        FString MenuTake(EMenu Cue,int32 Take)
        {
            const auto& Sound=MenuSounds[int32(Cue)];
            return Sound.Takes>1 ? FString::Printf(TEXT("%s%d"),Sound.Name,Take+1) : FString(Sound.Name);
        }
    }

    void PlayMenu(const UObject* Owner,const TCHAR* Name,float Gain,bool bTravelling)
    {
        if (!Owner || !CanPlay(Owner->GetWorld())) return;
        auto* Wave=Load(Name);
        if (!Wave) return;
        if (bTravelling) UGameplayStatics::SpawnSound2D(Owner,Wave,Gain,1.f,0.f,nullptr,true);
        else UGameplayStatics::PlaySound2D(Owner,Wave,Gain);
        if (!bBasement) return;
        const FString Heard(Name);
        for (const TCHAR* Heavy : {TEXT("Cave_Ring"),TEXT("Cave_StoreOpen"),TEXT("Cave_StoreShut"),TEXT("Cave_StoreStamp"),
            TEXT("Cave_GuildDoor"),TEXT("Cave_PanelShut")})
            if (Heard.StartsWith(Heavy)) { FPryorsMenuMusic::GiveWay(); break; }
    }

    void Menu(const UObject* Owner,EMenu Cue,bool bTravelling)
    {
        const auto& Sound=MenuSounds[int32(Cue)];
        // Moving over the lines is silent in the basement.
        if (!Sound.Takes || (bBasement && Cue==EMenu::Move) || !CanPlay(Owner->GetWorld())) return;
        // A drag or a fast pointer keeps a readable rhythm.
        static double Last[int32(EMenu::Count)]={};
        const double Now=FPlatformTime::Seconds();
        if (Now-Last[int32(Cue)]<.03) return;
        Last[int32(Cue)]=Now;
        // The takes follow each other, so the same one never repeats.
        static int32 Turn=0;
        PlayMenu(Owner,*MenuTake(Cue,Turn++%Sound.Takes),Sound.Gain,bTravelling);
    }

    void WarmMenu(UWorld* World)
    {
        if (!CanPlay(World)) return;
        static TArray<TStrongObjectPtr<USoundWave>> Kept;
        if (!Kept.IsEmpty()) return;
        // The basement has its own takes and My Base the others.
        TGuardValue<bool> Place(bBasement,false);
        for (const bool bInside : {true,false})
        {
            bBasement=bInside;
            for (int32 I=1;I<int32(EMenu::Count);++I)
                for (int32 Take=0;Take<MenuSounds[I].Takes;++Take) Kept.Emplace(Load(*MenuTake(EMenu(I),Take)));
        }
    }
}
