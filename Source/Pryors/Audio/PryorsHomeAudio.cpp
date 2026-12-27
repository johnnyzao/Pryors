#include "PryorsHomeAudio.h"

#include "Components/AudioComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodPlan.h"
#include "PryorsNeighbourhoodHomes.h"
#include "PryorsRaidRules.h"
#include "PryorsSfx.h"

namespace
{
    USoundWave* HomeWave(const TCHAR* Bank,const FString& Name)
    {
        auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Audio/%s/%s.%s"),Bank,*Name,*Name),nullptr,LOAD_NoWarn);
        PryorsSfx::Route(Wave);
        return Wave;
    }

    // Wind, leaves and crickets, by day and by night.
    struct FBed { const TCHAR* Name; float Day,Night; };
    constexpr FBed Beds[]={{TEXT("Street_Breeze"),.120f,.101f},{TEXT("Street_Leaves"),.090f,.071f},{TEXT("Street_Crickets"),0,.113f}};
    constexpr const TCHAR* Animals[]={TEXT("Robin"),TEXT("Blackbird"),TEXT("Tit"),TEXT("Sparrow"),TEXT("Dove"),TEXT("Owl")};
    constexpr int32 Owl=UE_ARRAY_COUNT(Animals)-1, Takes=4;

    // Levels in dB and low passes in Hz of each place.
    struct FMuffle { float Bed,BedPass,Beasts,BeastPass; };
    constexpr FMuffle Muffles[]={{0,20000,0,20000},{-7,700,-10,2600},{-10,450,-15,1800},{-80,450,-80,1800}};
    float Gain(float Decibels) { return Decibels<=-80 ? 0 : FMath::Pow(10.f,Decibels/20); }

    // A roof alone could be a bridge or awning. Require shelter on several sides too.
    bool CityInterior(UWorld& World,const FVector& Ears)
    {
        const FCollisionObjectQueryParams Walls(ECC_WorldStatic);
        const auto Blocked=[&](FVector Offset)
        {
            return World.LineTraceTestByObjectType(Ears,Ears+Offset,Walls);
        };
        if (!Blocked({0,0,1100})) return false;
        int32 Sides=0;
        for (const FVector& Ray : {FVector(1600,0,0),FVector(-1600,0,0),FVector(0,1600,0),FVector(0,-1600,0)})
            Sides+=Blocked(Ray);
        return Sides>=3;
    }
}

void FPryorsHomeAudio::Lift(UWorld& World,const FVector& At,ELift Cue)
{
    constexpr const TCHAR* Names[]={TEXT("Lift_Button"),TEXT("Lift_DoorsShut"),TEXT("Lift_Start"),TEXT("Lift_Stop"),TEXT("Lift_DoorsOpen")};
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LIFT_SOUND %s"),Names[int32(Cue)]);
    if (!PryorsSfx::CanPlay(&World)) return;
    if (auto* Wave=HomeWave(TEXT("Lift"),Names[int32(Cue)]))
        UGameplayStatics::PlaySoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,.14f,1.f,0.f,PryorsSfx::Direction());
}

void FPryorsHomeAudio::Door(UWorld& World,const FVector& At,bool bOpen)
{
    UE_LOG(LogTemp,Display,TEXT("PRYORS_DOOR_SOUND open=%d"),bOpen);
    if (!PryorsSfx::CanPlay(&World)) return;
    if (auto* Wave=HomeWave(TEXT("Doors"),bOpen ? TEXT("Door_Open") : TEXT("Door_Close")))
        UGameplayStatics::PlaySoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,.14f,1.f,0.f,PryorsSfx::Direction());
}

UAudioComponent* FPryorsHomeAudio::GarageDoor(UWorld& World,const FVector& At,bool bOpen,float TravelSeconds)
{
    const TCHAR* Name=bOpen ? TEXT("GarageDoor_Open") : TEXT("GarageDoor_Close");
    UE_LOG(LogTemp,Display,TEXT("PRYORS_GARAGE_DOOR_SOUND %s"),Name);
    if (!PryorsSfx::CanPlay(&World)) return nullptr;
    auto* Wave=HomeWave(TEXT("GarageDoors"),Name);
    // Match the recorded end stop to the last frame and let its short tail decay.
    const float Pitch=(bOpen ? 2.06f : 2.f)/TravelSeconds;
    return Wave ? UGameplayStatics::SpawnSoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,.14f,Pitch,0.f,PryorsSfx::Direction()) : nullptr;
}

UAudioComponent* FPryorsHomeAudio::Gate(UWorld& World,const FVector& At,EGate Cue)
{
    constexpr const TCHAR* Names[]={TEXT("Gate_Run"),TEXT("Gate_Stop"),TEXT("Gate_Lock"),TEXT("Box_Block")};
    UE_LOG(LogTemp,Display,TEXT("PRYORS_GATE_SOUND %s"),Names[int32(Cue)]);
    if (!PryorsSfx::CanPlay(&World)) return nullptr;
    auto* Wave=HomeWave(TEXT("Gate"),Names[int32(Cue)]);
    return Wave ? UGameplayStatics::SpawnSoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,.14f,1.f,0.f,PryorsSfx::Direction()) : nullptr;
}

FPryorsHomeAudio::EPlace FPryorsHomeAudio::PlaceOf(const FVector& Ears)
{
    using namespace PryorsNeighbourhoodPlan;
    const auto Inside=[&Ears](int32 Kind,const FTransform& Frame)
    {
        const FVector P=Frame.InverseTransformPosition(Ears)/100;
        if (P.Z<-1 || P.Z>4) return Outside;
        const auto& H=Home[Kind];
        const auto& C=H.Container;
        if (P.X>C.X0 && P.X<C.X1 && P.Y>C.Y0 && P.Y<C.Y1) return Container;
        // The walls between two rooms count as the house too.
        for (const auto& R : H.Rooms) if (P.X>R.X0-.2 && P.X<R.X1+.2 && P.Y>R.Y0-.2 && P.Y<R.Y1+.2) return House;
        return Outside;
    };
    if (const EPlace Mine=Inside(PryorsNeighbourhood::Chosen(),FTransform::Identity); Mine!=Outside) return Mine;
    for (const auto& Trial : PryorsRaidRules::Trials)
        if (const EPlace Theirs=Inside(Trial.Kind,PryorsNeighbourhood::PlotFrame(Trial.Plot)); Theirs!=Outside) return Theirs;
    return Outside;
}

void FPryorsHomeAudio::Tick(UWorld& World,const FVector& Ears,bool bUnderground,float Dt)
{
    if (!PryorsSfx::CanPlay(&World)) return;
    const bool bNight=PryorsNeighbourhood::IsNight(World);
    if ((NextLook-=Dt)<=0) { NextLook=.2f; Place=PlaceOf(Ears); }
    Street(World,Ears,bUnderground ? Underground : Place,bNight,Dt);
}

void FPryorsHomeAudio::StartCity(AActor& Owner)
{
    UWorld* World=Owner.GetWorld();
    if (!PryorsSfx::CanPlay(World)) return;
    const FString Map=World->GetMapName();
    if (!Map.EndsWith(TEXT("PortoGaia")) && !Map.EndsWith(TEXT("Marina")) && !Map.EndsWith(TEXT("TestZone"))) return;
    // One local mix per world. The game state's own tick sleeps between bullet trails.
    auto Mix=MakeShared<FPryorsHomeAudio>();
    Mix->NextTruck=FMath::FRandRange(7.f,12.f);
    FTimerHandle Timer;
    constexpr float Period=.05f;
    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(&Owner,[World,Mix]()
    {
        auto* PC=World->GetFirstPlayerController();
        if (!PC || !PC->IsLocalController() || !PC->GetViewTarget()) return;
        FVector Ears,Front,Right;
        PC->GetAudioListenerPosition(Ears,Front,Right);
        if ((Mix->NextLook-=Period)<=0)
        {
            Mix->NextLook=.2f;
            Mix->Place=CityInterior(*World,Ears) ? House : Outside;
        }
        Mix->Street(*World,Ears,Mix->Place,false,Period);
        Mix->Traffic(*World,Ears,Period);
    }),Period,true);
}

void FPryorsHomeAudio::Street(UWorld& World,const FVector& Ears,EPlace Now,bool bNight,float Dt)
{
    const auto& To=Muffles[Now];
    if (!bBegun) { bBegun=true; bWasNight=bNight; Night=bNight; Bed=Gain(To.Bed); Beasts=Gain(To.Beasts); BedPass=To.BedPass; BeastPass=To.BeastPass; }
    // From day to night in 8 s, and through a door in .6 s.
    Night=FMath::FInterpConstantTo(Night,bNight ? 1.f : 0.f,Dt,1/8.f);
    const float Step=FMath::Min(1.f,Dt*3/.6f);
    Bed+=(Gain(To.Bed)-Bed)*Step;
    Beasts+=(Gain(To.Beasts)-Beasts)*Step;
    BedPass*=FMath::Pow(To.BedPass/BedPass,Step);
    BeastPass*=FMath::Pow(To.BeastPass/BeastPass,Step);

    for (int32 I=0;I<UE_ARRAY_COUNT(Beds);++I)
    {
        const float Level=FMath::Lerp(Beds[I].Day,Beds[I].Night,Night)*Bed;
        auto* Loop=Loops[I].Get();
        if (Level<.0005f)
        {
            // Nothing is left playing under the ground, nor the crickets by day.
            if (Loop) { Loop->Stop(); Loops[I].Reset(); }
            continue;
        }
        if (!Loop)
        {
            auto* Wave=HomeWave(TEXT("Ambience"),Beds[I].Name);
            if (!Wave) continue;
            Loop=UGameplayStatics::SpawnSound2D(&World,Wave,Level,1.f,0.f);
            if (!Loop) continue;
            Loop->SetLowPassFilterEnabled(true);
            Loops[I]=Loop;
        }
        Loop->SetVolumeMultiplier(Level);
        Loop->SetLowPassFilterFrequency(BedPass);
    }

    if (auto* Singing=Bird.Get())
    {
        Singing->SetVolumeMultiplier(BirdLevel*Beasts);
        Singing->SetLowPassFilterFrequency(FMath::Min(BeastPass,BirdPass));
    }
    if (bNight!=bWasNight) { bWasNight=bNight; NextAnimal=bNight ? 10 : 4; }
    if ((NextAnimal-=Dt)>0) return;
    NextAnimal=bNight ? FMath::FRandRange(35.f,80.f) : FMath::FRandRange(4.f,11.f);
    if (Beasts>.02f) Animal(World,Ears,bNight);
}

// One at a time, somewhere around the player. Never the same species twice in a row by day, never the same take.
void FPryorsHomeAudio::Animal(UWorld& World,const FVector& Ears,bool bNight)
{
    int32 Kind=Owl;
    if (!bNight) { Kind=FMath::RandHelper(LastKind>=0 && LastKind<Owl ? Owl-1 : Owl); if (LastKind>=0 && LastKind<Owl && Kind>=LastKind) ++Kind; }
    int32 Take=FMath::RandHelper(LastTake[Kind]<0 ? Takes : Takes-1);
    if (LastTake[Kind]>=0 && Take>=LastTake[Kind]) ++Take;
    LastKind=Kind;
    LastTake[Kind]=Take;
    auto* Wave=HomeWave(TEXT("Ambience"),FString::Printf(TEXT("Street_%s_%d"),Animals[Kind],Take+1));
    if (!Wave) return;
    const float Far=FMath::FRand();
    const FVector At=Ears+FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::Lerp(1500.f,4500.f,Far)+FVector(0,0,FMath::FRandRange(400.f,1000.f));
    BirdLevel=(Kind==Owl ? .113f : .127f)*Gain(-8*Far);
    BirdPass=FMath::Lerp(12000.f,4500.f,Far);
    const float Level=BirdLevel*Beasts;
    auto* Voice=UGameplayStatics::SpawnSoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,Level,FMath::Pow(2.f,FMath::FRandRange(-1.f,1.f)/12),0.f,PryorsSfx::Direction());
    if (!Voice) return;
    Voice->SetLowPassFilterEnabled(true);
    Voice->SetLowPassFilterFrequency(FMath::Min(BeastPass,BirdPass));
    Bird=Voice;
}

void FPryorsHomeAudio::Traffic(UWorld& World,const FVector& Ears,float Dt)
{
    if ((NextTruck-=Dt)<=0)
    {
        NextTruck=FMath::FRandRange(24.f,48.f);
        // The distant pass is already band-limited to 700 Hz. Keep it well beyond playable engines.
        auto* Wave=PryorsSfx::Load(TEXT("Cave_Street"));
        if (!Wave) return;
        const FVector At=Ears+FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(8000.f,13000.f);
        TruckLevel=FMath::FRandRange(.45f,.68f);
        Truck=UGameplayStatics::SpawnSoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,TruckLevel*Bed,
            FMath::FRandRange(.90f,1.08f),0.f,PryorsSfx::Direction(true));
        if (Truck.IsValid()) Truck->SetLowPassFilterEnabled(true);
    }
    if (auto* Passing=Truck.Get())
    {
        Passing->SetVolumeMultiplier(TruckLevel*Bed);
        Passing->SetLowPassFilterFrequency(FMath::Clamp(BedPass*.5f,350.f,20000.f));
    }
}
