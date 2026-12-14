#include "PryTrade.h"
#include "PrySfx.h"
#include "PryGame.h"
#include "PryConnection.h"
#include "PryPort.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"

APryConsignment::APryConsignment()
{
    bReplicates=true;
    SetReplicateMovement(true);
    auto* Parcel=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mercadoria"));
    SetRootComponent(Parcel);
    Parcel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Parcel->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
    Parcel->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pry/Art/Palette/M_timber.M_timber")));
    Parcel->SetRelativeScale3D(FVector(.43,.36,.25));
    auto* Band=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cinta"));
    Band->SetupAttachment(Parcel);
    Band->SetStaticMesh(Parcel->GetStaticMesh());
    Band->SetRelativeScale3D(FVector(.24,1.02,1.02));
    Band->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pry/Art/Palette/M_bag.M_bag")));
    Band->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    InitialLifeSpan=120;
}

APryConsignment* APryConsignment::Nearby(APryCharacter* Runner)
{
    double Best=FMath::Square(185.);
    APryConsignment* Found=nullptr;
    for (TActorIterator<APryConsignment> It(Runner->GetWorld());It;++It)
    {
        const double Distance=FVector::DistSquared(Runner->GetActorLocation(),It->GetActorLocation());
        if (Distance>=Best || !IsValid(*It)) continue;
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(TradeParcel),false,Runner);
        if (Runner->GetWorld()->LineTraceTestByChannel(Runner->GetPawnViewLocation(),It->GetActorLocation(),
            ECC_Visibility,Trace)) continue;
        Found=*It;
        Best=Distance;
    }
    return Found;
}

void APryPlayerController::ClientAskBase_Implementation()
{
    PryCity::FBase Home;
    if (!Home.Load()) { CityNotice(TEXT("Cofre ilegível. Compras e depósitos suspensos.")); return; }
    LastSavedBase=Home.Encode();
    ServerEnterCity(LastSavedBase);
}

void APryPlayerController::ServerEnterCity_Implementation(const FString& Data)
{
    const auto* GS=GetWorld()->GetGameState<APryGameState>();
    if (!GS || !GS->bCity || GS->Block || !bAskedForBase || bHasBase || !Wallet.Decode(Data)) return;
    bHasBase=true;
    if (auto* PS=GetPlayerState<APryPlayerState>()) PS->MarketPack=uint8(Wallet.Pack);
    if (auto* Runner=Cast<APryCharacter>(GetPawn())) UpdateMarketVest(*Runner,uint8(Wallet.Vest),true);
    ClientStatement(Wallet.Encode(),-1,0);
}

void APryPlayerController::ClientStatement_Implementation(const FString& Data,int32 Job,int32 Value)
{
    PryCity::FBase NewBase;
    if (!NewBase.Decode(Data)) return;
    Wallet=NewBase;
    bHasBase=true;
    if (Job==-1) return;
    PryCity::FBase Disk;
    // Refuse to overwrite another active window's profile or a damaged save.
    const bool Saved=Disk.Load() && Disk.Encode()==LastSavedBase && Wallet.Save();
    UE_LOG(LogTemp,Display,TEXT("PRY_CITY payout=%d saved=%d credits=%d value=%d pack=%d"),
        Job,int32(Saved),Wallet.Credits,Value,Wallet.Pack);
    if (!Saved) { CityNotice(TEXT("Cofre alterado ou inacessível. Operação por gravar.")); return; }
    LastSavedBase=Data;
    if (Job==-2 && Value>0) PrySfx::PurchaseCue(this);
    if (Job<0) return;
    if (Job==PryCity::Thief && GetNetMode()!=NM_ListenServer)
    {
        GetGameInstance()->GetSubsystem<UPryConnection>()->LastSale=
            FString::Printf(TEXT("Venda no ferry   +%d créditos   ·   Saldo atualizado"),Value);
        UGameplayStatics::OpenLevel(this,TEXT("/Game/Pry/Maps/Menu"),true,TEXT("Base"));
        return;
    }
    CityNotice(FString::Printf(TEXT("%s   +%d"),Job==PryCity::Civil ? TEXT("Encomenda entregue") :
        Job==PryCity::Police ? TEXT("Detenção confirmada") : TEXT("Venda no ferry"),Value));
}

void APryPlayerController::CityReward(uint8 Job,int32 Sale,bool Bank)
{
    using namespace PryCity;
    if (!HasAuthority() || !bHasBase || Job>Civil) return;
    const int32 Value=Job==Thief ? Sale+(Bank ? 1200 : 0) : Job==Police ? 450 : 300;
    if (Value<=0) return;
    if (Bank && Wallet.Hauls<PryTrade::Limit) ++Wallet.Hauls;
    if (Job==Police && Wallet.Arrests<PryTrade::Limit) ++Wallet.Arrests;
    if (Job==Civil && Wallet.Deliveries<PryTrade::Limit) ++Wallet.Deliveries;
    const int32 Paid=FMath::Min(Value,PryTrade::Limit-Wallet.Credits);
    Wallet.Credits+=Paid;
    ClientStatement(Wallet.Encode(),Job,Paid);
}

void APryPlayerController::LoseGoods(APryCharacter* Runner,bool Drop)
{
    if (!HasAuthority()) return;
    ClearFieldLoot(Runner,Drop);
    if (Drop && Goods().Any() && Runner && !Runner->Ride)
    {
        FVector Point=Runner->GetActorLocation();
        FHitResult Floor;
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(TradeFloor),false,Runner);
        if (GetWorld()->LineTraceSingleByChannel(Floor,Point,Point-FVector(0,0,350),ECC_Visibility,Trace))
        {
            Point=Floor.ImpactPoint+FVector(0,0,14);
            if (auto* Box=GetWorld()->SpawnActor<APryConsignment>(Point,FRotator::ZeroRotator))
                Box->Contents=Goods();
        }
    }
    Cloth=Watches=0;
    SaleStart=-1;
    Applying=Meals=0;
    RepairTarget.Reset();
}

bool APryGameMode::TradeAction(APryCharacter* Player,bool Drop)
{
    using namespace PryCity;
    auto* PC=Cast<APryPlayerController>(Player->GetController());
    auto* PS=Player->GetPlayerState<APryPlayerState>();
    if (!PC || !PS) return false;
    const FVector Here=Player->GetActorLocation();
    const double Now=GetWorld()->GetTimeSeconds();
    if (Drop)
    {
        if (Holder.Get()==Player || !PC->Goods().Any()) return false;
        PC->LoseGoods(Player,true);
        PC->CityNotice(TEXT("Mercadoria largada"));
        return true;
    }
    if (!PC->bHasBase) return true;
    if (AtCounter(Here,Market))
    {
        PC->ClientMarket();
        return true;
    }
    if (PS->Profile!=Thief) return false;
    const int32 Free=PC->Wallet.Capacity()-PC->Wallet.Used()-PC->Goods().Load();
    if (auto* Box=APryConsignment::Nearby(Player))
    {
        if (Free<1 || (!Box->Contents.Cloth && Free<2))
        {
            PC->CityNotice(TEXT("Sem espaço para a mercadoria"));
            return true;
        }
        const int32 W=FMath::Min(Free/2,Box->Contents.Watches);
        const int32 C=FMath::Min(Free-2*W,Box->Contents.Cloth);
        PC->Watches+=W;
        PC->Cloth+=C;
        Box->Contents.Watches-=W;
        Box->Contents.Cloth-=C;
        if (!Box->Contents.Any()) Box->Destroy();
        PS->bWanted=true;
        PC->CityNotice(TEXT("Mercadoria recolhida   /   Vende no ferry"));
        return true;
    }
    for (int32 I=0;I<2;++I)
    {
        if (!AtCounter(Here,Raids[I])) continue;
        if (Now<RefillAt[I]) PC->CityNotice(FString::Printf(TEXT("Loja vazia   /   Reabre em %d s"),FMath::CeilToInt32(RefillAt[I]-Now)));
        else if (Free<1+I) PC->CityNotice(I ? TEXT("Precisas de dois espaços livres") : TEXT("Precisas de um espaço livre"));
        else
        {
            ++(I ? PC->Watches : PC->Cloth);
            PS->bWanted=true;
            RefillAt[I]=Now+60.;
            PC->CityNotice(I ? TEXT("Relógio   /   Vale 950 no ferry") : TEXT("Seda   /   Vale 450 no ferry"));
        }
        return true;
    }
    return false;
}

void APryGameMode::TradeStep()
{
    auto* GS=GetGameState<APryGameState>();
    for (TActorIterator<APryPlayerController> It(GetWorld());It;++It)
    {
        auto* Runner=Cast<APryCharacter>(It->GetPawn());
        if (!Runner) continue;
        if (!It->bAskedForBase)
        {
            It->bAskedForBase=true;
            It->ClientAskBase();
        }
        if (!It->bHasBase) continue;
        It->TradeTick(Runner);
        It->FieldTick(*Runner);
        const FVector Here=Runner->GetActorLocation();
        // Goods alone can be sold at the side desk or in the main extraction strip.
        // The bank case always uses the existing central boarding rule.
        const bool Desk=FVector::DistSquared(Here,PryCity::Exchange)<FMath::Square(135.);
        if (It->Goods().Value()+It->FieldLootValue()<=0 || Holder.Get()==Runner || !Runner->OnFootNow() ||
            !Runner->GetCharacterMovement()->IsMovingOnGround() || (!Desk && !PryPort::Aboard(Here)))
        {
            It->SaleStart=-1;
            continue;
        }
        const double Now=GS->GetServerWorldTimeSeconds();
        if (It->SaleStart<0) It->SaleStart=Now;
        if ((Now-It->SaleStart)*1000<PryRules::Round::Hold) continue;
        const int32 Sale=It->Goods().Value()+It->FieldLootValue();
        ClearJob(Runner);
        if (GetNetMode()==NM_ListenServer && It->IsLocalController()) ResetRunner(Runner);
        It->CityReward(PryCity::Thief,Sale);
    }
}
