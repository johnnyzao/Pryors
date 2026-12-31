#include "PryorsLegendaryJeweller.h"
#include "PryorsSceneryMesh.h"
#include "PryorsPortoJ1.h"
#include "PryorsBlock.h"
#include "PryorsFieldCache.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/App.h"

namespace PryorsLegendaryJeweller
{
    static const TCHAR* PieceName(int32 Kind)
    {
        switch (Kind)
        {
        case PryorsTownLoot::Ring:     return TEXT("Ring");
        case PryorsTownLoot::Watch:    return TEXT("Watch");
        case PryorsTownLoot::Necklace: return TEXT("Necklace");
        case PryorsTownLoot::Diamonds: return TEXT("Diamonds");
        default: return nullptr;
        }
    }

    void DressCounter(APryorsFieldCache& Counter)
    {
        if (!FApp::CanEverRender() || Counter.GetNetMode()==NM_DedicatedServer) return;
        const FVector At=PryorsMaps::IsTwin(Counter.GetWorld()) ?
            PortoJ1::Pose(Counter.GetWorld()).InverseTransformPosition(Counter.GetActorLocation())+Centre :
            Counter.GetActorLocation()-FPryorsBlock::Origin;
        if (!OnPlot(At)) return;
        const auto& Contents=*Stock(12,At);
        static const FName Tags[]={TEXT("LegendaryTrayLeft"),TEXT("LegendaryTrayInnerLeft"),
                                   TEXT("LegendaryTrayInnerRight"),TEXT("LegendaryTrayRight")};
        for (int32 I=0;I<4;++I)
        {
            auto* Item=Counter.FindComponentByTag<UStaticMeshComponent>(Tags[I]);
            if (!Item)
            {
                const auto* Name=PieceName(Contents.Picks[I].Kind);
                if (!Name) continue;
                const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_Jeweller%s.SM_Jeweller%s"),Name,Name);
                auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
                if (!Mesh) continue;
                Item=NewObject<UPryorsSceneryMesh>(&Counter);
                Item->ComponentTags.Add(Tags[I]);
                Item->SetupAttachment(Counter.GetRootComponent());
                Item->SetStaticMesh(Mesh);
                Item->SetRelativeLocation(FVector(0,-51.+I*34.,61.5));
                Item->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Item->SetGenerateOverlapEvents(false);
                Item->SetCanEverAffectNavigation(false);
                Item->SetCastShadow(false);
                Item->SetCullDistance(2900.f);
                Item->RegisterComponent();
            }
            // The server hands presentation over to the inventory reels when the glass opens.
            // Replicated furniture state also covers late joins and the next refill.
            Item->SetVisibility(!Counter.FurnitureState);
        }
    }
}
