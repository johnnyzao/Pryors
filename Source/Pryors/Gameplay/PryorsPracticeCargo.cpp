#include "PryorsPracticeCargo.h"
#include "PryorsSceneryMesh.h"
#include "PryorsAlpha.h"
#include "PryorsCashRules.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundAttenuation.h"
#include "UObject/StrongObjectPtr.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsLootGesture.h"
#include "PryorsSfx.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace PryorsPracticeCargo
{
    constexpr uint8 CrateKind=134, GoldKind=130;
    constexpr float RefillSeconds=30.f;
    constexpr double TrunkRadiusSq=650.*650.;
    enum EAction : uint8 { None, Take, Deliver, Collect, Deposit };

    APryorsPracticeCargo* Find(const UWorld* World)
    {
        for (TActorIterator<APryorsPracticeCargo> It(World);It;++It) return *It;
        return nullptr;
    }

    static int32 Price(const FPryorsFieldItem& Item)
    {
        if (Item.bPersonal || Item.Cell>=PryorsFieldGrid::PackLimit ||
            (Item.Kind!=CrateKind && Item.Kind!=GoldKind)) return 0;
        return PryorsFieldGrid::SaleValue(Item);
    }

    static int32 Total(const APryorsPlayerController& PC)
    {
        int32 Amount=0;
        for (const auto& Item:PC.SeizablePack()) Amount+=Price(Item);
        return Amount;
    }

    static int32 TrunkValue(const UWorld* World,const APryorsCharacter* Runner=nullptr)
    {
        if (!World) return 0;
        const FVector Target=FPryorsBlock::Origin+BuyerPoint;
        int32 Amount=0;
        for (TActorIterator<APryorsCar> It(World);It;++It)
        {
            if (It->GetVelocity().SizeSquared()>50.*50.) continue;
            if (FVector::DistSquared2D(It->GetActorLocation(),Target)>TrunkRadiusSq) continue;
            if (Runner && !It->AllowsStorage(*Runner)) continue;
            for (const auto& Item:It->FieldStock) Amount+=Price(Item);
        }
        return Amount;
    }

    static bool Near(const APryorsCharacter& Runner,const FVector& Point)
    {
        const FVector Delta=Runner.GetActorLocation()-FPryorsBlock::Origin-Point;
        return FMath::Abs(Delta.X)<=115 && Delta.Y>=-185 && Delta.Y<=-40 && FMath::Abs(Delta.Z-90)<80;
    }

    static bool NearSafe(const APryorsCharacter& Runner)
    {
        const FVector Delta=Runner.GetActorLocation()-FPryorsBlock::Origin-SafePoint;
        return FMath::Abs(Delta.Z-90)<80 && Delta.SizeSquared2D()<=185.*185.;
    }

    static FVector NearestTable(const APryorsCharacter& Runner,int32 Payment)
    {
        const FVector Local=Runner.GetActorLocation()-FPryorsBlock::Origin;
        if (Payment>0 && Payment<=500) return BuyerPoint;
        return FVector::DistSquared2D(Local,BuyerPoint)<=FVector::DistSquared2D(Local,SecondPoint) ? BuyerPoint : SecondPoint;
    }

    static EAction Focus(const APryorsPlayerController& PC,const APryorsCharacter& Runner,
        const APryorsPracticeCargo& Post)
    {
        if (!PC.FieldReady() || PC.SaleStart>=0 || Runner.GetController()!=&PC || !Runner.OnFootNow() ||
            !Runner.GetCharacterMovement()->IsMovingOnGround() || Runner.HasCase() || Runner.HandsTaken()) return None;
        if (Post.bCrateReady && Near(Runner,SourcePoint)) return Take;
        if (NearSafe(Runner) && PC.PocketCash()>0) return Deposit;
        // The window always wins inside its interaction area, even when carrying gold.
        if (PC.FencePoint(Runner)!=INDEX_NONE) return None;
        const FVector Offset=Runner.GetActorLocation()-FPryorsBlock::Origin-NearestTable(Runner,Post.Payment);
        if (FMath::Abs(Offset.Z-90)>=80 || Offset.SizeSquared2D()>180.*180. || Offset.X < -95) return None;
        if (Post.Payment>0) return Collect;
        return (Total(PC)+Post.TrunkCargo)>0 ? Deliver : None;
    }

    void Tick(APryorsPlayerController& PC,APryorsCharacter& Runner)
    {
        auto* World=PC.GetWorld();
        const auto* State=World->GetGameState<APryorsGameState>();
        if (!PC.HasAuthority() || !State || !State->Block || State->Block->bHome ||
            !PryorsAlpha::Equips(World)) return;
        auto* Post=Find(World);
        if (!Post) Post=World->SpawnActor<APryorsPracticeCargo>(FPryorsBlock::Origin,FRotator::ZeroRotator);
        if (Post)
        {
            const int32 Parked=TrunkValue(World);
            if (Post->TrunkCargo!=Parked)
            {
                Post->TrunkCargo=Parked;
                Post->ForceNetUpdate();
            }
        }
    }

    bool TryUse(APryorsPlayerController& PC,const APryorsCharacter& Runner,bool bRepeat,bool bFromKey)
    {
        const auto* Post=Find(PC.GetWorld());
        if (!Post) return false;
        const EAction Action=Focus(PC,Runner,*Post);
        if (Action==None || (bRepeat && Action!=Collect)) return false;
        if (Action==Collect && (bRepeat || bFromKey)) PC.HoldDirectLoot(true);
        PC.ServerPracticeCargo(Action);
        return true;
    }

    bool Prompt(const APryorsPlayerController& PC,const APryorsCharacter& Runner,FVector& At,FString& Label)
    {
        const auto* Post=Find(PC.GetWorld());
        if (!Post) return false;
        const EAction Action=Focus(PC,Runner,*Post);
        if (Action==None) return false;
        if (Action==Deposit)
        {
            At=FPryorsBlock::Origin+SafePoint+FVector(0,0,130);
            Label=FString::Printf(TEXT("Deposit cash   /   $%d"),PC.PocketCash());
            return true;
        }
        At=FPryorsBlock::Origin+(Action==Take ? SourcePoint : NearestTable(Runner,Post->Payment))+FVector(0,0,100);
        if (Action==Take) Label=TEXT("Take cargo");
        else if (Action==Deliver) Label=FString::Printf(TEXT("Sell cargo   /   $%d"),Total(PC)+Post->TrunkCargo);
        else Label=FString::Printf(TEXT("Take cash   /   $%d"),Post->Payment);
        return true;
    }
}

APryorsPracticeCargo::APryorsPracticeCargo()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("CargoPost"));
    Crate=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("Crate"));
    Crate->SetupAttachment(RootComponent);
    Crate->SetRelativeLocation(PryorsPracticeCargo::SourcePoint);
    Crate->SetCollisionProfileName(TEXT("BlockAll"));
    Table=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Table"));
    Table->SetupAttachment(RootComponent);
    Table->SetRelativeLocationAndRotation(PryorsPracticeCargo::BuyerPoint,FRotator(0,90,0));
    Table->SetCollisionProfileName(TEXT("BlockAll"));
    SecondTable=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SecondTable"));
    SecondTable->SetupAttachment(RootComponent);
    SecondTable->SetRelativeLocation(PryorsPracticeCargo::SecondPoint);
    SecondTable->SetCollisionProfileName(TEXT("BlockAll"));
    Safe=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("DepositSafe"));
    Safe->SetupAttachment(RootComponent);
    Safe->SetRelativeLocationAndRotation(PryorsPracticeCargo::SafePoint,FRotator(0,90,0));
    Safe->SetCollisionProfileName(TEXT("BlockAll"));
    Notes=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("PaymentBundles"));
    Notes->SetupAttachment(RootComponent);
    Notes->SetCanEverAffectNavigation(false);
    Notes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Bricks=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("PaymentBricks"));
    Bricks->SetupAttachment(RootComponent);
    Bricks->SetCanEverAffectNavigation(false);
    Bricks->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void APryorsPracticeCargo::BeginPlay()
{
    Super::BeginPlay();
    Crate->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_WoodCrate.SM_WoodCrate")));
    Table->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashTable.SM_CashTable")));
    SecondTable->SetStaticMesh(Table->GetStaticMesh());
    Safe->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_LargeSafe.SM_LargeSafe")));
    Bricks->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick.SM_CashBrick")));
    Notes->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack.SM_CashStack")));
    OnRep_Stock();
}

void APryorsPracticeCargo::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsPracticeCargo,bCrateReady);
    DOREPLIFETIME(APryorsPracticeCargo,Payment);
    DOREPLIFETIME(APryorsPracticeCargo,TrunkCargo);
}

int32 APryorsPracticeCargo::BundleCount() const
{
    return Notes->GetInstanceCount()+5*Bricks->GetInstanceCount();
}

void APryorsPracticeCargo::OnRep_Stock()
{
    Crate->SetVisibility(bCrateReady);
    Crate->SetCollisionEnabled(bCrateReady ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    // Only the exact payment replicates. The first $50k fills 100 bundles, then
    // use larger denominations to keep the two tabletops readable at high values.
    using namespace PryorsCashRules;
    const int32 AmountOnTable=FMath::Max(Payment,0);
    const int32 Excess=FMath::Max(AmountOnTable-50000,0);
    const int32 Bundles=FMath::Min(2*Slots*5,(FMath::Min(AmountOnTable,50000)+499)/500+
        Excess/5000+(Excess%5000!=0));
    Notes->SetVisibility(Bundles>0);
    if (BundleCount()==Bundles) return;
    Notes->ClearInstances();
    Bricks->ClearInstances();
    TArray<FTransform> Loose,Full;
    Loose.Reserve(8);
    Full.Reserve(Bundles/5);
    for (int32 I=0;I<Bundles;++I)
    {
        const bool Right=(I%2)!=0;
        const int32 Index=I/2;
        const int32 TableCount=(Bundles+int32(!Right))/2;
        const bool Complete=Index/5<TableCount/5;
        if (Complete && Index%5) continue;
        const auto& Place=Spots[Index/5];
        const FVector Centre=Right ? PryorsPracticeCargo::SecondPoint : PryorsPracticeCargo::BuyerPoint;
        const FVector At=Centre+FVector(Right ? -Place.Y : -Place.X,Right ? Place.X : Place.Y,
            78.+Place.Z+Thickness*(Index%5));
        FRandomStream Jitter(18174+I);
        (Complete ? Full : Loose).Emplace(FRotator(0,(Right ? 0.f : 90.f)+Jitter.FRandRange(-.35f,.35f),0),At);
    }
    if (Full.Num()) Bricks->AddInstances(Full,false,false,false);
    if (Loose.Num()) Notes->AddInstances(Loose,false,false,false);
}

void APryorsPracticeCargo::SetStock(bool bAvailable,int32 Credits)
{
    if (!HasAuthority()) return;
    if (bCrateReady && !bAvailable)
        GetWorldTimerManager().SetTimer(RefillTimer,this,&APryorsPracticeCargo::Refill,PryorsPracticeCargo::RefillSeconds,false);
    bCrateReady=bAvailable;
    Payment=Credits;
    OnRep_Stock();
    ForceNetUpdate();
}

void APryorsPracticeCargo::Refill()
{
    SetStock(true,Payment);
}

// The reach of the seller's voice: full level at the counter, gone at 12 m.
static USoundAttenuation* CounterSpace()
{
    static TStrongObjectPtr<USoundAttenuation> Space;
    if (!Space.IsValid())
    {
        Space.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
        Space->Attenuation=PryorsSfx::Direction()->Attenuation;
        Space->Attenuation.bAttenuate=true;
        Space->Attenuation.AttenuationShapeExtents=FVector(350,0,0);
        Space->Attenuation.FalloffDistance=850.f;
    }
    return Space.Get();
}

void APryorsPracticeCargo::MulticastCollect_Implementation(APryorsCharacter* Collector,int32 Amount,FVector From)
{
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender() || !Collector || Amount<=0) return;
    const int32 Pieces=FMath::Clamp((Amount+499)/500,1,6);
    if (Pieces==1)
    {
        PryorsLootGesture::Play(*Collector);
        if (PryorsSfx::CanPlay(GetWorld()))
            if (auto* Cue=PryorsSfx::Load(TEXT("LootDrag_Notes_Close")))
                UGameplayStatics::PlaySoundAtLocation(this,Cue,From,FRotator::ZeroRotator,.18f,1.f,0.f,CounterSpace());
        return;
    }
    // One stroke for each pickup, however much it is.
    const uint8 Kind=PryorsFieldGrid::Cash;
    if (PryorsLootGesture::GoesOn(*Collector)) PryorsLootGesture::Play(*Collector,1,MakeArrayView(&Kind,1));
    else PryorsLootGesture::PlayPile(*Collector,1,false);
}

void APryorsPracticeCargo::MulticastSale_Implementation(FVector At,uint8 Cue)
{
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender() || !PryorsSfx::CanPlay(GetWorld())) return;
    if (Cue==0) PryorsSfx::Menu(this,PryorsSfx::EMenu::Latch);
    else if (Cue==1)
    {
        if (auto* Land=PryorsSfx::Load(TEXT("Loot_Land")))
            UGameplayStatics::PlaySoundAtLocation(this,Land,At,FRotator::ZeroRotator,.22f,1.f,0.f,CounterSpace());
        PryorsSfx::PurchaseCue(this);
    }
    else if (Cue==2) PryorsSfx::Menu(this,PryorsSfx::EMenu::Back);
    else PryorsPracticeCargo::PlaySeller(*this,At,Cue,NextSellerLine);
}

void PryorsPracticeCargo::PlaySeller(AActor& Owner,FVector At,uint8 Cue,double& NextSellerLine)
{
    if (Owner.GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender() || !PryorsSfx::CanPlay(Owner.GetWorld())) return;
    if (Cue>=3 && Cue<=11)
    {
        const auto PlayAtCounter=[&Owner,At](const TCHAR* Name,bool bSpeech)
        {
            const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/Seller/%s.%s"),Name,Name);
            auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
            if (!Wave) return false;
            PryorsSfx::Route(Wave);
            auto Rules=PryorsSfx::Direction()->Attenuation;
            Rules.bAttenuate=true;
            Rules.AttenuationShapeExtents=FVector(350,0,0);
            Rules.FalloffDistance=850.f;
            Rules.NonSpatializedRadiusStart=Rules.NonSpatializedRadiusEnd=0.f;
            auto* Sound=NewObject<UAudioComponent>(&Owner);
            Sound->bAutoActivate=false;
            Sound->bAutoDestroy=true;
            Sound->SetSound(Wave);
            Sound->AdjustAttenuation(Rules);
            Sound->SetVolumeMultiplier(.14f);
            Sound->SetWorldLocation(At);
            if (bSpeech)
            {
                // A quick decision can precede the end of the greeting. Fade it during the next line's lead-in.
                static const FName VoiceTag(TEXT("SellerVoice"));
                if (auto* Previous=Owner.FindComponentByTag<UAudioComponent>(VoiceTag))
                {
                    Previous->ComponentTags.Remove(VoiceTag);
                    Previous->FadeOut(.045f,0.f);
                }
                Sound->ComponentTags.Add(VoiceTag);
            }
            Sound->RegisterComponent();
            Sound->Play();
            return Sound->IsPlaying();
        };
        static const TCHAR* const Lines[]={
            TEXT("Seller_Line1"),TEXT("Seller_Line2"),TEXT("Seller_Line3"),
            TEXT("Seller_Open1"),TEXT("Seller_Open2"),TEXT("Seller_Open3"),
            TEXT("Seller_Leave1"),TEXT("Seller_Leave2"),TEXT("Seller_Leave3")
        };
        // Only repeated payouts suppress a reply. Neither a greeting nor a goodbye holds up a sale.
        const bool bSale=Cue<=5;
        const bool bCash=bSale && PlayAtCounter(TEXT("Seller_Cash"),false);
        const double Now=Owner.GetWorld()->GetAudioTimeSeconds();
        const bool bVoice=(!bSale || Now>=NextSellerLine) && PlayAtCounter(Lines[Cue-3],true);
        if (bSale && bVoice) NextSellerLine=Now+2.5;
        if (FParse::Param(FCommandLine::Get(),TEXT("SellerAudioTest")))
        {
            if (bSale)
            {
                UE_LOG(LogTemp,Display,TEXT("SELLER_AUDIO cash=%d voice=%d line=%d"),int32(bCash),int32(bVoice),Cue-2);
            }
            else
            {
                UE_LOG(LogTemp,Display,TEXT("SELLER_DIALOGUE %s voice=%d"),Lines[Cue-3],int32(bVoice));
            }
        }
    }
}

void APryorsPlayerController::ServerPracticeCargo_Implementation(uint8 Action)
{
    using namespace PryorsPracticeCargo;
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    auto* Post=PryorsPracticeCargo::Find(GetWorld());
    if (!Runner || !Post || FieldAuthorityMode || Action==None || Focus(*this,*Runner,*Post)!=Action) return;
    if (Action==Take)
    {
        if (!GrantHeistItem(CrateKind)) { CityNotice(TEXT("No room for cargo"),true); return; }
        Post->SetStock(false,Post->Payment);
    }
    else if (Action==Deliver)
    {
        int32 Amount=Total(*this);
        FieldPack.RemoveAll([this](const FPryorsFieldItem& Item)
        {
            if (Price(Item)<=0) return false;
            for (int32& Key:FieldShortcuts) if (Key==Item.Id) Key=0;
            return true;
        });
        const FVector Target=FPryorsBlock::Origin+BuyerPoint;
        for (TActorIterator<APryorsCar> It(GetWorld());It;++It)
        {
            if (It->GetVelocity().SizeSquared()>50.*50. || !It->AllowsStorage(*Runner) ||
                FVector::DistSquared2D(It->GetActorLocation(),Target)>TrunkRadiusSq) continue;
            int32 CarAmount=0;
            for (const auto& Item:It->FieldStock) CarAmount+=Price(Item);
            if (CarAmount<=0) continue;
            Amount+=CarAmount;
            It->FieldStock.RemoveAll([](const FPryorsFieldItem& Item){ return Price(Item)>0; });
            It->ForceNetUpdate();
        }
        if (Amount<=0) return;
        Post->TrunkCargo=TrunkValue(GetWorld());
        Post->SetStock(Post->bCrateReady,Amount);
        Post->MulticastSale(FPryorsBlock::Origin+BuyerPoint+FVector(0,0,82),1);
        ForceNetUpdate();
    }
    else if (Action==Collect)
    {
        if (!CanReachNow(*Runner)) return;
        const int32 TakeAmount=PryorsCashRules::Take(Post->Payment);
        const FVector TableAt=FPryorsBlock::Origin+NearestTable(*Runner,Post->Payment)+FVector(0,0,82);
        if (!HasRoomFor(PryorsFieldGrid::Cash,TakeAmount))
        {
            CityNotice(TEXT("No room for cash"),true);
            return;
        }
        // The money leaves the table as the hand gets to it.
        TakeAtContact(*Runner,[this]()
        {
            auto* Table=PryorsPracticeCargo::Find(GetWorld());
            const auto* Hand=Cast<APryorsCharacter>(GetPawn());
            if (!Table || !Hand || FieldAuthorityMode || Focus(*this,*Hand,*Table)!=Collect) return false;
            const int32 Taken=PryorsCashRules::Take(Table->Payment);
            if (!Taken || !GrantFieldCash(Taken)) return false;
            Table->SetStock(Table->bCrateReady,Table->Payment-Taken);
            return true;
        });
        Post->MulticastCollect(Runner,TakeAmount,TableAt);
    }
    else if (Action==Deposit)
    {
        const int32 Amount=PocketCash();
        if (Amount<=0) return;
        if (Amount>PryorsTrade::Limit-SafeCash) { CityNotice(TEXT("Cargo safe full"),true); return; }
        FieldPack.RemoveAll([this](const FPryorsFieldItem& Item)
        {
            if (Item.Kind!=PryorsFieldGrid::Cash) return false;
            for (int32& Key:FieldShortcuts) if (Key==Item.Id) Key=0;
            return true;
        });
        SafeCash+=Amount;
        Post->MulticastSale(FPryorsBlock::Origin+SafePoint+FVector(0,0,100),1);
        CityNotice(TEXT("Cash secured in safe"));
        ForceNetUpdate();
    }
}
