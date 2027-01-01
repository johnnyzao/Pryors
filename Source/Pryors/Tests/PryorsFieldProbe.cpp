#include "PryorsFieldProbe.h"
#include "PryorsDownRules.h"
#include "PryorsSettings.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsProfile.h"
#include "PryorsShops.h"
#include "PryorsEvolution.h"
#include "PryorsOnline.h"
#include "Dom/JsonObject.h"
#include "PryorsFpsRules.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "PryorsPlayerState.h"
#include "PryorsCity.h"
#include "PryorsAdminMenu.h"
#include "PryorsHelicopter.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/Engine.h"
#include "Engine/NetConnection.h"
#include "Components/AudioComponent.h"
#include "HAL/IConsoleManager.h"
#include "Templates/Greater.h"
#include "PryorsNeighbourhood.h"
#include "PryorsKeys.h"
#include "Plantation/PryorsPlantationStore.h"
#include "PryorsStudio.h"
#include "Engine/StaticMesh.h"
#include "PryorsAlpha.h"
#include "PryorsPracticeCargo.h"
#include "PryorsMaps.h"
#include "PryorsCasings.h"
#include "PryorsCar.h"
#include "Engine/Texture2D.h"
#include "PryorsCaldera.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsConnection.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsFieldCache.h"
#include "PryorsInteraction.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsTrade.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Slate/SceneViewport.h"

struct FPryorsFieldProbeAccess
{
#if UE_BUILD_DEVELOPMENT
    // Sample both rotors and actual skid support independently of possession.
    static void CheckLanding(const APryorsHelicopter& Craft)
    {
        const auto& F=Craft.Flight;
        UE_LOG(LogTemp,Display,TEXT("ADMIN_LANDING intact=%d settled=%d ground=%d position=%s rotation=%s"),
            int32(!F.MainLost && !F.TailLost && !F.Down),int32(PryorsFlight::Settled(F)),int32(F.Grounded),
            *Craft.GetActorLocation().ToString(),*Craft.GetActorRotation().ToString());
    }
    static void FlightStats(APryorsHelicopter& Craft,APryorsPlayerController& User,bool Reset)
    {
        if (Reset)
        {
            Craft.ProbeFrames=Craft.ProbeInputs=0;
            Craft.ProbeSeconds=Craft.ProbeMaxStep=Craft.ProbeMaxYaw=0.;
        }
        UE_LOG(LogTemp,Display,TEXT("K_WRECK hub=%s tail=%d debris=%d"),
            *GetNameSafe(Craft.MainRotor->GetStaticMesh()),int32(Craft.TailRotor->IsVisible()),Craft.Pieces.Num());
        const auto* Link=User.GetNetConnection();
        const auto* Audio=Craft.FindComponentByClass<UAudioComponent>();
        UE_LOG(LogTemp,Display,TEXT("ADMIN_COST at=%.6f in=%d out=%d frames=%d ticks_us=%.2f sends=%d step_cm=%.3f step_deg=%.3f rider=%d sound=%d parts=%d yaw=%.2f"),
            FPlatformTime::Seconds(),Link ? Link->InTotalBytes : 0,Link ? Link->OutTotalBytes : 0,
            Craft.ProbeFrames,Craft.ProbeSeconds*1.e6,Craft.ProbeInputs,Craft.ProbeMaxStep,Craft.ProbeMaxYaw,
            int32(IsValid(Craft.Rider.Get())),int32(Audio && Audio->IsPlaying()),Craft.Pieces.Num(),Craft.GetActorRotation().Yaw);
    }
    static void Shed(APryorsHelicopter& Craft)
    {
        PryorsFlight::StrikeDisc(Craft.Flight,0.,1.,0.);
        PryorsFlight::BreakTail(Craft.Flight);
    }
#endif
    static void EnsureField(APryorsPlayerController& PC,APryorsCharacter& Runner)
    {
        if (!PC.FieldReady()) PC.BeginField(Runner);
    }
    static bool Kit(APryorsPlayerController& PC,APryorsCharacter& Runner,int32 Choice)
    {
        return PC.ApplyCombatKit(Runner,Choice);
    }
    static int32 Queued(const APryorsPlayerController& PC) { return PC.FieldQueue.Num(); }
    static TArray<int32>& Keys(APryorsPlayerController& PC) { return PC.FieldShortcuts; }
    static int32 OpenLoot(APryorsPlayerController& PC,APryorsFieldCache* Box)
    {
        PC.RequestField(uint8(PryorsFieldInventoryUI::EMode::Loot),Box);
        return PC.FieldRequest;
    }
    static int32 Ticket(const APryorsPlayerController& PC) { return PC.FieldRequest; }
    static bool Accessed(const APryorsPlayerController& PC,int32 Ticket)
    {
        return PC.FieldAuthorityRequest==Ticket && PC.FieldAuthorityMode==uint8(PryorsFieldInventoryUI::EMode::Loot);
    }
    static int32 NextRequest(APryorsPlayerController& PC) { return ++PC.FieldRequest; }
    static TArray<FPryorsFieldItem>& Pack(APryorsPlayerController& PC) { return PC.FieldPack; }
    static TArray<FPryorsFieldItem>& Equipment(APryorsPlayerController& PC) { return PC.FieldEquipment; }
    static TArray<FPryorsFieldItem>& Pouch(APryorsPlayerController& PC) { return PC.FieldPouch; }
};

int32 PryorsFieldProbe::OpenBag(APryorsPlayerController& Controller,APryorsFieldCache* Bag)
{
    return FPryorsFieldProbeAccess::OpenLoot(Controller,Bag);
}

bool PryorsFieldProbe::PrepareCombatKit(APryorsPlayerController& PC,APryorsCharacter& Runner,int32 Choice)
{
    return PC.HasAuthority() && FPryorsFieldProbeAccess::Kit(PC,Runner,Choice);
}

namespace
{
    using namespace PryorsFieldInventoryUI;
    using PryorsFieldGrid::Columns;
    using PryorsFieldGrid::Rows;
    using PryorsFieldGrid::Capacity;

    void SendKey(APryorsPlayerController& PC,FViewport& Viewport,const FKey& Key,bool Down)
    {
        PC.InputKey(FInputKeyEventArgs(&Viewport,FInputDeviceId::CreateFromInternalId(0),Key,
            Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
    }

    FKey KeyByName(const FString& Name)
    {
        if (Name.Equals(TEXT("left"),ESearchCase::CaseSensitive)) return EKeys::LeftMouseButton;
        if (Name.Equals(TEXT("right"),ESearchCase::CaseSensitive)) return EKeys::RightMouseButton;
        if (Name==TEXT("shift")) return EKeys::LeftShift;
        return FKey(FName(*Name));
    }

    EZone ZoneByName(const FString& Name)
    {
        if (Name==TEXT("pack")) return EZone::Pack;
        if (Name==TEXT("external")) return EZone::External;
        if (Name==TEXT("equipment")) return EZone::Equipment;
        if (Name==TEXT("hotbar")) return EZone::Hotbar;
        if (Name==TEXT("pouch")) return EZone::Pouch;
        if (Name==TEXT("action")) return EZone::Action;
        if (Name==TEXT("ground")) return EZone::Ground;
        if (Name==TEXT("card")) return EZone::Card;
        return EZone::None;
    }

    // Locate the target using the same hit-testing as the game, including cells covered by a large item.
    bool PointAt(APryorsPlayerController& PC,EZone Zone,int32 Cell)
    {
        int32 Width=0,Height=0;
        PC.GetViewportSize(Width,Height);
        const float Scale=FMath::Min(Width/1152.f,Height/684.f);
        if (Scale<=0.f || Zone==EZone::None) return false;
        const FView View=PC.FieldView();
        const auto Match=[&](FVector2D Pt)
        {
            const FHit Result=Hit(View,Width/Scale,Height/Scale,Pt/Scale);
            if (Zone==EZone::Ground) return Result.Zone==Zone && Pt.X<24 && Pt.Y<24;
            return Result.Zone==Zone && Result.Cell==Cell;
        };
        FIntPoint First(-1,-1),Last(-1,-1);
        for (int32 Y=4;Y<Height;Y+=8)
            for (int32 X=4;X<Width;X+=8)
                if (Match({double(X),double(Y)}))
                {
                    if (First.X<0) First={X,Y};
                    Last={X,Y};
                }
        if (First.X<0) return false;
        const FIntPoint Centre=(First+Last)/2;
        auto* Client=PC.GetWorld()->GetGameViewport();
        auto* Viewport=Client ? Client->GetGameViewport() : nullptr;
        if (!Viewport) return false;
        const FGeometry Geometry=Viewport->GetCachedGeometry();
        const FVector2D Local=FVector2D(Centre)*Geometry.GetLocalSize()/FVector2D(Width,Height);
        const FVector2D Position=Geometry.LocalToAbsolute(Local);
        const TSet<FKey> Buttons;
        Viewport->OnMouseMove(Geometry,FPointerEvent(0,Position,Position,Buttons,EKeys::Invalid,0,FModifierKeysState()));
        FVector2D Actual;
        return PC.GetMousePosition(Actual.X,Actual.Y) && Match(Actual);
    }

    // Porto's old test street is under water in the river layout. Use the level upper
    // deck of Ponte Luis I and check its collision before placing the car or the runner.
    bool ClearRoad(APryorsCharacter& Runner,FVector& Road,FRotator& Facing)
    {
        auto* World=Runner.GetWorld();
        if (!PryorsMaps::IsTwin(World))
        {
            Road=FVector(11000,21400,0);
            Facing=FRotator(0,180,0);
            return true;
        }
        FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldRoad),false,&Runner);
        for (TActorIterator<APryorsCar> It(World);It;++It) Query.AddIgnoredActor(*It);
        Road=FVector(0,4000,4500);
        Facing=FRotator(0,-90,0);
        FHitResult Floor;
        if (!World->LineTraceSingleByChannel(Floor,Road+FVector(0,0,180),Road-FVector(0,0,180),
            ECC_WorldStatic,Query) || Floor.ImpactNormal.Z<.95) return false;
        Road.Z=Floor.ImpactPoint.Z;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_FIELD_ROAD %s"),*Road.ToString());
        return true;
    }

    bool PlaceAtHouse(APryorsPlayerController& PC,APryorsCharacter& Runner)
    {
        if (Runner.Ride || PC.FieldOpen()) return false;
        auto* World=Runner.GetWorld();
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
        {
            if (It->Kind!=APryorsFieldCache::House || !It->ActorHasTag(TEXT("FieldTestHouse"))) continue;
            if (PryorsMaps::IsTwin(World))
            {
                // Keep the tagged house clear of the driving lane. PlaceAtHouse still
                // requires a walkable floor and the usual reach check.
                It->SetActorLocation(FVector(0,8000,4523),false,nullptr,ETeleportType::TeleportPhysics);
            }
            const FVector House=It->GetActorLocation();
            for (const FVector Offset : {FVector(-130,0,0),FVector(0,130,0),FVector(0,-130,0),FVector(130,0,0)})
            {
                const FVector At=House+Offset;
                FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldProbeFloor),false,&Runner);
                FHitResult Floor;
                if (!World->LineTraceSingleByChannel(Floor,At+FVector(0,0,90),At-FVector(0,0,200),
                    ECC_WorldStatic,Query) || Floor.ImpactNormal.Z<.8) continue;
                Runner.StartLife(Floor.ImpactPoint+FVector(0,0,98),(House-At).Rotation());
                if (It->CanReach(Runner)) return true;
            }
        }
        return false;
    }

    bool PlaceCar(APryorsPlayerController& PC,APryorsCharacter& Runner,bool bAtBoot)
    {
        if (Runner.Ride || PC.FieldOpen()) return false;
        for (TActorIterator<APryorsCar> It(Runner.GetWorld());It;++It)
        {
            if (It->Driver || !It->Running()) continue;
            FVector Road;
            FRotator Facing;
            if (!ClearRoad(Runner,Road,Facing)) return false;
            It->Park();
            It->SetActorLocationAndRotation(Road+FVector(0,0,73),Facing);
            It->ResetMotion();
            Runner.StartLife(Road+Facing.RotateVector(FVector(bAtBoot ? -185 : 185,170,100)),Facing);
            return APryorsCar::Near(&Runner)==*It;
        }
        return false;
    }

    const FItem* Named(const TArray<FItem>& Items,const TCHAR* Name)
    {
        return Items.FindByPredicate([Name](const FItem& Item){return Item.Name==Name;});
    }

    // Every level of the bag has the same name. This is the legendary one.
    const FItem* Bag(const TArray<FItem>& Items)
    {
        return Items.FindByPredicate([](const FItem& Item){return Item.Name==TEXT("Duffel bag") && Item.Rarity==PryorsFieldGrid::Mythic;});
    }

    int32 Id(const FItem* Item) { return Item ? Item->Id : 0; }
    int32 At(const FItem* Item) { return Item ? Item->Cell : INDEX_NONE; }

    int32 FreePair(const TArray<FItem>& Items)
    {
        bool Occupied[PryorsFieldGrid::PackLimit]={};
        for (const FItem& Item : Items)
            for (int32 Y=Item.Cell/Columns;Y<FMath::Min(PryorsFieldGrid::PackRows,Item.Cell/Columns+Item.Height);++Y)
                for (int32 X=Item.Cell%Columns;X<FMath::Min(Columns,Item.Cell%Columns+Item.Width);++X)
                    Occupied[Y*Columns+X]=true;
        for (int32 Cell=0;Cell<Capacity;++Cell)
            if (Cell%Columns<Columns-1 && !Occupied[Cell] && !Occupied[Cell+1]) return Cell;
        return INDEX_NONE;
    }

    int32 SupplyKind=0;
    TWeakObjectPtr<APryorsCar> TestCar;

    void State(APryorsPlayerController& PC,APryorsCharacter& Runner,int32 Seq,bool bOk)
    {
        const FView View=PC.FieldView();
        const auto* Counting=View.Reels.FindByPredicate([](const FReel& Reel){return Reel.Step!=INDEX_NONE;});
        const FItem* Candidate=Named(View.Pack,WeaponDesigns::Designs[2].Name);
        const FItem* Primary=View.Equipment.FindByPredicate([](const FItem& Item){return Item.Cell==0;});
        const FItem* Grenade=View.Pack.FindByPredicate([](const FItem& Item){return Item.UtilityIndex==0;});
        const FItem* GrenadeOut=View.External.FindByPredicate([](const FItem& Item){return Item.UtilityIndex==0;});
        const FItem* Hot5=View.Hotbar.FindByPredicate([](const FItem& Item){return Item.Cell==4;});
        const FItem* Hot3=View.Hotbar.FindByPredicate([](const FItem& Item){return Item.Cell==2;});
        const FItem* PackWide=Bag(View.Pack);
        const FItem* ExternalWide=Bag(View.External);
        const FItem* Pills=Named(View.External,PryorsTrade::ItemName(PryorsTrade::Pills));
        const auto* Wide=PackWide ? PackWide : ExternalWide;
        const auto* Boot=PC.FieldNearbyBoot(Runner);
        const auto* Supply=SupplyKind ? Named(View.Pack,PryorsTrade::ItemName(SupplyKind)) : nullptr;
        int32 Props=0;
        for (auto* Part:TInlineComponentArray<UStaticMeshComponent*>(&Runner))
            if ((Part->GetFName()==TEXT("SupplyView") || Part->GetFName()==TEXT("SupplyBody")) &&
                Part->GetStaticMesh()) ++Props;
        if (Runner.GetVelocity().Size2D()>0)
            UE_LOG(LogTemp,Display,TEXT("FIELD_POSITION %s yaw=%.1f"),*Runner.GetActorLocation().ToString(),PC.GetControlRotation().Yaw);
        int32 Accepted=0,Refused=0;
        for (const auto& Pulse : View.Pulses)
        {
            if (Pulse.Value>0) Accepted=Pulse.Key;
            else Refused=Pulse.Key;
        }
        UE_LOG(LogTemp,Display,TEXT("PRYORS_FIELD_PROBE seq=%d ok=%d ready=%d view=%d cursor=%d ")
            TEXT("w=%d shift=%d pawn_speed=%d crouched=%d vz=%d ride=%d car_speed=%d driver=%d boot_open=%d ammo=%d design=%d ")
            TEXT("reveal_cell=%d reels=%d world_ms=%d pending=%d confirm_delete=%d pack=%d external=%d weapon=%d weapon_cell=%d primary=%d hot3=%d selected=%d dragged=%d can_drop=%d ")
            TEXT("pack_wide=%d pack_cell=%d source_wide=%d source_cell=%d wide_w=%d wide_h=%d ")
            TEXT("pack_fit=%d source_fit=%d pills=%d pills_cell=%d ")
            TEXT("hp=%d bonus=%d armor=%d applying=%d gesture=%d meshes=%d zoom=%d stock=%d supply=%d cell=%d ")
            TEXT("cocaine=%d boost_item=%d integrity=%d grenade=%d grenade_cell=%d grenade_out=%d grenade_out_cell=%d hot5=%d reserve=%d capacity=%d reloading=%d cursor_x=%d cursor_y=%d accepted=%d refused=%d card=%d split=%d split_count=%d split_total=%d"),
            Seq,int32(bOk),int32(PC.FieldReady()),int32(View.Mode),int32(PC.bShowMouseCursor),
            int32(PC.IsInputKeyDown(EKeys::W)),int32(PC.IsInputKeyDown(EKeys::LeftShift)),
            FMath::RoundToInt32(Runner.GetVelocity().Size2D()),int32(Runner.bIsCrouched),
            FMath::RoundToInt32(Runner.GetVelocity().Z),int32(Runner.Ride!=nullptr),
            Runner.Ride ? FMath::RoundToInt(Runner.Ride->Speed) : 0,int32(Runner.Ride && Runner.Ride->Driver==&Runner),
            int32(Boot && Boot->bOpen),Runner.Ammo(),int32(Runner.DesignIndex()),
            Counting ? Counting->Cell : -1,View.Reels.Num(),
            FMath::RoundToInt32(Runner.GetWorld()->GetTimeSeconds()*1000.),View.PendingDelete,int32(Runner.bConfirmDelete),View.Pack.Num(),View.External.Num(),Id(Candidate),At(Candidate),Id(Primary),Id(Hot3),View.Selected,
            View.Dragged,int32(View.bCanDrop),Id(PackWide),At(PackWide),Id(ExternalWide),At(ExternalWide),
            Wide ? int32(Wide->Width) : 0,Wide ? int32(Wide->Height) : 0,
            FreePair(View.Pack),FreePair(View.External),Id(Pills),At(Pills),
            int32(Runner.HP),Runner.TemporaryHP,int32(Runner.Armor),PC.Applying,int32(Runner.Consuming),Props,
            FMath::RoundToInt(Runner.Aim*100.f),
            PryorsTrade::Amount(PC.Wallet.Carry,SupplyKind),Id(Supply),At(Supply),
            int32(PC.CocaineUntil>Runner.Clock()),int32(PC.SprintBoostItem),TestCar.IsValid() ? int32(TestCar->Integrity) : -1,
            Id(Grenade),At(Grenade),Id(GrenadeOut),At(GrenadeOut),Id(Hot5),
            Runner.Reserve(),Runner.Capacity(),int32(Runner.ReloadUntil>Runner.Clock()),
            FMath::RoundToInt32(View.Cursor.X),FMath::RoundToInt32(View.Cursor.Y),
            Accepted,Refused,View.Card,View.Split,View.SplitCount,View.SplitTotal);
    }
}

bool PryorsFieldProbe::ExerciseSafe(APryorsPlayerController& PC)
{
    using namespace PryorsFieldInventoryUI;
    const auto Before=PC.FieldView();
    auto* Port=PC.GetWorld()->GetGameViewport()->Viewport;
    const auto* Stack=Before.Pack.FindByPredicate([&](const FItem& Entry){return Entry.Id==Before.SafeStack;});
    if (!Port || !Stack || !PointAt(PC,EZone::Pack,Stack->Cell)) return false;
    const auto Tap=[&](FKey Key){SendKey(PC,*Port,Key,true); SendKey(PC,*Port,Key,false);};
    Tap(EKeys::RightMouseButton);
    if (PC.FieldView().Card!=Stack->Id) return false;
    Tap(EKeys::Escape);
    SendKey(PC,*Port,EKeys::LeftMouseButton,true);
    if (!PointAt(PC,EZone::External,0)) return false;
    SendKey(PC,*Port,EKeys::LeftMouseButton,false);
    const auto After=PC.FieldView();
    if (After.SafeBalance!=Before.SafeBalance+Stack->Count || After.SafeCash!=Before.SafeCash-Stack->Count ||
        !PointAt(PC,EZone::Action,2)) return false;
    Tap(EKeys::LeftMouseButton);
    const auto Dialog=PC.FieldView();
    if (!Dialog.Split) return false;
    const int32 Step=FMath::Max(1,Dialog.SplitTotal/100);
    Tap(EKeys::Right);
    if (PC.FieldView().SplitCount!=Dialog.SplitCount+Step) return false;
    Tap(EKeys::Left);
    if (PC.FieldView().SplitCount!=Dialog.SplitCount) return false;
    Tap(EKeys::MouseScrollUp);
    if (PC.FieldView().SplitCount!=Dialog.SplitCount+Step) return false;
    Tap(EKeys::MouseScrollDown);
    if (PC.FieldView().SplitCount!=Dialog.SplitCount) return false;
    Tap(EKeys::Enter);
    const auto SplitView=PC.FieldView();
    return !SplitView.Split && SplitView.SafeCash==After.SafeCash && SplitView.SafeBalance==After.SafeBalance &&
        SplitView.Pack.Num()==After.Pack.Num()+1 && SplitView.SafeStack!=After.SafeStack;
}

bool PryorsFieldProbe::SafeStroke(APryorsPlayerController& PC,int32 Step)
{
    using namespace PryorsFieldInventoryUI;
    using namespace PryorsFieldGrid;
    auto* Port=PC.GetWorld()->GetGameViewport()->Viewport;
    const auto View=PC.FieldView();
    if (!Port || View.Mode!=EMode::ArenaSafe) return false;
    static int32 First, Balance, CashBefore;
    const auto Point=[&](int32 Cell){return PointAt(PC,EZone::Pack,Cell);};
    const auto Key=[&](FKey K,bool Down){SendKey(PC,*Port,K,Down);};
    const auto Tap=[&](FKey K){Key(K,true); Key(K,false);};
    const auto Paid=[&](int32 N){
        return View.SafeBalance==Balance+N*CashStack && View.SafeCash==CashBefore-N*CashStack;
    };
    switch (Step)
    {
    case 0:
    {
        Balance=View.SafeBalance;
        CashBefore=View.SafeCash;
        const auto& Pack=FPryorsFieldProbeAccess::Pack(PC);
        First=INDEX_NONE;
        for (int32 Cell=0;Cell<Capacity;Cell+=Columns)
        {
            int32 Full=0;
            for (const auto& Item:Pack)
                if (Item.Kind==Cash && Item.Count==CashStack && Item.Cell>=Cell && Item.Cell<Cell+Columns) ++Full;
            if (Full==Columns) { First=Cell; break; }
        }
        if (First==INDEX_NONE || !Point(First)) return false;
        Key(EKeys::LeftControl,true);
        return true;
    }
    case 1: return Paid(0) && Point(First+Columns-1);
    case 2:
        if (!Paid(0) || !Point(First)) return false;
        Key(EKeys::LeftMouseButton,true);
        // Complete the stroke between ticks. A later frame may sample a different OS cursor.
        if (PC.FieldView().SafeBalance!=Balance+CashStack || !Point(First+Columns-1)) return false;
        Key(EKeys::LeftMouseButton,false);
        UE_LOG(LogTemp,Display,TEXT("Safe stroke first=%d queued=%d"),First,FPryorsFieldProbeAccess::Queued(PC));
        return FPryorsFieldProbeAccess::Queued(PC)==Columns-1;
    case 3:
        Key(EKeys::LeftControl,false);
        return Paid(Columns-FPryorsFieldProbeAccess::Queued(PC));
    case 4:
        UE_LOG(LogTemp,Display,TEXT("Safe stroke deposited=%d remaining=%d queued=%d"),
            View.SafeBalance-Balance,View.SafeCash,FPryorsFieldProbeAccess::Queued(PC));
        return Paid(Columns) && Point(First+Columns);
    case 5:
        if (!Paid(Columns)) return false;
        Key(EKeys::X,true);
        return true;
    case 6:
        if (!Point(First+Columns)) return false;
        Tap(EKeys::LeftMouseButton);
        Key(EKeys::X,false);
        if (!PC.FieldView().PendingDelete) return false;
        Tap(EKeys::Escape);
        return !PC.FieldView().PendingDelete;
    case 7:
    {
        if (!Paid(Columns) || !Point(First+Columns)) return false;
        PryorsKeys::FEditor Editor;
        Editor.Row=int32(EPryorsAction::FastMove);
        Editor.bAlt=true;
        Editor.Begin();
        if (!Editor.Capture(EKeys::MouseScrollDown) || Editor.bWarning) return false;
        const auto* Stack=FPryorsFieldProbeAccess::Pack(PC).FindByPredicate([](const FPryorsFieldItem& Item){
            return Item.Cell==First+Columns && Item.Kind==Cash && !Item.bPersonal;
        });
        if (!Stack || Stack->Count<=0) return false;
        const int32 Amount=Stack->Count;
        Tap(EKeys::MouseScrollDown);
        const auto After=PC.FieldView();
        return After.SafeBalance==View.SafeBalance+Amount && After.SafeCash==View.SafeCash-Amount;
    }
    }
    return false;
}

void PryorsFieldProbe::Run(APryorsPlayerController& Controller,const FString& Command)
{
    auto* World=Controller.GetWorld();
    if (!World || !FParse::Param(FCommandLine::Get(),TEXT("PryorsFieldTest"))) return;
    auto* Runner=Cast<APryorsCharacter>(Controller.GetPawn());
    auto* Client=World->GetGameViewport();
    if (!Client || !Client->Viewport) return;
    TArray<FString> Parts;
    Command.ParseIntoArrayWS(Parts);
    if (Parts.Num()<2) return;

    const FString& Verb=Parts[1];
#if UE_BUILD_DEVELOPMENT
    if (Verb==TEXT("adminLife") && Parts.Num()==3 && Controller.IsLocalController() &&
        FParse::Param(FCommandLine::Get(),TEXT("PryorsAdminMapTest")))
    {
        FString Address;
        const bool Local=World->GetNetMode()==NM_Standalone;
        if (!Local && !(World->GetNetMode()==NM_Client ? World->URL.Host==TEXT("127.0.0.1") :
            World->GetNetMode()==NM_ListenServer && FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),Address) && Address==TEXT("127.0.0.1"))) return;
        FString Op=Parts[2];
        const bool TargetHost=Op.RemoveFromStart(TEXT("host-"));
        auto* User=&Controller;
        if (!TargetHost && World->GetNetMode()==NM_ListenServer)
            for (TActorIterator<APryorsPlayerController> It(World);It;++It)
                if (!It->IsLocalController()) { User=*It; break; }
        auto* Body=Cast<APryorsCharacter>(User->GetPawn());
        auto* Craft=Cast<APryorsHelicopter>(User->GetPawn());
        if (!Craft) for (TActorIterator<APryorsHelicopter> It(World);It;++It) { Craft=*It; break; }
        bool Ok=false;
        if (Op==TEXT("car") && Body && User->AdminMode())
        {
            User->ServerAdminPlace(FPryorsAdminMenu::DrivableCar,APryorsCar::DefaultCar+1,{},APryorsCar::FleetName(APryorsCar::DefaultCar),
                Body->GetActorLocation()-FVector(0,0,Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),0);
            Ok=true;
        }
        if (Op==TEXT("carcheck") && User->HasAuthority() && User->AdminMode())
        {
            for (const auto& Ref:User->AdminMenu().Spawned)
                if (auto* Vehicle=Cast<APryorsCar>(Ref.Get()); Vehicle && Vehicle->GetOwner()==User)
                {
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_CAR model=%d position=%s rotation=%s driver=%d"),
                        Vehicle->FleetIndex(),*Vehicle->GetActorLocation().ToString(),*Vehicle->GetActorRotation().ToString(),
                        int32(Body && Vehicle->Driver==Body));
                    Ok=true;
                }
        }
        if (Op==TEXT("landing") && Craft && User->HasAuthority())
        {
            FPryorsFieldProbeAccess::CheckLanding(*Craft);
            Ok=true;
        }
        if (Body && User->AdminMode() && User->HasAuthority() && Op==TEXT("approach") && Craft)
        {
            // Only relocate the test runner. Use the same clear ground as a normal exit.
            FCollisionQueryParams Query(SCENE_QUERY_STAT(AdminApproach),false,Craft);
            Query.AddIgnoredActor(Body);
            const auto* Capsule=Body->GetCapsuleComponent();
            for (double Side:{-1.,1.})
            {
                const FVector At=Craft->GetActorLocation()+Craft->GetActorRightVector()*(Side*195.);
                FHitResult Floor;
                if (!World->LineTraceSingleByChannel(Floor,At,At-FVector(0,0,215),ECC_Pawn,Query) || Floor.ImpactNormal.Z<.75) continue;
                const FVector Stand=Floor.ImpactPoint+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+3);
                const FRotator Face=(Craft->GetActorLocation()-Stand).GetSafeNormal2D().Rotation();
                if (!Body->TeleportTo(Stand,Face)) continue;
                Body->GetCharacterMovement()->StopMovementImmediately();
                User->SetControlRotation(Face);
                Ok=true;
                break;
            }
        }
        if (Local && Body && User->AdminMode() && Op==TEXT("hatch"))
        {
            Ok=Body->TeleportTo(PryorsNeighbourhood::Hatch()+FVector(0,0,112),FRotator(0,90,0));
            User->SetControlRotation(FRotator(-5,90,0));
            UE_LOG(LogTemp,Display,TEXT("ADMIN_HATCH choice=%d position=%s"),PryorsNeighbourhood::Chosen(),*Body->GetActorLocation().ToString());
        }
        if (Local && Body && User->AdminMode() && Op==TEXT("reserve"))
        {
            // Exercise the map fallback without moving the test character.
            // This isolated probe calls the solver directly, never a remote aim.
            FPryorsAdminMenu::FEntry Entry;
            Entry.Kind=FPryorsAdminMenu::Helicopter;
            Entry.Name=TEXT("Helicopter");
            User->AdminMenu().Place(*User,Entry,FVector(900000,900000,0),0);
            Ok=true;
        }
        if (Local && Body && User->AdminMode() && Op==TEXT("clear"))
        {
            User->ServerAdminClear();
            Ok=!User->AdminMenu().SpawnedCount();
        }
        if (Local && Body && User->AdminMode() && Op.StartsWith(TEXT("site,")))
        {
            // World coordinates in centimetres. The trace starts on the requested storey.
            TArray<FString> Args;
            Op.ParseIntoArray(Args,TEXT(","));
            if (Args.Num()==6)
            {
                const FVector From(FCString::Atod(*Args[2]),FCString::Atod(*Args[3]),FCString::Atod(*Args[4]));
                const float Yaw=FCString::Atof(*Args[5]);
                FCollisionQueryParams Query(SCENE_QUERY_STAT(AdminSite),false,Body);
                FHitResult Floor,Roof;
                if (Args[1]==TEXT("water") || Args[1]==TEXT("watercar"))
                {
                    if (Args[1]==TEXT("water"))
                        User->ServerAdminPlace(FPryorsAdminMenu::Helicopter,0,{},TEXT("Helicopter"),From,Yaw);
                    else
                        User->ServerAdminPlace(FPryorsAdminMenu::DrivableCar,APryorsCar::DefaultCar+1,{},APryorsCar::FleetName(APryorsCar::DefaultCar),From,Yaw);
                    Ok=true;
                }
                else if (World->LineTraceSingleByChannel(Floor,From,From-FVector(0,0,60000),ECC_Pawn,Query))
                {
                    const FVector Point=Floor.ImpactPoint;
                    const bool Covered=World->LineTraceSingleByChannel(Roof,Point+FVector(0,0,10),Point+FVector(0,0,30000),ECC_Pawn,Query);
                    Ok=true;
                    if (Args[1]==TEXT("go"))
                    {
                        Body->GetCharacterMovement()->StopMovementImmediately();
                        Ok=Body->TeleportTo(Point+FVector(0,0,Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),FRotator(0,Yaw,0));
                        User->SetControlRotation(FRotator(-10,Yaw,0));
                    }
                    else if (Args[1]==TEXT("air"))
                        User->ServerAdminPlace(FPryorsAdminMenu::Helicopter,0,{},TEXT("Helicopter"),Point,Yaw);
                    else if (Args[1]==TEXT("car") || Args[1]==TEXT("bike"))
                    {
                        const int32 Model=Args[1]==TEXT("car") ? APryorsCar::DefaultCar : 8;
                        User->ServerAdminPlace(FPryorsAdminMenu::DrivableCar,Model+1,{},APryorsCar::FleetName(Model),Point,Yaw);
                    }
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_SITE z=%.2f nz=%.5f cover=%.1f hit=%s actor=%s player=%s status=%s"),
                        Point.Z,Floor.ImpactNormal.Z,Covered ? double(Roof.Distance) : -1.,*GetNameSafe(Floor.GetComponent()),
                        *GetNameSafe(Floor.GetActor()),*Body->GetActorLocation().ToString(),*User->AdminMenu().Status);
                }
            }
        }
        static TWeakObjectPtr<APryorsCharacter> CourierProbe;
        auto* RoomState=World->GetGameState<APryorsGameState>();
        if (Op==TEXT("case") && Body && RoomState && User->HasAuthority())
        {
            if (auto* Identity=User->GetPlayerState<APryorsPlayerState>()) Identity->Profile=PryorsCity::Thief;
            RoomState->bLocked=false;
            RoomState->Bag=Body->GetActorLocation();
            World->GetAuthGameMode<APryorsGameMode>()->Interact(Body,RoomState->Revision,false,RoomState);
            CourierProbe=Body;
            Ok=Body->HasCase();
        }
        if (Op==TEXT("leave") && Craft && User->HasAuthority() && Craft==User->GetPawn() && RoomState)
        {
            World->GetAuthGameMode<APryorsGameMode>()->LeavePlay(User);
            Body=Cast<APryorsCharacter>(User->GetPawn());
            Ok=Body && Body==CourierProbe.Get() && !Body->IsHidden() && Body->GetActorEnableCollision() &&
                !Craft->Ridden() && !RoomState->Courier;
        }
        if (Op==TEXT("gone") && User->HasAuthority() && RoomState)
        {
            Ok=Craft && !Craft->Ridden() && !Craft->GetController() && !RoomState->Courier && !CourierProbe.IsValid();
        }
        // The guest requests a preview and the host claims its spot before
        // confirmation. Exercise the normal admin and reach checks on both.
        if (Op.StartsWith(TEXT("race")) && Body && User->HasAuthority() && User->AdminMode())
        {
            static FVector Requested=FVector::ZeroVector;
            if (Op==TEXT("racepreview"))
            {
                Requested=Body->GetActorLocation()+FVector(1000,0,-95);
                User->ServerAdminSite(INDEX_NONE,Requested,0,2345);
                Ok=true;
            }
            if (Op==TEXT("raceblock") || Op==TEXT("raceconfirm"))
            {
                User->ServerAdminPlace(FPryorsAdminMenu::Helicopter,0,{},TEXT("Helicopter"),Requested,0);
                Ok=true;
            }
            if (Op==TEXT("racecheck"))
            {
                UE_LOG(LogTemp,Display,TEXT("K_RACE count=%d status=%s"),User->AdminMenu().SpawnedCount(),*User->AdminMenu().Status);
                Ok=true;
            }
        }
        if (Op==TEXT("gc") && GEngine)
        {
            GEngine->ForceGarbageCollection(true);
            Ok=true;
        }
        if (Op==TEXT("disconnect") && World->GetNetMode()==NM_Client)
        {
            GEngine->DeferredCommands.Add(TEXT("disconnect"));
            Ok=true;
        }
        if (Op==TEXT("turn") || Op==TEXT("straight"))
        {
            const bool Turn=Op==TEXT("turn");
            if (auto* Layout=IConsoleManager::Get().FindConsoleVariable(TEXT("Pryors.FlightLayout")))
            {
                Layout->Set(Turn ? 1 : 0,ECVF_SetByConsole);
                SendKey(Controller,*Client->Viewport,PryorsKeys::Get(EPryorsAction::Right),Turn);
                Ok=true;
            }
        }
        if (Craft && (Op==TEXT("measure") || Op==TEXT("stats")))
        {
            FPryorsFieldProbeAccess::FlightStats(*Craft,*User,Op==TEXT("measure"));
            Ok=true;
        }
        if (Craft && Op==TEXT("shed") && User->HasAuthority() && !Craft->Ridden())
        {
            FPryorsFieldProbeAccess::Shed(*Craft);
            Ok=true;
        }
        if (Op==TEXT("arrest") && Body && User->HasAuthority() && Body->AdminWeaponSlots)
        {
            World->GetAuthGameMode<APryorsGameMode>()->CompleteArrest(Body,nullptr);
            for (const auto& Item:User->EquippedKit())
                if (Item.Cell==0 && PryorsFieldGrid::IsWeapon(Item.Kind))
                {
                    Ok=Body->Out() && !Body->AdminWeaponSlots && !Item.bAdminSample && Item.Loaded==13;
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_ARREST id=%d kind=%d loaded=%d sample=%d"),Item.Id,int32(Item.Kind),Item.Loaded,int32(Item.bAdminSample));
                }
        }
        if (Op==TEXT("space") && Body && User->HasAuthority() && User->AdminMode())
        {
            const FVector Origin=Body->GetActorLocation();
            for (int32 N=1;N<=7 && !Ok;++N)
                for (int32 J=0;J<24 && !Ok;++J)
                {
                    const FVector P=Origin+FRotator(0,J*15,0).Vector()*(N*950.);
                    FHitResult Hit;
                    if (!World->LineTraceSingleByChannel(Hit,P+FVector(0,0,350),P-FVector(0,0,700),ECC_WorldStatic) || Hit.ImpactNormal.Z<.999) continue;
                    const FVector Ground=Hit.ImpactPoint;
                    if (World->OverlapBlockingTestByChannel(Ground+FVector(0,0,400),FQuat::Identity,ECC_WorldDynamic,FCollisionShape::MakeBox(FVector(730,520,395)))) continue;
                    bool Flat=true;
                    for (int32 X:{-300,300}) for (int32 Y:{-200,200})
                    {
                        const FVector Q=Ground+FVector(X,Y,0);
                        Flat &= World->LineTraceSingleByChannel(Hit,Q+FVector(0,0,8),Q-FVector(0,0,8),ECC_WorldStatic);
                    }
                    if (!Flat) continue;
                    User->ServerAdminPlace(FPryorsAdminMenu::Helicopter,0,{},TEXT("Helicopter"),Ground,0);
                    for (TActorIterator<APryorsHelicopter> It(World);It;++It) { Craft=*It; break; }
                    // A placement may still be searching. Never duplicate the request in this loop.
                    const FVector Door=Craft ? Craft->GetActorLocation()+Craft->GetActorRightVector()*215.-FVector(0,0,45) : Ground+FVector(0,215,100);
                    Body->TeleportTo(Door,FRotator(0,-90,0));
                    Ok=true;
                    User->SetControlRotation(FRotator(0,-90,0));
                    break;
                }
        }
        if (Op==TEXT("key") || Op==TEXT("release") || Op==TEXT("up") || Op==TEXT("idle") || Op==TEXT("down") || Op==TEXT("stop"))
        {
            const auto Action=Op==TEXT("key") || Op==TEXT("release") ? EPryorsAction::Car :
                Op==TEXT("up") || Op==TEXT("idle") ? EPryorsAction::Jump : EPryorsAction::Crouch;
            SendKey(Controller,*Client->Viewport,PryorsKeys::Get(Action),Op==TEXT("key") || Op==TEXT("up") || Op==TEXT("down"));
            Ok=true;
        }
        if (Op==TEXT("board") && Craft && Body && User==&Controller) { User->ServerAdminBoard(Craft); Ok=true; }
        if ((Op==TEXT("own") || Op==TEXT("twins")) && Body && User->HasAuthority() && User->FieldReady())
        {
            for (auto& Item:FPryorsFieldProbeAccess::Equipment(*User))
                if (Item.Cell==0 && PryorsFieldGrid::IsWeapon(Item.Kind) && !Item.bAdminSample)
                {
                    if (Op==TEXT("twins"))
                    {
                        auto Other=Item;
                        Other.Id=World->GetAuthGameMode<APryorsGameMode>()->AllocateFieldItem();
                        Other.Loaded=7;
                        if (!PryorsFieldGrid::Insert(FPryorsFieldProbeAccess::Pack(*User),Other,INDEX_NONE,User->FieldPackCells())) continue;
                        UE_LOG(LogTemp,Display,TEXT("ADMIN_OTHER id=%d kind=%d loaded=%d"),Other.Id,int32(Other.Kind),Other.Loaded);
                    }
                    Item.Loaded=Body->Charge=13;
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_OWN id=%d kind=%d loaded=%d"),Item.Id,int32(Item.Kind),Item.Loaded);
                    Ok=true;
                }
        }
        if (Op==TEXT("identity") && Body && User->HasAuthority() && Body->AdminWeaponSlots)
        {
            for (const auto& Worn:User->EquippedKit())
                if (Worn.Cell==0 && Worn.bAdminSample)
                {
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_DISPLACED id=%d"),Worn.DisplacedWeaponId);
                    for (const auto& Item:User->SeizablePack())
                        if (PryorsFieldGrid::IsWeapon(Item.Kind))
                            UE_LOG(LogTemp,Display,TEXT("ADMIN_PACK id=%d kind=%d loaded=%d"),Item.Id,int32(Item.Kind),Item.Loaded);
                    Ok=Worn.DisplacedWeaponId!=0;
                }
        }
        if (Op==TEXT("death") && Body && User->HasAuthority() && Body->AdminWeaponSlots)
        {
            World->GetAuthGameMode<APryorsGameMode>()->Eliminate(Body);
            Ok=!Body->AdminWeaponSlots;
            const auto Print=[](const FPryorsFieldItem& Item)
            {
                if (PryorsFieldGrid::IsWeapon(Item.Kind))
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_AFTER id=%d kind=%d loaded=%d"),Item.Id,int32(Item.Kind),Item.Loaded);
            };
            for (const auto& Item:User->EquippedKit()) Print(Item);
            for (const auto& Item:User->SeizablePack()) Print(Item);
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                for (const auto& Item:It->Stock) Print(Item);
            for (const auto& Item:User->EquippedKit()) Ok &= !Item.bAdminSample;
            for (const auto& Item:User->SeizablePack()) Ok &= !Item.bAdminSample;
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                for (const auto& Item:It->Stock) Ok &= !Item.bAdminSample;
        }
        const auto Access=[](APryorsPlayerController& PC,APryorsFieldCache* Bag)
        {
            const int32 Ticket=FPryorsFieldProbeAccess::NextRequest(PC);
            PC.ServerFieldAccess(Ticket,uint8(PryorsFieldInventoryUI::EMode::Loot),Bag);
            return Ticket;
        };
        if (Op==TEXT("after")) Ok=Body && !Body->Out() && !Body->AdminWeaponSlots;
        if (Op==TEXT("observe")) Ok=Craft!=nullptr;
        if (Op==TEXT("plain") && Body && User->HasAuthority() && !User->AdminMode())
        {
            FPryorsFieldItem Copy;
            FPryorsFieldProbeAccess::EnsureField(*User,*Body);
            Copy.Kind=PryorsFieldGrid::WeaponBase;
            Copy.Id=World->GetAuthGameMode<APryorsGameMode>()->AllocateFieldItem();
            Copy.bAdminSample=Copy.bPersonal=true;
            Copy.Level=2;
            Copy.SampleOwner=User;
            auto* Bag=APryorsFieldCache::Create(*World,APryorsFieldCache::Person,Body->GetActorLocation()-FVector(0,0,70),TEXT("Operator"),{Copy});
            if (Bag)
            {
                const int32 Ticket=Access(*User,Bag);
                User->ServerFieldMove(Ticket,Copy.Id,uint8(PryorsInventory::EZone::Pack),INDEX_NONE);
                User->ServerFieldMove(Ticket,Copy.Id,uint8(PryorsInventory::EZone::Equipment),0);
                Ok=FPryorsFieldProbeAccess::Accessed(*User,Ticket) && Bag->Stock.Num()==1 && !Body->AdminWeaponSlots;
                auto& Pack=FPryorsFieldProbeAccess::Pack(*User);
                FPryorsFieldItem Ordinary;
                Ordinary.Id=World->GetAuthGameMode<APryorsGameMode>()->AllocateFieldItem();
                Ordinary.Kind=Copy.Kind;
                if (Ok && PryorsFieldGrid::Insert(Pack,Ordinary,INDEX_NONE,User->FieldPackCells()))
                {
                    const auto Before=Pack;
                    const int32 Cell=Pack.Last().Cell;
                    User->ServerFieldMove(Ticket,Copy.Id,uint8(PryorsInventory::EZone::Pack),Cell);
                    User->ServerFieldMove(Ticket,Ordinary.Id,uint8(PryorsInventory::EZone::External),Copy.Cell);
                    Ok=Pack==Before && Bag->Stock.Num()==1 && Bag->Stock[0].Id==Copy.Id;
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_SWAP occupied=%d sample=%d retained=%d"),Cell,Copy.Id,int32(Ok));
                }
                else Ok=false;
                User->ServerFieldAccess(Ticket,0,nullptr);
            }
        }
        if (Op==TEXT("deny") && Body && Runner && User!=&Controller && User->HasAuthority())
        {
            const auto* Sample=User->EquippedKit().FindByPredicate([](const FPryorsFieldItem& Item){return Item.bAdminSample;});
            if (Sample)
            {
                const int32 Id=Sample->Id,Cell=Sample->Cell;
                auto* Bag=APryorsFieldCache::Create(*World,APryorsFieldCache::Person,Body->GetActorLocation()-FVector(0,0,70),TEXT("Operator"),{});
                if (Bag)
                {
                    Runner->TeleportTo(Body->GetActorLocation()+FVector(100,0,0),FRotator::ZeroRotator);
                    const int32 Request=Access(*User,Bag);
                    User->ServerFieldMove(Request,Id,uint8(PryorsInventory::EZone::External),INDEX_NONE);
                    User->ServerFieldAccess(Request,0,nullptr);
                    const int32 Other=Access(Controller,Bag);
                    Controller.ServerFieldMove(Other,Id,uint8(PryorsInventory::EZone::Equipment),Cell);
                    Controller.ServerFieldMove(Other,Id,uint8(PryorsInventory::EZone::Pack),INDEX_NONE);
                    Ok=Bag->Stock.Num()==1 && Bag->Stock[0].Id==Id && PryorsFieldGrid::FencePrice(Bag->Stock[0])<=0;
                    Controller.ServerFieldAccess(Other,0,nullptr);
                    User->ServerFieldMove(Access(*User,Bag),Id,uint8(PryorsInventory::EZone::Equipment),Cell);
                    User->ServerFieldAccess(Request+1,0,nullptr);
                    Ok &= Bag->Stock.IsEmpty() && Body->AdminWeaponSlots!=0;
                }
            }
        }
        if (Local && Body && User->AdminMode() && Op.IsNumeric())
        {
            const int32 Index=FCString::Atoi(*Op);
            auto& Menu=User->AdminMenu();
            Menu.SetOpen(*User,true);
            Ok=Menu.Find(FPryorsAdminMenu::TestAction,Index);
            if (Ok) Menu.Input(*User,EKeys::Enter,IE_Pressed);
            UE_LOG(LogTemp,Display,TEXT("ADMIN_HOME action=%d status=%s night=%d vacant=%d choice=%d"),Index,*Menu.Status,
                int32(PryorsNeighbourhood::IsNight(*World)),int32(PryorsNeighbourhood::Vacant(PryorsNeighbourhood::ResidentIndex())),PryorsNeighbourhood::ResidenceChoice());
        }
        UE_LOG(LogTemp,Display,TEXT("ADMIN_LIFE op=%s ok=%d admin=%d pilot=%d height=%.1f body=%d slots=%d level=%d ammo=%d dead=%d"),*Parts[2],int32(Ok),
            int32(Controller.AdminMode()),int32(Craft && Craft==User->GetPawn()),Craft ? double(Craft->GetActorLocation().Z) : -99999.,
            int32(Body!=nullptr),Body ? int32(Body->AdminWeaponSlots) : -1,Body ? int32(Body->WeaponLevel()) : -1,Body ? Body->Ammo() : -1,Body ? int32(Body->Out()) : -1);
        return;
    }
#endif
    if (!Runner) return;
    if (Verb==TEXT("adminMap") && World->GetNetMode()==NM_Standalone && Controller.IsLocalController() &&
        Controller.AdminMode() && Parts.Num()==4 && FParse::Param(FCommandLine::Get(),TEXT("PryorsAdminMapTest")))
    {
        const int32 Design=FCString::Atoi(*Parts[2]);
        const int32 Level=Design==0 ? 2 : 0;
        const int32 Seq=FCString::Atoi(*Parts[0]);
        if (Design!=0 && !WeaponDesigns::IsTrial(Design)) { State(Controller,*Runner,Seq,false); return; }
        auto& Menu=Controller.AdminMenu();
        const auto Tap=[&](const FKey& Key)
        {
            SendKey(Controller,*Client->Viewport,Key,true);
            SendKey(Controller,*Client->Viewport,Key,false);
        };
        bool Ok=false;
        if (Parts[3]==TEXT("equip") || Parts[3]==TEXT("show"))
        {
            if (!Menu.bOpen) Tap(EKeys::K);
            Ok=Menu.bOpen && Menu.Find(FPryorsAdminMenu::WeaponDesign,Design|(PryorsFieldGrid::LowestRarity(Design)<<8)|(Level<<16));
            if (Ok && Parts[3]==TEXT("equip"))
            {
                Tap(EKeys::Enter);
                if (Menu.bOpen) Tap(EKeys::K);
                Ok=Runner->DesignIndex()==Design && Runner->WeaponLevel()==Level && !Runner->bHolstered;
            }
        }
        else if (Parts[3]==TEXT("home") || Parts[3]==TEXT("city") || Parts[3]==TEXT("lab"))
        {
            const TCHAR* URL=Parts[3]==TEXT("home") ? TEXT("/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode?Admin") :
                Parts[3]==TEXT("city") ? TEXT("/Game/Pryors/Maps/PortoGaia?Profile=1?Admin") :
                TEXT("/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit");
            Controller.ClientTravel(URL,TRAVEL_Absolute);
            Ok=true;
        }
        else if (Parts[3]==TEXT("clean"))
        {
            Ok=Controller.FieldReady() && !Runner->AdminWeaponSlots &&
                !FPryorsFieldProbeAccess::Equipment(Controller).ContainsByPredicate([](const FPryorsFieldItem& Item){return Item.bAdminSample;}) &&
                !FPryorsFieldProbeAccess::Pack(Controller).ContainsByPredicate([](const FPryorsFieldItem& Item){return Item.bAdminSample;});
            UE_LOG(LogTemp,Display,TEXT("ADMIN_CLEAN map=%s"),*World->GetMapName());
        }
        else if (Parts[3]==TEXT("toggle"))
        {
            const bool Before=Runner->bHolstered;
            Runner->SelectDesign(Design,true);
            Ok=Before!=Runner->bHolstered;
        }
        else if (Parts[3]==TEXT("drop"))
        {
            const auto* Worn=FPryorsFieldProbeAccess::Equipment(Controller).FindByPredicate(
                [Design](const FPryorsFieldItem& Item){return Item.Kind==PryorsFieldGrid::WeaponBase+Design && Item.bAdminSample;});
            if (Worn)
            {
                const int32 Id=Worn->Id,Slot=Worn->Cell,Loaded=Runner->Ammo();
                auto* Bag=APryorsFieldCache::Create(*World,APryorsFieldCache::Person,
                    Runner->GetActorLocation()+Runner->GetActorForwardVector()*85-FVector(0,0,70),TEXT("Operator"),{});
                if (Bag)
                {
                    const int32 Request=FPryorsFieldProbeAccess::OpenLoot(Controller,Bag);
                    Controller.ServerFieldMove(Request,Id,uint8(PryorsInventory::EZone::External),INDEX_NONE);
                    Ok=Bag->Stock.ContainsByPredicate([Id](const FPryorsFieldItem& Item){return Item.Id==Id && Item.bAdminSample;});
                    Controller.ServerFieldMove(Request,Id,uint8(PryorsInventory::EZone::Equipment),Slot);
                    Ok=Ok && Bag->Stock.IsEmpty() && Runner->DesignIndex()==Design && Runner->WeaponLevel()==Level && Runner->Ammo()==Loaded;
                    Controller.CloseFieldInventory();
                }
            }
        }
        else if (Parts[3]==TEXT("check"))
        {
            for (auto* Part:TInlineComponentArray<UStaticMeshComponent*>(Runner))
                if (Part->GetFName()==TEXT("ShipyardRemote") && Part->GetStaticMesh())
                {
                    const FString Mesh=Part->GetStaticMesh()->GetPathName();
                    Ok=Part->IsVisible() && !Runner->bHolstered && Runner->DesignIndex()==Design && Runner->WeaponLevel()==Level &&
                        Mesh.StartsWith(WeaponDesigns::Designs[Design].MeshPath()+FString::Printf(TEXT("_L%d."),Level));
                    UE_LOG(LogTemp,Display,TEXT("ADMIN_MAP model=%d level=%d mesh=%s"),Design,Level,*Mesh);
                }
        }
        State(Controller,*Runner,Seq,Ok);
        return;
    }
    if (World->GetNetMode()!=NM_Standalone)
    {
        if (!Controller.IsLocalController() || !FParse::Param(FCommandLine::Get(),TEXT("CalderaTest")) ||
            !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
        FString BindAddress;
        if (World->GetNetMode()==NM_ListenServer)
        {
            if (!FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),BindAddress) ||
                BindAddress!=TEXT("127.0.0.1")) return;
        }
        else if (World->GetNetMode()!=NM_Client || World->URL.Host!=TEXT("127.0.0.1")) return;
        if (Verb==TEXT("adminRoom") && Parts.Num()==3 && FParse::Param(FCommandLine::Get(),TEXT("PryorsAdminMapTest")))
        {
            constexpr int32 Model=0;
            const int32 Index=Model|(PryorsFieldGrid::LowestRarity(Model)<<8)|(2<<16);
            if (Parts[2]==TEXT("request") && World->GetNetMode()==NM_Client)
            {
                if (Controller.AdminMode())
                {
                    auto& Menu=Controller.AdminMenu();
                    Menu.SetOpen(Controller,true);
                    if (Menu.Find(FPryorsAdminMenu::WeaponDesign,Index)) Menu.Input(Controller,EKeys::Enter,IE_Pressed);
                    Menu.SetOpen(Controller,false);
                }
                else Controller.ServerAdminItem(FPryorsAdminMenu::WeaponDesign,Index,{},TEXT("MK4-A"),false);
                UE_LOG(LogTemp,Display,TEXT("ADMIN_REQUEST admin=%d"),int32(Controller.AdminMode()));
            }
            if (Parts[2]==TEXT("observe") && Controller.HasAuthority())
                for (TActorIterator<APryorsCharacter> It(World);It;++It)
                {
                    const auto* Other=Cast<APryorsPlayerController>(It->GetController());
                    if (!Other || Other==&Controller) continue;
                    for (auto* Part:TInlineComponentArray<UStaticMeshComponent*>(*It))
                        if (Part->GetFName()==TEXT("ShipyardRemote"))
                            UE_LOG(LogTemp,Display,TEXT("ADMIN_OBSERVE admin=%d design=%d level=%d visible=%d mesh=%s"),
                                int32(Other->AdminMode()),It->DesignIndex(),int32(It->WeaponLevel()),int32(Part->IsVisible()),
                                *GetPathNameSafe(Part->GetStaticMesh()));
                }
            return;
        }
        if (Verb==TEXT("flightEquip") && Controller.HasAuthority() && FParse::Param(FCommandLine::Get(),TEXT("GrenadePathTest")))
        {
            for (TActorIterator<APryorsPlayerController> It(World);It;++It)
            {
                auto* Remote=Cast<APryorsCharacter>(It->GetPawn());
                if (It->IsLocalController() || !Remote) continue;
                FPryorsFieldProbeAccess::EnsureField(**It,*Remote);
                auto& RemotePack=FPryorsFieldProbeAccess::Pack(**It);
                constexpr uint8 SmokeKind=PryorsFieldGrid::UtilityBase+Caldera::Mist;
                if (!PryorsFieldGrid::Units(RemotePack,SmokeKind))
                    PryorsFieldGrid::AddUnits(RemotePack,SmokeKind,5,false,[World]{return World->GetAuthGameMode<APryorsGameMode>()->AllocateFieldItem();});
                It->ServerFieldAccess(0,uint8(EMode::Player),nullptr);
                Remote->ServerUtility(Caldera::Mist+1);
                It->ServerFieldAccess(0,0,nullptr);
                UE_LOG(LogTemp,Display,TEXT("FlightEquip slot=%d left=%d admin=%d ready=%d"),int(Remote->Utility),int(Remote->LeftHold()),int(It->AdminMode()),int(It->FieldReady()));
            }
            return;
        }
        if (Verb==TEXT("flightKey") && Parts.Num()==4 && World->GetNetMode()==NM_Client)
        {
            if (Parts[2]==TEXT("N") || Parts[2]==TEXT("throw"))
                SendKey(Controller,*Client->Viewport,Parts[2]==TEXT("N") ? EKeys::N : EKeys::LeftMouseButton,Parts[3]==TEXT("on"));
            return;
        }
        if (Verb==TEXT("strafeTest") && Parts.Num()==4 && World->GetNetMode()==NM_Client)
        {
            const FKey Direction=Parts[2]==TEXT("A") ? EKeys::A : Parts[2]==TEXT("D") ? EKeys::D : EKeys::S;
            if ((Parts[2]==TEXT("S") || Direction!=EKeys::S) && (Parts[3]==TEXT("on") || Parts[3]==TEXT("off")))
                SendKey(Controller,*Client->Viewport,Direction,Parts[3]==TEXT("on"));
            return;
        }
        if (Verb==TEXT("observe"))
        {
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
            {
                if (*It==Runner || It->IsBot() || !It->GetPlayerState()) continue;
                const auto* Mesh=It->GetMesh();
                const FVector Hand=Mesh->GetSocketTransform(TEXT("hand_r"),RTS_Component).GetLocation()-
                    Mesh->GetSocketTransform(TEXT("upperarm_r"),RTS_Component).GetLocation();
                UE_LOG(LogTemp,Display,TEXT("GRENADE_OBS seq=%s slot=%d aim=%d hold=%d winding=%d cast=%.3f speed=%.1f hand=%s"),
                    *Parts[0],int(It->Utility),int(It->PreparingThrow()),int(It->HoldingThrow()),int(It->WindingUp()),It->ThrowAt,
                    It->GetVelocity().Size2D(),*Hand.ToString());
            }
            return;
        }
        const bool bReloadLoadout=Verb==TEXT("reloadModel") && World->GetNetMode()==NM_ListenServer &&
            FParse::Param(FCommandLine::Get(),TEXT("PryorsReloadAudioProbe"));
        if (!Controller.HasAuthority() || (!bReloadLoadout && Verb!=TEXT("state") && Verb!=TEXT("supply") &&
            Verb!=TEXT("utilities") && Verb!=TEXT("key"))) return;
    }
    if (!Controller.HasAuthority()) return;
    #include "PryorsWeaponTrials.inl"
    bool bOk=false;
    if (Verb==TEXT("state") && Parts.Num()==2) bOk=true;
    else if (Verb==TEXT("hudknock") && Parts.Num()==2 && World->GetNetMode()==NM_Standalone &&
        Controller.FieldReady() && Runner->OnFootNow())
    {
        const auto Before=FPryorsFieldProbeAccess::Keys(Controller);
        World->GetAuthGameMode<APryorsGameMode>()->Fall(Runner);
        bOk=Runner->Downed() && Controller.FieldReady() && !Before.IsEmpty() &&
            Before==FPryorsFieldProbeAccess::Keys(Controller);
    }
    else if (Verb==TEXT("bankcontainers") && Parts.Num()==3 && World->GetNetMode()==NM_Standalone &&
        World->GetMapName().EndsWith(TEXT("TestZone")) && Controller.FieldReady())
    {
        using namespace PryorsFieldGrid;
        auto& Grid=FPryorsFieldProbeAccess::Pack(Controller);
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        const bool bCollection=Parts[2]==TEXT("collection");
        const bool bBullion=bCollection || Parts[2]==TEXT("bullion");
        if ((bBullion || Parts[2]==TEXT("seed")) && Game && !Controller.FieldOpen())
        {
            Grid.Reset();
            for (int32 N=0;N<6;++N)
            {
                FPryorsFieldItem Entry{Game->AllocateFieldItem(),uint8(BankFirst+N),uint8(N),false};
                Entry.EnclosedCash=1200+N*200;
                Grid.Add(Entry);
            }
            bOk=true;
            if (bBullion)
            {
                bOk=Insert(Grid,{Game->AllocateFieldItem(),GoldBar,0,false},6,Controller.FieldPackCells()) &&
                    Insert(Grid,{Game->AllocateFieldItem(),SilverBar,0,false},8,Controller.FieldPackCells());
            }
            if (bCollection)
            {
                constexpr int32 Cells[]={12,13,14,15,10,18,19,20,22,23,24,25,26,27,28,29,30,32,34,42,44,46};
                static_assert(UE_ARRAY_COUNT(Cells)==UE_ARRAY_COUNT(BankKinds));
                for (int32 N=0;N<int32(UE_ARRAY_COUNT(Cells));++N)
                    bOk&=Insert(Grid,{Game->AllocateFieldItem(),BankKinds[N],0,false},Cells[N],Controller.FieldPackCells());
                bOk&=Grid.Num()==30;
            }
        }
        else if (Parts[2]==TEXT("checkcollection") && Controller.FieldOpen())
        {
            const auto View=Controller.FieldView();
            bOk=Grid.Num()==30 && View.Pack.Num()==30;
            int32 Occupied=0;
            for (const auto& Entry : Grid)
            {
                const auto* Tile=View.Pack.FindByPredicate([&Entry](const auto& It){return It.Id==Entry.Id;});
                const FString Asset=FString::Printf(TEXT("T_Field_%d"),int32(Entry.Kind));
                bOk&=Tile && Tile->Icon && Tile->Icon->GetName()==Asset && !Tile->Name.IsEmpty();
                if (Tile) Occupied+=Tile->Width*Tile->Height;
                UE_LOG(LogTemp,Display,TEXT("BANK_ART cell=%d kind=%d icon=%s"),int32(Entry.Cell),int32(Entry.Kind),
                    Tile ? *GetNameSafe(Tile->Icon) : TEXT("missing"));
            }
            bOk&=Occupied==PackLimit;
        }
        else
        {
            const int32 Opened=FCString::Atoi(*Parts[2]);
            const int32 Balance=Units(Grid,Cash);
            int32 Remaining=0;
            for (const auto& Entry : Grid) if (IsBankContainer(Entry.Kind)) ++Remaining;
            bOk=Opened>=0 && Opened<=6 && Remaining==6-Opened && Balance==Opened*(1100+100*Opened);
            UE_LOG(LogTemp,Display,TEXT("BANK_OPEN opened=%d remaining=%d cash=%d"),Opened,Remaining,Balance);
        }
    }
    else if (Verb==TEXT("reloadModel") && Parts.Num()==3 && World->GetNetMode()==NM_ListenServer)
    {
        const int32 Model=FCString::Atoi(*Parts[2]);
        // A trial is put straight in the hand: its own way in, K, only exists alone.
        if (Model==0 || Model==1 || Model==3 || Model==4 || Model==5 || WeaponDesigns::IsTrial(Model))
        {
            Runner->bCompact=WeaponDesigns::IsPistol(Model);
            (Runner->bCompact ? Runner->SidearmDesign : Runner->PrimaryDesign)=uint8(Model);
            (Runner->bCompact ? Runner->SpareCharge : Runner->Charge)=Runner->Capacity();
            Runner->ForceNetUpdate();
            bOk=Runner->DesignIndex()==Model;
        }
    }
    else if (Verb==TEXT("fence") && Parts.Num()==3 && Controller.FieldReady() && World->GetMapName().EndsWith(TEXT("TestZone")))
    {
        using namespace PryorsFieldGrid;
        static int32 Expected=0;
        const auto* Post=PryorsPracticeCargo::Find(World);
        if (Parts[2]==TEXT("setup"))
        {
            bOk=Post && !Post->Payment && Runner->TeleportTo(FPryorsBlock::Origin+PryorsAlpha::SalePoints[0]+FVector(0,0,100),FRotator(0,180,0));
            Controller.SetControlRotation(FRotator(-7,180,0));
            for (int32 K=1;K<256;++K)
            {
                // Trial weapons and practice keys are never sold.
                if (!Valid(uint8(K)) || K==Cash || IsTrialWeapon(uint8(K)) || IsPracticeKey(uint8(K))) continue;
                FPryorsFieldItem Sample{1,uint8(K),HotbarCell,true};
                if (FencePrice(Sample,0)<=0 || FencePrice(Sample,0,2)!=0)
                {
                    UE_LOG(LogTemp,Error,TEXT("FENCE invalid price kind=%d"),K);
                    bOk=false;
                }
            }
            auto& Gear=FPryorsFieldProbeAccess::Equipment(Controller);
            auto& Pouch=FPryorsFieldProbeAccess::Pouch(Controller);
            if (!Controller.FieldPouchSpaces()) Gear.Add({950201,PouchBase,PouchMount});
            Pouch.Add({950202,AmmoBase,0});
            Pouch.Last().Count=7;
            Expected=0;
            for (const auto& Entry : Controller.FenceStock()) Expected+=FencePrice(Entry,0);
        }
        else if (Parts[2]==TEXT("stack") || Parts[2]==TEXT("unit"))
        {
            const auto View=Controller.FieldView();
            const int32 Count=Parts[2]==TEXT("stack") ? 7 : 1;
            bOk=View.Mode==EMode::Fence && View.External.Num()==1 && View.External[0].Id==950202 &&
                View.External[0].Cell==0 && View.External[0].Count==Count;
        }
        else if (Parts[2]==TEXT("all"))
        {
            const auto View=Controller.FieldView();
            bOk=View.Mode==EMode::Fence && View.FenceQuote==Expected && !View.bFenceCanAdd && Expected>0;
            UE_LOG(LogTemp,Display,TEXT("FENCE quote=%d expected=%d"),View.FenceQuote,Expected);
        }
        else if (Parts[2]==TEXT("sold"))
        {
            bOk=Post && Expected>0 && Post->Payment==Expected && Controller.SaleStart<0 &&
                Controller.FenceStock().IsEmpty() && !Controller.Wallet.Carry && !Runner->PlateVest &&
                !FPryorsFieldProbeAccess::Keys(Controller).ContainsByPredicate([](int32 Key){return Key!=0;});
            UE_LOG(LogTemp,Display,TEXT("FENCE payment=%d left=%d"),Post ? Post->Payment : -1,Controller.FenceStock().Num());
        }
        else if (Parts[2]==TEXT("approach"))
        {
            bOk=Post && Post->Payment>10000 && Runner->TeleportTo(
                FPryorsBlock::Origin+PryorsPracticeCargo::BuyerPoint+FVector(145,0,100),FRotator(0,180,0));
        }
        else if (Parts[2]==TEXT("held") || Parts[2]==TEXT("released"))
        {
            const int32 Paid=FMath::Min(Expected,40000);
            bOk=Post && Expected>30000 && Post->Payment==Expected-Paid &&
                Controller.bHoldingLoot==(Parts[2]==TEXT("held"));
            UE_LOG(LogTemp,Display,TEXT("FENCE held=%d paid=%d expected=%d"),
                int32(Controller.bHoldingLoot),Post ? Expected-Post->Payment : -1,Paid);
        }
        else if (Parts[2]==TEXT("burst") && Post && Post->Payment>0)
        {
            const int32 Before=Post->Payment, Held=Controller.PocketCash();
            for (int32 I=0;I<16;++I) PryorsPracticeCargo::TryUse(Controller,*Runner);
            const int32 Taken=FMath::Min(10000,Before);
            bOk=Post->Payment==Before-Taken && Controller.PocketCash()==Held+Taken;
            UE_LOG(LogTemp,Display,TEXT("FENCE burst before=%d remaining=%d received=%d"),
                Before,Post->Payment,Controller.PocketCash()-Held);
        }
    }
    else if (Verb==TEXT("toggledelete") && Parts.Num()==2)
        bOk=Runner->AdjustMatchSetting(EPryorsSetting::ConfirmDelete,1);
    else if (Verb==TEXT("unbound") && Parts.Num()==3)
    {
        const int32 Id=FCString::Atoi(*Parts[2]);
        const auto View=Controller.FieldView();
        const auto Same=[Id](const FItem& Entry){return Entry.Id==Id;};
        bOk=Id && !View.Hotbar.ContainsByPredicate(Same) && !View.Equipment.ContainsByPredicate(Same) &&
            !View.Pack.ContainsByPredicate(Same) && !View.Pouch.ContainsByPredicate(Same);
    }
    else if (Verb==TEXT("trialkit") && Parts.Num()==4 && Controller.FieldReady())
    {
        const int32 Kind=FCString::Atoi(*Parts[2]);
        if (!PryorsTrade::FieldSupply(Kind)) return;
        auto& Menu=Controller.AdminMenu();
        auto& Grid=FPryorsFieldProbeAccess::Pack(Controller);
        const int32 Before=PryorsFieldGrid::Units(Grid,uint8(Kind));
        if (Parts[3]==TEXT("grant"))
        {
            Menu.RefreshCatalog();
            const auto* Entry=Menu.Items.FindByPredicate([Kind](const FPryorsAdminMenu::FEntry& Item)
                { return Item.Kind==FPryorsAdminMenu::TradeItem && Item.Index==Kind; });
            if (Entry) Menu.Apply(Controller,*Runner,FPryorsAdminMenu::FEntry(*Entry),false);
            bOk=PryorsFieldGrid::Units(Grid,uint8(Kind))==Before+1;
        }
        else if (Parts[3]==TEXT("use"))
        {
            const auto* Found=Grid.FindByPredicate([Kind](const FPryorsFieldItem& Item){return Item.Kind==Kind;});
            if (Found) { Controller.ServerFieldUse(Found->Id); bOk=true; }
        }
        else if (Parts[3]==TEXT("hit")) { Menu.TakeHit(*Runner); bOk=true; }
        else bOk=Before==FCString::Atoi(*Parts[3]);
    }
    else if (Verb==TEXT("supply") && (Parts.Num()==3 || Parts.Num()==4) && !Controller.Applying && !Controller.FieldOpen())
    {
        using namespace PryorsTrade;
        const int32 Kind=FCString::Atoi(*Parts[2]);
        if (Kind>=RepairKit && Valid(Kind) && Controller.FieldReady())
        {
            SupplyKind=Kind;
            Controller.Wallet.Owned|=(1<<Duffel5)|(1<<Harbor);
            Controller.Wallet.Pack=Duffel5;
            Controller.Wallet.Carry=Unit(Kind)*(Parts.Num()==4 ? FMath::Clamp(FCString::Atoi(*Parts[3]),1,Stack(Kind)) : 1);
            Controller.UpdateMarketVest(*Runner,Harbor,true);
            Controller.FieldTick(*Runner);
            bOk=Controller.Wallet.Check();
        }
    }
    else if (Verb==TEXT("packlimits") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsTrade;
        auto& Menu=Controller.AdminMenu();
        Menu.RefreshCatalog();
        auto& Grid=FPryorsFieldProbeAccess::Pack(Controller);
        bOk=true;
        for (int32 Kind=FirstStock;Kind<Count && bOk;++Kind)
        {
            if (!Valid(Kind)) continue;
            const auto* Entry=Menu.Items.FindByPredicate([Kind](const FPryorsAdminMenu::FEntry& Item)
                { return Item.Kind==FPryorsAdminMenu::TradeItem && Item.Index==Kind; });
            if (!Entry) { bOk=false; break; }
            Controller.Wallet.Carry=0;
            Grid.Reset();
            const int32 LimitInGrid=FMath::Min(Controller.FieldPackCells()/Size[Kind-FirstStock]*Stack(Kind),int32(StockMask(Kind)));
            for (int32 N=1;N<=LimitInGrid+1;++N)
            {
                Menu.Apply(Controller,*Runner,FPryorsAdminMenu::FEntry(*Entry),false);
                const int32 Wanted=FMath::Min(N,LimitInGrid);
                bOk=Controller.Wallet.Carry==Unit(Kind)*Wanted && PryorsFieldGrid::Units(Grid,uint8(Kind))==Wanted &&
                    Grid.Num()==(Wanted+Stack(Kind)-1)/Stack(Kind) &&
                    !Grid.ContainsByPredicate([Kind](const FPryorsFieldItem& Item){return Item.Count>Stack(Kind);});
                if (!bOk) break;
            }
            PryorsCity::FBase Restored;
            bOk&=Restored.Decode(Controller.Wallet.Encode()) && Restored.Carry==Controller.Wallet.Carry;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_PACK_LIMIT kind=%d count=%d cells=%d ok=%d"),
                Kind,Amount(Controller.Wallet.Carry,Kind),PryorsFieldGrid::Used(Grid),int32(bOk));
        }
    }
    else if (Verb==TEXT("grenadelimits") && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto& Menu=Controller.AdminMenu();
        Menu.RefreshCatalog();
        auto& Grid=FPryorsFieldProbeAccess::Pack(Controller);
        auto& Keys=FPryorsFieldProbeAccess::Keys(Controller);
        Controller.Wallet.Carry=0;
        bOk=true;
        const int32 Cells=Controller.FieldPackCells();
        for (const auto Type:Caldera::Active)
        {
            const uint8 Kind=UtilityBase+Type;
            const auto* Entry=Menu.Items.FindByPredicate([Type](const FPryorsAdminMenu::FEntry& Item)
                { return Item.Kind==FPryorsAdminMenu::CalderaUtility && Item.Index==Type; });
            if (!Entry || !Keys.IsValidIndex(2)) { bOk=false; break; }
            Grid.Reset();
            FPryorsFieldItem Starter{World->GetAuthGameMode<APryorsGameMode>()->AllocateFieldItem(),Kind,0,true};
            Starter.Count=4;
            Grid.Add(Starter);
            for (int32 N=5;N<=Cells*5+1 && bOk;++N)
            {
                Menu.Apply(Controller,*Runner,FPryorsAdminMenu::FEntry(*Entry),false);
                const int32 Wanted=FMath::Min(N,Cells*5);
                bOk=Units(Grid,Kind)==Wanted && Grid.Num()==(Wanted+4)/5 &&
                    Grid.Last().Count==(Wanted-1)%5+1;
            }
            if (!bOk) break;
            const int32 Second=Grid[1].Id;
            Keys[2]=Grid[0].Id;
            Grid[0].Cell=HotbarCell;
            for (int32 N=0;N<5;++N) bOk&=Controller.ConsumeFieldSupply(Kind);
            bOk&=Keys[2]==Second && Grid.ContainsByPredicate([Second](const FPryorsFieldItem& Item)
                {return Item.Id==Second && Item.Cell==HotbarCell && Item.Count==5;});
            for (int32 N=5;N<Cells*5;++N) bOk&=Controller.ConsumeFieldSupply(Kind);
            bOk&=Grid.IsEmpty() && !Keys[2] && !Controller.ConsumeFieldSupply(Kind);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_PACK_LIMIT grenade=%d units=%d refill=%d"),int32(Type),Cells*5,int32(bOk));
        }
    }
    else if (Verb==TEXT("stacks") && Parts.Num()==2 && !Controller.Applying && !Controller.FieldOpen())
    {
        using namespace PryorsTrade;
        auto* Box=APryorsFieldCache::Nearby(*Runner);
        if (!Box)
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                if (It->ActorHasTag(TEXT("FieldTestHouse")) && It->CanReach(*Runner)) { Box=*It; break; }
        // Units per stack of one supply, largest first.
        const auto Counts=[](const TArray<FItem>& Items,int32 Kind)
        {
            TArray<int32> Result;
            for (const auto& Item : Items) if (Item.Name==ItemName(Kind)) Result.Add(Item.Count);
            Result.Sort(TGreater<>());
            return Result;
        };
        const auto Expect=[&](const TCHAR* Step,const TArray<int32>& Found,const TArray<int32>& Wanted)
        {
            if (Found==Wanted) return true;
            UE_LOG(LogTemp,Error,TEXT("PRYORS_STACKS %s found=%s"),Step,
                *FString::JoinBy(Found,TEXT(","),[](int32 N){return FString::FromInt(N);}));
            return false;
        };
        if (!Box || !Controller.FieldReady())
            UE_LOG(LogTemp,Error,TEXT("PRYORS_STACKS setup box=%d ready=%d"),int32(Box!=nullptr),int32(Controller.FieldReady()));
        if (Box && Controller.FieldReady())
        {
            Controller.Wallet.Owned|=1<<Duffel5;
            Controller.Wallet.Pack=Duffel5;
            Controller.Wallet.Carry=Unit(Plate)*7+Unit(Syringe)*2+Unit(Cocaine)*10;
            Controller.FieldTick(*Runner);
            const int32 Ticket=FPryorsFieldProbeAccess::NextRequest(Controller);
            Controller.ServerFieldAccess(Ticket,uint8(EMode::Loot),Box);
            Box->RevealAll();
            const auto Stored=[Box](int32 Kind)
            {
                TArray<int32> Result;
                for (const auto& Item : Box->Stock) if (Item.Kind==Kind) Result.Add(Item.Count);
                Result.Sort(TGreater<>());
                return Result;
            };
            const auto Pack=[&](int32 Kind){ return Counts(Controller.FieldView().Pack,Kind); };
            bOk=Expect(TEXT("plates"),Pack(Plate),{5,2}) && Expect(TEXT("syringes"),Pack(Syringe),{1,1}) &&
                Expect(TEXT("cocaine"),Pack(Cocaine),{10});
            const auto Before=Controller.FieldView();
            const auto* Full=Before.Pack.FindByPredicate([](const FItem& Entry){return Entry.Name==ItemName(Plate) && Entry.Count==5;});
            if (!Full) bOk=false;
            else
            {
                Controller.ServerFieldMove(Ticket,Full->Id,uint8(EZone::Hotbar),2);
                const auto Bound=Controller.FieldView();
                bOk&=Expect(TEXT("plates in backpack"),Pack(Plate),{2}) &&
                    Expect(TEXT("plates on hotbar"),Counts(Bound.Hotbar,Plate),{5}) &&
                    Bound.UsedCells+Full->Width*Full->Height==Before.UsedCells && Amount(Controller.Wallet.Carry,Plate)==7;
                auto& Carried=FPryorsFieldProbeAccess::Pack(Controller);
                const auto Saved=Carried;
                const int32 Cells=Controller.FieldPackCells();
                for (int32 I=0;I<Cells;++I)
                    if (!PryorsFieldGrid::Insert(Carried,{900000+I,Plate,0,false},INDEX_NONE,Cells)) break;
                bOk&=Controller.FieldView().UsedCells==Cells;
                Controller.ServerFieldMove(Ticket,Full->Id,uint8(EZone::Hotbar),INDEX_NONE);
                bOk&=Expect(TEXT("full backpack keeps hotbar stack"),Counts(Controller.FieldView().Hotbar,Plate),{5});
                Carried=Saved;
                Controller.ServerFieldMove(Ticket,Full->Id,uint8(EZone::Pack),Full->Cell);
                bOk&=Expect(TEXT("plates returned"),Pack(Plate),{5,2}) && Counts(Controller.FieldView().Hotbar,Plate).IsEmpty();
            }
            const auto Move=[&](int32 Kind,int32 Units)
            {
                const auto View=Controller.FieldView();
                if (const auto* Item=View.Pack.FindByPredicate([&](const FItem& Entry){return Entry.Name==ItemName(Kind) && Entry.Count==Units;}))
                    Controller.ServerFieldMove(Ticket,Item->Id,uint8(EZone::External),INDEX_NONE);
            };
            Move(Plate,2);
            bOk&=Expect(TEXT("stored two"),Stored(Plate),{2}) && Amount(Controller.Wallet.Carry,Plate)==5;
            Move(Plate,5);
            bOk&=Expect(TEXT("stored seven"),Stored(Plate),{5,2}) && !Amount(Controller.Wallet.Carry,Plate) && Pack(Plate).IsEmpty();
            for (const auto Item : TArray<FPryorsFieldItem>(Box->Stock))
                if (Item.Kind==Plate) Controller.ServerFieldMove(Ticket,Item.Id,uint8(EZone::Pack),INDEX_NONE);
            bOk&=Expect(TEXT("taken back"),Pack(Plate),{5,2}) && Stored(Plate).IsEmpty();
            // Dropping one box of pills on another inside the box joins them.
            const auto Loose=Box->Stock.FilterByPredicate([](const FPryorsFieldItem& Item){return Item.Kind==Pills;});
            if (Loose.Num()==2) Controller.ServerFieldMove(Ticket,Loose[0].Id,uint8(EZone::External),Loose[1].Cell);
            bOk&=Expect(TEXT("joined"),Stored(Pills),{2});
            {
                // Stacking into the hotbar: manual merge from backpack (exact and overflow), no auto-stack on loot, and hotbar-to-hotbar merge.
                auto& Carried=FPryorsFieldProbeAccess::Pack(Controller);
                auto& Keys=FPryorsFieldProbeAccess::Keys(Controller);
                const auto SavedPack=Carried;
                const auto SavedKeys=Keys;
                const auto SavedStock=Box->Stock;
                Carried.RemoveAll([](const FPryorsFieldItem& Entry){ return Entry.Kind==Plate || Entry.Kind==Pills; });
                for (int32& Slot : Keys) if (!Carried.ContainsByPredicate([Slot](const FPryorsFieldItem& Entry){ return Entry.Id==Slot; })) Slot=0;
                FPryorsFieldItem HotOne{910001,Plate,PryorsFieldGrid::HotbarCell,false};
                HotOne.Count=1;
                FPryorsFieldItem PackThree{910002,Plate,0,false};
                PackThree.Count=3;
                Carried.Add(HotOne);
                Keys[2]=HotOne.Id;
                PryorsFieldGrid::Insert(Carried,PackThree);
                Controller.ServerFieldMove(Ticket,PackThree.Id,uint8(EZone::Hotbar),2);
                bOk&=Expect(TEXT("hotbar merge 1+3"),Counts(Controller.FieldView().Hotbar,Plate),{4}) &&
                    Expect(TEXT("pack empty after 1+3"),Pack(Plate),{});
                FPryorsFieldItem PackMore{910003,Plate,0,false};
                PackMore.Count=3;
                PryorsFieldGrid::Insert(Carried,PackMore);
                Controller.ServerFieldMove(Ticket,PackMore.Id,uint8(EZone::Hotbar),2);
                bOk&=Expect(TEXT("hotbar merge overflow"),Counts(Controller.FieldView().Hotbar,Plate),{5}) &&
                    Expect(TEXT("pack remainder"),Pack(Plate),{2});
                FPryorsFieldItem HotPills{910004,Pills,PryorsFieldGrid::HotbarCell,false};
                HotPills.Count=1;
                Carried.Add(HotPills);
                Keys[3]=HotPills.Id;
                // Taking into the backpack must NOT auto-stack into the hotbar.
                if (const auto* BoxPills=Box->Stock.FindByPredicate([](const FPryorsFieldItem& Entry){ return Entry.Kind==Pills; }))
                    Controller.ServerFieldMove(Ticket,BoxPills->Id,uint8(EZone::Pack),INDEX_NONE);
                bOk&=Expect(TEXT("no auto-stack to hotbar"),Counts(Controller.FieldView().Hotbar,Pills),{1}) &&
                    Expect(TEXT("loot stays in pack"),Pack(Pills),{2});
                // Manual move from pack onto hotbar merges them.
                if (const auto* PackPills=Carried.FindByPredicate([](const FPryorsFieldItem& Entry){ return Entry.Kind==Pills && Entry.Cell!=PryorsFieldGrid::HotbarCell; }))
                    Controller.ServerFieldMove(Ticket,PackPills->Id,uint8(EZone::Hotbar),3);
                bOk&=Expect(TEXT("manual pack-to-hotbar pills"),Counts(Controller.FieldView().Hotbar,Pills),{3}) &&
                    Expect(TEXT("pack empty after manual merge"),Pack(Pills),{});
                FPryorsFieldItem HotPills2{910005,Pills,PryorsFieldGrid::HotbarCell,false};
                HotPills2.Count=2;
                Carried.Add(HotPills2);
                Keys[5]=HotPills2.Id;
                Controller.ServerFieldMove(Ticket,HotPills2.Id,uint8(EZone::Hotbar),3);
                bOk&=Expect(TEXT("hotbar-to-hotbar merge"),Counts(Controller.FieldView().Hotbar,Pills),{5}) && Keys[5]==0;
                Carried=SavedPack;
                Keys=SavedKeys;
                Box->Stock=SavedStock;
            }
            Controller.ServerFieldAccess(Ticket,0,nullptr);
        }
    }
    else if (Verb==TEXT("cash") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto& FieldPack=FPryorsFieldProbeAccess::Pack(Controller);
        auto* Box=APryorsFieldCache::Nearby(*Runner);
        if (!Box)
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                if (It->ActorHasTag(TEXT("FieldTestHouse")) && It->CanReach(*Runner)) { Box=*It; break; }
        const auto Values=[](const TArray<FPryorsFieldItem>& Items)
        {
            TArray<int32> Result;
            for (const auto& Item : Items) if (Item.Kind==Cash) Result.Add(Item.Count);
            Result.Sort(TGreater<>());
            return Result;
        };
        const auto Check=[](const TCHAR* Step,bool bPass)
        {
            if (!bPass) UE_LOG(LogTemp,Error,TEXT("PRYORS_CASH failed: %s"),Step);
            return bPass;
        };
        bOk=Check(TEXT("tiers"),!CashTier(1) && !CashTier(9999) && CashTier(10000)==1 && CashTier(24999)==1 &&
            CashTier(25000)==2 && CashStack==25000);
        // The grid alone: limit, two stacks, and all or nothing when the backpack is full.
        TArray<FPryorsFieldItem> Grid;
        int32 Next=1;
        const auto NextId=[&Next]{ return Next++; };
        bOk&=Check(TEXT("split"),AddUnits(Grid,Cash,40000,false,NextId) && Values(Grid)==TArray<int32>{25000,15000});
        bOk&=Check(TEXT("full grid"),AddUnits(Grid,Cash,CashStack*Capacity-40000,false,NextId) && Grid.Num()==Capacity &&
            !AddUnits(Grid,Cash,1,false,NextId) && Grid.Num()==Capacity);
        if (Check(TEXT("box"),Box!=nullptr))
        {
            // The administrator menu hands it out, as the player would do.
            auto& Menu=Controller.AdminMenu();
            Menu.RefreshCatalog();
            const auto Give=[&](int32 Amount)
            {
                const auto* Entry=Menu.Items.FindByPredicate([&](const FPryorsAdminMenu::FEntry& Item)
                    { return Item.Kind==FPryorsAdminMenu::CashStack && Item.Index==Amount; });
                if (Entry) Menu.Apply(Controller,*Runner,FPryorsAdminMenu::FEntry(*Entry),false);
            };
            FieldPack.RemoveAll([](const FPryorsFieldItem& Item){return !IsWeapon(Item.Kind);});
            const int32 Loot=Controller.FieldLootValue();
            for (const int32 Amount : {25000,10000,5000}) Give(Amount);
            bOk&=Check(TEXT("menu"),Values(FieldPack)==TArray<int32>{25000,15000} &&
                Controller.FieldLootValue()-Loot==40000);
            const auto Shows=[](int32 Value,const TCHAR* Asset)
            {
                const UTexture2D* Picture=CashPicture(Value);
                return Picture && Picture->GetName()==Asset;
            };
            bOk&=Check(TEXT("pictures"),Shows(5000,TEXT("T_Cash_5k")) && Shows(15000,TEXT("T_Cash_10k")) &&
                Shows(25000,TEXT("T_Cash_25k")));
            const auto Move=[&](TArray<FPryorsFieldItem>& From,int32 Value,EZone Zone,int32 Cell=INDEX_NONE)
            {
                if (const auto* Item=From.FindByPredicate([&](const FPryorsFieldItem& Entry){return Entry.Kind==Cash && Entry.Count==Value;}))
                    Controller.ServerFieldMove(0,Item->Id,uint8(Zone),Cell);
            };
            Controller.ServerFieldAccess(0,uint8(EMode::Loot),Box);
            Box->RevealAll();
            // The house box is full, so make room for the two stacks.
            Box->Stock.SetNum(2);
            Move(FieldPack,15000,EZone::External);
            Move(FieldPack,25000,EZone::External);
            bOk&=Check(TEXT("stored"),Values(Box->Stock)==TArray<int32>{25000,15000} && Values(FieldPack).IsEmpty());
            Give(25000);
            FieldPack.FindByPredicate([](const FPryorsFieldItem& Item){return Item.Kind==Cash;})->Count=20000;
            // Taking 15,000 fills the open stack to the limit and keeps the rest apart.
            Move(Box->Stock,15000,EZone::Pack);
            bOk&=Check(TEXT("joined"),Values(FieldPack)==TArray<int32>{25000,10000} && Values(Box->Stock)==TArray<int32>{25000});
            // Cash takes no hotbar key.
            Move(FieldPack,10000,EZone::Hotbar,2);
            bOk&=Check(TEXT("hotbar"),!AcceptsShortcut(2,Cash) && !AcceptsShortcut(3,Cash) &&
                Values(FieldPack)==TArray<int32>{25000,10000});
            Controller.ServerFieldAccess(0,0,nullptr);
            // One stack per picture for the capture.
            FieldPack.RemoveAll([](const FPryorsFieldItem& Item){return Item.Kind==Cash;});
            for (const int32 Value : {5000,15000,25000})
            {
                FPryorsFieldItem Item{900000+Value,Cash};
                Item.Count=Value;
                Insert(FieldPack,Item);
            }
        }
    }
    else if (Verb==TEXT("start") && Parts.Num()==2 && Controller.FieldReady())
    {
        // Every life: an Epic KA-47 and Legendary PX9-S, both full, with one stack each. Nothing else to shoot with.
        using namespace PryorsFieldGrid;
        const auto& Worn=FPryorsFieldProbeAccess::Equipment(Controller);
        const auto& FieldPack=FPryorsFieldProbeAccess::Pack(Controller);
        bOk=Controller.FieldOwnsDesign(4) && Controller.FieldOwnsDesign(1) && Runner->DesignIndex()==4 &&
            Units(FieldPack,AmmoOf(4))==120 && Units(FieldPack,AmmoOf(1))==60 &&
            Runner->Charge==30 && Runner->SpareCharge==12 &&
            !FieldPack.ContainsByPredicate([](const FPryorsFieldItem& Item){return IsWeapon(Item.Kind);});
        for (const auto& Item : Worn) if (IsWeapon(Item.Kind)) bOk&=Item.Rarity==LowestRarity(Item.Kind-WeaponBase);
    }
    else if (Verb==TEXT("arm") && Parts.Num()==5 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        // arm <design> <rounds inside> <rounds in the backpack>: moves the weapon to its mount as the player does.
        using namespace PryorsFieldGrid;
        const int32 Design=FCString::Atoi(*Parts[2]);
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        auto& FieldPack=FPryorsFieldProbeAccess::Pack(Controller);
        const auto Next=[Game]{return Game->AllocateFieldItem();};
        if (Design>=0 && Design<WeaponDesigns::Count)
        {
            FieldPack.RemoveAll([](const FPryorsFieldItem& Item){return IsAmmo(Item.Kind);});
            Runner->ReloadUntil=Runner->EquipUntil=0;
            const uint8 Kind=uint8(WeaponBase+Design);
            const int32 EquippedPackCells=Controller.FieldPackCells();
            const auto Same=[Kind](const FPryorsFieldItem& Item){return Item.Kind==Kind;};
            if (!Controller.FieldOwnsDesign(uint8(Design)))
            {
                if (!FieldPack.ContainsByPredicate(Same)) Insert(FieldPack,{Next(),Kind,0,true},INDEX_NONE,EquippedPackCells);
                if (const auto* Item=FieldPack.FindByPredicate(Same))
                {
                    Controller.ServerFieldAccess(0,uint8(EMode::Player),nullptr);
                    Controller.ServerFieldMove(0,Item->Id,uint8(EZone::Equipment),INDEX_NONE);
                    Controller.ServerFieldAccess(0,0,nullptr);
                }
            }
            else if (Runner->DesignIndex()!=Design) Runner->SelectDesign(uint8(Design));
            if (const int32 Inside=FCString::Atoi(*Parts[3]); Inside>=0) (Runner->bCompact ? Runner->SpareCharge : Runner->Charge)=Inside;
            const int32 Spare=FCString::Atoi(*Parts[4]);
            bOk=Runner->DesignIndex()==Design && (!Spare || AddUnits(FieldPack,AmmoOf(Design),Spare,false,Next,EquippedPackCells));
        }
    }
    else if (Verb==TEXT("casings") && Parts.Num()==3)
    {
        // Cases of this runner on screen: at least this many, or none for zero.
        const int32 Least=FCString::Atoi(*Parts[2]),Live=PryorsCasings::Count(*Runner);
        bOk=Least ? Live>=Least : !Live;
    }
    else if (Verb==TEXT("evolution") && Parts.Num()==2 && Controller.FieldReady())
    {
        namespace Evo=PryorsEvolution;
        bOk=Controller.AdminMode();
        FJsonObject Snapshot;
        TArray<TSharedPtr<FJsonValue>> Research,Sold,Weapons;
        for (int32 I=0;I<13;++I) Research.Add(MakeShared<FJsonValueNumber>(I%4));
        for (bool Out : {true,false}) Sold.Add(MakeShared<FJsonValueBoolean>(Out));
        for (int32 I=0;I<3;++I)
        {
            auto Gun=MakeShared<FJsonObject>();
            Gun->SetNumberField(TEXT("design"),12);
            Gun->SetNumberField(TEXT("level"),I);
            Gun->SetNumberField(TEXT("loaded"),200-I);
            Gun->SetBoolField(TEXT("carried"),I!=1);
            Weapons.Add(MakeShared<FJsonValueObject>(Gun));
        }
        Snapshot.SetArrayField(TEXT("weaponResearch"),Research);
        Snapshot.SetArrayField(TEXT("mythicSoldOut"),Sold);
        Snapshot.SetArrayField(TEXT("weapons"),Weapons);
        PryorsCity::FBase Storage,Match;
        const auto& Pack=Match.Rooms[PryorsCity::FBase::Backpack];
        bOk=bOk && PryorsOnline::ReadWeapons(Snapshot,Storage,false) && PryorsOnline::ReadWeapons(Snapshot,Match,true) &&
            Storage.Rooms[0].Num()==1 && Storage.Rooms[0][0].Id==2 && Storage.Rooms[0][0].Level==1 &&
            !Evo::InStock(Storage,11) && Evo::InStock(Storage,12) && Storage.WeaponResearch[7]==3 &&
            Match.Rooms[0].IsEmpty() && Pack.Num()==2 && Pack[1].Level==2 && Pack[1].Loaded==198;
        int32 Checked=0;
        for (int32 Model=0;Model<WeaponDesigns::Count && bOk;++Model)
        {
            FPryorsFieldProbeAccess::Pack(Controller).RemoveAll([](const FPryorsFieldItem& Entry)
                { return Entry.bPersonal && PryorsFieldGrid::IsWeapon(Entry.Kind); });
            PryorsCity::FBase Home;
            Home.House=1;
            Home.Credits=1000000;
            bOk=Evo::Buy(Home,Model,0);
            for (int32 Level=0;Level<3 && bOk;++Level)
            {
                if (Level) bOk=Evo::Research(Home,Model,Level) && Evo::Upgrade(Home,0,0,Level);
                PryorsCity::FBase Saved;
                bOk=bOk && Saved.Decode(Home.Encode()) && Saved.Rooms[0].Num()==1 &&
                    Saved.Rooms[0][0].Level==Level && Evo::Known(Saved,Model)==Level+1;
                if (Model>=11) bOk=bOk && !Evo::InStock(Saved,Model);
                bOk=bOk && Controller.EquipTestZoneItem(*Runner,Model,PryorsFieldGrid::LowestRarity(Model),Level) &&
                    Runner->DesignIndex()==Model && Runner->WeaponLevel()==Level &&
                    Runner->Capacity()==PryorsFps::Magazine(Model,Level);
                if (bOk) ++Checked;
                else UE_LOG(LogTemp,Error,TEXT("Evolution failed model=%d level=%d"),Model,Level);
            }
        }
        UE_LOG(LogTemp,Display,TEXT("Evolution checked %d firearm configurations"),Checked);
    }
    else if (Verb==TEXT("shop") && Parts.Num()==2)
    {
        // The TestZone shop: the fixed grade of every weapon, then one purchase of each calibre and of each grenade.
        // The page is left open in the ammunition section.
        using namespace PryorsFieldGrid;
        auto* State=World->GetGameState<APryorsGameState>();
        if (State && State->Block)
        {
            auto& Shop=State->Block->Shop;
            auto& FieldPack=FPryorsFieldProbeAccess::Pack(Controller);
            Shop.SetView(Controller,FPryorsBlockShop::EView::Shop);
            bOk=Shop.SellsRarities();
            const int32 First=Runner->DesignIndex();
            const auto Buy=[&](int32 Design,uint8 Rarity)
            {
                Shop.Row=Design;
                Shop.Input(Controller,EKeys::Enter);
                return Runner->DesignIndex()==Design && Controller.EquippedKit().ContainsByPredicate([&](const FPryorsFieldItem& Item)
                    { return Item.Kind==WeaponBase+Design && Item.Rarity==ClampRarity(Design,Rarity); });
            };
            for (int32 Design=0;Design<WeaponDesigns::StandardCount && bOk;++Design)
            {
                for (uint8 Grade : Ranks)
                    if (bOk && AllowsRarity(Design,Grade)) bOk&=Buy(Design,Grade);
                bOk&=Shop.RarityOf(Design)==LowestRarity(Design);
            }
            bOk&=Buy(First,LowestRarity(First));
            // The section steps below need room, whatever the nine weapons left behind.
            FieldPack.RemoveAll([](const FPryorsFieldItem& Item){ return IsWeapon(Item.Kind) || IsUtility(Item.Kind); });
            bOk&=Shop.Input(Controller,EKeys::Tab) && Shop.SellsAmmo();
            for (int32 I=0;I<AmmoCount && bOk;++I)
            {
                const uint8 Kind=uint8(AmmoBase+I);
                const int32 Before=Units(FieldPack,Kind);
                Shop.Row=I;
                Shop.Input(Controller,EKeys::Enter);
                bOk&=Units(FieldPack,Kind)==Before+BoxUnits(Kind);
            }
            bOk&=Shop.Input(Controller,EKeys::Tab) && Shop.SellsGrenades();
            for (int32 I=0;I<UE_ARRAY_COUNT(Caldera::Active) && bOk;++I)
            {
                const uint8 Kind=uint8(UtilityBase+Caldera::Active[I]);
                const int32 Before=Units(FieldPack,Kind);
                Shop.Row=I;
                Shop.Input(Controller,EKeys::Enter);
                bOk&=Units(FieldPack,Kind)==Before+StackLimit(Kind);
            }
            bOk&=Shop.Input(Controller,EKeys::Tab) && Shop.SellsRarities() && Shop.Input(Controller,EKeys::Tab) && Shop.SellsAmmo();
            Shop.Row=RifleAmmo;
        }
    }
    else if (Verb==TEXT("supplycards") && Parts.Num()==2 && !Controller.FieldOpen())
    {
        using namespace PryorsTrade;
        const struct { int32 Id; const TCHAR* Asset; } Cards[]={
            {RepairKit,TEXT("T_Supply_RepairKit_Card")},{MedicKit,TEXT("T_Supply_MedicKit_Card")},
            {Cocaine,TEXT("T_Supply_Cocaine_Card")},{Plate,TEXT("T_Supply_ArmorPlate_Card")},
            {Syringe,TEXT("T_Supply_Syringe_Card")},{Pills,TEXT("T_Supply_Pills_Card")}};
        bOk=PryorsFieldGrid::Describe(Syringe).Rarity==PryorsFieldGrid::Legendary &&
            PryorsFieldGrid::StackLimit(Pills)==6;
        for (const auto& Entry : Cards)
        {
            UTexture* Card=nullptr;
            bOk&=PryorsStudio::Photo(PryorsStudio::Gear(Entry.Id),Card)==PryorsStudio::EState::Ready &&
                Card && Card->GetName()==Entry.Asset;
        }
    }
    else if (Verb==TEXT("mountswap") && Parts.Num()>=3 && Controller.HasAuthority() && Controller.FieldReady())
    {
        using namespace PryorsFieldGrid;
        APryorsFieldCache* Box=nullptr;
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
            if (It->ActorHasTag(TEXT("FieldTestHouse")) && It->CanReach(*Runner)) { Box=*It; break; }
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        auto& Gear=FPryorsFieldProbeAccess::Equipment(Controller);
        auto& Keys=FPryorsFieldProbeAccess::Keys(Controller);
        if (Box && Keys.Num()>=2)
        {
            if (Parts[2]==TEXT("reopen"))
            {
                FPryorsFieldProbeAccess::OpenLoot(Controller,Box);
                bOk=Controller.FieldOpen();
            }
            else if (Parts[2]==TEXT("setup"))
            {
                Controller.Wallet.Carry=0;
                Pack.Reset();
                for (int32 I=0;I<Controller.FieldPackCells();++I) Pack.Add({930000+I,Silk,uint8(I),false});
                Gear.RemoveAll([](const FPryorsFieldItem& P){return P.Cell==1;});
                Keys[1]=0;
                Runner->Charge=3;
                Box->Stock={{940001,WeaponBase+2,0,false},{940002,WeaponBase+1,2,false}};
                Box->Stock[0].Loaded=2;
                Box->Stock[0].Rarity=Epic;
                Box->Stock[1].Loaded=4;
                // Keep the local source and the authority request in sync across frames.
                const int32 Ticket=FPryorsFieldProbeAccess::OpenLoot(Controller,Box);
                Box->RevealAll();
                Controller.FieldTick(*Runner);
                const auto Before=Box->Stock;
                Controller.ServerFieldMove(Ticket-1,940001,uint8(EZone::Equipment),0);
                Controller.ServerFieldMove(Ticket,940001,uint8(EZone::Equipment),1);
                Controller.ServerFieldMove(Ticket,940002,uint8(EZone::Equipment),0);
                bOk=Before==Box->Stock && Pack.Num()==Controller.FieldPackCells() && Controller.FieldOpen();
            }
            else
            {
                const bool Both=Parts[2]==TEXT("both");
                const auto Find=[](const TArray<FPryorsFieldItem>& Items,int32 Id)
                {
                    return Items.FindByPredicate([Id](const FPryorsFieldItem& Entry){return Entry.Id==Id;});
                };
                const int32 Original=FCString::Atoi(*Parts.Last());
                const auto* Rifle=Find(Gear,940001);
                const auto* Pistol=Find(Gear,940002);
                const auto* Old=Find(Box->Stock,Original);
                bOk=Pack.Num()==Controller.FieldPackCells() && Box->Stock.Num()==(Both ? 1 : 2) &&
                    Old && Old->Cell==0 && Old->Loaded==3 && !Old->bPersonal && !Find(Gear,Original) &&
                    Rifle && Rifle->Cell==0 && Rifle->Loaded==2 && Rifle->Rarity==Epic && Keys[0]==940001 &&
                    !Find(Box->Stock,940001) && Runner->Charge==2 &&
                    (Both ? Pistol && Pistol->Cell==1 && Runner->SpareCharge==4 && Keys[1]==940002 :
                        !Pistol && Find(Box->Stock,940002));
            }
        }
    }
    else if (Verb==TEXT("reveal") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        // Three reels across two rows. Use normal server access without skipping the search.
        using namespace PryorsFieldGrid;
        const FVector At=Runner->GetActorLocation()+Runner->GetActorForwardVector()*100.-FVector(0,0,45);
        if (auto* Box=APryorsFieldCache::Create(*World,APryorsFieldCache::Crate,At,TEXT("Crate"),
            {{950001,PryorsTrade::MedicKit,0},{950002,PryorsTrade::Pills,2},{950003,Watch,Columns}}))
        {
            Box->SetFurnitureState(1);
            const int32 Ticket=FPryorsFieldProbeAccess::OpenLoot(Controller,Box);
            Controller.ServerFieldMove(Ticket,950001,uint8(EZone::Pack),INDEX_NONE);
            bOk=Controller.FieldOpen() && Box->Stock.Num()==3 && Box->IsHidden(950001);
        }
    }
    else if (Verb==TEXT("fieldbox") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        // Keep the transfer test independent of the retired Bay balcony coordinates.
        for (TActorIterator<APryorsFieldCache> It(Runner->GetWorld());It;++It)
        {
            if (!It->ActorHasTag(TEXT("FieldTestHouse"))) continue;
            // Aim with the displayed camera, including the third-person shoulder offset.
            const FPryorsInteractionRay Ray(*Runner);
            const FVector Here=Runner->GetActorLocation();
            const double Depth=FVector::DotProduct(Here-Ray.Origin,Ray.Direction);
            for (double Ahead : {115.,85.,55.})
            {
                const FVector Centre=Ray.Origin+Ray.Direction*(Depth+Ahead);
                const FVector Offset=It->GetRootComponent()->Bounds.Origin-It->GetActorLocation();
                It->SetActorLocation(Centre-Offset,false,nullptr,ETeleportType::TeleportPhysics);
                bOk=It->CanReach(*Runner) && APryorsFieldCache::Nearby(*Runner)==*It;
                if (bOk) break;
            }
            if (!bOk) UE_LOG(LogTemp,Warning,TEXT("Field box reach=%d distance=%.1f"),
                It->CanReach(*Runner),FVector::Distance(Here,It->GetActorLocation()));
            break;
        }
    }
    else if (Verb==TEXT("ammo") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto& FieldPack=FPryorsFieldProbeAccess::Pack(Controller);
        auto* Box=APryorsFieldCache::Nearby(*Runner);
        if (!Box)
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                if (It->ActorHasTag(TEXT("FieldTestHouse")) && It->CanReach(*Runner)) { Box=*It; break; }
        const auto Check=[](const TCHAR* Step,bool bPass)
        {
            if (!bPass) UE_LOG(LogTemp,Error,TEXT("PRYORS_AMMO failed: %s"),Step);
            return bPass;
        };
        const auto Units=[](const TArray<FPryorsFieldItem>& Items,uint8 Kind)
        {
            TArray<int32> Result;
            for (const auto& Item : Items) if (Item.Kind==Kind) Result.Add(Item.Count);
            Result.Sort(TGreater<>());
            return Result;
        };
        static const TCHAR* const Pictures[]={TEXT("T_Ammo_Pistol"),TEXT("T_Ammo_SMG"),TEXT("T_Ammo_Rifle"),TEXT("T_Ammo_Sniper"),TEXT("T_Ammo_Shotgun")};
        static_assert(UE_ARRAY_COUNT(Pictures)==AmmoCount);
        bOk=Check(TEXT("box"),Box!=nullptr);
        if (bOk)
        {
            auto& Menu=Controller.AdminMenu();
            Menu.RefreshCatalog();
            const auto Give=[&](int32 Id)
            {
                const auto* Entry=Menu.Items.FindByPredicate([Id](const FPryorsAdminMenu::FEntry& Item)
                    { return Item.Kind==FPryorsAdminMenu::AmmoStack && Item.Index==Id; });
                if (Entry) Menu.Apply(Controller,*Runner,FPryorsAdminMenu::FEntry(*Entry),false);
                return Entry!=nullptr;
            };
            FieldPack.RemoveAll([](const FPryorsFieldItem& Item){return !IsWeapon(Item.Kind);});
            const int32 Loaded=Runner->Ammo();
            for (int32 Id=0;Id<AmmoCount;++Id)
            {
                const uint8 Kind=uint8(AmmoBase+Id);
                const int32 Limit=BoxUnits(Kind);
                const UTexture2D* Cutout=AmmoPicture(Id);
                const UTexture2D* Plain=AmmoPicture(Id,true);
                bOk&=Check(TEXT("pictures"),Cutout && Cutout->GetName()==Pictures[Id] &&
                    Plain && Plain->GetName()==FString(Pictures[Id])+TEXT("_Card"));
                bOk&=Check(TEXT("menu"),Give(Id) && Units(FieldPack,Kind)==TArray<int32>{Limit});
                bOk&=Check(TEXT("hotbar"),!AcceptsShortcut(2,Kind) && !AcceptsShortcut(3,Kind));
            }
            // A box on top of an open stack fills it and opens another.
            const uint8 Shells=AmmoBase+ShotgunShells;
            const auto Open=[&](const FPryorsFieldItem& Item){return Item.Kind==Shells;};
            FieldPack.FindByPredicate(Open)->Count=50;
            Give(ShotgunShells);
            bOk&=Check(TEXT("split"),Units(FieldPack,Shells)==TArray<int32>{60,14});
            // Into the box and back, with the number of units intact.
            Controller.ServerFieldAccess(0,uint8(EMode::Loot),Box);
            Box->RevealAll();
            Box->Stock.SetNum(2);
            for (int32 Pass=0;Pass<2;++Pass)
                if (const auto* Item=FieldPack.FindByPredicate(Open))
                    Controller.ServerFieldMove(0,Item->Id,uint8(EZone::External),INDEX_NONE);
            bOk&=Check(TEXT("stored"),Units(Box->Stock,Shells)==TArray<int32>{60,14} && Units(FieldPack,Shells).IsEmpty());
            if (const auto* Item=Box->Stock.FindByPredicate([&](const FPryorsFieldItem& Entry){return Entry.Kind==Shells && Entry.Count==14;}))
                Controller.ServerFieldMove(0,Item->Id,uint8(EZone::Pack),INDEX_NONE);
            bOk&=Check(TEXT("taken"),Units(FieldPack,Shells)==TArray<int32>{14} && Units(Box->Stock,Shells)==TArray<int32>{60});
            Controller.ServerFieldAccess(0,0,nullptr);
            bOk&=Check(TEXT("magazine untouched"),Runner->Ammo()==Loaded);
        }
    }
    else if (Verb==TEXT("ammomenu") && Parts.Num()==2 && !Controller.FieldOpen())
    {
        auto& Menu=Controller.AdminMenu();
        Menu.RefreshCatalog();
        Menu.SetOpen(Controller,true);
        // One row holds every calibre.
        bOk=Menu.Find(FPryorsAdminMenu::AmmoStack,0) && Menu.Current()->Entries.Num()==PryorsFieldGrid::AmmoCount;
    }
    else if (Verb==TEXT("pouch") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto& FieldPack=FPryorsFieldProbeAccess::Pack(Controller);
        // One pouch per rarity from the administrator menu, into a box and back.
        auto* Box=APryorsFieldCache::Nearby(*Runner);
        if (!Box)
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                if (It->ActorHasTag(TEXT("FieldTestHouse")) && It->CanReach(*Runner)) { Box=*It; break; }
        const auto Check=[](const TCHAR* Step,bool bPass)
        {
            if (!bPass) UE_LOG(LogTemp,Error,TEXT("PRYORS_POUCH failed: %s"),Step);
            return bPass;
        };
        bOk=Check(TEXT("box"),Box!=nullptr);
        if (bOk)
        {
            auto& Menu=Controller.AdminMenu();
            Menu.RefreshCatalog();
            FieldPack.RemoveAll([](const FPryorsFieldItem& Item){return !IsWeapon(Item.Kind);});
            const auto* Tile=PouchPicture();
            bOk&=Check(TEXT("cutout"),Tile && Tile->GetName()==TEXT("T_Pouch"));
            Controller.ServerFieldAccess(0,0,nullptr);
            for (int32 Id=0;Id<PouchCount;++Id)
            {
                const uint8 Kind=uint8(PouchBase+Id);
                const uint8 Rarity=uint8(Epic+Id);
                const auto Same=[Kind](const FPryorsFieldItem& Item){return Item.Kind==Kind;};
                const auto* Card=PouchPicture(Rarity);
                bOk&=Check(TEXT("card"),Card && Card->GetName()==FString::Printf(TEXT("T_Pouch_%d"),int32(Rarity)));
                bOk&=Check(TEXT("rarity"),Describe(Kind).Rarity==Rarity && Describe(Kind).Name==TEXT("Pouch"));
                bOk&=Check(TEXT("hotbar"),!AcceptsShortcut(2,Kind) && !AcceptsShortcut(3,Kind));
                const auto* Entry=Menu.Items.FindByPredicate([Id](const FPryorsAdminMenu::FEntry& Item)
                    { return Item.Kind==FPryorsAdminMenu::PouchItem && Item.Index==Id; });
                // Twice: pouches never stack.
                for (int32 Copy=0;Entry && Copy<2;++Copy)
                    Menu.Apply(Controller,*Runner,FPryorsAdminMenu::FEntry(*Entry),false);
                bOk&=Check(TEXT("menu"),FieldPack.FilterByPredicate(Same).Num()==2);
                Controller.ServerFieldAccess(0,uint8(EMode::Loot),Box);
                Box->RevealAll();
                Box->Stock.SetNum(2);
                if (const auto* Item=FieldPack.FindByPredicate(Same))
                    Controller.ServerFieldMove(0,Item->Id,uint8(EZone::External),INDEX_NONE);
                bOk&=Check(TEXT("stored"),Box->Stock.ContainsByPredicate(Same) && FieldPack.FilterByPredicate(Same).Num()==1);
                if (const auto* Item=Box->Stock.FindByPredicate(Same))
                    Controller.ServerFieldMove(0,Item->Id,uint8(EZone::Pack),INDEX_NONE);
                bOk&=Check(TEXT("taken"),!Box->Stock.ContainsByPredicate(Same) && FieldPack.FilterByPredicate(Same).Num()==2);
                Controller.ServerFieldAccess(0,0,nullptr);
            }
        }
    }
    else if (Verb==TEXT("pouchkit") && Parts.Num()==3 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        // A backpack for the pointer: the pouch asked for in cell 0, then a medkit and pills of the player.
        using namespace PryorsFieldGrid;
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        Controller.AdminMenu().SetOpen(Controller,false);
        Controller.Wallet.Carry=0;
        Pack.Reset();
        FPryorsFieldProbeAccess::Pouch(Controller).Reset();
        FPryorsFieldProbeAccess::Equipment(Controller).RemoveAll([](const FPryorsFieldItem& Item){return IsPouch(Item.Kind);});
        bOk=Controller.GrantFieldPouch(FCString::Atoi(*Parts[2]));
        // The fixture grants two personal supplies. Use a valid posted capacity.
        Controller.Wallet.Pack=PryorsTrade::Duffel5;
        Controller.Wallet.Owned|=1<<PryorsTrade::Duffel5;
        // The next sync of the backpack places them in cells 1 and 2.
        Controller.Wallet.Carry=PryorsTrade::Unit(PryorsTrade::Pills)+PryorsTrade::Unit(PryorsTrade::MedicKit);
    }
    else if (Verb==TEXT("pouchcount") && Parts.Num()==4)
        bOk=Controller.FieldPouchSpaces()==FCString::Atoi(*Parts[2]) &&
            FPryorsFieldProbeAccess::Pouch(Controller).Num()==FCString::Atoi(*Parts[3]);
    else if (Verb==TEXT("pouchuse") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        auto& Worn=FPryorsFieldProbeAccess::Equipment(Controller);
        auto& Pouch=FPryorsFieldProbeAccess::Pouch(Controller);
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        auto* Box=APryorsFieldCache::Nearby(*Runner);
        if (!Box)
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                if (It->ActorHasTag(TEXT("FieldTestHouse")) && It->CanReach(*Runner)) { Box=*It; break; }
        bOk=true;
        const auto Check=[&bOk](const TCHAR* Step,bool bPass)
        {
            if (!bPass) UE_LOG(LogTemp,Error,TEXT("PRYORS_POUCH failed: %s"),Step);
            bOk&=bPass;
        };
        Check(TEXT("box"),Box!=nullptr);
        const auto IdOf=[](const TArray<FPryorsFieldItem>& Items,int32 Kind)
        {
            const auto* Item=Items.FindByPredicate([Kind](const FPryorsFieldItem& Entry){return Entry.Kind==Kind;});
            return Item ? Item->Id : 0;
        };
        const auto Move=[&Controller](int32 Item,EZone To,int32 Cell=INDEX_NONE){ Controller.ServerFieldMove(0,Item,uint8(To),Cell); };
        int32 Next=910000;
        const auto Give=[&Next](TArray<FPryorsFieldItem>& Items,uint8 Kind,int32 Amount,bool bPersonal=false)
            { return AddUnits(Items,Kind,Amount,bPersonal,[&Next]{return ++Next;}); };
        using PryorsTrade::Pills; using PryorsTrade::MedicKit; using PryorsTrade::Syringe; using PryorsTrade::Plate;
        const auto Own=[&](uint64 Carry){ Controller.Wallet.Carry=Carry; Move(0,EZone::Pack); };
        const uint8 Rounds=AmmoOf(4);
        Controller.Wallet.Carry=0;
        Pack.Reset();
        Pouch.Reset();
        Worn.RemoveAll([](const FPryorsFieldItem& Item){return IsPouch(Item.Kind);});
        Controller.ServerFieldAccess(0,uint8(EMode::Player),nullptr);
        Give(Pack,Syringe,1);
        Move(IdOf(Pack,Syringe),EZone::Pouch);
        Check(TEXT("no pouch"),Pouch.IsEmpty() && Pack.Num()==1);
        for (int32 Grade=0;Grade<PouchCount;++Grade)
        {
            const uint8 Kind=uint8(PouchBase+Grade);
            const int32 Spaces=2*(Grade+1);
            Pack.Reset();
            Controller.GrantFieldPouch(Grade);
            Move(IdOf(Pack,Kind),EZone::Equipment);
            Check(TEXT("worn"),IdOf(Worn,Kind) && Controller.FieldPouchSpaces()==Spaces);
            Pouch.Reset();
            for (int32 I=0;I<=Spaces/2;++I)
            {
                Give(Pack,MedicKit,StackLimit(MedicKit));
                Move(IdOf(Pack,MedicKit),EZone::Pouch);
            }
            Check(TEXT("two slots per stack"),Pouch.Num()==Spaces/2 && Units(Pack,MedicKit)==StackLimit(MedicKit));
            Pouch.Reset();
            for (int32 I=0;I<Spaces;++I)
            {
                Give(Pack,Pills,StackLimit(Pills));
                Move(IdOf(Pack,Pills),EZone::Pouch);
            }
            Check(TEXT("spaces"),Pouch.Num()==Spaces && IdOf(Pack,MedicKit));
            Move(IdOf(Worn,Kind),EZone::Pack);
            Check(TEXT("full pouch stays on"),IdOf(Worn,Kind) && Pouch.Num()==Spaces);
        }
        // A smaller pouch is refused until its objects fit, and then closes up the gaps.
        Pack.Reset();
        Controller.GrantFieldPouch(0);
        Move(IdOf(Pack,PouchBase),EZone::Equipment);
        Check(TEXT("too small"),IdOf(Worn,PouchBase+2) && Pouch.Num()==6);
        for (int32 I=0;I<4 && Pouch.Num();++I) Move(Pouch[0].Id,EZone::Pack);
        Move(IdOf(Pack,PouchBase),EZone::Equipment);
        Check(TEXT("smaller"),IdOf(Worn,PouchBase) && IdOf(Pack,PouchBase+2) && Pouch.Num()==2 &&
            Pouch[0].Cell+Pouch[1].Cell==1);
        // Consumables and cash go in, whatever their footprint.
        Pouch.Reset();
        Pack.Reset();
        const int32 Refused[]={PouchBase+1,Watch,Silk,UtilityBase,WeaponBase+4,PryorsTrade::Harbor};
        for (const int32 Kind : Refused)
        {
            Pack.Reset();
            Give(Pack,uint8(Kind),1);
            Move(IdOf(Pack,Kind),EZone::Pouch);
            if (!Pouch.IsEmpty() || Pack.Num()!=1) UE_LOG(LogTemp,Error,TEXT("PRYORS_POUCH kind %d"),Kind);
            Check(TEXT("refused"),Pouch.IsEmpty() && Pack.Num()==1);
        }
        Pack.Reset();
        Controller.GrantFieldPouch(2);
        Move(IdOf(Pack,PouchBase+2),EZone::Equipment);
        Check(TEXT("Mythic capacity"),Controller.FieldPouchSpaces()==6);
        const int32 Accepted[]={Cash,PryorsTrade::RepairKit,MedicKit,PryorsTrade::Cocaine,Plate,Syringe,Pills,
            AmmoBase,AmmoBase+1,AmmoBase+2,AmmoBase+3,AmmoBase+4};
        for (const int32 Kind : Accepted)
        {
            Pack.Reset();
            Pouch.Reset();
            Give(Pouch,Kind==PryorsTrade::Pills ? PryorsTrade::Cocaine : PryorsTrade::Pills,1);
            Pouch[0].Cell=2;
            Give(Pack,uint8(Kind),1);
            Move(IdOf(Pack,Kind),EZone::Pouch,0);
            if (Pouch.Num()!=2) UE_LOG(LogTemp,Error,TEXT("PRYORS_POUCH kind %d"),Kind);
            Check(TEXT("accepted"),Pouch.Num()==2 && Pack.IsEmpty());
        }
        // Stacks join inside and two objects trade places.
        Pouch.Reset();
        Pack.Reset();
        const int32 Full=StackLimit(Rounds);
        Give(Pack,Rounds,Full+40);
        Move(IdOf(Pack,Rounds),EZone::Pouch,1);
        Check(TEXT("rounds in"),Pouch.Num()==1 && Pouch[0].Cell==1 && Pouch[0].Count==Full);
        if (Pouch.Num()) Pouch[0].Count=Full-30;
        Move(IdOf(Pack,Rounds),EZone::Pouch,1);
        Check(TEXT("rounds joined"),Pouch.Num()==1 && Pouch[0].Count==Full && Pack.Num()==1 && Pack[0].Count==10);
        // A reload takes the rounds at risk first and then the ones of the pouch.
        Check(TEXT("reserve"),Controller.FieldReserve(4)==Full+10);
        Check(TEXT("reload"),Controller.TakeFieldAmmo(4,30)==30 && Pack.IsEmpty() && Units(Pouch,Rounds)==Full-20);
        Give(Pack,Syringe,1);
        Move(IdOf(Pack,Syringe),EZone::Pouch);
        Check(TEXT("second object"),Pouch.Num()==2 && Pack.IsEmpty());
        if (Pouch.Num()==2)
        {
            const int32 Moved=Pouch[0].Id;
            Move(Moved,EZone::Pouch,0);
            Check(TEXT("traded places"),Pouch[0].Cell==0 && Pouch[1].Cell==2);
            Move(Moved,EZone::Pouch,Controller.FieldPouchSpaces());
            Check(TEXT("outside the spaces"),Pouch[0].Cell==0);
        }
        // Supplies of the player leave the wallet when they go in, and keep the key they had.
        Pouch.Reset();
        Pack.Reset();
        // Keys 3 to 6 need a backpack of the player: the wallet drops one that was not bought.
        const int32 WornPack=Controller.Wallet.Pack;
        const auto OwnedBefore=Controller.Wallet.Owned;
        Controller.Wallet.Owned|=1<<PryorsTrade::Duffel5;
        Controller.Wallet.Pack=PryorsTrade::Duffel5;
        Own(PryorsTrade::Unit(Pills)*6);
        const int32 Boxed=IdOf(Pack,Pills);
        const auto Bound=[&]{ return Controller.FieldView().Hotbar.ContainsByPredicate([Boxed](const FItem& Item){return Item.Id==Boxed;}); };
        Move(Boxed,EZone::Hotbar,2);
        Move(Boxed,EZone::Pouch);
        Check(TEXT("own supplies"),!Controller.Wallet.Carry && Units(Pouch,Pills)==6 && !IdOf(Pack,Pills) && Bound());
        Move(Boxed,EZone::Hotbar,INDEX_NONE);
        Check(TEXT("key off"),!Bound());
        Move(Boxed,EZone::Hotbar,2);
        Check(TEXT("key from the pouch"),Bound());
        Controller.Wallet.Pack=WornPack;
        Controller.Wallet.Owned=OwnedBefore;
        Controller.ServerFieldAccess(0,0,nullptr);
        if (Box)
        {
            // Straight from a box, and back into it.
            Pouch.Reset();
            Controller.ServerFieldAccess(0,uint8(EMode::Loot),Box);
            Box->RevealAll();
            Box->Stock.Reset();
            Give(Box->Stock,MedicKit,1);
            Move(IdOf(Box->Stock,MedicKit),EZone::Pouch);
            Check(TEXT("from the box"),Pouch.Num()==1 && Box->Stock.IsEmpty());
            if (Pouch.Num()) Move(Pouch[0].Id,EZone::External);
            Check(TEXT("to the box"),Pouch.IsEmpty() && Box->Stock.Num()==1);
            Controller.ServerFieldAccess(0,0,nullptr);
        }
        // A knockout takes every supply of the backpack, bought or found. Only the pouch worn and its contents stay.
        Pouch.Reset();
        Pack.Reset();
        Controller.ServerFieldAccess(0,uint8(EMode::Player),nullptr);
        Own(PryorsTrade::Unit(MedicKit)*2+PryorsTrade::Unit(Syringe)+PryorsTrade::Unit(Plate)*3);
        Give(Pack,Rounds,50);
        Give(Pack,Cash,9000);
        Controller.GrantFieldPouch(0);
        Move(IdOf(Pack,Plate),EZone::Pouch);
        Controller.ServerFieldAccess(0,0,nullptr);
        Check(TEXT("value"),Controller.FieldLootValue()==9000);
        const auto Boxes=[World]
        {
            int32 Found=0;
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                Found+=It->Kind==APryorsFieldCache::Person && Units(It->Stock,MedicKit)==2 && Units(It->Stock,Syringe)==1 && !Units(It->Stock,Plate);
            return Found;
        };
        const int32 Before=Boxes();
        Game->Eliminate(Runner);
        Check(TEXT("death"),Runner->Out() && !Controller.Wallet.Carry && IdOf(Worn,PouchBase+2) && Units(Pouch,Plate)==3 && Pouch.Num()==1 &&
            !IdOf(Pack,MedicKit) && !IdOf(Pack,Syringe) && !IdOf(Pack,Rounds) && !IdOf(Pack,Cash) && !IdOf(Pack,PouchBase));
        Check(TEXT("dropped once"),Boxes()==Before+1);
        Game->ResetRunner(Runner,true);
        Check(TEXT("respawn"),!Runner->Out() && IdOf(Worn,PouchBase+2) && Units(Pouch,Plate)==3 && !Controller.Wallet.Carry &&
            !IdOf(Pack,MedicKit) && !IdOf(Pack,Syringe));
    }
    else if (Verb==TEXT("dosecheck") && Parts.Num()==3 && Controller.FieldReady())
    {
        using namespace PryorsTrade;
        const int32 Step=FCString::Atoi(*Parts[2]);
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        auto& Keys=FPryorsFieldProbeAccess::Keys(Controller);
        if (Step==0 && Keys.IsValidIndex(2))
        {
            Controller.Wallet.Carry=0;
            Pack.Reset();
            Pack.Add({940001,MedicKit,PryorsFieldGrid::HotbarCell,false});
            Keys[2]=940001;
            Runner->HP=10;
            const double Now=Runner->Clock();
            Runner->TemporaryUntil=Now+AdrenalineDuration;
            Runner->AdrenalineReady=Now+AdrenalineCooldown;
            float Length=0;
            bOk=Runner->RecoveryWait(Adrenaline,Now,Length)>0 && Runner->RecoveryWait(Regenerator,Now,Length)==0;
            Runner->RegeneratorStart=Now;
            Runner->RegeneratorGranted=0;
            bOk&=Runner->RecoveryWait(Pills,Now,Length)==0 && Runner->RecoveryWait(Regenerator,Now,Length)>0;
            Runner->StartPainkillerRecovery(Now);
            bOk&=Runner->RecoveryWait(Pills,Now,Length)>0 && Runner->RecoveryWait(MedicKit,Now,Length)==0;
            Controller.CityMessage.Reset();
        }
        else if (Step==1)
        {
            const auto View=Controller.FieldView();
            bOk=!Controller.Applying && !Runner->Consuming && Controller.CityMessage.IsEmpty() &&
                View.ReturnProgress>=0 && View.ReturnedItem.Id==940001 &&
                View.Hotbar.ContainsByPredicate([](const FItem& Entry){return Entry.Id==940001 && Entry.Count==1 && Entry.Wait==0;});
        }
    }
    else if (Verb==TEXT("hands") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        // ADREX, a grenade, a weapon and a reload: one of them at a time, and nothing is spent by the change.
        using namespace PryorsTrade;
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        const uint8 Tool=PryorsFieldGrid::UtilityBase+Caldera::Shock;
        Controller.InterruptUse(*Runner);
        if (Runner->Utility) Runner->ServerUtility(0);
        Controller.Wallet.Carry=0;
        Pack.Reset();
        Pack.Add({950001,uint8(Adrenaline),0,false});
        Pack.Add({950002,Tool,1,false});
        Runner->HP=50;
        Runner->AdrenalineReady=0;
        const auto Only=[&](const TCHAR* Case,bool bSupply,bool bTool)
        {
            const bool bGood=(Controller.Applying==Adrenaline)==bSupply && (Runner->Consuming==Adrenaline)==bSupply &&
                (Runner->Utility!=0)==bTool && !Runner->ReloadUntil && Pack.Num()==2;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_HANDS case=%s ok=%d applying=%d utility=%d"),Case,int32(bGood),Controller.Applying,int32(Runner->Utility));
            return bGood;
        };
        const auto Free=[&]
        {
            Runner->UtilitySwitch=-10;
            Runner->EquipUntil=Runner->SwapReady=0;
        };
        Free();
        Controller.ServerFieldUse(950002);
        bOk=Only(TEXT("grenade"),false,true);
        Controller.ServerFieldUse(950001);
        bOk&=Only(TEXT("drink_after_grenade"),true,false);
        Free();
        Controller.ServerFieldUse(950002);
        bOk&=Only(TEXT("grenade_after_drink"),false,true);
        Runner->ServerUtility(0);
        Runner->ReloadUntil=Runner->Clock()+2;
        Controller.ServerFieldUse(950001);
        bOk&=Only(TEXT("drink_after_reload"),true,false);
        Free();
        Runner->SelectDesign(uint8(Runner->DesignIndex()),true);
        bOk&=Only(TEXT("holster_after_drink"),false,false);
        Free();
        Runner->SelectDesign(uint8(Runner->DesignIndex()));
        auto& Hotkeys=FPryorsFieldProbeAccess::Keys(Controller);
        auto& Reserves=FPryorsFieldProbeAccess::Pouch(Controller);
        auto* GameClient=Controller.GetWorld()->GetGameViewport();
        if (!GameClient || !GameClient->Viewport || !Hotkeys.IsValidIndex(4)) bOk=false;
        else
        {
            const auto Tap=[&](const FKey& Input)
            {
                Free();
                SendKey(Controller,*GameClient->Viewport,Input,true);
                SendKey(Controller,*GameClient->Viewport,Input,false);
            };
            Hotkeys[4]=0;
            Reserves.Reset();
            Pack.Reset();
            Tap(EKeys::Five);
            bOk&=!Hotkeys[4] && !Runner->Utility;
            Pack.Add({950002,Tool,1,false});
            Reserves.Add({950003,uint8(PryorsFieldGrid::UtilityBase+Caldera::Light),0,false});
            Tap(EKeys::Five);
            bOk&=Hotkeys[4]==950002 && Controller.FieldView().GrenadeStack.Num()==1;
            const auto CheckColumn=[&](int32 Id,uint8 Kind)
            {
                const auto View=Controller.FieldView();
                return Hotkeys[4]==Id && Runner->Utility==Kind+1 && View.ActiveSlot==4 && View.GrenadeStack.Num()==1;
            };
            const auto Rapid=[&](FKey Key)
            {
                SendKey(Controller,*GameClient->Viewport,Key,true);
                SendKey(Controller,*GameClient->Viewport,Key,false);
            };
            Rapid(EKeys::MouseScrollUp);
            bOk&=CheckColumn(950002,Caldera::Shock) && Pack[0].Cell==PryorsFieldGrid::HotbarCell;
            Tap(EKeys::MouseScrollUp);
            Controller.ServerFieldUse(-950003);
            Rapid(EKeys::MouseScrollDown);
            bOk&=CheckColumn(950003,Caldera::Light) && Reserves[0].Cell==0;
            Tap(EKeys::MouseScrollDown);
            bOk&=CheckColumn(950002,Caldera::Shock);
            Tap(EKeys::MouseScrollUp);
            bOk&=CheckColumn(950003,Caldera::Light);
            Runner->ServerUtility(0);
            Hotkeys[4]=0;
            Pack.Reset();
            Tap(EKeys::Five);
            bOk&=Hotkeys[4]==950003 && Runner->Utility==Caldera::Light+1 && Reserves[0].Cell==0;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_HANDS empty grenade shortcut and scroll ok=%d"),int32(bOk));
        }
    }
    else if (Verb==TEXT("dosebar") && Parts.Num()==3 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        const int32 Step=FCString::Atoi(*Parts[2]);
        auto& Keys=FPryorsFieldProbeAccess::Keys(Controller);
        if (Step==0 && Keys.IsValidIndex(2))
        {
            Controller.Wallet.Carry=0;
            auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
            Pack.Reset();
            FPryorsFieldProbeAccess::Pouch(Controller).Reset();
            Pack.Add({930003,PryorsTrade::Plate,PryorsFieldGrid::HotbarCell,false});
            Keys[2]=930003;
            Runner->Armor=100;
            Controller.CityMessage.Reset();
            Controller.ServerFieldUse(930003);
            const bool bKeptPlate=!Controller.Applying && Controller.CityMessage.IsEmpty() &&
                Pack.Num()==1 && Pack[0].Count==1 && Runner->Armor==100;
            Pack.Reset();
            Pack.Add({930001,PryorsTrade::Pills,PryorsFieldGrid::HotbarCell,false});
            Pack.Add({930002,PryorsTrade::Pills,0,false});
            Keys[2]=930001;
            Runner->HP=100;
            Controller.CityMessage.Reset();
            Controller.ServerFieldUse(930001);
            bOk=bKeptPlate && !Controller.Applying && Controller.CityMessage.IsEmpty() && Pack.Num()==2;
            Runner->HP=30;
        }
        else
        {
            const auto View=Controller.FieldView();
            const auto* Slot=View.Hotbar.FindByPredicate([](const FItem& Entry){return Entry.Cell==2;});
            bOk=Slot && Slot->Id==930002 && Slot->Count==1 && !Controller.Applying;
            if (Step==1)
            {
                Controller.CityMessage.Reset();
                Controller.ServerFieldUse(930002);
                bOk=bOk && Slot->Wait>0 && Slot->Wait<=4 && Slot->WaitDuration==4 &&
                    !Controller.Applying && Controller.CityMessage.IsEmpty();
            }
            else bOk=bOk && Slot->Wait==0;
        }
    }
    else if (Verb==TEXT("pouchheal") && Parts.Num()==3 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        // Uses from the pouch, with nothing in the backpack: pills by their id and the syringe while knocked.
        using namespace PryorsFieldGrid;
        auto& Pouch=FPryorsFieldProbeAccess::Pouch(Controller);
        const int32 Step=FCString::Atoi(*Parts[2]);
        if (Step==0)
        {
            Controller.Wallet.Carry=0;
            FPryorsFieldProbeAccess::Pack(Controller).Reset();
            Pouch.Reset();
            Pouch.Add({920001,PryorsTrade::Pills,0,false,0,0,2});
            Pouch.Add({920002,PryorsTrade::Syringe,2,false});
            Runner->HP=50;
            Controller.ServerFieldUse(920001);
            bOk=Controller.Applying==PryorsTrade::Pills;
        }
        else if (Step==4 || Step==5)
        {
            // A second dose is refused while the first is active, then allowed immediately after a hit.
            const bool bActive=Step==4;
            bOk=Runner->RecoveringFromPainkillers()==bActive && Units(Pouch,PryorsTrade::Pills)==1;
            Controller.ServerFieldUse(920001);
            bOk&=bActive ? !Controller.Applying : Controller.Applying==PryorsTrade::Pills;
            bOk&=Units(Pouch,PryorsTrade::Pills)==1;
        }
        else if (Step==1) bOk=!Controller.Applying && Runner->HP==100 && Units(Pouch,PryorsTrade::Pills)==1 && Pouch.Num()==2;
        else if (Step==2)
        {
            Runner->HP=0;
            World->GetAuthGameMode<APryorsGameMode>()->Fall(Runner);
            bOk=Runner->Downed() && Runner->CarriesSyringe();
            Controller.BeginSyringeHold(*Runner);
            bOk&=Controller.Applying==PryorsTrade::Syringe;
        }
        else bOk=!Runner->Downed() && !Runner->Out() && Runner->HP==PryorsDown::SyringeHealth && Pouch.Num()==1 && !Runner->CarriesSyringe();
    }
    else if (Verb==TEXT("cityloss") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto* Identity=Runner->GetPlayerState<APryorsPlayerState>();
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        if (!Game || !Identity || !Controller.bHasBase || PryorsAlpha::Equips(World)) return;
        const auto Bags=[&]()
        {
            int32 Total=0;
            for (TActorIterator<APryorsFieldCache> Box(World);Box;++Box)
                if (Box->Kind==APryorsFieldCache::Person) ++Total;
            return Total;
        };
        const int32 Before=Bags();
        const auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        const auto& Worn=FPryorsFieldProbeAccess::Equipment(Controller);
        if (!Controller.GrantFieldCash(788)) return;
        const auto OriginalPack=Pack;
        const auto OriginalGear=Worn;
        TGuardValue<uint8> Profile(Identity->Profile,PryorsCity::Civil);
        Game->Eliminate(Runner);
        const bool Protected=Runner->Out() && Pack==OriginalPack && Worn==OriginalGear && Bags()==Before;
        Game->ResetRunner(Runner);
        const bool Returned=!Runner->Out() && Pack==OriginalPack && Worn==OriginalGear;
        Identity->Profile=PryorsCity::Thief;
        Game->ClearJob(Runner,true);
        Game->Eliminate(Runner,true);
        const bool Seized=Runner->Out() && Pack.IsEmpty() && Worn==OriginalGear && Bags()==Before;
        Game->ResetRunner(Runner);
        const bool KeptGear=!Runner->Out() && Worn==OriginalGear && !Units(Pack,Cash);
        bOk=Protected && Returned && Seized && KeptGear && Controller.GrantFieldCash(2850);
        Game->Eliminate(Runner);
        bool Found=false;
        for (TActorIterator<APryorsFieldCache> Box(World);Box;++Box)
            if (Box->Kind==APryorsFieldCache::Person && Units(Box->Stock,Cash)==2850 &&
                Units(Box->Stock,WeaponBase+4)==1 && Units(Box->Stock,WeaponBase+1)==1) Found=true;
        bOk=bOk && Found && !Controller.FieldOwnsDesign(4) && !Controller.FieldOwnsDesign(1) && !Units(Pack,Cash);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_CITY_LOSS civil=%d returned=%d seized=%d gear=%d bag=%d"),
            int32(Protected),int32(Returned),int32(Seized),int32(KeptGear),int32(Found));
    }
    else if (Verb==TEXT("fullbag") && Parts.Num()==2 && World->GetNetMode()==NM_Standalone &&
        World->GetMapName().EndsWith(TEXT("TestZone")) && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        auto& Gear=FPryorsFieldProbeAccess::Equipment(Controller);
        if (!Game || Controller.FieldPackCells()!=PackLimit) return;
        Controller.Wallet.Carry=0;
        Pack.Reset();
        for (int32 I=0;I<PackLimit;++I)
        {
            auto& Stack=Pack.Add_GetRef({Game->AllocateFieldItem(),uint8(AmmoBase+I%AmmoCount),uint8(I)});
            Stack.Count=1+I%12;
        }
        auto& Keys=FPryorsFieldProbeAccess::Keys(Controller);
        for (int32 I=2;I<Keys.Num();++I)
        {
            const uint8 Kind=I==4 ? uint8(UtilityBase+Caldera::Light) : uint8(PryorsTrade::MedicKit);
            auto& Held=Pack.Add_GetRef({Game->AllocateFieldItem(),Kind,HotbarCell});
            Keys[I]=Held.Id;
        }
        Runner->Charge=3;
        Runner->SpareCharge=2;
        Runner->Armor=17;
        auto Expected=Pack;
        for (auto Item : Gear)
        {
            if (IsPouch(Item.Kind)) continue;
            if (IsVest(Item.Kind)) Item.StoredArmor=Runner->Armor;
            if (IsWeapon(Item.Kind)) Item.Loaded=Item.Cell ? Runner->SpareCharge : Runner->Charge;
            Item.bPersonal=Item.bAdminSample;
            Expected.Add(Item);
        }
        const FVector Here=Runner->GetActorLocation();
        Game->Eliminate(Runner);
        Game->Eliminate(Runner);
        APryorsFieldCache* Drop=nullptr;
        int32 Bags=0;
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
            if (It->Kind==APryorsFieldCache::Person) { Drop=*It; ++Bags; }
        bOk=Bags==1 && Drop && Drop->BagCells>64 && Expected.Num()==PackLimit+7 &&
            Drop->Stock.Num()==Expected.Num()+1 && Units(Drop->Stock,PryorsTrade::Duffel5)==1;
        if (bOk)
        {
            for (const auto& Entry : Drop->Stock)
                bOk &= CanPlace(Drop->Stock,Entry,Entry.Cell,Entry.Id,Drop->BagCells);
            for (auto Entry : Expected)
            {
                const auto* Actual=Drop->Stock.FindByPredicate([&](const auto& P){return P.Id==Entry.Id;});
                if (!Actual) { bOk=false; break; }
                Entry.Cell=Actual->Cell;
                bOk &= Entry==*Actual && Entry.SampleOwner==Actual->SampleOwner &&
                    Units(Expected,Entry.Kind)==Units(Drop->Stock,Entry.Kind);
            }
        }
        UE_LOG(LogTemp,Display,TEXT("FULL_BAG bags=%d cells=%d items=%d preserved=%d"),
            Bags,Drop ? int32(Drop->BagCells) : 0,Expected.Num()+1,int32(bOk));
        Game->ResetRunner(Runner);
        Runner->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
        if (bOk)
        {
            Drop->RevealAll();
            OpenBag(Controller,Drop);
            bOk=Controller.FieldView().External.Num()==Drop->Stock.Num() &&
                PointAt(Controller,EZone::External,Drop->BagCells-1);
        }
    }
    else if (Verb==TEXT("emptybag") && Parts.Num()==2 && World->GetNetMode()==NM_Standalone &&
        World->GetMapName().EndsWith(TEXT("TestZone")) && Controller.FieldReady() && !Controller.FieldOpen())
    {
        using namespace PryorsFieldGrid;
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        Controller.Wallet.Carry=0;
        Pack.Reset();
        const auto Open=[&](APryorsFieldCache::EKind Type,TArray<FPryorsFieldItem> Items)
        {
            auto* Box=APryorsFieldCache::Create(*World,Type,Runner->GetActorLocation()-FVector(0,0,70),TEXT("Operator"),MoveTemp(Items));
            Box->RevealAll();
            OpenBag(Controller,Box);
            return Box;
        };
        const int32 First=Game->AllocateFieldItem(),Second=Game->AllocateFieldItem();
        auto* Box=Open(APryorsFieldCache::Crate,{{First,AmmoBase}});
        Controller.ServerFieldMove(FPryorsFieldProbeAccess::Ticket(Controller),First,uint8(EZone::Pack),0);
        bOk=IsValid(Box) && Box->Stock.IsEmpty() && Controller.FieldOpen();
        Controller.CloseFieldInventory();
        Box->Destroy();
        auto* Drop=Open(APryorsFieldCache::Person,{});
        const int32 Ticket=FPryorsFieldProbeAccess::Ticket(Controller);
        const double Deadline=Drop->BagExpiresAt;
        bOk &= IsValid(Drop) && Controller.FieldOpen();
        Controller.ServerFieldMove(Ticket,First,uint8(EZone::External),0);
        Pack.Add({Second,uint8(AmmoBase+1),0});
        Controller.ServerFieldMove(Ticket,First,uint8(EZone::Pack),0);
        bOk &= IsValid(Drop) && Units(Drop->Stock,AmmoBase+1)==1 && Units(Pack,AmmoBase)==1;
        Controller.ServerFieldMove(Ticket,First,uint8(EZone::External),1);
        Controller.ServerFieldMove(Ticket,Second,uint8(EZone::Pack),0);
        bOk &= IsValid(Drop) && Drop->Stock.Num()==1 && Drop->BagExpiresAt==Deadline && Controller.FieldOpen();
        Controller.ServerFieldMove(Ticket,First,uint8(EZone::Pack),1);
        Controller.ServerFieldMove(Ticket,First,uint8(EZone::Pack),1);
        bOk &= !IsValid(Drop) && !Controller.FieldOpen() && !Controller.bShowMouseCursor &&
            Units(Pack,AmmoBase)==1 && Units(Pack,AmmoBase+1)==1;
        Pack.Reset();
        auto* All=Open(APryorsFieldCache::Person,{{Game->AllocateFieldItem(),AmmoBase},{Game->AllocateFieldItem(),uint8(AmmoBase+1),1}});
        bOk &= IsValid(All) && Controller.FieldOpen() && Controller.FieldView().External.Num()==2;
    }
    else if (Verb==TEXT("testzonedeath") && Parts.Num()==2 && Controller.FieldReady() && !Controller.FieldOpen())
    {
        // Alone in the TestZone the kit does not come back after a death. Starting the practice again fills it.
        using namespace PryorsFieldGrid;
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        auto& Pouch=FPryorsFieldProbeAccess::Pouch(Controller);
        auto* Game=World->GetAuthGameMode<APryorsGameMode>();
        const auto Own=[&Controller](int32 Kind){ return PryorsTrade::Amount(Controller.Wallet.Carry,Kind); };
        const auto Move=[&](uint8 Kind,EZone To)
        {
            const auto* Item=Pack.FindByPredicate([Kind](const FPryorsFieldItem& Entry){return Entry.Kind==Kind;});
            Controller.ServerFieldMove(0,Item ? Item->Id : 0,uint8(To),INDEX_NONE);
        };
        const bool bKit=Own(PryorsTrade::MedicKit)==PryorsAlpha::Kits && Own(PryorsTrade::Plate)==PryorsAlpha::Plates;
        Controller.GrantFieldPouch(1);
        Controller.ServerFieldAccess(0,uint8(EMode::Player),nullptr);
        Move(PouchBase+1,EZone::Equipment);
        Move(PryorsTrade::Plate,EZone::Pouch);
        Controller.ServerFieldAccess(0,0,nullptr);
        const int32 Rifle=Runner->DesignIndex();
        Game->Eliminate(Runner);
        bool bDropped=false;
        for (TActorIterator<APryorsFieldCache> Bag(World);Bag;++Bag)
            if (Bag->Kind==APryorsFieldCache::Person && Bag->GetLifeSpan()>299.f &&
                Units(Bag->Stock,WeaponBase+Rifle) && !Units(Bag->Stock,PryorsTrade::Plate))
                bDropped=true;
        const bool bLost=bDropped && !Controller.FieldOwnsDesign(Rifle);
        Game->ResetRunner(Runner);
        const bool bKept=bLost && !Runner->Out() && !Controller.Wallet.Carry && Units(Pouch,PryorsTrade::Plate)==PryorsAlpha::Plates &&
            !Units(Pack,PryorsTrade::MedicKit) && !Units(Pack,PryorsTrade::Syringe) && Controller.FieldPouchSpaces()==4;
        Game->ResetRunner(Runner,true);
        Controller.ResetTestZoneInventory(*Runner);
        const bool bFilled=Own(PryorsTrade::MedicKit)==PryorsAlpha::Kits && Own(PryorsTrade::Plate)==PryorsAlpha::Plates && Pouch.IsEmpty();
        UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE_DEATH kit=%d kept=%d filled=%d"),int32(bKit),int32(bKept),int32(bFilled));
        bOk=bKit && bKept && bFilled;
    }
    else if ((Verb==TEXT("repairkitmenu") || Verb==TEXT("armorplatemenu")) && Parts.Num()==2 && !Controller.FieldOpen())
    {
        auto& Menu=Controller.AdminMenu();
        Menu.RefreshCatalog();
        const bool bPlate=Verb==TEXT("armorplatemenu");
        const auto Item=bPlate ? PryorsTrade::Plate : PryorsTrade::RepairKit;
        Menu.SetOpen(Controller,true);
        UTexture* Card=nullptr;
        bOk=Menu.Find(FPryorsAdminMenu::TradeItem,Item) && FPryorsAdminMenu::Picture(*Menu.Current()->Entry()) &&
            PryorsStudio::Photo(PryorsStudio::Gear(Item),Card)==PryorsStudio::EState::Ready &&
            Card && Card->GetFName()==(bPlate ? TEXT("T_Supply_ArmorPlate_Card") : TEXT("T_Supply_RepairKit_Card"));
    }
    else if (Verb==TEXT("repairkit") && Parts.Num()==3)
    {
        const auto View=Controller.FieldView();
        const auto* Kit=Named(View.Pack,PryorsTrade::ItemName(PryorsTrade::RepairKit));
        bool Box=false,Tool=false;
        for (auto* Part:TInlineComponentArray<UStaticMeshComponent*>(Runner))
        {
            if (!Part->IsVisible() || !Part->GetStaticMesh()) continue;
            const FName Model=Part->GetStaticMesh()->GetFName();
            Box|=Model==TEXT("SM_RepairKit_Case") && Part->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
            Tool|=Model==TEXT("SM_RepairKit");
        }
        if (Parts[2]==TEXT("icon")) bOk=Kit && Kit->Icon && Kit->Icon->GetPathName()==TEXT("/Game/Pryors/Equipment/RepairKit/HD/T_Field_13.T_Field_13");
        if (Parts[2]==TEXT("active")) bOk=Box && Tool;
        if (Parts[2]==TEXT("clear")) bOk=!Box && !Tool;
    }
    else if (Verb==TEXT("pouchmenu") && Parts.Num()==2 && !Controller.FieldOpen())
    {
        auto& Menu=Controller.AdminMenu();
        Menu.RefreshCatalog();
        Menu.SetOpen(Controller,true);
        bOk=Menu.Find(FPryorsAdminMenu::PouchItem,0) && Menu.Current()->Entries.Num()==PryorsFieldGrid::PouchCount;
    }
    else if (Verb==TEXT("cashmenu") && Parts.Num()==2 && !Controller.FieldOpen())
    {
        auto& Menu=Controller.AdminMenu();
        Menu.RefreshCatalog();
        Menu.SetOpen(Controller,true);
        const auto* Note=Menu.Items.FindByPredicate([](const FPryorsAdminMenu::FEntry& Item) { return Item.Kind==FPryorsAdminMenu::CashStack; });
        bOk=Note && Menu.Find(Note->Kind,Note->Index) && Menu.Current()->Entries.Num()==4;
    }
    else if (Verb==TEXT("health") && Parts.Num()==3)
    {
        Runner->SetHealthAfterDamage(FMath::Clamp(FCString::Atoi(*Parts[2]),1,100),Runner->Armor);
        bOk=true;
    }
    else if (Verb==TEXT("repairkitcar") && Parts.Num()==2 && !Controller.FieldOpen())
    {
        // Keep the fixture on the playable TestZone floor, beside the player's actual spawn.
        FActorSpawnParameters Params;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        TestCar=Runner->GetWorld()->SpawnActor<APryorsCar>(Runner->GetActorLocation()+FVector(0,200,-28),
            FRotator::ZeroRotator,Params);
        if (TestCar.IsValid() && TestCar->SelectFleetCar(APryorsCar::DefaultCar)) { TestCar->Integrity=45; bOk=true; }
    }
    else if (Verb==TEXT("repair") && Parts.Num()==2 && PlaceCar(Controller,*Runner,true))
    {
        TestCar=APryorsCar::Near(Runner);
        if (TestCar.IsValid()) { TestCar->Integrity=45; bOk=true; }
    }
    else if (Verb==TEXT("backward") && Runner->Utility && !Runner->PreparingThrow())
    {
        Runner->SetActorRotation(FRotator(0.,Controller.GetControlRotation().Yaw+180.,0.));
        bOk=FVector::DotProduct(Runner->GetActorForwardVector(),Controller.GetControlRotation().Vector())<0.;
    }
    else if (Verb==TEXT("turnaim") && Runner->PreparingThrow())
    {
        Controller.SetControlRotation(Controller.GetControlRotation()+FRotator(0.,120.,0.));
        bOk=true;
    }
    else if (Verb==TEXT("held"))
    {
        const auto* Mesh=Runner->GetMesh();
        const FVector Delta=Mesh->GetSocketTransform(TEXT("hand_r"),RTS_Component).GetLocation()-
            Mesh->GetSocketTransform(TEXT("upperarm_r"),RTS_Component).GetLocation();
        UE_LOG(LogTemp,Display,TEXT("PRYORS_THROW pull=%.2f wrist=%s"),Runner->ThrowPull,*Delta.ToString());
        // Wound up on the right: the wrist is out beside the shoulder and above it.
        bOk=FMath::Abs(FRotator::NormalizeAxis(Runner->GetActorRotation().Yaw-Controller.GetControlRotation().Yaw))<1. &&
            Runner->PreparingThrow() && Runner->ThrowPull>.95f && Delta.X< -20. && Delta.Z>10.;
    }
    else if (Verb==TEXT("grenadekit") && Parts.Num()==3 && Controller.FieldReady())
    {
        using namespace PryorsFieldGrid;
        using namespace PryorsShops;
        auto& Pack=FPryorsFieldProbeAccess::Pack(Controller);
        const bool bTestZone=Parts[2]==TEXT("testzone");
        const auto Offers=Catalogue(EShop::BlackMarket);
        bOk=true;
        for (const auto Type:Caldera::Active)
        {
            const uint8 Kind=UtilityBase+Type;
            constexpr int32 Limit=5;
            bOk&=StackLimit(Kind)==Limit && Units(Pack,Kind)==(bTestZone ? Limit : 0);
            const auto* Offer=Offers.FindByPredicate([Kind](const FOffer& O){ return O.Kind==Kind; });
            if (!Offer) { bOk=false; break; }
            auto Profile=PryorsProfile::Fresh();
            bOk&=Offer->Price==1500 && Offer->Units==1 &&
                Buy(Profile,EShop::BlackMarket,*Offer)==EResult::NotSold;
            Profile.bHouse=true;
            bOk&=Buy(Profile,EShop::Legal,*Offer)==EResult::NotSold;
            for (int32 I=0;I<=Limit;++I) bOk&=Buy(Profile,EShop::BlackMarket,*Offer)==EResult::Ok;
            bOk&=Profile.Pack.Num()==2 && Profile.Pack[0].Count==Limit && Profile.Pack[1].Count==1 &&
                Profile.Credits==FPryorsProfile::StartCredits-1500*(Limit+1);
            Profile.Credits=1499;
            bOk&=Buy(Profile,EShop::BlackMarket,*Offer)==EResult::NoCredits && Profile.Credits==1499;
            Profile.Credits=1500;
            for (int32 I=0;I<2*Capacity;++I) Profile.Stash.Add(FPryorsFieldItem{100+I,Cash,uint8(I)});
            bOk&=Buy(Profile,EShop::BlackMarket,*Offer,true)==EResult::NoSpace && Profile.Credits==1500;
            Profile.Stash.Pop();
            bOk&=Buy(Profile,EShop::BlackMarket,*Offer,true)==EResult::Ok && Profile.Stash.Last().Cell==2*Capacity-1;
        }
        // Seed the city input test only after proving the starting pack is empty of grenades.
        if (bOk && Parts[2]==TEXT("city"))
            bOk=AddUnits(Pack,UtilityBase,2,false,[World]{return World->GetAuthGameMode<APryorsGameMode>()->AllocateFieldItem();});
    }
    else if (Verb==TEXT("grenadenext"))
    {
        const auto View=Controller.FieldView();
        const int32 Remaining=Parts.Num()==3 ? FCString::Atoi(*Parts[2]) : 1;
        bOk=View.Hotbar.ContainsByPredicate([Remaining](const FItem& Item)
            { return Item.UtilityIndex==Caldera::Mist && Item.Count==Remaining && Item.Wait==0; });
    }
    else if (Verb==TEXT("idle")) bOk=Runner->Utility!=0 && !Runner->PreparingThrow();
    else if (Verb==TEXT("thrown")) bOk=!Runner->Utility && !Runner->PreparingThrow() && Runner->ThrowAt>=0;
    else if (Verb==TEXT("utilities") && Controller.FieldReady())
    {
        Controller.ServerFieldAccess(0,uint8(EMode::Player),nullptr);
        TArray<int32> Ids;
        const auto Initial=Controller.FieldView();
        for (const auto& Card:Initial.Pack)
            if (Card.UtilityIndex!=INDEX_NONE) Ids.Add(Card.Id);
        if (Ids.Num()==UE_ARRAY_COUNT(Caldera::Active))
        {
            auto Bind=[&]()
            {
                for (int32 I=0;I<4;++I)
                    Controller.ServerFieldMove(0,Ids[I],uint8(EZone::Hotbar),I+2);
                return Controller.FieldView().UtilityCount;
            };
            using namespace PryorsFieldGrid;
            using namespace PryorsTrade;
            bOk=HotbarSize(Empty)==2 && !PryorsTrade::Valid(Duffel1) && HotbarSize(Duffel2)==3 &&
                HotbarSize(Duffel3)==4 && HotbarSize(Duffel4)==5 && HotbarSize(Duffel5)==6;
            // Slot 1: any weapon but a pistol. Slot 2: pistols (PX9-S) only.
            bOk&=AcceptsShortcut(0,WeaponBase) && !AcceptsShortcut(0,WeaponBase+1) &&
                AcceptsShortcut(1,WeaponBase+1) && !AcceptsShortcut(1,WeaponBase) && IsPistol(WeaponBase+1) &&
                !IsPistol(WeaponBase) && FreeShortcut({0,0,0,0,0,0},WeaponBase+1)==1 && !AcceptsShortcut(1,Pills) &&
                AcceptsShortcut(4,UtilityBase) && !AcceptsShortcut(4,Plate) &&
                AcceptsShortcut(5,MedicKit) &&
                AcceptsShortcut(5,PryorsTrade::Pills) &&
                !AcceptsShortcut(5,UtilityBase) && !AcceptsShortcut(5,Plate);
            const TArray<FPryorsFieldItem> Pack={{1,UtilityBase},{2,Plate}};
            const TArray<int32> Keys={0,0,2,0,1,0};
            bOk&=!CanBindShortcut(Keys,Pack,{},Pack[0],2) && CanBindShortcut(Keys,Pack,{},Pack[0],3);
            for (const auto Retired : {Caldera::Fire,Caldera::Flare,Caldera::Decoy})
            {
                const uint8 K=UtilityBase+Retired;
                bOk&=!IsUtility(K) && !PryorsFieldGrid::Valid(K) && FreeShortcut(Keys,K)==INDEX_NONE;
            }
            const TArray<FPryorsFieldItem> GasItems={{3,UtilityBase+Caldera::Gas}};
            for (const int32 Backpack : {int32(Duffel4),int32(Duffel5)})
            {
                TArray<int32> Slots;
                Slots.Init(0,HotbarSize(Backpack));
                bOk&=FreeShortcut(Slots,GasItems[0].Kind)==4 &&
                    CanBindShortcut(Slots,GasItems,{},GasItems[0],4) &&
                    !CanBindShortcut(Slots,GasItems,{},GasItems[0],5);
            }
            bOk&=Bind()==Initial.UtilityCapacity;
            Controller.ServerFieldUse(Ids[0]);
            bOk&=Runner->Utility==1;
            Controller.ServerFieldMove(0,Ids.Last(),uint8(EZone::Hotbar),0);
            bOk&=Controller.FieldView().UtilityCount==Initial.UtilityCapacity;
        }
    }
    else if (Verb==TEXT("largepack") && Parts.Num()==2 && Controller.FieldReady())
    {
        Controller.Wallet.Owned|=1<<PryorsTrade::Duffel5;
        Controller.Wallet.Pack=PryorsTrade::Duffel5;
        Controller.FieldTick(*Runner);
        bOk=Controller.FieldView().SlotCount==6;
    }
    else if (Verb==TEXT("vest") && Parts.Num()==2 && Controller.HasAuthority())
    {
        const int32 Ticket=FPryorsFieldProbeAccess::NextRequest(Controller);
        Controller.ServerFieldAccess(Ticket,uint8(EMode::Player),nullptr);
        Controller.UpdateMarketVest(*Runner,PryorsTrade::Harbor,true);
        const auto View=Controller.FieldView();
        const auto* Vest=View.Equipment.FindByPredicate([](const FItem& Entry){return Entry.Cell==2;});
        if (Vest && Runner->ApplyArmorPlate())
        {
            const int32 Remaining=Runner->Armor-3;
            Runner->Armor=Remaining;
            Controller.ServerFieldMove(Ticket,Vest->Id,uint8(EZone::Pack),INDEX_NONE);
            const bool Removed=Runner->Armor==0 && !Runner->PlateVest;
            Controller.ServerFieldMove(Ticket,Vest->Id,uint8(EZone::Equipment),2);
            bOk=Removed && Remaining>0 && Runner->Armor==Remaining && Runner->PlateVest==PryorsTrade::Harbor &&
                Controller.FieldView().Equipment.ContainsByPredicate([Vest](const FItem& Entry){return Entry.Id==Vest->Id;});
        }
        UE_LOG(LogTemp,Display,TEXT("FIELD_VEST ticket=%d open=%d vest=%d armor=%d result=%d"),Ticket,int32(Controller.FieldOpen()),int32(Vest!=nullptr),Runner->Armor,int32(bOk));
        Controller.UpdateMarketVest(*Runner,0,true);
        Controller.ServerFieldAccess(Ticket,0,nullptr);
    }
    else if (Verb==TEXT("road") && Parts.Num()==2 && !Runner->Ride && !Controller.FieldOpen())
    {
        FVector Road;
        FRotator Facing;
        if (ClearRoad(*Runner,Road,Facing))
        {
            Runner->StartLife(Road+Facing.RotateVector(FVector(-600,0,100)),Facing);
            Controller.SetControlRotation(Facing);
            bOk=true;
        }
    }
    else if (Verb==TEXT("house") && Parts.Num()==2) bOk=PlaceAtHouse(Controller,*Runner);
    else if (Verb==TEXT("board") && Parts.Num()==2 && Runner->HasAuthority() && !Runner->Ride)
    {
        Runner->ServerUseCar(Controller.GetControlRotation());
        bOk=Runner->Ride && !Runner->Ride->IsMotorcycle();
    }
    else if ((Verb==TEXT("car") || Verb==TEXT("carfront")) && Parts.Num()==2)
        bOk=PlaceCar(Controller,*Runner,Verb==TEXT("car"));
    else if (Verb==TEXT("carkey") && Parts.Num()==3)
        bOk=PryorsKeys::Set(EPryorsAction::Car,KeyByName(Parts[2]))!=PryorsKeys::EResult::Reserved;
    else if (Verb==TEXT("dual") && Parts.Num()==2)
    {
        using A=EPryorsAction;
        PryorsKeys::FEditor Editor;
        Editor.bAlt=true;
        bOk=true;
        for (int32 I=0;I<PryorsKeys::Count;++I)
        {
            Editor.Row=I;
            const FKey Original=PryorsKeys::Get(A(I));
            Editor.Begin();
            Editor.Capture(EKeys::O);
            bOk &= PryorsKeys::Get(A(I),true)==EKeys::O && PryorsKeys::Get(A(I))==Original;
            Editor.Clear();
            bOk &= !PryorsKeys::Get(A(I),true).IsValid();
        }
        Editor.Row=int32(A::Forward);
        Editor.Begin();
        Editor.Capture(EKeys::S);
        bOk &= Editor.bConfirm;
        Editor.Capture(EKeys::Escape);
        bOk &= PryorsKeys::Get(A::Backward)==EKeys::S;
        for (const A Action : {A::Forward,A::Inventory,A::Map})
        {
            Editor.Row=int32(Action);
            Editor.Begin();
            Editor.Capture(Action==A::Forward ? EKeys::O : Action==A::Inventory ? EKeys::RightControl : EKeys::RightShift);
        }
        PryorsKeys::Load();
        bOk &= PryorsKeys::Get(A::Forward,true)==EKeys::O && PryorsKeys::Get(A::Forward)==EKeys::W &&
            PryorsKeys::Is(A::Inventory,EKeys::RightControl) && PryorsKeys::Is(A::Map,EKeys::RightShift);
    }
    else if ((Verb==TEXT("bind") || Verb==TEXT("fast") || Verb==TEXT("altfast")) && Parts.Num()==3)
    {
        PryorsKeys::FEditor Editor;
        const auto Binding=Verb==TEXT("bind") ? EPryorsAction::Inventory : EPryorsAction::FastMove;
        Editor.bAlt=Verb==TEXT("altfast");
        Editor.Row=int32(Binding);
        Editor.Begin();
        const FKey Key=KeyByName(Parts[2]);
        bOk=Editor.Capture(Key) && !Editor.bWarning && PryorsKeys::Get(Binding,Editor.bAlt)==Key;
    }
    else if (Verb==TEXT("ctrlat") && Parts.Num()==4)
    {
        bOk=PointAt(Controller,ZoneByName(Parts[2]),FCString::Atoi(*Parts[3]));
        if (bOk) SendKey(Controller,*Client->Viewport,EKeys::LeftControl,true);
    }
    else if (Verb==TEXT("point") && Parts.Num()==4)
        bOk=PointAt(Controller,ZoneByName(Parts[2]),FCString::Atoi(*Parts[3]));
    else if (Verb==TEXT("wheel") && Parts.Num()==5)
    {
        const FKey Direction=KeyByName(Parts[4]);
        bOk=(Direction==EKeys::MouseScrollUp || Direction==EKeys::MouseScrollDown) &&
            PointAt(Controller,ZoneByName(Parts[2]),FCString::Atoi(*Parts[3]));
        if (bOk)
        {
            SendKey(Controller,*Client->Viewport,Direction,true);
            SendKey(Controller,*Client->Viewport,Direction,false);
        }
    }
    else if (Verb==TEXT("press") && Parts.Num()==5)
    {
        // Point and tap in one command, so the pointer cannot drift in between.
        const FKey Key=KeyByName(Parts[4]);
        bOk=Key.IsValid() && PointAt(Controller,ZoneByName(Parts[2]),FCString::Atoi(*Parts[3]));
        if (bOk)
        {
            SendKey(Controller,*Client->Viewport,Key,true);
            SendKey(Controller,*Client->Viewport,Key,false);
        }
    }
    else if (Verb==TEXT("pointer") && Parts.Num()==5)
    {
        bOk=PointAt(Controller,ZoneByName(Parts[2]),FCString::Atoi(*Parts[3]));
        if (bOk) SendKey(Controller,*Client->Viewport,EKeys::LeftMouseButton,Parts[4]==TEXT("on"));
    }
    else if (Verb==TEXT("key") && Parts.Num()==4)
    {
        const FKey Key=KeyByName(Parts[2]);
        if (Key.IsValid() && (Parts[3]==TEXT("on") || Parts[3]==TEXT("off")))
        {
            SendKey(Controller,*Client->Viewport,Key,Parts[3]==TEXT("on"));
            bOk=true;
        }
    }
    if (Controller.FieldPouchSpaces() && Controller.FieldOpen())
    {
        const auto Contents=Controller.FieldView();
        UE_LOG(LogTemp,Display,TEXT("FIELD_POUCH seq=%s rejected=%d ctrl=%d bag=%s pack=%s pulses=%d"),
            *Parts[0],int32(Controller.bVaultRejected),int32(Controller.IsInputKeyDown(EKeys::LeftControl)),
            *FString::JoinBy(Contents.Pouch,TEXT(","),[](const FItem& Entry){return FString::Printf(TEXT("%d@%d"),Entry.Id,Entry.Cell);}),
            *FString::JoinBy(Contents.Pack,TEXT(","),[](const FItem& Entry){return FString::Printf(TEXT("%d@%d"),Entry.Id,Entry.Cell);}),
            Contents.Pulses.Num());
    }
    State(Controller,*Runner,FCString::Atoi(*Parts[0]),bOk);
}
#endif
