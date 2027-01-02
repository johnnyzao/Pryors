#include "PryorsCharacter.h"
#include "PryorsArena.h"
#include "PryorsBout.h"
#include "PryorsBlockShop.h"
#include "PryorsBoxingAudio.h"
#include "PryorsBodyMesh.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsShot.h"
#include "PryorsShopGlass.h"
#include "PryorsPlayerState.h"
#include "PryorsCity.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Sound/SoundBase.h"

namespace
{
    constexpr double GuardSeconds=1.65;
    constexpr double LinkSeconds=.96;
    constexpr double ContactPhase=.45;
    constexpr double PunchLength(bool Cross) { return Cross ? .58 : .46; }
}

bool APryorsCharacter::CanBox() const
{
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    if (!State || State->Elapsed()<0 || !OnFootNow() || LockerAction || Utility || HasCase() || Patient || Consuming ||
        ReloadUntil || UseStart || UnlockStart || HandsTaken() || IsBot() ||
        !GetCharacterMovement()->IsMovingOnGround() || Sprinting() ||
        PryorsArena::Protected(*this)) return false;
    // In a ring the fists wait for the bell. Where nobody fights, the ring is the only exception.
    if (const auto* Bout=APryorsBout::Of(*this); Bout ? !Bout->Fighting() : State->bPeaceful) return false;
    if (!FPryorsBlockShop::EmptyHands(*this)) return false;
    const auto& Draw=HasAuthority() ? DrawClock : CastChecked<UPryorsBodyMesh>(GetMesh())->HandGesture;
    if (Draw.Active() || Draw.Model!=INDEX_NONE) return false;
    if (const auto* PS=GetPlayerState<APryorsPlayerState>(); PS && PS->Profile==PryorsCity::Civil) return false;
    const auto* PC=Cast<APryorsPlayerController>(Controller);
    if (!PC || PC->HasHeistGold() || PC->bCashTaking || PC->Trading() || PC->FieldOpen()) return false;
    const double Now=Clock();
    return Now>=EquipUntil && Now-ThrowAt>=ThrowRecovery;
}

void APryorsCharacter::OnRep_BoxingStamp()
{
    if (!BoxingStamp) return;
    // Server clock corrections after travel can exceed an entire punch. Catch up
    // once, then play continuously. Keep the true age for initial relevancy.
    const double Age=FMath::Max(0.,Clock()-FMath::Abs(BoxingStamp));
    BoxingVisualStart=GetWorld()->GetTimeSeconds()-(HasActorBegunPlay() ? FMath::Min(Age,.08) : Age);
}

double APryorsCharacter::BoxingAge() const
{
    return HasAuthority() ? Clock()-FMath::Abs(BoxingStamp) : GetWorld()->GetTimeSeconds()-BoxingVisualStart;
}

bool APryorsCharacter::FistGuard() const
{
    if (!(IsLocallyControlled() ? bAiming : bAimPose) || !bHolstered || !OnFootNow() || Utility || Consuming) return false;
    if (BoxingStamp && BoxingAge()<PunchLength(BoxingCross())) return false;
    const auto* Bout=APryorsBout::Of(*this);
    return Bout && Bout->Fighting();
}

float APryorsCharacter::BoxingGuard() const
{
    if (FistGuard()) return 1.f;
    if (!BoxingStamp || !OnFootNow() || Utility || Consuming || Patient || UnlockStart || LockerAction) return 0.f;
    return float(FMath::Clamp((GuardSeconds-BoxingAge())/.18,0.,1.));
}

float APryorsCharacter::BoxingPhase() const
{
    if (BoxingGuard()<=0.f) return -1.f;
    const double Phase=BoxingAge()/PunchLength(BoxingCross());
    return Phase>=0. && Phase<=1. ? float(Phase) : -1.f;
}

void APryorsCharacter::ServerPunch_Implementation()
{
    const double Now=Clock();
    if (Now<BoxingReady || bPunchPending || !CanBox()) return;
    const bool Cross=BoxingStamp>0. && Now-BoxingStamp<=LinkSeconds;
    ShieldUntil=0.;
    BoxingStamp=Cross ? -Now : Now;
    BoxingReady=Now+PunchLength(Cross);
    if (auto* Bout=APryorsBout::Of(*this))
    {
        if (Bout->Tired(*this)) BoxingReady=Now+PunchLength(Cross)*PryorsBoutRules::TiredPace;
        Bout->Throw(*this,Cross);
    }
    bPunchPending=true;
    UpdateFacing();
    ForceNetUpdate();
}

void APryorsCharacter::TickBoxing()
{
    const double Age=Clock()-FMath::Abs(BoxingStamp);
    if (Age>=GuardSeconds || !CanBox())
    {
        BoxingStamp=0.;
        bPunchPending=false;
        ForceNetUpdate();
        return;
    }
    const bool Cross=BoxingCross();
    if (!bPunchPending || Age<PunchLength(Cross)*ContactPhase) return;
    bPunchPending=false;

    // Contact starts at chest height, never at the camera. The first surface stops the fist.
    const FVector Chest=PryorsShot::SightPoints(*this).Points[1];
    const FVector Start(GetActorLocation().X,GetActorLocation().Y,Chest.Z);
    const auto PunchAim=GetBaseAimRotation();
    const double Pitch=FMath::Clamp(FRotator::NormalizeAxis(double(PunchAim.Pitch)),-75.,28.);
    constexpr double Reach=140.;
    const FRotator Look(Pitch,PunchAim.Yaw,0.);
    const FVector End=Start+Look.Vector()*Reach;
    FHitResult Hit;
    uint8 Kind=0;
    uint64 Address=0;
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(Boxing),false,this);
    PryorsShot::Resolve(GetWorld(),Start,End,Query,Hit,Kind,Address);
    if (auto* ShopGlass=Cast<APryorsShopGlass>(Hit.GetActor()))
    {
        ShopGlass->BreakAt(Hit.GetComponent(),Hit.ImpactPoint,this);
        return;
    }
    if (!Hit.bBlockingHit)
    {
        // At arm's length the shoulder ray can be a torso width away from the fist.
        // Use it only to pick a direction. The chest trace still owns reach and cover.
        const FVector Eye=ShotOrigin();
        const FVector Lens=ShoulderCamera(Eye,Look,0.f,bLeftHold ? -1.f : 1.f);
        const double Skip=FMath::Max(0.,FVector::DotProduct(Eye-Lens,Look.Vector()));
        FHitResult Sight;
        PryorsShot::Resolve(GetWorld(),Lens,Lens+Look.Vector()*(Skip+Reach),Query,Sight,Kind,Address,0.,Skip);
        if (!Cast<APryorsCharacter>(Sight.GetActor())) return;
        const FVector Toward=Sight.ImpactPoint-Start;
        if (Toward.SizeSquared()>Reach*Reach || FVector::DotProduct(Toward,Look.Vector())<=0.) return;
        PryorsShot::Resolve(GetWorld(),Start,Start+Toward.GetSafeNormal()*Reach,Query,Hit,Kind,Address);
    }
    auto* Target=Cast<APryorsCharacter>(Hit.GetActor());
    if (!Target || Target->Ride || (PryorsShot::IsLegs(Hit) && !Target->Downed())) return;
    const bool Head=PryorsShot::IsHead(Hit);
    const FVector Points[]={Hit.ImpactPoint};
    HitRunner(Target,Points,Head ? 1 : 0,0.,0,Head ? 18 : 15);
}

void APryorsCharacter::PunchContact_Implementation(APryorsCharacter* Victim,FVector_NetQuantize10 Point,uint8 Take)
{
    if (!Victim || Victim->IsLocallyControlled() || !HurtCues.IsValidIndex(Take)) return;
    PryorsBoxingAudio::Play(GetWorld(),Point,HurtCues[Take]);
}
