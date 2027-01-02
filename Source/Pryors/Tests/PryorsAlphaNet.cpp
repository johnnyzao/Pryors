#include "PryorsAlphaNet.h"

#if !UE_BUILD_SHIPPING
#include "PryorsAdminMenu.h"
#include "PryorsAdminProp.h"
#include "PryorsAlpha.h"
#include "PryorsPlayerState.h"
#include "PryorsCombatKits.h"
#include "PryorsCar.h"
#include "PryorsBlock.h"
#include "PryorsConnection.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsPracticeCargo.h"
#include "PryorsBodyMesh.h"
#include "Components/DynamicMeshComponent.h"
#include "PryorsFieldCache.h"
#include "PryorsGallery.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCasings.h"
#include "PryorsCharacter.h"
#include "PryorsMenu.h"
#include "Containers/Ticker.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
    bool bHost=false, bOver=false, bTeamsOnly=false;
    int32 Stage=0, MenuStage=0, Port=0, Visits=0;
    double Since=0;
    FString Folder;

    void Advance(int32& Value,const TCHAR* Name)
    {
        ++Value;
        Since=FPlatformTime::Seconds();
        UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK role=%s step=%s"),bHost ? TEXT("host") : TEXT("guest"),Name);
    }
    void Finish(const FString& Error=FString())
    {
        bOver=true;
        if (Error.IsEmpty()) UE_LOG(LogTemp,Display,TEXT("ALPHA_NET DONE role=%s"),bHost ? TEXT("host") : TEXT("guest"))
        else UE_LOG(LogTemp,Error,TEXT("ALPHA_NET FAIL role=%s stage=%d menu=%d %s"),bHost ? TEXT("host") : TEXT("guest"),Stage,MenuStage,*Error);
    }
    void Shot(const TCHAR* Name) { FScreenshotRequest::RequestScreenshot(Folder/Name,true,false); }
    bool Waited(double Seconds) { return FPlatformTime::Seconds()-Since>=Seconds; }
    bool VaultTouched() { return IFileManager::Get().FileExists(*(FPaths::ProjectSavedDir()/TEXT("SaveGames/Base-v1.txt"))); }

    bool ReceiverReady(UWorld& World)
    {
        for (TActorIterator<AActor> Actor(&World);Actor;++Actor)
        {
            TInlineComponentArray<UPryorsBodyMesh*> Bodies(*Actor);
            for (UPryorsBodyMesh* Body : Bodies)
            {
                if (!Body || !Body->NpcPose.bActive || Body->NpcPose.VanBody.Get()!=Body || !Body->GetSkeletalMeshAsset()) continue;
                bool Jacket=false,Glasses=false;
                for (USceneComponent* Child : Body->GetAttachChildren())
                {
                    if (const auto* Garment=Cast<USkeletalMeshComponent>(Child))
                        Jacket|=Garment->ComponentHasTag(TEXT("StreetJacket")) && Garment->GetSkeletalMeshAsset();
                    if (const auto* Frames=Cast<UDynamicMeshComponent>(Child))
                        Glasses|=Frames->ComponentHasTag(TEXT("TradeTruckReceiverGlasses"));
                }
                if (Jacket && Glasses) return true;
            }
        }
        return false;
    }

    constexpr int32 EquipmentOffer=9000+3750+600+50+9000+90, DeathNotes=3*950+EquipmentOffer, ArrestNotes=788;
    int32 NotesIn(const APryorsPlayerController& PC)
    {
        return PryorsFieldGrid::Units(PC.SeizablePack(),PryorsFieldGrid::Cash);
    }
}

void FPryorsAlphaNet::CheckGuestCash(APryorsPlayerController& PC)
{
    static bool Carried=false,Died=false,Returned=false,CarriedAgain=false;
    const auto* Body=Cast<APryorsCharacter>(PC.GetPawn());
    if (!Body) return;
    const int32 Notes=NotesIn(PC);
    if (!Carried && Notes==DeathNotes)
    {
        Carried=true;
        // Acknowledge the replicated stack before the server eliminates this player.
        PC.ServerFieldAccess(++PC.FieldRequest,uint8(PryorsFieldInventoryUI::EMode::Player),nullptr);
    }
    else if (Carried && !Died && !Notes && Body->Out())
    {
        Died=true;
        Advance(Stage,TEXT("death-lost-carried-notes"));
    }
    else if (Died && !Returned)
    {
        auto& Shop=PC.GetWorld()->GetGameState<APryorsGameState>()->Block->Shop;
        if (PC.bChoosingReturn && Shop.View==FPryorsBlockShop::EView::Teams)
        {
            Shop.Row=PryorsCombatKits::ContinueRow;
            Shop.Input(PC,EKeys::Enter);
            if (Shop.View!=FPryorsBlockShop::EView::CarDraw) { Finish(TEXT("missing return kit")); return; }
            Shop.PendingDrawCar=INDEX_NONE;
            Shop.SetView(PC,FPryorsBlockShop::EView::Closed);
            PC.ServerChooseReturn(Shop.RolledKit());
        }
        else if (!PC.bChoosingReturn && Shop.View==FPryorsBlockShop::EView::CarDraw && !Body->Out())
        {
            Shop.SetView(PC,FPryorsBlockShop::EView::Closed);
            Returned=true;
            Advance(Stage,TEXT("returned-on-foot"));
        }
    }
    else if (Returned && !CarriedAgain && Notes==ArrestNotes)
    {
        CarriedAgain=true;
        PC.ServerFieldAccess(++PC.FieldRequest,uint8(PryorsFieldInventoryUI::EMode::Player),nullptr);
    }
    else if (CarriedAgain && !Notes && Body->Out())
    {
        Advance(Stage,TEXT("arrest-lost-carried-notes"));
        Finish();
    }
}

void FPryorsAlphaNet::CheckServerCash(APryorsPlayerController& Officer,APryorsPlayerController& Buyer,APryorsCharacter& Body)
{
    enum class EStep { BeforeDeath, Return, BeforeArrest };
    static EStep Step=EStep::BeforeDeath;
    auto* World=Officer.GetWorld();
    const FVector Stop=FPryorsBlock::Origin+FVector(-7160,-470,100);
    const int32 Notes=NotesIn(Buyer);
    const auto Move=[&](APryorsCharacter& Player,const FVector& Place)
    {
        return Player.TeleportTo(Place,FRotator::ZeroRotator);
    };
    const auto CloseInventory=[&]()
    {
        Buyer.ServerFieldAccess(Buyer.FieldAuthorityRequest,0,nullptr);
    };
    switch (Step)
    {
    case EStep::BeforeDeath:
        if (!Buyer.FieldAuthorityMode) return;
        if (Notes!=DeathNotes) { Finish(TEXT("missing death notes")); return; }
        CloseInventory();
        World->GetAuthGameMode<APryorsGameMode>()->Eliminate(&Body);
        if (!Body.Out() || NotesIn(Buyer))
        { Finish(TEXT("death did not clear carried notes")); return; }
        for (TActorIterator<APryorsFieldCache> Box(World);Box;++Box)
            if (Box->Kind==APryorsFieldCache::Person && PryorsFieldGrid::Units(Box->Stock,PryorsFieldGrid::Cash)==DeathNotes)
            {
                Advance(Stage,TEXT("death-bag-with-gear-payment"));
                Step=EStep::Return;
                return;
            }
        Finish(TEXT("missing notes in death bag"));
        break;
    case EStep::Return:
        if (Buyer.bAwaitingReturn || Body.Out() || !Body.OnFootNow()) return;
        if (Notes || !Buyer.GrantFieldCash(ArrestNotes)) { Finish(TEXT("arrest notes")); return; }
        Step=EStep::BeforeArrest;
        break;
    case EStep::BeforeArrest:
        if (!Buyer.FieldAuthorityMode) return;
        if (Notes!=ArrestNotes) { Finish(TEXT("missing arrest notes")); return; }
        auto* Police=Cast<APryorsCharacter>(Officer.GetPawn());
        if (!Police || !Move(Body,Stop) || !Move(*Police,Stop-FVector(160,0,0)))
        { Finish(TEXT("arrest setup")); return; }
        CloseInventory();
        if (PryorsAlpha::ArrestTarget(*Police)!=&Body) { Finish(TEXT("no arrest target")); return; }
        Police->TryPickup();
        if (!Body.Out() || NotesIn(Buyer))
        { Finish(TEXT("arrest did not confiscate carried notes")); return; }
        Advance(Stage,TEXT("arrest-788"));
        Finish();
        break;
    }
}

void FPryorsAlphaNet::Start(UPryorsConnection& Link)
{
    FString Role;
    if (!FParse::Value(FCommandLine::Get(),TEXT("PryorsAlphaNet="),Role)) return;
    bHost=Role==TEXT("host");
    bTeamsOnly=FParse::Param(FCommandLine::Get(),TEXT("TestRoomTeams"));
    if (bTeamsOnly) MenuStage=2;
    FParse::Value(FCommandLine::Get(),TEXT("PryorsAlphaPort="),Port);
    FParse::Value(FCommandLine::Get(),TEXT("PryorsAlphaShots="),Folder);
    Since=FPlatformTime::Seconds();
    FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(&Link,[&Link](float)
    {
        if (!bOver) Tick(Link);
        return !bOver;
    }),.1f);
}

void FPryorsAlphaNet::Tick(UPryorsConnection& Link)
{
    UWorld* World=Link.GetGameInstance()->GetWorld();
    auto* Local=World ? World->GetFirstPlayerController() : nullptr;
    if (!Local || !World->HasBegunPlay()) return;
    if (auto* Gallery=Cast<APryorsGallery>(Local)) { Menu(*Gallery); return; }
    auto* PC=Cast<APryorsPlayerController>(Local);
    if (!PC) return;
    if (!PryorsAlpha::Active(World))
    {
        if (World->GetNetMode()!=NM_Standalone || !PC->GetPawn() || !PC->FieldReady() || !Waited(1.)) return;
        if (MenuStage==2)
        {
            if (bTeamsOnly)
            {
                auto& Block=*World->GetGameState<APryorsGameState>()->Block;
                if (FVector::Dist2D(PC->GetPawn()->GetActorLocation(),Block.Spawn(0))>10.)
                { Finish(TEXT("solo entry moved")); return; }
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET solo entry verified"));
                auto& Shop=Block.Shop;
                // Teams only exist inside a room.
                if (Shop.View!=FPryorsBlockShop::EView::CarDraw) { Finish(TEXT("missing kit draw")); return; }
                // This fixture opens a room immediately, before solo practice starts.
                Shop.SetView(*PC,FPryorsBlockShop::EView::Closed);
            }
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::F4,IE_Pressed,1.f));
            if (!PC->bRoomOpen) { Finish(TEXT("room controls unavailable")); return; }
            if (!bHost)
            {
                PC->RoomInput(EKeys::Down);
                PC->RoomAddress=TEXT("999.1");
                PC->RoomInput(EKeys::Enter);
                PC->RoomInput(EKeys::Enter);
                if (PC->RoomStatus.IsEmpty() || PC->RoomRow!=1) { Finish(TEXT("bad address accepted")); return; }
                PC->RoomAddress=FString::Printf(TEXT("127.0.0.1:%d"),Port);
                PC->RoomInput(EKeys::Enter);
            }
            Shot(bHost ? TEXT("page-host.png") : TEXT("page-guest.png"));
            Advance(MenuStage,TEXT("page"));
        }
        else if (MenuStage==3)
        {
            Advance(MenuStage,TEXT("connect"));
            PC->RoomInput(EKeys::Enter);
        }
        else if (MenuStage==5)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::F4,IE_Pressed,1.f));
            if (!PC->bRoomOpen || PC->RoomAddress!=FString::Printf(TEXT("127.0.0.1:%d"),Port))
            { Finish(TEXT("address lost ")+PC->RoomAddress); return; }
            PC->RoomRow=2;
            Advance(MenuStage,TEXT("reconnect"));
            PC->RoomInput(EKeys::Enter);
        }
        return;
    }
    if (bTeamsOnly)
    {
        // A second editor can take more than 90 seconds to cold-load the town while the test queue is full.
        const bool WaitingForPeer=bHost && Stage==1;
        if (Waited(WaitingForPeer ? 210. : 90.))
        { Finish(TEXT("team replication timeout")); return; }
        if (!PC->FieldReady()) return;
        if (bHost && !Stage)
        {
            UE_LOG(LogTemp,Display,TEXT("ALPHA_NET room port=%d"),World->URL.Port);
            Advance(Stage,TEXT("waiting"));
        }
        const auto* Me=PC->GetPlayerState<APryorsPlayerState>();
        if (!Me) return;
        static bool CheckingReturn=false,Arrived=false;
        if (!Arrived)
        {
            // Both arrive alone, join a team by its row and must read each other's name before going in.
            auto& Shop=World->GetGameState<APryorsGameState>()->Block->Shop;
            const int32 Own=bHost ? 1 : 0;
            static bool Joined=false,Listed=false;
            if (Listed)
            {
                if (!Waited(1.)) return;
                Shop.Row=PryorsCombatKits::ContinueRow;
                Shop.Input(*PC,EKeys::Enter);
                if (Shop.View!=FPryorsBlockShop::EView::CarDraw) { Finish(TEXT("arrival kit missing")); return; }
                Shop.PendingDrawCar=INDEX_NONE;
                Shop.SetView(*PC,FPryorsBlockShop::EView::Closed);
                PC->ServerChooseReturn(Shop.RolledKit());
                Arrived=true;
                Since=FPlatformTime::Seconds();
                return;
            }
            if (Shop.View!=FPryorsBlockShop::EView::Teams) return;
            if (!Joined)
            {
                if (Me->RoomTeam<PryorsAlpha::FirstSolo || !PryorsAlpha::Members(World,PryorsAlpha::SoloChoice).Contains(Me))
                { Finish(TEXT("arrival is not solo")); return; }
                Shop.Row=Own;
                Shop.Input(*PC,EKeys::Enter);
                if (Shop.View!=FPryorsBlockShop::EView::Teams || Shop.Row!=PryorsCombatKits::ContinueRow)
                { Finish(TEXT("joining left the team list")); return; }
                Joined=true;
                return;
            }
            const auto Mine=PryorsAlpha::Members(World,Own),Theirs=PryorsAlpha::Members(World,1-Own);
            if (Mine.Num()!=1 || Mine[0]!=Me || Theirs.Num()!=1 || Theirs[0]->GetPlayerName().IsEmpty()) return;
            Shot(bHost ? TEXT("team-host.png") : TEXT("team-guest.png"));
            Listed=true;
            Since=FPlatformTime::Seconds();
            return;
        }
        if (CheckingReturn)
        {
            auto& Shop=World->GetGameState<APryorsGameState>()->Block->Shop;
            if (!bHost && Shop.View==FPryorsBlockShop::EView::Teams)
            {
                if (!PC->bChoosingReturn || !PC->bShowMouseCursor) { Finish(TEXT("return focus")); return; }
                // Same team as the host this time, seen in the list before returning.
                if (Me->RoomTeam!=PryorsAlpha::FirstTeam+1)
                {
                    if (Shop.Row!=PryorsCombatKits::ContinueRow || !Waited(.5)) return;
                    Shop.Row=1;
                    Shop.Input(*PC,EKeys::Enter);
                    Since=FPlatformTime::Seconds();
                    return;
                }
                if (PryorsAlpha::Members(World,1).Num()!=2) return;
                Shop.Row=PryorsCombatKits::ContinueRow;
                Shop.Input(*PC,EKeys::Enter);
                if (Shop.View!=FPryorsBlockShop::EView::CarDraw) { Finish(TEXT("return kit missing")); return; }
                return;
            }
            if (!bHost && (PC->bChoosingReturn || Shop.Open())) return;
            for (TActorIterator<APryorsPlayerController> It(World);It;++It)
            {
                if (bHost && *It==PC) continue;
                auto* Body=Cast<APryorsCharacter>(It->GetPawn());
                PryorsCombatKits::FLoadout Loadout;
                if (!Body || Body->Out() || Me->RoomTeam!=PryorsAlpha::FirstTeam+1 || PryorsAlpha::Members(World,1).Num()!=2 ||
                    !PryorsCombatKits::Decode(It->RoomKit,Loadout) || !It->FieldOwnsDesign(Loadout.Primary)) return;
                if (!Body->Ride || Body->Ride->Driver!=Body || Body->RideSeat!=0) return;
                if (!bHost && (Shop.DrawCars.IsEmpty() || Body->Ride->FleetIndex()!=Shop.DrawCars[0] || PC->bShowMouseCursor)) return;
                Advance(Stage,TEXT("death-team-kit-car"));
                Finish();
                return;
            }
            return;
        }
        static bool TestingCargo=false;
        if (FParse::Param(FCommandLine::Get(),TEXT("TestRoomCargo")))
        {
            if (!TestingCargo)
            {
                auto& Panel=World->GetGameState<APryorsGameState>()->Block->Shop;
                if (PC->bChoosingReturn || Panel.View!=FPryorsBlockShop::EView::CarDraw) return;
                Panel.SetView(*PC,FPryorsBlockShop::EView::Closed);
                TestingCargo=true;
                Advance(Stage,TEXT("cargo-on-foot"));
            }
            FString Error;
            if (PryorsPracticeCargo::TestRoom(*PC,bHost,Error)) Finish(Error);
            return;
        }
        static bool TestingSales=false;
        // The sales scenario starts on foot. The team and car runs exercise the random car delivery.
        if (!TestingSales && FParse::Param(FCommandLine::Get(),TEXT("TestRoomSales")))
        {
            auto& Panel=World->GetGameState<APryorsGameState>()->Block->Shop;
            if (PC->bChoosingReturn || Panel.View!=FPryorsBlockShop::EView::CarDraw) return;
            const auto CheckSpecialty=[](uint8 Kind)
            {
                const FPryorsFieldItem Item{1,Kind};
                const int32 Base=PryorsFieldGrid::SaleValue(Item);
                return Base>0 && PryorsFieldGrid::FencePrice(Item,0)==Base+Base/2 &&
                    PryorsFieldGrid::FencePrice(Item)==Base;
            };
            if (!CheckSpecialty(111) || !CheckSpecialty(119) ||
                PryorsFieldGrid::FencePrice({1,130},0)<=0 || PryorsFieldGrid::FencePrice({1,134},0)!=1500)
            { Finish(TEXT("fence specialty prices")); return; }
            Panel.SetView(*PC,FPryorsBlockShop::EView::Closed);
            TestingSales=true;
            Advance(Stage,TEXT("fence-on-foot"));
        }
        if (TestingSales)
        {
            static bool ReceiverChecked=false;
            static double ReceiverDeadline=0.;
            if (!bHost && !ReceiverChecked)
            {
                if (ReceiverReady(*World))
                {
                    ReceiverChecked=true;
                    UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK sales receiver body jacket glasses"));
                }
                else
                {
                    if (ReceiverDeadline==0.) ReceiverDeadline=World->GetTimeSeconds()+10.;
                    if (World->GetTimeSeconds()>=ReceiverDeadline) Finish(TEXT("missing sales receiver body, jacket or glasses"));
                    return;
                }
            }
            static int32 Completed=0;
            const int32 Offer=950+(Completed==2 ? EquipmentOffer : 0);
            const int32 Expected=Completed*950+Offer;
            const FVector Pickup=FPryorsBlock::Origin+PryorsPracticeCargo::BuyerPoint+FVector(145,0,100);
            if (VaultTouched() || PC->SaleStart>=0) { Finish(TEXT("sale isolation")); return; }
            if (!bHost)
            {
                if (Completed==3) { CheckGuestCash(*PC); return; }
                static int32 Opened=-1;
                if (Opened!=Completed)
                {
                    for (TActorIterator<APryorsFieldCache> Box(World);Box;++Box)
                    {
                        if (Box->Title!=FString::Printf(TEXT("Sale test %d"),Completed)) continue;
                        const auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn());
                        if (!Pawn || !Box->CanReach(*Pawn)) return;
                        PC->SetControlRotation(FRotator(-8,180,0));
                        Shot(*FString::Printf(TEXT("approach-%d.png"),Completed+1));
                        PC->ServerFieldAccess(++PC->FieldRequest,uint8(PryorsFieldInventoryUI::EMode::Loot),*Box);
                        Opened=Completed;
                        UE_LOG(LogTemp,Display,TEXT("ALPHA_NET guest opening bag %d"),Completed);
                        break;
                    }
                    return;
                }
                static double Retry=0;
                if (PC->FieldExternal.Num() && PC->FieldLootValue()==Completed*950 && World->GetTimeSeconds()>Retry)
                {
                    PC->ServerFieldMove(PC->FieldRequest,PC->FieldExternal[0].Id,uint8(PryorsFieldInventoryUI::EZone::Pack),INDEX_NONE);
                    Retry=World->GetTimeSeconds()+.4;
                }
                auto* Buyer=Cast<APryorsCharacter>(PC->GetPawn());
                const int32 Notes=PryorsFieldGrid::Units(PC->FieldPack,PryorsFieldGrid::Cash);
                if (Buyer && PC->FencePoint(*Buyer)!=INDEX_NONE && Notes==Completed*950 &&
                    PC->SaleStart<0 && World->GetTimeSeconds()>Retry && PC->FieldLootValue()==Notes+950)
                {
                    if (!PC->FieldOpen())
                    {
                        static int32 Looked=INDEX_NONE;
                        if (Looked!=Completed)
                        {
                            Looked=Completed;
                            PC->SetControlRotation(FRotator(-7,Completed==1 ? 163 : 180,0));
                            Shot(*FString::Printf(TEXT("van-%d.png"),Completed+1));
                            Retry=World->GetTimeSeconds()+.45;
                            return;
                        }
                        PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E,IE_Pressed,1.f));
                        if (!PC->bFenceOpen) { Finish(TEXT("fence input")); return; }
                        for (const auto& Item:PC->FenceStock())
                        {
                            using namespace PryorsFieldGrid;
                            const bool Plate=Item.Kind==PryorsTrade::Plate && Item.Cell==HotbarCell;
                            const bool Gear=Item.Kind==WeaponBase || Item.Kind==7 || Item.Kind==1 || Item.Kind==AmmoBase;
                            if (Item.Kind!=Watch && !(Completed==2 && (Plate || Gear))) continue;
                            PC->FenceSelection.Add(Item.Id);
                            PC->FenceCounts.Add(Plate ? 1 : IsAmmo(Item.Kind) ? 30 : Item.Count);
                        }
                        if (PC->FieldView().FenceQuote!=Offer)
                        {
                            for (const auto& Item:PC->FieldPack)
                                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET offer kind=%d count=%d personal=%d price=%d"),
                                    Item.Kind,Item.Count,Item.bPersonal,PryorsFieldGrid::FencePrice(Item,0));
                            Finish(FString::Printf(TEXT("fence price %d expected %d"),PC->FieldView().FenceQuote,Offer));
                            return;
                        }
                        if (!Completed)
                        {
                            const int32 Id=PC->FenceSelection[0];
                            PC->ServerFence(PC->FieldRequest,{Id,Id},1900,{});
                            PC->ServerFence(PC->FieldRequest,{Id},9999,{});
                            PC->ServerFence(PC->FieldRequest,{Id},950,{2});
                        }
                        Shot(*FString::Printf(TEXT("fence-%d.png"),Completed+1));
                        Retry=World->GetTimeSeconds()+.45;
                    }
                    else if (PC->bFenceOpen)
                    {
                        PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter,IE_Pressed,1.f));
                        Retry=World->GetTimeSeconds()+.8;
                    }
                }
                if (Buyer && PC->SaleStart<0 && Notes<Expected && FVector::Dist2D(Pickup,Buyer->GetActorLocation())<60 &&
                    World->GetTimeSeconds()>Retry && PryorsPracticeCargo::TryUse(*PC,*Buyer))
                {
                    PC->SetControlRotation(FRotator(-18,199,0));
                    Shot(*FString::Printf(TEXT("payment-%d.png"),Completed+1));
                    Retry=World->GetTimeSeconds()+.5;
                }
                if (Notes==Expected && PC->FieldLootValue()==Notes && PC->SaleStart<0)
                {
                    UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK guest sale %d cash=%d"),Completed+1,Notes);
                    ++Completed;
                    if (Completed==3) Since=FPlatformTime::Seconds();
                }
                return;
            }
            for (TActorIterator<APryorsPlayerController> It(World);It;++It)
            {
                if (*It==PC) continue;
                auto* Body=Cast<APryorsCharacter>(It->GetPawn());
                if (!Body || It->bArrivalChoice) return;
                static bool Started=false;
                static double Next=0;
                const double Now=World->GetTimeSeconds();
                if (Now<Next) return;
                if (Completed==3) { CheckServerCash(*PC,**It,*Body); return; }
                const FVector Centre=FPryorsBlock::Origin+PryorsAlpha::SalePoints[0]+FVector(0,0,100);
                if (!Started)
                {
                    static int32 Placed=-1;
                    if (Placed!=Completed)
                    {
                        auto* Mode=World->GetAuthGameMode<APryorsGameMode>();
                        const FVector Approach=Centre+FVector(235,0,0);
                        if (!Body->TeleportTo(Approach,FRotator(0,180,0))) { Finish(TEXT("blocked sale approach")); return; }
                        TArray<FPryorsFieldItem> Stock;
                        if (!PryorsFieldGrid::AddUnits(Stock,PryorsFieldGrid::Watch,1,false,[Mode]{return Mode->AllocateFieldItem();}))
                        { Finish(TEXT("no space for watch")); return; }
                        APryorsFieldCache::Create(*World,APryorsFieldCache::Person,Approach-FVector(90,0,96),
                            FString::Printf(TEXT("Sale test %d"),Completed),MoveTemp(Stock));
                        Placed=Completed;
                        return;
                    }
                    if (It->FieldLootValue()!=(Completed+1)*950) return;
                    if (It->FieldAuthorityMode) It->ServerFieldAccess(It->FieldAuthorityRequest,0,nullptr);
                    if (Completed==2)
                    {
                        using namespace PryorsFieldGrid;
                        auto* Mode=World->GetAuthGameMode<APryorsGameMode>();
                        // Make space for the fixture independently of the room's free ammunition loadout.
                        It->FieldPack.RemoveAll([](const FPryorsFieldItem& Item)
                        { return Item.Cell!=HotbarCell && Item.Kind!=Cash && Item.Kind!=Watch; });
                        for (auto& Item : It->FieldEquipment)
                            if (Item.Kind==WeaponBase) Item.Rarity=Epic;
                        FPryorsFieldItem Rifle{Mode->AllocateFieldItem(),WeaponBase};
                        Rifle.Rarity=Epic;
                        if (!Insert(It->FieldPack,Rifle) || !Insert(It->FieldPack,{Mode->AllocateFieldItem(),7}) ||
                            !Insert(It->FieldPack,{Mode->AllocateFieldItem(),1}) ||
                            !AddUnits(It->FieldPack,AmmoBase,60,false,[Mode]{return Mode->AllocateFieldItem();}))
                        { Finish(TEXT("gear setup")); return; }
                        It->ForceNetUpdate();
                    }
                    if (!Body->TeleportTo(Centre,FRotator(0,180,0)))
                    { Finish(TEXT("sale setup")); return; }
                    Started=true;
                    Next=Now+.6;
                    return;
                }
                if (It->SaleStart>=0) { Finish(TEXT("unexpected fence delay")); return; }
                const int32 Notes=PryorsFieldGrid::Units(It->FieldPack,PryorsFieldGrid::Cash);
                if (Notes!=Expected)
                {
                    const auto* Post=PryorsPracticeCargo::Find(World);
                    if (!Post || !Post->Payment || FVector::Dist2D(Pickup,Body->GetActorLocation())<60) return;
                    if (Post->Payment!=Offer || Post->BundleCount()!=(Offer+499)/500 || Notes!=Completed*950 || It->SaleStart>=0 ||
                        !Body->TeleportTo(Pickup,FRotator(0,180,0))) { Finish(TEXT("table payment")); return; }
                    return;
                }
                if (Completed==2 && (!It->FieldPack.ContainsByPredicate([](const FPryorsFieldItem& Item)
                    { return !Item.bPersonal && Item.Kind==PryorsFieldGrid::AmmoBase && Item.Count==30; }) ||
                    It->FieldPack.ContainsByPredicate([](const FPryorsFieldItem& Item)
                    { return PryorsFieldGrid::IsWeapon(Item.Kind) || Item.Kind==7 || Item.Kind==1; })))
                { Finish(TEXT("partial equipment sale")); return; }
                if (Completed==2 && (PryorsFieldGrid::Units(It->FieldPack,PryorsTrade::Plate)!=
                    PryorsCombatKits::SupplyCount(PryorsTrade::Plate)-1 || It->FieldShortcuts[0]!=0))
                { Finish(TEXT("personal kit sale")); return; }
                if (It->FieldOwnsDesign(PryorsCombatKits::Choices[0].Primary)!=(Completed!=2) ||
                    It->FieldLootValue()!=Notes || It->SaleStart>=0 || FVector::Dist2D(Pickup,Body->GetActorLocation())>90)
                { Finish(TEXT("incorrect sale")); return; }
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK server sale %d cash=%d"),Completed+1,Notes);
                ++Completed;
                if (Completed==3) Since=FPlatformTime::Seconds();
                Started=false;
                Next=Now+1.5;
                return;
            }
            return;
        }
        const auto* Own=PC->GetPlayerState<APryorsPlayerState>();
        if (!Own) return;
        for (const auto& Entry:World->GetGameState<APryorsGameState>()->PlayerArray)
        {
            const auto* Other=Cast<APryorsPlayerState>(Entry.Get());
            if (!Other || Other==Own || Other->IsABot() || Other->IsInactive()) continue;
            const auto Kit=PryorsCombatKits::Choices[bHost ? 2 : 0];
            auto& Shop=World->GetGameState<APryorsGameState>()->Block->Shop;
            if (PC->bChoosingReturn || Shop.Open()) return;
            if (bHost)
                for (TActorIterator<APryorsPlayerController> It(World);It;++It) if (It->bArrivalChoice) return;
            if (Own->bEast!=bHost || Other->bEast==bHost || Own->Profile==Other->Profile ||
                !PC->FieldOwnsDesign(Kit.Primary) || !PC->FieldOwnsDesign(Kit.Sidearm) ||
                PC->FieldReserve(Kit.Primary)!=PryorsCombatKits::Reserve(Kit.Primary)) return;
            for (const auto Type:Caldera::Active)
                if (PryorsFieldGrid::Units(PC->SeizablePack(),uint8(PryorsFieldGrid::UtilityBase+Type))!=5) return;
            static bool DrawVerified=false,GuestSeated=false,ClearedDraw=false;
            if (!DrawVerified)
            {
                auto* MePawn=Cast<APryorsCharacter>(PC->GetPawn());
                if (!MePawn || !MePawn->Ride || MePawn->Ride->Driver!=MePawn || MePawn->RideSeat!=0 ||
                    Shop.DrawCars.IsEmpty() || MePawn->Ride->FleetIndex()!=Shop.DrawCars[0] || PC->bShowMouseCursor) return;
                DrawVerified=true;
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK room car draw role=%s model=%d"),bHost ? TEXT("host") : TEXT("guest"),Shop.DrawCars[0]);
                if (!bHost)
                {
                    MePawn->ServerUseVehicle(nullptr,FRotator::ZeroRotator);
                    // The host verifies the dismount and can eliminate us before the next
                    // client tick. Do not require the pre-death inventory a second time.
                    if (!FParse::Param(FCommandLine::Get(),TEXT("TestRoomCars")))
                    {
                        Advance(Stage,TEXT("replicated-teams-and-kit"));
                        CheckingReturn=true;
                        return;
                    }
                }
            }
            if (!ClearedDraw)
            {
                auto* MePawn=Cast<APryorsCharacter>(PC->GetPawn());
                if (bHost)
                {
                    auto* GuestPawn=Cast<APryorsCharacter>(Other->GetPawn());
                    if (!MePawn || !GuestPawn) return;
                    if (!GuestSeated)
                    {
                        if (!GuestPawn->Ride || GuestPawn->Ride->Driver!=GuestPawn) return;
                        GuestSeated=true;
                        return;
                    }
                    if (GuestPawn->Ride) return;
                    auto* Mode=World->GetAuthGameMode<APryorsGameMode>();
                    Mode->ResetRunner(MePawn,true);
                    Mode->ResetRunner(GuestPawn,true);
                    Shop.ClearFleet();
                    ClearedDraw=true;
                }
                else
                {
                    if (!MePawn || MePawn->Ride) return;
                    ClearedDraw=true;
                }
            }
            if (FParse::Param(FCommandLine::Get(),TEXT("TestRoomCars")))
            {
                static bool Requested=false;
                if (!Requested)
                {
                    if (!PC->GetPawn()) return;
                    PC->ServerTestZoneCar(-1);
                    PC->ServerTestZoneCar(APryorsCar::GarageCars[bHost ? 3 : 4]);
                    Requested=true;
                    return;
                }
                int32 Found=0,Spots=0;
                for (TActorIterator<APryorsCar> It(World);It;++It)
                {
                    const FVector P=It->GetActorLocation()-FPryorsBlock::Origin;
                    if (FMath::Abs(P.X+2300)>100 || FMath::Abs(P.Y)>1450) continue;
                    const int32 Slot=FMath::RoundToInt((P.Y+1320)/660.);
                    if (Spots & (1<<Slot)) { Finish(TEXT("duplicate car spot")); return; }
                    Spots|=1<<Slot;
                    if (It->FleetIndex()==APryorsCar::GarageCars[3]) Found|=1;
                    if (It->FleetIndex()==APryorsCar::GarageCars[4]) Found|=2;
                }
                if (Found!=3) return;
                if (Spots!=6) { Finish(TEXT("unexpected delivery spots")); return; }
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET OK two catalogue models in distinct spots"));
            }
            if (bHost)
            {
                auto* HostPawn=Cast<APryorsCharacter>(PC->GetPawn());
                auto* GuestPawn=Cast<APryorsCharacter>(Other->GetPawn());
                if (!HostPawn || !GuestPawn) return;
                const auto InRing=[](const APryorsCharacter& Runner,bool East)
                {
                    return FVector::Dist2D(Runner.GetActorLocation(),PryorsAlpha::EntryCentre(East))<=PryorsAlpha::EntryRadius;
                };
                if (!InRing(*HostPawn,true) || !InRing(*GuestPawn,false))
                { Finish(TEXT("incorrect initial team entry")); return; }
                auto* Mode=World->GetAuthGameMode<APryorsGameMode>();
                const FVector Occupied=GuestPawn->GetActorLocation();
                GuestPawn->SetActorLocation(HostPawn->GetActorLocation()+FVector(0,160,0));
                HostPawn->SetActorLocation(Occupied);
                Mode->ResetRunner(GuestPawn,true);
                const double Gap=FVector::Dist2D(HostPawn->GetActorLocation(),GuestPawn->GetActorLocation());
                if (!InRing(*GuestPawn,false) || Gap<120.)
                { Finish(TEXT("blocked west respawn")); return; }
                Mode->ResetRunner(HostPawn,true);
                if (!InRing(*HostPawn,true)) { Finish(TEXT("incorrect east respawn")); return; }
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET team entries and returns verified occupied gap=%.0f"),Gap);
            }
            Advance(Stage,TEXT("replicated-teams-and-kit"));
            CheckingReturn=true;
            if (bHost) World->GetAuthGameMode<APryorsGameMode>()->Eliminate(Cast<APryorsCharacter>(Other->GetPawn()));
            return;
        }
        return;
    }
    if (bHost)
    {
        if (World->GetNetMode()!=NM_ListenServer) Finish(TEXT("the room did not open"));
        else Host(*World);
    }
    else if (auto* Runner=Cast<APryorsCharacter>(PC->GetPawn())) Guest(*PC,*Runner);
}

void FPryorsAlphaNet::Menu(APryorsGallery& Gallery)
{
    if (Gallery.IsMenuLoading()) { Gallery.Action(EKeys::Enter); Since=FPlatformTime::Seconds(); return; }
    if (!Waited(1.)) return;
    const int32 ReturnRow=Gallery.ShortMenu() ? PryorsMenu::Enter : int32(PryorsMenu::Map);
    switch (MenuStage)
    {
    case 0:
        Gallery.MenuRow=PryorsMenu::Map;
        Gallery.Action(EKeys::Enter);
        Gallery.Action(EKeys::Four);
        if (!Gallery.bMap || Gallery.WorldMap.Focus!=PryorsWorldMap::TestZone) { Finish(TEXT("map destination")); return; }
        if (bHost) Shot(TEXT("menu.png"));
        Advance(MenuStage,TEXT("menu"));
        break;
    case 1:
        Advance(MenuStage,TEXT("enter-testzone"));
        if (!Gallery.WorldMap.There()) Gallery.Action(EKeys::Enter);
        Gallery.Action(EKeys::Enter);
        break;
    case 4:
        if (bHost || Visits!=1) { if (Waited(40.)) Finish(TEXT("travel failed: ")+Gallery.Status); return; }
        if (Gallery.MenuRow!=ReturnRow || Gallery.bBase) { Finish(FString::Printf(TEXT("wrong return row %d expected %d"),Gallery.MenuRow,ReturnRow)); return; }
        Advance(MenuStage,TEXT("back-in-menu"));
        Gallery.MenuRow=PryorsMenu::Map;
        Gallery.Action(EKeys::Enter);
        Gallery.Action(EKeys::Four);
        if (!Gallery.bMap || Gallery.WorldMap.Focus!=PryorsWorldMap::TestZone) { Finish(TEXT("rejoin destination")); return; }
        // The first one skips the camera move.
        Gallery.Action(EKeys::Enter);
        Gallery.Action(EKeys::Enter);
        break;
    case 6:
        if (Visits<2) { if (Waited(40.)) Finish(TEXT("rejoin failed")); return; }
        if (Gallery.MenuRow!=ReturnRow || Gallery.bBase) { Finish(FString::Printf(TEXT("host loss row %d expected %d"),Gallery.MenuRow,ReturnRow)); return; }
        if (VaultTouched()) { Finish(TEXT("vault written")); return; }
        Finish();
        break;
    }
}

FString FPryorsAlphaNet::Fault(const APryorsPlayerController& PC,const APryorsCharacter& Runner,int32 Plates)
{
    TMap<int32,int32> Count,Stacks;
    int32 Weapons=0;
    for (const auto* Items : {&PC.FieldPack,&PC.FieldEquipment,&PC.FieldPouch})
        for (const auto& Item : *Items)
            if (PryorsFieldGrid::IsWeapon(Item.Kind)) ++Weapons;
            else
            {
                Count.FindOrAdd(Item.Kind)+=Item.Count;
                ++Stacks.FindOrAdd(Item.Kind);
            }
    // Every supply fits in one stack. Each weapon must have its model's fixed grade.
    for (const int32 Kind : {int32(PryorsTrade::Plate),int32(PryorsTrade::MedicKit),
        int32(PryorsTrade::Syringe),int32(PryorsTrade::Cocaine),int32(PryorsTrade::RepairKit)})
        if (Stacks.FindRef(Kind)!=1) return FString::Printf(TEXT("supply %d in %d stacks"),Kind,Stacks.FindRef(Kind));
    for (const auto& Item : PC.FieldEquipment)
        if (PryorsFieldGrid::IsWeapon(Item.Kind) && !PryorsFieldGrid::AllowsRarity(Item.Kind-PryorsFieldGrid::WeaponBase,Item.Rarity))
            return FString::Printf(TEXT("weapon %d rarity %d"),Item.Kind,Item.Rarity);
    int32 Keys=0;
    for (const int32 Key : PC.FieldShortcuts) Keys+=Key!=0;
    if (Weapons==2 && PC.FieldOwnsDesign(4) && PC.FieldOwnsDesign(1) && Count.FindRef(PryorsTrade::Plate)==Plates && Keys==4 && PC.FieldShortcuts.Num()==6 &&
        Count.FindRef(PryorsTrade::MedicKit)==PryorsAlpha::Kits &&
        Count.FindRef(PryorsTrade::Syringe)==PryorsAlpha::Syringes && Count.FindRef(PryorsTrade::Cocaine)==PryorsAlpha::Cocaines &&
        Count.FindRef(PryorsTrade::RepairKit)==PryorsAlpha::RepairKits && Count.FindRef(PryorsTrade::Lookout)==1 && Runner.PlateVest==PryorsTrade::Lookout && PC.FieldOwnsDesign(Runner.DesignIndex())) return {};
    return FString::Printf(TEXT("kit weapons=%d plates=%d kits=%d syringes=%d cocaine=%d repair=%d vest=%d keys=%d"),Weapons,
        Count.FindRef(PryorsTrade::Plate),Count.FindRef(PryorsTrade::MedicKit),Count.FindRef(PryorsTrade::Syringe),Count.FindRef(PryorsTrade::Cocaine),Count.FindRef(PryorsTrade::RepairKit),Runner.PlateVest,Keys);
}

void FPryorsAlphaNet::Host(UWorld& World)
{
    auto* PC=CastChecked<APryorsPlayerController>(World.GetFirstPlayerController());
    auto* Own=Cast<APryorsCharacter>(PC->GetPawn());
    APryorsPlayerController* Remote=nullptr;
    for (TActorIterator<APryorsPlayerController> It(&World);It;++It) if (*It!=PC) Remote=*It;
    auto* Rival=Remote ? Cast<APryorsCharacter>(Remote->GetPawn()) : nullptr;
    auto& TestZone=*World.GetGameState<APryorsGameState>()->Block;
    static FVector HostPracticeStart,GuestPracticeStart;
    static TWeakObjectPtr<APryorsCar> HostCar;
    if (!Own) return;
    if (Waited(100.)) { Finish(TEXT("timeout")); return; }
    const auto Duel=[&]()->FString
    {
        if (const FString Error=Fault(*PC,*Own,PryorsAlpha::Plates); !Error.IsEmpty()) return TEXT("host ")+Error;
        if (const FString Error=Fault(*Remote,*Rival,PryorsAlpha::Plates); !Error.IsEmpty()) return TEXT("guest ")+Error;
        if (Own->East()==Rival->East()) return TEXT("same side");
        if (Rival->HP!=100 || Rival->Armor!=100) return TEXT("guest protection");
        const double Gap=FVector::Dist2D(Own->GetActorLocation(),Rival->GetActorLocation());
        if (Gap<120) return FString::Printf(TEXT("entries overlap %.0f"),Gap);
        for (const auto* Runner : {Own,Rival})
            if (const double Away=FVector::Dist2D(Runner->GetActorLocation(),PryorsAlpha::EntryCentre(Runner->East())); Away>PryorsAlpha::EntryRadius)
                return FString::Printf(TEXT("entry outside the circle %.0f"),Away);
        UE_LOG(LogTemp,Display,TEXT("ALPHA_NET entries gap=%.0f"),Gap);
        return {};
    };
    const auto Hit=[](APryorsCharacter& From,APryorsCharacter& To)
    {
        const FVector Contact=To.GetActorLocation();
        From.HitRunner(&To,MakeArrayView(&Contact,1),0);
    };
    switch (Stage)
    {
    case 0:
        if (!Waited(5.)) return;
        if (!PC->FieldReady()) { Finish(TEXT("host without kit")); return; }
        if (Own->ShieldUntil<PryorsAlpha::EntryProtection) { Finish(FString::Printf(TEXT("host protection until %.1f"),Own->ShieldUntil)); return; }
        if (World.GetGameState<APryorsGameState>()->BotCount!=FPryorsBlock::LabLast-FPryorsBlock::LabFirst+1 ||
            !TestZone.RigBots[0].IsValid() || !TestZone.RigBots[1].IsValid())
        {
            if (Waited(30.)) Finish(TEXT("missing practice bots before guest entry"));
            return;
        }
        if (!PC->AdminMode()) { Finish(TEXT("host without admin")); return; }
        Shot(TEXT("room-waiting.png"));
        UE_LOG(LogTemp,Display,TEXT("ALPHA_NET room port=%d"),World.URL.Port);
        Advance(Stage,TEXT("waiting"));
        break;
    case 1:
    {
        if (!Rival || !Remote->FieldReady() || !Rival->OnFootNow()) return;
        // Every tester gets the admin inventory and flight, also on the server's copy of the guest.
        if (!Remote->AdminMode()) { Finish(TEXT("guest without admin")); return; }
        // Give the guest time to see its full kit before the first hit.
        static double Arrived=0,Controlled=0;
        if (!Arrived)
        {
            Arrived=Rival->Clock();
            if (Rival->ShieldUntil<=Arrived) { Finish(TEXT("arrival without protection")); return; }
            Hit(*Own,*Rival);
            if (Rival->Armor!=100 || Rival->HP!=100) { Finish(TEXT("protection let damage through")); return; }
        }
        // A guest can take longer to load than the protection lasts, so both count from the moment it takes control.
        if (!Controlled)
        {
            if (Remote->AcknowledgedPawn!=Rival) return;
            Controlled=Rival->Clock();
            if (const double Left=Rival->ShieldUntil-Controlled; Left<PryorsAlpha::EntryProtection-1.)
            { Finish(FString::Printf(TEXT("arrival protection %.1f"),Left)); return; }
            UE_LOG(LogTemp,Display,TEXT("ALPHA_NET entries loading=%.1f"),Controlled-Arrived);
        }
        if (Rival->Clock()<Controlled+PryorsAlpha::EntryProtection+1.) return;
        if (FParse::Param(FCommandLine::Get(),TEXT("AdminMoneyRoom")))
        {
            if (Remote->PocketCash()!=25000 || PC->PocketCash()!=0) { Finish(TEXT("room cash isolation")); return; }
            UE_LOG(LogTemp,Display,TEXT("ALPHA_NET cash guest=25000 host=0"));
        }
        if (const FString Error=Duel(); !Error.IsEmpty()) { Finish(Error); return; }
        Hit(*Rival,*Own);
        if (Own->Armor>=100) { Finish(TEXT("guest cannot hurt the host")); return; }
        for (int32 I=0;I<30 && Rival->Armor>50;++I) Hit(*Own,*Rival);
        if (Rival->Armor>=100 || Rival->Out()) { Finish(TEXT("host cannot hurt the guest")); return; }
        Advance(Stage,TEXT("damage-both-ways"));
        break;
    }
    case 2:
    {
        // The guest needs a moment to see the spent plate before the knockout.
        static double Spent=0;
        if (!Rival || PryorsTrade::Amount(Remote->Wallet.Carry,PryorsTrade::Plate)==PryorsAlpha::Plates) return;
        if (!Spent) Spent=Rival->Clock();
        if (Rival->Clock()<Spent+2.) return;
        if (const FString Error=Fault(*Remote,*Rival,PryorsAlpha::Plates-1); !Error.IsEmpty()) { Finish(Error); return; }
        for (int32 I=0;I<60 && !Rival->Out();++I) Hit(*Own,*Rival);
        if (!Rival->Out() || Own->KOs!=1) { Finish(TEXT("no knockout")); return; }
        Advance(Stage,TEXT("plate-and-knockout"));
        break;
    }
    case 3:
        if (!Rival || Rival->Out()) return;
        if (const double Left=Rival->ShieldUntil-Rival->Clock(); Left<PryorsAlpha::EntryProtection-2.)
        { Finish(FString::Printf(TEXT("return protection %.1f"),Left)); return; }
        Own->Armor=100;
        if (const FString Error=Duel(); !Error.IsEmpty()) { Finish(Error); return; }
        Remote->ClientStatement(Remote->Wallet.Encode(),-2,0);
        Advance(Stage,TEXT("return-with-kit"));
        break;
    case 4:
    {
        // The guest fires before leaving: the host must see its empty case.
        static bool bCase=false;
        if (Rival) bCase|=PryorsCasings::Count(*Rival)>0;
        if (Remote) break;
        if (!bCase) { Finish(TEXT("guest case not seen")); return; }
        Advance(Stage,TEXT("guest-left"));
        break;
    }
    case 5:
        if (!Rival || !Remote->FieldReady()) return;
        if (const FString Error=Duel(); !Error.IsEmpty()) { Finish(Error); return; }
        HostPracticeStart=Own->GetActorLocation();
        GuestPracticeStart=Rival->GetActorLocation();
        PC->ServerTestZoneCar(7);
        for (const auto& Entry:TestZone.Shop.Deliveries)
            if (Entry.Value.Get()==PC) HostCar=Entry.Key;
        if (!HostCar.IsValid()) { Finish(TEXT("missing host delivery")); return; }
        Advance(Stage,TEXT("guest-rejoined"));
        break;
    case 6:
    {
        if (!Rival || FVector::Dist2D(Rival->GetActorLocation(),FPryorsBlock::TargetAccess)>180) return;
        if (World.GetGameState<APryorsGameState>()->BotCount!=FPryorsBlock::LabLast-FPryorsBlock::LabFirst+1 ||
            !TestZone.RigBots[0].IsValid() || !TestZone.RigBots[1].IsValid() ||
            !TestZone.RigCars[0].IsValid() || !TestZone.RigCars[1].IsValid())
        { Finish(TEXT("incomplete practice targets or rig")); return; }
        if (FVector::Dist2D(Own->GetActorLocation(),HostPracticeStart)>20) { Finish(TEXT("guest shortcut moved the host")); return; }
        bool GuestCar=false;
        for (const auto& Entry:TestZone.Shop.Deliveries)
            GuestCar|=Entry.Key.IsValid() && Entry.Value.Get()==Remote;
        if (!GuestCar) { Finish(TEXT("missing guest delivery")); return; }
        Advance(Stage,TEXT("guest-at-targets"));
        break;
    }
    case 7:
        if (!Rival || FVector::Dist2D(Rival->GetActorLocation(),GuestPracticeStart)>1600) return;
        if (!HostCar.IsValid() || FVector::Dist2D(Own->GetActorLocation(),HostPracticeStart)>20)
        { Finish(TEXT("guest practice reset affected the host")); return; }
        for (const auto& Entry:TestZone.Shop.Deliveries)
            if (Entry.Value.Get()==Remote) { Finish(TEXT("guest car was not cleared")); return; }
        if (const FString Error=Fault(*Remote,*Rival,PryorsAlpha::Plates); !Error.IsEmpty()) { Finish(Error); return; }
        Advance(Stage,TEXT("practice-isolated"));
        break;
    default:
        if (!Waited(6.)) return;
        if (VaultTouched()) { Finish(TEXT("vault written")); return; }
        Finish();
        // The guest must return to the TestZone row when the host closes the game.
        FPlatformMisc::RequestExit(false);
    }
}

void FPryorsAlphaNet::Guest(APryorsPlayerController& PC,APryorsCharacter& Runner)
{
    if (Waited(100.)) { Finish(TEXT("timeout")); return; }
    if (Stage==0 || Stage==5)
    {
        // Travel can consume the whole proof window before this client owns its pawn.
        if (!PC.FieldReady() || PC.AcknowledgedPawn!=&Runner) return;
        static double ProofStarted=0;
        const auto* Identity=PC.GetPlayerState<APryorsPlayerState>();
        if (!Identity || Identity->SocialPlayerId.IsEmpty())
        {
            const double Now=FPlatformTime::Seconds();
            if (!ProofStarted) ProofStarted=Now;
            if (Now-ProofStarted>=15.) Finish(TEXT("guest account not verified before car request"));
            return;
        }
        ProofStarted=0;
    }
    if (!PC.FieldReady()) return;
    if (PC.bHasBase || !PC.LastSavedBase.IsEmpty()) { Finish(TEXT("vault opened")); return; }
    switch (Stage)
    {
    case 0:
        // The pawn replicates before the client takes possession, and possession puts it back to walking.
        if (!Waited(2.) || Runner.Armor!=100 || PC.AcknowledgedPawn!=&Runner) return;
        if (const FString Error=Fault(PC,Runner,PryorsAlpha::Plates); !Error.IsEmpty()) { Finish(Error); return; }
        if (!Visits)
        {
            // The admin of a tester: a car from the TestZone desk, an object from the inventory and flight, all through the server.
            // The first server time correction after travel can jump past the entire delivery window.
            static double Asked=0;
            constexpr int32 Model=7;
            if (!Asked)
            {
                if (!PC.AdminMode()) { Finish(TEXT("guest without admin")); return; }
                Asked=FPlatformTime::Seconds();
                if (FParse::Param(FCommandLine::Get(),TEXT("AdminMoneyRoom")) &&
                    FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                        FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output"))))
                {
                    auto& Menu=PC.AdminMenu();
                    Menu.SetOpen(PC,true);
                    if (!Menu.Find(FPryorsAdminMenu::CashStack,25000)) { Finish(TEXT("missing money")); return; }
                    Menu.Input(PC,EKeys::Enter,IE_Pressed);
                    Menu.SetOpen(PC,false);
                }
                PC.ServerTestZoneCar(Model);
                PC.ServerAdminItem(FPryorsAdminMenu::AssetMesh,0,TEXT("/Game/Pryors/Equipment/SM_Jack.SM_Jack"),TEXT("Repair kit"),false);
                if (!PC.ToggleAdminFlight(Runner)) { Finish(TEXT("flight did not start")); return; }
                return;
            }
            // The flight must hold from the first moment, not only when the car and the object arrive.
            if (!Runner.GetCharacterMovement()->IsFlying()) { Finish(TEXT("server corrected the flight")); return; }
            const double Elapsed=FPlatformTime::Seconds()-Asked;
            if (Elapsed<1.) return;
            UWorld* World=PC.GetWorld();
            const auto* State=World->GetGameState<APryorsGameState>();
            if (!State || !State->Block) { Finish(TEXT("missing guest TestZone")); return; }
            int32 Cars=0,Props=0,Spot=0;
            for (TActorIterator<APryorsCar> It(World);It;++It)
            {
                if (It->GetOwner()!=&PC || It->FleetIndex()!=Model) continue;
                ++Cars;
                for (int32 I=0;I<5;++I)
                    if (FVector::Dist2D(It->GetActorLocation(),State->Block->Bay(*World,I).GetLocation())<100)
                        Spot=I+1;
            }
            for (TActorIterator<APryorsAdminProp> It(World);It;++It) ++Props;
            if ((!Spot || !Props) && Elapsed<6.) return;
            if (Cars!=1 || !Spot || !Props)
            {
                Finish(FString::Printf(TEXT("admin requests cars=%d props=%d bay=%d elapsed=%.2f"),Cars,Props,Spot,Elapsed));
                return;
            }
            PC.ToggleAdminFlight(Runner);
            UE_LOG(LogTemp,Display,TEXT("ALPHA_NET admin cars=%d props=%d flight=1 bay=%d elapsed=%.2f"),Cars,Props,Spot,Elapsed);
        }
        ++Visits;
        Shot(TEXT("room-guest.png"));
        Advance(Stage,TEXT("kit"));
        break;
    case 1:
        {
            // The guest wears a pouch and puts the medkits of the kit inside, all through the server, before the knockout.
            using namespace PryorsFieldGrid;
            static int32 Packed=0;
            const auto IdOf=[&PC](uint8 Kind)
            {
                const auto* Item=PC.FieldPack.FindByPredicate([Kind](const FPryorsFieldItem& Entry){ return Entry.Kind==Kind; });
                return Item ? Item->Id : 0;
            };
            if (!Packed)
            {
                PC.ServerAdminItem(FPryorsAdminMenu::PouchItem,0,FString(),TEXT("Pouch"),false);
                ++Packed;
            }
            else if (Packed==1 && IdOf(PouchBase) && IdOf(PryorsTrade::MedicKit))
            {
                PC.ServerFieldAccess(0,uint8(PryorsFieldInventoryUI::EMode::Player),nullptr);
                PC.ServerFieldMove(0,IdOf(PouchBase),uint8(PryorsFieldInventoryUI::EZone::Equipment),INDEX_NONE);
                PC.ServerFieldMove(0,IdOf(PryorsTrade::MedicKit),uint8(PryorsFieldInventoryUI::EZone::Pouch),INDEX_NONE);
                PC.ServerFieldAccess(0,0,nullptr);
                ++Packed;
            }
            if (Packed==2 && PC.FieldPouch.Num()==1 && PC.FieldPouchSpaces()==2)
            {
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET pouch worn and filled"));
                ++Packed;
            }
            if (Packed<3)
            {
                if (Waited(12.)) Finish(FString::Printf(TEXT("pouch step=%d inside=%d"),Packed,PC.FieldPouch.Num()));
                return;
            }
        }
        if (Runner.Armor>=100 || Runner.Armor<=0 || !Waited(1.)) return;
        if (PC.FieldPack.ContainsByPredicate([](const FPryorsFieldItem& Item){ return Item.Kind==PryorsTrade::Plate && Item.Count<PryorsAlpha::Plates; }))
        { Advance(Stage,TEXT("plate-used")); return; }
        if (!PC.Applying)
            if (const auto* Plate=PC.FieldPack.FindByPredicate([](const FPryorsFieldItem& Item){ return Item.Kind==PryorsTrade::Plate; }))
                PC.ServerFieldUse(Plate->Id);
        break;
    case 2:
        if (Runner.Out()) Advance(Stage,TEXT("out"));
        break;
    case 3:
        if (Runner.Out() || Runner.Armor!=100 || !Waited(1.)) return;
        if (const FString Error=Fault(PC,Runner,PryorsAlpha::Plates); !Error.IsEmpty()) { if (Waited(8.)) Finish(Error); return; }
        if (PC.FieldPouchSpaces()!=2 || PC.FieldPouch.Num()!=1 || PC.FieldPouch[0].Kind!=PryorsTrade::MedicKit || PC.FieldPouch[0].Count!=PryorsAlpha::Kits)
        { Finish(FString::Printf(TEXT("pouch lost after the knockout: spaces=%d inside=%d"),PC.FieldPouchSpaces(),PC.FieldPouch.Num())); return; }
        Advance(Stage,TEXT("returned-with-pouch"));
        break;
    case 4:
        // By now the host has sent a statement with free equipment. The vault must stay closed.
        if (!Waited(2.)) return;
        {
            // A guest fires, reloads from the backpack and buys a stack. The server keeps the count of all three.
            using namespace PryorsFieldGrid;
            static int32 Step=0;
            static double StepAt=0;
            const uint8 Rounds=AmmoOf(4),Bought=uint8(AmmoBase+SMGAmmo);
            const int32 Spare=Units(PC.FieldPack,Rounds),Extra=Units(PC.FieldPack,Bought);
            if (!StepAt) StepAt=Runner.Clock();
            if (Step<3 && Runner.Clock()>StepAt+8.)
            {
                Finish(FString::Printf(TEXT("reload step=%d loaded=%d spare=%d bought=%d"),Step,Runner.Ammo(),Spare,Extra));
                return;
            }
            if (Step==0)
            {
                if (Runner.Ammo()==30) { if (Spare==120) Runner.ServerViewAttempt(Runner.GetBaseAimRotation(),0,127); return; }
                StepAt=Runner.Clock();
                ++Step;
                return;
            }
            if (Step==1)
            {
                if (Runner.Clock()<StepAt+.5) return;
                Runner.Reload();
                PC.BuyTestZoneAmmo(SMGAmmo);
                ++Step;
                return;
            }
            if (Step==2)
            {
                if (Runner.ReloadUntil>0 || Runner.Ammo()!=30 || Spare>=120 || Extra!=BoxUnits(Bought)) return;
                UE_LOG(LogTemp,Display,TEXT("ALPHA_NET reload loaded=%d spare=%d bought=%d"),Runner.Ammo(),Spare,Extra);
                ++Step;
            }
        }
        if (VaultTouched()) { Finish(TEXT("vault written")); return; }
        Advance(Stage,TEXT("vault-closed"));
        // The same path as the Leave key.
        PC.GetWorld()->GetGameState<APryorsGameState>()->Block->Input(PC,PryorsKeys::Get(EPryorsAction::Leave));
        break;
    case 5:
        if (!Waited(2.) || Runner.Armor!=100) return;
        if (const FString Error=Fault(PC,Runner,PryorsAlpha::Plates); !Error.IsEmpty()) { Finish(Error); return; }
        ++Visits;
        PC.ServerTestZoneCar(7);
        PC.ServerTestZonePractice(EPryorsTestZonePractice::Targets);
        Advance(Stage,TEXT("rejoined"));
        break;
    case 6:
        if (!Waited(1.5) || FVector::Dist2D(Runner.GetActorLocation(),FPryorsBlock::TargetAccess)>180) return;
        PC.ServerTestZonePractice(EPryorsTestZonePractice::ClearCars);
        PC.ServerTestZonePractice(EPryorsTestZonePractice::Restart);
        Advance(Stage,TEXT("practice-reset-requested"));
        break;
    default: break;
    }
}
#endif
