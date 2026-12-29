#include "PryorsArena.h"
#include "PryorsFieldCache.h"
#include "PryorsValuables.h"
#include "PryorsFFACash.h"
#include "PryorsFieldInventoryUI.h"
#include "GameFramework/CharacterMovementComponent.h"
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
    using namespace PryorsFieldGrid;
    static TWeakObjectPtr<APryorsFieldCache> Fixture;
    static int32 Before=0;
    static uint8 LooseKind=0;
    auto Stand=[&](FVector At,FRotator View)
    {
        P->SetActorLocation(At,false,nullptr,ETeleportType::TeleportPhysics);
        P->GetCharacterMovement()->StopMovementImmediately();
        PC->SetControlRotation(View);
    };
    auto Approach=[&](int32 Model)
    {
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
        {
            if (It->HeistSite!=-2-Model || It->Stock.IsEmpty() || (Model==10 && !IsGrocery(It->Stock[0].Kind))) continue;
            const auto Facing=It->GetActorRotation();
            Stand(It->GetActorLocation()+Facing.Vector()*115+FVector(0,0,100),FRotator(0,Facing.Yaw+180,0));
            if (!It->CanReach(*P)) continue;
            Fixture=*It;
            Before=It->Stock.Num();
            return true;
        }
        return false;
    };
    auto Table=[&](int32 I){ Stand(PryorsFFACash::Point(I)+FVector(115,0,22),FRotator(0,180,0)); };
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
        int32 Count=0;
        TSet<uint8> Items;
        TSet<int32> HomeSets,Models,LooseKinds;
        int32 LooseCount=0;
        for (TActorIterator<APryorsJewelleryCase> It(World);It;++It)
        {
            if (!It->TableKind) continue;
            if (!Check(It->Stock.Num()==1 && It->Stock[0].Kind==It->TableKind && It->FindShown(It->Stock[0].Id)!=nullptr,TEXT("single_stock"))) return;
            LooseKinds.Add(It->TableKind);
            ++LooseCount;
        }
        if (!Check(LooseCount==266 && LooseKinds.Num()>=12,TEXT("table_variety"))) return;
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
        {
            if (It->HeistSite>-2 || It->Stock.IsEmpty()) continue;
            Models.Add(-2-It->HeistSite);
            ++Count;
            int32 Signature=0;
            TSet<uint8> Kinds;
            for (const auto& Entry:It->Stock)
            {
                if (!IsValuable(Entry.Kind) || Entry.Kind==Cash || Entry.bPersonal) { Check(false,TEXT("invalid_stock")); return; }
                Items.Add(Entry.Kind);
                Kinds.Add(Entry.Kind);
                if (It->HeistSite==-16) Signature=Signature*256+Entry.Kind;
            }
            if (It->HeistSite==-16) HomeSets.Add(Signature);
            if (It->HeistSite==-12 && Kinds.Num()<3) { Check(false,TEXT("shelf_mix")); return; }
        }
        UE_LOG(LogTemp,Display,TEXT("PRYORS_FFA loot kinds=%d locker_sets=%d"),Items.Num(),HomeSets.Num());
        if (!Check(Models.Num()>=15 && Items.Num()>=34 && HomeSets.Num()>=12,TEXT("variety"))) return;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_FFA fixtures=%d expected=%d"),Count,int32(PryorsFFAScene::Fixtures().Num()));
        if (!Check(Count==PryorsFFAScene::Fixtures().Num() && Count>0,TEXT("fixtures"))) return;
        if (!Check(Approach(14),TEXT("locker_reach"))) return;
        PC->ServerFieldAccess(71,uint8(PryorsFieldInventoryUI::EMode::Loot),Fixture.Get());
        Next=World->GetTimeSeconds()+Fixture->OpenSeconds()+.6;
        Phase=9;
    }
    else if (Phase==10)
    {
        if (!Check(Fixture->FurnitureState!=0,TEXT("locker_open"))) return;
        PC->ServerFieldAccess(71,0,nullptr);
        if (!Check(Approach(11) && Fixture->HasGlass(),TEXT("glass_reach"))) return;
        PC->ServerFieldAccess(72,uint8(PryorsFieldInventoryUI::EMode::Loot),Fixture.Get());
        Next=World->GetTimeSeconds()+Fixture->OpenSeconds()+.6;
    }
    else if (Phase==11)
    {
        if (!Check(Fixture->FurnitureState!=0,TEXT("glass_open"))) return;
        PC->ServerFieldAccess(72,0,nullptr);
        if (!Check(Approach(10) && Fixture->IsShelf(),TEXT("shelf_reach"))) return;
        Next=World->GetTimeSeconds()+1.;
    }
    else if (Phase==12)
    {
        PC->ServerEmptyShelf(Fixture.Get());
        Next=World->GetTimeSeconds()+2.;
    }
    else if (Phase==13)
    {
        if (!Check(Fixture->Stock.Num()==Before-(Before+2)/3,TEXT("stock"))) return;
        Stand(PryorsFFAScene::Buyers[0]+FVector(0,0,100),FRotator::ZeroRotator);
        PC->ServerArena(Sell,-1);
        PC->ServerArena(Deposit,-1);
        if (!Check(!Units(PC->SeizablePack(),Cash) && !P->ArenaBank && PryorsFFACash::Balance(*World,0)==675000,TEXT("sale"))) return;
        Table(0);
        Next=World->GetTimeSeconds()+1.;
    }
    else if (Phase==14)
    {
        const int32 Remaining=PryorsFFACash::Balance(*World,0);
        PC->ServerArena(Collect,-1);
        const int32 Left=PryorsFFACash::Balance(*World,0);
        if (!Check(Left<Remaining && Units(PC->SeizablePack(),Cash)+Left==675000,TEXT("table"))) return;
        if (Left) { Next=World->GetTimeSeconds()+1.; return; }
        P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
        PC->ServerArena(Deposit,-1);
        PC->ServerArena(Deposit,-1);
        if (!Check(P->ArenaBank==675000 && !Units(PC->SeizablePack(),Cash),TEXT("deposit"))) return;
        PC->GrantHeistItem(Watch);
        P->SetActorLocation(PryorsFFAScene::Buyers[1]+FVector(0,0,100));
        PC->ServerArena(Sell,-1);
        Table(1);
        Next=World->GetTimeSeconds()+1.;
    }
    else if (Phase==15)
    {
        PC->ServerArena(Collect,-1);
        Phase=1;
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
        if (!Check(P->ArenaBank==675000 && !P->Out() && !P->Ride && P->Ammo()>0 && P->PrimaryDesign==PryorsCombatKits::Choices[2].Primary,TEXT("repeat"))) return;
        Fixture.Reset();
        for (TActorIterator<APryorsJewelleryCase> It(World);It;++It)
        {
            if (It->TableKind!=PryorsFieldGrid::Watch) continue;
            const auto Facing=It->GetActorRotation();
            Stand(It->GetActorLocation()+Facing.Vector()*105+FVector(0,0,22),FRotator(-25,Facing.Yaw+180,0));
            if (!It->CanReach(*P)) continue;
            Fixture=*It;
            LooseKind=It->TableKind;
            Before=Units(PC->SeizablePack(),LooseKind);
            break;
        }
        if (!Check(Fixture.IsValid(),TEXT("single_reach"))) return;
        Phase=19;
        Next=World->GetTimeSeconds()+1.;
    }
    else if (Phase==20)
    {
        PC->ServerEmptyShelf(Fixture.Get());
        Next=World->GetTimeSeconds()+2.;
    }
    else if (Phase==21)
    {
        PC->ServerEmptyShelf(Fixture.Get());
        if (!Check(Fixture->Stock.IsEmpty() && !Fixture->CanReach(*P) &&
            Units(PC->SeizablePack(),LooseKind)==Before+1,TEXT("single_pickup"))) return;
        Game.Fall(P);
        Phase=2;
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
        // The shelf above tests a real transfer. Seed only the remaining inventory to stress large settlements.
        for (int32 I=0;I<4;++I) PC->GrantHeistItem(115);
        Stand(PryorsFFAScene::Buyers[1]+FVector(0,0,100),FRotator::ZeroRotator);
        PC->ServerArena(Sell,-1);
        if (!Check(PryorsFFACash::Balance(*World,1)==400000,TEXT("outer_sale"))) return;
        Table(1);
        Next=World->GetTimeSeconds()+1.2;
    }
    else
    {
        const int32 Balance=PryorsFFACash::Balance(*World,1);
        PC->ServerArena(Collect,-1);
        if (!Check(PryorsFFACash::Balance(*World,1)<Balance,TEXT("collect"))) return;
        if (PryorsFFACash::Balance(*World,1)==200000)
        {
            P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
            PC->ServerArena(Deposit,-1);
            if (!Check(P->ArenaBank==875000 && PryorsFFACash::Balance(*World,1)==200000,TEXT("split_payment"))) return;
            Table(1);
        }
        if (PryorsFFACash::Balance(*World,1)>0) { Next=World->GetTimeSeconds()+1.; return; }
        if (!Check(Units(PC->SeizablePack(),Cash)==200000 &&
            World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty(),TEXT("cash_not_banked"))) return;
        P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
        PC->ServerArena(Deposit,-1);
        Check(P->ArenaBank==1075000 && !World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty(),TEXT("winner"));
        Phase=-1;
        return;
    }
    ++Phase;
}
#endif

#if !UE_BUILD_SHIPPING
#include "PryorsFlatMap.h"
#include "PryorsKeys.h"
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
            case 13: Tap(PryorsKeys::Get(EPryorsAction::Map)); break;
            case 14: Shot(TEXT("arena-map.png")); break;
            case 15:
                Tap(PryorsKeys::Get(EPryorsAction::Map));
                P->SetActorLocation(PryorsFFAScene::Buyers[0]+FVector(350,-240,100));
                PC->SetControlRotation(FRotator(-7,180,0));
                PryorsFFACash::Credit(*World,0,175000);
                break;
            case 16: Shot(TEXT("buyer.png")); break;
            case 17:
                for (const auto& Piece:PryorsFFAScene::Fixtures())
                    if (Piece.Stock==PryorsTestTown::EStock::Market && Piece.Yaw==0.)
                    {
                        P->SetActorLocation(Piece.At+FVector(145,0,100));
                        PC->SetControlRotation(FRotator(-8,180,0));
                        break;
                    }
                break;
            case 18: Shot(TEXT("shelf.png")); break;
            case 19:
                for (const auto& Piece:PryorsFFAScene::Fixtures())
                    if (Piece.Model==14)
                    {
                        const FRotator Facing(0,Piece.Yaw,0);
                        P->SetActorLocation(Piece.At+Facing.Vector()*190+FVector(0,0,100));
                        PC->SetControlRotation(FRotator(-10,Piece.Yaw+180,0));
                        break;
                    }
                break;
            case 20: Shot(TEXT("house.png")); break;
            case 21:
                for (TActorIterator<APryorsJewelleryCase> It(World);It;++It)
                    if (It->TableKind==PryorsFieldGrid::Watch)
                    {
                        const auto Facing=It->GetActorRotation();
                        P->SetActorLocation(It->GetActorLocation()+Facing.Vector()*130+FVector(0,0,24));
                        PC->SetControlRotation(FRotator(-25,Facing.Yaw+180,0));
                        break;
                    }
                break;
            case 22: Shot(TEXT("tabletop.png")); break;
            case 23: World->GetAuthGameMode<APryorsGameMode>()->Fall(P); break;
            case 24: if (P->Clock()<P->ReturnAt+.2) return; Shot(TEXT("return.png")); break;
            case 25: Tap(EKeys::E); break;
            case 26: UE_LOG(LogTemp,Display,TEXT("FFA_VISIT repeat=%d"),int32(!P->Out() && PC->ArenaLife.CanFight())); break;
            default: return;
            }
            Due=FPlatformTime::Seconds()+(Stage==0 ? 4. : 1.25);
            ++Stage;
        });
    });
}
#endif
