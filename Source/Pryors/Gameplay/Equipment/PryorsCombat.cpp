#include "PryorsPlayerState.h"
#include "PryorsArena.h"
#include "PryorsBout.h"
#include "PryorsMuzzle.h"
#include "PryorsDumpster.h"
#include "PryorsRewind.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsSwimMovement.h"
#include "PryorsIronView.h"
#include "PryorsHomeMode.h"
#include "PryorsDownRules.h"
#include "Animation/AnimSequence.h"
#include "PryorsCaldera.h"
#include "PryorsCity.h"
#include "PryorsSfx.h"
#include "TimerManager.h"
#include "PryorsBlock.h"
#include "PryorsAlpha.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsSeats.h"
#include "PryorsCar.h"
#include "PryorsFleetHeight.h"
#include "PryorsPassengerPose.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "Identity/PryorsPlayerName.h"
#include "PryorsGuildEmblem.h"
#include "PryorsSettings.h"
#include "PryorsRunnerAppearance.h"
#include "Heists/Missions/HeistMissions.h"
#include "Heists/Missions/KillContracts.h"
#include "Modes/Hardcore/PryorsHardcoreMode.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "PryorsBodyMesh.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundWave.h"
#include "UObject/StrongObjectPtr.h"

FVector APryorsCharacter::SeatedHead() const
{
    if (!Ride) return GetActorLocation();
    // Cabin coordinates relative to each chassis pivot, in garage order.
    static const FVector FrontLeft[]={
        {}, {}, {}, {}, {}, {}, {}, // Retired IDs
        {-24,-36,25}, {-9,0,89}, {-10,0,87}, {-8,-37,60}, {-12,-35,50}, {-3,-37,46}, {-12,-35,46}, {-15,-34.5,41}, {-25,-34.5,39.5}, {-17,-34.5,38}, {24,-39,75}, {46,-41,85},
        {-2,-35,50}, {-3,-37,46}, {-4,-35,50}
    };
    static_assert(UE_ARRAY_COUNT(FrontLeft)==APryorsCar::LastGarageCar+1);
    const int32 Model=Ride->FleetIndex();
    static_assert(UE_ARRAY_COUNT(PryorsDrivingPose::Profiles)<=UE_ARRAY_COUNT(FrontLeft));
    if ((RideSeat==0 && PryorsDrivingPose::HasProfile(Model)) || PryorsPassengerPose::HasSeat(Model,RideSeat))
    {
        const auto Occupant=PryorsPassengerPose::Fit(Model,RideSeat);
        if (Ride->IsMotorcycle() && Ride->CabinFrame())
            return Ride->CabinFrame()->GetComponentTransform().TransformPosition(FVector(Occupant.X,Occupant.Y,Occupant.Z+59.));
        return Ride->GetActorTransform().TransformPosition(FVector(Occupant.X,Occupant.Y,Occupant.Z));
    }
    FVector Seat=FrontLeft[Model];
    // Rise with the cabin, keeping the head level with its headrest and
    // window. The pivot sits 73 cm above the road.
    Seat.Z=PryorsFleetHeight::Raise(Model,Seat.Z+73.)-73.;
    if (RideSeat==1) Seat.Y=-Seat.Y;
    if (RideSeat==2) Seat=FVector(Seat.X-65.,-Seat.Y,Seat.Z-5.);
    return Ride->GetActorTransform().TransformPosition(Seat);
}

bool APryorsCharacter::East() const
{
    const auto* PS=GetPlayerState<APryorsPlayerState>();
    return IsBot() ? bBotEast : PS && PS->bEast;
}
void APryorsPlayerController::AnnounceKill_Implementation(const FString& KillerName,const FString& KillerTag,int32 KillerLook,uint8 KillerRole,
    const FString& VictimName,const FString& VictimTag,int32 VictimLook,uint8 VictimRole,
    const FString& AssistName,const FString& AssistTag,int32 AssistLook,uint8 AssistRole,
    bool bHead,bool bSmoke,bool bBlind,uint8 WeaponId,uint32 VictimKey,double KnockTime,bool bKnockEvent)
{
    auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    if (!IsLocalController() || !GS) return;
    auto& Kills=GS->Kills;
    const double Now=GetWorld()->GetTimeSeconds();
    Kills.RemoveAll([Now](const FPryorsKill& Row){return Now-Row.At>=3.89;});
    const bool Transition=!bKnockEvent && Kills.RemoveAll([=](const FPryorsKill& Row)
    {
        return Row.Knocked && Row.VictimKey==VictimKey && Row.KnockTime==KnockTime;
    })>0;
    if (Kills.Num()>=32) Kills.RemoveAt(0);
    // Only a valid three-letter sigla reaches the feed, and the emblem only with it.
    const auto Tag=[](const FString& T){ return PryorsGuildEmblem::ValidTag(T) ? T : FString(); };
    const auto Look=[](const FString& T,int32 L){ return PryorsGuildEmblem::ValidTag(T) && L>=0 && L<=0xFFFF ? L : -1; };
    Kills.Add(FPryorsKill{KillerName,VictimName,AssistName,Tag(KillerTag),Tag(VictimTag),Tag(AssistTag),
        Look(KillerTag,KillerLook),Look(VictimTag,VictimLook),Look(AssistTag,AssistLook),
        KillerRole,VictimRole,AssistRole,bHead,bSmoke,bBlind,!AssistName.IsEmpty(),WeaponId,Now,
        VictimKey,KnockTime,bKnockEvent,Transition});
}

FPryorsKillCredit APryorsCharacter::KillCredit(const APryorsCharacter& Victim,bool bHead,bool bSmoke,uint8 WeaponId) const
{
    FPryorsKillCredit Credit;
    Credit.Killer=const_cast<APryorsCharacter*>(this);
    Credit.bHead=bHead;
    Credit.bSmoke=bSmoke;
    Credit.bBlind=BlindUntil>Clock();
    Credit.WeaponId=WeaponId;
    auto* Helper=Victim.FlashSource.Get();
    if (Helper && Helper!=this && Helper!=&Victim && PryorsAlpha::SameTeam(*Helper,*this) && Victim.BlindUntil>Clock()) Credit.Helper=Helper;
    return Credit;
}

static void PublishCombatEvent(const APryorsCharacter& Victim,const FPryorsKillCredit& Credit,bool bKnockEvent);

void APryorsCharacter::RecordKill(const APryorsCharacter& Victim,const FPryorsKillCredit& Credit,bool bRevived)
{
    auto* Killer=Credit.Killer.Get();
    auto* GS=Victim.GetWorld()->GetGameState<APryorsGameState>();
    if (!Victim.HasAuthority() || !GS || !Killer || Killer==&Victim) return;
    // Both revival and elimination settle the life. Only death shows a skull.
    if (!PryorsAlpha::IsPracticeTarget(Victim))
    {
        ++Killer->KOs;
        Killer->ForceNetUpdate();
    }
    if (bRevived) return;
    if (GS->bCity && !GS->bPeaceful && !PryorsArena::Active(Victim.GetWorld()) && !Killer->Out())
    {
        const auto* Target=Victim.GetPlayerState<APryorsPlayerState>();
        if (Target && Target->Profile==PryorsCity::Civil)
            if (auto* Offender=Killer->GetPlayerState<APryorsPlayerState>())
                Offender->AddCivilianKill(Victim.IsBot() || Target->IsABot());
    }
    if (auto* Operation=Victim.GetWorld()->GetAuthGameMode<APryorsHardcoreMode>())
        Operation->Confirmed(Victim,*Killer);
    if (!Killer->IsBot() && !PryorsArena::Active(Victim.GetWorld()))
        if (auto* PC=Cast<APryorsPlayerController>(Killer->GetController()))
            PryorsKillContracts::Record(PC->FindComponentByClass<UHeistMissions>(),*Killer,Victim,Credit);
    // A reliable, damage-free notification also covers bleed-out.
    // Only the credited player receives the badge and the kill cue.
    if (!Killer->IsBot()) Killer->ConfirmOpponent(true,Credit.bHead,0,0,false,Victim.WearsRaven());
    PublishCombatEvent(Victim,Credit,false);
}

static void PublishCombatEvent(const APryorsCharacter& Victim,const FPryorsKillCredit& Credit,bool bKnockEvent)
{
    const auto* Killer=Credit.Killer.Get();
    if (!Victim.HasAuthority() || !Killer || Killer==&Victim) return;
    const auto NameOf=[](const APryorsCharacter& Runner)->FString
    {
        // The same name the nametag stamps: street bots carry theirs in the player state too.
        const auto* PS=Runner.GetPlayerState<APryorsPlayerState>();
        const FString Name=PS ? PS->GetPlayerName().TrimStartAndEnd().Left(PryorsPlayerName::MaxLength) : FString();
        if (!Name.IsEmpty()) return Name;
        return Runner.IsBot() ? FString::Printf(TEXT("Bot %02d"),Runner.BotNumber) : FString(TEXT("Player"));
    };
    // The sigla the nametag stamps next to the name.
    const auto TagOf=[](const APryorsCharacter& Runner)->FString
    {
        const auto* PS=Runner.GetPlayerState<APryorsPlayerState>();
        return PS && PS->GuildLook>=0 && PryorsGuildEmblem::ValidTag(PS->GuildTag) ? PS->GuildTag : FString();
    };
    const auto LookOf=[&TagOf](const APryorsCharacter& Runner)->int32
    {
        const auto* PS=Runner.GetPlayerState<APryorsPlayerState>();
        return PS && !TagOf(Runner).IsEmpty() ? PS->GuildLook : -1;
    };
    const auto RoleOf=[](const APryorsCharacter& Runner)->uint8
    {
        if (const auto* PS=Runner.GetPlayerState<APryorsPlayerState>()) return PS->Profile;
        return Runner.East() ? PryorsCity::Police : PryorsCity::Thief;
    };
    const auto* Helper=Credit.Helper.Get();
    const bool Assisted=Helper!=nullptr;
    const FString KillerName=NameOf(*Killer), VictimName=NameOf(Victim), HelperName=Assisted ? NameOf(*Helper) : FString();
    const FString KillerTag=TagOf(*Killer), VictimTag=TagOf(Victim), HelperTag=Assisted ? TagOf(*Helper) : FString();
    const int32 KillerLook=LookOf(*Killer), VictimLook=LookOf(Victim), HelperLook=Assisted ? LookOf(*Helper) : -1;
    const uint8 KillerRole=RoleOf(*Killer), VictimRole=RoleOf(Victim), HelperRole=Assisted ? RoleOf(*Helper) : 0;

    // Sample the victim's position at elimination, even for delayed damage and bleed-out.
    constexpr double RadiusCm=15000.;
    const FVector Origin=Victim.GetActorLocation();
    for (auto It=Victim.GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        auto* PC=Cast<APryorsPlayerController>(It->Get());
        if (!PC) continue;
        const APawn* Viewer=PC->GetPawn();
        if (!Viewer) continue;
        const bool Participant=Viewer==Killer || Viewer==&Victim || Viewer==Helper;
        if (!Participant && FVector::DistSquared2D(Viewer->GetActorLocation(),Origin)>FMath::Square(RadiusCm)) continue;
        PC->AnnounceKill(KillerName,KillerTag,KillerLook,KillerRole,
            VictimName,VictimTag,VictimLook,VictimRole,HelperName,HelperTag,HelperLook,HelperRole,
            Credit.bHead,Credit.bSmoke,Credit.bBlind,Credit.WeaponId,Victim.GetUniqueID(),Victim.DownAt,bKnockEvent);
    }
}

void APryorsCharacter::HitRunner(APryorsCharacter* Other,TConstArrayView<FVector> Points,uint16 HeadMask,double ShotAge,uint16 LegMask,int32 PunchDamage)
{
    if (!HasAuthority() || !Other || Other==this || Other->Out() || Points.IsEmpty() || Downed()) return;
    // Two people in a ring only hurt each other, and only with their fists.
    if (auto* Bout=APryorsBout::Of(*Other); Bout || APryorsBout::Of(*this))
    {
        const int32 Taken=Bout && PunchDamage>0 ? Bout->Land(*this,*Other,PunchDamage) : 0;
        if (Taken<=0) return;
        PunchContact(Other,FVector_NetQuantize10(Points[0]),uint8(FMath::RandRange(0,2)));
        Other->React((Other->GetActorLocation()-GetActorLocation()).GetSafeNormal());
        Other->ForceNetUpdate();
        ConfirmOpponent(false,HeadMask!=0,Taken,0,false);
        return;
    }
    if (APryorsGameState::Peaceful(GetWorld())) return;
    bool bCivilTarget=false;
    if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>(); GS && GS->bCity)
    {
        const auto* A=GetPlayerState<APryorsPlayerState>();
        const auto* B=Other->GetPlayerState<APryorsPlayerState>();
        if (!A || !B || A->Profile==PryorsCity::Civil) return;
        bCivilTarget=B->Profile==PryorsCity::Civil;
        if (bCivilTarget && A->Profile!=PryorsCity::Thief) return;
    }
    const bool bPracticeTarget=PryorsAlpha::IsPracticeTarget(*Other);
    const bool bSameSide=!bCivilTarget && PryorsAlpha::SameTeam(*this,*Other) && !bPracticeTarget;
    PryorsRules::DamageEvent Event;
    FVector Point=Points[0];
    if (PunchDamage>0)
    {
        Event.Head=HeadMask!=0;
        Event.Total=PunchDamage;
    }
    else
    {
        const auto* Capsule=Other->GetCapsuleComponent();
        double Radius=Capsule->GetScaledCapsuleRadius(),HalfHeight=Capsule->GetScaledCapsuleHalfHeight();
        FVector Forward=Other->GetActorForwardVector(),Centre=Capsule->GetComponentLocation();
        if (ShotAge>0. && !Other->Ride)
            PryorsRewind::BodyFrame(Other,ShotAge,Centre,Forward,Radius,HalfHeight);
        const auto& Profile=PryorsRules::Designs[DesignIndex()];
        for (int32 Index=0;Index<Points.Num();++Index)
        {
            const FVector& Contact=Points[Index];
            const double Along=(Contact.Z-Centre.Z)/HalfHeight;
            const bool bHead=HeadMask==0x8000 ? Along>=.62 : (HeadMask&(1u<<Index))!=0;
            // A traced shot knows the volume it met. Other callers only have the height.
            const auto Part=LegMask==0x8000 ? PryorsRules::BodyZoneAt(Along) :
                (LegMask&(1u<<Index)) ? PryorsRules::HitZone::Legs : PryorsRules::HitZone::Upper;
            const auto Zone=bHead ? PryorsRules::HitZone::Head :
                Other->Ride ? PryorsRules::HitZone::Upper : Part;
            if (bHead && !Event.Head) Point=Contact;
            Event.Add(Profile,Zone,FVector::Dist(GetActorLocation(),Contact)*.01,
                PryorsFps::RangeMultiplier(DesignIndex(),WeaponLevel()));
        }
    }
    if (Other->Downed())
    {
        // Knock health takes the shot directly. The kill stays with whoever knocked the runner.
        const int32 Damage=bSameSide || Other->ShieldUntil>Clock() ? 0 : PryorsRules::DamageProfile::Round(Event.Total);
        if (Damage<=0) return;
        const int32 Left=PryorsDown::AfterHit(Other->DownHP,Damage);
        if (PunchDamage>0) PunchContact(Other,FVector_NetQuantize10(Point),uint8(FMath::RandRange(0,2)));
        else RunnerImpact(Other,FVector_NetQuantize10(Point),Event.Head,uint8(FMath::RandRange(0,1)));
        const int32 Applied=Other->DownHP-Left;
        Other->DownHP=Left;
        Other->React((Other->GetActorLocation()-GetActorLocation()).GetSafeNormal());
        if (!Left)
        {
            Other->DownCredit=KillCredit(*Other,Event.Head,Caldera::Obscured(GetWorld(),GetPawnViewLocation(),Point),PunchDamage>0 ? uint8(255) : uint8(DesignIndex()));
            GetWorld()->GetAuthGameMode<APryorsGameMode>()->Eliminate(Other);
        }
        Other->ForceNetUpdate();
        if (!IsBot()) ConfirmOpponent(Left==0,Event.Head,Applied,0,false);
        return;
    }
    const PryorsRules::Protection Before{Other->EffectiveHealth(),Other->Armor};
    const auto Result=Event.Resolve(Before,bSameSide,Other->ShieldUntil>Clock());
    if (!Result.Applied) return;
    const auto After=Result.Remaining;
    const bool Head=Event.Head;
    if (PunchDamage>0) PunchContact(Other,FVector_NetQuantize10(Point),uint8(FMath::RandRange(0,2)));
    else RunnerImpact(Other,FVector_NetQuantize10(Point),Head,uint8(FMath::RandRange(0,1)));
    Other->ApplyEffectiveDamage(After.HP,After.Armor);
    Other->UseStart=0;
    Other->React((Other->GetActorLocation()-GetActorLocation()).GetSafeNormal());
    if (!After.HP)
    {
        const auto Credit=KillCredit(*Other,Head,Caldera::Obscured(GetWorld(),GetPawnViewLocation(),Point),PunchDamage>0 ? uint8(255) : uint8(DesignIndex()));
        if (!APryorsHomeMode::Fell(*Other)) GetWorld()->GetAuthGameMode<APryorsGameMode>()->Fall(Other);
        if (Other->Out()) RecordKill(*Other,Credit);
        else if (Other->Downed()) Other->RecordKnock(Credit);
    }
    Other->ForceNetUpdate();
    if (!IsBot()) ConfirmOpponent(Other->Out(),Head,Result.Applied,Before.Armor-After.Armor,Before.Armor>0 && After.Armor==0);
}
void APryorsCharacter::React_Implementation(FVector_NetQuantizeNormal Direction)
{
    HurtAt=Clock();
    // Only the fall uses the direction. A hit never moves a standing body.
    Reaction=Direction;
    if (IsLocallyControlled() && !IsBot() && !HurtCues.IsEmpty())
    {
        // Never the same sound twice in a row.
        static int32 Last=0;
        Last=(Last+FMath::RandRange(1,HurtCues.Num()-1))%HurtCues.Num();
        // The attacker hears the mono take at the body, the victim the stereo one.
        static TArray<TStrongObjectPtr<USoundWave>> OwnHurt;
        if (OwnHurt.IsEmpty() && PryorsSfx::CanPlay(GetWorld()))
            for (const auto& Cue:HurtCues) OwnHurt.Emplace(Cue ? PryorsSfx::LoadOwn(*Cue->GetName()) : nullptr);
        if (OwnHurt.IsValidIndex(Last) && OwnHurt[Last].IsValid()) UGameplayStatics::PlaySound2D(this,OwnHurt[Last].Get(),.15848932f);
#if !UE_BUILD_SHIPPING
        if (HurtCues[Last] && PryorsSfx::CanPlay(GetWorld()) && FParse::Param(FCommandLine::Get(),TEXT("PryorsBoxingNet")))
            UE_LOG(LogTemp,Display,TEXT("BOX_NET audio victim cue=%s"),*HurtCues[Last]->GetName());
        if (HurtCues[Last] && PryorsSfx::CanPlay(GetWorld()) && FParse::Param(FCommandLine::Get(),TEXT("PryorsWeaponStrikeNet")))
            UE_LOG(LogTemp,Display,TEXT("STRIKE_NET audio victim cue=%s"),*HurtCues[Last]->GetName());
#endif
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsDamageNet")))
            UE_LOG(LogTemp,Display,TEXT("PRYORS_HURT take=%d loaded=%d"),Last,int32(HurtCues[Last]!=nullptr));
    }
}
void APryorsCharacter::RecordKnock(const FPryorsKillCredit& Credit)
{
    DownCredit=Credit;
    PublishCombatEvent(*this,Credit,true);
    auto* Knocker=Credit.Killer.Get();
    if (Knocker && Knocker!=this && !Knocker->IsBot()) Knocker->ConfirmKnock();
}
void APryorsCharacter::ConfirmKnock_Implementation()
{
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsKillNet")))
        UE_LOG(LogTemp,Display,TEXT("PRYORS_KNOCK_CUE local=%d"),int32(IsLocallyControlled()));
    if (!IsLocallyControlled()) return;
    Feedback.Prepare();
    Feedback.KnockAt=Clock();
    if (bConfirmSound) Feedback.Announce(this,true);
}
void APryorsCharacter::ConfirmOpponent_Implementation(bool bDown,bool bHead,int32 Damage,int32 ArmorDamage,bool bArmorBreak,bool bRaven)
{
    // Positive damage drives the marker and hit sound only. RecordKill owns the reward.
    if (bDown && Damage==0)
    {
        Feedback.Show(Clock(),0,bHead,true);
        bLastCleared=true;
        MarkerSeconds=.25f;
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsKillNet")))
            UE_LOG(LogTemp,Display,TEXT("PRYORS_KILL_CUE count=%d atlas=%d raven=%d"),Feedback.Count,int32(Feedback.Sheet()!=nullptr),int32(bRaven));
        if (bConfirmSound && IsLocallyControlled()) Feedback.Announce(this);
        return;
    }
    if (Damage<=0) return;
    Feedback.Show(Clock(),Damage,bHead,false);
    Feedback.ArmorRemaining=ArmorDamage>0 && !bArmorBreak;
    Feedback.ArmorDamage=ArmorDamage;
    if (bArmorBreak) Feedback.ArmorBreakAt=Feedback.HitAt;
    bLastCleared=bDown;
    bHeadMarker=bHead;
    MarkerSeconds=bDown ? .25f : .14f;
    if (bConfirmSound && IsLocallyControlled() && PryorsSfx::CanPlay(GetWorld()))
        PryorsSfx::PlayHitConfirmation(this,bHead,ArmorDamage>0,bArmorBreak);
}
void APryorsGameMode::Eliminate(APryorsCharacter* Victim,bool bArrest)
{
    if (!Victim || Victim->Out()) return;
    if (PryorsArena::Active(GetWorld()))
    {
        auto* OwnerPC=Cast<APryorsPlayerController>(Victim->GetController());
        if (!OwnerPC || !OwnerPC->ArenaLife.Died(Victim->Clock())) return;
        ++Victim->ArenaDeaths;
    }
    // StandUp settles successful revivals separately.
    Victim->ClearSurrender();
    Victim->ClearCustody();
    if (!bArrest && Victim->bKnocked) APryorsCharacter::RecordKill(*Victim,Victim->DownCredit);
    if (auto* State=Victim->GetPlayerState<APryorsPlayerState>()) State->ClearWanted();
    Victim->DownCredit={};
    if (Victim->Ride) Victim->Dismount(true);
    if (auto* PC=Cast<APryorsPlayerController>(Victim->GetController()); PC && !bArrest)
    {
        const auto* Identity=Victim->GetPlayerState<APryorsPlayerState>();
        PC->ExpireAdminWeapons(*Victim);
        const bool bPractice=PryorsAlpha::Equips(GetWorld());
        const bool bCivilian=!bPractice && GetGameState<APryorsGameState>()->bCity &&
            Identity && Identity->Profile==PryorsCity::Civil;
        // Hardcore settles the loss and saves its private profile after this call.
        if (!IsA<APryorsHardcoreMode>() && !bCivilian && (PC->bHasBase || bPractice || PryorsArena::Active(GetWorld())))
            PC->LoseGoods(Victim,true,true);
    }
    if (Holder.Get()==Victim) DropCase(false);
    Victim->ReloadUntil=Victim->EquipUntil=Victim->UseStart=0;
    const auto& Block=GetGameState<APryorsGameState>()->Block;
    if (Block) ++Block->Falls;
    Victim->StopRescue(false);
    Victim->ReturnAt=Victim->Clock()+(PryorsArena::Active(GetWorld()) ? 3.0 : Block ? 3.5 : PryorsRules::Respawn*.001);
    Victim->ForceNetUpdate();
}
void APryorsCharacter::ResetView_Implementation(FVector Place)
{
    for (auto& Bloom : WeaponBloom) Bloom={};
    Feedback.Reset();
    NextAttempt=BoltAttempt=0;
    NextAutoReload=0;
    WeaponStrikeVisualStart=-10.;
    WeaponStrikeVisualToken=0.;
    LocalWeaponStrikeReady=0.;
    WeaponStrikeWeapon=INDEX_NONE;
    bWeaponStrikePredicted=bWeaponStrikeConfirmed=bAimButtonHeld=false;
    StopFire();
    EndAim();
    UnCrouch();
    SetActorLocation(Place,false,nullptr,ETeleportType::TeleportPhysics);
}
void APryorsCharacter::StartLife(FVector Where,FRotator Facing)
{
    for (auto& Bloom : WeaponBloom) Bloom={};
    ResetUtilities();
    GetCharacterMovement()->StopMovementImmediately();
    UseStart=ReturnAt=0;
    WeaponStrikeStamp=WeaponStrikeReady=LocalWeaponStrikeReady=WeaponStrikeVisualToken=0.;
    WeaponStrikeVisualStart=-10.;
    WeaponStrikeWeapon=INDEX_NONE;
    bWeaponStrikePending=bWeaponStrikePredicted=bWeaponStrikeConfirmed=bAimButtonHeld=false;
    ClearSurrender();
    ClearCustody();
    bKnocked=false;
    DownCredit={};
    DownHP=0;
    BleedCarry=0;
    Rescuer=Patient=nullptr;
    RescueStart=RescueEnd=0;
    TemporaryHP=0;
    TemporaryUntil=AdrenalineReady=0.;
    HP=100;
    PainkillerRecoveryStart=RegeneratorStart=-1.;
    Armor=0;
    // Every target in TestZone returns with a full vest.
    if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>(); IsBot() && GS && GS->Block && GS->Block->Shop.bLab && !GS->Block->bHome)
    {
        SetPlateVest(PryorsTrade::Harbor,true);
        Armor=PryorsRules::PlateCapacity(PlateVest);
    }
#if !UE_BUILD_SHIPPING
    if (IsBot() && GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("PryorsPlateTest")))
    {
        SetPlateVest(PryorsTrade::Harbor,true);
        Armor=PryorsRules::PlateCapacity(PlateVest);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_PLATE_TEST bot armor=%d"),Armor);
    }
#endif
    ShieldUntil=IsBot() ? 0.0 : Clock()+2.5;
    // Every life starts on slot 1, the rifle. Slot 2 is the pistol.
    bCompact=false;
    RefreshPractice();
    UnCrouch();
    SetActorLocationAndRotation(Where,Facing,false,nullptr,ETeleportType::TeleportPhysics);
    if (!IsBot()) ResetView(Where);
    ThinkAt=0;
    BotFireAt=Clock()+1.1;
    Rival.Reset();
    ForceNetUpdate();
}
void APryorsCharacter::PostNetReceiveLocationAndRotation()
{
    // Ride can replicate before attachment, or clear before the dismount tick.
    // Apply the capsule update without ACharacter's mesh correction in either gap.
    if (GetLocalRole()==ROLE_SimulatedProxy && (Ride || (GetMesh() && GetMesh()->GetAttachParent()!=GetCapsuleComponent())))
    {
        AActor::PostNetReceiveLocationAndRotation();
        return;
    }
    Super::PostNetReceiveLocationAndRotation();
}

void APryorsCharacter::UpdateState(float Dt)
{
    const double Now=Clock();
    auto* Move=GetCharacterMovement();
    auto* BodyMesh=GetMesh();
    auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    if (!GS) return;
    if (HasAuthority() && Out() && ReturnAt<=Now && !PryorsArena::Active(GetWorld()))
        if (auto* Mode=GetWorld()->GetAuthGameMode<APryorsGameMode>(); Mode && !Mode->Patrol.IsOfficer(*this))
            Mode->ResetRunner(this);
    if (Out()!=bRagdoll || bSeated!=(Ride!=nullptr))
    {
        if (bSeated && !Ride && !Out() && IsLocallyControlled() && !HasAuthority() && Controller && CarLook.bInitialized)
        {
            Controller->SetControlRotation(CarLook.Rotation());
            SetActorRotation(FRotator(0.,CarLook.Yaw,0.),ETeleportType::TeleportPhysics);
        }
        CarLook={};
        if (bSeated && !Ride && Motions.IsValidIndex(8) && Motions[8]) BodyMesh->SetPlayRate(1.f);
        bSeated=Ride!=nullptr;
        bRagdoll=Out();
        bFiring=bAiming=bAimButtonHeld=false;
        bWeaponStrikePredicted=bWeaponStrikeConfirmed=false;
        WeaponStrikeVisualStart=-10.;
        WeaponStrikeVisualToken=0.;
        if (HasAuthority()) { WeaponStrikeStamp=0.; bWeaponStrikePending=false; }
        Flash->SetIntensity(0);
        OuterProp->SetVisibility(false,true);
        LastPose=-1;
        if (!StandingOnFoot())
        {
            StopReloadAudio();
            const FVector Velocity=GetVelocity();
            Move->DisableMovement();
            GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            BodyMesh->SetVisibility(true,true);
            if (bSeated)
            {
                Move->NetworkSmoothingMode=ENetworkSmoothingMode::Disabled;
                Move->bNetworkSmoothingComplete=true;
                if (Move->HasPredictionData_Client())
                {
                    auto* Prediction=Move->GetPredictionData_Client_Character();
                    Prediction->OriginalMeshTranslationOffset=Prediction->MeshTranslationOffset=FVector::ZeroVector;
                    Prediction->OriginalMeshRotationOffset=Prediction->MeshRotationOffset=FQuat::Identity;
                    Prediction->MeshRotationTarget=FQuat::Identity;
                }
                SetOwnBodyHidden(false);
                if (Motions.IsValidIndex(8) && Motions[8])
                {
                    // Keep the idle reference still. Wheel and seat IK still evaluate every frame.
                    BodyMesh->PlayAnimation(Motions[8],true);
                    BodyMesh->SetPlayRate(0.f);
                }
            }
            OuterProp->SetVisibility(false,true);
            if (Out())
            {
                if (BodyMesh->GetAttachParent()!=GetCapsuleComponent())
                {
                    BodyMesh->AttachToComponent(GetCapsuleComponent(),FAttachmentTransformRules::KeepRelativeTransform);
                    BodyMesh->SetRelativeLocationAndRotation(FVector(0,0,-92),FRotator(0,-90,0));
                }
                CastChecked<UPryorsBodyMesh>(BodyMesh)->ForgetDown();
                BodyMesh->SetOwnerNoSee(false);
                PryorsRunnerAppearance::UpdateOwnerVisibility(*BodyMesh);
                BodyMesh->SetCollisionProfileName(TEXT("Ragdoll"));
                BodyMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
                BodyMesh->SetCollisionResponseToChannel(ECC_WorldStatic,ECR_Block);
                BodyMesh->SetCollisionResponseToChannel(ECC_WorldDynamic,ECR_Block);
                BodyMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
                BodyMesh->SetSimulatePhysics(true);
                BodyMesh->SetAllPhysicsLinearVelocity(Velocity+Reaction*115+FVector(0,0,32));
                BodyMesh->AddImpulse(Reaction*75-GetActorRightVector()*105,TEXT("spine_03"),true);
                BodyMesh->WakeAllRigidBodies();
                UE_LOG(LogTemp,Display,TEXT("PRYORS_FALL simulated=%d bot=%d"),int32(BodyMesh->IsSimulatingPhysics(TEXT("pelvis"))),BotNumber);
            }
        }
        else
        {
            BodyMesh->SetSimulatePhysics(false);
            BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            BodyMesh->AttachToComponent(GetCapsuleComponent(),FAttachmentTransformRules::KeepRelativeTransform);
            BodyMesh->SetRelativeLocationAndRotation(FVector(0,0,-92),FRotator(0,-90,0));
            BodyMesh->SetOwnerNoSee(false);
            PryorsRunnerAppearance::UpdateOwnerVisibility(*BodyMesh);
            BodyMesh->SetVisibility(true,true);
            GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
            Move->NetworkSmoothingMode=ENetworkSmoothingMode::Exponential;
            Move->SetMovementMode(MOVE_Walking);
            Move->MaxWalkSpeedCrouched=PryorsLocomotion::CrouchSpeed;
        }
    }
    if (Ride)
    {
        SetActorLocation(Ride->GetActorLocation()+FVector(0,0,28),false,nullptr,ETeleportType::TeleportPhysics);
        // Follow the rendered seat, including suspension, drift lean and
        // network smoothing. Keep server damage anchors in chassis space.
        const bool bCabinPose=(RideSeat==0 && PryorsDrivingPose::HasProfile(Ride->FleetIndex())) ||
            PryorsPassengerPose::HasSeat(Ride->FleetIndex(),RideSeat);
        auto* Frame=bCabinPose ? Ride->CabinFrame() : Ride->GetRootComponent();
        if (BodyMesh->GetAttachParent()!=Frame)
            BodyMesh->AttachToComponent(Frame,FAttachmentTransformRules::KeepWorldTransform);
        // A rider already inherits the entire bank through CabinFrame.
        const FVector Seat=Ride->IsMotorcycle() && bCabinPose
            ? Frame->GetComponentTransform().InverseTransformPosition(SeatedHead())-FVector(0,0,59.)
            : Ride->GetActorTransform().InverseTransformPosition(SeatedHead());
        BodyMesh->SetRelativeLocationAndRotation(Seat+FVector(0,0,(bCabinPose ? 59. : 0.)-SeatMeshHeight),
            FRotator(0,-90,0),false,nullptr,ETeleportType::TeleportPhysics);
        if (auto* LocalPC=Cast<APryorsPlayerController>(Controller); LocalPC && IsLocallyControlled() &&
            !LocalPC->SettingsOpen() && !LocalPC->MapOpen() && !LocalPC->FieldOpen() && !LocalPC->Trading())
        {
            float DX=0,DY=0;
            LocalPC->GetInputMouseDelta(DX,DY);
            const float Pointer=PryorsSeats::PointerScale(Sensitivity);
            if (!MoveSeatPointer(DX*Pointer,DY*Pointer) && !PryorsKeys::Down(LocalPC,EPryorsAction::LookBack))
                CarLook.Update(DX,DY,Sensitivity);
        }
        if (IsLocallyControlled() && Ride->Driver==this && Now>=SendAt)
        {
            SendAt=Now+.03;
            if (auto* PC=Cast<APryorsPlayerController>(Controller); PC && !PC->SettingsOpen())
            {
                const auto Down=[PC](EPryorsAction Action){ return PryorsKeys::Down(PC,Action); };
                // Overlapping pedals brake to rest, without requesting a rear lock or reversing.
                const bool bAccelerate=Down(EPryorsAction::Forward);
                const bool bReverse=Down(EPryorsAction::Backward);
                const int8 PitchInput=Ride->IsMotorcycle() ? int(Down(EPryorsAction::Run))-int(Down(EPryorsAction::Crouch)) : 0;
                const int8 Pedal=bReverse ? -1 : int(bAccelerate);
                const int8 Steering=int(Down(EPryorsAction::Right))-int(Down(EPryorsAction::Left));
                const bool Hand=Down(EPryorsAction::Jump) || (bAccelerate && bReverse);
                if (!Ride->HasAuthority())
                {
                    const uint32 Command=Ride->QueueRoadInput(Pedal,Steering,Hand,PitchInput);
                    ServerRoadInput(Ride,Command,Pedal,Steering,Hand,PitchInput);
                }
                else ServerDrive(Pedal,Steering,Hand,PitchInput);
            }
        }
    }
    if (!StandingOnFoot()) return;
    if (IsBot() || !IsLocallyControlled())
    {
        const bool bLit=Now-RemoteAt<.07;
        if (bLit && !Utility) Flash->SetWorldLocation(MuzzlePoint());
        Flash->SetIntensity(bLit && !Utility ? 11.f*PryorsMuzzle::LightScale(DesignIndex(),ActiveKit(),OuterProp->GetStaticMesh()) : 0.f);
    }
    BodyMesh->SetRelativeRotation(FRotator(0,-90,0));
    if (IsBot() && HasAuthority() && GS->Elapsed()>=0) Think(Dt);
}
FRotator APryorsCharacter::GetBaseAimRotation() const
{
    // Aim follows the controlled eye ray. The shoulder camera rotates back
    // towards that ray and must never feed its own angle into gameplay.
    return Controller && !InFreeCam() ? Controller->GetControlRotation() : Super::GetBaseAimRotation();
}

FVector APryorsCharacter::ShoulderCamera(const FVector& Eye,const FRotator& Look,float ShoulderAim,float Side) const
{
    const auto* Body=CastChecked<UPryorsBodyMesh>(GetMesh());
    const float EyeAboveFeet=GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+Eyes->GetRelativeLocation().Z;
    FRotator Unused;
    return PryorsPerspective::Place(*GetWorld(),this,Eye,Look,ShoulderAim,Unused,
        Body->ShoulderHeight()-EyeAboveFeet,Side,PryorsPerspective::Scoped(DesignIndex(),ShoulderAim));
}

bool APryorsCharacter::ScopeView() const
{
    return OnFootNow() && !Swimming() && !Utility && PryorsPerspective::Scoped(DesignIndex(),Aim);
}

float APryorsCharacter::LookScale() const
{
    // Through the glass, the same hand movement crosses the same share of the screen, times the player's own scope sensitivity.
    if (!ScopeView())
    {
        const bool bAds=bAiming && OnFootNow() && !Utility && !bHolstered && !HasCase() &&
            !PryorsPerspective::IsSniper(DesignIndex());
        return bAds ? PryorsSettings::AdsSensitivity() : 1.f;
    }
    return PryorsSettings::ScopeSensitivity()*FMath::Tan(FMath::DegreesToRadians(ScopeCurrentFov*.5f))/FMath::Tan(FMath::DegreesToRadians(BaseFov*.5f));
}

void APryorsCharacter::StepScopeZoom(int32 Direction)
{
    ScopeZoomLevel=FMath::Clamp(ScopeZoomLevel+Direction,0,PryorsPerspective::ScopeZoomLevels-1);
}

void APryorsCharacter::UpdateScopeZoom(float Dt)
{
    if (ScopeView())
    {
        ScopeCurrentFov=FMath::FInterpTo(ScopeCurrentFov,PryorsPerspective::ScopeZoomFov(ScopeZoomLevel),Dt,16.f);
    }
    else
    {
        ScopeZoomLevel=0;
        ScopeCurrentFov=PryorsPerspective::ScopeFov;
    }
}

void APryorsCharacter::UpdateShoulder(float DeltaSeconds)
{
    Shoulder.Update(DeltaSeconds,PerspectiveOptions.PreferredSide());
    if (!IsLocallyControlled() || !OnFootNow() || Swimming() || !SupportsIronSight() || Utility || bHolstered ||
        HasCase() || Clock()<ReloadUntil || Clock()<EquipUntil)
    {
        IronAlpha=0.f;
        if (!IsLocallyControlled() || !OnFootNow()) ResetIronView();
        return;
    }
    const bool bEnter=IsIronAiming() && Aim>=.7f;
    IronAlpha=FMath::FInterpConstantTo(IronAlpha,bEnter ? 1.f : 0.f,DeltaSeconds,5.f);
}

void APryorsCharacter::KeepAimPoint()
{
    // Same rotation from a moved lens is a parallel ray: it would hit another point.
    // When only the rig moves (shoulder zoom or side), turn the view onto the point the reticle held.
    auto* PC=Cast<APlayerController>(Controller);
    const float Side=Shoulder.Side();
    const float PrevAim=KeptAim,PrevSide=KeptSide,PrevIron=KeptIron;
    KeptIron=IronAlpha;
    KeptAim=Aim;
    KeptSide=Side;
    if (!PC || PrevAim<0 || (PrevAim==Aim && PrevSide==Side && PrevIron==IronAlpha)) return;
    const FVector Eye=Eyes->GetComponentLocation();
    const FRotator Look=PC->GetControlRotation();
    auto CameraAt=[&](const FRotator& Direction,float Zoom,float ShoulderSide,float Iron)
    {
        const FVector Arm=ShoulderCamera(Eye,Direction,Zoom,ShoulderSide);
        if (Iron<=0.f) return Arm;
        const float Offset=CastChecked<UPryorsBodyMesh>(GetMesh())->ShoulderHeight()-
            GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-LowEyeHeight();
        return PryorsIron::Lens(*GetWorld(),this,ShotOrigin(),Direction,Arm,Offset,ShoulderSide,Iron);
    };
    const FVector Lens=CameraAt(Look,PrevAim,PrevSide,PrevIron);
    // Keeping a point a step away from the lens means swinging the view onto the nearest wall or corner,
    // which reads as aim assist.
    // Closer hits are replaced by a far point on the same ray, so the view barely turns.
    // A shoulder swap moves the lens furthest sideways, so it only keeps distant points.
    const bool bOnlySide=PrevAim==Aim && PrevIron==IronAlpha;
    const double NearestHeld=bOnlySide ? 2500. : 800.;
    const FVector Hit=PryorsPerspective::Focus(*GetWorld(),this,Lens,Look);
    const double Reach=FVector::Dist(Lens,Hit);
    const FVector Held=Lens+Look.Vector()*(Reach>=NearestHeld ? Reach : 2500.);
    FRotator Solved=Look;
    for (int32 I=0;I<8;++I)
    {
        const FVector Toward=Held-CameraAt(Solved,Aim,Side,IronAlpha);
        // A point on top of the lens has no stable direction; leave the view as it is.
        if (Toward.SizeSquared()<FMath::Square(40.)) return;
        Solved=Toward.Rotation();
    }
    PC->SetControlRotation(FRotator(FMath::ClampAngle(Solved.Pitch,-84.f,84.f),Solved.Yaw,0));
}

void APryorsCharacter::CalcCamera(float Dt,FMinimalViewInfo& View)
{
    Super::CalcCamera(Dt,View);
    if (!IsLocallyControlled() || LockerMoving() || bInLocker || Ride || Out()) ResetIronView();
    if (LockerMoving())
    {
        if (Dumpster)
        {
            const FTransform Frame=Dumpster->GetActorTransform();
            const FVector Focus=Frame.TransformPosition(FVector(49,0,143));
            const FVector Wanted=Frame.TransformPosition(FVector(296,-230,221));
            FCollisionQueryParams Query(SCENE_QUERY_STAT(DumpsterCamera),false,this);
            Query.AddIgnoredActor(Dumpster);
            FHitResult Hit;
            View.Location=GetWorld()->SweepSingleByChannel(Hit,Focus,Wanted,FQuat::Identity,ECC_Camera,
                FCollisionShape::MakeSphere(12.f),Query) ? Hit.Location : Wanted;
            View.Rotation=(Focus-View.Location).Rotation();
            View.FOV=94;
            return;
        }
        // Keep the entire doorway framed during both passes.
        const FVector Centre=FPryorsBlock::Origin+FVector(2270,1120,105);
        View.Location=Centre+FVector(-240,-78,58);
        View.Rotation=(Centre-View.Location).Rotation();
        View.FOV=94;
        return;
    }
    if (bInLocker)
    {
        // Orbit an exterior focus, never the cavity. Sweep the entire camera arm against the room.
        const FVector Focus=LockerFocus();
        View.Rotation=LockerView;
        const FVector Desired=Focus-LockerView.Vector()*165.;
        FHitResult Hit;
        FCollisionQueryParams Params(SCENE_QUERY_STAT(LockerCamera),false,this);
        View.Location=GetWorld()->SweepSingleByChannel(Hit,Focus,Desired,FQuat::Identity,ECC_Camera,
            FCollisionShape::MakeSphere(13.f),Params) ? Hit.Location : Desired;
        View.FOV=94;
        return;
    }
    const bool bScoped=ScopeView();
    if (Ride)
    {
        const auto* PC=Cast<APryorsPlayerController>(Controller);
        if (PC && IsLocallyControlled() && !PC->SettingsOpen() && !PC->MapOpen() &&
            !PC->FieldOpen() && !PC->Trading() && PryorsKeys::Down(PC,EPryorsAction::LookBack))
        {
            // BeginView adds the vehicle heading. Keep the normal orbit intact for release and exit.
            FPryorsCarLook Rear;
            Rear.Yaw=180.f;
            Rear.BeginView(Ride->CameraHeading());
            Ride->PlaceCamera(Rear,View);
        }
        else
        {
            if (!CarLook.bInitialized) CarLook.BeginView(Ride->CameraHeading());
            Ride->PlaceCamera(CarLook,View);
        }
        return;
    }
    if (!Out())
    {
        if (!IsLocallyControlled()) return;
        const FVector Eye=View.Location;
        const FRotator Look=GetBaseAimRotation();
        View.Rotation=Look;
        View.Location=ShoulderCamera(Eye,Look,Aim,Shoulder.Side());
        if (GetCharacterMovement()->IsFlying())
            FlightArm=FMath::Min(FlightArm,1.f-FMath::Clamp(float(FVector::Dist(FlightFrom,GetActorLocation())/300.),0.f,1.f));
        else FlightArm=FMath::Min(1.f,FlightArm+Dt/.35f);
        if (FlightArm<1.f) View.Location=FMath::Lerp(Eye,View.Location,double(FMath::SmoothStep(0.f,1.f,FlightArm)));
        SetOwnBodyHidden(bScoped);
        View.FOV=bScoped ? FMath::Lerp(45.f,ScopeCurrentFov,PryorsPerspective::ScopeBlend(Aim)) : BaseFov-9.f*Aim;
        UpdateIronView(Dt,View);
        if (Swimming())
        {
            // Looking up must not orbit the lens below the surface. Recheck the raised arm against cover.
            const double Minimum=CastChecked<UPryorsSwimMovement>(GetCharacterMovement())->Surface()+12.;
            if (View.Location.Z<Minimum)
            {
                View.Location.Z=Minimum;
                FHitResult Hit;
                if (GetWorld()->SweepSingleByChannel(Hit,Eye,View.Location,FQuat::Identity,ECC_Camera,
                    FCollisionShape::MakeSphere(10.f),FCollisionQueryParams(SCENE_QUERY_STAT(SwimLens),false,this)))
                    View.Location=Hit.Location;
            }
        }
        return;
    }
    const FVector Anchor=GetActorLocation();
    const FVector Wanted=Anchor-GetActorForwardVector()*300+FVector(0,0,180);
    FHitResult Hit;
    View.Location=GetWorld()->LineTraceSingleByChannel(Hit,Anchor,Wanted,ECC_Camera,
        FCollisionQueryParams(SCENE_QUERY_STAT(DownView),false,this)) ? Hit.Location+Hit.Normal*12 : Wanted;
    View.Rotation=(Anchor-View.Location-FVector(0,0,39)).Rotation();
    View.FOV=90;
}

namespace
{
    void SetOwnerHidden(USceneComponent& Root,bool bHidden)
    {
        if (auto* Part=Cast<UPrimitiveComponent>(&Root); Part && Part->bOwnerNoSee!=bHidden)
            Part->SetOwnerNoSee(bHidden);
        for (USceneComponent* Child : Root.GetAttachChildren())
            if (Child) SetOwnerHidden(*Child,bHidden);
    }
}

void APryorsCharacter::SetOwnBodyHidden(bool bHide)
{
    SetOwnerHidden(*GetMesh(),bHide);
}
