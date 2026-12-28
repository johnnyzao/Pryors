#include "PryorsArena.h"
#include "PryorsFieldCache.h"
#include "PryorsAlpha.h"
#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsCombatKits.h"
#include "PryorsConnection.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "EngineUtils.h"
#include "Engine/World.h"

#if !UE_BUILD_SHIPPING
// Assisted setup moves the pawn to the actual counters. Use the room's normal
// kit input, authoritative deployment, death timer and inventory rebuild.
namespace PryorsArena { void TestPryorsArena(APryorsGameMode&); }
void PryorsArena::TestPryorsArena(APryorsGameMode& Game)
{
    auto* World=Game.GetWorld();
    static int32 Phase=0;
    static double Next=3;
    if (World->GetTimeSeconds()<Next || Phase<0) return;
    auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
    auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!P || !PC->FieldReady()) return;
    auto& Shop=World->GetGameState<APryorsGameState>()->Block->Shop;
    auto Check=[&](bool Ok,const TCHAR* Name)
    {
        UE_LOG(LogTemp,Display,TEXT("PRYORS_FFA_TEST %s %s"),Name,Ok ? TEXT("PASS") : TEXT("FAIL"));
        if (!Ok) Phase=-1;
        return Ok;
    };
    Next=World->GetTimeSeconds()+.35;
    using namespace PryorsArena;
    if (Phase==0)
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("FFAWithPeer")))
        {
            APryorsCharacter* Other=nullptr;
            for (TActorIterator<APryorsCharacter> It(World);It;++It) if (*It!=P) Other=*It;
            if (!Other) return;
            if (!Check(!PryorsAlpha::SameTeam(*P,*Other) && Protected(*Other) && Other->GetController()!=PC,TEXT("peer"))) return;
        }
        if (!Check(Protected(*P) && !PC->AdminMode() && !P->Out(),TEXT("yard"))) return;
        PC->ServerArena(Repeat,-1);
        PC->ServerArena(Walk,-1);
        if (!Check(!PC->ArenaLife.CanFight(),TEXT("no_bypass"))) return;
        P->SetActorLocation(PryorsFFAScene::Counter+FVector(175,0,100));
        Shop.OpenKits(*PC);
        Shop.Row=2;
        Shop.Input(*PC,EKeys::Enter);
        if (!Check(PC->RoomKit==2 && !Shop.Open() && P->PrimaryDesign==PryorsCombatKits::Choices[2].Primary,TEXT("counter"))) return;
        P->SetActorLocation(PryorsFFAScene::Exit+FVector(0,-195,100));
        PC->ServerArena(Walk,-1);
    }
    else if (Phase==1)
    {
        if (!Check(PC->ArenaLife.CanFight() && !Protected(*P) && P->ShieldUntil>P->Clock() && P->Ammo()>0,TEXT("walk"))) return;
        using namespace PryorsFieldGrid;
        P->SetActorLocation(PryorsFFAScene::LootSpots[0]);
        PC->ServerArena(Loot,-1);
        PC->ServerArena(Loot,-1);
        if (!Check(Units(PC->SeizablePack(),GroceryFirst)==1,TEXT("stock"))) return;
        P->SetActorLocation(PryorsFFAScene::Buyers[0]+FVector(0,0,100));
        PC->ServerArena(Sell,-1);
        PC->ServerArena(Deposit,-1);
        if (!Check(Units(PC->SeizablePack(),Cash)==75000 && !P->ArenaBank,TEXT("sale"))) return;
        P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
        PC->ServerArena(Deposit,-1);
        PC->ServerArena(Deposit,-1);
        if (!Check(P->ArenaBank==75000 && !Units(PC->SeizablePack(),Cash),TEXT("deposit"))) return;
        P->SetActorLocation(PryorsFFAScene::LootSpots[1]);
        PC->ServerArena(Loot,-1);
        P->SetActorLocation(PryorsFFAScene::Buyers[1]+FVector(0,0,100));
        PC->ServerArena(Sell,-1);
        P->Charge=0;
        Game.Fall(P);
        bool Bag=false;
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
            if (It->Kind==APryorsFieldCache::Person && Units(It->Stock,Cash)>0) Bag=true;
        if (!Check(Bag && !Units(PC->SeizablePack(),Cash),TEXT("bag"))) return;
        PC->ServerArena(Repeat,-1);
        if (!Check(P->Out() && P->ArenaDeaths==1,TEXT("delay"))) return;
        Next=World->GetTimeSeconds()+3.2;
    }
    else if (Phase==2)
    {
        PC->ServerArena(Repeat,-1);
        if (!Check(P->ArenaBank==75000 && !P->Out() && !P->Ride && P->Ammo()>0 && P->PrimaryDesign==PryorsCombatKits::Choices[2].Primary,TEXT("repeat"))) return;
        Game.Fall(P);
        Next=World->GetTimeSeconds()+3.2;
    }
    else if (Phase==3)
    {
        PC->ServerArena(Vendor,-1);
        if (!Check(!P->Out() && Protected(*P) && PC->RoomKit==INDEX_NONE,TEXT("vendor"))) return;
        P->SetActorLocation(PryorsFFAScene::Counter+FVector(175,0,100));
        PC->ServerArena(Kit,0);
        P->SetActorLocation(PryorsFFAScene::Car+FVector(0,200,100));
        Shop.SetView(*PC,FPryorsBlockShop::EView::Cars);
        Shop.Input(*PC,EKeys::Enter);
    }
    else if (Phase==4)
    {
        if (!Shop.PendingCars.IsEmpty()) return;
        if (!Check(P->Ride && P->Ride->Driver==P && PC->RoomKit==0 && PC->ArenaLife.CanFight(),TEXT("drive"))) return;
        P->Dismount(true);
        for (int32 I:{2,3,4,5})
        {
            P->SetActorLocation(PryorsFFAScene::LootSpots[I]);
            PC->ServerArena(Loot,-1);
        }
        P->SetActorLocation(PryorsFFAScene::Buyers[1]+FVector(0,0,100));
        PC->ServerArena(Sell,-1);
        if (!Check(PryorsFieldGrid::Units(PC->SeizablePack(),PryorsFieldGrid::Cash)==425000,TEXT("outer_sale"))) return;
        P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
        PC->ServerArena(Deposit,-1);
        if (!Check(P->ArenaBank==500000,TEXT("halfway"))) return;
        Next=World->GetTimeSeconds()+20.5;
    }
    else
    {
        if (!Check(World->GetGameState<APryorsGameState>()->ArenaEmpty==0,TEXT("restock"))) return;
        for (int32 I:{0,1,2,3,5})
        {
            P->SetActorLocation(PryorsFFAScene::LootSpots[I]);
            PC->ServerArena(Loot,-1);
        }
        P->SetActorLocation(PryorsFFAScene::Buyers[0]+FVector(0,0,100));
        PC->ServerArena(Sell,-1);
        if (!Check(PryorsFieldGrid::Units(PC->SeizablePack(),PryorsFieldGrid::Cash)==500000 &&
            World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty(),TEXT("cash_not_banked"))) return;
        P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
        PC->ServerArena(Deposit,-1);
        Check(P->ArenaBank==1000000 && !World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty(),TEXT("winner"));
        Phase=-1;
        return;
    }
    ++Phase;
}
#endif

#if !UE_BUILD_SHIPPING
#include "PryorsFlatMap.h"
#include "Engine/GameViewportClient.h"
#include "Misc/DelayedAutoRegister.h"
#include "UnrealClient.h"

namespace PryorsArena
{
    static FDelayedAutoRegisterHelper RegisterVisit(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FApp::IsUnattended() || !FParse::Param(FCommandLine::Get(),TEXT("FFAVisit"))) return;
        static FString Folder;
        if (!FParse::Value(FCommandLine::Get(),TEXT("FFAShots="),Folder)) return;
        FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || !World->GetGameViewport() || World->GetTimeSeconds()<4.) return;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P || !PC->IsLocalController()) return;
            static int32 Stage=0;
            static double Due=0.;
            if (FPlatformTime::Seconds()<Due) return;
            const auto Tap=[&](FKey Key)
            {
                for (bool Press:{true,false})
                    PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        Key,Press ? IE_Pressed : IE_Released,Press ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            const auto Shot=[](const TCHAR* Name){ FScreenshotRequest::RequestScreenshot(Folder/Name,true,false); };
            if (Stage>=4 && !Active(World)) return;
            switch (Stage)
            {
            case 0: PryorsFlatMap::Open(*PC); break;
            case 1: PryorsFlatMap::Press(EKeys::Five); break;
            case 2: Shot(TEXT("map.png")); break;
            case 3: PryorsFlatMap::Press(EKeys::Enter); break;
            case 4: Shot(TEXT("yard.png")); break;
            case 5:
                P->SetActorLocation(PryorsFFAScene::Counter+FVector(170,0,100));
                PC->SetControlRotation(FRotator(-6,180,0)); break;
            case 6: Tap(EKeys::E); break;
            case 7: Shot(TEXT("kits.png")); break;
            case 8: Tap(EKeys::Enter); break;
            case 9:
                P->SetActorLocation(PryorsFFAScene::Exit+FVector(0,-195,100));
                PC->SetControlRotation(FRotator(0,90,0)); break;
            case 10: Tap(EKeys::E); break;
            case 11:
                if (!PC->ArenaLife.CanFight()) { UE_LOG(LogTemp,Error,TEXT("FFA_VISIT enter failed")); Stage=99; return; }
                P->SetActorLocation(FVector(0,-1700,100));
                PC->SetControlRotation(FRotator(0,90,0)); break;
            case 12: Shot(TEXT("square.png")); break;
            case 13: World->GetAuthGameMode<APryorsGameMode>()->Fall(P); break;
            case 14: if (P->Clock()<P->ReturnAt+.2) return; Shot(TEXT("return.png")); break;
            case 15: Tap(EKeys::E); break;
            case 16: UE_LOG(LogTemp,Display,TEXT("FFA_VISIT repeat=%d"),int32(!P->Out() && PC->ArenaLife.CanFight())); break;
            default: return;
            }
            Due=FPlatformTime::Seconds()+(Stage==0 ? 4. : 1.25);
            ++Stage;
        });
    });
}
#endif
