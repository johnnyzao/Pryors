#include "PryorsPortoH3.h"
#include "PryorsMaps.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#if !UE_BUILD_SHIPPING
#include "PryorsFieldCache.h"
#include "PryorsPerspective.h"
#include "Misc/CommandLine.h"
#include "TimerManager.h"
namespace PortoH3Test
{
    void Start(UWorld& World,const FTransform& Site);
    void Observe(UWorld& World,const FTransform& Site);
}
#endif

void UPryorsPortoH3::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World) || !PryorsMaps::HasSite(&World,3)) return;
    // The local tier-one builder uses this tag to skip only its cube shell.
    // It still supplies all three original points to the replicated house.
    const FName SiteTag(TEXT("PryorsTierOne_3"));
    const FName HouseTag(TEXT("PortoH3"));
    AActor* Previous=nullptr;
    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        if (It->ActorHasTag(HouseTag)) return;
        if (It->ActorHasTag(SiteTag))
        {
            if (!Cast<UInstancedStaticMeshComponent>(It->GetRootComponent())) return;
            Previous=*It;
        }
    }
    auto* Model=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Homes/PortoH3/SM_PortoH3.SM_PortoH3"));
    if (!Model)
    {
        UE_LOG(LogTemp,Error,TEXT("Porto H3 mesh unavailable, keeping tier-one fallback"));
        return;
    }
    const FTransform At=PryorsMaps::Site(&World,3,FVector::ZeroVector);
    FActorSpawnParameters Params;
    Params.Name=TEXT("PryorsPortoH3Floor");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Home=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),At,Params);
    if (!Home) return;
    Home->SetNetAddressable();
    auto* Mesh=Home->GetStaticMeshComponent();
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetStaticMesh(Model);
    Mesh->SetGenerateOverlapEvents(false);
    Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    Home->Tags.Add(SiteTag);
    Home->Tags.Add(HouseTag);
    Home->FinishSpawning(At);
    // Both peers build this floor locally. Keep character corrections in world space.
    Mesh->SetMobility(EComponentMobility::Static);
    if (Previous) Previous->Destroy();
    if (World.GetNetMode()!=NM_DedicatedServer)
    {
        for (const FVector& P : {FVector(0,0,278),FVector(-800,-470,263),FVector(-800,470,263),
                                 FVector(800,-470,263),FVector(800,470,263)})
        {
            auto* Lamp=NewObject<UPointLightComponent>(Home);
            Lamp->SetupAttachment(Mesh);
            Lamp->SetRelativeLocation(P);
            Lamp->SetCastShadows(false);
            Lamp->SetAttenuationRadius(645.f);
            Lamp->SetIntensity(850.f);
            Lamp->SetLightColor(FLinearColor(1.f,.88f,.74f));
            Lamp->RegisterComponent();
        }
    }
    UE_LOG(LogTemp,Display,TEXT("Porto H3 site 3 loaded at %s"),*At.ToString());
#if !UE_BUILD_SHIPPING
    if (World.GetNetMode()==NM_Client && FParse::Param(FCommandLine::Get(),TEXT("PryorsH3Observe")) &&
        FParse::Param(FCommandLine::Get(),TEXT("unattended")) && FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))
        PortoH3Test::Observe(World,At);
    if (World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsH3Pair")) &&
        FParse::Param(FCommandLine::Get(),TEXT("unattended")) && FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))
    {
        FString Address;
        if (FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),Address) && Address==TEXT("127.0.0.1"))
            PortoH3Test::Start(World,At);
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsH3Check")))
    {
        FTimerHandle Handle;
        World.GetTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(Home,[Home,At]()
        {
            UWorld* W=Home->GetWorld();
            int32 Houses=0,Caches=0,Blocked=0;
            for (TActorIterator<AActor> It(W); It; ++It)
                if (It->ActorHasTag(TEXT("PryorsTierOne_3"))) ++Houses;
            for (TActorIterator<APryorsFieldCache> It(W); It; ++It)
                if (It->HeistSite==3 && It->FurnitureIndex>=0) ++Caches;
            auto Check=[&](FVector A,FVector B)
            {
                FHitResult Hit;
                if (W->SweepSingleByChannel(Hit,At.TransformPosition(A),At.TransformPosition(B),
                    FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(40.f,92.f)))
                {
                    ++Blocked;
                    UE_LOG(LogTemp,Warning,TEXT("H3 blocked %s by %s"),*Hit.Location.ToString(),*GetNameSafe(Hit.GetActor()));
                }
            };
            for (double S : {-1.,1.})
            {
                Check({65*S,800*S,95},{65*S,-800*S,95});
                Check({0,65*S,95},{-700,65*S,95});
                Check({0,104*S,95},{980,104*S,95});
                Check({-855,0,95},{-855,665*S,95});
                Check({645,0,95},{645,665*S,95});
            }
            int32 Clipped=0;
            for (float Side : {-1.f,1.f})
            for (float Aim : {0.f,1.f})
            for (double Direction : {-1.,1.})
            for (double Y : {-430.,-350.,-280.,0.,280.,350.,430.})
            {
                const FVector Eye=At.TransformPosition(FVector(65*Direction,Y,165));
                const FRotator Look=At.TransformVectorNoScale(FVector(0,Direction,0)).Rotation();
                FRotator Out;
                const FVector Lens=PryorsPerspective::Place(*W,nullptr,Eye,Look,Aim,Out,0.f,Side);
                if (Lens.ContainsNaN() || FVector::Dist(Eye,Lens)<75. ||
                    W->LineTraceTestByChannel(Eye,Lens,ECC_Camera)) ++Clipped;
            }
            FHitResult Floor;
            const bool Supported=W->LineTraceSingleByChannel(Floor,At.TransformPosition({0,0,80}),
                At.TransformPosition({0,0,-40}),ECC_Pawn) && FMath::Abs(Floor.Location.Z-At.GetLocation().Z)<2.;
            UE_LOG(LogTemp,Display,TEXT("H3_CHECK %s shells=%d caches=%d blocked=%d supported=%d clipped=%d/56"),
                Houses==1 && Caches==3 && !Blocked && Supported && !Clipped ? TEXT("PASS") : TEXT("FAIL"),
                Houses,Caches,Blocked,Supported,Clipped);
        }),6.f,false);
    }
#endif
}

