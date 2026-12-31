#include "PryorsPurpleJeweller.h"
#include "PryorsSceneryMesh.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsFieldGrid.h"
#include "PryorsHomeDoors.h"
#include "PryorsInteraction.h"
#include "PryorsTownLootRules.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"

namespace PurpleGallery
{
    namespace Loot=PryorsTownLoot;

    struct FArticle
    {
        const TCHAR* Mesh;
        const TCHAR* Stand;
        const TCHAR* Action;
        uint8 Kind;
        FVector Aim;
    };
    const FArticle Watch{TEXT("Goods/SM_PJ_Watch"),TEXT("Goods/SM_PJ_WatchStand"),TEXT("Take watch"),Loot::Watch,{0,-5,12}};
    const FArticle Steel{TEXT("Stock/SM_PJ_SteelWatch"),Watch.Stand,Watch.Action,Loot::Watch,Watch.Aim};
    const FArticle Chain{TEXT("Goods/SM_PJ_Necklace"),TEXT("Goods/SM_PJ_NecklaceStand"),TEXT("Take necklace"),Loot::Necklace,{0,-8,11}};
    const FArticle Pearls{TEXT("Stock/SM_PJ_PearlNecklace"),Chain.Stand,Chain.Action,Loot::Necklace,Chain.Aim};
    const FArticle Ring{TEXT("Stock/SM_PJ_Ring"),TEXT("Stock/SM_PJ_RingStand"),TEXT("Take ring"),Loot::Ring,{0,0,5}};
    const FArticle Stones{TEXT("Goods/SM_PJ_Diamonds"),TEXT("Goods/SM_PJ_DiamondsStand"),TEXT("Take diamonds"),Loot::Diamonds,{0,-1,4}};
    const FArticle Bar{TEXT("Stock/SM_PJ_GoldBar"),nullptr,TEXT("Take gold bar"),Loot::GoldBar,{0,0,2.25}};
    const FArticle Cash{TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick"),nullptr,TEXT("Take cash"),Loot::Cash,{0,0,4.5}};
    const FArticle Door{TEXT("Building/SM_PurpleJeweller_Door"),nullptr,TEXT("Open door"),0,{0,0,115}};

    struct FTarget
    {
        const FArticle* Article;
        FVector Base;
        double Yaw;
        FVector Aim() const { return Base+FRotator(0,Yaw,0).RotateVector(Article->Aim); }
    };

    const TArray<FTarget>& Targets()
    {
        static const TArray<FTarget> List=[]()
        {
            TArray<FTarget> Out;
            Out.Add({&Door,{0,-1400,4},0});
            const FArticle* Row[]={&Watch,&Ring,&Chain,&Pearls,&Stones,&Steel};
            int32 Variant=0;
            for (double X:{-1210.,-780.,-350.,350.,780.,1210.})
            {
                for (int32 I=0;I<6;++I)
                    Out.Add({Row[(I+Variant)%6],{X-140+56*I,-1340,82},0});
                ++Variant;
            }
            for (double Side:{-1.,1.})
                for (double Y:{-900.,-350.,200.})
                    for (double Z:{83.,144.})
                    {
                        for (int32 I=0;I<6;++I)
                            Out.Add({Row[(I+Variant)%6],{Side*1445,Y-140+56*I,Z},-90*Side});
                        Variant+=2;
                    }
            for (int32 I=0;I<6;++I)
                Out.Add({Row[I],{-1140.+56*I,1340,99},0});
            Out.Add({&Stones,{-60,1340,99},0});
            Out.Add({&Pearls,{0,1340,99},0});
            Out.Add({&Steel,{60,1340,99},0});
            for (int32 I=0;I<6;++I)
                Out.Add({I%3==1 ? &Cash : &Bar,{860.+56*I,1340,99},0});
            return Out;
        }();
        return List;
    }

    UStaticMesh* ShopMesh(const TCHAR* Part)
    {
        const FString Package=Part[0]=='/' ? FString(Part) : FString(TEXT("/Game/Pryors/Environments/PurpleJeweller/"))+Part;
        return LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".")+FPackageName::GetShortName(Package)));
    }

    UStaticMeshComponent* Display(AActor& Owner,const TCHAR* Part,const FVector& Point,double Yaw=0.,double Scale=1.)
    {
        auto* Mesh=NewObject<UPryorsSceneryMesh>(&Owner);
        Mesh->SetupAttachment(Owner.GetRootComponent());
        Mesh->SetStaticMesh(ShopMesh(Part));
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Mesh->SetGenerateOverlapEvents(false);
        Mesh->SetCanEverAffectNavigation(false);
        Mesh->SetCullDistance(2600.f);
        Mesh->SetAbsolute(true,true,true);
        Mesh->SetWorldTransform(FTransform(FRotator(0,Yaw,0),Point,FVector(Scale)));
        Mesh->RegisterComponent();
        return Mesh;
    }

    const FArticle* InCase(uint8 Kind,int32 Place)
    {
        switch (Kind)
        {
        case Loot::Ring: return &Ring;
        case Loot::GoldBar: return &Bar;
        case Loot::Diamonds: return &Stones;
        case Loot::Watch: return Place ? &Steel : &Watch;
        case Loot::Necklace: return Place ? &Pearls : &Chain;
        default: return nullptr;
        }
    }
}

APryorsPurpleJeweller::APryorsPurpleJeweller()
{
    bReplicates=true;
    SetNetCullDistanceSquared(FMath::Square(6000.f));
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Anchor")));
    for (int32 I=0;I<2;++I)
    {
        auto* Leaf=CreateDefaultSubobject<UPryorsSceneryMesh>(I ? TEXT("EastDoor") : TEXT("WestDoor"));
        Leaf->SetupAttachment(GetRootComponent());
        Leaf->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        Leaf->SetGenerateOverlapEvents(false);
        Leaf->SetCanEverAffectNavigation(false);
        Leaf->SetRelativeRotation(FRotator(0,I ? 0 : 180,0));
        Leaves[I]=Leaf;
    }
}

FVector APryorsPurpleJeweller::Centre()
{
    return FPryorsBlock::Origin+FVector(0,13200,0);
}

bool APryorsPurpleJeweller::Inside(FVector WorldPoint,double Border)
{
    const FVector P=WorldPoint-Centre();
    return FMath::Abs(P.X)<1500.+Border && FMath::Abs(P.Y)<1410.+Border && P.Z>=-10. && P.Z<435.;
}

APryorsPurpleJeweller* APryorsPurpleJeweller::Find(UWorld* World)
{
    for (TActorIterator<APryorsPurpleJeweller> It(World);It;++It) return *It;
    return nullptr;
}

void APryorsPurpleJeweller::Build(AActor& Owner)
{
    UWorld* World=Owner.GetWorld();
    if (World->GetNetMode()==NM_Client || !World->GetMapName().EndsWith(TEXT("TestZone")) || Find(World)) return;
    World->SpawnActor<APryorsPurpleJeweller>(Centre(),FRotator::ZeroRotator);
}

void APryorsPurpleJeweller::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsPurpleJeweller,Taken);
    DOREPLIFETIME(APryorsPurpleJeweller,UsedAt);
}

void APryorsPurpleJeweller::BeginPlay()
{
    Super::BeginPlay();
    using namespace PurpleGallery;
    for (auto* Leaf:{Leaves[0].Get(),Leaves[1].Get()}) Leaf->SetStaticMesh(ShopMesh(Door.Mesh));
    RefreshDoor();
    if (HasAuthority()) Taken.SetNumZeroed((Targets().Num()+7)/8);
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    Goods.SetNum(Targets().Num());
    for (int32 I=1;I<Goods.Num();++I)
    {
        const auto& T=Targets()[I];
        if (T.Article->Stand) Display(*this,T.Article->Stand,Centre()+T.Base,T.Yaw);
        Goods[I]=Display(*this,T.Article->Mesh,Centre()+T.Base,T.Yaw);
        Goods[I]->ComponentTags.Add(FName(TEXT("JewellerLoose"),I+1));
    }
    RefreshStock();
}

bool APryorsPurpleJeweller::IsCounter(const APryorsFieldCache& Counter)
{
    return Counter.HeistSite==-14 && Inside(Counter.GetActorLocation());
}

void APryorsPurpleJeweller::DressCounter(APryorsFieldCache& Counter,const TArray<FPryorsShownItem>& Items)
{
    if (!FApp::CanEverRender() || Counter.GetNetMode()==NM_DedicatedServer) return;
    using namespace PurpleGallery;
    for (int32 I=0;I<4;++I)
    {
        const FName Tag(TEXT("JewellerPiece"),I+1);
        auto* Mesh=Counter.FindComponentByTag<UStaticMeshComponent>(Tag);
        const auto* Article=Items.IsValidIndex(I) ? InCase(Items[I].Kind,I) : nullptr;
        if (!Mesh && Article)
        {
            const FVector At=Counter.GetActorLocation()+FVector(-54.+36*I,0,61.5);
            if (Article->Stand) Display(Counter,Article->Stand,At,0,.88);
            Mesh=Display(Counter,Article->Mesh,At,0,Article->Stand ? .88 : 1.);
            Mesh->ComponentTags.Add(Tag);
        }
        if (Mesh) Mesh->SetVisibility(Article && Items[I].Id!=0);
    }
}

FVector APryorsPurpleJeweller::Focus(int32 Slot)
{
    return Centre()+PurpleGallery::Targets()[Slot].Aim();
}

bool APryorsPurpleJeweller::CanReach(const APryorsCharacter& Runner,int32 Slot) const
{
    if (!PurpleGallery::Targets().IsValidIndex(Slot)) return false;
    if (Slot)
    {
        if (UsedAt<=0 || !Inside(Runner.GetActorLocation()) || !Taken.IsValidIndex(Slot/8) ||
            (Taken[Slot/8]&(1<<(Slot%8)))) return false;
    }
    else if (UsedAt>0) return false;
    const FVector At=Focus(Slot);
    if (!Runner.OnFootNow() || Runner.HasCase() || Runner.Consuming || Runner.UseStart>0 ||
        Runner.UnlockEnd>Runner.Clock() || FVector::DistSquared(Runner.GetActorLocation(),At)>FMath::Square(180.)) return false;
    FCollisionQueryParams Trace(SCENE_QUERY_STAT(PurpleJewellerReach),false,&Runner);
    Trace.AddIgnoredActor(this);
    return !GetWorld()->LineTraceTestByChannel(Runner.GetPawnViewLocation(),At,ECC_Visibility,Trace);
}

int32 APryorsPurpleJeweller::Nearby(const APryorsCharacter& Runner)
{
    if (!Inside(Runner.GetActorLocation(),190.)) return INDEX_NONE;
    const auto* Shop=Find(Runner.GetWorld());
    if (!Shop) return INDEX_NONE;
    const FPryorsInteractionRay Ray(Runner);
    int32 Best=INDEX_NONE;
    double Score=DBL_MAX;
    for (int32 I=0;I<PurpleGallery::Targets().Num();++I)
    {
        const FVector At=Focus(I);
        if (FVector::DistSquared(Runner.GetActorLocation(),At)>FMath::Square(180.)) continue;
        const double Hit=Ray.Score(At,I ? FVector(17,17,17) : FVector(136,10,120));
        if (Hit>=Score || !Shop->CanReach(Runner,I)) continue;
        Score=Hit;
        Best=I;
    }
    return Best;
}

const TCHAR* APryorsPurpleJeweller::Prompt(int32 Slot,const APryorsPlayerController& Player,bool& bLocked)
{
    bLocked=!Slot && !Player.FieldCarries(PryorsFieldGrid::PurpleHouseKey);
    return bLocked ? TEXT("Purple key required") : PurpleGallery::Targets()[Slot].Article->Action;
}

void APryorsPurpleJeweller::Use(APryorsPlayerController& Player,int32 Slot)
{
    auto* Runner=Cast<APryorsCharacter>(Player.GetPawn());
    if (!HasAuthority() || !Runner || !Player.FieldReady() || !CanReach(*Runner,Slot)) return;
    if (!Slot)
    {
        bool bLocked=false;
        const TCHAR* Action=Prompt(Slot,Player,bLocked);
        if (bLocked)
        {
            Player.CityNotice(Action,true);
            return;
        }
        UsedAt=FMath::Max(.001,GetWorld()->GetTimeSeconds());
        RefreshDoor();
    }
    else
    {
        if (!Player.CanReachNow(*Runner)) return;
        const uint8 Kind=PurpleGallery::Targets()[Slot].Article->Kind;
        if (!Player.HasRoomFor(Kind,Kind==PryorsFieldGrid::Cash ? 1500 : 1))
        {
            Player.CityNotice(TEXT("Backpack full"),true);
            return;
        }
        // The piece leaves its place as the hand gets to it. Somebody else may have been quicker.
        Player.TakeAtContact(*Runner,[Shop=TWeakObjectPtr<APryorsPurpleJeweller>(this),&Player,Slot,Kind]()
        {
            auto* Gallery=Shop.Get();
            const auto* Hand=Cast<APryorsCharacter>(Player.GetPawn());
            if (!Gallery || !Hand || !Player.FieldReady() || !Gallery->CanReach(*Hand,Slot)) return false;
            if (!(Kind==PryorsFieldGrid::Cash ? Player.GrantFieldCash(1500) : Player.GrantHeistItem(Kind)))
            {
                Player.CityNotice(TEXT("Backpack full"),true);
                return false;
            }
            Gallery->Taken[Slot/8]|=1<<(Slot%8);
            Gallery->RefreshStock();
            Gallery->ForceNetUpdate();
            return true;
        });
        Runner->ShowLoot(Kind);
        return;
    }
    ForceNetUpdate();
}

void APryorsPurpleJeweller::RefreshStock()
{
    for (int32 I=1;I<Goods.Num();++I)
        if (Goods[I]) Goods[I]->SetVisibility(!Taken.IsValidIndex(I/8) || !(Taken[I/8]&(1<<(I%8))));
}

void APryorsPurpleJeweller::RefreshDoor()
{
    const auto* State=GetWorld()->GetGameState();
    const double Now=State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
    const double T=UsedAt>0 ? FMath::Clamp((Now-UsedAt)/FPryorsHomeDoors::OpenSeconds,0.,1.) : 0.;
    const double Slide=68.+140.*T*T*(3.-2.*T);
    for (int32 I=0;I<2;++I)
    {
        Leaves[I]->SetRelativeLocation(FVector(I ? Slide : -Slide,-1400,4));
        if (T>=1.) Leaves[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
    SetActorTickEnabled(UsedAt>0 && T<1.);
}

void APryorsPurpleJeweller::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    RefreshDoor();
}
