#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "PryorsBlock.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsTestTown.h"
#include "PryorsTownLootRules.h"

namespace
{
// The optional fixture positions the pawn at the two bookcases. Only regular
// key input can transfer the actual item or cause the shelf to be restocked.
struct FHouseCameraTest
{
    TWeakObjectPtr<APryorsFieldCache> Shelf;
    TWeakObjectPtr<UStaticMeshComponent> Camera;
    int32 Id=0;
    bool bSecond=false;
    bool bAtSecond=false;
    double SecondAt=0.;

    bool Tick(float)
    {
        UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
        if (!World || !World->HasBegunPlay()) return true;
        if (World->GetNetMode()!=NM_Standalone || World->GetMapName()!=TEXT("TestZone")) return false;
        auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
        if (!PC || !PC->FieldReady() || !PC->GetPawn() || World->GetTimeSeconds()<4.) return true;
        const bool bRoute=FParse::Param(FCommandLine::Get(),TEXT("HouseCameraRoute"));
        if (!Id)
        {
            if (World->GetTimeSeconds()<SecondAt) return true;
            int32 Skip=bSecond ? 1 : 0;
            const auto* Fixture=PryorsTestTown::Pieces().FindByPredicate([&Skip](const auto& Piece)
            {
                return Piece.Stock==PryorsTestTown::EStock::PurpleHouse && Piece.Model==5 && Skip--==0;
            });
            if (!Fixture) return false;
            for (TActorIterator<APryorsFieldCache> It(World); It; ++It)
            {
                if (!It->IsShelf() || !It->GetActorLocation().Equals(FPryorsBlock::Origin+Fixture->At,1.)) continue;
                const auto Stand=[&]()
                {
                    PC->GetPawn()->SetActorLocation(It->GetActorTransform().TransformPositionNoScale(FVector(108,40,100)),
                        false,nullptr,ETeleportType::TeleportPhysics);
                    PC->SetControlRotation(FRotator(-14,Fixture->Yaw+180,0));
                };
                if (bSecond && !bAtSecond)
                {
                    Stand();
                    bAtSecond=true;
                    UE_LOG(LogTemp,Display,TEXT("HOUSE_CAMERA second initial=%d"),It->Stock.Num());
                    return true;
                }
                const auto* Item=It->Stock.FindByPredicate([](const auto& Entry){return Entry.Kind==PryorsTownLoot::Camera;});
                if (!Item || !It->FindShown(Item->Id)) continue;
                for (auto* Part:TInlineComponentArray<UStaticMeshComponent*>(*It))
                {
                    if (!Part->IsVisible() || !Part->GetStaticMesh() || Part->GetStaticMesh()->GetName()!=TEXT("SM_HouseCamera")) continue;
                    const FBox Bounds=Part->GetStaticMesh()->GetBoundingBox().TransformBy(Part->GetRelativeTransform());
                    const bool bFit=FMath::Abs(Bounds.Min.Z-113.5)<.1 && Bounds.GetSize().Y<=17. &&
                        Bounds.GetSize().X<=22. && Part->GetRelativeRotation().IsNearlyZero() &&
                        Part->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
                    UE_LOG(LogTemp,Display,TEXT("HOUSE_CAMERA mounted=%d id=%d box=%s"),int32(bFit),Item->Id,*Bounds.ToString());
                    if (!bFit) return false;
                    if (bRoute) Stand();
                    Shelf=*It;
                    Camera=Part;
                    Id=Item->Id;
                    return true;
                }
                UE_LOG(LogTemp,Error,TEXT("HOUSE_CAMERA missing visible mesh"));
                return false;
            }
            return true;
        }
        if (!Shelf.IsValid() || !Camera.IsValid()) return false;
        const auto Matches=[this](const auto& Item){return Item.Id==Id && Item.Kind==PryorsTownLoot::Camera;};
        if (Shelf->Stock.ContainsByPredicate(Matches)) return true;
        const int32 Count=PC->SeizablePack().FilterByPredicate(Matches).Num();
        const bool bTaken=Count==1 && !Shelf->FindShown(Id) && !Camera->IsVisible();
        UE_LOG(LogTemp,Display,TEXT("HOUSE_CAMERA taken=%d id=%d carried=%d visible=%d"),int32(bTaken),Id,Count,int32(Camera->IsVisible()));
        if (bTaken && bRoute && !bSecond)
        {
            SecondAt=World->GetTimeSeconds()+3.;
            bSecond=true;
            Id=0;
            return true;
        }
        return false;
    }
};

FAutoConsoleCommand HouseCameraTest(TEXT("Pryors.TestHouseCamera"),TEXT("Track the purple house camera from shelf to backpack."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) && FParse::Param(FCommandLine::Get(),TEXT("unattended")))
            FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
                [Probe=FHouseCameraTest()](float Dt) mutable { return Probe.Tick(Dt); }),.15f);
    }));
}
#endif
