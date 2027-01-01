#include "PryorsBout.h"
#include "PryorsCity.h"
#include "PryorsSceneryMesh.h"
#include "PryorsBlockShop.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsPlayerState.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatinePlan.h"
#include "PryorsRiseClip.h"
#include "Components/CapsuleComponent.h"
#include "Components/BoxComponent.h"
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

    static bool OnHill(const APryorsBout& Bout)
    {
        using namespace PryorsMatinePlan::Hill;
        return Bout.GetActorLocation().Equals(FVector(Centre.Y,Centre.X,SandZ)*100.,1.);
    }

    static bool Ready(const APryorsCharacter& Runner)
    {
        const auto* PS=Runner.GetPlayerState<APryorsPlayerState>();
        return PS && PS->Profile!=PryorsCity::Civil && !Runner.IsBot() && Runner.GetController() && Runner.OnFootNow() && !Runner.HasCase() && FPryorsBlockShop::EmptyHands(Runner);
    }

    // Clear the stair approaches and standing headroom above the deck.
    constexpr double Reach=960;
    // The height of the ground, or nothing where it is not level or something stands on it.
    static TOptional<double> Level(const UWorld& World,const FVector& At,int32 (&Why)[3])
    {
        double Low=MAX_dbl,High=-MAX_dbl;
        const FCollisionObjectQueryParams Ground(ECC_WorldStatic);
        for (int32 I=0;I<=28;++I)
        {
            const FVector P=At+(I>24 ? FVector(I&1 ? -730 : 520,I&2 ? 895 : -895,0) : (I ? FRotator(0,30.*I,0).Vector()*(I>12 ? Reach-40. : Ring+60.) : FVector::ZeroVector));
            FHitResult Hit;
            if (!World.LineTraceSingleByObjectType(Hit,P+FVector(0,0,350),P-FVector(0,0,400),Ground) || Hit.ImpactNormal.Z<.98) { ++Why[0]; return {}; }
            Low=FMath::Min(Low,Hit.ImpactPoint.Z);
            High=FMath::Max(High,Hit.ImpactPoint.Z);
        }
        if (High-Low>12.) { ++Why[1]; return {}; }
        FCollisionObjectQueryParams Solid(ECC_WorldStatic);
        Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
        Solid.AddObjectTypesToQuery(ECC_Vehicle);
        const FCollisionShape Room=FCollisionShape::MakeBox(FVector(Reach,Reach,280));
        if (World.OverlapAnyTestByObjectType(FVector(At.X,At.Y,High+20.+280.),FQuat::Identity,Solid,Room)) { ++Why[2]; return {}; }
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
    Gate=CreateDefaultSubobject<UCapsuleComponent>(TEXT("Sand"));
    Gate->SetupAttachment(RootComponent);
    Gate->InitCapsuleSize(338,800);
    Gate->SetRelativeLocation(FVector(0,0,290));
    Gate->SetGenerateOverlapEvents(false);
    Gate->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Gate->SetCollisionObjectType(ECC_WorldDynamic);
    Gate->SetCollisionResponseToAllChannels(ECR_Ignore);
    Gate->SetCollisionResponseToChannel(ECC_Vehicle,ECR_Block);
    Gate->SetCollisionResponseToChannel(ECC_WorldDynamic,ECR_Block);
    Gate->SetCanEverAffectNavigation(false);
    // Car hulls sweep the dynamic channel. Leave the walking routes and weapon traces alone.
    for (int32 I=-1;I<=1;++I)
    {
        auto* KeepClear=CreateDefaultSubobject<UBoxComponent>(*FString::Printf(TEXT("Approach%d"),I+1));
        KeepClear->SetupAttachment(RootComponent);
        KeepClear->InitBoxExtent(I ? FVector(150,101,80) : FVector(165,156,80));
        KeepClear->SetRelativeLocation(FVector(I ? -315 : -480,I*795,80));
        KeepClear->SetGenerateOverlapEvents(false);
        KeepClear->SetCanEverAffectNavigation(false);
        KeepClear->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        KeepClear->SetCollisionResponseToAllChannels(ECR_Ignore);
        KeepClear->SetCollisionResponseToChannel(ECC_WorldDynamic,ECR_Block);
        KeepClear->SetCollisionResponseToChannel(ECC_Vehicle,ECR_Block);
    }
    Stand=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("Stand"));
    Stand->SetupAttachment(RootComponent);
    Stand->SetCollisionProfileName(TEXT("BlockAll"));
    Stand->SetGenerateOverlapEvents(false);
    for (int32 I=0;I<3;++I)
    {
        const FRotator Facing(0,(I-1)*90.,0);
        Boards[I]=CreateDefaultSubobject<UPryorsSceneryMesh>(*FString::Printf(TEXT("Board%d"),I));
        Boards[I]->SetupAttachment(RootComponent);
        Boards[I]->SetRelativeLocationAndRotation(Facing.Vector()*449+FVector(0,0,340),Facing);
        Boards[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Boards[I]->SetCastShadow(false);
    }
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

APryorsBout* APryorsBout::Place(UWorld& World,const FVector& Plot)
{
    int32 Why[3]={};
    const auto Height=PryorsBoutWorld::Level(World,Plot,Why);
    if (!Height.IsSet())
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_BOUT fixed west plot unavailable at=%s no_ground=%d uneven=%d blocked=%d. Ring omitted."),
            *Plot.ToCompactString(),Why[0],Why[1],Why[2]);
        return nullptr;
    }
    const FVector At(Plot.X,Plot.Y,Height.GetValue());
    auto* Made=World.SpawnActor<APryorsBout>(At,FRotator(0,180,0));
    if (!Made) { UE_LOG(LogTemp,Error,TEXT("PRYORS_BOUT failed to spawn on fixed west plot")); }
    else { UE_LOG(LogTemp,Display,TEXT("PRYORS_BOUT ring at=%s"),*At.ToCompactString()); }
    return Made;
}

APryorsBout* APryorsBout::Of(const APryorsCharacter& Runner)
{
    for (const auto& Each : PryorsBoutWorld::Rings)
        if (auto* Bout=Each.Get(); Bout && Bout->GetWorld()==Runner.GetWorld() &&
            Bout->Phase>=uint8(PryorsBoutRules::EPhase::Gather) && Bout->Side(Runner)!=INDEX_NONE) return Bout;
    return nullptr;
}

void APryorsBout::BeginPlay()
{
    Super::BeginPlay();
    PryorsBoutWorld::Rings.RemoveAll([](const auto& Each){ return !Each.IsValid(); });
    PryorsBoutWorld::Rings.Add(this);
    const bool Hill=PryorsBoutWorld::OnHill(*this);
    // At yaw 90 the stand's local Y points away from the screen. The yard plan
    // uses positive Y towards it. Reflect only the hill structure and its steps.
    if (Hill)
    {
        Stand->SetRelativeScale3D(FVector(1,-1,1));
        auto* Steps=NewObject<UStaticMeshComponent>(this,TEXT("HillSteps"));
        Steps->SetupAttachment(RootComponent);
        Steps->SetRelativeTransform(Stand->GetRelativeTransform());
        Steps->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,
            TEXT("/Game/Pryors/Environments/Pipas/Tables/SM_FightHillSteps.SM_FightHillSteps")));
        Steps->SetCollisionProfileName(TEXT("BlockAll"));
        Steps->SetGenerateOverlapEvents(false);
        Steps->SetCanEverAffectNavigation(false);
        Steps->SetCastShadow(false);
        Steps->SetVisibility(false);
        Steps->SetHiddenInGame(true);
        Steps->RegisterComponent();
    }
    Stand->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Hill ?
        TEXT("/Game/Pryors/Environments/Pipas/Tables/SM_FightHillStand.SM_FightHillStand") :
        TEXT("/Game/Pryors/Environments/Pipas/Tables/SM_FightStand.SM_FightStand")));
    if (GetNetMode()!=NM_DedicatedServer)
        for (auto& Board : Boards)
            Board->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Pipas/Tables/SM_BetPaperFight.SM_BetPaperFight")));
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
    if (HasAuthority())
    {
        Bank.Close(*this,Bank.Due!=-2 ? Bank.Due : Rules.Phase==PryorsBoutRules::EPhase::Over ? Rules.Winner : -1);
        if (Rules.Busy()) Finish();
    }
    if (Panel.Seated()) if (auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController())) Panel.Leave(*PC,true);
    ClearPassage(true);
    PryorsBoutWorld::Rings.Remove(this);
    Super::EndPlay(Reason);
}

void APryorsBout::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsBout,Serial);
    DOREPLIFETIME(APryorsBout,bWindow);
    DOREPLIFETIME(APryorsBout,Pool);
    DOREPLIFETIME(APryorsBout,NamesOnPaper);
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
    if (Rules.Phase==PryorsBoutRules::EPhase::Over) Bank.Close(*this,Rules.Winner);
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
        const TCHAR* Message=I==0 ? First : I==1 ? Second : Others;
        if (Message && FVector::Dist2D(Runner->GetActorLocation(),GetActorLocation())<PryorsBoutWorld::Hearing) It->CityNotice(Message);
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

bool APryorsBout::AtPaper(const APryorsPlayerController& PC) const
{
    const auto* P=Cast<APryorsCharacter>(PC.GetPawn());
    if (!P || !P->OnFootNow() || Side(*P)>=0) return false;
    if (PlaceFor(*P)>=0) return true;
    const auto* Lobby=GetWorld()->GetAuthGameMode<APryorsLobbyMode>();
    return Lobby && Lobby->Spot(PC)==PryorsMatinePlan::Fights;
}

void APryorsBout::RefreshOdds()
{
    for (int I=0;I<2;++I) Pool[I]=Bank.Book.Side(I);
    ForceNetUpdate();
}

void APryorsBout::Publish()
{
    if (Phase!=uint8(Rules.Phase))
    {
        if (Rules.Phase==PryorsBoutRules::EPhase::Gather)
        {
            ++Serial;
            bWindow=Rules.Left==PryorsBoutRules::BetSeconds;
            Bank.Book={};
            Bank.Book.bOpen=bWindow;
            for (int I=0;I<2;++I)
            {
                const auto* PS=Fighters[I]->GetPlayerState<APryorsPlayerState>();
                FighterProof[I]=PS ? PS->SocialPlayerId : FString();
                NamesOnPaper[I]=PS ? PS->GetPlayerName() : FString();
            }
            RefreshOdds();
        }
        else
        {
            bWindow=false;
            Bank.Book.bOpen=false;
            if (Rules.Phase==PryorsBoutRules::EPhase::Over) Bank.Close(*this,Rules.Winner);
            if (Rules.Phase==PryorsBoutRules::EPhase::Open && Bank.Due==-2) Bank.Close(*this,-1);
        }
        ForceNetUpdate();
    }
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

APryorsBout* APryorsBout::Find(const UWorld* World)
{
    for (auto Each : PryorsBoutWorld::Rings)
        if (Each.IsValid() && Each->GetWorld()==World) return Each.Get();
    return nullptr;
}

FVector APryorsBout::PromptPoint(int32 PlaceIndex) const
{
    return PlaceIndex<0 ? GetActorTransform().TransformPosition(FVector(-438,126,104)) :
        Boards[PlaceIndex]->GetComponentLocation();
}

int32 APryorsBout::PlaceFor(const APryorsCharacter& Runner) const
{
    if (!Runner.OnFootNow()) return INDEX_NONE;
    const FVector Here=Runner.GetActorLocation();
    if (FVector::DistSquared(Here,PromptPoint(-2))<145.*145. &&
        GetActorTransform().InverseTransformPosition(Here).X<-380) return -2;
    for (int32 I=0;I<3;++I)
    {
        const FVector Delta=Here-PromptPoint(I);
        if (FMath::Abs(Delta.Z)<75 && Delta.Size2D()<180 && (Delta|Boards[I]->GetForwardVector())>50) return I;
    }
    return INDEX_NONE;
}

void APryorsBout::Sign(APryorsPlayerController& PC)
{
    auto* P=Cast<APryorsCharacter>(PC.GetPawn());
    auto* PS=PC.GetPlayerState<APryorsPlayerState>();
    if (!HasAuthority() || !P || !PS || PlaceFor(*P)!=-2 || Side(*P)>=0) return;
    if (!PryorsBoutWorld::Ready(*P)) { PC.CityNotice(TEXT("Free your hands"),true); return; }
    PC.CityNotice(Line.Toggle(PS->GetPlayerId()) ? TEXT("In the queue") : TEXT("Left the queue"));
}

// Keep an idle player from sealing a landing or the entrance. The sand barrier uses
// WorldDynamic, so ignoring other pawns on the approach never opens the ring.
void APryorsBout::ClearPassage(bool bEnding)
{
    const auto InWay=[this](const APryorsCharacter& P)
    {
        const FVector D=GetActorTransform().InverseTransformPosition(P.GetActorLocation());
        if (D.Z<0 || D.Z>590 || !P.OnFootNow()) return false;
        if (PryorsBoutWorld::OnHill(*this) && D.Z>235 &&
            ((D.X>=-840 && D.X<=-310 && FMath::Abs(D.Y)<890) ||
             (D.X>=-3240 && D.X< -840 && FMath::Abs(D.Y+535)<180))) return true;
        return (D.X< -315 && D.X> -720 && FMath::Abs(D.Y)<225) ||
            (D.X> -485 && D.X<268 && FMath::Abs(D.Y)>600 && FMath::Abs(D.Y)<960) ||
            (D.Z>235 && FMath::Max(FMath::Abs(D.X),FMath::Abs(D.Y))<740);
    };
    Passing.RemoveAll([&](auto Entry)
    {
        auto* P=Entry.Get();
        if (!P) return true;
        if (!bEnding && InWay(*P)) return false;
        auto* Body=P->GetCapsuleComponent();
        if (Body->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Ignore)
            Body->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        return true;
    });
    if (bEnding) return;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
    {
        auto* Body=It->GetCapsuleComponent();
        if (Body->GetCollisionResponseToChannel(ECC_Pawn)!=ECR_Block || !InWay(**It)) continue;
        Body->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
        Passing.AddUnique(*It);
    }
}

bool APryorsBout::GuardRing()
{
    const bool Closed=Phase!=0;
    for (int32 I=0;I<2;++I)
    {
        auto* Next=Closed ? Fighters[I].Get() : nullptr;
        if (Next==Admitted[I].Get()) continue;
        if (auto* Old=Admitted[I].Get()) Old->GetCapsuleComponent()->IgnoreComponentWhenMoving(Gate,false);
        Admitted[I]=Next;
        if (Next) Next->GetCapsuleComponent()->IgnoreComponentWhenMoving(Gate,true);
    }
    const auto Response=Closed ? ECR_Block : ECR_Ignore;
    if (Gate->GetCollisionResponseToChannel(ECC_Pawn)!=Response) Gate->SetCollisionResponseToChannel(ECC_Pawn,Response);
    if (!Closed || !HasAuthority()) return true;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
    {
        auto& P=**It;
        if (Side(P)>=0 || P.Ride || FMath::Abs(P.GetActorLocation().Z-GetActorLocation().Z)>650 ||
            FVector::DistSquared2D(P.GetActorLocation(),GetActorLocation())>=377.*377.) continue;
        const auto* Capsule=P.GetCapsuleComponent();
        auto* Move=P.GetCharacterMovement();
        const FCollisionQueryParams Query(NAME_None,false,&P);
        bool Placed=false;
        for (int32 K=0;K<36;++K)
        {
            const bool Hill=PryorsBoutWorld::OnHill(*this);
            const auto Site=PryorsMatinePlan::Hill::ExitSite(K);
            const FVector Base=GetActorTransform().TransformPosition(Hill ? FVector(Site.X,Site.Y,0) :
                FVector(-515-95*(K/6),(K%2 ? 1 : -1)*(145+90*((K%6)/2)),0));
            FHitResult Floor;
            // The hill's vehicle-only guard is WorldStatic too. Trace as a pedestrian.
            const FVector Up(0,0,25);
            const bool Hit=Hill ? GetWorld()->LineTraceSingleByChannel(Floor,Base+Up,Base-Up,ECC_Pawn,Query) :
                GetWorld()->LineTraceSingleByObjectType(Floor,Base+Up,Base-Up,FCollisionObjectQueryParams(ECC_WorldStatic),Query);
            if (!Hit || !Move->IsWalkable(Floor) || (Hill && FMath::Abs(Floor.ImpactPoint.Z-Base.Z)>2)) continue;
            const FVector Target=Floor.ImpactPoint+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+2);
            if (GetWorld()->OverlapBlockingTestByChannel(Target,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Query)) continue;
            // Pawns on the approach can ignore Pawn. Include those already moved this tick.
            bool Taken=false;
            for (TActorIterator<APryorsCharacter> Other(GetWorld());Other;++Other)
                if (*Other!=&P && FMath::Abs(Other->GetActorLocation().Z-Target.Z)<2*Capsule->GetScaledCapsuleHalfHeight() &&
                    FVector::Dist2D(Target,Other->GetActorLocation())<Capsule->GetScaledCapsuleRadius()+Other->GetCapsuleComponent()->GetScaledCapsuleRadius()+2)
                { Taken=true; break; }
            if (Taken || !P.TeleportTo(Target,P.GetActorRotation(),false,true)) continue;
            Move->StopMovementImmediately();
            Move->SetMovementMode(MOVE_Walking);
            P.ForceNetUpdate();
            Placed=true;
            break;
        }
        if (!Placed) return false;
    }
    return true;
}

void APryorsBout::Gather(double Dt)
{
    using namespace PryorsBoutRules;
    const double Now=GetWorld()->GetTimeSeconds();
    TMap<int32,APryorsCharacter*> Ready;
    TArray<APryorsCharacter*> Inside;
    bool Spectator=false;
    for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
    {
        auto* P=Cast<APryorsCharacter>(It->GetPawn());
        auto* PS=It->GetPlayerState<APryorsPlayerState>();
        if (!P || !PS) continue;
        const FVector D=P->GetActorLocation()-GetActorLocation();
        const bool Eligible=PryorsBoutWorld::Ready(*P);
        if (Eligible) Ready.Add(PS->GetPlayerId(),P);
        if (Eligible && D.Size2D()<Ring && FMath::Abs(D.Z)<250) Inside.Add(P);
        else if (P->OnFootNow() && (D.Size2D()<PryorsBoutWorld::Hearing ||
            (PryorsBoutWorld::OnHill(*this) && APryorsLobbyMode::Spot(**It)==PryorsMatinePlan::Fights))) Spectator=true;
    }
    if (Rules.Phase==EPhase::Gather)
    {
        if (!Inside.Contains(Fighters[0].Get()) || !Inside.Contains(Fighters[1].Get()))
        {
            Rules.Clear();
            Fighters[0]=Fighters[1]=nullptr;
            Publish();
            return;
        }
    }
    else
    {
        for (int Id : std::vector<int>(Line.Names)) if (!Ready.Contains(Id)) Line.Toggle(Id);
        Line.Expire(Now,[&](int Id){ return Inside.Contains(Ready.FindRef(Id)); });
        const bool Opponent=Inside.Num()>1 || (Inside.Num()==1 && !Line.Names.empty() && Inside[0]!=Ready.FindRef(Line.Names.front()));
        if (Line.Call(Now,Opponent))
            for (int I=0;I<Line.Reserved;++I)
                CastChecked<APryorsPlayerController>(Ready[Line.Names[I]]->GetController())->CityNotice(TEXT("Enter the ring / 20 seconds"));
        if (Line.Reserved==2)
        {
            for (int I=0;I<2;++I) if (!Inside.Contains(Ready[Line.Names[I]])) return;
            for (int I=0;I<2;++I) Fighters[I]=Ready[Line.Names[I]];
            Line.Take();
        }
        else
        {
            if (Inside.Num()<2) return;
            if (!Line.Names.empty())
            {
                auto* First=Ready[Line.Names.front()];
                if (!Inside.Contains(First)) return;
                Inside.Swap(0,Inside.IndexOfByKey(First));
                Line.Toggle(Line.Names.front());
            }
            Fighters[0]=Inside[0]; Fighters[1]=Inside[1];
        }
    }
    const double None[2]={};
    const bool No[2]={};
    const EPhase Was=Rules.Phase;
    Rules.Step(Dt,Now,true,None,No);
    if (Was==EPhase::Open)
    {
        if (Spectator || Inside.Num()>2) Rules.Left=BetSeconds;
        Tell(TEXT("Fight starting"),TEXT("Fight starting"));
    }
    if (Rules.Busy()) { Start(); Corners(); Tell(TEXT("Get ready"),TEXT("Get ready"),TEXT("Fight starting")); }
    Publish();
}

void APryorsBout::Tick(float Dt)
{
    Super::Tick(Dt);
#if !UE_BUILD_SHIPPING
    static const bool bProbe=FParse::Param(FCommandLine::Get(),TEXT("PryorsBoutNet"));
    if (bProbe) Probe();
    static const bool bBookProbe=FParse::Param(FCommandLine::Get(),TEXT("PryorsBookNet"));
    if (bBookProbe) ProbeBook();
#endif
    if (GetNetMode()!=NM_DedicatedServer)
        if (auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController()); PC && PC->IsLocalController())
        {
            if (Panel.Seated() && !AtPaper(*PC)) Panel.Leave(*PC,true);
            Panel.Tick(*PC,Dt);
        }
    ClearPassage();
    const bool Cleared=GuardRing();
    if (!HasAuthority()) return;
    const double ClockNow=GetWorld()->GetTimeSeconds();
    if (ClockNow>=NextDesks)
    {
        NextDesks=ClockNow+1;
        for (TActorIterator<APryorsFightDesk> It(GetWorld());It;++It) if (!IsValid(It->GetOwner())) It->Destroy();
        for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
            if (!APryorsFightDesk::For(**It))
            {
                FActorSpawnParameters Params;
                Params.Owner=*It;
                GetWorld()->SpawnActor<APryorsFightDesk>(FVector::ZeroVector,FRotator::ZeroRotator,Params);
            }
    }
    if (Bank.Due!=-2 && ClockNow>=RetryAt)
    {
        RetryAt=ClockNow+1;
        Bank.Close(*this,Bank.Due);
    }
    if (Bank.Due!=-2) return;
    if (!Cleared && Rules.Phase!=PryorsBoutRules::EPhase::Over)
    {
        if (Rules.Busy()) Finish();
        Fighters[0]=Fighters[1]=nullptr;
        Rules.Clear();
        Publish();
        GuardRing();
        return;
    }
    const FVector Centre=GetActorLocation();
    const auto Away=[&](const APryorsCharacter& P)
    {
        const FVector D=P.GetActorLocation()-Centre;
        return FMath::Abs(D.Z)<250 ? D.Size2D() : MAX_dbl;
    };
    if (!Rules.Busy())
    {
        Gather(Dt);
        GuardRing();
        return;
    }
    double Far[2]={};
    bool Guard[2]={},Missing[2]={};
    for (int32 I=0;I<2;++I)
    {
        const auto* P=Fighters[I].Get();
        // Gone, driving, down for another reason or holding a weapon again.
        if (!IsValid(P) || !P->GetController() || P->Out() || P->Downed() || P->Ride || P->HasCase() || !FPryorsBlockShop::EmptyHands(*P))
        {
            Missing[I]=true;
            continue;
        }
        Far[I]=Away(*P);
        Guard[I]=P->FistGuard();
    }
    Rules.Missing(Missing[0],Missing[1]);
    const PryorsBoutRules::EPhase Was=Rules.Phase;
    const int32 Round=Rules.Round;
    // A knock ends the round inside Land, before this tick.
    static_assert(uint8(PryorsBoutRules::EPhase::Over)==5);
    if (Was!=PryorsBoutRules::EPhase::Over || Phase==uint8(Was))
        Rules.Step(Dt,GetWorld()->GetTimeSeconds(),true,Far,Guard);
    if (Rules.Phase==PryorsBoutRules::EPhase::Over)
    {
        Bank.Close(*this,Rules.Winner);
        if (Bank.Due!=-2) return;
    }
    if (Rules.Phase==PryorsBoutRules::EPhase::Open) { Finish(); Publish(); return; }
    if (Rules.Round!=Round) { Corners(); Tell(TEXT("Get ready"),TEXT("Get ready")); }
    if (Was==PryorsBoutRules::EPhase::Count && Rules.Phase==PryorsBoutRules::EPhase::Fight) Tell(TEXT("Fight"),TEXT("Fight"),TEXT("Fight"));
    if ((Phase==uint8(PryorsBoutRules::EPhase::Fight) && !Rules.Fighting()) ||
        (Rules.Phase==PryorsBoutRules::EPhase::Over && Phase!=uint8(Rules.Phase)))
    {
        const bool bOver=Rules.Phase==PryorsBoutRules::EPhase::Over;
        const TCHAR* Won=bOver ? TEXT("Fight won") : TEXT("Round won");
        const TCHAR* Lost=bOver ? TEXT("Fight lost") : TEXT("Round lost");
        if (Rules.Winner<0 && bOver) Tell(TEXT("Fight drawn"),TEXT("Fight drawn"),TEXT("Fight drawn"));
        else if (Rules.Winner<0) Tell(TEXT("Round drawn"),TEXT("Round drawn"),TEXT("Round drawn"));
        else Tell(Rules.Winner ? Lost : Won,Rules.Winner ? Won : Lost,bOver ? TEXT("Fight over") : TEXT("Round over"));
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BOUT round=%d winner=%d wins=%d/%d why=%d over=%d"),Rules.Round,Rules.Winner,Rules.Side[0].Wins,Rules.Side[1].Wins,int32(Rules.End),int32(bOver));
    }
    Publish();
}
