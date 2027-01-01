#include "PryorsFootAudio.h"
#include "PryorsCoastContact.h"
#include "PryorsMaps.h"
#include "PryorsSfx.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"
#include "Sound/SoundAttenuation.h"
#include "UObject/StrongObjectPtr.h"

struct FPryorsFootSamples
{
    static constexpr int32 Grounds=int32(EPryorsFloor::Earth)+1;
    TStrongObjectPtr<USoundWave> Waves[FPryorsFootAudio::Count][Grounds][FPryorsFootAudio::MaxTakes];
    // The player's own steps, in stereo. The odd files are the left foot and the even ones the right.
    TStrongObjectPtr<USoundWave> Own[FPryorsFootAudio::Stop+1][Grounds][FPryorsFootAudio::MaxTakes];
    TStrongObjectPtr<USoundWave> Crawl[3], Fall[3];
    bool bStreet=false;
    FPryorsFootSamples()
    {
        for (int32 I=0;I<3;++I)
        {
            Crawl[I].Reset(PryorsSfx::Load(*FString::Printf(TEXT("Knock_Crawl_%c"),'A'+I)));
            Fall[I].Reset(PryorsSfx::Load(*FString::Printf(TEXT("Knock_Fall_%c"),'A'+I)));
        }
        Load(EPryorsFloor::Hard);
        Load(EPryorsFloor::Sand);
    }

    // The grounds of My Base are only loaded once somebody walks on one of them.
    void Need(EPryorsFloor Ground)
    {
        if (bStreet || Ground<EPryorsFloor::Stone) return;
        bStreet=true;
        Load(EPryorsFloor::Stone);
        Load(EPryorsFloor::Gravel);
        Load(EPryorsFloor::Earth);
    }

    void Load(EPryorsFloor Ground)
    {
        static constexpr const TCHAR* Names[]={TEXT("Run"),TEXT("Sprint"),TEXT("Crouch"),TEXT("Jump"),
            TEXT("Land"),TEXT("Stop"),TEXT("Equip"),TEXT("Pack")};
        static_assert(UE_ARRAY_COUNT(Names)==FPryorsFootAudio::Count);
        static constexpr const TCHAR* Floors[]={TEXT("Hard"),TEXT("Sand"),TEXT("Stone"),TEXT("Gravel"),TEXT("Earth")};
        static_assert(UE_ARRAY_COUNT(Floors)==Grounds);
        const bool bNew=Ground>=EPryorsFloor::Stone;
        // The weapon swap and the backpack do not depend on the ground: the new ones play the hard floor takes.
        const int32 Last=bNew ? FPryorsFootAudio::Stop+1 : FPryorsFootAudio::Count;
        for (int32 I=0;I<Last;++I)
            for (int32 Take=0;Take<FPryorsFootAudio::Takes(FPryorsFootAudio::ECue(I));++Take)
            {
                const int32 Version=I>FPryorsFootAudio::Stop ? 12 : bNew ? 14 : 13;
                // The weapon swap is one quiet click, the same on every floor.
                const bool bSwap=I==FPryorsFootAudio::Equip;
                const FString Name=bSwap ? FString::Printf(TEXT("Swap_Key_%d"),Take+1) :
                    FString::Printf(TEXT("M%d_%s_%s_%d"),Version,Names[I],Floors[int32(Ground)],Take+1);
                const FString Path=bSwap ? FString::Printf(TEXT("/Game/Pryors/Audio/WeaponSwap/%s.%s"),*Name,*Name) :
                    FString::Printf(TEXT("/Game/Pryors/Audio/Movement%d/%s.%s"),Version,*Name,*Name);
                auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
                PryorsSfx::Route(Wave);
                Waves[I][int32(Ground)][Take].Reset(Wave);
                if (I>FPryorsFootAudio::Stop) continue;
                auto* Mine=LoadObject<USoundWave>(nullptr,*PryorsSfx::OwnPath(Path));
                PryorsSfx::Route(Mine);
                Own[I][int32(Ground)][Take].Reset(Mine);
            }
    }

    // Every character shares one bank.
    static TSharedPtr<FPryorsFootSamples> Get()
    {
        static TWeakPtr<FPryorsFootSamples> Shared;
        auto Samples=Shared.Pin();
        if (!Samples) Shared=Samples=MakeShared<FPryorsFootSamples>();
        return Samples;
    }
};

// Direction only. The gain already carries the distance to the listener's body, not to the camera behind it.
static USoundAttenuation* FootSpace()
{
    static TStrongObjectPtr<USoundAttenuation> Space;
    if (!Space.IsValid())
    {
        Space.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
        Space->Attenuation.bAttenuate=false;
        Space->Attenuation.bSpatialize=true;
    }
    return Space.Get();
}

static float RemoteFootGain(float Distance,float Range)
{
    // The player's own steps are a quiet bed. A step that gives someone away has to stand above it.
    constexpr float Presence=2.5f;
    return Presence*FMath::Clamp(1.f-Distance/Range,0.f,1.f);
}

static float LandingScale(float Speed)
{
    return FMath::GetMappedRangeValueClamped(FVector2f(FPryorsFootAudio::LandingThreshold,850),FVector2f(.52f,.72f),Speed)/.72f;
}

void FPryorsFootAudio::RemoteLanding(const AActor& Runner,float Speed,bool Sand,float Distance,float Range)
{
    const TGuardValue<float> Gain(RemoteGain,RemoteFootGain(Distance,Range));
    const TGuardValue<EPryorsFloor> Surface(Floor,Sand ? EPryorsFloor::Sand : EPryorsFloor::Hard);
    if (RemoteGain>0.f) Play(&Runner,Land,LandingScale(Speed));
    Lockout=.15f;
}

void FPryorsFootAudio::UpdateRemote(const AActor& Runner,float Dt,float Speed,bool Quiet,
    const USkeletalMeshComponent* Legs,float Distance,float Range,EPryorsFloor Ground)
{
    RemoteGain=RemoteFootGain(Distance,Range);
    if (RemoteGain>0.f) Update(&Runner,Dt,Speed,0.f,true,Quiet,Ground,Legs);
    RemoteGain=0;
}

void FPryorsFootAudio::Play(const UObject* Owner,ECue Cue,float GainScale,int32 Foot)
{
    if (!Bank)
    {
        if (!PryorsSfx::CanPlay(Owner->GetWorld())) return;
        Bank=FPryorsFootSamples::Get();
    }
    static constexpr float Gains[]={.040f,.053f,.022f,.035f,.079f,.040f,.17f,.27f};
    static_assert(UE_ARRAY_COUNT(Gains)==Count);
    // Keep the same variation history across changes of pace and terrain.
    uint8& Last=LastTake[Cue<=Crouch ? Run : Cue];
    const int32 Total=Takes(Cue);
    const bool bOwn=RemoteGain<=0.f && Cue<=Stop;
    if (bOwn && Cue!=Jump && Cue!=Land)
    {
        if (Foot==INDEX_NONE) Foot=1-LastFoot;
        // Five takes for each foot, never the same twice in a row on that foot.
        auto& Step=FootTake[Foot];
        Step=Step ? 1+(Step-1+Variation.RandRange(1,Total/2-1))%(Total/2) : Variation.RandRange(1,Total/2);
        Last=2*Step-1+Foot;
    }
    else Last=Last ? 1+(Last-1+Variation.RandRange(1,Total-1))%Total : Variation.RandRange(1,Total);
    if (bOwn && Cue!=Jump) LastFoot=1-Last%2;
    // Resolve only actual contacts, never every animation frame.
    EPryorsFloor Contact=Floor;
    if (Cue<=Stop && PryorsMaps::IsTwin(Owner->GetWorld()))
    {
        if (const auto* Runner=Cast<ACharacter>(Owner))
        {
            FHitResult Hit;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(CoastStep),true,Runner);
            Query.bReturnFaceIndex=true;
            const FVector From=Runner->GetActorLocation();
            const FVector To=From-FVector(0,0,Runner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+30.);
            if (Owner->GetWorld()->LineTraceSingleByChannel(Hit,From,To,ECC_WorldStatic,Query))
            {
                switch (PryorsCoastContact::Read(Hit))
                {
                    case PryorsCoastContact::ESurface::Sand: Contact=EPryorsFloor::Sand; break;
                    case PryorsCoastContact::ESurface::Grass: Contact=EPryorsFloor::Earth; break;
                    case PryorsCoastContact::ESurface::Stone: Contact=EPryorsFloor::Stone; break;
                    default: break;
                }
            }
        }
    }
    Bank->Need(Contact);
    const EPryorsFloor Under=Cue>Stop && Contact>EPryorsFloor::Sand ? EPryorsFloor::Hard : Contact;
    if (auto* Wave=bOwn ? Bank->Own[Cue][int32(Under)][Last-1].Get() : Bank->Waves[Cue][int32(Under)][Last-1].Get())
    {
        // From a semitone down to half a semitone up, so no two footfalls match.
        const float Pitch=Cue<=Stop ? FMath::Pow(2.f,Variation.FRandRange(-100.f,50.f)/1200.f) : 1.f;
        if (RemoteGain>0.f)
        {
            const auto* Runner=CastChecked<ACharacter>(Owner);
            const FVector Feet=Runner->GetActorLocation()-FVector(0,0,Runner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
            GainScale*=RemoteGain;
            UGameplayStatics::PlaySoundAtLocation(Owner,Wave,Feet,FRotator::ZeroRotator,Gains[Cue]*GainScale,Pitch,0.f,FootSpace());
        }
        else UGameplayStatics::PlaySound2D(Owner,Wave,Gains[Cue]*GainScale,Pitch);
#if !UE_BUILD_SHIPPING
        static const bool Trace=FParse::Param(FCommandLine::Get(),TEXT("PryorsAudioProbeMovement"));
        if (Trace) UE_LOG(LogTemp,Display,TEXT("PRYORS_MOVE %s gain=%.3f"),*Wave->GetName(),Gains[Cue]*GainScale);
#endif
    }
}

void FPryorsFootAudio::UpdateKnock(const UObject* Owner,double Stamp,double Age,float Cycle,bool Moving,EPryorsFloor Ground)
{
    if (!PryorsSfx::CanPlay(Owner->GetWorld())) return;
    if (!Bank) Bank=FPryorsFootSamples::Get();
    if (Stamp!=KnockStamp)
    {
        KnockStamp=Stamp;
        FallPlayed=false;
        PreviousCycle=Cycle;
    }
    const float Before=PreviousCycle;
    PreviousCycle=Cycle;
    const auto Emit=[&](auto& TakesBank,uint8& Last,float Offset)
    {
        Last=Last ? 1+(Last-1+Variation.RandRange(1,2))%3 : Variation.RandRange(1,3);
        if (auto* Wave=TakesBank[Last-1].Get())
        {
            UGameplayStatics::PlaySound2D(Owner,Wave,.15848932f,1.f,Offset);
#if !UE_BUILD_SHIPPING
            if (FParse::Param(FCommandLine::Get(),TEXT("KnockAudioProbe")))
                UE_LOG(LogTemp,Display,TEXT("KNOCK_AUDIO %s floor=%d"),*Wave->GetName(),int32(Ground));
#endif
        }
    };
    // Cinema has 360 ms of lead before the weight hits at 650 ms.
    if (!FallPlayed && Age>=.29)
    {
        FallPlayed=true;
        if (Age<.65) Emit(Bank->Fall,LastFall,float(Age-.29));
    }
    if (!Moving || Age<.68 || Cycle==Before) return;
    // The two contacts in the 63-frame cycle. Do not replay missed contacts after a hitch.
    const auto Crossed=[=](float Point)
    {
        return Before<=Cycle ? Before<Point && Point<=Cycle : Before<Point || Point<=Cycle;
    };
    if (!Crossed(35.f/63.f) && !Crossed(62.f/63.f)) return;
    Floor=Ground;
    Emit(Bank->Crawl,LastCrawl,0.f);
    Play(Owner,Crouch,.012f/.022f);
}

void FPryorsFootAudio::Update(const UObject* Owner,float Dt,float Speed,float Vertical,bool Grounded,bool Quiet,
    EPryorsFloor Ground,const USkeletalMeshComponent* Legs)
{
    if (Dt<=0) return;
    Floor=Ground;
    if (!Bank)
    {
        if (!PryorsSfx::CanPlay(Owner->GetWorld())) return;
        Bank=FPryorsFootSamples::Get();
    }
    // Loaded on arrival, not on the first footfall.
    Bank->Need(Floor);
    if (!Grounded) CanStop=false;
    if (CanStop && Speed<45.f)
    {
        if (SinceStep<.8f) Play(Owner,Stop);
        CanStop=false;
    }
    Lockout=FMath::Max(0.f,Lockout-Dt);
    if (!Grounded)
    {
        if (WasGrounded && Vertical>100.f) Play(Owner,Jump);
        FallSpeed=FMath::Max(FallSpeed,-Vertical);
    }
    else
    {
        if (Started && !WasGrounded && FallSpeed>LandingThreshold)
        {
            Play(Owner,Land,LandingScale(FallSpeed));
            Lockout=.15f;
        }
        FallSpeed=0;
    }
    Started=true;
    WasGrounded=Grounded;
    SinceStep+=Dt;
    if (!Grounded || Speed<45 || Lockout>0)
    {
        Lifted[0]=Lifted[1]=false;
        SinceLift=1.f;
        Phase=0;
        return;
    }
    const float Pace=FMath::Clamp((Speed-124.f)/440.f,0.f,1.f);
    int32 Contact=INDEX_NONE;
    SinceLift+=Dt;
    if (Legs)
    {
        // Component space removes capsule bob, ramps and changes of eye height.
        static const FName Feet[]={TEXT("foot_l"),TEXT("foot_r")};
        for (int32 I=0;I<2;++I)
        {
            const float Height=Legs->GetSocketTransform(Feet[I],RTS_Component).GetLocation().Z;
            // The procedural crouch only lifts the ankle from about 6 to 10 cm.
            const bool Low=Quiet && Height<12.f && LastHeight[I]<12.f;
            if (Height>(Low ? 8.f : 19.f) && Height>LastHeight[I]+.05f) Lifted[I]=true;
            if (Lifted[I])
            {
                SinceLift=0;
                if (Height<(Low ? 6.9f : 15.f) && Height<LastHeight[I])
                {
                    Lifted[I]=false;
                    Contact=I;
                }
            }
            LastHeight[I]=Height;
        }
    }
    // Non-locomotion clips may have no leg cycle.
    if (SinceLift>.48f)
    {
        Phase+=FMath::Min(Dt,.1f)*FMath::Min(1.f,Speed/131.f)/FMath::Lerp(.45f,.29f,Pace);
        if (Phase<1.f) return;
    }
    else if (Contact==INDEX_NONE) return;
    Phase=0;
    if (SinceStep<.145f) return;
    SinceStep=0;
    CanStop=true;
    Play(Owner,Quiet ? Crouch : Speed>=PryorsLocomotion::SprintSteps ? Sprint : Run,1.f,Contact);
#if !UE_BUILD_SHIPPING
    static const bool Probe=FParse::Param(FCommandLine::Get(),TEXT("PryorsFootProbe"));
    if (Probe) UE_LOG(LogTemp,Display,TEXT("PRYORS_FOOT t=%.3f foot=%d ankle=%.1f/%.1f floor=%d take=%d speed=%.1f"),
        Owner->GetWorld()->GetTimeSeconds(),Contact,LastHeight[0],LastHeight[1],int(Floor),LastTake[Run]-1,Speed);
#endif
}
