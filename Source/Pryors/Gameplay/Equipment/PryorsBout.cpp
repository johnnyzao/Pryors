#include "PryorsBout.h"
#include "PryorsSceneryMesh.h"
#include "PryorsBlockShop.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsRiseClip.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Net/UnrealNetwork.h"

namespace PryorsBoutWorld
{
    using namespace PryorsBoutRules;
    static TArray<TWeakObjectPtr<APryorsBout>> Rings;
    constexpr double Hearing=2500;

    static bool Ready(const APryorsCharacter& Runner)
    {
        return !Runner.IsBot() && Runner.GetController() && Runner.OnFootNow() && !Runner.HasCase() && FPryorsBlockShop::EmptyHands(Runner);
    }

    // The drums stand farthest out.
    constexpr double Reach=640;
    // The height of the ground, or nothing where it is not level or something stands on it.
    static TOptional<double> Level(const UWorld& World,const FVector& At,int32 (&Why)[3])
    {
        double Low=MAX_dbl,High=-MAX_dbl;
        const FCollisionObjectQueryParams Ground(ECC_WorldStatic);
        for (int32 I=0;I<=24;++I)
        {
            const FVector P=At+(I ? FRotator(0,30.*I,0).Vector()*(I>12 ? Reach-40. : Ring+60.) : FVector::ZeroVector);
            FHitResult Hit;
            if (!World.LineTraceSingleByObjectType(Hit,P+FVector(0,0,350),P-FVector(0,0,400),Ground) || Hit.ImpactNormal.Z<.98) { ++Why[0]; return {}; }
            Low=FMath::Min(Low,Hit.ImpactPoint.Z);
            High=FMath::Max(High,Hit.ImpactPoint.Z);
        }
        if (High-Low>12.) { ++Why[1]; return {}; }
        FCollisionObjectQueryParams Solid(ECC_WorldStatic);
        Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
        Solid.AddObjectTypesToQuery(ECC_Vehicle);
        const FCollisionShape Room=FCollisionShape::MakeBox(FVector(Reach,Reach,150));
        if (World.OverlapAnyTestByObjectType(FVector(At.X,At.Y,High+20.+150.),FQuat::Identity,Solid,Room)) { ++Why[2]; return {}; }
        return High;
    }
}

APryorsBout::APryorsBout()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=true;
    bAlwaysRelevant=true;
    SetNetUpdateFrequency(20.f);
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    const TCHAR* Names[]={TEXT("Tyres"),TEXT("Lamps"),TEXT("Floor")};
    for (int32 I=0;I<3;++I)
    {
        Parts[I]=CreateDefaultSubobject<UPryorsSceneryMesh>(Names[I]);
        Parts[I]->SetupAttachment(RootComponent);
        Parts[I]->SetGenerateOverlapEvents(false);
        Parts[I]->SetCastShadow(I==0);
        if (I) Parts[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        else Parts[I]->SetCollisionProfileName(TEXT("BlockAll"));
    }
}

APryorsBout* APryorsBout::Place(UWorld& World,const FVector& Near)
{
    // Rings of candidates, nearest first.
    int32 Why[3]={};
    for (int32 Away=0;Away<=8;++Away)
        for (int32 Turn=0;Turn<(Away ? 12 : 1);++Turn)
        {
            FVector At=Near+FRotator(0,30.*Turn,0).Vector()*(500.*Away);
            const auto Height=PryorsBoutWorld::Level(World,At,Why);
            if (!Height.IsSet()) continue;
            At.Z=Height.GetValue();
            auto* Made=World.SpawnActor<APryorsBout>(At,FRotator::ZeroRotator);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_BOUT ring at=%s"),*At.ToCompactString());
            return Made;
        }
    UE_LOG(LogTemp,Warning,TEXT("PRYORS_BOUT no room for the ring: no_ground=%d uneven=%d blocked=%d"),Why[0],Why[1],Why[2]);
    return nullptr;
}

APryorsBout* APryorsBout::Of(const APryorsCharacter& Runner)
{
    for (const auto& Each : PryorsBoutWorld::Rings)
        if (auto* Bout=Each.Get(); Bout && Bout->GetWorld()==Runner.GetWorld() &&
            Bout->Phase>=uint8(PryorsBoutRules::EPhase::Count) && Bout->Side(Runner)!=INDEX_NONE) return Bout;
    return nullptr;
}

void APryorsBout::BeginPlay()
{
    Super::BeginPlay();
    PryorsBoutWorld::Rings.RemoveAll([](const auto& Each){ return !Each.IsValid(); });
    PryorsBoutWorld::Rings.Add(this);
    // The rise after a fall comes from a file. Read it now, not on the first knockdown.
    PryorsRiseClip::Seconds();
    const TCHAR* Names[]={TEXT("SM_FightRing"),TEXT("SM_FightRingLens"),TEXT("SM_FightRingFloor")};
    for (int32 I=0;I<3;++I)
    {
        // The server needs only what stops a player.
        if (I && GetNetMode()==NM_DedicatedServer) break;
        const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Pipas/Ring/%s.%s"),Names[I],Names[I]);
        Parts[I]->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));
    }
    if (!Parts[0]->GetStaticMesh()) UE_LOG(LogTemp,Error,TEXT("PRYORS_BOUT the ring has no model"));
}

void APryorsBout::EndPlay(const EEndPlayReason::Type Reason)
{
    if (HasAuthority() && Rules.Busy()) Finish();
    PryorsBoutWorld::Rings.Remove(this);
    Super::EndPlay(Reason);
}

void APryorsBout::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsBout,Fighters);
    DOREPLIFETIME(APryorsBout,Phase);
    DOREPLIFETIME(APryorsBout,Wins);
    DOREPLIFETIME(APryorsBout,Air);
    DOREPLIFETIME(APryorsBout,Seconds);
}

int32 APryorsBout::Side(const APryorsCharacter& Runner) const
{
    return Fighters[0]==&Runner ? 0 : Fighters[1]==&Runner ? 1 : INDEX_NONE;
}

bool APryorsBout::Tired(const APryorsCharacter& Runner) const
{
    const int32 I=Side(Runner);
    return I!=INDEX_NONE && Air[I]<PryorsBoutRules::Tired;
}

void APryorsBout::Throw(const APryorsCharacter& Runner,bool bCross)
{
    if (const int32 I=Side(Runner); I!=INDEX_NONE) Rules.Throw(I,bCross,GetWorld()->GetTimeSeconds());
}

int32 APryorsBout::Land(APryorsCharacter& From,APryorsCharacter& To,int32 Damage)
{
    const int32 A=Side(From),B=Side(To);
    if (A==INDEX_NONE || B==INDEX_NONE || A==B || !Rules.Fighting()) return 0;
    const FVector Toward=(From.GetActorLocation()-To.GetActorLocation()).GetSafeNormal2D();
    const double Facing=To.GetActorForwardVector().GetSafeNormal2D()|Toward;
    const bool bGuard=To.FistGuard();
    const int32 Before=FMath::CeilToInt32(Rules.Side[B].HP);
    const bool bBreath=!Rules.Side[B].IsTired();
    Rules.Land(B,Damage,bGuard,Facing,GetWorld()->GetTimeSeconds());
    const int32 Taken=Before-FMath::CeilToInt32(Rules.Side[B].HP);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_BOUT hit side=%d guard=%d taken=%d hp=%.1f air=%.0f"),B,int32(bGuard),Taken,Rules.Side[B].HP,Rules.Side[B].Air);
#if !UE_BUILD_SHIPPING
    // With breath the guard takes most of the punch. Out of breath it takes nothing.
    const bool bStopped=bGuard && bBreath,bLast=Rules.Side[B].HP<=0;
    if (bStopped) { ++SeenGuarded; bSeenWrong|=Taken>FMath::CeilToInt32(Damage*(1.-PryorsBoutRules::GuardStops))+1; }
    else { ++(bGuard ? SeenSpent : SeenOpen); bSeenWrong|=!bLast && Taken!=Damage; }
#endif
    // The one who goes down falls the way a car throws people: two seconds on the ground and no harm done.
    if (Rules.End==PryorsBoutRules::EEnd::Down && !Rules.Fighting()) To.KnockOver(-Toward);
    return Taken;
}

void APryorsBout::Tell(const TCHAR* First,const TCHAR* Second,const TCHAR* Others) const
{
    for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
    {
        const auto* Runner=Cast<APryorsCharacter>(It->GetPawn());
        if (!Runner) continue;
        const int32 I=Side(*Runner);
        const TCHAR* Line=I==0 ? First : I==1 ? Second : Others;
        if (Line && FVector::Dist2D(Runner->GetActorLocation(),GetActorLocation())<PryorsBoutWorld::Hearing) It->CityNotice(Line);
    }
}

void APryorsBout::Start()
{
    for (int32 I=0;I<2;++I)
    {
        KeptHP[I]=Fighters[I]->HP;
        KeptArmor[I]=Fighters[I]->Armor;
        Fighters[I]->ShieldUntil=0;
    }
}

void APryorsBout::Corners()
{
    for (int32 I=0;I<2;++I)
    {
        auto& P=*Fighters[I];
        const double Half=P.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
        const FRotator Look(0,GetActorRotation().Yaw+(I ? 180. : 0.),0);
        P.GetCharacterMovement()->StopMovementImmediately();
        P.SetActorLocationAndRotation(GetActorLocation()-Look.Vector()*130.+FVector(0,0,Half+3.),Look,false,nullptr,ETeleportType::TeleportPhysics);
        if (auto* PC=Cast<APlayerController>(P.GetController())) PC->ClientSetRotation(Look,true);
        P.ForceNetUpdate();
    }
}

void APryorsBout::Finish()
{
    for (int32 I=0;I<2;++I)
    {
        auto* P=Fighters[I].Get();
        if (!IsValid(P) || P->Out() || P->Downed()) continue;
        P->HP=FMath::Max(1,KeptHP[I]);
        P->Armor=KeptArmor[I];
        P->ForceNetUpdate();
    }
    Fighters[0]=Fighters[1]=nullptr;
}

void APryorsBout::Publish()
{
    Phase=uint8(Rules.Phase);
    Seconds=uint8(FMath::Clamp(FMath::CeilToInt32(Rules.Left),0,255));
    for (int32 I=0;I<2;++I)
    {
        Wins[I]=uint8(Rules.Side[I].Wins);
        Air[I]=uint8(FMath::RoundToInt32(Rules.Side[I].Air));
        // What the screen and the other systems read. A fight never takes the last point: the ring decides who fell.
        if (auto* P=Fighters[I].Get(); Rules.Busy() && IsValid(P) && !P->Out() && !P->Downed())
        {
            P->HP=FMath::Max(1,FMath::CeilToInt32(Rules.Side[I].HP));
            P->Armor=0;
        }
    }
}

void APryorsBout::Tick(float Dt)
{
    Super::Tick(Dt);
#if !UE_BUILD_SHIPPING
    static const bool bProbe=FParse::Param(FCommandLine::Get(),TEXT("PryorsBoutNet"));
    if (bProbe) Probe();
#endif
    if (!HasAuthority()) return;
    const FVector Centre=GetActorLocation();
    const auto Away=[&](const APryorsCharacter& P)
    {
        const FVector D=P.GetActorLocation()-Centre;
        return FMath::Abs(D.Z)<250 ? D.Size2D() : MAX_dbl;
    };
    if (!Rules.Busy())
    {
        // Exactly two. A third person in the ring stops the start.
        TArray<APryorsCharacter*,TInlineAllocator<3>> In;
        for (TActorIterator<APryorsCharacter> It(GetWorld());It && In.Num()<3;++It)
            if (PryorsBoutWorld::Ready(**It) && Away(**It)<PryorsBoutRules::Ring) In.Add(*It);
        const bool bPair=In.Num()==2;
        const bool bSame=bPair && In.Contains(Fighters[0].Get()) && In.Contains(Fighters[1].Get());
        if (!bSame) Rules.Clear();
        if (bPair && !bSame) { Fighters[0]=In[0]; Fighters[1]=In[1]; }
        if (!bPair) Fighters[0]=Fighters[1]=nullptr;
        const double None[2]={};
        const bool No[2]={};
        const PryorsBoutRules::EPhase Was=Rules.Phase;
        Rules.Step(Dt,GetWorld()->GetTimeSeconds(),bPair,None,No);
        if (Was==PryorsBoutRules::EPhase::Open && Rules.Phase==PryorsBoutRules::EPhase::Gather) Tell(TEXT("Fight starting"),TEXT("Fight starting"));
        if (Rules.Busy()) { Start(); Corners(); Tell(TEXT("Get ready"),TEXT("Get ready"),TEXT("Fight starting")); }
        Publish();
        return;
    }
    double Far[2]={};
    bool Guard[2]={},bGone=false;
    for (int32 I=0;I<2;++I)
    {
        const auto* P=Fighters[I].Get();
        // Gone, driving, down for another reason or holding a weapon again.
        if (!IsValid(P) || !P->GetController() || P->Out() || P->Downed() || P->Ride || !FPryorsBlockShop::EmptyHands(*P))
        {
            if (Rules.Phase!=PryorsBoutRules::EPhase::Over) { bGone=true; Rules.Forfeit(I); Tell(I ? TEXT("Fight won") : TEXT("Fight lost"),I ? TEXT("Fight lost") : TEXT("Fight won"),TEXT("Fight over")); }
            continue;
        }
        Far[I]=Away(*P);
        Guard[I]=P->FistGuard();
    }
    const PryorsBoutRules::EPhase Was=Rules.Phase;
    const int32 Round=Rules.Round;
    // A knock ends the round inside Land, before this tick.
    static_assert(uint8(PryorsBoutRules::EPhase::Over)==5);
    Rules.Step(Dt,GetWorld()->GetTimeSeconds(),true,Far,Guard);
    if (Rules.Phase==PryorsBoutRules::EPhase::Open) { Finish(); Publish(); return; }
    if (Rules.Round!=Round) { Corners(); Tell(TEXT("Get ready"),TEXT("Get ready")); }
    if (Was==PryorsBoutRules::EPhase::Count && Rules.Phase==PryorsBoutRules::EPhase::Fight) Tell(TEXT("Fight"),TEXT("Fight"),TEXT("Fight"));
    if (Phase==uint8(PryorsBoutRules::EPhase::Fight) && !Rules.Fighting() && !bGone)
    {
        const bool bOver=Rules.Phase==PryorsBoutRules::EPhase::Over;
        const TCHAR* Won=bOver ? TEXT("Fight won") : TEXT("Round won");
        const TCHAR* Lost=bOver ? TEXT("Fight lost") : TEXT("Round lost");
        if (Rules.Winner<0) Tell(TEXT("Round drawn"),TEXT("Round drawn"),TEXT("Round drawn"));
        else Tell(Rules.Winner ? Lost : Won,Rules.Winner ? Won : Lost,bOver ? TEXT("Fight over") : TEXT("Round over"));
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BOUT round=%d winner=%d wins=%d/%d why=%d over=%d"),Rules.Round,Rules.Winner,Rules.Side[0].Wins,Rules.Side[1].Wins,int32(Rules.End),int32(bOver));
    }
    Publish();
}
