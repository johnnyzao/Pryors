#include "PryorsPanelAudio.h"
#include "PryorsContact.h"
#include "PryorsSfx.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "Sound/SoundAttenuation.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
    enum EImpactBank : int32 { LargePane, Sheet, Rubber, SmallPaneBank, SolidMetal, Timber, Masonry, Rock, BankCount };
    struct FImpactSet
    {
        const TCHAR* Stem;
        int32 Count;
        float Gain;
    };
    constexpr FImpactSet MaterialSets[]={
        {TEXT("Large"),3,1.f}, {TEXT("Panel"),4,.55f},
        {TEXT("TyreHit"),4,2.f}, {TEXT("Small"),2,1.f},
        {TEXT("Metal"),3,.72f}, {TEXT("Wood"),3,.76f},
        {TEXT("Brick"),3,.95f}, {TEXT("Stone"),3,.95f}
    };
    static_assert(UE_ARRAY_COUNT(MaterialSets)==BankCount);

    USoundAttenuation* PaneDirection()
    {
        static TStrongObjectPtr<USoundAttenuation> Space;
        if (!Space.IsValid())
        {
            Space.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
            auto& Rules=Space->Attenuation;
            Rules=PryorsSfx::Direction()->Attenuation;
            // A pane beside the listener must not collapse to the centre like body sounds.
            Rules.NonSpatializedRadiusStart=Rules.NonSpatializedRadiusEnd=0.f;
            Rules.bAttenuate=true;
            Rules.AttenuationShapeExtents=FVector(350.);
            Rules.FalloffDistance=4650.f;
            Rules.bAttenuateWithLPF=true;
            Rules.LPFRadiusMin=500.f;
            Rules.LPFRadiusMax=5000.f;
        }
        return Space.Get();
    }

    int32 GroupFor(uint8 Surface,bool Tyre,bool Lamp,bool CarPanel)
    {
        if (Lamp) return SmallPaneBank;
        if (Tyre) return Rubber;
        switch (Surface)
        {
        case PryorsContact::Glass: return LargePane;
        case PryorsContact::SmallGlass: return SmallPaneBank;
        case PryorsContact::Metal: return CarPanel ? Sheet : SolidMetal;
        case PryorsContact::Wood: return Timber;
        case PryorsContact::Stone: return Rock;
        case PryorsContact::Brick: return Masonry;
        default: return INDEX_NONE;
        }
    }
}

void UPryorsPanelAudio::Prepare()
{
    if (!Samples.IsEmpty() || !PryorsSfx::CanPlay(GetWorld())) return;
    static_assert(UE_ARRAY_COUNT(Remaining)==BankCount && UE_ARRAY_COUNT(Previous)==BankCount);
    Samples.SetNum(BankCount*4);
    for (int32 Group=0;Group<BankCount;++Group)
    {
        const auto& Set=MaterialSets[Group];
        for (int32 I=0;I<Set.Count;++I)
        {
            // Only the knock on the rubber. The air leaves with the burst, in APryorsCar::PlayBurst.
            const FString Path=FString::Printf(TEXT("%s%s%d.%s%d"),
                Group==Rubber ? TEXT("/Game/Pryors/Audio/Rim/") :
                (Group==LargePane || Group==SmallPaneBank) ? TEXT("/Game/Pryors/Audio/GlassBreaks/Real/") : TEXT("/Game/Pryors/Audio/Materials11/"),
                Set.Stem,I+1,Set.Stem,I+1);
            auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
            PryorsSfx::Route(Wave);
            Samples[Group*4+I]=Wave;
        }
    }
}

int32 UPryorsPanelAudio::Next(int32 Group)
{
    // Each glass break is an independent draw from its size group.
    if (Group==LargePane || Group==SmallPaneBank) return Group*4+FMath::RandHelper(MaterialSets[Group].Count);
    // Exhaust the available takes, avoiding a repeat across the cycle boundary.
    uint8& Mask=Remaining[Group];
    const int32 Size=MaterialSets[Group].Count;
    if (!Mask) Mask=uint8((1<<Size)-1);
    int32 Choices[4],Count=0;
    for (int32 I=0;I<Size;++I)
        if ((Mask & (1<<I)) && I!=Previous[Group]) Choices[Count++]=I;
    const int32 Pick=Choices[Variation.RandRange(0,Count-1)];
    Previous[Group]=Pick;
    Mask&=~(1<<Pick);
    return Group*4+Pick;
}

USoundWave* UPryorsPanelAudio::GlassBreak(UWorld* World,bool bSmall)
{
    if (!PryorsSfx::CanPlay(World)) return nullptr;
    auto* Bank=World->GetSubsystem<UPryorsPanelAudio>();
    if (!Bank) return nullptr;
    Bank->Prepare();
    return Bank->Samples[Bank->Next(bSmall ? SmallPaneBank : LargePane)].Get();
}

void UPryorsPanelAudio::NoteLocalShot(UWorld* World)
{
    if (auto* Bank=World->GetSubsystem<UPryorsPanelAudio>())
        Bank->LastShotTime=World->GetTimeSeconds();
}

float UPryorsPanelAudio::OwnLevel(float Distance)
{
    // Full up to 5 m, 7 dB less at 50 m.
    return 1.f-.55f*FMath::SmoothStep(500.f,5000.f,Distance);
}

bool UPryorsPanelAudio::Play(const UObject* Owner,uint8 Surface,bool Tyre,bool Lamp,bool CarPanel,float Level)
{
    const int32 Group=GroupFor(Surface,Tyre,Lamp,CarPanel);
    if (Group==INDEX_NONE) return false;
    auto* World=Owner->GetWorld();
    if (!PryorsSfx::CanPlay(World)) return false;
    auto* Bank=World->GetSubsystem<UPryorsPanelAudio>();
    if (!Bank) return false;
    Bank->Prepare();
    const int32 Index=Bank->Next(Group);
    auto* Wave=Bank->Samples[Index].Get();
    if (!Wave) return false;
    // Keep the existing spacing of vehicle contacts. Glass is immediate everywhere.
    const bool Spaced=Group==Sheet || Group==Rubber || Lamp;
    const float Delay=Spaced ? float(Bank->LastShotTime+.055-World->GetTimeSeconds()) : 0.f;
    const float Gain=(Lamp ? .78f : MaterialSets[Group].Gain)*Level;
    if (Delay>0.f)
    {
        FTimerHandle Timer;
        World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(Bank,[Bank,Index,Gain]()
        {
            UGameplayStatics::PlaySound2D(Bank->GetWorld(),Bank->Samples[Index].Get(),Gain);
        }),Delay,false);
    }
    else UGameplayStatics::PlaySound2D(Owner,Wave,Gain);
#if !UE_BUILD_SHIPPING
    static const bool Probe=FParse::Param(FCommandLine::Get(),TEXT("PryorsPanelProbe")) ||
        FParse::Param(FCommandLine::Get(),TEXT("PryorsMaterialsProbe"));
    if (Probe) UE_LOG(LogTemp,Display,TEXT("PRYORS_PANEL_AUDIO %s level=%.2f"),*Wave->GetName(),Level);
#endif
    return true;
}

bool UPryorsPanelAudio::PlayAt(const UObject* Owner,const FVector& Point,uint8 Surface,bool Tyre,bool Lamp,bool CarPanel)
{
    const int32 Group=GroupFor(Surface,Tyre,Lamp,CarPanel);
    if (Group==INDEX_NONE) return false;
    auto* World=Owner ? Owner->GetWorld() : nullptr;
    if (!PryorsSfx::CanPlay(World)) return false;
    const auto* PC=World->GetFirstPlayerController();
    const auto* Listener=PC ? PC->GetPawnOrSpectator() : nullptr;
    if (!Listener) return false;
    const bool Pane=Group==LargePane || Group==SmallPaneBank;
    const float Distance=float(FVector::Distance(Listener->GetActorLocation(),Point));
    if (Distance>=5000.f) return false;
    // The pane attenuation follows the camera through the tail. Do not attenuate it twice.
    const float Gain=Pane ? .14f : MaterialSets[Group].Gain*(1.f-Distance/5000.f);
    auto* Bank=World->GetSubsystem<UPryorsPanelAudio>();
    if (!Bank) return false;
    Bank->Prepare();
    const int32 Index=Bank->Next(Group);
    auto* Wave=Bank->Samples[Index].Get();
    if (!Wave) return false;
    UGameplayStatics::PlaySoundAtLocation(Owner,Wave,Point,Gain,1.f,0.f,Pane ? PaneDirection() : PryorsSfx::Direction());
#if !UE_BUILD_SHIPPING
    if (Pane && FParse::Param(FCommandLine::Get(),TEXT("PryorsMaterialsProbe")))
        UE_LOG(LogTemp,Display,TEXT("GLASS_3D %s distance=%.0f gain=%.2f"),*Wave->GetName(),Distance,Gain);
#endif
    return true;
}
