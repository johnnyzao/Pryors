#include "PryCity.h"
#include "PryGame.h"
#include "PryCaldeira.h"
#include "PryBlock.h"
#include "PryConnection.h"
#include "PryPort.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

void APryPlayerController::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryPlayerController,bParcel);
    DOREPLIFETIME(APryPlayerController,Cloth);
    DOREPLIFETIME(APryPlayerController,Watches);
    DOREPLIFETIME(APryPlayerController,SaleStart);
    DOREPLIFETIME(APryPlayerController,Applying);
    DOREPLIFETIME(APryPlayerController,ApplyEnd);
    DOREPLIFETIME(APryPlayerController,CoffeeUntil);
    DOREPLIFETIME(APryPlayerController,bCard);
    DOREPLIFETIME(APryPlayerController,Cipher);
    DOREPLIFETIME(APryPlayerController,Decoded);
    DOREPLIFETIME(APryPlayerController,Report);
    DOREPLIFETIME(APryPlayerController,ReportUntil);
    DOREPLIFETIME(APryPlayerController,bFieldReady);
    DOREPLIFETIME(APryPlayerController,FieldPack);
    DOREPLIFETIME(APryPlayerController,FieldEquipment);
    DOREPLIFETIME(APryPlayerController,FieldShortcuts);
    DOREPLIFETIME(APryPlayerController,FieldExternal);
    DOREPLIFETIME(APryPlayerController,FieldTitle);
    DOREPLIFETIME(APryPlayerController,FieldSubtitle);
}

void APryPlayerController::CityNotice_Implementation(const FString& Message)
{
    CityMessage=Message;
    MessageUntil=GetWorld()->GetTimeSeconds()+3.5;
    UE_LOG(LogTemp,Display,TEXT("PRY_CITY notice=%s"),*Message);
}


void APryPlayerController::ServerCityAction_Implementation(int32 Choice)
{
    if (Choice<1 || Choice>4) return;
    if (auto* GM=GetWorld()->GetAuthGameMode<APryGameMode>())
        GM->CityAction(Cast<APryCharacter>(GetPawn()),Choice);
}

void APryGameMode::ClearJob(APryCharacter* Player)
{
    if (auto* PS=Player->GetPlayerState<APryPlayerState>()) PS->bWanted=false;
    if (auto* GS=GetGameState<APryGameState>(); GS->Block && Player->IsBot())
    {
        auto& Visit=GS->Block->Agents[Player->BotNumber];
        Visit.bCard=Visit.bParcel=false;
        Visit.Cipher=Visit.Decoded=0;
    }
    if (auto* PC=Cast<APryPlayerController>(Player->GetController()))
    {
        PC->LoseGoods(Player,false);
        PC->bCard=PC->bParcel=false;
        PC->Cipher=PC->Decoded=0;
    }
}

void APryGameMode::ResetBank()
{
    auto* GS=GetGameState<APryGameState>();
    if (Rules.Owner>=0) Rules.Drop(Rules.Owner);
    else ++Rules.Revision;
    Holder.Reset();
    GS->Cargo=nullptr;
    GS->bLocked=true;
    GS->bSealBroken=GS->bFlying=false;
    GS->Bag=CaseStart;
    GS->BagYaw=0;
    BankTimeout=0;
    if (GS->Block)
        for (auto& Agent : GS->Block->Agents) Agent.Cipher=Agent.Decoded=0;
    for (TActorIterator<APryPlayerController> It(GetWorld());It;++It)
    {
        It->Cipher=It->Decoded=0;
        if (auto* P=Cast<APryCharacter>(It->GetPawn())) P->UseStart=0;
    }
    Publish();
}

void APryGameMode::CityAction(APryCharacter* Player,int32 Choice)
{
    using namespace PryCity;
    auto* GS=GetGameState<APryGameState>();
    if (!GS->bCity || !Player || !Player->OnFootNow()) return;
    auto* PC=Cast<APryPlayerController>(Player->GetController());
    auto* PS=Player->GetPlayerState<APryPlayerState>();
    const double Now=GetWorld()->GetTimeSeconds();
    auto* Block=GS->Block.Get();
    if (Block && Block->Shop.bLab) return;
    auto* Agent=Block && Player->IsBot() ? &Block->Agents[Player->BotNumber] : nullptr;
    if (!PS || (!PC && !Agent)) return;
    if (!Block && !PC->bHasBase) return;
    auto& NextAction=Agent ? Agent->NextAction : PC->NextAction;
    auto& NextReport=Agent ? Agent->NextReport : PC->NextReport;
    auto& bParcel=Agent ? Agent->bParcel : PC->bParcel;
    auto& bCard=Agent ? Agent->bCard : PC->bCard;
    auto& Cipher=Agent ? Agent->Cipher : PC->Cipher;
    auto& Decoded=Agent ? Agent->Decoded : PC->Decoded;
    const auto Notify=[&](const TCHAR* Message){ if (PC) PC->CityNotice(Message); };
    const auto Credit=[&](uint8 Job)
    {
        if (Block) Block->Reward(*this,Job);
        else PC->CityReward(Job);
    };
    if (Now<NextAction) return;
    NextAction=Now+.08;
    const FVector Here=Player->GetActorLocation();
    const auto Near=[&](FVector Point){return FVector::DistSquared(Here,Point)<=Reach*Reach;};
    if (PS->Profile==Civil && Choice==0)
    {
        if (!bParcel && Near(Block ? FPryBlock::Dispatch : Dispatch))
        {
            bParcel=true;
            Notify(TEXT("Encomenda recolhida   /   Entrega no cais"));
        }
        else if (bParcel && Near(Block ? FPryBlock::Depot : Depot))
        {
            bParcel=false;
            Credit(Civil);
        }
        return;
    }
    if ((PS->Profile==Civil && Choice==4) || (PS->Profile==Police && Choice==0))
    {
        const bool Witness=PS->Profile==Civil;
        if (Witness && Now<NextReport) { Notify(TEXT("Aguarda antes de voltar a denunciar")); return; }
        APryCharacter* Suspect=nullptr;
        double Distance=Witness ? 2500. : 210.;
        for (TActorIterator<APryCharacter> It(GetWorld());It;++It)
        {
            const auto* Other=It->GetPlayerState<APryPlayerState>();
            if (!Other || Other->Profile!=Thief || !Other->bWanted || !It->OnFootNow()) continue;
            const double D=FVector::Dist(Here,It->GetActorLocation());
            if (D>Distance || !Caldeira::CanSee(*Player,It->GetActorLocation())) continue;
            if (PC)
            {
                if (!PC->LineOfSightTo(*It,Player->GetPawnViewLocation())) continue;
            }
            else
            {
                FCollisionQueryParams Sight(SCENE_QUERY_STAT(VisitSight),false,Player);
                Sight.AddIgnoredActor(*It);
                if (GetWorld()->LineTraceTestByChannel(Player->GetPawnViewLocation(),It->GetActorLocation(),ECC_Visibility,Sight)) continue;
            }
            Suspect=*It;
            Distance=D;
        }
        if (!Suspect) { Notify(TEXT("Nenhum suspeito visível por perto")); return; }
        if (Witness)
        {
            NextReport=Now+10;
            int32 Receivers=0;
            if (Block) { Block->ReportCrime(GetWorld()); ++Receivers; }
            for (TActorIterator<APryPlayerController> It(GetWorld());It;++It)
            {
                const auto* Officer=It->GetPlayerState<APryPlayerState>();
                if (!Officer || Officer->Profile!=Police) continue;
                It->Report=Suspect->GetActorLocation();
                It->ReportUntil=GS->GetServerWorldTimeSeconds()+30;
                It->CityNotice(TEXT("Denúncia civil   /   Última posição assinalada"));
                ++Receivers;
            }
            Notify(Receivers ? TEXT("Denúncia enviada à polícia") : TEXT("Sem agentes de serviço"));
        }
        else
        {
            const bool Seized=Holder.Get()==Suspect;
            ClearJob(Suspect);
            if (Seized) ResetBank();
            Eliminate(Suspect);
            if (auto* Other=Cast<APryPlayerController>(Suspect->GetController()))
                Other->CityNotice(TEXT("Detido   /   Saque apreendido, equipamento guardado"));
            if (PC) PC->ReportUntil=0;
            Credit(Police);
        }
        return;
    }
    if (!Block || PS->Profile!=Thief || !GS->bLocked) return;
    if (!Choice && Near(Block ? FPryBlock::Card : Card))
    {
        bCard=true;
        PS->bWanted=true;
        Notify(TEXT("Cartão de acesso recolhido"));
        return;
    }
    if (!Near(Block ? FPryBlock::Vault : Vault) || !bCard) return;
    if (!Choice)
    {
        if (!GS->bSealBroken)
        {
            GS->bSealBroken=true;
            BankTimeout=Now+90;
            Notify(TEXT("Lacre destruído   /   Liga o descodificador"));
        }
        else if (!Cipher)
        {
            Cipher=100*FMath::RandRange(1,3)+10*FMath::RandRange(1,3)+FMath::RandRange(1,3);
            Decoded=0;
        }
        return;
    }
    if (!Cipher || !GS->bSealBroken || Choice>3) return;
    // The safe displays the encrypted symbols backwards. Decode from the right.
    const int32 Divisor=Decoded==0 ? 1 : Decoded==1 ? 10 : 100;
    if (Choice!=Cipher/Divisor%10)
    {
        Decoded=0;
        Notify(TEXT("Sequência errada   /   Recomeça pela direita"));
        return;
    }
    if (++Decoded<3) return;
    if (!Block && !PC->FieldFitsCase())
    {
        Decoded=2;
        Notify(TEXT("Liberta uma área de dois por dois para a mala"));
        return;
    }
    if (!Rules.Pickup(PS->GetPlayerId(),Rules.Revision,GS->Elapsed())) return;
    Holder=Player;
    Cipher=Decoded=0;
    bCard=false;
    GS->bLocked=false;
    BankTimeout=0;
    Publish();
    Notify(TEXT("Cofre aberto   /   Leva a mala para dentro do ferry"));
}

void APryGameMode::CityTick(float Dt)
{
    auto* GS=GetGameState<APryGameState>();
    const double Now=GetWorld()->GetTimeSeconds();
    if (!GS->Block) TradeStep();
    if (GS->bLocked)
    {
        if (BankTimeout>0 && Now>=BankTimeout) ResetBank();
        return;
    }
    AdvanceBag(Dt);
    if (Rules.Owner>=0 && (!Holder.IsValid() || (!Holder->GetController() && !(GS->Block && Holder->IsBot())))) DropCase(true);
    auto* Runner=Holder.Get();
    if (!Runner)
    {
        if (BankTimeout<=0) BankTimeout=Now+120;
        if (Now>=BankTimeout) ResetBank();
        return;
    }
    BankTimeout=0;
    if (!Runner->OnFootNow() || !Runner->GetCharacterMovement()->IsMovingOnGround() ||
        !(GS->Block ? GS->Block->Aboard(Runner->GetActorLocation()) : PryPort::Aboard(Runner->GetActorLocation())))
    {
        if (Rules.Started>=0) { Rules.Started=-1; Publish(); }
        return;
    }
    if (Rules.Started<0) { Rules.Started=GS->Elapsed(); Publish(); return; }
    if (GS->Elapsed()-Rules.Started<PryRules::Round::Hold) return;
    auto* PC=Cast<APryPlayerController>(Runner->GetController());
    const int32 Sale=PC ? PC->Goods().Value()+PC->FieldLootValue() : 0;
    if (!GS->Block && (!PC || !PC->bHasBase)) return;
    ClearJob(Runner);
    ResetBank();
    if (GS->Block)
    {
        GS->Block->Reward(*this,PryCity::Thief);
        ResetRunner(Runner);
        return;
    }
    if (PC)
    {
        if (GetNetMode()==NM_ListenServer && PC->IsLocalController()) ResetRunner(Runner);
        PC->CityReward(PryCity::Thief,Sale,true);
    }
}
