#include "PryorsArena.h"
#include "TimerManager.h"
#include "PryorsKeys.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "PryorsFieldProbe.h"
#include "UnrealClient.h"
#include "PryorsFieldCache.h"
#include "PryorsValuables.h"
#include "PryorsFFACash.h"
#include "PryorsLootReveal.h"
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
    if (World->GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("FFARoomProbe")))
    {
        static int32 Step=0;
        const auto Press=[PC](FKey Key){ PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key,IE_Pressed,1.f)); };
        if (Step==0)
        {
            Press(EKeys::F4);
            if (!Check(PC->bRoomOpen,TEXT("room_open"))) return;
            Press(EKeys::Escape);
            if (!Check(!PC->bRoomOpen,TEXT("room_close"))) return;
            Press(EKeys::F4);
            int32 Port=0;
            if (FParse::Value(FCommandLine::Get(),TEXT("FFAGuestPort="),Port))
            {
                Press(EKeys::Down);
                PC->RoomAddress=TEXT("999.1");
                Press(EKeys::Enter);
                Press(EKeys::Enter);
                if (!Check(!PC->RoomStatus.IsEmpty() && PC->RoomRow==1,TEXT("room_invalid"))) return;
                PC->RoomAddress=FString::Printf(TEXT("127.0.0.1:%d"),Port);
                Press(EKeys::Enter);
            }
            FString Folder;
            if (FParse::Value(FCommandLine::Get(),TEXT("FFAShots="),Folder))
                FScreenshotRequest::RequestScreenshot(Folder/TEXT("room.png"),true,false);
            Next=World->GetTimeSeconds()+1.;
            ++Step;
        }
        else if (Step==1)
        {
            ++Step;
            Press(EKeys::Enter);
            Check(!PC->bRoomOpen,TEXT("room_connect"));
        }
        return;
    }
    Next=World->GetTimeSeconds()+.35;
    using namespace PryorsArena;
    using namespace PryorsFieldGrid;
    static TWeakObjectPtr<APryorsFieldCache> Fixture;
    constexpr int32 FirstRun=335000;
    constexpr double SecondContact=PryorsLootReveal::ShelfContact(0,1)+PryorsLootReveal::ReachCycle;
    static int32 Before=0,ShelfLeft=0;
    static double ShelfStarted=0.,ShelfProgress=0.;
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
    const auto Use=[&](bool Down)
    {
        PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
            PryorsKeys::Get(EPryorsAction::Use),Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
    };
    // A request starts a reach. Only the contact transfers cash. Sample each game
    // tick and never send a second request to hide a missed or stalled contact.
    enum class EPaymentInput { Hold, Tap, Request };
    const auto AwaitPayment=[&](int32 Buyer,EPaymentInput Input,const TCHAR* Name)
    {
        static int32 Previous=0,Carried=0,Banked=0;
        static double Since=0.;
        const double Now=World->GetTimeSeconds();
        if (!Previous)
        {
            Previous=PryorsFFACash::Balance(*World,Buyer);
            Carried=Units(PC->SeizablePack(),Cash);
            Banked=P->ArenaBank;
            Since=Now;
            if (Previous<=0) return Check(false,Name);
            if (Input==EPaymentInput::Request) PC->ServerArena(Collect,-1);
            else
            {
                Use(true);
                if (Input==EPaymentInput::Tap) Use(false);
            }
        }
        const int32 Left=PryorsFFACash::Balance(*World,Buyer);
        const int32 PackCash=Units(PC->SeizablePack(),Cash);
        const int32 Taken=Previous-Left;
        const bool Holding=Input==EPaymentInput::Hold;
        const bool Continuous=Input!=EPaymentInput::Request;
        if (Holding)
        {
            const FKey Key=PryorsKeys::Get(EPryorsAction::Use);
            PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                Key,IE_Repeat,1.f,false,FPlatformTime::Cycles64()));
            if (PC->IsInputKeyDown(Key) || P->Ride) return Check(false,TEXT("payment_repeat_leaked"));
        }
        const bool Valid=PackCash==Carried+Taken && P->ArenaBank==Banked &&
            (PC->bHoldingLoot==Continuous || (Continuous && !Left)) && (Taken==0 || Taken==FMath::Min(Previous,10000));
        constexpr double Timeout=SecondContact+PryorsLootReveal::ReachCycle;
        if (!Valid || Taken || Now-Since>Timeout)
            UE_LOG(LogTemp,Display,TEXT("FFA payment %s buyer=%d table=%d->%d pack=%d->%d bank=%d->%d held=%d elapsed=%.3f"),
                Name,Buyer,Previous,Left,Carried,PackCash,Banked,P->ArenaBank,int32(PC->bHoldingLoot),Now-Since);
        if (!Valid || Now-Since>Timeout) return Check(false,Name);
        if (Taken)
        {
            Previous=Holding ? Left : 0;
            Carried=PackCash;
            Since=Now;
            if (!Previous) return Check(true,Name);
        }
        Next=Now;
        return false;
    };
    const auto Enter=[&]()
    {
        for (const bool Down:{true,false})
            PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                EKeys::Enter,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
    };
    const auto BankStacks=[&]()
    {
        for (int32 I=0;I<PackLimit && PC->FieldView().SafeStack && P->ArenaBank<1000000;++I) Enter();
        PC->CloseFieldInventory();
    };
    const auto Offer=[&](int32 Limit=MAX_int32)
    {
        Use(true);
        Use(false);
        if (!Check(PC->bFenceOpen && PC->FieldView().FenceQuote==0,TEXT("seller_open"))) return false;
        Use(true);
        Use(false);
        if (!Check(!PC->FieldOpen(),TEXT("seller_close_use"))) return false;
        Use(true);
        Use(false);
        if (!Check(PC->bFenceOpen && PC->FieldView().FenceQuote==0,TEXT("seller_reopen"))) return false;
        for (const auto& Item:PC->SeizablePack())
        {
            if (!Limit || !FencePrice(Item,BuyerPriceList)) continue;
            const int32 Count=FMath::Min<int32>(Limit,Item.Count);
            PC->FenceSelection.Add(Item.Id);
            PC->FenceCounts.Add(Count);
            Limit-=Count;
        }
        Enter();
        return Check(!PC->FieldOpen(),TEXT("seller_confirm"));
    };
    if (Phase==90)
    {
        int32 Players=0;
        for (TActorIterator<APryorsPlayerController> It(World);It;++It)
        {
            auto* Body=Cast<APryorsCharacter>(It->GetPawn());
            if (!Body || !It->FieldReady()) return;
            if (!Check(PryorsFFAScene::IsSafe(Body->GetActorLocation()) && !Body->ArenaBank &&
                !Body->ArenaDeaths && !Body->KOs && !It->ArenaLife.CanFight(),TEXT("fresh_player"))) return;
            ++Players;
        }
        if (Players<(FParse::Param(FCommandLine::Get(),TEXT("FFAWithPeer")) ? 2 : 1)) return;
        Check(World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty() &&
            !PryorsFFACash::Balance(*World,0) && !PryorsFFACash::Balance(*World,1),TEXT("rematch"));
        if (Phase<0) return;
        Phase=-1;
        // Exercise the other host choice after verifying the clean second round.
        if (FParse::Param(FCommandLine::Get(),TEXT("FFAExitProbe")))
        {
            auto* Room=World->GetGameState<APryorsGameState>();
            Room->ArenaWinner=TEXT("Exit probe");
            Room->ArenaWinningCash=1000000;
            Room->ForceNetUpdate();
            FTimerHandle Exit;
            World->GetTimerManager().SetTimer(Exit,FTimerDelegate::CreateWeakLambda(PC,[PC,World]()
            {
                PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    EKeys::N,IE_Pressed,1.f,false,FPlatformTime::Cycles64()));
            }),1.f,false);
        }
        return;
    }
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
        if (!Check(Shop.View==FPryorsBlockShop::EView::CarDraw && !Shop.DrawPrimaries.IsEmpty() &&
            !Shop.DrawSidearms.IsEmpty() && !Shop.DrawCars.IsEmpty(),TEXT("kit_draw"))) return;
        Shop.SetView(*PC,FPryorsBlockShop::EView::Closed);
        PC->ServerArena(Kit,2);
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
        ShelfLeft=Before;
        ShelfStarted=ShelfProgress=World->GetTimeSeconds();
        PC->ServerEmptyShelf(Fixture.Get());
        Next=ShelfStarted;
    }
    else if (Phase==13)
    {
        // Each object has its own timer. At low frame rates the first third
        // can still be in flight when a fixed two-second sample would fire.
        const double Now=World->GetTimeSeconds();
        const int32 Left=Fixture.IsValid() ? Fixture->Stock.Num() : -1;
        const int32 Expected=Before-(Before+2)/3;
        const bool Ready=PC->CanPickUpNow();
        const bool Progress=Left<ShelfLeft;
        constexpr double Stall=SecondContact+PryorsLootReveal::ReachCycle;
        const bool Waiting=!Ready && Left>=Expected && Left<=ShelfLeft && Now-ShelfProgress<=Stall;
        if (Progress || !Waiting)
            UE_LOG(LogTemp,Display,TEXT("FFA shelf start=%d left=%d expected=%d ready=%d elapsed=%.3f"),
                Before,Left,Expected,int32(Ready),Now-ShelfStarted);
        if (Waiting)
        {
            if (Progress) ShelfProgress=Now;
            ShelfLeft=Left;
            Next=Now;
            return;
        }
        if (!Check(Ready && Left==Expected && Left<=ShelfLeft,TEXT("stock"))) return;
        int32 ShelfValue=0;
        for (const auto& Item:PC->SeizablePack()) ShelfValue+=FencePrice(Item,BuyerPriceList);
        if (!Check(ShelfValue==135000,TEXT("shelf_value"))) return;
        // Supplement the real shelf with ten standard valuables for the first trip.
        for (int32 I=0;I<10;++I) if (!Check(PC->GrantHeistItem(115),TEXT("first_load"))) return;
        Stand(PryorsFFAScene::Buyers[0]+FVector(0,0,100),FRotator::ZeroRotator);
        if (!Offer()) return;
        PC->ServerArena(Deposit,-1);
        if (!Check(!Units(PC->SeizablePack(),Cash) && !P->ArenaBank && PryorsFFACash::Balance(*World,0)==FirstRun,TEXT("sale"))) return;
        Table(0);
        Next=World->GetTimeSeconds()+1.;
    }
    else if (Phase==14)
    {
        if (!AwaitPayment(0,EPaymentInput::Hold,TEXT("table"))) return;
        Use(false);
        if (!Check(Units(PC->SeizablePack(),Cash)==FirstRun,TEXT("release_payment"))) return;
        P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
        PC->ServerArena(Deposit,-1);
        Use(true);
        Use(false);
        const auto SafeView=PC->FieldView();
        if (!Check(SafeView.Mode==PryorsFieldInventoryUI::EMode::ArenaSafe && !P->ArenaBank &&
            SafeView.SafeCash==FirstRun && SafeView.SafeStack,TEXT("safe_open"))) return;
        Enter();
        if (!Check(P->ArenaBank==CashStack && PC->FieldView().SafeCash==FirstRun-CashStack,TEXT("one_stack"))) return;
        Phase=16;
        Next=World->GetTimeSeconds()+1.1;
        return;
    }
    else if (Phase==16)
    {
        FString Folder;
        if (FParse::Value(FCommandLine::Get(),TEXT("FFAShots="),Folder))
        {
            FScreenshotRequest::RequestScreenshot(Folder/TEXT("safe.png"),true,false);
            Phase=17;
            Next=World->GetTimeSeconds()+.45;
            return;
        }
        Phase=17;
        return;
    }
    else if (Phase==17)
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("FFAProbe")) && FApp::CanEverRender() &&
            !Check(PryorsFieldProbe::ExerciseSafe(*PC),TEXT("safe_card_drag_split"))) return;
        if (FApp::CanEverRender())
        {
            Phase=30;
            return;
        }
        Phase=38;
        return;
    }
    else if (Phase>=30 && Phase<38)
    {
        if (!Check(PryorsFieldProbe::SafeStroke(*PC,Phase-30),*FString::Printf(TEXT("safe_input_%d"),Phase-30))) return;
        if (Phase==33) Next=World->GetTimeSeconds()+1.8;
    }
    else if (Phase==38)
    {
        BankStacks();
        if (!Check(P->ArenaBank==FirstRun && !Units(PC->SeizablePack(),Cash),TEXT("deposit"))) return;
        Stand(PryorsFFAScene::Buyers[0]+FVector(0,0,100),FRotator::ZeroRotator);
        for (int32 I=0;I<17;++I) if (!Check(PC->GrantHeistItem(115),TEXT("second_load"))) return;
        if (!Offer() || !Check(PryorsFFACash::Balance(*World,0)==340000,TEXT("second_sale"))) return;
        Table(0);
        Phase=39;
        Next=World->GetTimeSeconds()+1.;
        return;
    }
    else if (Phase==39)
    {
        if (!AwaitPayment(0,EPaymentInput::Request,TEXT("second_pickup"))) return;
        if (PryorsFFACash::Balance(*World,0)) { Next=World->GetTimeSeconds()+PryorsLootReveal::ReachCycle; return; }
        Stand(PryorsFFAScene::Safe+FVector(100,0,100),FRotator::ZeroRotator);
        Use(true);
        Use(false);
        BankStacks();
        if (!Check(P->ArenaBank==675000 && !Units(PC->SeizablePack(),Cash) &&
            World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty(),TEXT("two_runs"))) return;
        Phase=14;
        PC->GrantHeistItem(Watch);
        P->SetActorLocation(PryorsFFAScene::Buyers[1]+FVector(0,0,100));
        if (!Offer()) return;
        Table(1);
        Next=World->GetTimeSeconds()+1.;
    }
    else if (Phase==15)
    {
        if (!AwaitPayment(1,EPaymentInput::Hold,TEXT("before_death"))) return;
        Use(false);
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
        for (int32 I=0;I<21;++I) if (!Check(PC->GrantHeistItem(115),TEXT("third_load"))) return;
        Stand(PryorsFFAScene::Buyers[1]+FVector(0,0,100),FRotator::ZeroRotator);
        if (!Offer(20)) return;
        if (!Check(Units(PC->SeizablePack(),115)==1 && PryorsFFACash::Balance(*World,1)==400000,TEXT("outer_sale"))) return;
        Table(1);
        Next=World->GetTimeSeconds()+1.2;
    }
    else if (Phase==5)
    {
        if (!AwaitPayment(1,EPaymentInput::Tap,TEXT("single_payment"))) return;
        Next=World->GetTimeSeconds()+SecondContact;
    }
    else if (Phase==6)
    {
        // A single tap continues collecting cash while cash remains on the table.
        if (!Check(PryorsFFACash::Balance(*World,1)<390000 && Units(PC->SeizablePack(),Cash)>10000 &&
            PC->bHoldingLoot,TEXT("continuous_tap_payment"))) return;
        PC->bHoldingLoot=false;
    }
    else
    {
        if (!AwaitPayment(1,EPaymentInput::Request,TEXT("collect"))) return;
        if (PryorsFFACash::Balance(*World,1)==200000)
        {
            P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
            Use(true);
            Use(false);
            BankStacks();
            if (!Check(P->ArenaBank==875000 && PryorsFFACash::Balance(*World,1)==200000,TEXT("split_payment"))) return;
            Table(1);
        }
        if (PryorsFFACash::Balance(*World,1)>0) { Next=World->GetTimeSeconds()+PryorsLootReveal::ReachCycle; return; }
        if (!Check(Units(PC->SeizablePack(),Cash)==200000 &&
            World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty(),TEXT("cash_not_banked"))) return;
        P->SetActorLocation(PryorsFFAScene::Safe+FVector(100,0,100));
        Use(true);
        Use(false);
        BankStacks();
        Check(P->ArenaBank==1000000 && Units(PC->SeizablePack(),Cash)==75000 && !World->GetGameState<APryorsGameState>()->ArenaWinner.IsEmpty(),TEXT("winner"));
        if (Phase<0) return;
        Phase=90;
        Next=2.;
        FString Folder;
        if (FParse::Value(FCommandLine::Get(),TEXT("FFAShots="),Folder))
        {
            FTimerHandle Capture;
            World->GetTimerManager().SetTimer(Capture,FTimerDelegate::CreateWeakLambda(PC,[Folder]()
            {
                FScreenshotRequest::RequestScreenshot(Folder/TEXT("winner.png"),true,false);
            }),.65f,false);
        }
        FTimerHandle Restart;
        World->GetTimerManager().SetTimer(Restart,FTimerDelegate::CreateWeakLambda(PC,[PC,World]()
        {
            PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                EKeys::Y,IE_Pressed,1.f,false,FPlatformTime::Cycles64()));
        }),2.f,false);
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
