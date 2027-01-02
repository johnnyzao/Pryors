#include "PryorsFieldCache.h"
#include "PryorsSceneryMesh.h"
#include "PryorsPurpleJeweller.h"
#include "PryorsLegendaryJeweller.h"
#include "PryorsValuables.h"
#include "PryorsArc.h"
#include "PryorsFurnitureMeshes.h"
#include "PryorsGlass.h"
#include "Heists/HeistCatalog.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsSfx.h"
#include "PryorsPanelAudio.h"
#include "PryorsContact.h"
#include "PryorsLootGesture.h"
#include "PryorsTownLootRules.h"
#include "PryorsDispensary.h"
#include "PryorsPortoF2.h"
#include "PryorsTestTown.h"
#include "PryorsArena.h"
#include "PryorsMarket.h"
#include "PryorsBlock.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Misc/ScopeExit.h"
#include "TimerManager.h"
#include "Net/UnrealNetwork.h"

namespace LootRules=PryorsLootReveal;

// Only the pharmacy's glass cases and medicine cabinets expose their contents before opening.
static bool PharmacyStock(const APryorsFieldCache& Cache)
{
    if (Cache.HeistSite<=-2 && Cache.FurnitureIndex==INDEX_NONE && Cache.GetWorld() &&
        Cache.GetWorld()->GetMapName().EndsWith(TEXT("PortoGaia")))
    {
        // Standalone fixtures replicate their position, including on a late join.
        if (PryorsPortoF2::Inside(Cache.GetActorLocation())) return true;
        const FVector Local=FRotator(0,-168.735017,0).UnrotateVector(
            Cache.GetActorLocation()-FVector(-25638,-30060,2341.5922));
        if (FMath::Abs(Local.X)<1480 && Local.Y>-1240 && Local.Y<1330 &&
            Local.Z>=-1 && Local.Z<160) return true;
    }
    if (PryorsArena::Active(Cache.GetWorld()) && Cache.HeistSite<=-2)
        return PryorsFFAScene::Fixtures().ContainsByPredicate([&Cache](const PryorsTestTown::FPiece& Piece)
        {
            return Piece.At.Equals(Cache.GetActorLocation(),1.) && (Piece.Stock==PryorsTestTown::EStock::Dispensary ||
                Piece.Model==11 || Piece.Model==17);
        });
    if (Cache.FurnitureIndex!=INDEX_NONE || !Cache.GetWorld() || Cache.GetWorld()->GetMapName()!=TEXT("TestZone")) return false;
    return PryorsDispensary::Inside(Cache.GetActorLocation()-FPryorsBlock::Origin);
}

static bool PharmacyCase(const APryorsFieldCache& Cache)
{
    return (Cache.HeistSite==-13 || Cache.HeistSite==-19) && PharmacyStock(Cache);
}

namespace
{
    // A long frame (streaming, a capture) is not evidence that the viewer left.
    bool SearchInterrupted(const UWorld& World,double Last)
    {
        constexpr double Grace=.3;
        return Last<0 || World.GetTimeSeconds()-World.GetDeltaSeconds()-Last>Grace;
    }

    // Until the three drawers are imported one by one, the chest has them in a single mesh.
    bool JoinedDrawers()
    {
        const auto* Chest=PryorsFurnitureMeshes::Find(0);
        return Chest && Chest->Moves.Num()==1;
    }

    int32 RarityOf(const FPryorsFieldItem& Item)
    {
        using namespace PryorsFieldGrid;
        return IsWeapon(Item.Kind) ? ClampRarity(Item.Kind-WeaponBase,Item.Rarity) : Describe(Item.Kind).Rarity;
    }

    // Axes of the folder in the bag, from the preview (Y reflected).
    FQuat FolderTurn()
    {
        return FQuat(FMatrix(FVector(.995,0,-.0998),FVector(-.0930,.3624,-.9274),FVector(.0362,.9320,.3605),FVector::ZeroVector)).GetNormalized();
    }

    // Soft white spot, opaque in the middle.
    UTexture2D* GlowMap()
    {
        static TStrongObjectPtr<UTexture2D> Shared;
        if (Shared.IsValid()) return Shared.Get();
        constexpr int32 N=64;
        TArray<FColor> Pixels;
        Pixels.Reserve(N*N);
        for (int32 Y=0;Y<N;++Y)
            for (int32 X=0;X<N;++X)
            {
                const double Left=FMath::Clamp(1.-FVector2D((2.*X+1)/N-1,(2.*Y+1)/N-1).Size(),0.,1.);
                Pixels.Add(FColor(255,255,255,uint8(255*Left*Left*(3.-2.*Left))));
            }
        const TConstArrayView64<uint8> Bytes(reinterpret_cast<const uint8*>(Pixels.GetData()),Pixels.Num()*sizeof(FColor));
        if (auto* Map=UTexture2D::CreateTransient(N,N,PF_B8G8R8A8,NAME_None,Bytes))
        {
            Map->SRGB=false;
            Map->UpdateResource();
            Shared.Reset(Map);
        }
        return Shared.Get();
    }
}

APryorsFieldCache::APryorsFieldCache()
{
    bReplicates=true;
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=false;
    SetNetCullDistanceSquared(FMath::Square(6000.f));
    Mesh=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("Recipiente"));
    SetRootComponent(Mesh);
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
    Mesh->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Palette/M_timber.M_timber")));
}

void APryorsFieldCache::BeginPlay()
{
    Super::BeginPlay();
    OnRep_Kind();
    OnRep_Folder();
    OnRep_Furniture();
    if (HasAuthority()) Expose();
    else { OnRep_Shown(); OnRep_Dressed(); }
}

void APryorsFieldCache::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsFieldCache,Kind);
    DOREPLIFETIME(APryorsFieldCache,Title);
    DOREPLIFETIME(APryorsFieldCache,BagExpiresAt);
    DOREPLIFETIME(APryorsFieldCache,FurnitureIndex);
    DOREPLIFETIME(APryorsFieldCache,HeistSite);
    DOREPLIFETIME(APryorsFieldCache,FurnitureState);
    DOREPLIFETIME(APryorsFieldCache,OpeningUntil);
    DOREPLIFETIME(APryorsFieldCache,bDrilling);
    DOREPLIFETIME(APryorsFieldCache,bAlertLight);
    DOREPLIFETIME(APryorsFieldCache,bSearching);
    DOREPLIFETIME(APryorsFieldCache,Drawn);
    DOREPLIFETIME(APryorsFieldCache,Glow);
    DOREPLIFETIME(APryorsFieldCache,CountTurn);
    DOREPLIFETIME(APryorsFieldCache,CountSides);
    DOREPLIFETIME(APryorsFieldCache,SearchPace);
    DOREPLIFETIME(APryorsFieldCache,bBare);
    DOREPLIFETIME(APryorsFieldCache,ElectronicsDisplay);
    DOREPLIFETIME(APryorsFieldCache,OnBoards);
    DOREPLIFETIME(APryorsFieldCache,Dressed);
    DOREPLIFETIME(APryorsFieldCache,Struck);
    DOREPLIFETIME(APryorsFieldCache,Blows);
    DOREPLIFETIME(APryorsFieldCache,Damage);
    DOREPLIFETIME(APryorsFieldCache,Folder);
}

void APryorsFieldCache::ShowFolder()
{
    if (Kind!=Person || !HasAuthority()) return;
    const auto* File=Stock.FindByPredicate([](const FPryorsFieldItem& Item) { return Item.Kind==PryorsFieldGrid::PoliceFile; });
    const int32 Now=File ? File->Id : 0;
    if (Folder==Now) return;
    FlushNetDormancy();
    Folder=Now;
    OnRep_Folder();
    ForceNetUpdate();
}

void APryorsGameState::OnRep_Folders()
{
    for (TActorIterator<APryorsFieldCache> It(GetWorld());It;++It) if (It->Folder) It->OnRep_Folder();
}

void APryorsFieldCache::OnRep_Folder()
{
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    if (!Folder)
    {
        if (Paper) Paper->DestroyComponent();
        Paper=nullptr;
        return;
    }
    if (!Paper)
    {
        auto* Model=PryorsLootGesture::Model(PryorsFieldGrid::PoliceFile,1);
        if (!Model) return;
        Paper=NewObject<UPryorsSceneryMesh>(this);
        Paper->SetupAttachment(Mesh);
        Paper->SetStaticMesh(Model);
        Paper->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Paper->SetCanEverAffectNavigation(false);
        // Standing behind the notes, with the photograph to the front. The place of the approved preview, in cm.
        Paper->SetRelativeLocationAndRotation(FVector(3,-4.5,23.5),FolderTurn());
        Paper->RegisterComponent();
    }
    PryorsLootGesture::Print(*Paper,Folder);
}

void APryorsFieldCache::OnRep_Kind()
{
    if (Kind==Person || Kind==VehicleCargo)
    {
        if (UStaticMesh* DropMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Duffel/SM_Duffel_Drop.SM_Duffel_Drop")))
        {
            Mesh->EmptyOverrideMaterials();
            Mesh->SetStaticMesh(DropMesh);
            Mesh->SetWorldScale3D(FVector(1.f));
            // BeginPlay and RepNotify can both run on the receiving client.
            if (Kind==Person && GetNetMode()!=NM_DedicatedServer && !FindComponentByClass<UInstancedStaticMeshComponent>())
            {
                if (auto* Stack=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack.SM_CashStack")))
                {
                    auto* Notes=NewObject<UInstancedStaticMeshComponent>(this);
                    Notes->SetupAttachment(Mesh);
                    Notes->SetStaticMesh(Stack);
                    Notes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Notes->SetCanEverAffectNavigation(false);
                    // Same arrangement as Duffel/Drop/drop.py, in cm with Blender Y reflected.
                    for (int32 Layer=0; Layer<4; ++Layer)
                        for (double X : {-6.5,6.5})
                            for (double Y : {-3.03,3.03})
                                Notes->AddInstance(FTransform(FRotator::ZeroRotator,FVector(X,Y,13.2+1.8*Layer),FVector(.86,.86,1)));
                    Notes->AddInstance(FTransform(FRotator(0,-12,0),FVector(-8.1,-.2,20.4)));
                    Notes->AddInstance(FTransform(FRotator(0,8,0),FVector(8.1,.7,20.4)));
                    Notes->RegisterComponent();
                }
            }
        }
        else
            Mesh->SetWorldScale3D(FVector(.41,.34,.26));
    }
    else
        Mesh->SetWorldScale3D(Kind==Locker ? FVector(.40,.58,1.08) : FVector(.59,.51,.43));
    Mesh->SetVisibility(!IsProductDisplay() && Kind!=Safe && FurnitureIndex==INDEX_NONE && HeistSite>=INDEX_NONE);
}

void APryorsFieldCache::SetAlertLight(bool Enabled)
{
    if (!HasAuthority() || bAlertLight==Enabled) return;
    FlushNetDormancy();
    bAlertLight=Enabled;
    OnRep_Furniture();
    ForceNetUpdate();
}

void APryorsFieldCache::SetDrilling(bool Active)
{
    if (bDrilling==Active) return;
    FlushNetDormancy();
    bDrilling=Active;
    OnRep_Drilling();
    ForceNetUpdate();
}

void APryorsFieldCache::OnRep_Drilling()
{
    if (bDrilling)
        DrillAudio.Run(*this,GetActorLocation(),false,!HasActorBegunPlay());
    else
    {
        DrillAudio.Halt(*this);
        if (FurnitureState) HeistAudio::Play(*this,TEXT("A5"),GetActorLocation());
    }
}

void APryorsFieldCache::MulticastHeistContact_Implementation(uint8 Contact)
{
    const TCHAR* Id=Contact==1 ? TEXT("C2") : Contact==2 ? TEXT("C3") : TEXT("D1");
    HeistAudio::Play(*this,Id,GetActorLocation());
}

void APryorsFieldCache::SetFurnitureState(uint8 State)
{
    FurnitureState=State;
    OpeningUntil=0;
    OpeningBy.Reset();
    SetDrilling(false);
    // Broken by whoever opened it. A piece that is only empty keeps its glass.
    Damage=State && (Blows || Damage==2) ? 2 : 0;
    Blows=0;
    if (!State) Struck=FIntPoint::ZeroValue;
    if (!State)
    {
        // Closed again, with whatever the refill puts inside.
        Hidden.Reset();
        Shelf.Reset();
        bSearched=bSearching=false;
        Drawn=Glow=0;
        Counted=0;
        OnRep_Furniture();
        Expose();
        ForceNetUpdate();
        return;
    }
    if (State==2) Hidden.Reset();
    if (!bSearched) BeginSearch();
    Publish(Hidden.IsEmpty() ? LootRules::Stages(Shape()) : FMath::Max<int32>(Drawn,1),0);
    // The state itself changed, even when the drawers did not.
    OnRep_Furniture();
    ForceNetUpdate();
}

void APryorsFieldCache::SetBare(bool Bare)
{
    if (!HasAuthority()) return;
    Expose();
    if (bBare==Bare) return;
    bBare=Bare;
    ForceNetUpdate();
}

void APryorsFieldCache::BeginSearch()
{
    bSearched=true;
    Hidden.Reset();
    Shelf.Reset();
    Clock=LootRules::FClock();
    SearchedAt=-1;
    Drawn=0;
    // Already in plain sight.
    if (InSight()) return;
    const int32 Steps=LootRules::Stages(Shape());
    for (int32 I=0;I<Stock.Num();++I)
    {
        const int32 Step=LootRules::StageOf(I,Stock.Num(),Steps);
        Hidden.Add(Stock[I].Id);
        Shelf.Add(Stock[I].Id,uint8(Step));
    }
    SearchPace=float(Clock.Pace);
}

void APryorsFieldCache::Search()
{
    if (!HasAuthority() || Kind==Safe) return;
    // A transfer with the inventory already open also updates the physical case.
    if (ElectronicsDisplay || IsA<APryorsJewelleryCase>() || APryorsPurpleJeweller::IsCounter(*this) || PharmacyCase(*this)) Expose();
    if (!bSearched) BeginSearch();
    const double Now=GetWorld()->GetTimeSeconds(), Step=Now-SearchedAt;
    if (SearchInterrupted(*GetWorld(),SearchedAt))
    {
        Clock.Pause();
        Counted=0;
    }
    else Clock.Spent+=Step;
    SearchedAt=Now;
    int32 Opened=Drawn;
    uint8 Lit=0,Sides=2;
    int32 Counting=0;
    const bool bPerson=Kind==Person;
    while (Hidden.Num())
    {
        const auto* Item=Stock.FindByPredicate([Id=Hidden[0]](const FPryorsFieldItem& Entry){return Entry.Id==Id;});
        if (Item)
        {
            const int32 Rarity=RarityOf(*Item);
            const auto Def=PryorsFieldGrid::Describe(Item->Kind);
            if (!Clock.Reveal(Shelf.FindRef(Item->Id),LootRules::CountFor(Def.Width+Def.Height,bPerson),Opened))
            {
                if (Clock.Counts())
                {
                    Lit=uint8(Rarity+1);
                    Counting=Item->Id;
                    Sides=uint8(Def.Width+Def.Height);
                }
                break;
            }
            if (!bPerson && Hidden.Num()>1 && Shelf.FindRef(Hidden[1])<Opened)
                Clock.Next(FMath::FRandRange(LootRules::MinPause,LootRules::MaxPause));
        }
        Hidden.RemoveAt(0);
    }
    // A finished search leaves nothing closed, so the piece never reads as untouched.
    Publish(Hidden.IsEmpty() ? LootRules::Stages(Shape()) : Opened,Lit,Counting,Sides);
}

TArray<FPryorsClosedItem> APryorsFieldCache::Closed() const
{
    TArray<FPryorsClosedItem> Result;
    for (const int32 Id:Hidden)
    {
        // An unopened drawer says nothing about what it holds.
        const int32 Step=Shelf.FindRef(Id);
        if (Step>=Drawn) continue;
        const auto* Item=Stock.FindByPredicate([Id](const FPryorsFieldItem& Entry){return Entry.Id==Id;});
        if (!Item) continue;
        const auto Def=PryorsFieldGrid::Describe(Item->Kind);
        auto& Entry=Result.AddDefaulted_GetRef();
        Entry.Id=Id;
        Entry.Cell=Item->Cell;
        Entry.Width=Def.Width;
        Entry.Height=Def.Height;
        Entry.bFalling=Step==Drawn-1 && Clock.bPulling;
        if (Glow && Id==Counted)
        {
            Entry.Lit=Glow;
            Entry.Price=PryorsFieldGrid::SaleValue(*Item);
        }
    }
    return Result;
}

bool APryorsFieldCache::HidesCell(int32 Cell) const
{
    using namespace PryorsFieldGrid;
    return Hidden.Num() && Stock.ContainsByPredicate([this,Cell](const FPryorsFieldItem& Item)
    {
        if (!IsHidden(Item.Id)) return false;
        const auto Def=Describe(Item.Kind);
        const int32 X=Cell%Columns-Item.Cell%Columns, Y=Cell/Columns-Item.Cell/Columns;
        return X>=0 && X<Def.Width && Y>=0 && Y<Def.Height;
    });
}

void APryorsFieldCache::RevealAll()
{
    if (!bSearched) BeginSearch();
    Hidden.Reset();
    Publish(LootRules::Stages(Shape()),0);
}

void APryorsFieldCache::Publish(int32 Opened,uint8 Lit,int32 Item,uint8 Sides)
{
    const bool bLeft=Hidden.Num()>0;
    if (Drawn==Opened && Glow==Lit && bSearching==bLeft && Counted==Item) return;
    if (Lit && Counted!=Item) ++CountTurn;
    Counted=Item;
    CountSides=Sides;
    Drawn=uint8(Opened);
    Glow=Lit;
    bSearching=bLeft;
    OnRep_Furniture();
    ForceNetUpdate();
}

void APryorsFieldCache::SetOpening(double Until)
{
    if (Until<=0. && OpeningUntil>0. && Blows)
    {
        // Called off: the glass keeps what the fist did to it.
        const double Left=OpeningUntil-PryorsGlass::Last-GetWorld()->GetTimeSeconds();
        if (Left<=0.) Damage=2;
        else if (Blows>1 && Left<=PryorsGlass::Again) Damage=1;
    }
    Blows=0;
    OpeningUntil=Until;
    OnRep_Furniture();
    ForceNetUpdate();
}

double APryorsFieldCache::OpenSeconds() const
{
    if (FurnitureIndex==INDEX_NONE) return BayHeists::LooseSeconds(ModelId());
    return BayHeists::OneTouch(HeistSite,FurnitureIndex) ? 0. : BayHeists::ContainerAt(HeistSite,FurnitureIndex).OpenSeconds;
}

bool APryorsFieldCache::HasGlass() const { return PryorsGlass::Find(ModelId()) && HoldsLoot(); }

uint8 APryorsFieldCache::AimBlow(const APryorsCharacter& Runner,double Seconds,FVector& At)
{
    const auto* Pane=PryorsGlass::Find(ModelId());
    if (!HasAuthority() || !Pane || FurnitureState || Damage==2) return 0;
    const FTransform Space=Stand*GetActorTransform();
    const FVector From=Space.InverseTransformPosition(Runner.GetActorLocation());
    const FIntPoint Ahead=Damage ? Struck : PryorsGlass::Strike(*Pane,From,Runner.bIsCrouched,0.);
    const bool bArmed=PryorsSmash::Strikes(Runner,ModelId(),Space.TransformPosition(PryorsGlass::Point(*Pane,Ahead)));
    // A cracked pane is struck again in the same place.
    if (!Damage)
    {
        Struck=bArmed ? Ahead : PryorsGlass::Strike(*Pane,From,Runner.bIsCrouched,Runner.LeftHold() ? -PryorsGlass::Aside : PryorsGlass::Aside);
    }
    Blows=Seconds>=PryorsGlass::Twice ? 2 : 1;
    At=Space.TransformPosition(PryorsGlass::Point(*Pane,Struck));
    OnRep_Furniture();
    ForceNetUpdate();
    return uint8(ModelId())|(bArmed ? PryorsSmash::Armed : 0);
}

void APryorsFieldCache::ShowGlass()
{
    const auto* Pane=PryorsGlass::Find(ModelId());
    if (!Pane || !HoldsLoot() || GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    const double Now=GetWorld()->GetTimeSeconds();
    const auto* State=GetWorld()->GetGameState();
    // Until the glass breaks.
    const double Left=OpeningUntil-PryorsGlass::Last-(State ? State->GetServerWorldTimeSeconds() : Now);
    const bool bWaits=OpeningUntil>0. && Blows;
    const uint8 Level=Damage==2 || (bWaits && Left<=0.) ? 2 :
        Damage==1 || (bWaits && Blows>1 && Left<=PryorsGlass::Again) ? 1 : 0;
    if (bWaits && Level<2)
        GetWorldTimerManager().SetTimer(GlassTimer,this,&APryorsFieldCache::ShowGlass,
            float(FMath::Max(.002,!Level && Blows>1 ? Left-PryorsGlass::Again : Left)),false);
    else GetWorldTimerManager().ClearTimer(GlassTimer);
    const FIntPoint Point=Struck;
    auto* Intact=Panes[Pane->bTwin && Point.X>0 ? 1 : 0].Get();
    if (!Intact) return;
    if (Level && (!Shards || ShardsOf!=Point))
        if (auto* Pieces=PryorsGlass::Shatter(*Pane,Point))
        {
            if (!Shards)
            {
                Shards=NewObject<UStaticMeshComponent>(this);
                Shards->SetupAttachment(Mesh);
                Shards->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Shards->SetGenerateOverlapEvents(false);
                Shards->SetCanEverAffectNavigation(false);
                Shards->SetCastShadow(false);
                Shards->SetCullDistance(3000.f);
                // The pieces fall further than the pane itself reaches.
                Shards->SetBoundsScale(2.5f);
                Shards->RegisterComponent();
            }
            Shards->SetStaticMesh(Pieces);
            ShardPaint=Shards->CreateDynamicMaterialInstance(0,Pieces->GetMaterial(0));
            ShardsOf=Point;
        }
    if (bWaits) BlowDue=Now+Left;
    // Late arrivals find the pieces gone and only the teeth in the frame.
    const bool bFresh=bWaits ? Left>-.3 : Now-BlowDue<.6;
    if (Level==2 && GlassShown!=2) BrokeAt=bFresh ? FMath::Min(Now,Now+(bWaits ? Left : 0.)) : Now-60.;
    if (Level>GlassShown && bFresh) SoundGlass(Level==2);
    GlassShown=Level;
    const bool bShards=Level && Shards && ShardPaint && ShardsOf==Point;
    if (bShards)
    {
        ShardPaint->SetScalarParameterValue(TEXT("BrokeAt"),Level==2 ? float(BrokeAt) : 1e6f);
        ShardPaint->SetScalarParameterValue(TEXT("Crack"),float(PryorsGlass::Crack));
        Shards->SetRelativeTransform(Intact->GetRelativeTransform());
    }
    if (Shards) Shards->SetVisibility(bShards);
    Intact->SetVisibility(!Level);
}

bool APryorsFieldCache::HoldsLoot() const
{
    return FurnitureIndex==INDEX_NONE || BayHeists::ContainerAt(HeistSite,FurnitureIndex).Cells>0;
}

// G1 supplies its own fitted furniture. Keep the usual game models for loot and timing.
static bool IsFittedStation(const APryorsFieldCache& Cache)
{
    return Cache.HeistSite==9 && Cache.GetWorld() && Cache.GetWorld()->GetMapName().EndsWith(TEXT("PortoGaia"));
}

int32 APryorsFieldCache::ModelId() const
{
    if (FurnitureIndex!=INDEX_NONE) return HeistSite<0 ? INDEX_NONE : BayHeists::ModelAt(HeistSite,FurnitureIndex);
    return HeistSite<=-2 && HeistSite>=-43 ? -2-HeistSite : INDEX_NONE;
}

LootRules::EShape APryorsFieldCache::Shape() const
{
    const int32 Model=ModelId();
    // The evidence room has a drawer cabinet in place of the deposit boxes.
    return HeistSite==36 && Model==23 ? LootRules::EShape::Drawer : LootRules::Shape(Model);
}

// How far furniture is heard.
static constexpr float FurnitureNear=500.f,FurnitureReach=1400.f;
static USoundAttenuation* FurnitureRoom()
{
    static TStrongObjectPtr<USoundAttenuation> Room;
    if (!Room.IsValid())
    {
        Room.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
        Room->Attenuation.bAttenuate=Room->Attenuation.bSpatialize=true;
        // Full level for the player at the drawers, whose camera sits behind them. Gone two rooms away.
        Room->Attenuation.AttenuationShapeExtents=FVector(FurnitureNear);
        Room->Attenuation.FalloffDistance=FurnitureReach-FurnitureNear;
    }
    return Room.Get();
}

void APryorsFieldCache::PlayDrawer(const AActor& Piece,const TCHAR* Name,const FVector& At)
{
    FPryorsArc::Emit(Piece,EPryorsCue::Drawer,At,FurnitureReach);
    if (!PryorsSfx::CanPlay(Piece.GetWorld())) return;
    if (auto* Cue=PryorsSfx::Load(Name))
        UGameplayStatics::PlaySoundAtLocation(&Piece,Cue,At,FRotator::ZeroRotator,.14f,1.f,0.f,FurnitureRoom());
}

void APryorsFieldCache::SoundDrawer() const
{
    PlayDrawer(*this,Drawn%2 ? TEXT("Drawer_A") : TEXT("Drawer_B"),GetActorLocation()+FVector(0,0,60));
}

void APryorsFieldCache::SoundGlass(bool bBreaks)
{
    const auto* Pane=PryorsGlass::Find(ModelId());
    const FVector At=(Stand*GetActorTransform()).TransformPosition(PryorsGlass::Point(*Pane,Struck));
    FPryorsArc::Emit(*this,EPryorsCue::Glass,At,FurnitureReach);
    if (!PryorsSfx::CanPlay(GetWorld())) return;
    USoundWave* Cue=nullptr;
    if (bBreaks)
    {
        const double Area=(Pane->Left[1]-Pane->Left[0])*(Pane->Height[1]-Pane->Height[0]);
        Cue=UPryorsPanelAudio::GlassBreak(GetWorld(),PryorsContact::SmallPane(Area));
    }
    else
    {
        GlassTake=uint8(GlassTake ? 1+(GlassTake-1+FMath::RandRange(1,2))%3 : FMath::RandRange(1,3));
        const FString Name=FString::Printf(TEXT("Glass_Crack_%d"),GlassTake);
        Cue=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Audio/Glass/%s.%s"),*Name,*Name));
        if (Cue) PryorsSfx::Route(Cue);
    }
    if (!Cue) return;
    UGameplayStatics::PlaySoundAtLocation(this,Cue,At,
        FRotator::ZeroRotator,.14f,1.f,0.f,FurnitureRoom());
}

bool APryorsFieldCache::HasLock() const
{
    const int32 Model=ModelId();
    const auto* Set=Model==INDEX_NONE ? nullptr : PryorsFurnitureMeshes::Find(Model);
    return Set && Set->HasLock();
}

bool APryorsFieldCache::TendLock(float Delta)
{
    if (FurnitureState || GetNetMode()==NM_DedicatedServer || !HasLock()) return false;
    if (OpeningUntil>0)
    {
        const auto* State=GetWorld()->GetGameState();
        const double Now=State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
        Turned=FMath::Clamp(1.-(OpeningUntil-Now)/FMath::Clamp(OpenSeconds(),.5,LootRules::LockTime),0.,1.);
        return true;
    }
    // The door shuts before the bolts go home.
    if (Slid[0]<=0) Turned=FMath::Max(0.,Turned-Delta*3.);
    return Turned>0;
}

void APryorsFieldCache::Tick(float Delta)
{
    Super::Tick(Delta);
    const double Now=GetWorld()->GetTimeSeconds();
    if (HasAuthority() && Glow && SearchInterrupted(*GetWorld(),SearchedAt)) Publish(Drawn,0);
    bool bMoving=false;
    for (int32 Group=0;Group<Groups;++Group)
    {
        if (Settled(Group)) continue;
        bMoving=true;
        const double T=(Now-PulledAt[Group])/LootRules::Travel;
        Slid[Group]=T>=1 ? Goal[Group] : FMath::Lerp(SlidFrom[Group],Goal[Group],LootRules::Ease(T));
    }
    const double Was=Turned;
    const bool bLock=TendLock(Delta);
    if (bMoving || Turned!=Was) LayOut();
    TendGlow(Delta);
    if (!bMoving && !bLock && !Glow && Shine<=0) SetActorTickEnabled(false);
}

void APryorsFieldCache::OnRep_Furniture()
{
    const int32 Piece=ModelId();
    if (APryorsPurpleJeweller::IsCounter(*this)) APryorsPurpleJeweller::DressCounter(*this,OnBoards);
    if (HeistSite==-14 && Piece==12) PryorsLegendaryJeweller::DressCounter(*this);
    // Late arrivals take the final position. Everyone else, the server included, sees the travel.
    const bool bAtOnce=!HasActorBegunPlay();
    if (Glow && !bAtOnce) SetActorTickEnabled(true);
    if (CountTurn!=TurnSeen)
    {
        TurnSeen=CountTurn;
        LitAt=GetWorld()->GetTimeSeconds();
    }
    if (Piece==INDEX_NONE) return;
    if (FurnitureState) Turned=1;
    else if ((OpeningUntil>0 || Turned>0) && HasLock()) SetActorTickEnabled(true);
    const auto Way=Shape();
    const bool bJoined=Piece==0 && JoinedDrawers();
    for (int32 Group=0;Group<Groups;++Group)
    {
        double Wanted=FurnitureState ? LootRules::Open(Way,Group,Drawn) : 0.;
        // Until the drawers are imported one by one, the three move out together, a step for each.
        if (bJoined) Wanted=Group || !FurnitureState ? 0. : .25*Drawn;
        // The glass of the counter is broken, so nobody slides the back open.
        if (Piece==12 && HasGlass()) Wanted=0.;
        if (bAtOnce) Slid[Group]=Goal[Group]=Wanted;
        else if (Goal[Group]!=Wanted)
        {
            Goal[Group]=Wanted;
            SlidFrom[Group]=Slid[Group];
            PulledAt[Group]=GetWorld()->GetTimeSeconds();
            SetActorTickEnabled(true);
        }
    }
    if (!bAtOnce && Drawn>Heard && Piece==0) SoundDrawer();
    Heard=Drawn;
    LayOut();
}

void APryorsFieldCache::LayOut()
{
    if (IsFittedStation(*this))
    {
        Mesh->SetVisibility(false);
        return;
    }
    const bool StandalonePiece=FurnitureIndex==INDEX_NONE;
    const int32 Model=ModelId();
    if (Model==INDEX_NONE) return;
    const auto Way=Shape();
    Mesh->SetVisibility(false);
    Mesh->SetWorldScale3D(FVector::OneVector);
    const FRotator Facing(0,FurnitureIndex==1 || (HeistSite==36 && Model==23) ? 180 : 0,0);
    const double FloorOffset=StandalonePiece ? 0 : (HeistSite==36 && (Model==31 || FurnitureIndex==0)) ? 0 : HeistSite>=15 && HeistSite<25 ? 22 : HeistSite>=6 ? 50 : FurnitureIndex==1 ? 54 : 22;
    for (auto& Face:Faces) Face=FFace();
    const auto Place=[&](FFace& Face,const FVector& Centre,const FVector& Size,const FVector& Slide,bool bSwings)
    {
        if (Size.X*Size.Y*Size.Z<=Face.Size.X*Face.Size.Y*Face.Size.Z) return;
        Face={Facing.RotateVector(Centre-FVector(0,0,FloorOffset)),Size,Facing.RotateVector(Slide),bSwings};
    };
    TArray<FVector,TInlineAllocator<Groups>> Pivots;
    FBox Whole(ForceInit);
    ON_SCOPE_EXIT
    {
        // Nothing moves: items leave from the front of a shelf and from the top of anything else.
        const FVector Middle=Whole.GetCenter();
        if (Way==LootRules::EShape::Fixed && Whole.IsValid)
            Place(Faces[0],LootRules::Shelf(Model) ? FVector(Whole.Max.X-8,Middle.Y,FMath::Lerp(Whole.Min.Z,Whole.Max.Z,.6)) :
                FVector(Middle.X,Middle.Y,Whole.Max.Z),Whole.GetSize(),FVector::ZeroVector,false);
        // Two doors leave one gap, in the middle.
        if (Way==LootRules::EShape::Doors) Faces[0].Centre=(Faces[0].Centre+Faces[1].Centre)*.5;
    };
    int32 N=0, BarsLaid=0;
    const auto Part=[&](FVector Center,FVector Size,FVector Pivot,FVector Slide,double Yaw,double Pitch,bool bStock,const TCHAR* Finish)
    {
        UStaticMeshComponent* Piece=FurnitureParts.IsValidIndex(N) ? FurnitureParts[N].Get() : nullptr;
        if (!Piece)
        {
            Piece=NewObject<UPryorsSceneryMesh>(this);
            Piece->SetupAttachment(Mesh);
            Piece->SetStaticMesh(Mesh->GetStaticMesh());
            Piece->SetCanEverAffectNavigation(false);
            Piece->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            Piece->SetCollisionResponseToAllChannels(ECR_Ignore);
            Piece->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
            if (GetNetMode()!=NM_DedicatedServer)
            {
                const FString Path=FString::Printf(TEXT("/Game/Pryors/Art/Palette/M_%s.M_%s"),Finish,Finish);
                Piece->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,*Path));
            }
            Piece->RegisterComponent();
            if (FurnitureParts.IsValidIndex(N)) FurnitureParts[N]=Piece;
            else FurnitureParts.Add(Piece);
        }
        ++N;
        // The bars leave one by one.
        const int32 Gold=bStock && LootRules::Cart(Model) ? BarsLaid++ : INDEX_NONE;
        const bool bMoves=Way!=LootRules::EShape::Fixed && (!Slide.IsZero() || Yaw!=0 || Pitch!=0);
        const bool bGroups=Way==LootRules::EShape::Drawers || Way==LootRules::EShape::Doors;
        const int32 Group=!bMoves ? INDEX_NONE : !bGroups ? 0 : FMath::Min(Pivots.AddUnique(Pivot),Groups-1);
        const double Open=bMoves ? Slid[Group] : 0.;
        if (bMoves && !bStock) Place(Faces[Group],Center,Size,Slide,Yaw!=0);
        Whole+=FBox(Center-Size*.5,Center+Size*.5);
        const FRotator Swing(Pitch*Open,Yaw*Open,0);
        Piece->SetVisibility(!bStock || (Gold==INDEX_NONE ? FurnitureState!=2 : OnBoards.IsValidIndex(Gold) && OnBoards[Gold].Id));
        // Only a closed part blocks. An open door or drawer never stands in anybody's way.
        const bool bSolid=!bStock && (!bMoves || (Slid[Group]<=0 && Goal[Group]<=0));
        Piece->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
        const FVector Local=Pivot+Swing.RotateVector(Center-Pivot)+Slide*Open-FVector(0,0,FloorOffset);
        Piece->SetRelativeTransform(FTransform(Facing.Quaternion()*Swing.Quaternion(),Facing.RotateVector(Local),Size/100.));
    };
    if (HeistSite==36 && Model==23)
    {
        const FVector None=FVector::ZeroVector, Pull(30,0,0);
        Part(FVector(0,0,45),FVector(55,48,90),None,None,0,0,false,TEXT("road"));
        Part(FVector(29,0,67),FVector(3,43,42),None,Pull,0,0,false,TEXT("floor"));
        Part(FVector(32,0,67),FVector(3,15,4),None,Pull,0,0,false,TEXT("amber"));
        Part(FVector(31,0,39),FVector(18,28,8),None,Pull,0,0,true,TEXT("timber"));
        return;
    }
    if (BayHeists::HasSidePanel(HeistSite,FurnitureIndex))
    {
        const FVector Origin(0,-53,0);
        const FVector Fixed=FVector::ZeroVector;
        Part(Origin+FVector(0,0,40),FVector(5,5,80),Fixed,Fixed,0,0,false,TEXT("road"));
        Part(Origin+FVector(0,0,87),FVector(8,24,26),Fixed,Fixed,0,0,false,TEXT("floor"));
        Part(Origin+FVector(5,0,91),FVector(2,16,5),Fixed,Fixed,0,0,false,TEXT("amber"));
        // The lamp is the part just laid out, not the last one: the furniture itself comes after it.
        if (auto* Lamp=FurnitureParts[N-1].Get()) Lamp->SetVisibility(bAlertLight);
    }
    if (const auto* Set=PryorsFurnitureMeshes::Find(Model))
    {
        // Closed it is a single mesh without the hidden faces. Open it is the body plus the moving parts.
        const auto Component=[&](const TCHAR* Suffix)
        {
            UStaticMeshComponent* Piece=FurnitureParts.IsValidIndex(N) ? FurnitureParts[N].Get() : nullptr;
            if (!Piece)
            {
                Piece=NewObject<UPryorsSceneryMesh>(this);
                Piece->SetupAttachment(Mesh);
                Piece->SetCanEverAffectNavigation(false);
                Piece->SetCollisionResponseToAllChannels(ECR_Ignore);
                Piece->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
                Piece->SetStaticMesh(PryorsFurnitureMeshes::Load(*Set,Suffix));
                Piece->RegisterComponent();
                if (FurnitureParts.IsValidIndex(N)) FurnitureParts[N]=Piece;
                else FurnitureParts.Add(Piece);
            }
            ++N;
            return Piece;
        };
        const bool bLock=Set->HasLock();
        bool bOpen=bLock && Turned>0;
        for (int32 Group=0;Group<Groups;++Group) bOpen|=Slid[Group]>0;
        const bool bParts=Set->Moves.Num() && (bOpen || !Set->bClosedMesh);
        const TCHAR* Still=bParts ? Set->Body : TEXT("");
        auto* Body=Component(Still);
        if (bWhole==bParts)
        {
            Body->SetStaticMesh(PryorsFurnitureMeshes::Load(*Set,Still));
            bWhole=!bParts;
        }
        Body->SetVisibility(true);
        Body->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Body->SetRelativeLocationAndRotation(FVector(0,0,-FloorOffset),Facing);
        if (const UStaticMesh* Shown=Body->GetStaticMesh()) Whole+=Shown->GetBoundingBox();
        const auto Carry=[&](const PryorsFurnitureMeshes::FExtra& Extra)
        {
            const bool bShown=bParts || Extra.bAlways;
            if (!bShown && !FurnitureParts.IsValidIndex(N)) return;
            auto* Piece=Component(Extra.Suffix);
            Piece->SetVisibility(bShown);
            Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            double Done=Extra.From<Extra.To ? FMath::SmoothStep(Extra.From,Extra.To,Turned) : 0.;
            const bool bRides=Set->Moves.IsValidIndex(Extra.Of);
            if (bRides && !Extra.Slide.IsZero() && Goal[Extra.Of]>0) Done*=1.-FMath::SmoothStep(.7,1.,Slid[Extra.Of]/Goal[Extra.Of]);
            FQuat Turn(FVector::XAxisVector,FMath::DegreesToRadians(Extra.Roll*Done));
            FVector At=Extra.Pivot+Extra.Slide*Done;
            if (bRides)
            {
                const auto& Move=Set->Moves[Extra.Of];
                const double Out=Slid[Extra.Of];
                const FQuat Swing=FRotator(Move.Pitch*Out,Move.Yaw*Out,0).Quaternion();
                At=Move.Pivot+Swing.RotateVector(At-Move.Pivot)+Move.Slide*Out;
                Turn=Swing*Turn;
            }
            Piece->SetRelativeTransform(FTransform(Facing.Quaternion()*Turn,Facing.RotateVector(At-FVector(0,0,FloorOffset))));
        };
        Stand=FTransform(Facing,FVector(0,0,-FloorOffset));
        int32 Pane=0;
        // Always in the same order, since each component keeps its place in the list.
        for (const auto& Extra:Set->Extras)
            if (Extra.bAlways)
            {
                Carry(Extra);
                if (Pane<UE_ARRAY_COUNT(Panes)) Panes[Pane++]=FurnitureParts[N-1];
            }
        for (int32 I=0;I<Set->Moves.Num();++I)
        {
            // Nobody has opened it yet: the parts are not even created.
            if (!bParts && !FurnitureParts.IsValidIndex(N)) break;
            const auto& Move=Set->Moves[I];
            auto* Piece=Component(Move.Suffix);
            const double Out=Slid[I];
            Piece->SetVisibility(bParts && !(Move.bLifts && FurnitureState));
            // While the lock turns the door is still shut.
            Piece->SetCollisionEnabled(bLock && bParts && Slid[I]<=0 && Goal[I]<=0 ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
            const FRotator Swing(Move.Pitch*Out,Move.Yaw*Out,0);
            Piece->SetRelativeTransform(FTransform(Facing.Quaternion()*Swing.Quaternion(),
                Facing.RotateVector(Move.Pivot+Move.Slide*Out-FVector(0,0,FloorOffset))));
            if (Model==0) Trays[I]=Piece;
            if (Move.bLifts) Panes[0]=Piece;
            const UStaticMesh* Panel=Piece->GetStaticMesh();
            if (!Panel || Move.bLifts || Model==0) continue;
            // The front of a drawer, the whole of a door or lid.
            const FBox Box=Panel->GetBoundingBox();
            const bool bDrawer=Move.Slide.X>0;
            const FVector Front=bDrawer ? FVector(Box.Max.X-1.5,Box.GetCenter().Y,Box.GetCenter().Z) : Box.GetCenter();
            Place(Faces[I],Move.Pivot+Front,bDrawer ? FVector(3,Box.GetSize().Y,Box.GetSize().Z) : Box.GetSize(),
                bDrawer ? Move.Slide : FVector::ZeroVector,Move.Yaw!=0 || Move.Slide.Y!=0);
        }
        for (const auto& Extra:Set->Extras) if (!Extra.bAlways) Carry(Extra);
        if (Model==0)
            for (int32 Group=0;Group<Groups;++Group)
                Place(Faces[Group],FVector(20,0,17+28*Group),FVector(3,74,26),Set->Moves[0].Slide,false);
        ShowGlass();
        return;
    }
#include "Heists/HouseBlocks.inl"
}

bool APryorsFieldCache::IsShelf() const
{
    return IsProductDisplay() || LootRules::Shelf(ModelId()) || IsA<APryorsJewelleryCase>() || (HeistSite==-38 && PharmacyStock(*this));
}
bool APryorsFieldCache::IsCart() const { return LootRules::Cart(ModelId()); }

UStaticMeshComponent* APryorsFieldCache::Bar(int32 Place) const
{
    // The last parts of the cart in HouseBlocks.inl.
    const int32 First=FurnitureParts.Num()-Bars;
    return IsCart() && Place>=0 && Place<Bars && First>=0 ? FurnitureParts[First+Place].Get() : nullptr;
}

const FPryorsShownItem* APryorsFieldCache::FindShown(int32 Item) const
{
    return Item ? OnBoards.FindByPredicate([Item](const FPryorsShownItem& Each) { return Each.Id==Item; }) : nullptr;
}

int32 APryorsFieldCache::PickupSize() const
{
    if (IsProductDisplay() || !LootRules::Shelf(ModelId())) return 1;
    return LootRules::ShelfBatch(FMath::Max(FullShelfStock,Stock.Num()),Stock.Num());
}

void APryorsFieldCache::Expose()
{
    if (!HasAuthority() || (!InSight() && !ElectronicsDisplay && !APryorsPurpleJeweller::IsCounter(*this) && !PharmacyCase(*this))) return;
    const auto Before=OnBoards.Num();
    bool bChanged=false;
    for (auto& Each:OnBoards)
        if (Each.Id && !Stock.ContainsByPredicate([&Each](const FPryorsFieldItem& Item) { return Item.Id==Each.Id; }))
        {
            // Keep the type of the empty stand for clients entering the gallery later.
            if (APryorsPurpleJeweller::IsCounter(*this)) Each.Id=0;
            else Each=FPryorsShownItem();
            bChanged=true;
        }
    for (const auto& Item:Stock)
    {
        const bool bFull=Item.Count>=PryorsFieldGrid::CashStack;
        if (auto* Known=OnBoards.FindByPredicate([&Item](const FPryorsShownItem& Each) { return Each.Id==Item.Id; }))
        {
            // Part of a stack left.
            if (Known->bFull!=bFull) { Known->bFull=bFull; bChanged=true; }
            continue;
        }
        FullShelfStock=Stock.Num();
        const int32 Free=OnBoards.IndexOfByPredicate([](const FPryorsShownItem& Each) { return !Each.Id; });
        auto& Each=Free==INDEX_NONE ? OnBoards.AddDefaulted_GetRef() : OnBoards[Free];
        Each.Id=Item.Id;
        Each.Kind=Item.Kind;
        Each.bFull=bFull;
        bChanged=true;
    }
    if (!bChanged && Before==OnBoards.Num()) return;
    OnRep_Shown();
    ForceNetUpdate();
}

double APryorsFieldCache::BoardTop(int32 Board) const
{
    // Top of the boards of the final meshes, from chest height outwards.
    static constexpr double Books[]={113.5,79.,44.5,148.,8.}, Goods[]={110.7,74.3,38.,147.1,11.};
    // Same height as in LayOut, where the origin of a piece in a building is above its floor.
    const double Floor=FurnitureIndex==INDEX_NONE ? 0. : HeistSite>=15 && HeistSite<25 ? 22. : HeistSite>=6 ? 50. : FurnitureIndex==1 ? 54. : 22.;
    return (ModelId()==10 ? Goods : Books)[Board]-Floor;
}

FVector APryorsFieldCache::ShelfPlace(int32 Place) const
{
    // Board tops in the approved mesh files. The fourth counter position leaves the cash drawer clear.
    if (ModelId()==11) return FVector(6,(Place%4-1.5)*23.,Place<4 ? 70. : 14.);
    if (ModelId()==17) return FVector(1,(Place%3-1.)*26.,37.4+32.*(Place/3));
    if (ModelId()==36) return FVector(12,ShelfSide(Place),105.);
    const bool bShop=ModelId()==10;
    const int32 Row=bShop ? 5 : 4, Board=FMath::Min(Place/Row,Boards-1), Column=Place%Row;
    const bool bBack=FurnitureIndex==1;
    const FVector Local(bShop ? 9. : 5.,ShelfSide(Place),BoardTop(Board));
    return bBack ? FVector(-Local.X,-Local.Y,Local.Z) : Local;
}

double APryorsFieldCache::ShelfSide(int32 Place) const
{
    if (ModelId()==36) return -1.-22.*Place;
    if (IsCart()) return (Place-1)*25.;
    const bool bShop=ModelId()==10;
    const int32 Column=Place%(bShop ? 5 : 4);
    // From the middle to the ends, so a shelf with little on it does not look lopsided.
    const int32 Turn=(Column+1)/2*(Column%2 ? 1 : -1);
    return bShop ? Turn*19. : (Turn-.5)*20.;
}

int32 APryorsFieldCache::PlaceOf(int32 Item) const
{
    return Item ? OnBoards.IndexOfByPredicate([Item](const FPryorsShownItem& Each) { return Each.Id==Item; }) : INDEX_NONE;
}

TArray<int32> APryorsFieldCache::Sweep(bool bRightArm) const
{
    if (IsCart())
    {
        TArray<int32> Places, Result;
        for (int32 I=0;I<OnBoards.Num();++I) if (OnBoards[I].Id) Places.Add(I);
        Places.Sort([this,bRightArm](int32 A,int32 B) { return bRightArm ? ShelfSide(A)>ShelfSide(B) : ShelfSide(A)<ShelfSide(B); });
        for (const int32 Place:Places) Result.Add(OnBoards[Place].Id);
        return Result;
    }
    const int32 Places=ModelId()==10 ? 5 : 4;
    TArray<int32> Held[Boards];
    for (int32 I=0;I<OnBoards.Num();++I) if (OnBoards[I].Id) Held[FMath::Min(I/Places,Boards-1)].Add(I);
    int32 Left=0;
    for (int32 Board=0;Board<Boards;++Board) Left+=Held[Board].Num() || (Dressed&(1<<Board));
    TArray<int32> Result;
    for (const int32 Board:Upwards)
    {
        const bool bRow=(Dressed&(1<<Board))!=0;
        if (!bRow && Held[Board].IsEmpty()) continue;
        if (bRow) Result.Add(-1-Board);
        // The last board ends on the side of the arm that throws.
        const bool bToLeft=(--Left%2==0)!=bRightArm;
        Held[Board].Sort([this,bToLeft](int32 A,int32 B) { return bToLeft ? ShelfSide(A)<ShelfSide(B) : ShelfSide(A)>ShelfSide(B); });
        for (const int32 Place:Held[Board]) Result.Add(OnBoards[Place].Id);
    }
    return Result;
}

FVector APryorsFieldCache::ShownCentre(int32 Place) const
{
    return GetActorTransform().TransformPositionNoScale(ShelfPlace(Place)+FVector(0,0,7));
}

static bool IsVillageMarketShelf(const APryorsFieldCache& Shelf)
{
    if (Shelf.FurnitureIndex!=INDEX_NONE || Shelf.GetWorld()->GetMapName()!=TEXT("TestZone")) return false;
    const FVector Local=Shelf.GetActorLocation()-FPryorsBlock::Origin;
    return PryorsTestTown::Pieces().ContainsByPredicate([Local](const PryorsTestTown::FPiece& Piece)
    {
        return Piece.Stock==PryorsTestTown::EStock::Market && Piece.At.Equals(Local,1.);
    });
}

void APryorsFieldCache::OnRep_Shown()
{
    if (IsFittedStation(*this)) return;
    if (ElectronicsDisplay) { ShowElectronics(); return; }
    if (APryorsPurpleJeweller::IsCounter(*this))
    {
        APryorsPurpleJeweller::DressCounter(*this,OnBoards);
        return;
    }
    if (auto* Box=Cast<APryorsJewelleryCase>(this))
    {
        Box->ShowContents(OnBoards);
        return;
    }
    if (IsCart())
    {
        LayOut();
        return;
    }
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender() || (!IsShelf() && !PharmacyCase(*this))) return;
    // The local bottle is a display variant of the same tradable item. Keep other shelves unchanged.
    const bool bMarket=ModelId()==10 && IsVillageMarketShelf(*this);
    const bool bVillaShelf=ModelId()==5 && FurnitureIndex==INDEX_NONE && GetWorld()->GetMapName()==TEXT("TestZone") &&
        PryorsTestTown::Pieces().ContainsByPredicate([this](const PryorsTestTown::FPiece& Piece)
        {
            return ((Piece.Stock==PryorsTestTown::EStock::PurpleHouse || Piece.Stock==PryorsTestTown::EStock::HouseY) ||
                    Piece.Stock==PryorsTestTown::EStock::CedarEstate) &&
                (FPryorsBlock::Origin+Piece.At).Equals(GetActorLocation(),1.);
        });
    while (ShownParts.Num()<OnBoards.Num()) ShownParts.Add(nullptr);
    for (int32 I=0;I<ShownParts.Num();++I)
    {
        auto& Part=ShownParts[I];
        const bool bThere=OnBoards.IsValidIndex(I) && OnBoards[I].Id;
        // The TestZone bookcase shows the actual camera with its lens facing the room.
        const bool bCamera=bVillaShelf && bThere && OnBoards[I].Kind==PryorsTownLoot::Camera;
        UStaticMesh* Object=bCamera ? LoadObject<UStaticMesh>(nullptr,
            TEXT("/Game/Pryors/Environments/Interiors/SM_HouseCamera"),nullptr,LOAD_NoWarn|LOAD_Quiet) : nullptr;
        if (bMarket && bThere && I%5==0 && OnBoards[I].Kind==PryorsTownLoot::Bottle)
            Object=LoadObject<UStaticMesh>(nullptr,
                TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_MarketBottle"),nullptr,LOAD_NoWarn|LOAD_Quiet);
        if (bThere && PryorsFieldGrid::IsGrocery(OnBoards[I].Kind))
            Object=APryorsMarket::ProductMesh(OnBoards[I].Kind);
        if (bThere && PryorsFieldGrid::IsElectronicsGoods(OnBoards[I].Kind))
        {
            static const TCHAR* const Products[]={TEXT("headphones"),TEXT("receiver"),TEXT("speaker"),TEXT("tv")};
            Object=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Environments/Electronics/SM_Product_%s"),
                Products[OnBoards[I].Kind-PryorsFieldGrid::Headphones]));
        }
        if (bThere && !Object && PryorsArena::Active(GetWorld()))
        {
            const TCHAR* Asset=nullptr;
            switch (OnBoards[I].Kind)
            {
            case PryorsTownLoot::Phone: Asset=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_phone"); break;
            case PryorsTownLoot::Camera: Asset=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_camera"); break;
            case PryorsTownLoot::Console: Asset=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_console"); break;
            case PryorsTownLoot::Laptop: Asset=TEXT("/Game/Pryors/Environments/Electronics/SM_Product_laptop"); break;
            case PryorsTownLoot::Surgical: Asset=TEXT("/Game/Pryors/Equipment/MedicKit/SM_MedicKit_Closed"); break;
            case PryorsTownLoot::Antibiotics: Asset=TEXT("/Game/Pryors/Equipment/Pills/SM_Pills"); break;
            }
            if (Asset) Object=LoadObject<UStaticMesh>(nullptr,Asset);
        }
        if (bThere && !Object)
            Object=PryorsLootGesture::Model(OnBoards[I].Kind,OnBoards[I].bFull ? PryorsFieldGrid::CashStack : 1,ShownCentre(I));
        if (!Object)
        {
            if (Part) Part->SetVisibility(false);
            continue;
        }
        if (!Part)
        {
            Part=NewObject<UPryorsSceneryMesh>(this);
            Part->SetupAttachment(Mesh);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetCullDistance(1800.f);
            Part->RegisterComponent();
        }
        if (Part->GetStaticMesh()!=Object) Part->SetStaticMesh(Object);
        // Standing on the board, long side along it, never larger than its place.
        const FBox Box=Object->GetBoundingBox();
        FQuat Lay=PryorsLootGesture::Turn(*Object);
        const bool bAlong=Box.GetSize().X>=Box.GetSize().Y;
        // Turn lays the long side on X. Boards run along Y.
        Lay=FQuat(FVector::UpVector,UE_DOUBLE_HALF_PI)*Lay;
        double Long=bAlong ? Box.GetSize().X : Box.GetSize().Y, Deep=bAlong ? Box.GetSize().Y : Box.GetSize().X;
        // Bottles and packages show their label, which is on the front of the mesh.
        if (bCamera || PryorsFieldGrid::IsGrocery(OnBoards[I].Kind) || PryorsLootGesture::IsGoods(OnBoards[I].Kind))
        {
            Lay=FRotator(0,FurnitureIndex==1 ? 180 : 0,0).Quaternion();
            Long=Box.GetSize().Y;
            Deep=Box.GetSize().X;
        }
        const double Fit=FMath::Min(1.,FMath::Min3(17./FMath::Max(.1,Long),22./FMath::Max(.1,Deep),31./FMath::Max(.1,Box.GetSize().Z)));
        const FVector Foot=ShelfPlace(I), Centre=Box.GetCenter();
        const FVector Middle=Lay.RotateVector(FVector(Centre.X,Centre.Y,0)*Fit);
        Part->SetRelativeTransform(FTransform(Lay,FVector(Foot.X-Middle.X,Foot.Y-Middle.Y,Foot.Z-Box.Min.Z*Fit),FVector(Fit)));
        Part->SetVisibility(true);
    }
}

void APryorsFieldCache::Dress()
{
    if (!HasAuthority() || !IsShelf()) return;
    FullShelfStock=Stock.Num();
    // At refill, spread the actual dispensary stock across all five boards. Every visible item can be taken.
    if (ModelId()==36 && PharmacyStock(*this)) return;
    if (ModelId()==10 && PharmacyStock(*this))
    {
        static constexpr int32 Slots[]={1,6,10,16,20,2,7,17,0,5,11,15,21,12,22};
        if (Stock.Num()<=int32(UE_ARRAY_COUNT(Slots)))
        {
            OnBoards.Reset();
            OnBoards.SetNum(Boards*5);
            for (int32 I=0;I<Stock.Num();++I)
            {
                auto& Pack=OnBoards[Slots[I]];
                Pack.Id=Stock[I].Id;
                Pack.Kind=Stock[I].Kind;
            }
            OnRep_Shown();
        }
    }
    const int32 Places=ModelId()==10 ? 5 : 4;
    uint8 Free=(1<<Boards)-1;
    for (int32 I=0;I<OnBoards.Num();++I)
        if (OnBoards[I].Id) Free&=~(1<<FMath::Min(I/Places,Boards-1));
    Dressed=Free;
    OnRep_Dressed();
    ForceNetUpdate();
}

void APryorsFieldCache::Undress(int32 Board)
{
    if (!HasAuthority() || Board<0 || Board>=Boards || !(Dressed&(1<<Board))) return;
    Dressed&=~(1<<Board);
    OnRep_Dressed();
    ForceNetUpdate();
}

void APryorsFieldCache::OnRep_Dressed()
{
    if (IsFittedStation(*this)) return;
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender() || !IsShelf()) return;
    GetWorldTimerManager().ClearTimer(RowTimer);
    // Rows that go together leave one after the other, like the loot.
    bool bGone=false;
    for (const int32 Board:Upwards)
    {
        auto& Row=Rows[Board];
        if (!(Dressed&(1<<Board)))
        {
            if (!Row || !Row->GetVisibleFlag()) continue;
            if (bGone)
            {
                GetWorldTimerManager().SetTimer(RowTimer,this,&APryorsFieldCache::OnRep_Dressed,float(LootRules::RowGap),false);
                return;
            }
            Row->SetVisibility(false);
            bGone=true;
            continue;
        }
        if (!Row)
        {
            // Four rows of each kind, made by Tools/import_town_interiors.py. Each shelf starts at another one.
            const int32 Start=FMath::Abs(FMath::RoundToInt32((GetActorLocation().X+GetActorLocation().Y)/100.));
            const bool bMarket=ModelId()==10 && IsVillageMarketShelf(*this);
            const FString Name=bMarket ? FString::Printf(TEXT("SM_MarketRow%d"),(Start+Board)%4) :
                FString::Printf(TEXT("SM_Room_%s%d"),ModelId()==10 ? TEXT("Goods") : TEXT("Books"),(Start+Board)%4);
            const FString Package=(bMarket ? TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/") :
                TEXT("/Game/Pryors/Art/Town/"))+Name;
            if (!FPackageName::DoesPackageExist(Package)) return;
            Row=NewObject<UPryorsSceneryMesh>(this);
            Row->SetupAttachment(Mesh);
            Row->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".")+Name)));
            Row->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Row->SetGenerateOverlapEvents(false);
            Row->SetCanEverAffectNavigation(false);
            Row->SetCastShadow(false);
            Row->SetCullDistance(3000.f);
            Row->RegisterComponent();
        }
        // A gesture called off may have left it in the air.
        Row->SetRelativeTransform(FTransform(FRotator(0,FurnitureIndex==1 ? 180 : 0,0),FVector(0,0,BoardTop(Board))));
        Row->SetVisibility(true);
    }
}

TArray<int32> APryorsFieldCache::Shown() const
{
    TArray<int32> Result;
    for (const auto& Each:OnBoards) if (Each.Id) Result.Add(Each.Id);
    return Result;
}

int32 APryorsFieldCache::FaceNow() const
{
    return FMath::Clamp(int32(Drawn)-1,0,LootRules::Stages(Shape())-1);
}

FVector APryorsFieldCache::SpillPoint() const
{
    if (ModelId()==INDEX_NONE) return Mesh->Bounds.Origin+FVector(0,0,Mesh->Bounds.BoxExtent.Z);
    const int32 Group=FaceNow();
    const auto& Face=Faces[Group];
    const int32 Moving=ModelId()==0 && JoinedDrawers() ? 0 : Group;
    return GetActorTransform().TransformPositionNoScale(Face.Centre+Face.Slide*Slid[Moving]);
}

void APryorsFieldCache::TendGlow(float Delta)
{
    if (GetNetMode()==NM_DedicatedServer) return;
    // The light climbs with the reel in the window, rarity by rarity. The idle state stays dark.
    static constexpr float Levels[]={0,.2f,.4f,.8f,1,1};
    const int32 Lift=Glow ? LootRules::Climb((GetWorld()->GetTimeSeconds()-LitAt)/
        (LootRules::CountFor(CountSides,Kind==Person)*FMath::Max(.01f,SearchPace)),Glow-1).Step : 0;
    const float Wanted=Levels[Lift];
    Shine=FMath::FInterpTo(Shine,Wanted,Delta,Wanted>Shine ? 14.f : 7.f);
    if (!Glow && Shine<.01f) Shine=0;
    if (Shine<=0)
    {
        for (auto& Plane:GlowPlanes) if (Plane.IsValid()) Plane->SetVisibility(false);
        return;
    }
    if (!GlowPaint)
    {
        auto* Soft=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineMaterials/Widget3DPassThrough_Translucent"));
        auto* Sheet=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane"));
        auto* Map=GlowMap();
        if (!Soft || !Sheet || !Map) return;
        GlowPaint=UMaterialInstanceDynamic::Create(Soft,this);
        GlowPaint->SetTextureParameterValue(TEXT("SlateUI"),Map);
        GlowPaint->SetScalarParameterValue(TEXT("OpacityFromTexture"),1.f);
        GlowPaint->SetVectorParameterValue(TEXT("BackColor"),FLinearColor::Transparent);
        for (auto& Plane:GlowPlanes)
        {
            auto* Piece=NewObject<UStaticMeshComponent>(this);
            Piece->SetupAttachment(Mesh);
            Piece->SetUsingAbsoluteScale(true);
            Piece->SetStaticMesh(Sheet);
            Piece->SetMaterial(0,GlowPaint);
            Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Piece->SetCanEverAffectNavigation(false);
            Piece->SetCastShadow(false);
            Piece->RegisterComponent();
            Plane=Piece;
        }
    }
    if (Lift)
    {
        const FLinearColor Colour=PryorsFieldInventoryUI::RarityColour(Lift);
        GlowPaint->SetVectorParameterValue(TEXT("TintColorAndOpacity"),FLinearColor(Colour.R*3,Colour.G*3,Colour.B*3,Shine*.8f));
    }
    else
    {
        FLinearColor Fading;
        if (GlowPaint->GetVectorParameterValue(FName(TEXT("TintColorAndOpacity")),Fading))
            GlowPaint->SetVectorParameterValue(TEXT("TintColorAndOpacity"),Fading.CopyWithNewOpacity(Shine*.8f));
    }
    const auto& Face=Faces[FaceNow()];
    const bool bPiece=ModelId()!=INDEX_NONE;
    const FTransform Here(GetActorQuat(),SpillPoint());
    const double Wide=bPiece ? FMath::Clamp(Face.Size.Y*.9,20.,120.) : 50.;
    // Behind a door the light fills the opening. In a drawer it lies inside and rises above the front.
    const double High=Face.bSwings ? FMath::Clamp(Face.Size.Z*.7,20.,90.) : 30.;
    const bool bDrawer=!Face.Slide.IsZero();
    const FVector Back=bDrawer ? -Face.Slide.GetSafeNormal() : FVector::ZeroVector;
    const FVector Lying=Face.bSwings ? FVector(0,0,2-Face.Size.Z*.5) : Back*14+FVector(0,0,bDrawer ? 7 : 2);
    const FVector Standing=Face.bSwings ? FVector::ZeroVector : Back*10+FVector(0,0,bDrawer ? 20 : 14);
    if (auto* Pool=GlowPlanes[0].Get())
    {
        Pool->SetWorldTransform(FTransform(GetActorQuat(),Here.TransformPosition(Lying),FVector(.27,Wide/100,1)));
        Pool->SetVisibility(true);
    }
    if (auto* Beam=GlowPlanes[1].Get())
    {
        // Upright, facing the front of the piece.
        Beam->SetWorldTransform(FTransform(GetActorQuat()*FRotator(-90,0,0).Quaternion(),Here.TransformPosition(Standing),FVector(High/100,Wide/100,1)));
        Beam->SetVisibility(true);
    }
}

const TCHAR* APryorsFieldCache::Label(EKind Type)
{
    switch (Type)
    {
    case House: return TEXT("House");
    case Locker: return TEXT("Locker");
    case Crate: return TEXT("Crate");
    case Safe: return TEXT("Safe");
    case VehicleCargo: return TEXT("Trunk");
    case Person: return TEXT("Personal loot");
    }
    return TEXT("Loot");
}

FVector APryorsFieldCache::Handle() const
{
    return GetActorLocation()+FVector(0,0,FurnitureIndex==INDEX_NONE && HeistSite<=-2 ? 45. : 0.);
}

APryorsFieldCache* APryorsFieldCache::Create(UWorld& World,EKind Type,const FVector& Position,
    const FString& Name,TArray<FPryorsFieldItem> Contents,FRotator Rotation)
{
    const FTransform Transform(Rotation,Position);
    auto* Box=World.SpawnActorDeferred<APryorsFieldCache>(StaticClass(),Transform,nullptr,nullptr,
        ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (!Box) return nullptr;
    Box->Kind=Type;
    Box->Title=Name;
    Box->Stock=MoveTemp(Contents);
    if (Type==Person) Box->BagExpiresAt=World.GetTimeSeconds()+BagLifetime;
    Box->ShowFolder();
    Box->FinishSpawning(Transform);
    if (Type==Person) Box->SetLifeSpan(BagLifetime);
    else if (Type==VehicleCargo) Box->SetLifeSpan(120.f);
    return Box;
}
