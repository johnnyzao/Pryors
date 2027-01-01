#include "PryorsDumpster.h"
#include "HeistAudio.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Net/UnrealNetwork.h"

APryorsDumpster::APryorsDumpster()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=false;
    Body=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
    SetRootComponent(Body);
    Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Lid=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lid"));
    Lid->SetupAttachment(Body);
    Lid->SetRelativeLocation(FVector(-51.25,0,121.25));
    Lid->SetCollisionProfileName(TEXT("BlockAllDynamic"));
}

void APryorsDumpster::BeginPlay()
{
    Super::BeginPlay();
    Body->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_Dumpster_Body.SM_Dumpster_Body")));
    Lid->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_Dumpster_Lid.SM_Dumpster_Lid")));
    Body->SetForcedLodModel(1);
    Lid->SetForcedLodModel(1);
}

void APryorsDumpster::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsDumpster,OpenAt);
    DOREPLIFETIME(APryorsDumpster,bLeaving);
}

void APryorsDumpster::OnRep_Lid()
{
    // A client clock behind the server must not add a pause to the opening lid.
    if (bLeaving && !HasAuthority())
        if (const auto* State=GetWorld()->GetGameState())
            OpenAt=FMath::Min(OpenAt,State->GetServerWorldTimeSeconds());
    LastLidAge=-1.;
    SetActorTickEnabled(true);
}

void APryorsDumpster::Tick(float Dt)
{
    Super::Tick(Dt);
    const auto* GS=GetWorld()->GetGameState();
    if (!GS) return;
    const double Age=GS->GetServerWorldTimeSeconds()-OpenAt;
    // Align the impact 115 ms into the closing take with the actual lid contact.
    const double Lift=bLeaving ? 0. : .49;
    const double Shut=(bLeaving ? (Duration-.55)/ExitRate : Duration)-.115;
    if (LastLidAge<Lift && Age>=Lift && Age<Lift+.35)
        HeistAudio::Play(*this,TEXT("D2"),Lid->GetComponentLocation());
    if (LastLidAge<Shut && Age>=Shut && Age<Shut+.35)
        HeistAudio::Play(*this,TEXT("D3"),Lid->GetComponentLocation());
    LastLidAge=Age;
    const double Pitch=LidPitch(Phase(!bLeaving,Age));
    Lid->SetRelativeRotation(FRotator(Pitch,0,0));
    if (Age>=TravelTime(!bLeaving)) SetActorTickEnabled(false);
}

FVector APryorsDumpster::Passage(const FVector& Outside,double T) const
{
    const FTransform Frame=GetActorTransform();
    const FVector Start=Frame.InverseTransformPosition(Outside);
    // Sample a continuous arc in the hinge frame. Keep the outer foot clear of the lip
    // until the knees are tucked. An occupied landing uses the free half of the rim.
    const double Side=FMath::Clamp(Start.Y,-54.,54.);
    struct FKeyPoint { double Time; FVector Point; FVector Tangent; };
    const FKeyPoint Keys[]={
        {0,Start,{}},{.55,{109,Side,94},{-36,0,0}},{.80,{98,Side,94},{-15,0,0}},
        {1.15,{95,Side,88},{}},{1.55,{69,Side*.84,190},{-130,-Side,124}},
        {1.75,{35,Side*.54,192},{-175,-Side*1.6,-52}},
        {1.98,{2,Side*.18,153},{-40,-Side,-305}},
        {2.32,{0,0,55},{0,0,-58}},{Duration,{0,0,53},{}}
    };
    for (int32 I=1;I<UE_ARRAY_COUNT(Keys);++I)
    {
        const auto& A=Keys[I-1];
        const auto& B=Keys[I];
        if (T>B.Time) continue;
        const double Span=B.Time-A.Time;
        return Frame.TransformPosition(FMath::CubicInterp(A.Point,A.Tangent*Span,B.Point,B.Tangent*Span,
            FMath::Clamp((T-A.Time)/Span,0.,1.)));
    }
    return Frame.TransformPosition(Keys[UE_ARRAY_COUNT(Keys)-1].Point);
}

APryorsDumpster* APryorsDumpster::Nearby(const APryorsCharacter& Player)
{
    if (!Player.OnFootNow() || Player.LockerMoving() || Player.UseStart || Player.Patient ||
        Player.Consuming || Player.UnlockStart || Player.ReloadUntil || Player.Utility || Player.HasCase()) return nullptr;
    for (TActorIterator<APryorsDumpster> It(Player.GetWorld());It;++It)
    {
        const FVector P=It->GetActorTransform().InverseTransformPosition(Player.GetActorLocation());
        if (P.Z<25 || P.Z>165 || P.X<0 || P.X>175 || FMath::Abs(P.Y)>195) continue;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(DumpsterReach),false,&Player);
        Query.AddIgnoredActor(*It);
        if (!Player.GetWorld()->LineTraceTestByChannel(Player.GetActorLocation(),It->GetActorLocation()+FVector(0,0,100),ECC_Visibility,Query))
            return *It;
    }
    return nullptr;
}

void APryorsDumpster::Use(APryorsCharacter& Player)
{
    auto* PC=Cast<APryorsPlayerController>(Player.GetController());
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
        UE_LOG(LogTemp,Display,TEXT("DUMPSTER_USE x=%.0f inside=%d ground=%d action=%d age=%.3f"),
            GetActorLocation().X,int32(Player.bInLocker),int32(Player.GetCharacterMovement()->IsMovingOnGround()),
            int32(Player.LockerAction),Player.Clock()-OpenAt);
#endif
    if (!HasAuthority() || !PC || Player.LockerAction || Player.Clock()-OpenAt<TravelTime(!bLeaving)) return;
    const bool Exit=Player.bInLocker;
    if (Exit)
    {
        if (Player.Dumpster!=this) return;
        const auto* Capsule=Player.GetCapsuleComponent();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(DumpsterExit),false,&Player);
        bool Clear=false;
        for (const FVector& Offset : {FVector(135,0,0),FVector(135,90,0),FVector(135,-90,0),
             FVector(85,165,0),FVector(85,-165,0)})
        {
            FVector Spot=GetActorTransform().TransformPosition(Offset);
            FHitResult Floor;
            if (!GetWorld()->LineTraceSingleByChannel(Floor,Spot+FVector(0,0,35),Spot-FVector(0,0,35),ECC_Pawn,Query)
                || Floor.ImpactNormal.Z<.7) continue;
            Spot.Z=Floor.ImpactPoint.Z+Capsule->GetScaledCapsuleHalfHeight()+3;
            if (GetWorld()->OverlapBlockingTestByChannel(Spot,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Query)) continue;
            FCollisionQueryParams Path=Query;
            Path.AddIgnoredActor(this);
            if (GetWorld()->LineTraceTestByChannel(GetActorLocation()+FVector(0,0,95),Spot,ECC_Visibility,Path)) continue;
            bool Taken=false;
            for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
                if (*It!=&Player && It->Present() && FVector::Dist(It->GetActorLocation(),Spot)<
                    Capsule->GetScaledCapsuleRadius()+It->GetCapsuleComponent()->GetScaledCapsuleRadius()+2) { Taken=true; break; }
            if (Taken) continue;
            Player.LockerOutside=Spot;
            Clear=true;
            break;
        }
        if (!Clear) { PC->CityNotice(TEXT("Exit blocked"),true); return; }
    }
    else
    {
        if (Nearby(Player)!=this || !Player.GetCharacterMovement()->IsMovingOnGround()) return;
        for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
            if (It->Dumpster==this && (It->bInLocker || It->LockerMoving()) && It->GetController())
            { PC->CityNotice(TEXT("Dumpster occupied"),true); return; }
        Player.LockerOutside=Player.GetActorLocation();
    }
    Player.Dumpster=this;
    Player.StartLockerStep(!Exit,Player.LockerOutside);
    bLeaving=Exit;
    OpenAt=Player.LockerStart;
    OnRep_Lid();
    ForceNetUpdate();
}

