#include "PryorsPortoCafe.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "CollisionShape.h"
#include "TimerManager.h"

namespace PortoC1Test { void Observe(UWorld&,const FTransform&); void Start(UWorld&,const FTransform&); }

void UPryorsPortoCafe::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    const FTransform Site(FRotator(0,33.25492765,0),FVector(-12530,-18668,507.107215));
    auto* Model=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/PortoC1/SM_C1Structure.SM_C1Structure"));
    if (!Model) { UE_LOG(LogTemp,Error,TEXT("C1 missing cafe mesh")); return; }
    // Both peers build the cafe locally. Movement corrections need a stable floor path.
    FActorSpawnParameters Params;
    Params.Name=TEXT("PortoC1Hall");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Site,Params);
    if (!Hall) return;
    Hall->SetNetAddressable();
    auto* Mesh=Hall->GetStaticMeshComponent();
    Mesh->SetNetAddressable();
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetStaticMesh(Model);
    Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoC1"));
    Hall->FinishSpawning(Site);
    Mesh->SetMobility(EComponentMobility::Static);

    // Remove only the original block and window strips at index 15. Retain the roof.
    int32 Removed=0;
    for (TActorIterator<APryorsScenery> It(&World);It;++It)
    {
        auto* Parts=It->Pieces.Get();
        if (!Parts || !Parts->GetStaticMesh() || Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
        TArray<int32> Indices;
        for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
        {
            FTransform T;
            if (!Parts->GetInstanceTransform(I,T,true)) continue;
            const FVector P=Site.InverseTransformPosition(T.GetLocation());
            if (FMath::Abs(P.X)>2101 || FMath::Abs(P.Y)>954) continue;
            const FVector S=T.GetScale3D();
            const bool Body=P.Equals(FVector(0,0,662.3428),1.) && S.Equals(FVector(41.99756,19.00180,16.933),.01);
            const bool Pane=FMath::Abs(FMath::Abs(P.Y)-952)<1 &&
                (FMath::Abs(P.Z-633.993)<1 || FMath::Abs(P.Z-968.993)<1 || FMath::Abs(P.Z-1303.993)<1) &&
                S.Equals(FVector(1.2,.12,1.85),.01);
            if (Body || Pane) Indices.Add(I);
        }
        if (Indices.Num() && Parts->RemoveInstances(Indices)) Removed+=Indices.Num();
    }
    if (World.GetNetMode()!=NM_DedicatedServer)
    {
        for (int32 X : {-1550,-550,550,1550})
        for (int32 Y : {-485,460})
        {
            auto* Light=NewObject<UPointLightComponent>(Hall);
            Light->SetupAttachment(Mesh);
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetRelativeLocation(FVector(X,Y,325));
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetIntensity(125.f);
            Light->SetLightColor(FLinearColor(1.f,.84f,.66f));
            Light->SetAttenuationRadius(870.f);
            Light->MaxDrawDistance=3500;
            Light->RegisterComponent();
        }
    }
    UE_LOG(LogTemp,Display,TEXT("Porto C1 installed at %s removed=%d expected=67"),*Hall->GetActorLocation().ToString(),Removed);
#if !UE_BUILD_SHIPPING
    if (World.GetNetMode()==NM_Client && FParse::Param(FCommandLine::Get(),TEXT("PryorsC1Pair"))) PortoC1Test::Observe(World,Site);
    if (World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsC1Pair"))) PortoC1Test::Start(World,Site);
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsC1Check")) ||
        (World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsC1Pair"))))
    {
        FTimerHandle EntranceTimer;
        World.GetTimerManager().SetTimer(EntranceTimer,FTimerDelegate::CreateWeakLambda(Hall,[&World,Mesh,Site,Removed]()
        {
            int32 Failures=Removed==67 ? 0 : 1;
            const auto Capsule=FCollisionShape::MakeCapsule(40.f,92.f);
            for (const int32 Side : {-1,1})
            {
                FVector Previous=FVector::ZeroVector;
                for (int32 Step=-10; Step<=104; ++Step)
                {
                    const FVector Base=Site.TransformPosition(FVector(Side*85,950.09-Step*10,0));
                    FHitResult Hit;
                    if (!World.LineTraceSingleByChannel(Hit,Base+FVector(0,0,50),Base-FVector(0,0,50),ECC_Pawn))
                    {
                        ++Failures;
                        continue;
                    }
                    const FVector Here=Hit.ImpactPoint+FVector(0,0,96);
                    if (Step>0 && Hit.GetComponent()!=Mesh) ++Failures;
                    if (Step>-10 && (FMath::Abs(Here.Z-Previous.Z)>3 ||
                        World.SweepTestByChannel(Previous,Here,FQuat::Identity,ECC_Pawn,Capsule) ||
                        World.SweepTestByChannel(Here,Previous,FQuat::Identity,ECC_Pawn,Capsule))) ++Failures;
                    Previous=Here;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("Porto C1 entrance failures=%d"),Failures);
        }),.25f,false);
    }
#endif
}
