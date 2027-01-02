#include "PryorsHouse.h"
#include "PryorsPortoH2.h"
#include "PryorsMarket.h"
#include "HouseDraw.h"
#include "ContainerFinds.h"
#include "TierOneLayout.h"
#include "TierOneLoot.h"
#include "TierTwoLayout.h"
#include "TierThreeLayout.h"
#include "TierFourLayout.h"
#include "Events/HeistEvents.h"
#include "Security/HeistSecurity.h"
#include "PryorsTradeRules.h"
#include "Missions/HeistMissions.h"
#include "PryorsCaseWatch.h"
#include "Net/UnrealNetwork.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsShopGlass.h"
#include "PryorsRecords.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "PryorsPlayerState.h"
#include "PryorsCity.h"
#include "PryorsMaps.h"
#include "EngineUtils.h"
#include "TimerManager.h"

APryorsHouse::APryorsHouse()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Origin")));
}

void APryorsHouse::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsHouse,SiteId,COND_InitialOnly);
    DOREPLIFETIME(APryorsHouse,SitePoint);
    DOREPLIFETIME(APryorsHouse,SiteStatus);
    DOREPLIFETIME(APryorsHouse,bLoudAlarm);
}

void APryorsHouse::BeginPlay()
{
    Super::BeginPlay();
    if (SiteId==37) return;
    TArray<FVector> Points;
    const bool bH2=SiteId==2 && PryorsPortoH2::Build(GetWorld(),Points);
    const bool bK1=SiteId==6 && PryorsMaps::IsTwin(GetWorld());
    const bool bK2=SiteId==7 && PryorsMaps::IsTwin(GetWorld());
    if (bK2)
    {
        APryorsMarket::Build(*this,7);
        const auto At=APryorsMarket::HallPose(GetWorld(),7);
        Points.Add(At.TransformPosition(FVector(-465,740,159)));
        Points.Add(At.TransformPosition(FVector(1200,720,54)));
        Points.Add(At.TransformPosition(FVector(-1200,440,54)));
    }
    else if (bK1)
    {
        APryorsMarket::Build(*this);
        const FTransform At=APryorsMarket::HallPose(GetWorld());
        // Cache pivots stand 50 cm above each supporting surface.
        Points.Add(At.TransformPosition(FVector(-415,520,159)));
        Points.Add(At.TransformPosition(FVector(1220,475,54)));
        Points.Add(At.TransformPosition(FVector(-1210,295,54)));
    }
    else if (SiteId<BayHeists::TierOneCount)
    {
        if (!bH2) FTierOneLayout::Build(GetWorld(),SiteId,Points);
    }
    else if (SiteId<=30) FTierTwoLayout::Build(GetWorld(),SiteId,Points);
    else if (SiteId<=34) FTierThreeLayout::Build(GetWorld(),SiteId,Points);
    else FTierFourLayout::Build(GetWorld(),SiteId,Points);
    if (!HasAuthority() || Points.Num()!=BayHeists::Containers(SiteId)) return;
    SitePoint=Points[0];
    if (SiteId>=31) Security=AHeistSecurity::Install(this);
    const TCHAR* Names[]={TEXT("Drawers"),TEXT("Double wardrobe"),TEXT("Small safe")};
    const TCHAR* Shop[]={TEXT("Cash register"),TEXT("Shop shelf"),TEXT("Small safe")};
    for (int32 I=0; I<Points.Num(); ++I)
    {
        FString Label=SiteId<6 ? Names[I] : SiteId>=15 ? TEXT("Street crate") : SiteId>=11 ? TEXT("ATM") :
            SiteId>=9 && I==2 ? TEXT("Workshop") : Shop[I];
        if (SiteId>=35) Label=UTF8_TO_TCHAR(BayHeists::TierFourName(SiteId,I));
        else if (SiteId>=31) Label=UTF8_TO_TCHAR(BayHeists::TierThreeName(SiteId,I));
        else if (SiteId>=25)
        {
            const TCHAR* Town[]={TEXT("Office desk"),TEXT("Wall safe"),TEXT("Double wardrobe"),TEXT("Alarm panel")};
            const TCHAR* Fabric[]={TEXT("Cash register"),TEXT("Silk rolls"),TEXT("Stockroom")};
            const TCHAR* Electronics[]={TEXT("Glass display"),TEXT("Phone cabinet"),TEXT("Camera server")};
            const TCHAR* Pawn[]={TEXT("Cash register"),TEXT("Glass display"),TEXT("Gun cabinet")};
            Label=SiteId<=27 ? Town[I] : SiteId==28 ? Fabric[I] : SiteId==29 ? Electronics[I] : Pawn[I];
        }
        if (SiteId>=6 && SiteId<9 && I==2) Label+=FString::Printf(TEXT(" %d"),SiteId-5);
        const auto Kind=SiteId>=11 ? APryorsFieldCache::Crate :
            I==1 ? APryorsFieldCache::Locker : APryorsFieldCache::House;
        auto* Box=APryorsFieldCache::Create(*GetWorld(),Kind,Points[I],Label,{},
            bH2 ? PryorsPortoH2::Facing(GetWorld(),I) :
            PryorsMaps::Site(GetWorld(),SiteId,FVector::ZeroVector).Rotator()+FRotator(0,bK2 ? (I==0 ? 0. : 180.) : (bK1 && I==0 ? 180. : 0.),0));
        if (!Box) return;
        Box->SetOwner(this);
        Box->FurnitureIndex=I;
        Box->HeistSite=SiteId;
        Boxes.Add(Box);
    }
    // In the evidence room, against the wall behind the evidence box.
    if (SiteId==35)
        APryorsRecords::Create(*GetWorld(),FTransform(FVector(-448,170,0))*FTierFourLayout::Pose(GetWorld(),SiteId),this,false);
    Fill();
    for (const auto& Box : Boxes) if (Box.IsValid()) Box->SetNetDormancy(DORM_DormantAll);
    SetNetDormancy(DORM_DormantAll);
}

void APryorsHouse::OnRep_AlarmSound()
{
    if (!bLoudAlarm) HeistAudio::Stop(AlarmVoice);
    else if (!AlarmVoice.IsValid()) AlarmVoice=HeistAudio::Play(*this,TEXT("C1"),SitePoint);
}

void APryorsHouse::Publish(uint8 Status)
{
    if (SiteStatus==Status && Status!=2) return;
    if (Boxes.Num() && Boxes[0].IsValid() && BayHeists::HasSidePanel(SiteId,0))
        Boxes[0]->SetAlertLight(Status==2);
    FlushNetDormancy();
    if (SiteStatus==2 && Status!=2 && HasAuthority())
        if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>())
        {
            if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>()) GM->Patrol.CloseSite(*GM,SiteId);
            for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
                It->Dispatch.CloseSite(**It,GS->GetServerWorldTimeSeconds(),SiteId);
        }
    SiteStatus=Status;
    const bool Loud=Status==2 && Cycle.Alert.State==BayHeists::Alarm::Loud;
    if (bLoudAlarm!=Loud)
    {
        bLoudAlarm=Loud;
        OnRep_AlarmSound();
    }
    if (Status==2) ToldCycle=LootCycle;
    ForceNetUpdate();
}

void APryorsHouse::Fill()
{
    static_assert(BayHeists::StockGrid::Stride==PryorsFieldGrid::Columns &&
        BayHeists::StockGrid::Rows==PryorsFieldGrid::Rows);
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Game) return;
    ++LootCycle;
    if ((SiteId==6 || SiteId==7) && PryorsMaps::IsTwin(GetWorld()))
        if (auto* Store=APryorsMarket::Find(GetWorld(),SiteId)) Store->Restock();
    OriginalUnits.Reset();
    KnownCodes.Reset();
    if (SiteId==33) RefreshCode();
    CloseAt=0;
    if (Security.IsValid()) Security->ResetSecurity();
    for (TActorIterator<APryorsShopGlass> It(GetWorld());It;++It)
        if (FVector::DistSquared2D(It->GetActorLocation(),SitePoint)<=FMath::Square(2500.)) It->ResetAll();
    Cycle={};
    Cycle.HasSensor=SiteId<6 && FMath::RandRange(1,3)==1;
    bool Vacant=SiteId>0 && SiteId<6 && FMath::RandRange(1,12)==1;
#if !UE_BUILD_SHIPPING
    // The full-route fixture requires every starter on this particular visit.
    if (Vacant && PryorsMaps::IsTwin(GetWorld()) && FParse::Param(FCommandLine::Get(),TEXT("unattended")) &&
        FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoRoutesCheck"))) Vacant=false;
#endif
    AlertEnds=0;
    Publish(Vacant ? 1 : 0);
    if (Vacant) Cycle.RefillAt=GetWorld()->GetTimeSeconds()+BayHeists::Definition(SiteId).RefillSeconds;
    TArray<FPryorsFieldItem> Rolls[20];
    bool bWhole=true;
    for (int32 I=0; I<Boxes.Num(); ++I)
    {
        auto* Box=Boxes[I].Get();
        if (!Box) { bWhole=false; continue; }
        Box->Stock.Reset();
        Box->SetBare(false);
        Cycle.Locks[I].Open=Vacant;
        Box->SetFurnitureState(Vacant ? 2 : 0);
        if (Vacant) continue;
        const auto Rand=[](int Min,int Max){return FMath::RandRange(Min,Max);};
        const auto Put=[Game,this,&Roll=Rolls[I]](int Kind,int Count)
            {
                FPryorsFieldItem Item{Game->AllocateFieldItem(),uint8(Kind),0,false};
                Item.Count=Count;
                // Wrap the existing bank roll once. No additional reward or cash type.
                if (SiteId==36 && Kind==PryorsFieldGrid::Cash)
                {
                    Item.Kind=uint8(FMath::RandRange(int32(PryorsFieldGrid::BankFirst),int32(PryorsFieldGrid::BankLast)));
                    Item.EnclosedCash=Count;
                    Item.Count=1;
                }
                if (PryorsFieldGrid::IsWeapon(Item.Kind))
                    Item.Rarity=PryorsFieldGrid::LowestRarity(Item.Kind-PryorsFieldGrid::WeaponBase);
                Roll.Add(Item);
            };
        if (SiteId<BayHeists::TierOneCount) BayHeists::RollTierOne(SiteId,I,Rand,Put);
        else if (SiteId<=30) BayHeists::RollTierTwo(SiteId,I,Rand,Put);
        else if (SiteId<=34) BayHeists::RollTierThree(SiteId,I,Rand,Put);
        else BayHeists::RollTierFour(SiteId,I,Rand,Put);
    }
    int32 Bare=Vacant || !bWhole ? INDEX_NONE :
        BayHeists::DrawBare(SiteId,[](int Min,int Max){return FMath::RandRange(Min,Max);});
#if !UE_BUILD_SHIPPING
    // Game tests count on every piece holding its own roll.
    if (FParse::Param(FCommandLine::Get(),TEXT("FullHouses"))) Bare=INDEX_NONE;
#endif
    if (Bare!=INDEX_NONE && !BayHeists::HandOver(SiteId,Bare,Rolls,PryorsFieldGrid::Describe,PryorsFieldGrid::StackLimit))
        Bare=INDEX_NONE;
    for (int32 I=0; I<Boxes.Num() && !Vacant; ++I)
    {
        auto* Box=Boxes[I].Get();
        if (!Box) continue;
        Box->Stock=MoveTemp(Rolls[I]);
        Box->SetBare(I==Bare);
        const int32 Cells=BayHeists::ContainerAt(SiteId,I).Cells;
        if (!ensure(BayHeists::ArrangeRoll(Cells,Box->Stock,PryorsFieldGrid::Describe)))
        {
            Box->Stock.Reset();
            continue;
        }
        BayHeists::Finds::Place(SiteId,I,Box->Stock,PryorsFieldGrid::Describe,
            [](int Min,int Max){ return FMath::RandRange(Min,Max); },
            [Game,Box](int Kind,int Cell,int Units)
            {
                FPryorsFieldItem Item{Game->AllocateFieldItem(),uint8(Kind),uint8(Cell),false};
                Item.Count=Units;
                Box->Stock.Add(Item);
            });
        for (const auto& Item : Box->Stock) OriginalUnits.Add(Item.Id,Item.Count);
    }
    if (Vacant) GetWorldTimerManager().SetTimer(Maintenance,this,&APryorsHouse::Check,5.f,true);
}

void APryorsHouse::Crime(APryorsCharacter& Runner,bool bTaken)
{
    auto* State=Runner.GetPlayerState<APryorsPlayerState>();
    if (!HasAuthority() || !State) return;
    if (SiteId==37) return;
    const double Now=GetWorld()->GetTimeSeconds();
    Cycle.Crime(State->GetPlayerId(),Now);
    Cycle.RefillAt=Now+BayHeists::Location(SiteId).RefillSeconds;
    if (SiteStatus==0) Publish(1);
    if (Cycle.Alert.State==BayHeists::Alarm::Idle && SiteId>=6 && SiteId<15 && (bTaken || SiteId>=11))
        Cycle.Alert={BayHeists::Alarm::Pending,Now+(SiteId>=11 ? 0. : 20.),State->GetPlayerId()};
    if (Cycle.Alert.State==BayHeists::Alarm::Idle && SiteId>=25 && SiteId<=30 && (SiteId<=27 || SiteId==29 || bTaken))
        Cycle.Alert={BayHeists::Alarm::Pending,Now+(SiteId<=27 ? 30. : SiteId==29 ? 0. : 20.),State->GetPlayerId()};
    const auto* Events=AHeistEvents::Find(GetWorld());
    const bool Offline=Events && Events->Blackout(SitePoint);
    if (!Offline && Security.IsValid()) Security->Observe(Runner);
    if (Cycle.Alert.State==BayHeists::Alarm::Idle && SiteId>=31 && SiteId<=36 &&
        (SiteId!=31 || Opening[0].Get()==Runner.GetController()))
        Cycle.Alert={BayHeists::Alarm::Pending,Now+(SiteId==31 || SiteId==34 ? 15. : 0.),State->GetPlayerId()};
    if (Offline) Cycle.Alert={};
    if (!GetWorldTimerManager().IsTimerActive(Maintenance))
        GetWorldTimerManager().SetTimer(Maintenance,this,&APryorsHouse::Check,1.f,true);
}

void APryorsHouse::BreakWindowAlarm(APryorsCharacter& Runner)
{
    auto* State=Runner.GetPlayerState<APryorsPlayerState>();
    if (!HasAuthority() || !State || SiteId==37) return;
    const auto* Events=AHeistEvents::Find(GetWorld());
    if (Events && Events->Blackout(SitePoint)) return;
    // Security already disabled via panel: breaking glass stays silent.
    if (Cycle.Alert.State==BayHeists::Alarm::Closed) return;
    Crime(Runner,true);
    const double Now=GetWorld()->GetTimeSeconds();
    if (SiteStatus!=2)
    {
        Cycle.Alert={BayHeists::Alarm::Pending,Now,State->GetPlayerId()};
        Check();
    }
    if (SiteStatus==2 && Cycle.Alert.State!=BayHeists::Alarm::Loud)
    {
        Cycle.Alert.State=BayHeists::Alarm::Loud;
        AlertEnds=FMath::Max(AlertEnds,Now+90.);
        Publish(2);
    }
}

bool APryorsHouse::AdminCommand(int32 Action,APryorsCharacter& Runner)
{
    const auto* PC=Cast<APryorsPlayerController>(Runner.GetController());
    if (!HasAuthority() || !PC || !PC->AdminMode() || PC->GetWorld()!=GetWorld() ||
        SiteId<0 || SiteId>=37 || Action<0 || Action>2) return false;
    if (Action==0)
    {
        const auto* Events=AHeistEvents::Find(GetWorld());
        if (Events && Events->Protects(SiteId)) return false;
        for (const auto& User : Opening) if (User.IsValid()) return false;
        GetWorldTimerManager().ClearTimer(Maintenance);
        CamerasOffUntil=0;
        Fill();
        return true;
    }
    const double Now=GetWorld()->GetTimeSeconds();
    Cycle.Alert={};
    Cycle.Alert.State=Action==1 ? BayHeists::Alarm::Loud : BayHeists::Alarm::Closed;
    AlertEnds=Action==1 ? Now+90 : 0;
    CloseAt=Action==1 && SiteId>=31 ? Now+60 : 0;
    Publish(Action==1 ? 2 : 1);
    Cycle.RefillAt=FMath::Max(double(Cycle.RefillAt),Now+BayHeists::Location(SiteId).RefillSeconds);
    if (!GetWorldTimerManager().IsTimerActive(Maintenance))
        GetWorldTimerManager().SetTimer(Maintenance,this,&APryorsHouse::Check,1.f,true);
    return true;
}

bool APryorsHouse::Emptied() const
{
    for (const auto& Box : Boxes) if (!Box.IsValid() || Box->Stock.Num()) return false;
    return true;
}

void APryorsHouse::DisableControl()
{
    if (SiteId==29)
    {
        for (TActorIterator<APryorsHouse> It(GetWorld());It;++It)
            if (FVector::DistSquared(SitePoint,It->SitePoint)<=FMath::Square(20000.))
                It->CamerasOffUntil=GetWorld()->GetTimeSeconds()+180;
    }
    else if (Cycle.Alert.State==BayHeists::Alarm::Pending || Cycle.Alert.State==BayHeists::Alarm::Idle)
        Cycle.Alert.State=BayHeists::Alarm::Closed;
}

void APryorsHouse::Check()
{
    const double Now=GetWorld()->GetTimeSeconds();
    if (!Boxes.Num() || !Boxes[0].IsValid()) return;
    const FVector Point=Boxes[0]->GetActorLocation();
    for (int32 Index=0;Index<Boxes.Num();++Index)
    {
        auto* Box=Boxes[Index].Get();
        if (!Box || !Box->bDrilling || Now<Box->OpeningUntil) continue;
        auto& Lock=Cycle.Locks[Index];
        Lock.Open=true;
        Lock.Progress=BayHeists::ContainerAt(SiteId,Index).OpenSeconds;
        Lock.Release(Now);
        Box->SetFurnitureState(Box->Stock.IsEmpty() ? 2 : 1);
    }
    const auto* Events=AHeistEvents::Find(GetWorld());
    if (Events && Events->Blackout(SitePoint))
    {
        Cycle.Alert={};
        CloseAt=0;
        if (SiteStatus==2) Publish(1);
    }
    if (Cycle.NotifyPolice(Now))
    {
        AlertEnds=Now+90;
        if (SiteId==32 || SiteId==35) Cycle.Alert.State=BayHeists::Alarm::Loud;
        if (SiteId>=31) CloseAt=Now+60;
        Publish(2);
        UPryorsCaseWatch::Raised(*this);
        if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>())
            GM->Patrol.Report(*GM,Point,SiteId,INDEX_NONE);
        for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
        {
            const auto* Officer=It->GetPlayerState<APryorsPlayerState>();
            if (!Officer || !Officer->bOnDuty || Officer->Profile!=PryorsCity::Police) continue;
            CloseAt=0;
            if (auto* Missions=It->FindComponentByClass<UHeistMissions>()) Missions->Alarm(SiteId);
            const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
            It->Dispatch.Record(**It,GS->GetServerWorldTimeSeconds(),SiteId,-1,Point);
            It->CityNotice(SiteId<6 ? TEXT("Silent alarm / Small House") : SiteId<9 ?
                TEXT("Alarm / Corner Store") : SiteId<11 ? TEXT("Alarm / Gas Station") : SiteId<15 ? TEXT("Alarm / ATM") :
                SiteId<=27 ? TEXT("Alarm / Townhouse") : SiteId==28 ? TEXT("Alarm / Fabric Shop") :
                SiteId==29 ? TEXT("Alarm / Electronics Store") : SiteId==30 ? TEXT("Alarm / Pawn Shop") :
                SiteId==31 ? TEXT("Alarm / Hospital") : SiteId==32 ? TEXT("Alarm / Jewelry Store") :
                SiteId==33 ? TEXT("Alarm / Dock Warehouse") : SiteId==34 ? TEXT("Alarm / Marina Yacht") :
                SiteId==35 ? TEXT("Alarm / Police Station") : TEXT("Alarm / Bay Bank"),false,true);
        }
    }
    if (SiteId==36 && SiteStatus==2 && Cycle.Alert.State==BayHeists::Alarm::Silent &&
        Now>=Cycle.Alert.Due+15)
    {
        FlushNetDormancy();
        Cycle.Alert.State=BayHeists::Alarm::Loud;
        AlertEnds=Now+90;
        Publish(2);
    }
    if (CloseAt>0 && Now>=CloseAt)
    {
        CloseAt=0;
        if (Security.IsValid()) Security->Lockdown();
    }
    if (SiteStatus==2 && Now>=AlertEnds)
    {
        Cycle.Alert.State=BayHeists::Alarm::Closed;
        Publish(1);
    }
    if (Now<Cycle.RefillAt || (Events && Events->Protects(SiteId))) return;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
        if (It->IsPlayerControlled() && !Cycle.CanRefill(Now,FVector::Dist(It->GetActorLocation(),Point))) return;
    GetWorldTimerManager().ClearTimer(Maintenance);
    Fill();
}

bool APryorsHouse::Permitted(APryorsCharacter& Runner) const
{
    return SiteId<31 || SiteId==37 || (Security.IsValid() && Security->Permitted(Runner));
}

bool APryorsHouse::Resolve(APryorsCharacter& Officer)
{
    auto* PC=Cast<APryorsPlayerController>(Officer.GetController());
    const auto* PS=Officer.GetPlayerState<APryorsPlayerState>();
    if (!HasAuthority() || !PC || !PC->bHasBase || !PS || !PS->bOnDuty || PS->Profile!=PryorsCity::Police ||
        SiteStatus!=2 || Cycle.Alert.Offender<0 || PS->GetPlayerId()==Cycle.Alert.Offender) return false;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
    {
        const auto* Suspect=It->GetPlayerState<APryorsPlayerState>();
        if (Suspect && Suspect->Profile==PryorsCity::Thief && (Suspect->GetPlayerId()==Cycle.Alert.Offender || Suspect->IsWanted()) && !It->Out() &&
            FVector::DistSquared(It->GetActorLocation(),SitePoint)<FMath::Square(2000.)) return false;
    }
    Cycle.Alert.State=BayHeists::Alarm::Closed;
    CloseAt=0;
    Publish(1);
    PC->EarnNotes(FMath::Min(200,PryorsTrade::Limit-PC->Wallet.Credits));
    PC->Statement(PC->Wallet.Encode(),-2,0);
    return true;
}

#if !UE_BUILD_SHIPPING
void APryorsHouse::TestLockdown()
{
    if (HasAuthority() && CloseAt>0 && SiteStatus==2)
    {
        CloseAt=GetWorld()->GetTimeSeconds();
        Check();
    }
}
#endif

void APryorsHouse::RefreshCode()
{
    if (!HasAuthority() || SiteId!=33) return;
    KnownCodes.Reset();
    DispatchCode=1000+(FMath::Max(0,DispatchCode-1000)+FMath::RandRange(1,8999))%9000;
}

bool APryorsHouse::GrantCode(APryorsCharacter& Runner)
{
    auto* PC=Cast<APryorsPlayerController>(Runner.GetController());
    const auto* PS=Runner.GetPlayerState<APryorsPlayerState>();
    if (!HasAuthority() || SiteId!=33 || !PC || !PS || !DispatchCode) return false;
    KnownCodes.Add(PS->GetPlayerId(),DispatchCode);
    PC->CityNotice(FString::Printf(TEXT("Shipping code %04d"),DispatchCode));
    return true;
}

bool APryorsHouse::AddEventLoot(int32 Index,uint8 Kind,int32 Count)
{
    if (!HasAuthority() || !Boxes.IsValidIndex(Index) || Count<=0 ||
        Count>PryorsFieldGrid::StackLimit(Kind)) return false;
    auto* Box=Boxes[Index].Get();
    auto* Game=GetWorld()->GetAuthGameMode<APryorsGameMode>();
    if (!Box || !Game) return false;
    const auto Shape=PryorsFieldGrid::Describe(Kind);
    BayHeists::StockGrid Grid{BayHeists::ContainerAt(SiteId,Index).Cells};
    if (!Grid.Read(Box->Stock,PryorsFieldGrid::Describe)) return false;
    const int32 At=Grid.FirstFit(Shape.Width,Shape.Height);
    if (At<0) return false;
    FPryorsFieldItem Item{Game->AllocateFieldItem(),Kind,0,false};
    Item.Count=Count;
    if (!PryorsFieldGrid::Insert(Box->Stock,Item,At)) return false;
    OriginalUnits.Add(Item.Id,Count);
    // A mission prop brings a bare piece back into play.
    Box->SetBare(false);
    if (Cycle.Locks[Index].Open) Box->SetFurnitureState(1);
    return true;
}
