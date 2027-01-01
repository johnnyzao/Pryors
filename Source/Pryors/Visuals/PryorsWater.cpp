#include "PryorsWater.h"
#include "PryorsCharacter.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"

namespace
{
    constexpr auto WaterPath=TEXT("/Game/Pryors/Environments/Water/M_Water.M_Water");
    const FName WakeNames[]={TEXT("Wake0"),TEXT("Wake1"),TEXT("Wake2"),TEXT("Wake3")};
    using FPool=FPryorsWake[4];

    // Marina also uses the original material on small props. Only replace a
    // single continuous sheet and take its actual upper face as the waterline.
    bool Sheet(const UHierarchicalInstancedStaticMeshComponent& Parts,FBox& Box)
    {
        FTransform At;
        if (Parts.GetInstanceCount()!=1 || !Parts.GetStaticMesh() ||
            !Parts.GetInstanceTransform(0,At,true)) return false;
        Box=Parts.GetStaticMesh()->GetBoundingBox().TransformBy(At);
        return Box.GetSize().X>100000. && Box.GetSize().Y>100000.;
    }

    void Age(FPool& Pool,UMaterialInstanceDynamic& Material,float Dt)
    {
        for (int32 I=0;I<4;++I)
        {
            auto& V=Pool[I].Value;
            if (V.A<=0.f) continue;
            V.B+=Dt;
            if (V.B>=1.4f) V=FLinearColor::Transparent;
            Material.SetVectorParameterValue(WakeNames[I],V);
        }
    }

    bool Contact(FPool& Pool,UMaterialInstanceDynamic& Material,const FBox& Box,uint32 Source,
        const FVector& Feet,double Height,const FVector& Velocity)
    {
        const double Depth=Box.Max.Z-Feet.Z;
        if (Depth<=0. || Depth>=Height || !Box.IsInsideXY(Feet)) return false;
        const double Speed=FMath::Max(Velocity.Size2D(),-Velocity.Z);
        if (Speed<15.) return false;
        const FVector2D Metres=FVector2D(Feet)*.01;
        int32 Slot=0;
        float Oldest=-1.f;
        for (int32 I=0;I<4;++I)
        {
            const auto& V=Pool[I].Value;
            if (V.A>0 && Pool[I].Source==Source &&
                (V.B<.28f || FVector2D::DistSquared(Metres,FVector2D(V.R,V.G))<.25)) return false;
            const float Rank=V.A>0 ? V.B : 2.f;
            if (Rank>Oldest) { Slot=I; Oldest=Rank; }
        }
        // A crowded shoreline must not overwrite every slot on every frame.
        if (Oldest<.28f) return false;
        // A released ring stays at its contact point while the player moves on.
        Pool[Slot]={Source,FLinearColor(float(Metres.X),float(Metres.Y),0.f,FMath::Clamp(float(Speed/550.),.2f,1.f))};
        Material.SetVectorParameterValue(WakeNames[Slot],Pool[Slot].Value);
        return true;
    }
}

void UPryorsWater::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld() || !PryorsMaps::IsCity(&World)) return;
    if (!FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(FString(WaterPath))))
    {
        UE_LOG(LogTemp,Display,TEXT("PRYORS_WATER material unavailable, keeping original sheet"));
        return;
    }
    for (TActorIterator<APryorsScenery> It(&World);It;++It)
    {
        auto* Parts=It->Pieces.Get();
        const auto* Original=Parts ? Parts->GetMaterial(0) : nullptr;
        FBox SheetBounds(ForceInit);
        if (!Original || Original->GetFName()!=TEXT("M_wave") || !Sheet(*Parts,SheetBounds)) continue;
        Bounds=SheetBounds;
        if (World.GetNetMode()==NM_DedicatedServer) return;
        auto* Base=LoadObject<UMaterialInterface>(nullptr,WaterPath);
        if (!Base) break;
        Surface=UMaterialInstanceDynamic::Create(Base,Parts);
        if (!Surface) break;
        // The beach revision adds sand and reef slots to the existing ground mesh.
        const auto* Ground=PryorsMaps::IsTwin(&World) ? FindObject<UStaticMesh>(nullptr,
            TEXT("/Game/Pryors/Art/PortoGaia/River/SM_RiverGround0.SM_RiverGround0")) : nullptr;
        bool bBeach=Ground && Ground->GetStaticMaterials().Num()>=4;
        for (TActorIterator<AStaticMeshActor> Bank(&World);Bank;++Bank)
        {
            if (!Bank->ActorHasTag(TEXT("PortoCoastRim"))) continue;
            if (auto* Mask=LoadObject<UTexture2D>(nullptr,
                TEXT("/Game/Pryors/Art/PortoGaia/CoastRim/T_ShoreRim.T_ShoreRim")))
            {
                Surface->SetTextureParameterValue(TEXT("Coast"),Mask);
                bBeach=true;
            }
            break;
        }
        Surface->SetScalarParameterValue(TEXT("Beach"),bBeach ? 1.f : 0.f);
        for (FName Name:WakeNames) Surface->SetVectorParameterValue(Name,FLinearColor::Transparent);
        Parts->SetMaterial(0,Surface);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_WATER map=%s height_cm=%.2f beach=%d"),*World.GetMapName(),Bounds.Max.Z,bBeach);
        return;
    }
    UE_LOG(LogTemp,Warning,TEXT("PRYORS_WATER no surface installed in %s"),*World.GetMapName());
}

TStatId UPryorsWater::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UPryorsWater,STATGROUP_Tickables);
}

void UPryorsWater::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    Age(Wakes,*Surface,DeltaTime);
    const auto* State=GetWorld()->GetGameState();
    if (!State) return;
    // Player states also carry the simulated proxies on a client. Sampling the
    // visible world once avoids duplicate contacts during movement replay.
    const auto* PC=GetWorld()->GetFirstPlayerController();
    const auto* Viewer=PC ? PC->GetViewTarget() : nullptr;
    const FVector Eye=Viewer ? Viewer->GetActorLocation() : FVector::ZeroVector;
    struct FSample { uint32 Id; FVector Feet; double Height; FVector Velocity; };
    TArray<FSample,TInlineAllocator<4>> Nearby;
    for (const auto& Player:State->PlayerArray)
    {
        const auto* Runner=Player ? Player->GetPawn<APryorsCharacter>() : nullptr;
        if (!Runner || !Runner->Present() || Runner->IsHidden()) continue;
        const auto* Move=Runner->GetCharacterMovement();
        if (!Move || Move->IsFlying()) continue;
        const FVector Feet=Move->GetActorFeetLocation();
        const double Height=2.*(Runner->GetActorLocation().Z-Feet.Z);
        if (Feet.Z>=Bounds.Max.Z || Feet.Z+Height<=Bounds.Max.Z) continue;
        Nearby.Add(FSample{Runner->GetUniqueID(),Feet,Height,Move->Velocity});
    }
    Nearby.Sort([&Eye](const FSample& A,const FSample& B)
    {
        return FVector::DistSquared2D(Eye,A.Feet)<FVector::DistSquared2D(Eye,B.Feet);
    });
    for (const FSample& Sample:Nearby)
        Contact(Wakes,*Surface,Bounds,Sample.Id,Sample.Feet,Sample.Height,Sample.Velocity);
}

#if !UE_BUILD_SHIPPING
namespace
{
    void TestWater(UWorld* World)
    {
        if (!World) return;
        int32 Sheets=0,Small=0;
        bool OK=true;
        for (TActorIterator<APryorsScenery> It(World);It;++It)
        {
            auto* Parts=It->Pieces.Get();
            auto* Mat=Parts ? Parts->GetMaterial(0) : nullptr;
            if (!Mat) continue;
            if (Mat->GetFName()==TEXT("M_wave")) Small+=Parts->GetInstanceCount();
            auto* Mid=Cast<UMaterialInstanceDynamic>(Mat);
            if (!Mid || !Mid->Parent || Mid->Parent->GetPathName()!=WaterPath) continue;
            ++Sheets;
            FBox Box(ForceInit);
            if (!Sheet(*Parts,Box)) { OK=false; continue; }
            OK &= FMath::Abs(Box.Max.Z-(PryorsMaps::IsTwin(World) ? -5. : -170.))<.1;
            auto* Probe=UMaterialInstanceDynamic::Create(Mid->Parent,GetTransientPackage());
            if (!Probe) { OK=false; continue; }
            FPool Pool;
            const FVector Feet(250,-410,Box.Max.Z-15.),Run(400,0,0);
            OK &= !Contact(Pool,*Probe,Box,1,Feet+FVector(0,0,20),184,Run);
            OK &= !Contact(Pool,*Probe,Box,1,Feet,184,FVector::ZeroVector);
            OK &= Contact(Pool,*Probe,Box,1,Feet,184,Run);
            OK &= !Contact(Pool,*Probe,Box,1,Feet,184,Run);
            for (int32 I=1;I<4;++I) OK &= Contact(Pool,*Probe,Box,I+1,Feet+FVector(I*100,0,0),184,Run);
            OK &= !Contact(Pool,*Probe,Box,5,Feet,184,Run);
            Age(Pool,*Probe,.4f);
            for (int32 I=0;I<4;++I)
            {
                FLinearColor Value;
                OK &= Probe->GetVectorParameterValue(WakeNames[I],Value) &&
                    Value.Equals(FLinearColor(2.5f+I,-4.1f,.4f,400.f/550.f),.001f);
            }
            OK &= Contact(Pool,*Probe,Box,1,Feet+FVector(0,100,0),184,Run);
            Age(Pool,*Probe,1.41f);
            for (FName Name:WakeNames) OK &= Probe->K2_GetVectorParameterValue(Name).A==0.f;
        }
        OK &= Sheets==1 && Small==(PryorsMaps::IsMarina(World) ? 25 : 0);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_WATER_TEST %s map=%s sheets=%d unchanged=%d"),
            OK ? TEXT("PASS") : TEXT("FAIL"),*World->GetMapName(),Sheets,Small);
    }
    FAutoConsoleCommandWithWorld WaterTest(TEXT("Pryors.TestWater"),TEXT("Check water sheet and wake parameters."),
        FConsoleCommandWithWorldDelegate::CreateStatic(&TestWater));
}
#endif
