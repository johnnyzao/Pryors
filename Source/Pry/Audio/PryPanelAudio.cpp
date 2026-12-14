#include "PryPanelAudio.h"
#include "PryContact.h"
#include "PrySfx.h"
#include "TimerManager.h"

void UPryPanelAudio::Prepare()
{
    if (!Samples.IsEmpty() || !PrySfx::CanPlay(GetWorld())) return;
    Samples.Reserve(16);
    for (const TCHAR* Material : {TEXT("Glass"),TEXT("Panel"),TEXT("Tyre"),TEXT("Lamp")})
        for (int32 I=1;I<=4;++I)
        {
            const FString Path=FString::Printf(TEXT("%s%s%d.%s%d"),
                FCString::Strcmp(Material,TEXT("Lamp"))==0 ? TEXT("/Game/Pry/Audio/FaroisV1/") : TEXT("/Game/Pry/Audio/PaineisV4/"),Material,I,Material,I);
            auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
            PrySfx::Route(Wave);
            Samples.Add(Wave);
        }
}

int32 UPryPanelAudio::Next(int32 Group)
{
    // Exhaust all four takes before refilling, without repeating across the boundary.
    uint8& Mask=Remaining[Group];
    if (!Mask) Mask=15;
    int32 Choices[4],Count=0;
    for (int32 I=0;I<4;++I)
        if ((Mask & (1<<I)) && I!=Previous[Group]) Choices[Count++]=I;
    const int32 Pick=Choices[Variation.RandRange(0,Count-1)];
    Previous[Group]=Pick;
    Mask&=~(1<<Pick);
    return Group*4+Pick;
}

void UPryPanelAudio::NoteLocalShot(UWorld* World)
{
    if (auto* Bank=World->GetSubsystem<UPryPanelAudio>())
        Bank->LastShotTime=World->GetTimeSeconds();
}

bool UPryPanelAudio::Play(const UObject* Owner,uint8 Surface,bool Tyre,bool Lamp)
{
    if (Surface!=PryContact::Glass && Surface!=PryContact::Metal) return false;
    auto* World=Owner->GetWorld();
    if (!PrySfx::CanPlay(World)) return false;
    auto* Bank=World->GetSubsystem<UPryPanelAudio>();
    if (!Bank) return false;
    Bank->Prepare();
    const bool Glass=Surface==PryContact::Glass;
    const int32 Index=Bank->Next(Lamp ? 3 : Tyre ? 2 : Glass ? 0 : 1);
    auto* Wave=Bank->Samples[Index].Get();
    if (!Wave) return false;
    // Give the impact room after the local transient. Network travel already
    // separates the two sounds, so never add the full offset a second time.
    const float Delay=Glass && !Lamp ? 0.f : float(Bank->LastShotTime+.055-World->GetTimeSeconds());
    const float Gain=Lamp ? 1.6f : Tyre ? 2.f : Glass ? 1.f : 2.512f; // Metal at +8 dB before the existing impact bus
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
    static const bool Probe=FParse::Param(FCommandLine::Get(),TEXT("PryPanelProbe"));
    if (Probe) UE_LOG(LogTemp,Display,TEXT("PRY_PANEL_AUDIO %s"),*Wave->GetName());
#endif
    return true;
}
