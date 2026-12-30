#include "PryorsHomeAudio.h"
#include "PlacesPhone.h"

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

    // Waterfront edges from Assets/Maps/*/plan.json (terra, metres). The water plane tops out at -1.7 m.
    FVector ClosestShore(const FVector& Ears,bool bPorto)
    {
        static const FVector2D Porto[]={
            {128,393},{93,405},{67,405},{42,402},{-15,410},{-69,416},
            {-112,418},{-163,419},{-214,413},{-287,391},{-356,379},
        };
        static const FVector2D Gaia[]={
            {-356,663},{-287,666},{-214,659},{-163,647},{-112,633},{-69,620},
            {-15,605},{42,596},{67,586},{93,584},{137,578},{191,559},
        };
        static const FVector2D Island[]={
            {-520,554},{-549.641,564.5},{-569.812,575},{-575.516,585.5},{-578.75,596},{-581.516,606.5},
            {-583.812,617},{-585.641,627.5},{-587,638},{-587.891,648.5},{-588.312,659},{-588.266,669.5},
            {-587.75,680},{-586.766,690.5},{-585.312,701},{-564.391,711.5},{-540,722},{-502,722},
            {-493.391,711.5},{-483.312,701},{-482.766,690.5},{-483.75,680},{-484.266,669.5},{-484.312,659},
            {-483.891,648.5},{-486,638},{-481.641,627.5},{-479.812,617},{-477.516,606.5},{-474.75,596},
            {-471.516,585.5},{-467.812,575},{-475.641,564.5},{-484,554},{-520,554},
        };
        static const FVector2D Peninsula[]={
            {-41.9675,1362.87},{-5.91228,1392.73},{27.3178,1436.46},{9.42466,1504.4},{-22.7291,1529.02},{-70.6234,1535.27},
            {-126.993,1553.37},{-202.467,1532.78},{-272.694,1518.32},{-335.926,1502.11},{-410.592,1473.32},{-490.506,1438.41},
            {-544.858,1406.25},{-603.38,1347.13},{-602.708,1285.78},
        };
        FVector Best=FVector::ZeroVector;
        double Distance=TNumericLimits<double>::Max();
        const auto Check=[&](TConstArrayView<FVector2D> Edge)
        {
            for (int32 I=1;I<Edge.Num();++I)
            {
                const FVector At=FMath::ClosestPointOnSegment(Ears,FVector(Edge[I-1]*100.,-170.),FVector(Edge[I]*100.,-170.));
                const double D=FVector::DistSquared(Ears,At);
                if (D<Distance) { Best=At; Distance=D; }
            }
        };
        if (bPorto) { Check(Porto); Check(Gaia); Check(Island); }
        else Check(Peninsula);
        return Best;
    }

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
        UGameplayStatics::PlaySoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,.14f,1.f,0.f,PryorsSfx::Fading(400.f,2000.f,true));
}

UAudioComponent* FPryorsHomeAudio::GarageDoor(UWorld& World,const FVector& At,bool bOpen,float TravelSeconds)
{
    const TCHAR* Name=bOpen ? TEXT("GarageDoor_Open") : TEXT("GarageDoor_Close");
    UE_LOG(LogTemp,Display,TEXT("PRYORS_GARAGE_DOOR_SOUND %s"),Name);
    if (!PryorsSfx::CanPlay(&World)) return nullptr;
    auto* Wave=HomeWave(TEXT("GarageDoors"),Name);
    // Match the recorded end stop to the last frame and let its short tail decay.
    const float Pitch=(bOpen ? 2.06f : 2.f)/TravelSeconds;
    return Wave ? UGameplayStatics::SpawnSoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,.14f,Pitch,0.f,PryorsSfx::Fading(500.f,3500.f,true)) : nullptr;
}

UAudioComponent* FPryorsHomeAudio::Gate(UWorld& World,const FVector& At,EGate Cue)
{
    constexpr const TCHAR* Names[]={TEXT("Gate_Run"),TEXT("Gate_Stop"),TEXT("Gate_Lock"),TEXT("Box_Block")};
    UE_LOG(LogTemp,Display,TEXT("PRYORS_GATE_SOUND %s"),Names[int32(Cue)]);
    if (!PryorsSfx::CanPlay(&World)) return nullptr;
    auto* Wave=HomeWave(TEXT("Gate"),Names[int32(Cue)]);
    return Wave ? UGameplayStatics::SpawnSoundAtLocation(&World,Wave,At,FRotator::ZeroRotator,.14f,1.f,0.f,PryorsSfx::Fading(600.f,6000.f,true)) : nullptr;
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
    if (!PryorsNeighbourhood::Vacant(PryorsNeighbourhood::ResidentIndex()))
        if (const EPlace Mine=Inside(PryorsNeighbourhood::Chosen(),FTransform::Identity); Mine!=Outside) return Mine;
    for (const auto& Trial : PryorsRaidRules::Trials)
    {
        const int32 Index=PryorsNeighbourhood::TrialIndex(Trial.Plot);
        if (PryorsNeighbourhood::Vacant(Index)) continue;
        if (const EPlace Theirs=Inside(Trial.Kind,PryorsNeighbourhood::PlotFrame(Index)); Theirs!=Outside) return Theirs;
    }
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
    // The street recording already includes traffic and birds. Keep the private neighbourhood separate.
    auto Mix=MakeShared<FPryorsHomeAudio>();
    const bool bPorto=Map.EndsWith(TEXT("PortoGaia")), bMarina=Map.EndsWith(TEXT("Marina"));
    const FVector Centre=bPorto ? FVector(-10100,40350,400) : bMarina ? FVector(-22110,108546,400) : FVector::ZeroVector;
    FTimerHandle Timer;
    constexpr float Period=.05f;
    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(&Owner,[World,Mix,bPorto,bMarina,Centre]()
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
        Mix->UpdateShelter(Mix->Place,false,Period);
        Mix->CityLoop(*World,0,Centre,160000.f,200000.f);
        if (!bPorto && !bMarina) return;
        const FVector Shore=ClosestShore(Ears,bPorto);
        constexpr float Reach=6000.f;
        if (FVector::DistSquared(Ears,Shore)<FMath::Square(Reach))
            Mix->CityLoop(*World,1,Shore,1200.f,Reach);
        else if (auto* Surf=Mix->Loops[1].Get())
        {
            Surf->Stop();
            Mix->Loops[1].Reset();
        }
    }),Period,true);
}

void FPryorsHomeAudio::UpdateShelter(EPlace Now,bool bNight,float Dt)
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
}

void FPryorsHomeAudio::Street(UWorld& World,const FVector& Ears,EPlace Now,bool bNight,float Dt)
{
    UpdateShelter(Now,bNight,Dt);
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

void FPryorsHomeAudio::CityLoop(UWorld& World,int32 Slot,const FVector& At,float NearCm,float FarCm)
{
    const float Level=.14f*Bed;
    auto* Voice=Loops[Slot].Get();
    if (!Voice)
    {
        Voice=PlacesPhone::Play(World,4+Slot,At,Level,NearCm,FarCm);
        if (!Voice) return;
        Voice->SetLowPassFilterEnabled(true);
        Loops[Slot]=Voice;
    }
    else if (Slot==1) Voice->SetWorldLocation(At);
    Voice->SetVolumeMultiplier(Level);
    Voice->SetLowPassFilterFrequency(BedPass);
}
