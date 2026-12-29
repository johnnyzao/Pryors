#include "PryorsPortoN1.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "TimerManager.h"

#if !UE_BUILD_SHIPPING
namespace PortoN1Test { void Check(UWorld& World); }
#endif

namespace PortoN1
{
    // River layout building 40. Blender Y points into the room, opposite Unreal local Y.
    static FTransform Site()
    {
        return FTransform(FRotator(0,154.7205986196,0),FVector(-26286,25865.5,1438));
    }

    static bool IsPart(const FTransform& Instance,const FTransform& Frame)
    {
        const FVector P=Frame.InverseTransformPosition(Instance.GetLocation());
        const FVector S=Instance.GetScale3D();
        if (FMath::Abs(P.X)>3001 || FMath::Abs(P.Y)>1360) return false;
        if (P.Equals(FVector(0,0,583.2),1.) && S.Equals(FVector(59.995,26.996,16.23),.02)) return true;
        if (FMath::Abs(P.X)<1 && FMath::Abs(FMath::Abs(P.Y)-674.9)<1 &&
            FMath::Abs(P.Z-1459.7)<1 && S.Equals(FVector(13.86,60.345,.24),.03)) return true;
        const double Step=5999.54/17.;
        return FMath::Abs(FMath::Abs(P.Y)-1352.5)<1 && FMath::Abs(P.X)<2900 &&
            FMath::Abs(P.X-Step*FMath::RoundToInt(P.X/Step))<1 &&
            (FMath::Abs(P.Z-854.7)<1 || FMath::Abs(P.Z-1189.7)<1) &&
            S.Equals(FVector(1.2,.12,1.85),.01);
    }

    static void Light(AActor& Hall)
    {
        for (int32 X : {-2350,-1000,0,1000,2350})
        for (int32 Y : {-750,750})
        {
            auto* Lamp=NewObject<UPointLightComponent>(&Hall);
            Lamp->SetupAttachment(Hall.GetRootComponent());
            Lamp->SetMobility(EComponentMobility::Movable);
            Lamp->SetRelativeLocation(FVector(X,Y,440));
            Lamp->SetCastShadows(false);
            Lamp->SetIntensityUnits(ELightUnits::Lumens);
            Lamp->SetIntensity(2300);
            Lamp->SetLightColor(FLinearColor(1.f,.61f,.32f));
            Lamp->SetAttenuationRadius(950);
            Lamp->SetSourceRadius(22);
            Lamp->MaxDrawDistance=4300;
            Lamp->RegisterComponent();
        }
    }

#if !UE_BUILD_SHIPPING
    static void Check(UWorld& World,const FTransform& Frame)
    {
        bool Clear=true;
        const auto Point=[&](double X,double Y,double Z){return Frame.TransformPosition(FVector(X,Y,Z));};
        const auto Shape=FCollisionShape::MakeCapsule(40,92);
        for (int32 Side : {-1,1})
        {
            const FVector Points[]={Point(Side*75,1630,104),Point(Side*75,1200,104),
                Point(Side*75,700,104),Point(Side*2350,700,104),Point(Side*2350,-700,104),
                Point(Side*75,-700,104),Point(Side*75,700,104)};
            for (int32 I=1;I<int32(UE_ARRAY_COUNT(Points));++I)
            {
                for (int32 Reverse : {0,1})
                {
                    FHitResult Hit;
                    if (World.SweepSingleByChannel(Hit,Points[I-1+Reverse],Points[I-Reverse],
                        FQuat::Identity,ECC_Pawn,Shape))
                    {
                        UE_LOG(LogTemp,Warning,TEXT("N1 obstruction side=%d segment=%d reverse=%d actor=%s"),
                            Side,I,Reverse,*GetNameSafe(Hit.GetActor()));
                        Clear=false;
                    }
                }
            }
            for (int32 Y=-700;Y<=1600;Y+=25)
            {
                FHitResult Ground;
                if (!World.LineTraceSingleByChannel(Ground,Point(Side*75,Y,75),Point(Side*75,Y,-25),ECC_Visibility)
                    || FMath::Abs(Ground.ImpactPoint.Z-1438)>7) Clear=false;
            }
        }
        UE_LOG(LogTemp,Display,TEXT("N1 static capsule routes %s"),Clear?TEXT("PASS"):TEXT("FAIL"));
    }
#endif
}

void UPryorsPortoN1::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    const FTransform Frame=PortoN1::Site();
    const bool Visual=World.GetNetMode()!=NM_DedicatedServer;
    auto* Structure=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoN1/SM_N1Structure.SM_N1Structure"));
    auto* Fittings=Visual?LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoN1/SM_N1Fittings.SM_N1Fittings")):nullptr;
    if (!Structure || (Visual && !Fittings))
    {
        UE_LOG(LogTemp,Error,TEXT("N1 missing imported venue"));
        return;
    }
    TMap<UHierarchicalInstancedStaticMeshComponent*,TArray<int32>> Removals;
    int32 Count=0;
    for (TActorIterator<APryorsScenery> It(&World);It;++It)
    {
        auto* Parts=It->Pieces.Get();
        if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
        for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
        {
            FTransform Instance;
            if (Parts->GetInstanceTransform(I,Instance,true) && PortoN1::IsPart(Instance,Frame))
            {
                Removals.FindOrAdd(Parts).Add(I);
                ++Count;
            }
        }
    }
    if (Count!=71 && Count!=0)
    {
        UE_LOG(LogTemp,Error,TEXT("N1 unexpected shell count %d"),Count);
        return;
    }
    FActorSpawnParameters Params;
    Params.Name=TEXT("PryorsPortoN1Floor");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Frame,Params);
    if (!Hall) return;
    Hall->SetNetAddressable();
    auto* Body=Hall->GetStaticMeshComponent();
    Body->SetMobility(EComponentMobility::Movable);
    Body->SetStaticMesh(Structure);
    Body->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoN1"));
    Hall->FinishSpawning(Frame);
    Body->SetMobility(EComponentMobility::Static);
    for (auto& Pair : Removals)
    {
        if (!Pair.Key->RemoveInstances(Pair.Value))
            UE_LOG(LogTemp,Error,TEXT("N1 could not remove old frontage"));
    }
    if (Visual)
    {
        auto* Details=NewObject<UStaticMeshComponent>(Hall);
        Details->SetupAttachment(Body);
        Details->SetMobility(EComponentMobility::Movable);
        Details->SetStaticMesh(Fittings);
        Details->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Details->RegisterComponent();
        PortoN1::Light(*Hall);
    }
    UE_LOG(LogTemp,Display,TEXT("N1 placed at %s shell=%d"),*Frame.GetLocation().ToString(),Count);
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsN1Check")))
    {
        // Let the map's static collision finish registering before the first traces.
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Frame]()
        {
            PortoN1::Check(World,Frame);
        }),1.f,false);
    }
    PortoN1Test::Check(World);
#endif
}

