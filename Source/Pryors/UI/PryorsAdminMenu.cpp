#include "PryorsAdminMenu.h"
#include "PryorsKoukiWorkshop.h"
#include "PryorsPremiumStore.h"
#include "../Commerce/PryorsLocalCommerce.h"
#include "PryorsHeistAdmin.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsHomeMode.h"
#include "PryorsNeighbourhood.h"
#include "Plantation/PryorsPlantationStore.h"
#include "PryorsBlockShop.h"
#include "PryorsAdminProp.h"
#include "PryorsAlpha.h"
#include "PryorsBlock.h"
#include "PryorsGameState.h"
#include "PryorsCity.h"
#include "PryorsGuildEmblem.h"
#include "PryorsDownRules.h"
#include "EngineUtils.h"
#include "PryorsCaldera.h"
#include "PryorsCar.h"
#include "PryorsHelicopter.h"
#include "PryorsConnection.h"
#include "PryorsShipyard.h"
#include "PryorsZingut.h"
#include "PryorsGetaway.h"
#include "PryorsFieldGrid.h"
#include "PryorsPlayerState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsSfx.h"
#include "PryorsShapes.h"
#include "PryorsStore.h"
#include "PryorsText.h"
#include "PryorsTrade.h"
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

namespace
{
    const TCHAR* const CategoryLabels[FPryorsAdminMenu::CategoryCount] = {
        TEXT("Weapons"),
        TEXT("Utilities"),
        TEXT("Equipment"),
        TEXT("Vehicles"),
        TEXT("Objects"),
        TEXT("Tests"),
        TEXT("Economy")
    };
    enum ESCAction : int32
    {
        Shop, TopUp, Grant, SetZero, Starter, SetTenK, ShowHistory, GrantAll,
        GrantPass, LevelUp, GrantClub, DeclineNext, DelayNext, Complete, Cancel, ResetProfile, Skin
    };
    constexpr const TCHAR* SCLabels[]={
        TEXT("Open store"),TEXT("Top up Pry"),TEXT("Add 500 Pry"),TEXT("Set 0 Pry"),
        TEXT("Set 850 Pry"),TEXT("Set 10000 Pry"),TEXT("Pry history"),TEXT("Unlock all finishes"),
        TEXT("Grant pass"),TEXT("Advance pass"),TEXT("Grant Club"),TEXT("Decline next payment"),
        TEXT("Delay next payment"),TEXT("Approve pending"),TEXT("Cancel pending"),TEXT("Reset Pry profile")
    };
    static_assert(UE_ARRAY_COUNT(SCLabels)==Skin);

    // Accents do not matter when searching.
    FString Plain(const FString& Source)
    {
        FString Out = Source.ToLower();
        constexpr const TCHAR* From = TEXT("\u00E1\u00E0\u00E2\u00E3\u00E9\u00EA\u00ED\u00F3\u00F4\u00F5\u00FA\u00E7");
        constexpr const TCHAR* To = TEXT("aaaaeeiooouc");
        for (TCHAR& C : Out)
            if (const TCHAR* At = FCString::Strchr(From, FChar::ToLower(C))) C = To[At - From];
        return Out;
    }

    // Keep the mesh path for spawning, even when the catalogue uses an illustrated card.
    PryorsStudio::FSubject Subject(const FPryorsAdminMenu::FEntry& Entry)
    {
        using namespace PryorsStudio;
        switch (Entry.Kind)
        {
        case FPryorsAdminMenu::WeaponDesign:
        {
            const auto& Design=Shipyard::Designs[Entry.Index & 255];
            const FString Asset=Shipyard::IsTrial(Entry.Index & 255) ? FString::Printf(TEXT("T_Weapon_%s_Trial"),Design.Id) :
                FString::Printf(TEXT("T_Weapon_%s_%d"),Design.Id,Entry.Index >> 8);
            return Card(FString::Printf(TEXT("/Game/Pryors/Art/Clay/HUD/Inventory/Weapons/V3Adaptive/%s.%s"),*Asset,*Asset));
        }
        case FPryorsAdminMenu::TestAction:
        {
            const int32 Id=Entry.Index-PryorsHeistAdmin::Item;
            if (Entry.Category==PryorsHeistAdmin::Loot && PryorsFieldInventoryUI::HasLootIcon(Id))
                return Card(PryorsFieldInventoryUI::FieldIconPath(Id));
            return {};
        }
        case FPryorsAdminMenu::SpecialFinish: return Card(Entry.AssetPath);
        case FPryorsAdminMenu::LocalEconomy:
            return Entry.Index>=Skin ? Card(Entry.AssetPath) : FSubject{};
        case FPryorsAdminMenu::CalderaUtility: return Utility(Entry.Index);
        case FPryorsAdminMenu::TradeItem:
            return PryorsTrade::TrialKit(Entry.Index) ? Card(Entry.AssetPath) : PryorsStudio::Gear(Entry.Index);
        case FPryorsAdminMenu::DrivableCar: return Car(Entry.Index);
        case FPryorsAdminMenu::CashStack: return Cash(Entry.Index);
        case FPryorsAdminMenu::AmmoStack: return Ammo(Entry.Index);
        case FPryorsAdminMenu::PouchItem: return Pouch(PryorsFieldGrid::Epic + Entry.Index);
        case FPryorsAdminMenu::CarOption: return Card(TEXT("/Game/Pryors/Art/HUD/Seats/T_Seat_Wheel.T_Seat_Wheel"));
        default: return Mesh(Entry.AssetPath);
        }
    }

    bool WearsSpecial(int32 Design)
    {
        return Design==PryorsGetaway::Design ? PryorsGetaway::Selected() : PryorsZingut::Selected();
    }

    const TCHAR* Verb(const FPryorsAdminMenu::FEntry& Entry)
    {
        if (Entry.Kind==FPryorsAdminMenu::SpecialFinish)
            return WearsSpecial(Entry.Index) ? TEXT("Original") : TEXT("Equip");
        if (Entry.Kind==FPryorsAdminMenu::LocalEconomy)
            return Entry.Index>=Skin ? TEXT("Unlock and equip") : TEXT("Use");
        if (Entry.Kind == FPryorsAdminMenu::TestAction && Entry.Index >= PryorsHeistAdmin::Open)
            return PryorsHeistAdmin::Verb(Entry.Index);
        if (Entry.Kind == FPryorsAdminMenu::TestAction) return TEXT("Use");
        if (Entry.Kind == FPryorsAdminMenu::CashStack || Entry.Kind == FPryorsAdminMenu::AmmoStack ||
            Entry.Kind == FPryorsAdminMenu::PouchItem) return TEXT("Add");
        return Entry.Kind <= FPryorsAdminMenu::TradeItem || Entry.Kind == FPryorsAdminMenu::CarOption ? TEXT("Equip") : TEXT("Spawn");
    }

    FVector SpawnPointInFront(const APryorsCharacter& Runner, float Distance, float Lift = 0.f)
    {
        FVector Forward = Runner.GetActorForwardVector();
        Forward.Z = 0.f;
        if (!Forward.Normalize()) Forward = FVector(1.f, 0.f, 0.f);
        FVector Origin = Runner.GetActorLocation() + Forward * Distance;
        if (UWorld* World = Runner.GetWorld())
        {
            FHitResult Hit;
            FCollisionQueryParams Params(SCENE_QUERY_STAT(PryorsAdminSpawn), false, &Runner);
            if (World->LineTraceSingleByChannel(Hit, Origin + FVector(0, 0, 260), Origin - FVector(0, 0, 500), ECC_WorldStatic, Params))
                Origin.Z = Hit.ImpactPoint.Z + Lift;
            else
                Origin.Z = Runner.GetActorLocation().Z - 88.f + Lift;
        }
        return Origin;
    }

}

FString FPryorsAdminMenu::SquadBot(APryorsCharacter& Runner)
{
    UWorld* World = Runner.GetWorld();
    auto* GM = World ? World->GetAuthGameMode<APryorsGameMode>() : nullptr;
    auto* Mine = Runner.GetPlayerState<APryorsPlayerState>();
    if (!GM || !Mine) return TEXT("Not available here.");
    TArray<APryorsCharacter*> Targets;
    for (TActorIterator<APryorsCharacter> It(World); It; ++It)
        if (It->IsBot() && It->BotNumber >= FPryorsBlock::LabFirst && It->BotNumber <= FPryorsBlock::LabLast)
            Targets.Add(*It);
    if (Targets.IsEmpty()) return TEXT("No test bots here. Use TestZone.");
    // A second use sends the lent bot back to its post.
    for (APryorsCharacter* Bot : Targets)
        if (Mine->Squad && Bot->SquadId() == Mine->Squad)
        {
            auto* PS = Bot->GetPlayerState<APryorsPlayerState>();
            GM->LeaveSquad(PS);
            if (PS)
            {
                PS->Squad = 0;
                PS->Profile = PryorsCity::Thief;
                PS->bEast = false;
                PS->GuildTag.Reset();
                PS->GuildLook = -1;
                PS->bGuildSigned = false;
                PS->ForceNetUpdate();
            }
            Bot->bBotEast = false;
            return TEXT("Squad bot left your squad.");
        }
    APryorsCharacter* Pick = nullptr;
    double Best = 1e12;
    for (APryorsCharacter* Bot : Targets)
    {
        if (!Bot->OnFootNow() || Bot->SquadId()) continue;
        const double D = FVector::DistSquared2D(Bot->GetActorLocation(), Runner.GetActorLocation());
        if (D < Best) { Best = D; Pick = Bot; }
    }
    auto* PS = Pick ? Pick->GetPlayerState<APryorsPlayerState>() : nullptr;
    if (!PS) return TEXT("No free test bot.");
    if (!Mine->Squad) Mine->Squad = GM->NextSquad++;
    PS->Squad = Mine->Squad;
    Pick->bBotEast = Runner.East();
    PS->Profile = Mine->Profile;
    PS->bEast = Mine->bEast;
    // Name and guild for the nametag test: the bot shows as a squad mate of the FOZ guild.
    PS->SetPlayerName(TEXT("Marujo"));
    PryorsGuildEmblem::FDesign Emblem = PryorsGuildEmblem::Defaults().Num() > 1 ? PryorsGuildEmblem::Defaults()[1] : PryorsGuildEmblem::FDesign();
    Emblem.Tag = TEXT("FOZ");
    PS->GuildTag = Emblem.Tag;
    PS->GuildLook = int32(PryorsGuildEmblem::PackLook(Emblem));
    PS->bGuildSigned = true;
    PS->ForceNetUpdate();
    Pick->GetCharacterMovement()->StopMovementImmediately();
    Pick->TeleportTo(SpawnPointInFront(Runner, 180.f, 92.f), Runner.GetActorRotation());
    UE_LOG(LogTemp, Display, TEXT("PRYORS_SQUAD admin_bot=%d squad=%d"), Pick->BotNumber, Mine->Squad);
    return TEXT("Squad bot joined. It revives you when you are knocked.");
}

FString FPryorsAdminMenu::TakeHit(APryorsCharacter& Runner)
{
    auto* GM = Runner.GetWorld() ? Runner.GetWorld()->GetAuthGameMode<APryorsGameMode>() : nullptr;
    if (!GM || Runner.Out() || APryorsGameState::Peaceful(Runner.GetWorld())) return TEXT("Not available right now.");
    if (Runner.Downed())
    {
        Runner.DownHP = PryorsDown::AfterHit(Runner.DownHP, 60);
        Runner.React(-Runner.GetActorForwardVector());
        if (Runner.DownHP <= 0) GM->Eliminate(&Runner);
        Runner.ForceNetUpdate();
        return Runner.Out() ? TEXT("Finished.") : TEXT("Hit while knocked.");
    }
    Runner.ApplyEffectiveDamage(FMath::Max(0, Runner.EffectiveHealth() - 60), Runner.Armor);
    Runner.UseStart = 0;
    Runner.React(-Runner.GetActorForwardVector());
    if (Runner.HP <= 0) GM->Fall(&Runner);
    Runner.ForceNetUpdate();
    return Runner.Out() ? TEXT("Eliminated. No squad mate standing and no syringe.") :
        Runner.Downed() ? TEXT("Knocked.") : TEXT("Hit for 60.");
}

void FPryorsAdminMenu::RefreshCatalog()
{
    Items.Reset();
    bObjectsReady = false;

    // 1. Weapons (Shipyard) — automatically reflects every registered design, once per rarity it can have,
    //    best first. Index packs the design in the low byte and the rarity above it (see WeaponOf/RarityOf).
    static const TCHAR* const Rarities[] = {TEXT("Common"), TEXT("Uncommon"), TEXT("Rare"), TEXT("Epic"), TEXT("Covert"), TEXT("Legendary")};
    static_assert(UE_ARRAY_COUNT(Rarities) == PryorsFieldGrid::RarityCount);
    for (int32 I = 0; I < Shipyard::Count; ++I)
    {
        const auto& D = Shipyard::Designs[I];
        if (Shipyard::IsTrial(I))
        {
            Items.Add({D.Name,TEXT("TestZone"),D.MeshPath(),Weapons,WeaponDesign,I | (int32(PryorsFieldGrid::Unranked) << 8)});
            continue;
        }
        for (int32 R = PryorsFieldGrid::Legendary; R >= PryorsFieldGrid::LowestRarity(I); --R)
            Items.Add({D.Name, FString::Printf(TEXT("Weapon · %s · %s"), Rarities[R], D.Finish), D.MeshPath(), Weapons, WeaponDesign, I | (R << 8)});
    }

    // 2. Utilities (Caldera) — automatically reflects every registered utility.
    for (const int32 I : Caldera::Active)
    {
        Items.Add({Caldera::Label(I), TEXT("Caldera · Equip with no cooldown"), {}, Utilities, CalderaUtility, I});
    }

    // 3. Gear & Shop items (PryorsTrade) — automatically reflects every registered pack, vest, utility and consumable.
    for (const int32 Id : {PryorsTrade::Adrenaline, PryorsTrade::Regenerator})
    {
        const auto Def = PryorsFieldGrid::Describe(uint8(Id));
        Items.Add({Def.Name, Def.Detail, FString::Printf(TEXT("/Game/Pryors/Art/Clay/HUD/Inventory/T_Field_%d_Card.T_Field_%d_Card"), Id, Id),
            Gear, TradeItem, Id});
    }
    for (int32 Id = PryorsTrade::Duffel1; Id < PryorsTrade::Count; ++Id)
    {
        if (!PryorsTrade::Valid(Id)) continue;
        const TCHAR* KindLabel = Id <= PryorsTrade::Duffel5 ? TEXT("Backpack") :
            Id <= PryorsTrade::Riverside ? TEXT("Vest") : TEXT("Consumable");
        // The shop and the field inventory call the same item by different names: the card shows both.
        // Bags and Kevlar share a name across levels. Show the rarity.
        const auto Def = PryorsFieldGrid::Describe(uint8(Id));
        const FString Field = (PryorsTrade::Wear(Id) || Id == PryorsTrade::Syringe) ? FString(Rarities[Def.Rarity]) : Def.Detail;
        const FString Label = Field.IsEmpty() || Field == PryorsTrade::ItemName(Id) ? FString(KindLabel) :
            FString::Printf(TEXT("%s · %s"), KindLabel, *Field);
        Items.Add({PryorsTrade::ItemName(Id), FString::Printf(TEXT("%s · %d cr"), *Label, PryorsTrade::Price[Id]),
            Id == PryorsTrade::Plate ? TEXT("/Game/Pryors/Equipment/ArmorPlate/SM_ArmorPlate.SM_ArmorPlate") : TEXT(""),
            Gear, TradeItem, Id});
    }

    // Cash in the backpack: one amount per picture, up to a full stack. Index is the amount.
    for (const int32 Amount : {5000, 10000, PryorsFieldGrid::CashStack})
        Items.Add({FString::Printf(TEXT("Cash · %d cr"), Amount), TEXT("Banknotes"), {}, Gear, CashStack, Amount});

    // Ammunition: one box of each calibre, straight from the field inventory table.
    for (int32 Id = 0; Id < PryorsFieldGrid::AmmoCount; ++Id)
    {
        const uint8 Kind = uint8(PryorsFieldGrid::AmmoBase + Id);
        Items.Add({PryorsFieldGrid::Describe(Kind).Name, FString::Printf(TEXT("Ammunition · ×%d"), PryorsFieldGrid::BoxUnits(Kind)),
            {}, Gear, AmmoStack, Id});
    }

    // The pouch, once per rarity, best first like the weapons.
    for (int32 Id = PryorsFieldGrid::PouchCount - 1; Id >= 0; --Id)
    {
        const auto Pouch = PryorsFieldGrid::Describe(uint8(PryorsFieldGrid::PouchBase + Id));
        Items.Add({Pouch.Name, Rarities[Pouch.Rarity], {}, Gear, PouchItem, Id});
    }

    // 4. Vehicles. The playable catalogue also feeds the garage.
    for (int32 Variant:APryorsCar::GarageCars)
        Items.Add({APryorsCar::FleetName(Variant), TEXT("Drivable · Garage"), {}, Vehicles, DrivableCar, Variant+1});
    Items.Add({TEXT("Helicopter"), TEXT("Private session only"), TEXT("/Game/Pryors/Art/Helicopter/SM_Body.SM_Body"), Vehicles, Helicopter, 0});
    Items.Add({TEXT("Armored tires"), TEXT("Nearest car · Fit or remove"), {}, Vehicles, CarOption, 0});
    Items.Add({TEXT("Kouki workshop"), TEXT("Your parked Kouki Touge"), {}, Vehicles, CarOption, 1});

    // 5. Objects: auto-discovered /Game/Pryors meshes from AssetRegistry.

    // 6. Tests — knockdown and squads, with the TestZone bots.
    Items.Add({TEXT("Squad bot"), TEXT("TestZone · Join your squad or leave it"), {}, Testing, TestAction, 0});
    Items.Add({TEXT("Take a hit"), TEXT("60 damage to yourself · Knocks you or finishes you"), {}, Testing, TestAction, 1});
    Items.Add({TEXT("Hit vest"), TEXT("Up to 60 armor damage · No health loss"), {}, Testing, TestAction, 2});
    Items.Add({TEXT("Restart practice"), TEXT("TestZone"), {}, Testing, TestAction, 3});
    Items.Add({TEXT("Clear cars"), TEXT("TestZone"), {}, Testing, TestAction, 4});
#if UE_BUILD_DEVELOPMENT
    Items.Add({TEXT("Advance plantation time by 1 hour"),TEXT("Weed plantation"),{},Testing,TestAction,121901});
    Items.Add({TEXT("Advance plantation time by 10 hours"),TEXT("Weed plantation"),{},Testing,TestAction,121910});
    Items.Add({TEXT("Day or night"),TEXT("My Base · Changes the light of the street"),{},Testing,TestAction,121920});
    Items.Add({TEXT("House: phase 1"),TEXT("My Base · Opens it again with this house"),{},Testing,TestAction,121930});
    Items.Add({TEXT("House: phase 2"),TEXT("My Base · Opens it again with this house"),{},Testing,TestAction,121931});
    Items.Add({TEXT("House: phase 3"),TEXT("My Base · Opens it again with this house"),{},Testing,TestAction,121932});
    Items.Add({TEXT("House: phase 4"),TEXT("My Base · Opens it again with this house"),{},Testing,TestAction,121934});
    Items.Add({TEXT("House: brick"),TEXT("My Base · Opens it again with this house"),{},Testing,TestAction,121935});
    Items.Add({TEXT("House: owner of the street"),TEXT("My Base · Opens it again with this house"),{},Testing,TestAction,121933});
#endif

    Items.Add({TEXT("GETAWAY"),Shipyard::Designs[PryorsGetaway::Design].Name,
        TEXT("/Game/Pryors/Art/Clay/HUD/Inventory/Weapons/V3Adaptive/T_Weapon_KA47_5"),Weapons,SpecialFinish,PryorsGetaway::Design});
    Items.Add({TEXT("ZINGUT"),Shipyard::Designs[PryorsZingut::Design].Name,
        TEXT("/Game/Pryors/Art/Clay/HUD/Inventory/Weapons/V3Adaptive/T_Weapon_VX9_5"),Weapons,SpecialFinish,PryorsZingut::Design});
    for (int32 Id=0;Id<Skin;++Id)
        Items.Add({SCLabels[Id],TEXT("Simulated Pry only"),{},Economy,LocalEconomy,Id});
    for (const auto& Product:PryorsSC::Products())
    {
        if (Product.Id>=PryorsSC::CosmeticCount) break;
        const FString Icon=FString::Printf(TEXT("/Game/Pryors/Art/Clay/HUD/Inventory/Weapons/V3Adaptive/T_Weapon_%s_5"),Shipyard::IdForName(Product.Weapon));
        Items.Add({Product.Name,Product.Weapon,Icon,Economy,LocalEconomy,Skin+Product.Id});
    }
    PryorsHeistAdmin::Append(Items);
    Filter();
}

void FPryorsAdminMenu::LoadObjects()
{
    if (bObjectsReady) return;
    auto& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry").Get();
    // Use the registry snapshot. Retry on the next visit if discovery is still running.
    bObjectsReady = !Registry.IsLoadingAssets();
    Items.RemoveAll([](const FEntry& Entry) { return Entry.Kind == AssetMesh; });
    TArray<FAssetData> Assets;
    Registry.GetAssetsByPath(TEXT("/Game/Pryors"), Assets, true, true);
    Assets.Sort([](const FAssetData& A, const FAssetData& B) { return A.AssetName.LexicalLess(B.AssetName); });
    for (const auto& Asset : Assets)
    {
        const FString Type = Asset.AssetClassPath.GetAssetName().ToString();
        if (Type != TEXT("StaticMesh") && Type != TEXT("SkeletalMesh")) continue;
        const FString Pkg = Asset.PackageName.ToString();
        if (Pkg.StartsWith(TEXT("/Game/Pryors/Art/Helicopter/"))) continue;
        // Already listed as trade items: the plate and the cocaine bag.
        if (Pkg == TEXT("/Game/Pryors/Equipment/ArmorPlate/SM_ArmorPlate") || Pkg == TEXT("/Game/Pryors/Equipment/Charcoal/SM_Charcoal") || Pkg == TEXT("/Game/Pryors/Equipment/Cocaine/SM_Cocaine")) continue;
        if (Pkg.StartsWith(TEXT("/Game/Pryors/Shipyard/")) ||
            Pkg.StartsWith(TEXT("/Game/Pryors/Caldera/"))) continue;
        FString Nice = Asset.AssetName.ToString();
        Nice.RemoveFromStart(TEXT("SM_"));
        if (Nice==TEXT("TradeTruck")) Nice=TEXT("Armoured sales truck");
        if (Nice==TEXT("LargeLocker")) Nice=TEXT("Large metal locker");
        Nice.RemoveFromStart(TEXT("SKM_"));
        Nice.ReplaceCharInline(TEXT('_'), TEXT(' '));
        Items.Add({Nice, Type == TEXT("SkeletalMesh") ? TEXT("Skeletal mesh") : TEXT("3D mesh"),
            Asset.GetSoftObjectPath().ToString(), Objects, AssetMesh, 0});
    }

}

void FPryorsAdminMenu::Filter()
{
    if (!bHeists && Tab == Objects) LoadObjects();
    const int32 Category = bHeists ? CategoryCount + Tab : Tab;
    Visible.Reset();
    // The search reads the name and the line under it, in English and in the player's language.
    const FString Wanted = Plain(Query);
    const auto Says = [&](const FString& Text)
    {
        return Plain(Text).Contains(Wanted) || Plain(PryorsText::Show(Text)).Contains(Wanted);
    };
    for (int32 I = 0; I < Items.Num(); ++I)
        if (Items[I].Category == Category && (Wanted.IsEmpty() || Says(Items[I].Name) || Says(Items[I].Detail))) Visible.Add(I);
    Row = Visible.IsEmpty() ? 0 : FMath::Clamp(Row, 0, Visible.Num() - 1);
}

void FPryorsAdminMenu::SetOpen(APryorsPlayerController& PC, bool bEnable)
{
    bOpen = bEnable;
    ConfirmResetUntil=0;
    bTyping = false;
    if (bOpen)
    {
        if (Items.IsEmpty())
        {
            RefreshCatalog();
            // In Pipas a car only comes from the machine by the snack bar.
            if (const auto* State = PC.GetWorld()->GetGameState<APryorsGameState>(); State && State->bLobby)
            {
                Items.RemoveAll([](const FEntry& Entry) { return Entry.Kind == DrivableCar || Entry.Kind == Helicopter; });
                Filter();
            }
        }
        if (auto* Runner = Cast<APryorsCharacter>(PC.GetPawn())) Runner->SuspendMatchInput();
    }
    PC.FlushPressedKeys();
    PC.bShowMouseCursor = bOpen;
    if (bOpen)
        PC.SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)
            .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    else
        PC.SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
}

int32 FPryorsAdminMenu::SpawnedCount() const
{
    int32 Count = RemoteSpawned;
    for (const auto& Ref : Spawned) Count += Ref.IsValid();
    return Count;
}

void FPryorsAdminMenu::ClearSpawned(APryorsPlayerController& PC)
{
    if (!PC.HasAuthority())
    {
        PC.ServerAdminClear();
        return;
    }
    int32 Removed = 0;
    for (auto& Ref : Spawned)
    {
        if (AActor* Actor = Ref.Get())
        {
            Actor->Destroy();
            ++Removed;
        }
    }
    Spawned.Reset();
    Status = Removed ? FString::Printf(TEXT("Removed %d spawned items."), Removed) : TEXT("No spawned items to clear.");
}

AActor* FPryorsAdminMenu::SpawnMeshInFront(APryorsPlayerController& PC, APryorsCharacter& Runner, const FString& Path, const FString& Label)
{
    if (!LoadObject<UObject>(nullptr, *Path))
    {
        Status = FString::Printf(TEXT("Mesh unavailable: %s"), *Label);
        return nullptr;
    }
    const FVector At = SpawnPointInFront(Runner, 220.f, 0.f);
    const FRotator Facing(0.f, Runner.GetActorRotation().Yaw + 180.f, 0.f);
    auto* Actor = APryorsAdminProp::Create(*PC.GetWorld(), At, Facing, Path);
    if (!Actor) return nullptr;
    Spawned.Add(Actor);
    Status = FString::Printf(TEXT("Spawned: %s"), *Label);
    return Actor;
}

void FPryorsAdminMenu::Execute(APryorsPlayerController& PC, APryorsCharacter& Runner, const FEntry& Entry, bool bForceWorldSpawn)
{
    if (Entry.Kind==Helicopter)
    {
        if (!PC.IsLocalController() || PC.GetNetMode()!=NM_Standalone || !PC.AdminMode())
        {
            Status=TEXT("Private session only");
            return;
        }
        auto* Aircraft=APryorsHelicopter::Create(*PC.GetWorld(),SpawnPointInFront(Runner,780.f),Runner.GetActorRotation().Yaw);
        if (!Aircraft) { Status=TEXT("Helicopter unavailable"); return; }
        Spawned.Add(Aircraft);
        SetOpen(PC,false);
        return;
    }
    if (Entry.Kind==SpecialFinish)
    {
        if (!PC.IsLocalController() || PC.GetNetMode()!=NM_Standalone || !PC.AdminMode()) { Status=TEXT("Private session only"); return; }
        const bool bWear=!WearsSpecial(Entry.Index);
        if (Entry.Index==PryorsGetaway::Design) PryorsGetaway::Select(bWear);
        else PryorsZingut::Select(bWear);
        Status=bWear ? Entry.Name : TEXT("Original");
        return;
    }
    if (Entry.Kind==CarOption && Entry.Index==1)
    {
        auto* Car=PryorsKoukiWorkshop::Find(PC);
        if (!Car) { Status=TEXT("Park your empty Kouki first"); return; }
        SetOpen(PC,false);
        PryorsKoukiWorkshop::Open(PC,*Car);
        return;
    }
    if (Entry.Kind==LocalEconomy)
    {
        if (!PC.IsLocalController() || PC.GetNetMode()!=NM_Standalone || !PC.AdminMode())
        {
            Status=TEXT("Private session only");
            return;
        }
        using PryorsSC::EResult;
        auto& Wallet=PryorsSC::Get();
        EResult Result=EResult::Ok;
        if (Entry.Index!=ResetProfile) ConfirmResetUntil=0;
        switch (Entry.Index)
        {
        case Shop: case TopUp: case ShowHistory:
            PryorsPremiumStore::Open(PC, Entry.Index==Shop ? 0 : Entry.Index==TopUp ? 6 : 5);
            return;
        case Grant: Result=Wallet.AddCredits(500); break;
        case SetZero: Result=Wallet.SetBalance(0); break;
        case Starter: Result=Wallet.SetBalance(850); break;
        case SetTenK: Result=Wallet.SetBalance(10000); break;
        case GrantAll: Result=Wallet.UnlockAll(); break;
        case GrantPass: Result=Wallet.Unlock(PryorsSC::PassId); break;
        case GrantClub: Result=Wallet.Unlock(PryorsSC::ClubId); break;
        case LevelUp: Result=Wallet.AdvancePass(); break;
        case DeclineNext: Wallet.SetNextPayment(EResult::Failed); break;
        case DelayNext: Wallet.SetNextPayment(EResult::Pending); break;
        case Complete: Result=Wallet.ResolvePending(true); break;
        case Cancel: Result=Wallet.ResolvePending(false); break;
        case ResetProfile:
            if (ConfirmResetUntil<FPlatformTime::Seconds())
            {
                ConfirmResetUntil=FPlatformTime::Seconds()+4;
                Status=TEXT("Repeat within 4 s to reset Pry and purchases");
                return;
            }
            ConfirmResetUntil=0;
            Result=Wallet.Reset();
            break;
        default:
            const int32 Id=Entry.Index-Skin;
            if (!Wallet.Owns(Id)) Result=Wallet.Unlock(Id);
            if (Result==EResult::Ok) Result=Wallet.SetEquipped(Id,true);
        }
        Status=PryorsSC::ResultText(Result);
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Latch);
        return;
    }
    if (Entry.Kind==TestAction && (Entry.Index==3 || Entry.Index==4))
    {
        const auto* State=PC.GetWorld()->GetGameState<APryorsGameState>();
        if (!PC.AdminMode() || !State || !State->Block)
        {
            Status=TEXT("Only available in TestZone");
            return;
        }
        const bool Restart=Entry.Index==3;
        SetOpen(PC,false);
        PC.ServerTestZonePractice(Restart ? EPryorsTestZonePractice::Restart : EPryorsTestZonePractice::ClearCars);
        return;
    }
    if (Entry.Kind == TestAction && Entry.Index == PryorsHeistAdmin::Open)
    {
        SwitchCatalog(PC, true);
        return;
    }
#if UE_BUILD_DEVELOPMENT
    if (Entry.Kind==TestAction && Entry.Index==121920)
    {
        if (!PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()) { Status=TEXT("Only in My Base"); return; }
        const bool bNight=!PryorsNeighbourhood::IsNight(*PC.GetWorld());
        PryorsNeighbourhood::SetNight(*PC.GetWorld(),bNight);
        Status=bNight ? TEXT("Night") : TEXT("Day");
        return;
    }
    if (Entry.Kind==TestAction && Entry.Index>=121930 && Entry.Index<=121935)
    {
        if (!PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()) { Status=TEXT("Only in My Base"); return; }
        PryorsNeighbourhood::Choose(Entry.Index-121930);
        SetOpen(PC,false);
        APryorsHomeMode::Travel(&PC);
        return;
    }
    if (Entry.Kind==TestAction && (Entry.Index==121901 || Entry.Index==121910))
    {
        if (!PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()) return;
        auto& Plantation=PryorsPlantation::GetStore(PryorsPlantation::LocalWallet());
        PryorsPlantation::Report Summary{};
        const auto Now=FDateTime::UtcNow().ToUnixTimestamp();
        const bool Done=Plantation.Open(Now,Summary) &&
            Plantation.Open(Now+3600*(Entry.Index-121900),Summary) && Plantation.Open(Now,Summary);
        Status=Done ? Entry.Name : FString(PryorsPlantation::StoreWarning());
        return;
    }
#endif
    if (PC.HasAuthority()) Apply(PC, Runner, Entry, bForceWorldSpawn);
    else
    {
        PC.ServerAdminItem(uint8(Entry.Kind), Entry.Index, Entry.AssetPath, Entry.Name, bForceWorldSpawn);
        Status.Reset();
    }
    PryorsStore::Fire();
    PryorsSfx::Menu(&PC, PryorsSfx::EMenu::Fire);
}

void FPryorsAdminMenu::Apply(APryorsPlayerController& PC, APryorsCharacter& Runner, const FEntry& Entry, bool bForceWorldSpawn)
{
    UWorld* World = PC.GetWorld();
    if (!World) return;

    switch (Entry.Kind)
    {
    case LocalEconomy: return;
    case WeaponDesign:
    {
        const int32 Design = Entry.Index & 0xff;
        const int32 Rarity = Entry.Index >> 8;
        if (Design >= Shipyard::Count) return;
        if (Shipyard::IsTrial(Design))
        {
            const auto* State=World->GetGameState<APryorsGameState>();
            if (!PC.AdminMode() || !State || !State->Block || State->bAlpha || !State->Block->Shop.bLab ||
                State->Block->bLobby || Rarity!=PryorsFieldGrid::Unranked ||
                !World->GetMapName().EndsWith(TEXT("TestZone")))
            {
                Status=TEXT("Only available in TestZone");
                return;
            }
            if (!bForceWorldSpawn)
            {
                if (!Runner.OnFootNow() || Runner.HasCase()) Status=TEXT("Equip on foot without the case");
                else if (PC.EquipTestZoneItem(Runner,Design,Rarity) && Runner.DesignIndex()==Design && !Runner.bHolstered)
                    Status=Runner.Reserve()<Runner.Capacity() ? FString(TEXT("Equipped. No backpack space for all spare rounds.")) :
                        FString::Printf(TEXT("Equipped: %s"),Shipyard::Designs[Design].Name);
                else Status=TEXT("Could not equip weapon. Check backpack space.");
                return;
            }
        }
        if (bForceWorldSpawn)
        {
            SpawnMeshInFront(PC, Runner, Entry.AssetPath, Entry.Name);
        }
        else if (PryorsAlpha::Active(World))
        {
            // The room's weapons live in the field inventory, the same path as the TestZone shop.
            Status = PC.EquipTestZoneItem(Runner, Design, Rarity) ? FString::Printf(TEXT("Equipped: %s"), *Entry.Name) :
                FString(TEXT("Backpack full"));
        }
        else
        {
            auto* Shop = FPryorsBlockShop::For(Runner);
            if (Shop && Shop->bLab)
            {
                if (!Runner.OnFootNow() || Runner.HasCase())
                {
                    Status = TEXT("Equip on foot without the case");
                    return;
                }
                if (!PC.EquipTestZoneItem(Runner, Design, Rarity) || Runner.DesignIndex() != Design || Runner.bHolstered)
                {
                    Status = TEXT("Could not equip weapon. Check backpack space.");
                    return;
                }
            }
            else
            {
                if (Runner.Utility) Runner.ServerUtility(0);
                Runner.bHolstered = false;
                Runner.bCompact = Shipyard::IsPistol(Design);
                (Runner.bCompact ? Runner.SidearmDesign : Runner.PrimaryDesign) = uint8(Design);
            }
            if (Shop)
            {
                Shop->Slots.AddUnique(Design);
                Shop->Selected = Design;
            }
            (Runner.bCompact ? Runner.SpareCharge : Runner.Charge) = Runner.Capacity();
            Runner.ReloadUntil = 0;
            Runner.EquipUntil = 0;
            Status = FString::Printf(TEXT("Equipped: %s (Space spawns it on the ground)"), *Entry.Name);
        }
        break;
    }

    case CalderaUtility:
        if (PC.FieldReady() &&
            !PC.GrantHeistItem(uint8(PryorsFieldGrid::UtilityBase+Entry.Index)))
        {
            Status = TEXT("Backpack full");
            break;
        }
        Runner.ServerUtility(uint8(Entry.Index + 1));
        Status = FString::Printf(TEXT("Utility ready: %s"), *Entry.Name);
        break;

    case TradeItem:
    {
        if (PryorsTrade::TrialKit(Entry.Index))
        {
            if (!PC.FieldReady() || !APryorsHomeMode::Practice(PC.GetWorld()))
                Status = TEXT("Drink this in TestZone");
            else Status = PC.GrantHeistItem(uint8(Entry.Index)) ? FString::Printf(TEXT("Added to the backpack: %s"), *Entry.Name) :
                TEXT("Backpack full");
            break;
        }
        if (bForceWorldSpawn && Entry.Index == PryorsTrade::Plate)
        {
            SpawnMeshInFront(PC, Runner, Entry.AssetPath, Entry.Name);
            break;
        }
        auto& Kit = PC.Wallet;
        if (PryorsTrade::Wear(Entry.Index))
        {
            Kit.Owned |= 1 << Entry.Index;
            if (Entry.Index <= PryorsTrade::Duffel5) Kit.Pack = Entry.Index;
            else
            {
                Kit.Vest = Entry.Index;
                PC.UpdateMarketVest(Runner,uint8(Kit.Vest),true);
            }
            if (auto* PS = Runner.GetPlayerState<APryorsPlayerState>()) PS->MarketPack = uint8(Kit.Pack);
            Status = FString::Printf(TEXT("Equipped: %s"), *Entry.Name);
        }
        else
        {
            if (!PC.FieldFitsTradeItem(uint8(Entry.Index)))
                Status = TEXT("Backpack full");
            else
            {
                Kit.Carry += PryorsTrade::Unit(Entry.Index);
                PC.FieldTick(Runner);
                Status = FString::Printf(TEXT("Added to cargo: %s"), *Entry.Name);
            }
        }
        break;
    }

    case DrivableCar:
    {
        if (PC.bAwaitingGarage || (PC.GarageVehicle.IsValid() && PC.GarageVehicle->HasRemainingRiders()))
        {
            Status=TEXT("Car delivery unavailable");
            break;
        }
        const auto* State=World->GetGameState<APryorsGameState>();
        if (State && State->Block && State->Block->Shop.bLab)
        {
            if (Entry.Index<=0 || !APryorsCar::IsGarageCar(Entry.Index-1))
                Status=TEXT("Model unavailable");
            else if (!PC.AdminMode() || !FPryorsBlockShop::Available(Runner))
                Status=TEXT("Car delivery unavailable");
            else
            {
                Status.Reset();
                State->Block->Shop.DeliverCar(PC,Entry.Index-1);
            }
            return;
        }
        const FVector At = SpawnPointInFront(Runner, 460.f, APryorsCar::IsFourWheeled(Entry.Index - 1) && !APryorsCar::HasDoorParts(Entry.Index - 1) ? 65.f : 73.f);
        const FRotator Facing(0.f, Runner.GetActorRotation().Yaw + 90.f, 0.f);
        if (auto* Car = World->SpawnActor<APryorsCar>(At, Facing))
        {
            if (!Car->SelectFleetCar(Entry.Index-1))
            {
                Car->Destroy();
                Status = TEXT("Could not load the car.");
                break;
            }
            if (auto* Previous=PC.GarageVehicle.Get(); Previous && !Previous->RetireDelivery(Car))
            {
                Car->Destroy();
                Status=TEXT("Car delivery unavailable");
                break;
            }
            Car->SetOwner(&PC);
            PC.GarageVehicle=Car;
            PryorsKoukiWorkshop::LoadLocal(PC,*Car);
            Spawned.Add(Car);
            Status = FString::Printf(TEXT("Spawned: %s"), *Entry.Name);
        }
        break;
    }

    case CarOption:
    {
        if (Entry.Index!=0) return;
        auto* Car = Runner.Ride ? Runner.Ride.Get() : APryorsCar::Near(&Runner);
        if (!Car)
        {
            Status = TEXT("Move closer to a car first.");
            break;
        }
        Car->SetArmouredTyres(!Car->bArmouredTyres);
        Status = Car->bArmouredTyres ? TEXT("Armored tires fitted.") : TEXT("Standard tires fitted.");
        break;
    }

    case CashStack:
        if (Entry.Index <= 0) return;
        if (!PC.FieldReady()) Status = TEXT("Cash needs the backpack of the city or TestZone.");
        else Status = PC.GrantFieldCash(Entry.Index) ? FString::Printf(TEXT("Added to the backpack: %d cr"), Entry.Index) :
            FString(TEXT("Backpack full"));
        break;

    case AmmoStack:
        if (Entry.Index < 0 || Entry.Index >= PryorsFieldGrid::AmmoCount) return;
        if (!PC.FieldReady()) Status = TEXT("Ammunition needs the backpack of the city or TestZone.");
        else Status = PC.GrantFieldAmmo(Entry.Index) ? FString::Printf(TEXT("Added to the backpack: %s"), *Entry.Name) :
            FString(TEXT("Backpack full"));
        break;

    case PouchItem:
        if (Entry.Index < 0 || Entry.Index >= PryorsFieldGrid::PouchCount) return;
        if (!PC.FieldReady()) Status = TEXT("The pouch needs the backpack of the city or TestZone.");
        else Status = PC.GrantFieldPouch(Entry.Index) ? FString::Printf(TEXT("Added to the backpack: %s"), *Entry.Name) :
            FString(TEXT("Backpack full"));
        break;

    case TestAction:
        if (Entry.Index == 0) Status = SquadBot(Runner);
        else if (Entry.Index == 1) Status = TakeHit(Runner);
        else if (Entry.Index == 2)
        {
            if (!Runner.HasAuthority() || Runner.Out() || Runner.Downed()) Status = TEXT("Not available right now.");
            else if (Runner.Armor <= 0) Status = TEXT("No armor left. Add a plate first.");
            else
            {
                Runner.SetHealthAfterDamage(Runner.HP, FMath::Max(0, Runner.Armor - 60));
                Runner.UseStart = 0;
                Runner.React(-Runner.GetActorForwardVector());
                Runner.ForceNetUpdate();
                Status = Runner.Armor ? TEXT("Vest hit.") : TEXT("Armor depleted.");
            }
        }
        else PryorsHeistAdmin::Apply(*this, PC, Runner, Entry.Index, SpawnPointInFront);
        break;

    case AssetMesh:
        SpawnMeshInFront(PC, Runner, Entry.AssetPath, Entry.Name);
        break;
    }
}

void FPryorsAdminMenu::SwitchCatalog(const APryorsPlayerController& PC, bool bEnter)
{
    bHeists = bEnter;
    bTyping = false;
    Query.Reset();
    Tab = INDEX_NONE;
    Choose(PC, bEnter ? 0 : int32(Testing));
}

void FPryorsAdminMenu::Choose(const APryorsPlayerController& PC, int32 NextTab)
{
    if (NextTab == Tab) return;
    Tab = NextTab;
    Row = 0;
    Status.Reset();
    Filter();
    PryorsSfx::Menu(&PC, PryorsSfx::EMenu::Tab);
}

// Letters belong to the search box while it has the caret, so the key that closes the menu can be typed.
bool FPryorsAdminMenu::Type(const APryorsPlayerController& PC, const FKey& Key)
{
    const FString Name = Key.GetFName().ToString();
    const FKey Digits[] = {EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine};
    if (Key == EKeys::BackSpace) Query.LeftChopInline(1);
    else if (Key == EKeys::Escape) { Query.Reset(); bTyping = false; }
    else if (Key == EKeys::Enter || Key == EKeys::Tab) { bTyping = false; return true; }
    else if (Query.Len() >= 24) return Name.Len() == 1;
    else if (Key == EKeys::SpaceBar) Query += TEXT(" ");
    else if (Name.Len() == 1 && FChar::IsAlpha(Name[0])) Query += Name.ToLower();
    else
    {
        int32 Digit = 0;
        while (Digit < 10 && Digits[Digit] != Key) ++Digit;
        if (Digit == 10) return false;
        Query.AppendInt(Digit);
    }
    Row = 0;
    Filter();
    // The item may live in another section.
    const int32 Count = bHeists ? PryorsHeistAdmin::TabCount : int32(CategoryCount);
    for (int32 I = 1; I < Count && Visible.IsEmpty() && !Query.IsEmpty(); ++I)
    {
        Tab = (Tab + 1) % Count;
        Filter();
    }
    return true;
}

bool FPryorsAdminMenu::Input(APryorsPlayerController& PC, const FKey& Key)
{
    auto* Runner = Cast<APryorsCharacter>(PC.GetPawn());
    if (!Runner) { SetOpen(PC, false); return true; }
    if (bTyping && Type(PC, Key)) return true;
    if (bHeists && Key == EKeys::Escape) { SwitchCatalog(PC, false); return true; }

    if (Key == EKeys::Escape || PryorsKeys::Is(EPryorsAction::Admin, Key))
    {
        SetOpen(PC, false);
        PryorsSfx::Menu(&PC, PryorsSfx::EMenu::Back);
        return true;
    }
    if (Key == EKeys::Tab)
    {
        const bool bBack = PC.IsInputKeyDown(EKeys::LeftShift) || PC.IsInputKeyDown(EKeys::RightShift);
        const int32 Count = bHeists ? PryorsHeistAdmin::TabCount : int32(CategoryCount);
        Choose(PC, (Tab + Count + (bBack ? -1 : 1)) % Count);
        return true;
    }
    const int32 Before = Row;
    if (PryorsStore::Move(Key, Row, Visible.Num()))
    {
        if (Row != Before) { Status.Reset(); PryorsSfx::Menu(&PC, PryorsSfx::EMenu::Move); }
        return true;
    }
    if (Key == EKeys::F) { bTyping = true; return true; }
    if (Key == EKeys::BackSpace)
    {
        if (!bHeists && Tab==Economy) return true;
        ClearSpawned(PC);
        PryorsSfx::Menu(&PC, PryorsSfx::EMenu::Latch);
        return true;
    }
    if (Key == EKeys::Enter || Key == EKeys::SpaceBar)
    {
        if (Visible.IsValidIndex(Row))
            Execute(PC, *Runner, Items[Visible[Row]], Key == EKeys::SpaceBar);
        return true;
    }
    if (Key == EKeys::LeftMouseButton)
    {
        PryorsStore::FPage Now;
        Page(Now);
        const auto Hit = PryorsStore::Under(Now, PryorsStore::Pointer(PC));
        bTyping = Hit.Is(PryorsStore::EZone::Search);
        switch (Hit.Zone)
        {
        case PryorsStore::EZone::Back:
            if (bHeists) { SwitchCatalog(PC, false); break; }
            SetOpen(PC, false);
            PryorsSfx::Menu(&PC, PryorsSfx::EMenu::Back);
            break;
        case PryorsStore::EZone::Tab: Choose(PC, Hit.Index); break;
        case PryorsStore::EZone::Card: Row = Hit.Index; Execute(PC, *Runner, Items[Visible[Row]], false); break;
        case PryorsStore::EZone::Action: Execute(PC, *Runner, Items[Visible[Row]], false); break;
        case PryorsStore::EZone::Second: ClearSpawned(PC); PryorsSfx::Menu(&PC, PryorsSfx::EMenu::Latch); break;
        default: break;
        }
    }
    return true;
}

void FPryorsAdminMenu::Page(PryorsStore::FPage& Out) const
{
    Out.Title = TEXT("Item inventory");
    Out.Corner = FString::Printf(TEXT("%d items   ·   %d spawned"), Visible.Num(), SpawnedCount());
    if (bHeists)
    {
        Out.Title = TEXT("Heists");
        for (const TCHAR* Label : PryorsHeistAdmin::Labels) Out.Tabs.Add(Label);
    }
    else for (const TCHAR* Label : CategoryLabels) Out.Tabs.Add(Label);
    Out.Tab = Tab;
    if (!bHeists && Tab==Economy)
    {
        Out.Title=TEXT("Economy");
        Out.Corner=FString::Printf(TEXT("%d Pry"),PryorsSC::Get().Balance());
    }
    Out.Row = Row;
    Out.bSearch = true;
    Out.bTyping = bTyping;
    Out.Query = Query;
    Out.Empty = Query.IsEmpty() ? TEXT("No items in this category.") : TEXT("No item matches your search.");
    Out.Status = Status;
    for (const int32 I : Visible)
    {
        Out.Cards.Add({Subject(Items[I]), Items[I].Name, Items[I].Detail});
        if (Items[I].Kind==SpecialFinish && WearsSpecial(Items[I].Index)) Out.Cards.Last().Mark=TEXT("Equipped");
        if (Items[I].Kind==LocalEconomy)
        {
            const int32 Id=Items[I].Index-Skin;
            Out.Cards.Last().bEmpty=Id<0;
            if (Id>=0 && PryorsSC::Get().Equipped(Id)) Out.Cards.Last().Mark=TEXT("Equipped");
        }
        if (bHeists)
        {
            auto& Card = Out.Cards.Last();
            Card.bEmpty = Card.Photo.Kind!=PryorsStudio::FSubject::Card;
            if (Items[I].Category == PryorsHeistAdmin::Sites ||
                Items[I].Category == PryorsHeistAdmin::Missions) Card.Mark = Items[I].Detail;
        }
    }
    Out.Action = [this](int32 I) { return Visible.IsValidIndex(I) ? FString(Verb(Items[Visible[I]])) : FString(); };
    if (bHeists || Tab!=Economy)
    {
        Out.Second = TEXT("Clear spawned  (Backspace)");
        Out.bSecondLive = SpawnedCount() > 0;
    }
    if (Visible.IsValidIndex(Row))
    {
        const auto& Entry = Items[Visible[Row]];
        Out.Hints.Add({TEXT("Enter"), Verb(Entry)});
        if (Entry.Kind == WeaponDesign || (Entry.Kind == TradeItem && Entry.Index == PryorsTrade::Plate))
            Out.Hints.Add({PryorsKeys::Name(EKeys::SpaceBar), TEXT("Spawn on the ground")});
    }
    Out.Hints.Add({TEXT("Tab"), TEXT("Section")});
    Out.Hints.Add({TEXT("F"), TEXT("Search")});
    Out.Hints.Add({PryorsKeys::Name(EPryorsAction::Admin), TEXT("Close")});
}

FString FPryorsAdminMenu::PhotoKey(const FEntry& Entry) { return Subject(Entry).Key(); }
