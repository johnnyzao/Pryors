#include "PryorsBlockShop.h"
#include "PryorsArena.h"
#include "PryorsCarWorkshop.h"
#include "PryorsCombatKits.h"
#include "PryorsInteraction.h"
#include "TimerManager.h"
#include "PryorsHomeMode.h"
#include "PryorsKeys.h"
#include "Engine/Texture2D.h"
#include "PryorsCar.h"
#include "PryorsFleetMeshes.h"
#include "PryorsBlock.h"
#include "PryorsAlpha.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "../../../Commerce/PryorsPryorsBundle.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsSfx.h"
#include "PryorsStore.h"
#include "PryorsShops.h"
#include "PryorsText.h"
#include "PryorsWeaponPrices.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsTurntable.h"
#include "Engine/World.h"

namespace PryorsDockStore
{
    constexpr int32 ShopItemCount=WeaponDesigns::StandardCount;
    constexpr int32 Prices[]={1400,450,1100,2200,1650,950,1900,1050,850};
    static_assert(ShopItemCount==9 && UE_ARRAY_COUNT(Prices)==ShopItemCount);
    // One full stack of each calibre, in the order of PryorsFieldGrid::EAmmo.
    constexpr int32 AmmoPrices[]={60,140,180,225,120};
    static_assert(UE_ARRAY_COUNT(AmmoPrices)==PryorsFieldGrid::AmmoCount);
    const TCHAR* const Sections[]={TEXT("Weapons"),TEXT("Ammo"),TEXT("Grenades")};
    static_assert(UE_ARRAY_COUNT(Sections)==FPryorsBlockShop::SectionCount);
    const TCHAR* const Rarities[]={TEXT(""),TEXT("Uncommon"),TEXT(""),TEXT("Epic"),TEXT("Legendary"),TEXT("Mythic")};
    static_assert(UE_ARRAY_COUNT(Rarities)==PryorsFieldGrid::RarityCount);
    const TCHAR* const SampleNames[]={TEXT("Standard"),TEXT("Enhanced"),TEXT("Masterwork")};
    // The loot card, whose background is the colour of the rarity.
    PryorsStudio::FSubject WeaponPhoto(int32 Design,uint8 Rarity)
    {
        const FString Asset=FString::Printf(TEXT("T_Weapon_%s_%d"),WeaponDesigns::Designs[Design].Id,int32(Rarity));
        return PryorsStudio::Card(FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/Weapons/V3Adaptive/%s.%s"),*Asset,*Asset));
    }
    bool Has(const TArray<FPryorsFieldItem>& Items,int32 Design,uint8 Rarity,uint8 Tier)
    {
        return Items.ContainsByPredicate([&](const FPryorsFieldItem& Item)
            { return Item.Kind==PryorsFieldGrid::WeaponBase+Design && Item.Rarity==Rarity && Item.Level==Tier; });
    }
    // Equipped or in the backpack at this rarity, so there is nothing to buy.
    bool Owns(const APryorsPlayerController& PC,int32 Design,uint8 Rarity,uint8 Tier)
    {
        return Has(PC.EquippedKit(),Design,Rarity,Tier) || Has(PC.SeizablePack(),Design,Rarity,Tier);
    }
    // The weapons that fire a calibre, for the panel of its card.
    FString Users(int32 Ammo)
    {
        FString Text;
        for (int32 I=0;I<WeaponDesigns::Count;++I)
            if (PryorsFieldGrid::AmmoOf(I)==PryorsFieldGrid::AmmoBase+Ammo) Text+=(Text.IsEmpty() ? TEXT("") : TEXT("   ·   "))+FString(WeaponDesigns::Designs[I].Name);
        return Text;
    }
    FString Digit(int32 I) { return PryorsKeys::Name(PryorsKeys::Slot(I)); }
    int32 Shortcut(const FKey& Key)
    {
        const int32 Slot=PryorsKeys::SlotOf(Key);
        return Slot<ShopItemCount ? Slot : INDEX_NONE;
    }
    const TCHAR* ItemName(int32 Id)
    {
        return WeaponDesigns::Designs[Id].Name;
    }
    PryorsStore::FHit Press(const APryorsPlayerController& PC,const FPryorsBlockShop& Shop)
    {
        PryorsStore::FPage Page;
        Shop.Page(PC,Page);
        return PryorsStore::Under(Page,PryorsStore::Pointer(PC));
    }
    bool Browse(const APryorsPlayerController& PC,const FKey& Key,int32& Row,int32 Count)
    {
        const int32 Before=Row;
        if (!PryorsStore::Move(Key,Row,Count)) return false;
        if (Row!=Before) PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Move);
        return true;
    }
}

FPryorsBlockShop* FPryorsBlockShop::For(const APryorsCharacter& P)
{
    if (P.IsBot() || P.GetNetMode()!=NM_Standalone) return nullptr;
    const auto* GS=P.GetWorld()->GetGameState<APryorsGameState>();
    return GS && GS->Block ? &GS->Block->Shop : nullptr;
}

bool FPryorsBlockShop::Near(const APryorsCharacter& P)
{
    // The TestZone desks also serve the players of an Alpha-Tester room, which For leaves out.
    const auto* GS=P.GetWorld() ? P.GetWorld()->GetGameState<APryorsGameState>() : nullptr;
    const auto* Shop=GS && GS->Block && !P.IsBot() ? &GS->Block->Shop : nullptr;
    if (GS && GS->Block && GS->Block->bHome) return false;
    if (Shop && Shop->bLab)
        return FVector::Dist(P.GetActorLocation(),FPryorsBlock::Origin+EquipmentDesk+FVector(0,0,95))<340 &&
        FPryorsInteractionRay(P).Score(FPryorsBlock::Origin+EquipmentDesk+FVector(0,0,80),FVector(125,52,80))<DBL_MAX;
    const FVector Local=P.GetActorLocation()-FPryorsBlock::Origin-Counter;
    return Local.X<=0 && Local.X>=-288 && FMath::Abs(Local.Y)<164 && FMath::Abs(Local.Z-95)<105 &&
        FPryorsInteractionRay(P).Score(FPryorsBlock::Origin+Counter+FVector(0,0,80),FVector(48,155,80))<DBL_MAX;
}

bool FPryorsBlockShop::AtCars(const APryorsCharacter& P) const
{
    const auto* GS=P.GetWorld() ? P.GetWorld()->GetGameState<APryorsGameState>() : nullptr;
    if (GS && GS->Block && GS->Block->bHome) return false;
    return bLab && FVector::Dist(P.GetActorLocation(),FPryorsBlock::Origin+CarDesk+FVector(0,0,95))<340 &&
        // The showroom camera faces the car, so only require a sightline to enter.
        (View==EView::Showroom ||
            FPryorsInteractionRay(P).Score(FPryorsBlock::Origin+CarDesk+FVector(0,0,80),FVector(125,52,80))<DBL_MAX);
}

void FPryorsBlockShop::ClearFleet()
{
    for (auto& Car:Fleet) if (Car.IsValid()) Car->Destroy();
    PendingCars.Reset();
    Fleet.Reset();
    Deliveries.Reset();
}

int32 FPryorsBlockShop::ClearDeliveredCars(APryorsPlayerController& PC)
{
    if (!PC.HasAuthority()) return 0;
    PendingCars.Remove(&PC);
    int32 Cleared=0;
    for (auto It=Deliveries.CreateIterator();It;++It)
    {
        const auto Ref=It.Key();
        auto* Car=Ref.Get();
        if (Car && (It.Value().Get()!=&PC || Car->Driver || Car->Seats()!=0)) continue;
        if (Car && !Car->RetireDelivery()) continue;
        Fleet.Remove(Ref);
        It.RemoveCurrent();
        if (Car) ++Cleared;
    }
    return Cleared;
}

void FPryorsBlockShop::BeginCarDraw(APryorsPlayerController& PC)
{
    namespace Kits=PryorsCombatKits;
    DrawPrimaries.Reset();
    for (const int32 Design : Kits::Primaries)
        for (uint8 Level=0;Level<Kits::LevelCount;++Level)
            DrawPrimaries.Add({Design,Level});
    DrawSidearms.Reset();
    for (const int32 Design : Kits::Sidearms)
        for (uint8 Level=0;Level<Kits::LevelCount;++Level)
            DrawSidearms.Add({Design,Level});
    DrawCars.Reset();
    for (int32 Id:APryorsCar::GarageCars)
        if (APryorsCar::IsCivilianCar(Id) && APryorsCar::IsFourWheeled(Id)) DrawCars.Add(Id);
    if (DrawPrimaries.IsEmpty() || DrawSidearms.IsEmpty() || DrawCars.IsEmpty())
    {
        SetView(PC,EView::Closed);
        PC.CityNotice(TEXT("Model unavailable"),true);
        return;
    }
    // Each shuffled ring ends at index zero. The same IDs drive the HUD and delivery.
    for (int32 I=DrawPrimaries.Num()-1;I>0;--I) DrawPrimaries.Swap(I,FMath::RandRange(0,I));
    for (int32 I=DrawSidearms.Num()-1;I>0;--I) DrawSidearms.Swap(I,FMath::RandRange(0,I));
    for (int32 I=DrawCars.Num()-1;I>0;--I) DrawCars.Swap(I,FMath::RandRange(0,I));
    PryorsFleetMeshes::PrepareGarageCar(DrawCars[0]);
    DrawTime=0;
    bDrawSubmitted=false;
    LastTickSoundAt=-1.f;
    TickSoundIndex=0;
    for (int32 R=0;R<3;++R) { LastReelStep[R]=INDEX_NONE; bReelLocked[R]=false; }
    SetView(PC,EView::CarDraw);
    PC.bShowMouseCursor=false;
    PC.SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    UE_LOG(LogTemp,Display,TEXT("TESTZONE_DRAW primary=%d:%d sidearm=%d:%d model=%d pool=%d"),
        DrawPrimaries[0].Design,int32(DrawPrimaries[0].Level),
        DrawSidearms[0].Design,int32(DrawSidearms[0].Level),DrawCars[0],DrawCars.Num());
}

float FPryorsBlockShop::ReelPosition(int32 Reel) const
{
    const int32 Count=Reel==0 ? DrawPrimaries.Num() : Reel==1 ? DrawSidearms.Num() : DrawCars.Num();
    if (Count<=0) return 0.f;
    const float Stop=ReelStopTime(Reel);
    const float Left=1.f-FMath::Clamp(DrawTime/Stop,0.f,1.f);
    const float Span=Reel==0 ? 1.15f : Reel==1 ? 1.45f : 1.75f;
    return float(Count)*2.f-Span*float(Count)*Left*Left*Left;
}

int32 FPryorsBlockShop::RolledKit() const
{
    if (DrawPrimaries.IsEmpty() || DrawSidearms.IsEmpty()) return 0;
    return PryorsCombatKits::Pack({DrawPrimaries[0].Design,DrawSidearms[0].Design,
        DrawPrimaries[0].Level,DrawSidearms[0].Level});
}

void FPryorsBlockShop::TickCarDraw(APryorsPlayerController& PC,float Delta)
{
    if (View!=EView::CarDraw) return;
    if (DrawPrimaries.IsEmpty() || DrawSidearms.IsEmpty() || DrawCars.IsEmpty())
    {
        SetView(PC,EView::Closed);
        return;
    }
    DrawTime+=FMath::Min(Delta,.1f);
    if (PryorsSfx::CanPlay(PC.GetWorld()))
    {
        static const TCHAR* const Ticks[]={TEXT("Menu_Move1"),TEXT("Menu_Move2"),TEXT("Menu_Move3"),TEXT("Menu_Move4")};
        for (int32 R=0;R<3;++R)
        {
            const float Stop=ReelStopTime(R);
            const bool Locked=DrawTime>=Stop;
            const int32 Step=FMath::FloorToInt(ReelPosition(R));
            if (!Locked && LastReelStep[R]!=INDEX_NONE && Step!=LastReelStep[R] && DrawTime-LastTickSoundAt>=.045f)
            {
                if (auto* Wave=PryorsSfx::Load(Ticks[TickSoundIndex%UE_ARRAY_COUNT(Ticks)]))
                {
                    const float Pitch=.95f+.05f*R+.02f*(TickSoundIndex%3);
                    UGameplayStatics::PlaySound2D(&PC,Wave,.20f,Pitch);
                }
                LastTickSoundAt=DrawTime;
                ++TickSoundIndex;
            }
            if (Locked && !bReelLocked[R])
            {
                bReelLocked[R]=true;
                if (R<2)
                {
                    if (auto* Wave=PryorsSfx::Load(TEXT("SFX_MenuConfirm")))
                        UGameplayStatics::PlaySound2D(&PC,Wave,.24f,1.f+.10f*R);
                    else PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Latch);
                }
                else PryorsSfx::PurchaseCue(&PC);
            }
            LastReelStep[R]=Step;
        }
    }
    const int32 Model=DrawCars[0];
    const bool Ready=PryorsFleetMeshes::PrepareGarageCar(Model);
    if (bDrawSubmitted || DrawTime<SpinSeconds+RevealSeconds || (!Ready && DrawTime<15.f)) return;
    bDrawSubmitted=true;
    const int32 Kit=RolledKit();
    if (PryorsArena::Active(PC.GetWorld()))
    {
        SetView(PC,EView::Closed);
        PC.ServerArenaDraw(Kit,Model);
        return;
    }
    if (PC.bChoosingReturn)
    {
        PendingDrawCar=Model;
        PC.RoomKit=Kit;
        SetView(PC,EView::Closed);
        PC.ServerChooseReturn(Kit);
        return;
    }
    auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    if (Runner && !PC.ChooseCombatKit(*Runner,Kit))
    {
        SetView(PC,EView::Closed);
        PC.CityNotice(TEXT("Backpack full"),true);
        return;
    }
    SetView(PC,EView::Closed);
    if (!Ready || !Runner || !Available(*Runner))
    {
        PC.CityNotice(TEXT("Car delivery unavailable"),true);
        return;
    }
    const int32 Skin=UPryorsConnection::CarSkin(Model);
    if (PC.HasAuthority()) DeliverCar(PC,Model,INDEX_NONE,true,Skin);
    else PC.ServerTestZoneCar(Model,INDEX_NONE,true,Skin);
}

int32 FPryorsBlockShop::SkinOn(int32 CarRow) const
{
    if (CarRow<0 || CarRow>=APryorsCar::CivilianCount) return 0;
    const int32 Model=APryorsCar::GarageCars[CarRow];
    return CarRow==Shown && ShownSkin>=0 ? PryorsSC::WearableSkin(ShownSkin,Model) : UPryorsConnection::CarSkin(Model);
}

void FPryorsBlockShop::BuyCar(APryorsPlayerController& PC)
{
    if (PryorsArena::Active(PC.GetWorld()))
    {
        if (Row>=0 && Row<APryorsCar::CivilianCount)
        {
            SetView(PC,EView::Closed);
            PC.ServerArena(PryorsArena::Drive,APryorsCar::GarageCars[Row]);
        }
        return;
    }
    if (!PC.AdminMode() || !bLab || Row<0 || Row>=APryorsCar::CivilianCount) return;
    const int32 Model=APryorsCar::GarageCars[Row];
    const bool bShowroom=View==EView::Showroom;
    SetView(PC,EView::Closed);
    // From the catalogue the next colour is up to the shop.
    const int32 Coat=bShowroom ? ShownCoat : INDEX_NONE;
    const int32 Skin=bShowroom ? SkinOn(Row) : UPryorsConnection::CarSkin(Model);
    if (PC.HasAuthority()) DeliverCar(PC,Model,Coat,false,Skin);
    else PC.ServerTestZoneCar(Model,Coat,false,Skin);
}

void FPryorsBlockShop::DeliverCar(APryorsPlayerController& PC,int32 Model,int32 Coat,bool bStartDriving,int32 Skin,bool bAdminCatalogue)
{
    auto* World=PC.GetWorld();
    // Cars of a shared TestZone last one session, so they never wait for a verified account.
    if (!PC.HasAuthority() || (!bAdminCatalogue && APryorsHomeMode::Raiding(World)) || (PC.bAwaitingGarage && !PryorsAlpha::Active(World)) || !PC.AdminMode() || !bLab || !APryorsCar::IsGarageCar(Model) || (!APryorsCar::IsCivilianCar(Model) && !bAdminCatalogue) ||
        (bStartDriving && !APryorsCar::IsFourWheeled(Model))) return;
    // In Pipas a car only comes from the machine by the snack bar.
    if (const auto* State=World->GetGameState<APryorsGameState>(); State && State->bLobby && !bAdminCatalogue) return;
    // A cold order waits for render buffers without blocking play. Revalidate
    // the controller, world and request on every retry, including after restart or car cleanup.
    PendingCars.Remove(&PC);
    auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    if (!Runner || (bAdminCatalogue ? (!Runner->OnFootNow() || Runner->HasCase()) : !Available(*Runner))) return;
    if (!PryorsFleetMeshes::PrepareGarageCar(Model))
    {
        const auto Token=++NextOrder;
        PendingCars.Add(&PC,Token);
        World->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(&PC,[World,&PC,Token,Model,Coat,bStartDriving,Skin,bAdminCatalogue]
        {
            if (PC.GetWorld()!=World) return;
            auto* State=World->GetGameState<APryorsGameState>();
            if (!State || !State->Block) return;
            auto& Shop=State->Block->Shop;
            if (Shop.PendingCars.FindRef(&PC)==Token) Shop.DeliverCar(PC,Model,Coat,bStartDriving,Skin,bAdminCatalogue);
        }));
        return;
    }
    auto& Lab=*World->GetGameState<APryorsGameState>()->Block;
    // The host reads the TestZone banner. A guest receives the same line in their own HUD.
    const auto Say=[&](const FString& Text)
    {
        if (PC.IsLocalController()) Lab.Announce(World,Text);
        else PC.CityNotice(Text);
    };
    const bool bShared=PryorsAlpha::Active(World);
    Fleet.RemoveAll([](const TWeakObjectPtr<APryorsCar>& Car){ return !Car.IsValid(); });
    for (auto It=Deliveries.CreateIterator();It;++It) if (!It.Key().IsValid()) It.RemoveCurrent();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(TestZoneDelivery),false);
    TWeakObjectPtr<APryorsCar> PreviousCar;
    for (const auto& Entry:Deliveries)
        if (Entry.Value.Get()==&PC) { PreviousCar=Entry.Key; break; }
    if (PreviousCar.IsValid())
    {
        if (PreviousCar->Driver || PreviousCar->Seats() || PreviousCar->HasRemainingRiders()) { Say(TEXT("Car delivery unavailable")); return; }
        if (PreviousCar->FieldStock.IsEmpty()) Query.AddIgnoredActor(PreviousCar.Get());
    }
    // Only reclaim abandoned deliveries when all bays are blocked.
    const int32 RetryBay=PreviousCar.IsValid() && !PreviousCar->FieldStock.IsEmpty() ? 1 : 0;
    for (int32 Attempt=0;Attempt<=RetryBay+int32(bShared);++Attempt)
    {
        for (int32 I : {2,1,3,0,4})
        {
            const FTransform Bay=Lab.Bay(*World,I);
            const FVector Spot=Bay.GetLocation();
            const FRotator Facing=Bay.Rotator();
            if (APryorsCar::IsParkingBlocked(*World,Model,Spot,Query,Bay.GetRotation())) continue;
            FActorSpawnParameters Spawn;
            Spawn.Owner=&PC;
            Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            auto* Car=World->SpawnActor<APryorsCar>(Spot,Facing,Spawn);
            if (!Car) continue;
            if (!Car->SelectFleetCar(Model))
            {
                Car->Destroy();
                Say(TEXT("Model unavailable"));
                return;
            }
            Car->SetCoat(APryorsCar::Coats().IsValidIndex(Coat) ? Coat : NextCoat++%APryorsCar::Coats().Num()); // each order comes in the next colour
            Car->SetSkin(PryorsSC::WearableSkin(Skin,Model,PC.IsLocalController()));
            Car->SetGarageHome(Spot);
            Car->SetActorLocationAndRotation(Spot,Facing);
            Car->ResetMotion();
            PryorsCarWorkshop::LoadLocal(PC,*Car);
            const FVector Before=Runner->GetActorLocation();
            if (bStartDriving)
            {
                Car->bEast=Runner->East();
                Runner->SetActorLocation(Spot+Facing.RotateVector(FVector(0,-Car->CollisionExtent().Y-80,25)),false,nullptr,ETeleportType::TeleportPhysics);
                Runner->ServerUseVehicle(Car,Facing);
                if (Runner->Ride!=Car || Car->Driver!=Runner)
                {
                    Runner->SetActorLocation(Before,false,nullptr,ETeleportType::TeleportPhysics);
                    Car->Destroy();
                    continue;
                }
                PC.SetControlRotation(Car->GetActorRotation());
                PC.ClientSetRotation(Car->GetActorRotation(),true);
            }
            if (PreviousCar.IsValid())
            {
                if (!PreviousCar->RetireDelivery(Car))
                {
                    if (bStartDriving)
                    {
                        Runner->Dismount(true);
                        Runner->SetActorLocation(Before,false,nullptr,ETeleportType::TeleportPhysics);
                    }
                    Car->Destroy();
                    Say(TEXT("Car delivery unavailable"));
                    return;
                }
                Deliveries.Remove(PreviousCar);
                Fleet.Remove(PreviousCar);
            }
            Fleet.Add(Car);
            Deliveries.Add(TWeakObjectPtr<APryorsCar>(Car),TWeakObjectPtr<APryorsPlayerController>(&PC));
            if (!bStartDriving && PC.IsLocalController()) PryorsSfx::PurchaseCue(&PC);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE car=%d bay=%d"),Model,I+1);
            if (!bStartDriving) Say(FString::Printf(TEXT("%s   /   Spot 0%d"),Car->FleetName(),I+1));
            return;
        }
        if (Attempt<RetryBay)
        {
            Query.AddIgnoredActor(PreviousCar.Get());
            continue;
        }
        if (!bShared || Attempt!=RetryBay) break;
        const int32 Oldest=Fleet.IndexOfByPredicate([this](const TWeakObjectPtr<APryorsCar>& Car)
        {
            const auto* Buyer=Deliveries.Find(Car);
            return Buyer && !Buyer->IsValid() && !Car->HasRemainingRiders() && !Car->Driver && Car->Seats()==0;
        });
        if (Oldest==INDEX_NONE) break;
        if (!Fleet[Oldest]->RetireDelivery()) break;
        Deliveries.Remove(Fleet[Oldest]);
        Fleet.RemoveAt(Oldest);
    }
    Say(TEXT("Spots occupied"));
}

bool FPryorsBlockShop::Available(const APryorsCharacter& P)
{
    const auto* PS=P.GetPlayerState<APryorsPlayerState>();
    return P.OnFootNow() && !P.HasCase() && PS && PS->Profile!=PryorsCity::Civil;
}

bool FPryorsBlockShop::EmptyHands(const APryorsCharacter& P)
{
    if (P.bHolstered && !P.Utility) return true;
    const auto* S=For(P);
    if (!S || P.Utility) return false;
    const int32 Current=P.DesignIndex();
    if (S->bLab)
    {
        const auto* PC=Cast<APryorsPlayerController>(P.GetController());
        return !PC || !PC->FieldOwnsDesign(Current);
    }
    return S->Selected!=Current;
}

void FPryorsBlockShop::SetView(APryorsPlayerController& PC,EView Next)
{
    if (Next==View) return;
    View=Next;
    if (Open())
    {
        if (auto* P=Cast<APryorsCharacter>(PC.GetPawn())) P->SuspendMatchInput();
        Tab=WeaponSection;
        bTurning=false;
        Row=View==EView::Showroom ? Shown : View==EView::Cars ? 0 : FMath::Max(0,View==EView::Shop ? Selected : Slots.IndexOfByKey(Selected));
    }
    PC.FlushPressedKeys();
    PC.bShowMouseCursor=Open();
    if (Open()) PC.SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)
        .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    else PC.SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
}


void FPryorsBlockShop::Reset(APryorsPlayerController& PC,APryorsCharacter& P)
{
    SetView(PC,EView::Closed);
    Slots.Reset();
    Selected=Previous=INDEX_NONE;
    P.bCompact=false;
    P.bHolstered=false;
    P.PrimaryDesign=0;
    P.SidearmDesign=1;
}

void FPryorsBlockShop::Select(int32 Id,APryorsCharacter& P)
{
    if (!Slots.Contains(Id) || !Available(P)) return;
    if (P.Utility) P.ServerUtility(0);
    if (Selected==Id) return;
    Previous=Selected;
    Selected=Id;
    P.ReloadUntil=0;
    P.EquipUntil=0;
}

void FPryorsBlockShop::OpenTeams(APryorsPlayerController& PC)
{
    SetView(PC,EView::Teams);
    // Continue keeps the current team, so a second press is enough to go back in.
    Row=PryorsCombatKits::ContinueRow;
    LastKitHover=HoverKit(PC);
}

void FPryorsBlockShop::OpenKits(APryorsPlayerController& PC)
{
    BeginCarDraw(PC);
}

int32 FPryorsBlockShop::HoverKit(const APryorsPlayerController& PC) const
{
    int32 W=0,H=0;
    float X=0,Y=0;
    PC.GetViewportSize(W,H);
    const float Scale=View==EView::CombatKits ? PryorsCombatKits::ViewScale(W,H) : FMath::Min(W/1152.f,H/684.f);
    if (Scale<=0 || !PC.GetMousePosition(X,Y)) return INDEX_NONE;
    return PryorsCombatKits::Hit(FVector2D(X-W*.5f,Y-H*.5f)/Scale,View==EView::Teams);
}

bool FPryorsBlockShop::Input(APryorsPlayerController& PC,const FKey& Key)
{
    using namespace PryorsDockStore;
    auto* P=Cast<APryorsCharacter>(PC.GetPawn());
    if (View==EView::CarDraw) return true;
    if (View==EView::Teams || View==EView::CombatKits)
    {
        const bool Teams=View==EView::Teams;
        const int32 Count=Teams ? PryorsCombatKits::TeamRows : PryorsCombatKits::Count;
        if (!P) return true;
        if (Key==EKeys::Escape)
        {
            if (PryorsArena::Active(PC.GetWorld())) SetView(PC,EView::Closed);
            else if (!Teams && PryorsAlpha::Active(PC.GetWorld())) OpenTeams(PC);
        }
        else if (Key==EKeys::Down || Key==EKeys::MouseScrollDown || Key==EKeys::Right)
            Row=(Row+1)%Count;
        else if (Key==EKeys::Up || Key==EKeys::MouseScrollUp || Key==EKeys::Left)
            Row=(Row+Count-1)%Count;
        else if (Key==EKeys::Enter || Key==EKeys::LeftMouseButton)
        {
            if (Key==EKeys::LeftMouseButton)
            {
                const int32 Hit=HoverKit(PC);
                if (Hit==INDEX_NONE) return true;
                Row=Hit;
            }
            if (Teams)
            {
                if (Row<PryorsCombatKits::ContinueRow)
                {
                    PC.ServerJoinTeam(Row);
                    PryorsSfx::MenuCue(&PC,true);
                    Row=PryorsCombatKits::ContinueRow;
                }
                else OpenKits(PC);
            }
            else if (PryorsArena::Active(PC.GetWorld())) PC.ServerArena(PryorsArena::Kit,Row);
            else if (PC.bChoosingReturn)
            {
                PC.RoomKit=Row;
                PC.ServerChooseReturn(Row);
            }
            else if (PC.ChooseCombatKit(*P,Row)) BeginCarDraw(PC);
            else PC.CityNotice(TEXT("Backpack full"),true);
        }
        return true;
    }
    if (!P || !Available(*P))
    {
        if (Open()) { SetView(PC,EView::Closed); return true; }
        return false;
    }
    if (bLab && (PC.AdminMode() || (PryorsArena::Active(PC.GetWorld()) && View==EView::Cars)))
    {
        if (!Open() && AtCars(*P) && PryorsKeys::Is(EPryorsAction::Use,Key))
        {
            SetView(PC,EView::Showroom);
            return true;
        }
        if (View==EView::Showroom)
        {
            const auto Pick=[&](int32& Value,int32 Next)
            {
                if (Value==Next) return;
                Value=Next;
                PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Move);
            };
            constexpr int32 Cars=APryorsCar::CivilianCount;
            const int32 Coats=APryorsCar::Coats().Num();
            const auto Step=[&](int32 By) { Pick(Row,(Row+Cars+By)%Cars); };
            // The colours first, then the drawings made for this car. A picked colour takes the drawing off.
            const auto Drawn=PryorsTurntable::Skins(Row);
            const auto Wear=[&](int32 Coat,int32 Skin)
            {
                if (Coat==ShownCoat && Skin==SkinOn(Row)) return;
                Shown=Row;
                ShownCoat=Coat;
                ShownSkin=Skin;
                PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Move);
            };
            const auto Cycle=[&](int32 By)
            {
                const int32 Skin=Drawn.IndexOfByKey(SkinOn(Row)),Looks=Coats+Drawn.Num();
                const int32 Next=((Skin>=0 ? Coats+Skin : ShownCoat)+Looks+By)%Looks;
                Wear(Next<Coats ? Next : ShownCoat,Next<Coats ? 0 : Drawn[Next-Coats]);
            };
            if (Key==EKeys::Escape || PryorsKeys::Is(EPryorsAction::Use,Key)) SetView(PC,EView::Closed);
            else if (Key==EKeys::Left || Key==EKeys::MouseScrollUp) Step(-1);
            else if (Key==EKeys::Right || Key==EKeys::MouseScrollDown) Step(1);
            else if (Key==EKeys::Up || Key==EKeys::Down) Cycle(Key==EKeys::Down ? 1 : -1);
            else if (Key==EKeys::Enter) BuyCar(PC);
            else if (Key==EKeys::LeftMouseButton)
            {
                const auto Hit=PryorsTurntable::Under(PryorsStore::Pointer(PC),Row);
                switch (Hit.Zone)
                {
                case PryorsTurntable::EZone::Previous: Step(-1); break;
                case PryorsTurntable::EZone::Next: Step(1); break;
                case PryorsTurntable::EZone::Coat: Wear(Hit.Coat,0); break;
                case PryorsTurntable::EZone::Skin: Wear(ShownCoat,SkinOn(Row)==Hit.Skin ? 0 : Hit.Skin); break;
                case PryorsTurntable::EZone::Buy: BuyCar(PC); break;
                case PryorsTurntable::EZone::Bar: break;
                default: bTurning=true; break;
                }
            }
            return true;
        }
        if (View==EView::Cars)
        {
            constexpr int32 Count=APryorsCar::CivilianCount;
            if (Key==EKeys::Escape || PryorsKeys::Is(EPryorsAction::Use,Key)) SetView(PC,EView::Closed);
            else if (Browse(PC,Key,Row,Count)) return true;
            else if (Key==EKeys::Enter) BuyCar(PC);
            else if (Key==EKeys::LeftMouseButton)
            {
                const auto Hit=Press(PC,*this);
                if (Hit.Is(PryorsStore::EZone::Back)) SetView(PC,EView::Closed);
                if (Hit.Is(PryorsStore::EZone::Card)) Row=Hit.Index;
                if (Hit.Is(PryorsStore::EZone::Card) || Hit.Is(PryorsStore::EZone::Action)) BuyCar(PC);
            }
            return true;
        }
    }
    const int32 Slot=Shortcut(Key);
    // The wheel always scrolls an open panel. Outside, the chosen keys cycle the gear.
    const bool Next=!Open() && PryorsKeys::Is(EPryorsAction::NextItem,Key);
    const bool Back=!Open() && PryorsKeys::Is(EPryorsAction::PreviousItem,Key);
    if (!Open())
    {
        if (PryorsKeys::Is(EPryorsAction::Use,Key) && Near(*P)) SetView(PC,EView::Shop);
        else if (bLab) return false;
        else if (PryorsKeys::Is(EPryorsAction::Inventory,Key)) SetView(PC,EView::Inventory);
        else if (P->Utility) return false; // Caldera handles its own selection.
        else if (Slot!=INDEX_NONE)
        {
            if (Slots.IsValidIndex(Slot))
            {
                const int32 Id=Slots[Slot];
                const bool bSame=Selected==Id;
                Select(Id,*P);
                if (Id<WeaponDesigns::Count && Id==P->DesignIndex())
                    P->SelectDesign(uint8(Id),bSame);
            }
        }
        else if (PryorsKeys::Is(EPryorsAction::Swap,Key)) Select(Previous,*P);
        else if (Next || Back)
        {
            const int32 I=Slots.IndexOfByKey(Selected);
            if (I!=INDEX_NONE) Select(Slots[(I+Slots.Num()+(Next?1:-1))%Slots.Num()],*P);
        }
        else return false;
        return true;
    }

    const bool Buying=View==EView::Shop;
    const auto Section=[&](int32 Wanted)
    {
        if (Wanted==Tab) return;
        Tab=Wanted;
        Row=0;
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Tab);
    };
    const bool bShift=PC.IsInputKeyDown(EKeys::LeftShift) || PC.IsInputKeyDown(EKeys::RightShift);
    const auto CycleSample=[&]()
    {
        SampleLevel=uint8((SampleLevel+(bShift ? 2 : 1))%3);
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Move);
    };
    if (SellsRarities() && Key==EKeys::R) { CycleSample(); return true; }
    if (bLab && Buying && Key==EKeys::Tab) { Section((Tab+(bShift ? SectionCount-1 : 1))%SectionCount); return true; }
    if (Key==EKeys::Escape || PryorsKeys::Is(EPryorsAction::Use,Key) ||
        PryorsKeys::Is(EPryorsAction::Inventory,Key) || (Buying && !bLab && !Near(*P)))
        SetView(PC,EView::Closed);
    else if (Browse(PC,Key,Row,SellsAmmo() ? int32(PryorsFieldGrid::AmmoCount) :
        SellsGrenades() ? int32(UE_ARRAY_COUNT(Caldera::Active)) : ShopItemCount)) return true;
    else if (Slot!=INDEX_NONE && !bLab)
    {
        if (Buying)
        {
            const int32 From=Slots.IndexOfByKey(Row);
            if (From!=INDEX_NONE && Slots.IsValidIndex(Slot)) Slots.Swap(From,Slot);
        }
        else if (Slots.IsValidIndex(Slot)) { Row=Slot; Select(Slots[Slot],*P); }
    }
    else if (Key==EKeys::Enter || Key==EKeys::LeftMouseButton)
    {
        if (Key==EKeys::LeftMouseButton)
        {
            const auto Hit=Press(PC,*this);
            if (SellsRarities() && Hit.Is(PryorsStore::EZone::Second)) { CycleSample(); return true; }
            if (Hit.Is(PryorsStore::EZone::Back)) { SetView(PC,EView::Closed); return true; }
            if (Hit.Is(PryorsStore::EZone::Tab)) { Section(Hit.Index); return true; }
            if (Hit.Is(PryorsStore::EZone::Card)) Row=Hit.Index;
            else if (!Hit.Is(PryorsStore::EZone::Action)) return true;
        }
        if (SellsAmmo() || SellsGrenades())
        {
            if (SellsAmmo() ? PC.BuyTestZoneAmmo(Row) : PC.BuyTestZoneGrenades(Caldera::Active[Row]))
            {
                PryorsStore::Fire();
                PryorsSfx::PurchaseCue(&PC);
            }
            else PC.CityNotice(TEXT("Backpack full"),true);
            return true;
        }
        const bool bNewPurchase=Buying && !(bLab ? Owns(PC,Row,RarityOf(Row),SampleLevel) : Slots.Contains(Row));
        if (bLab)
        {
            if (PC.EquipTestZoneItem(*P,Row,RarityOf(Row),SampleLevel))
            {
                Slots.AddUnique(Row);
                Selected=Row;
                PryorsStore::Fire();
                if (bNewPurchase) PryorsSfx::PurchaseCue(&PC);
                else PryorsSfx::MenuCue(&PC,true);
            }
            else PC.CityNotice(TEXT("Backpack full"),true);
            return true;
        }
        if (Buying) Slots.AddUnique(Row);
        else if (!Slots.IsValidIndex(Row)) return true;
        Select(Buying ? Row : Slots[Row],*P);
        PryorsStore::Fire();
        if (bNewPurchase) { PryorsSfx::PurchaseCue(&PC); return true; }
        PryorsSfx::MenuCue(&PC,true);
    }
    return true;
}

void FPryorsBlockShop::Page(const APryorsPlayerController& PC,PryorsStore::FPage& Out) const
{
    using namespace PryorsDockStore;
    Out.Row=Row;
    if (View==EView::Cars)
    {
        const bool bArena=PryorsArena::Active(PC.GetWorld());
        Out.Hints.Add({TEXT("Enter"),bArena ? TEXT("Enter with car") : TEXT("Spawn")});
        if (Row>=0 && Row<APryorsCar::CivilianCount) PryorsFleetMeshes::PrepareGarageCar(APryorsCar::GarageCars[Row]);
        Out.Title=TEXT("Choose a car");
        Out.Corner=bArena ? TEXT("FFA") : TEXT("TestZone");
        Out.Note=bArena ? TEXT("Enter with car") : TEXT("Delivered to the first free spot.");
        static const TCHAR* Models[]={TEXT("Sports car"),TEXT("Motorcycle"),TEXT("Motorcycle"),TEXT("SUV"),TEXT("Hot hatch"),TEXT("Sedan"),TEXT("Sports car"),TEXT("Sports car"),TEXT("Sports car"),TEXT("Sports car"),TEXT("Van"),TEXT("Pickup")};
        static_assert(UE_ARRAY_COUNT(Models)==APryorsCar::CivilianCount);
        for (int32 I:APryorsCar::GarageCars)
            if (APryorsCar::IsCivilianCar(I)) Out.Cards.Add({PryorsStudio::Car(I+1),APryorsCar::FleetName(I),Models[I-APryorsCar::FirstGarageCar]});
        Out.Action=[bArena](int32) { return FString(bArena ? TEXT("Enter with car") : TEXT("Spawn")); };
        Out.Hints.Add({FString(TEXT("Esc")),TEXT("Close")});
        return;
    }
    const bool bOwned=SellsRarities() ? Owns(PC,Row,RarityOf(Row),SampleLevel) : !bLab && Slots.Contains(Row);
    Out.Hints.Add({TEXT("Enter"),View==EView::Inventory || bOwned ? TEXT("Equip") : TEXT("Buy")});
    const bool Buying=View==EView::Shop;
    Out.Title=Buying ? TEXT("Buy equipment") : TEXT("Inventory");
    Out.Corner=Buying ? FString(TEXT("Unlimited balance")) : FString::Printf(TEXT("%d of 10 shortcuts"),Slots.Num());
    Out.Note=bLab ? TEXT("Buying equips the item and stores the previous one in your backpack.") :
        Buying && Slots.Contains(Row) && Slots.Num()>1 ? TEXT("To move the highlighted item, press the key of another occupied slot.") :
        Buying ? TEXT("Each purchase takes the next free shortcut.") : TEXT("To buy more items, visit the shop on the right, past the car.");
    if (bLab && Buying)
    {
        Out.Tab=Tab;
        for (const auto* Name:Sections) Out.Tabs.Add(Name);
        Out.Hints.Add({TEXT("Tab"),TEXT("Section")});
        // The page covers the HUD, so a refusal has to be read here.
        if (PC.GetWorld()->GetTimeSeconds()<PC.MessageUntil) Out.Status=PC.CityMessage;
    }
    if (SellsAmmo())
    {
        Out.Note=TEXT("Each purchase puts one box in your backpack.");
        for (int32 I=0;I<PryorsFieldGrid::AmmoCount;++I)
        {
            const uint8 Kind=uint8(PryorsFieldGrid::AmmoBase+I);
            auto& Card=Out.Cards.AddDefaulted_GetRef();
            Card.Photo=PryorsStudio::Ammo(I);
            Card.Name=PryorsFieldGrid::Describe(Kind).Name;
            Card.Detail=FString::Printf(TEXT("Ammunition · ×%d"),PryorsFieldGrid::BoxUnits(Kind));
            Card.Price=FString::Printf(TEXT("$%d"),AmmoPrices[I]);
            Card.Body=Users(I);
        }
        Out.Action=[](int32) { return FString(TEXT("Buy")); };
        Out.Hints.Add({FString(TEXT("Esc")),TEXT("Close")});
        return;
    }
    if (SellsGrenades())
    {
        Out.Note=TEXT("Each purchase puts one box in your backpack.");
        for (const auto Type:Caldera::Active)
        {
            const uint8 Kind=uint8(PryorsFieldGrid::UtilityBase+Type);
            const auto Def=PryorsFieldGrid::Describe(Kind);
            const int32 Units=PryorsFieldGrid::StackLimit(Kind);
            auto& Card=Out.Cards.AddDefaulted_GetRef();
            Card.Photo=PryorsStudio::Utility(Type);
            Card.Name=Def.Name;
            Card.Detail=FString::Printf(TEXT("%s · ×%d"),*Def.Detail,Units);
            Card.Price=FString::Printf(TEXT("$%d"),Units*PryorsShops::Price(PryorsShops::EShop::BlackMarket,Kind,Def.Rarity));
        }
        Out.Action=[](int32) { return FString(TEXT("Buy")); };
        Out.Hints.Add({FString(TEXT("Esc")),TEXT("Close")});
        return;
    }
    if (SellsRarities())
    {
        for (int32 Id=0;Id<ShopItemCount;++Id)
        {
            const uint8 Grade=RarityOf(Id);
            auto& Card=Out.Cards.AddDefaulted_GetRef();
            Card.Photo=WeaponPhoto(Id,Grade);
            Card.Name=ItemName(Id);
            Card.Detail=PryorsText::Show(Rarities[Grade])+TEXT(" / ")+PryorsText::Show(SampleNames[SampleLevel]);
            Card.Tint=PryorsFieldInventoryUI::RarityColour(Grade);
            Card.Price=FString::Printf(TEXT("$%d"),PryorsEvolution::Price(Id,SampleLevel));
            if (Has(PC.EquippedKit(),Id,Grade,SampleLevel)) Card.Mark=TEXT("Equipped");
        }
        Out.Action=[this,&PC](int32 I) { return FString(Owns(PC,I,RarityOf(I),SampleLevel) ? TEXT("Equip") : TEXT("Buy")); };
        Out.Second=PryorsText::Show(SampleNames[SampleLevel]);
        Out.bSecondLive=true;
        Out.Hints.Add({TEXT("R"),TEXT("Change level")});
        Out.Hints.Add({FString(TEXT("Esc")),TEXT("Close")});
        return;
    }
    for (int32 I=0;I<ShopItemCount;++I)
    {
        const int32 Id=Buying ? I : Slots.IsValidIndex(I) ? Slots[I] : INDEX_NONE;
        auto& Card=Out.Cards.AddDefaulted_GetRef();
        if (Id==INDEX_NONE)
        {
            Card.Name=TEXT("Empty");
            Card.Corner=Digit(I);
            Card.bEmpty=true;
            continue;
        }
        const int32 Slot=Slots.IndexOfByKey(Id);
        Card.Photo=PryorsStudio::Weapon(Id);
        Card.Name=ItemName(Id);
        Card.Detail=FString(TEXT("Weapon   /   "))+WeaponDesigns::Designs[Id].Finish;
        if (Buying) Card.Price=FString::Printf(TEXT("$%d"),Prices[Id]);
        if (Slot!=INDEX_NONE && Id==Selected) Card.Mark=TEXT("In use");
        if (Slot!=INDEX_NONE && !bLab) Card.Corner=Digit(Slot);
    }
    Out.Action=[this,Buying](int32 I)
    {
        if (!Buying && !Slots.IsValidIndex(I)) return FString();
        return FString(Buying && !Slots.Contains(I) ? TEXT("Buy") : TEXT("Equip"));
    };
    Out.Hints.Add({FString(TEXT("Esc")),TEXT("Close")});
}
