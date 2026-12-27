#pragma once

#include "Engine/World.h"
#include "PryorsFieldCache.h"
#include "PryorsGameMode.h"
#include "PryorsTownLootRules.h"

namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); }

namespace PryorsWatchmakerLoot
{
    // A single locked house per session. Keep its stock separate from the town's walk-away refill.
    constexpr PryorsTownLoot::FSet Contents(int32 Model,bool bUpstairs,bool bRear=false)
    {
        using namespace PryorsTownLoot;
        if (bUpstairs)
        {
            // Personal electronics and a collection of small valuables, away from the workshop.
            switch (Model)
            {
            case 16: return {{One(Radio),One(Phone),One(Laptop)}};
            case 7: return {{One(Ring),One(Necklace),One(Coins),One(Diamonds)}};
            case 0: return {{One(Perfume),One(Silk),One(Watch)}};
            case 1: return {{Some(Cash,160,320),One(Ring)}};
            default: return {};
            }
        }
        // The rear desk and drawers belong to a second room.
        if (bRear && Model==16) return {{One(Tobacco),One(Phone),One(Watch)}};
        if (bRear && Model==0) return {{One(Silk),One(Coins),One(Necklace)}};
        switch (Model)
        {
        case 16: return {{Some(Cash,300,500),One(Documents),One(Watch)}};
        // One find per drawer, from the bottom up.
        case 0: return {{One(Ring),One(Coins),One(Watch)}};
        case 2: return {{One(Silk),One(Phone),One(Necklace)}};
        // One full board of goods with individual meshes. Dress() fills the other boards with books.
        case 5: return {{One(Bottle),One(Tobacco),One(Perfume),Some(Cash,60,120)}};
        case 7: return {{Some(Cash,1800,2600),One(Watch),One(Diamonds),One(GoldBar)}};
        default: return {};
        }
    }

    inline APryorsFieldCache* Spawn(APryorsGameMode& GM,int32 Model,const FVector& WorldFloorCenter,float Yaw,
        bool bUpstairs=false,bool bRear=false)
    {
        UWorld* World=GM.GetWorld();
        if (!World || !GM.HasAuthority() || !World->GetMapName().EndsWith(TEXT("TestZone"))) return nullptr;

        const auto Set=Contents(Model,bUpstairs,bRear);
        TArray<FPryorsFieldItem> Stock;
        for (const auto& Pick:Set.Picks)
        {
            if (!Pick.Kind) break;
            FPryorsFieldItem Item{GM.AllocateFieldItem(),uint8(Pick.Kind),0,false};
            Item.Count=Pick.Low==Pick.High ? Pick.Low : FMath::RandRange(Pick.Low,Pick.High);
            if (!PryorsFieldGrid::Insert(Stock,Item))
            {
                UE_LOG(LogTemp,Error,TEXT("PRYORS_TESTZONE watchmaker loot does not fit: model=%d kind=%d"),Model,Pick.Kind);
                return nullptr;
            }
        }
        if (Stock.IsEmpty()) return nullptr;

        auto* Box=APryorsFieldCache::Create(*World,APryorsFieldCache::Crate,WorldFloorCenter,
            PryorsHeistAdmin::PieceName(Model),MoveTemp(Stock),FRotator(0,Yaw,0));
        if (!Box) return nullptr;
        Box->HeistSite=-2-Model;
        Box->SetFurnitureState(0);
        Box->Dress();
        UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE watchmaker model=%d items=%d upstairs=%d"),Model,Box->Stock.Num(),bUpstairs);
        return Box;
    }
}
