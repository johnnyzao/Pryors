#if !UE_BUILD_SHIPPING
#include "PryorsCharacter.h"
#include "PryorsWeaponStrike.h"
#include "PryorsBlock.h"
#include "PryorsBlockShop.h"
#include "PryorsBodyMesh.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsKeys.h"
#include "PryorsPlayerState.h"
#include "PryorsSettingsPanel.h"
#include "PryorsShot.h"
#include "PryorsSmash.h"
#include "PryorsStreet.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "InputKeyEventArgs.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
    FVector StrikeZone(const APryorsCharacter& Target,bool bHead)
    {
        const auto Body=PryorsShot::SightPoints(Target);
        return bHead ? Body.Points[0] : FMath::Lerp(Body.Points[2],Body.Points[1],.6);
    }

    template<class Camera>
    FRotator StrikeAim(const APryorsCharacter& Shooter,const FVector& Point,Camera LensAt)
    {
        const FVector Eye=Shooter.ShotOrigin();
        FRotator Aim=(Point-Eye).Rotation();
        // Solve lateral and vertical parallax against the actual shoulder boom, including retraction.
        for (int32 Pass=0;Pass<16;++Pass)
        {
            const FVector Lens=LensAt(Aim);
            const FVector Offset=Lens-Eye;
            const FVector Side=Offset-Aim.Vector()*FVector::DotProduct(Offset,Aim.Vector());
            Aim=(Point-Eye-Side).Rotation();
        }
        return Aim;
    }
}

// One dedicated TestZone server, two rendered clients. Only readiness uses files.
// Exercises armed weapon strike over the network: owner prediction, server authority,
// body (25) and head (35) damage, out-of-reach miss, zero ammo change, observer motion and Knock_Damage audio.
void TickWeaponStrikeNet(APryorsCharacter& Runner)
{
    static bool Done=false;
    if (Done || Runner.IsBot() || !Runner.GetController()) return;
    auto* World=Runner.GetWorld();
    const bool Server=World->GetNetMode()==NM_DedicatedServer;
    if (!Server && (World->GetNetMode()!=NM_Client || !Runner.IsLocallyControlled())) return;
    const auto* State=World->GetGameState<APryorsGameState>();
    if (!State || State->Elapsed()<0 || !Runner.GetPlayerState() ||
        (Server && State->Block && !State->Block->bReady)) return;
    const bool Observer=Runner.East();
    if (Server && Observer) return;
    static const FString Dir=[]()
    {
        FString Log;
        FParse::Value(FCommandLine::Get(),TEXT("abslog="),Log);
        FPaths::NormalizeFilename(Log);
        return FPaths::GetPath(Log);
    }();
    if (!FPaths::GetCleanFilename(Dir).StartsWith(TEXT("weapon-strike-net-"))) return;

    const FVector Origin(-12000,-11500,5000);
    static TWeakObjectPtr<UBoxComponent> Floor;
    if (!Floor.IsValid())
    {
        auto* Box=NewObject<UBoxComponent>(World->GetWorldSettings(),TEXT("WeaponStrikeNetFloor"));
        Box->SetNetAddressable();
        Box->SetMobility(EComponentMobility::Static);
        Box->InitBoxExtent(FVector(1000,600,20));
        Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Box->SetCollisionResponseToAllChannels(ECR_Block);
        Box->SetWorldLocation(Origin-FVector(0,0,118));
        Box->RegisterComponent();
        Floor=Box;
    }

    APryorsCharacter* Other=nullptr;
    for (TActorIterator<APryorsCharacter> It(World);It;++It)
        if (!It->IsBot() && It->GetPlayerState() && It->East()!=Observer)
        {
            Other=*It;
            break;
        }
    if (!Other || (Server && !Other->GetController())) return;
    auto* Striker=Observer ? Other : &Runner;
    auto* Target=Observer ? &Runner : Other;
    const double Now=World->GetTimeSeconds();
    static const double Joined=Now;
    static bool Placed=false;
    if (Server && !Placed)
    {
        if (Now-Joined<3.) return;
        for (auto* Player : {Striker,Target})
        {
            Player->GetCharacterMovement()->StopMovementImmediately();
            Player->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
            Player->SetActorLocationAndRotation(Origin+FVector(Player==Striker ? 0. : 110.,0,0),
                FRotator(0,Player==Striker ? 0. : 180.,0),false,nullptr,ETeleportType::TeleportPhysics);
            if (Player==Striker)
            {
                if (auto* StrikerPC=Cast<APryorsPlayerController>(Player->GetController()))
                    StrikerPC->EquipTestZoneItem(*Player,0);
            }
            Player->bHolstered=false;
            Player->bCompact=false;
            Player->PrimaryDesign=0; // MK4-A
            Player->Charge=24;
            Player->ShieldUntil=Player==Striker ? Now+20. : 0.;
            Player->EquipUntil=Player->ReloadUntil=0.;
            Player->DrawClock={};
            Player->DrawClock.Tick(0,0.);
            Player->HP=100;
            Player->Armor=Player->TemporaryHP=Player->PlateVest=0;
            Player->ForceNetUpdate();
        }
        Placed=true;
        UE_LOG(LogTemp,Display,TEXT("STRIKE_NET placed"));
        return;
    }

    const TCHAR* Role=Server ? TEXT("server") : Observer ? TEXT("observer") : TEXT("owner");
    const FString Ready=Dir/TEXT("observer-ready");
    static double Start=-1.;
    static int32 Clicks=0,Strikes=0,Losses=0,LastHP=100;
    static double LastStamp=0.,LastPress=0.,MovedAt=-1.;
    static bool Release=false,Valid=true,PredictedOk=false;
    static int32 Samples[3]={};
    static double MinX[3]={1000.,1000.,1000.},MaxX[3]={-1000.,-1000.,-1000.};

    // Hold the dot on the intended zone until damage is replicated.
    if (!Server)
    {
        const FRotator Look=Observer ? FRotator(0.,180.,0.) :
            StrikeAim(*Striker,StrikeZone(*Target,Losses==1),[&](FRotator View)
            {
                return Striker->WeaponStrikeLens(View);
            });
        Runner.GetController()->SetControlRotation(Look);
    }
    if (Start<0.)
    {
        if (Striker->bHolstered || FPryorsBlockShop::EmptyHands(*Striker) || !Striker->OnFootNow() || !Target->OnFootNow() ||
            FVector::Dist2D(Striker->GetActorLocation(),Origin)>3. ||
            FVector::Dist2D(Target->GetActorLocation(),Origin+FVector(110,0,0))>3. ||
            !Runner.GetCharacterMovement()->IsMovingOnGround() || Target->HP!=100 || Target->Armor) return;
        if (Observer) FFileHelper::SaveStringToFile(TEXT("ready"),*Ready);
        if (!Server && !Observer && !FPaths::FileExists(Ready)) return;
        Start=Now;
        UE_LOG(LogTemp,Display,TEXT("STRIKE_NET ready role=%s"),Role);
    }

    static const int32 InitialAmmo=Striker->Ammo();
    Valid&=!Striker->bHolstered && !Target->Armor && (Observer || Striker->Ammo()==InitialAmmo);

    if (Striker->WeaponStrikeStamp>0. && Striker->WeaponStrikeStamp!=LastStamp)
    {
        LastStamp=Striker->WeaponStrikeStamp;
        ++Strikes;
        if (Server) Valid&=Striker->ShieldUntil==0.;
        Valid&=Strikes<=3;
        UE_LOG(LogTemp,Display,TEXT("STRIKE_NET strike role=%s n=%d estimated_age=%.3f played_age=%.3f"),
            Role,Strikes,Striker->Clock()-LastStamp,Striker->WeaponStrikeAge());
    }
    if (!Target->Downed() && Target->HP!=LastHP)
    {
        const int32 Damage=LastHP-Target->HP;
        ++Losses;
        Valid&=Losses<=2 && ((Losses==1 && Damage==PryorsWeaponStrike::BodyDamage) ||
            (Losses==2 && Damage==PryorsWeaponStrike::HeadDamage));
        LastHP=Target->HP;
        UE_LOG(LogTemp,Display,TEXT("STRIKE_NET damage role=%s n=%d loss=%d hp=%d"),Role,Losses,Damage,LastHP);
    }
    if (!Server && Strikes>=1 && Strikes<=3 && Striker->WeaponStrikeActive())
    {
        const int32 I=Strikes-1;
        const FVector Hand=Striker->GetMesh()->GetSocketLocation(TEXT("hand_r"));
        const double Forward=(Hand-Striker->GetActorLocation())|Striker->GetActorForwardVector();
        MinX[I]=FMath::Min(MinX[I],Forward);
        MaxX[I]=FMath::Max(MaxX[I],Forward);
        ++Samples[I];
    }
    // After the two landed strikes finish, move target beyond reach (300 cm) for a silent miss.
    if (Server && Strikes==2 && Striker->WeaponStrikeStamp==0. && MovedAt<0.)
    {
        Target->SetActorLocation(Origin+FVector(300,0,0),false,nullptr,ETeleportType::TeleportPhysics);
        Target->ForceNetUpdate();
        MovedAt=Now;
    }
    if (!Server && !Observer)
    {
        auto* PC=CastChecked<APlayerController>(Runner.GetController());
        const bool FirstReady=!Clicks && Now-Start>=1.2 && Striker->CanWeaponStrike();
        const bool SecondReady=Clicks==1 && Strikes>=1 && !Striker->WeaponStrikeActive() && Now-LastPress>=PryorsWeaponStrike::CooldownSeconds+.18;
        const bool ThirdReady=Clicks==2 && Strikes>=2 && !Striker->WeaponStrikeActive() &&
            Now-LastPress>=PryorsWeaponStrike::CooldownSeconds+.18 && FVector::Dist2D(Target->GetActorLocation(),Origin)>250.;
        if (Release || FirstReady || SecondReady || ThirdReady)
        {
            PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                PryorsKeys::Get(EPryorsAction::Strike),Release ? IE_Released : IE_Pressed,Release ? 0.f : 1.f,false,FPlatformTime::Cycles64()));
            if (!Release)
            {
                ++Clicks;
                LastPress=Now;
            }
            Release=!Release;
        }
        if (Clicks>=1 && Striker->bWeaponStrikePredicted) PredictedOk=true;
    }
    if (Strikes>=3 && Striker->WeaponStrikeStamp==0. && !Striker->WeaponStrikeActive() && !Release)
    {
        Valid&=Strikes==3 && Losses==2 && LastHP==100-PryorsWeaponStrike::BodyDamage-PryorsWeaponStrike::HeadDamage &&
            (Server || Observer || (Clicks==3 && PredictedOk));
        if (!Server)
            for (int32 I=0;I<3;++I) Valid&=Samples[I]>=3 && MaxX[I]-MinX[I]>4.;
        Done=true;
        UE_LOG(LogTemp,Display,TEXT("STRIKE_NET %s role=%s hp=%d hits=%d strikes=%d predicted=%d frames=%d/%d/%d hand_cm=%.1f/%.1f/%.1f"),
            Valid ? TEXT("PASS") : TEXT("FAIL"),Role,LastHP,Losses,Strikes,int(PredictedOk),Samples[0],Samples[1],Samples[2],
            MaxX[0]-MinX[0],MaxX[1]-MinX[1],MaxX[2]-MinX[2]);
    }
    else if (Now-Start>30.)
    {
        Done=true;
        UE_LOG(LogTemp,Error,TEXT("STRIKE_NET FAIL timeout role=%s clicks=%d strikes=%d hp=%d can=%d"),
            Role,Clicks,Strikes,Target->HP,int(Striker->CanWeaponStrike()));
    }
}

// Standalone TestZone probe (-PryorsWeaponStrikeTest) verifying:
// 1. Key bindings: old profiles, Siren sharing, clash/swap, primary+secondary rebind, save/load, Settings ordering.
// 2. Server rules: reach, 45-deg angle, full head(35)/body(25) matrix at 60/90/130 cm standing & crouched,
//    wall blocking, cooldown, spawn protection, one target per strike, zero ammo change, trigger queued during strike,
//    aim cancel/restore, shell vs mag reload break, sprint exit without lunge, airborne refusal, empty-hands punch fallback.
// 3. Optional lit TestZone captures (-StrikeShots=<folder>) of before/after crouched and standing long-gun families (Raven & Hush).
void TickWeaponStrikeRules(APryorsCharacter& Runner)
{
    static bool Done=false;
    if (Done || Runner.IsBot() || !Runner.IsLocallyControlled() || !Runner.HasAuthority()) return;
    auto* World=Runner.GetWorld();
    const auto* State=World->GetGameState<APryorsGameState>();
    if (!State || State->Elapsed()<0 || !Runner.GetController() || !Runner.GetPlayerState()) return;
    if (State->Block && !State->Block->bReady) return;

    static int32 Stage=0;
    static double At=0.;
    static bool AllOk=true;
    static FString Failed;
    static TWeakObjectPtr<APryorsCharacter> DummyA,DummyB;
    static TWeakObjectPtr<UBoxComponent> Floor,Wall;
    static int32 SavedAmmo=0;
    static FVector StartPos=FVector::ZeroVector;
    static FString ShotDir;
    static FVector GroundSpot=FVector::ZeroVector;
    static TWeakObjectPtr<ACameraActor> Lens;

    static int32 MatrixIdx=0;
    static bool SavedFlip=false;
    static constexpr double Distances[]={60.,90.,130.};

    // Capture job table (crouch before/after + standing 5 families before/after + 30 fps frame sequences for video).
    struct FShotJob
    {
        int32 Body=0;      // 0=raven (Hero 1), 1=hush (Hero 0)
        int32 Design=0;
        const TCHAR* WeaponName=TEXT("");
        bool bCrouch=false;
        bool bBefore=false;
        int32 View=0;      // 0=side, 1=front34
        bool bVideo=false; // record 24 frames at 30 fps + save windup/contact/recovery stills
    };
    static TArray<FShotJob> Jobs;
    static int32 JobIdx=0,JobPhase=0,VideoFrame=0,LastShotBody=INDEX_NONE;

    auto Camera=[&](FRotator View)
    {
        return Runner.WeaponStrikeLens(View);
    };
    auto AimAt=[&](bool bHead=false)
    {
        const auto View=StrikeAim(Runner,StrikeZone(*DummyA,bHead),Camera);
        Runner.GetController()->SetControlRotation(View);
        return View;
    };

    auto Crosshair=[&](FRotator View)
    {
        const FVector Eye=Runner.ShotOrigin(),From=Camera(View);
        FHitResult Dot;
        uint8 Kind=0;
        uint64 Address=0;
        PryorsShot::Resolve(World,From,From+View.Vector()*1000.,FCollisionQueryParams(SCENE_QUERY_STAT(StrikeDot),false,&Runner),
            Dot,Kind,Address,0.,FMath::Max(0.,FVector::DotProduct(Eye-From,View.Vector())));
        return Dot;
    };
    auto Check=[](const TCHAR* Name,bool Cond,const FString& Info=FString())
    {
        if (Info.IsEmpty())
        {
            UE_LOG(LogTemp,Display,TEXT("STRIKE_RULE %s=%s"),Name,Cond ? TEXT("PASS") : TEXT("FAIL"));
        }
        else
        {
            UE_LOG(LogTemp,Display,TEXT("STRIKE_RULE %s=%s (%s)"),Name,Cond ? TEXT("PASS") : TEXT("FAIL"),*Info);
        }
        if (!Cond)
        {
            AllOk=false;
            if (!Failed.IsEmpty()) Failed+=TEXT(",");
            Failed+=Name;
        }
    };

    const double Now=World->GetTimeSeconds();
    const FVector Origin(-12000,-11500,5000);
    auto* PC=CastChecked<APlayerController>(Runner.GetController());

    if (Stage==0)
    {
        FParse::Value(FCommandLine::Get(),TEXT("StrikeShots="),ShotDir);
        GroundSpot=Runner.GetActorLocation();

        // --- 1. Keys tests ---
        using A=EPryorsAction;
        const int32 ReloadOrd=PryorsSettingsPanel::KeyOrder(A::Reload);
        const int32 StrikeOrd=PryorsSettingsPanel::KeyOrder(A::Strike);
        Check(TEXT("keys_settings_beside_reload"),StrikeOrd==ReloadOrd+1 &&
            PryorsSettingsPanel::KeyAction(ReloadOrd-2)==A::Fire &&
            PryorsSettingsPanel::KeyAction(ReloadOrd-1)==A::Aim &&
            PryorsSettingsPanel::KeyAction(StrikeOrd)==A::Strike);

        PryorsKeys::Reset();
        Check(TEXT("keys_default_share_siren"),PryorsKeys::Get(A::Strike)==EKeys::F && PryorsKeys::Get(A::Siren)==EKeys::F &&
            PryorsKeys::IsDefault());

        if (GConfig && !GGameUserSettingsIni.IsEmpty())
        {
            constexpr TCHAR Sec[]=TEXT("Pryors.Keys");
            GConfig->EmptySection(Sec,GGameUserSettingsIni);
            GConfig->SetInt(Sec,TEXT("Layout"),4,GGameUserSettingsIni);
            GConfig->SetString(Sec,TEXT("Reload"),TEXT("F"),GGameUserSettingsIni);
            PryorsKeys::Load();
            Check(TEXT("keys_old_profile_unbound"),PryorsKeys::Get(A::Reload)==EKeys::F &&
                !PryorsKeys::Get(A::Strike).IsValid() && !PryorsKeys::Get(A::Siren).IsValid());

            GConfig->EmptySection(Sec,GGameUserSettingsIni);
            GConfig->SetInt(Sec,TEXT("Layout"),4,GGameUserSettingsIni);
            GConfig->SetString(Sec,TEXT("FastMove"),TEXT("F"),GGameUserSettingsIni);
            PryorsKeys::Load();
            Check(TEXT("keys_old_fast_move"),PryorsKeys::Get(A::FastMove)==EKeys::F && !PryorsKeys::Get(A::Strike).IsValid());
            GConfig->EmptySection(Sec,GGameUserSettingsIni);
            GConfig->SetInt(Sec,TEXT("Layout"),4,GGameUserSettingsIni);
            GConfig->SetString(Sec,TEXT("Siren"),TEXT("F"),GGameUserSettingsIni);
            PryorsKeys::Load();
            Check(TEXT("keys_old_profile_siren_share"),PryorsKeys::Get(A::Siren)==EKeys::F && PryorsKeys::Get(A::Strike)==EKeys::F);
        }

        PryorsKeys::Reset();
        PryorsKeys::FEditor Ed;
        Ed.Row=int32(A::Reload); Ed.Begin(); Ed.Capture(EKeys::F);
        Check(TEXT("keys_both_conflicts"),Ed.bConfirm && Ed.Notice.Contains(PryorsKeys::Label(A::Strike)) &&
            Ed.Notice.Contains(PryorsKeys::Label(A::Siren)));
        Ed.Capture(EKeys::Escape);
        Ed.Row=int32(A::FastMove); Ed.Begin(); Ed.Capture(EKeys::F);
        Check(TEXT("keys_fast_move_conflict"),Ed.bConfirm && Ed.Notice.Contains(PryorsKeys::Label(A::Strike)));
        Ed.Capture(EKeys::Escape);
        Ed.Row=int32(A::Strike);
        Ed.bAlt=false;
        Ed.Begin();
        Ed.Capture(EKeys::R);
        const bool bAskedConfirm=Ed.bConfirm;
        Ed.Capture(EKeys::Enter);
        const bool bSwapped=PryorsKeys::Get(A::Strike)==EKeys::R && !PryorsKeys::Get(A::Reload).IsValid() &&
            PryorsKeys::Get(A::Siren)==EKeys::F;
        Ed.Begin(); Ed.Capture(EKeys::G);
        if (Ed.bConfirm) Ed.Capture(EKeys::Enter);
        Ed.bAlt=true; Ed.Begin(); Ed.Capture(EKeys::H);
        if (Ed.bConfirm) Ed.Capture(EKeys::Enter);
        PryorsKeys::Load();
        const bool bSavedLoaded=PryorsKeys::Get(A::Strike)==EKeys::G && PryorsKeys::Get(A::Strike,true)==EKeys::H;
        PryorsKeys::Reset();
        Ed.Row=int32(A::Strike); Ed.bAlt=false; Ed.Begin(); Ed.Capture(EKeys::J);
        if (Ed.bConfirm) Ed.Capture(EKeys::Enter);
        Ed.Begin(); Ed.Capture(EKeys::F);
        const bool bSharedNoClash=!Ed.bConfirm && PryorsKeys::Get(A::Strike)==EKeys::F && PryorsKeys::Get(A::Siren)==EKeys::F;
        Check(TEXT("keys_rebind_clash_save_load"),bAskedConfirm && bSwapped && bSavedLoaded && bSharedNoClash);
        PryorsKeys::Reset();

        // --- Setup isolated floor + two dummy runners with valid APryorsPlayerState for city/TestZone rules ---
        auto* Box=NewObject<UBoxComponent>(World->GetWorldSettings(),TEXT("StrikeRuleFloor"));
        Box->SetMobility(EComponentMobility::Static);
        Box->InitBoxExtent(FVector(1200,800,20));
        Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Box->SetCollisionResponseToAllChannels(ECR_Block);
        Box->SetWorldLocation(Origin-FVector(0,0,118));
        Box->RegisterComponent();
        Floor=Box;

        FActorSpawnParameters Spawn;
        Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto SpawnDummy=[&](int32 Num,const FVector& Pos) -> APryorsCharacter*
        {
            auto* D=World->SpawnActor<APryorsCharacter>(APryorsCharacter::StaticClass(),Pos,FRotator(0,180,0),Spawn);
            if (!D) return nullptr;
            if (auto* DPS=World->SpawnActor<APryorsPlayerState>())
            {
                DPS->Profile=PryorsCity::Thief;
                DPS->bEast=!Runner.East();
                DPS->SetIsABot(true);
                D->SetPlayerState(DPS);
            }
            D->BotNumber=Num;
            D->bBotEast=!Runner.East();
            D->BlindUntil=1e9; // keep stationary dummy out of TestZone lab roam
            D->HP=100;
            D->Armor=D->TemporaryHP=D->PlateVest=0;
            D->ShieldUntil=0.;
            D->ReturnAt=0.;
            D->bKnocked=false;
            // Let unpossessed targets crouch and settle on the floor. Keep movement capsules
            // from pushing close actors apart without changing the damage volumes.
            D->GetCharacterMovement()->bRunPhysicsWithNoController=true;
            D->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
            D->GetCharacterMovement()->MaxWalkSpeed=0.f;
            D->GetCharacterMovement()->MaxWalkSpeedCrouched=0.f;
            D->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
            return D;
        };
        DummyA=SpawnDummy(91,Origin+FVector(120,0,0));
        DummyB=SpawnDummy(92,Origin+FVector(125,40,0));

        Runner.GetCharacterMovement()->StopMovementImmediately();
        Runner.GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        Runner.SetActorLocationAndRotation(Origin,FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(FRotator::ZeroRotator);
        auto* PryorsPC=CastChecked<APryorsPlayerController>(PC);
        PryorsPC->EquipTestZoneItem(Runner,0); // MK4-A
        Runner.bHolstered=false;
        Runner.bCompact=false;
        Runner.Charge=24;
        Runner.EquipUntil=Runner.ReloadUntil=0.;
        Runner.DrawClock={};
        Runner.DrawClock.Tick(0,0.);
        if (auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh()))
        {
            Body->HandGesture={};
            Body->HandGesture.Tick(0,0.);
        }
        Runner.ShieldUntil=0.;
        At=Now+.6;
        Stage=1;
        return;
    }

    auto EquipWeapon=[&](int32 Design)
    {
        auto* PryorsPC=CastChecked<APryorsPlayerController>(PC);
        PryorsPC->EquipTestZoneItem(Runner,Design);
        Runner.bHolstered=false;
        Runner.EquipUntil=Runner.ReloadUntil=0.;
        Runner.DrawClock={};
        Runner.DrawClock.Tick(Design,0.);
        if (auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh()))
        {
            Body->HandGesture={};
            Body->HandGesture.Tick(Design,0.);
        }
    };

    auto ResetPositions=[&](const FVector& PosA,const FVector& PosB,FRotator Aim=FRotator::ZeroRotator,bool bCrouchA=false,bool bCrouchRunner=false)
    {
        Runner.GetCharacterMovement()->StopMovementImmediately();
        Runner.GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        if (bCrouchRunner) Runner.Crouch(); else Runner.UnCrouch();
        Runner.SetActorLocationAndRotation(Origin,FRotator(0,Aim.Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(Aim);
        Runner.WeaponStrikeStamp=Runner.WeaponStrikeReady=Runner.LocalWeaponStrikeReady=0.;
        Runner.WeaponStrikeVisualStart=-10.;
        Runner.bWeaponStrikePending=Runner.bWeaponStrikePredicted=Runner.bWeaponStrikeConfirmed=false;
        Runner.bHolstered=false;
        Runner.bCompact=false;
        Runner.EquipUntil=Runner.ReloadUntil=0.;
        if (DummyA.IsValid())
        {
            DummyA->GetCharacterMovement()->StopMovementImmediately();
            DummyA->bKnocked=false; DummyA->ReturnAt=0.;
            DummyA->HP=100; DummyA->Armor=DummyA->TemporaryHP=0; DummyA->ShieldUntil=0.;
            if (bCrouchA) DummyA->Crouch(); else DummyA->UnCrouch();
            DummyA->SetActorLocationAndRotation(PosA,FRotator(0,180,0),false,nullptr,ETeleportType::TeleportPhysics);
        }
        if (DummyB.IsValid())
        {
            DummyB->GetCharacterMovement()->StopMovementImmediately();
            DummyB->bKnocked=false; DummyB->ReturnAt=0.;
            DummyB->HP=100; DummyB->Armor=DummyB->TemporaryHP=0; DummyB->ShieldUntil=0.;
            DummyB->UnCrouch();
            DummyB->SetActorLocationAndRotation(PosB,FRotator(0,180,0),false,nullptr,ETeleportType::TeleportPhysics);
        }
    };

    if (Now<At) return;

    // Stage 1: Direct body hit at 120 cm + one target only (DummyB beside DummyA) + zero ammo change + no lunge + cooldown refusal.
    if (Stage==1)
    {
        ResetPositions(Origin+FVector(120,0,0),Origin+FVector(135,28,0));
        SavedAmmo=Runner.Ammo();
        StartPos=Runner.GetActorLocation();
        AimAt();
        Runner.StartStrike();
        const double FirstStamp=Runner.WeaponStrikeStamp;
        Runner.StartStrike();
        Check(TEXT("rule_cooldown_refused"),FirstStamp>0. && Runner.WeaponStrikeStamp==FirstStamp,
            FString::Printf(TEXT("first=%.3f after=%.3f"),FirstStamp,Runner.WeaponStrikeStamp));
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=2;
        return;
    }
    if (Stage==2)
    {
        const int32 Hpa=DummyA.IsValid() ? DummyA->HP : -1,Hpb=DummyB.IsValid() ? DummyB->HP : -1;
        const double Lunge=FVector::Dist2D(Runner.GetActorLocation(),StartPos);
        const bool bOneHit=(Hpa==100-PryorsWeaponStrike::BodyDamage && Hpb==100) ||
            (Hpb==100-PryorsWeaponStrike::BodyDamage && Hpa==100);
        Check(TEXT("rule_reach_body_one_target_no_ammo"),bOneHit && Runner.Ammo()==SavedAmmo && Lunge<1.,
            FString::Printf(TEXT("hpA=%d hpB=%d ammo=%d/%d lunge=%.2f"),Hpa,Hpb,Runner.Ammo(),SavedAmmo,Lunge));
        ResetPositions(Origin+FVector(200,0,0),Origin+FVector(400,0,0));
        Check(TEXT("rule_far_under_dot"),Crosshair(AimAt()).GetActor()==DummyA.Get());
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=3;
        return;
    }
    if (Stage==3)
    {
        const int32 Hpa=DummyA.IsValid() ? DummyA->HP : -1;
        Check(TEXT("rule_out_of_reach_miss"),Hpa==100,FString::Printf(TEXT("hpA=%d"),Hpa));
        ResetPositions(Origin+FVector(120,0,0),Origin+FVector(400,0,0),FRotator(0,180,0));
        Check(TEXT("rule_turned_away_clear_dot"),!Cast<APryorsCharacter>(Crosshair(PC->GetControlRotation()).GetActor()));
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=4;
        return;
    }
    if (Stage==4)
    {
        const int32 Hpa=DummyA.IsValid() ? DummyA->HP : -1;
        Check(TEXT("rule_angle_outside_45_miss"),Hpa==100,FString::Printf(TEXT("hpA=%d"),Hpa));
        ResetPositions(Origin+FVector(120,0,0),Origin+FVector(400,0,0));
        auto* W=NewObject<UBoxComponent>(World->GetWorldSettings(),TEXT("StrikeRuleWall"));
        W->SetMobility(EComponentMobility::Static);
        W->InitBoxExtent(FVector(10,120,120));
        W->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        W->SetCollisionResponseToAllChannels(ECR_Block);
        W->SetWorldLocation(Origin+FVector(60,0,20));
        W->RegisterComponent();
        Wall=W;
        AimAt();
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=5;
        return;
    }
    if (Stage==5)
    {
        const int32 Hpa=DummyA.IsValid() ? DummyA->HP : -1;
        Check(TEXT("rule_wall_blocks"),Hpa==100,FString::Printf(TEXT("hpA=%d"),Hpa));
        if (Wall.IsValid()) { Wall->DestroyComponent(); Wall.Reset(); }
        ResetPositions(Origin+FVector(115,0,0),Origin+FVector(400,0,0),FRotator::ZeroRotator,true,true);
        At=Now+.25;
        Stage=6;
        return;
    }
    if (Stage==6)
    {
        AimAt();
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=7;
        return;
    }
    if (Stage==7)
    {
        const int32 Hpa=DummyA.IsValid() ? DummyA->HP : -1;
        Check(TEXT("rule_crouched_hit"),Hpa==100-PryorsWeaponStrike::BodyDamage,FString::Printf(TEXT("hpA=%d"),Hpa));
        SavedFlip=Runner.PerspectiveOptions.bShoulderFlipped;
        Stage=75;
        At=Now+.05;
        return;
    }
    const bool bMatrixLow=(MatrixIdx/6)%2!=0;
    const bool bMatrixHead=MatrixIdx%2!=0;
    const bool bMatrixLeft=MatrixIdx>=12;
    const double Range=Distances[(MatrixIdx/2)%3];
    if (Stage==75)
    {
        if ((Runner.PerspectiveOptions.PreferredSide()<0.f)!=bMatrixLeft)
            Runner.PerspectiveOptions.bShoulderFlipped=!Runner.PerspectiveOptions.bShoulderFlipped;
        Runner.Shoulder.Restore(Runner.PerspectiveOptions.PreferredSide());
        ResetPositions(Origin+FVector(Range,0,0),Origin+FVector(400,0,0),FRotator::ZeroRotator,bMatrixLow,bMatrixLow);
        // At 60 cm the two 40 cm movement capsules would overlap and retract the camera
        // inside the opponent. Fit only the test dummy's movement capsule in the gap.
        // Head and torso use the unchanged skeletal volumes from the shot resolver.
        const float Radius=Runner.GetCapsuleComponent()->GetUnscaledCapsuleRadius();
        DummyA->GetCapsuleComponent()->SetCapsuleRadius(FMath::Min(Radius,float(Range)-Radius));
        At=Now+.45;
        Stage=76;
        return;
    }
    if (Stage==76)
    {
        const auto Centre=StrikeZone(*DummyA,bMatrixHead);
        auto View=AimAt(bMatrixHead);
        const auto OnZone=[&](const FHitResult& Dot)
        {
            return Dot.GetActor()==DummyA.Get() && !PryorsShot::IsLegs(Dot) && PryorsShot::IsHead(Dot)==bMatrixHead;
        };
        // A zone can be visible even when its centre lies inside the shoulder offset.
        // Pick a view in the middle of the visible patch, clear of its moving silhouette.
        if (!OnZone(Crosshair(View)) || Range==60.)
        {
            TArray<TArray<FRotator>> Rows;
            for (int32 Pitch=-84;Pitch<=84;Pitch+=3)
            {
                TArray<FRotator> Row;
                for (int32 Yaw=0;Yaw<=90;Yaw+=2)
                {
                    const FRotator Candidate(Pitch,bMatrixLeft ? Yaw : -Yaw,0);
                    if (OnZone(Crosshair(Candidate))) Row.Add(Candidate);
                }
                if (!Row.IsEmpty()) Rows.Add(MoveTemp(Row));
            }
            if (!Rows.IsEmpty())
            {
                const auto& Row=Rows[Rows.Num()/2];
                View=Row[Row.Num()/2];
            }
        }
        const auto Dot=Crosshair(View);
        PC->SetControlRotation(View);
        Check(TEXT("matrix_crosshair_zone"),OnZone(Dot),FString::Printf(TEXT("aim=%s centre=%s point=%s"),
            *View.ToString(),*Centre.ToString(),*Dot.ImpactPoint.ToString()));
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=77;
        return;
    }
    if (Stage==77)
    {
        const double Actual=FVector::Dist2D(Runner.GetActorLocation(),DummyA->GetActorLocation());
        const int32 Expected=bMatrixHead ? 35 : 25;
        const int32 Damage=100-DummyA->HP;
        Check(TEXT("matrix_damage"),Damage==Expected && DummyB->HP==100 && Runner.LeftHold()==bMatrixLeft &&
            Runner.bIsCrouched==bMatrixLow && DummyA->bIsCrouched==bMatrixLow && FMath::IsNearlyEqual(Actual,Range,1.),
            FString::Printf(TEXT("case=%d range=%.1f/%.0f left=%d low=%d/%d damage=%d/%d"),MatrixIdx,Actual,Range,
                int(Runner.LeftHold()),int(Runner.bIsCrouched),int(DummyA->bIsCrouched),Damage,Expected));
        if (++MatrixIdx<24)
        {
            Stage=75;
            At=Now+.05;
            return;
        }
        Runner.PerspectiveOptions.bShoulderFlipped=SavedFlip;
        Runner.Shoulder.Restore(Runner.PerspectiveOptions.PreferredSide());
        Runner.bLeftHold=Runner.Shoulder.Side()<0.f;
        // A body between the sternum and the head under the dot must never inherit the head bonus.
        ResetPositions(Origin+FVector(145,0,0),Origin+FVector(72,Runner.LeftHold() ? 12. : -12.,0));
        At=Now+.45;
        Stage=78;
        return;
    }
    if (Stage==78)
    {
        const auto Dot=Crosshair(AimAt(true));
        Check(TEXT("rule_standing_interception"),!Runner.bIsCrouched && !DummyA->bIsCrouched);
        Check(TEXT("rule_rear_head_under_dot"),Dot.GetActor()==DummyA.Get() && PryorsShot::IsHead(Dot));
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=79;
        return;
    }
    if (Stage==79)
    {
        Check(TEXT("rule_intervening_body"),DummyA->HP==100 && DummyB->HP==100-PryorsWeaponStrike::BodyDamage);
        ResetPositions(Origin+FVector(120,0,0),Origin+FVector(400,0,0),FRotator::ZeroRotator,true,true);
        At=Now+.45;
        Stage=80;
        return;
    }
    if (Stage==80)
    {
        const FVector Foot=DummyA->GetActorLocation()-FVector(0,0,DummyA->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()*.8);
        auto View=StrikeAim(Runner,Foot,Camera);
        const auto Points=PryorsShot::SightPoints(*DummyA);
        const auto Clearance=[&](FRotator Angle)
        {
            FVector OnRay,OnBody;
            const FVector From=Camera(Angle);
            FMath::SegmentDistToSegmentSafe(From,From+Angle.Vector()*1000.,Points.Points[1],Points.Points[2],OnRay,OnBody);
            return FVector::Distance(OnRay,OnBody);
        };
        // The leg can be in front of the crouched trunk. Aim at the exposed foot.
        const double Initial=Clearance(View);
        TArray<FRotator> Exposed;
        for (double Pitch=View.Pitch;Pitch>=-85.;Pitch-=.5)
        {
            const FRotator Lower(Pitch,View.Yaw,0);
            const auto Hit=Crosshair(Lower);
            if (Hit.GetActor()!=DummyA.Get() || !PryorsShot::IsLegs(Hit)) break;
            if (Clearance(Lower)>26.) Exposed.Add(Lower);
        }
        if (!Exposed.IsEmpty()) View=Exposed[Exposed.Num()/2];
        PC->SetControlRotation(View);
        const auto Dot=Crosshair(View);
        Check(TEXT("rule_legs_under_dot"),Dot.GetActor()==DummyA.Get() && PryorsShot::IsLegs(Dot) &&
            DummyA->bIsCrouched && Clearance(View)>26.,FString::Printf(TEXT("torso axis cm=%.2f to %.2f"),Initial,Clearance(View)));
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=81;
        return;
    }
    if (Stage==81)
    {
        Check(TEXT("rule_crouch_feet_miss"),DummyA->HP==100);
        // Deliberately clear of the shoulder line and within the chest sweep.
        ResetPositions(Origin+FVector(110,Runner.LeftHold() ? 34. : -34.,0),Origin+FVector(400,0,0));
        At=Now+.45;
        Stage=82;
        return;
    }
    if (Stage==82)
    {
        Check(TEXT("rule_sweep_clear_dot"),!Cast<APryorsCharacter>(Crosshair(Runner.GetBaseAimRotation()).GetActor()));
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=83;
        return;
    }
    if (Stage==83)
    {
        Check(TEXT("rule_sweep_body_only"),DummyA->HP==100-PryorsWeaponStrike::BodyDamage);
        // Stage 8: Spawn protection -> 0 damage.
        ResetPositions(Origin+FVector(115,0,0),Origin+FVector(400,0,0));
        DummyA->ShieldUntil=Runner.Clock()+10.;
        AimAt();
        Runner.StartStrike();
        At=Now+PryorsWeaponStrike::ContactSeconds+.08;
        Stage=8;
        return;
    }
    if (Stage==8)
    {
        const int32 Hpa=DummyA.IsValid() ? DummyA->HP : -1;
        Check(TEXT("rule_spawn_protection"),Hpa==100,FString::Printf(TEXT("hpA=%d"),Hpa));
        ResetPositions(Origin+FVector(400,0,0),Origin+FVector(450,0,0));
        SavedAmmo=Runner.Ammo();
        Runner.StartAim();
        const bool bAimBefore=Runner.bAiming;
        Runner.StartStrike();
        const bool bAimDropped=!Runner.bAiming;
        Runner.ServerPace_Implementation(1,true);
        Check(TEXT("rule_server_pace"),Runner.PaceMode!=1 && !Runner.bAimPose);
        Runner.StartFire();
        Runner.ReleaseFire();
        Runner.Run();
        const bool bNoShotAtStart=Runner.Ammo()==SavedAmmo && Runner.bPressPending;
        Check(TEXT("rule_aim_cancel_and_trigger_queued"),bAimBefore && bAimDropped && bNoShotAtStart);
        At=Now+.45;
        Stage=9;
        return;
    }
    if (Stage==9)
    {
        Check(TEXT("rule_no_shot_during_strike"),Runner.Ammo()==SavedAmmo && Runner.WeaponStrikeBlockingShot());
        At=Now+.42;
        Stage=10;
        return;
    }
    if (Stage==10)
    {
        Check(TEXT("rule_queued_shot_fires_and_aim_returns"),Runner.Ammo()==SavedAmmo-1 && Runner.bAiming,
            FString::Printf(TEXT("ammo=%d/%d aim=%d"),Runner.Ammo(),SavedAmmo-1,int(Runner.bAiming)));
        Runner.Walk();
        Runner.ReleaseAim();
        Runner.EndAim();
        Runner.StartAim();
        Runner.LocalWeaponStrikeReady=0.;
        Runner.WeaponStrikeReady=Runner.Clock()+1.;
        Runner.StartStrike();
        Check(TEXT("rule_refused_restores_held_aim"),!Runner.bWeaponStrikePredicted && Runner.bAiming);
        Runner.EndAim();
        ResetPositions(Origin+FVector(400,0,0),Origin+FVector(450,0,0));
        EquipWeapon(1);
        Runner.Smash.StepIn=1.f;
        Check(TEXT("rule_glass_recovery"),!Runner.CanWeaponStrike());
        Runner.Smash.StepIn=0.f;
        Runner.StartStrike();
        SavedAmmo=Runner.Ammo();
        At=Now+.65;
        Stage=101;
        return;
    }
    if (Stage==101)
    {
        Runner.ServerViewAttempt_Implementation(Runner.GetBaseAimRotation(),0,127,0,0,0);
        Check(TEXT("rule_early_server_trigger_waits"),Runner.StrikeTrigger.IsSet() && Runner.Ammo()==SavedAmmo);
        At=Now+.20;
        Stage=102;
        return;
    }
    if (Stage==102)
    {
        Check(TEXT("rule_early_server_trigger_once"),!Runner.StrikeTrigger && Runner.Ammo()==SavedAmmo-1);
        ResetPositions(Origin+FVector(400,0,0),Origin+FVector(450,0,0));
        EquipWeapon(1);
        Runner.StartStrike();
        Runner.ServerViewAttempt_Implementation(Runner.GetBaseAimRotation(),0,127,0,0,0);
        const bool bQueued=Runner.StrikeTrigger.IsSet();
        EquipWeapon(0);
        const int32 AfterSwap=Runner.Ammo();
        Runner.TickWeaponStrike();
        Check(TEXT("rule_queued_weapon_changed"),bQueued && !Runner.StrikeTrigger && Runner.Ammo()==AfterSwap);
        ResetPositions(Origin+FVector(400,0,0),Origin+FVector(450,0,0));
        EquipWeapon(0);
        Runner.ReloadUntil=Runner.Clock()+2.0;
        Runner.StartStrike();
        const bool bMagRefused=!Runner.WeaponStrikeActive() && Runner.ReloadUntil>Runner.Clock();
        EquipWeapon(2);
        Runner.Charge=2;
        Runner.ReloadUntil=Runner.Clock()+1.0;
        Runner.bReloadChain=Runner.bReloadEmpty=true;
        Runner.StartStrike();
        const bool bShellBroken=Runner.WeaponStrikeActive() && Runner.ReloadUntil==0. &&
            !Runner.bReloadChain && !Runner.bReloadEmpty && Runner.Charge==2;
        Check(TEXT("rule_reload_break"),bMagRefused && bShellBroken);

        ResetPositions(Origin+FVector(100,0,0),Origin+FVector(400,0,0));
        EquipWeapon(0);
        Runner.Run();
        const bool bSprintBefore=Runner.PaceMode==1;
        Runner.StartStrike();
        const bool bSprintExited=bSprintBefore && Runner.PaceMode!=1;
        Runner.Walk();

        ResetPositions(Origin+FVector(100,0,0),Origin+FVector(400,0,0));
        EquipWeapon(0);
        Runner.GetCharacterMovement()->SetMovementMode(MOVE_Falling);
        Runner.StartStrike();
        const bool bAirRefused=!Runner.WeaponStrikeActive();

        ResetPositions(Origin+FVector(100,0,0),Origin+FVector(400,0,0));
        Runner.bHolstered=true;
        Runner.DrawClock={};
        Runner.DrawClock.Tick(INDEX_NONE,0.);
        if (auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh()))
        {
            Body->HandGesture={};
            Body->HandGesture.Tick(INDEX_NONE,0.);
        }
        Runner.BoxingStamp=0.;
        Runner.BoxingReady=0.;
        Runner.StartStrike();
        const bool bEmptyHandsPunch=Runner.BoxingStamp!=0. && !Runner.WeaponStrikeActive();
        Check(TEXT("rule_sprint_air_emptyhands"),bSprintExited && bAirRefused && bEmptyHandsPunch);

        if (!AllOk || ShotDir.IsEmpty() || !FApp::CanEverRender())
        {
            Done=true;
            UE_LOG(LogTemp,Display,TEXT("STRIKE_RULE_TEST %s failed=%s"),AllOk ? TEXT("PASS") : TEXT("FAIL"),
                Failed.IsEmpty() ? TEXT("none") : *Failed);
            return;
        }

        // Destroy dummies, their player states, wall and sky floor so NOBODY else is in frame.
        if (DummyA.IsValid()) { if (auto* DPS=DummyA->GetPlayerState()) DPS->Destroy(); DummyA->Destroy(); DummyA.Reset(); }
        if (DummyB.IsValid()) { if (auto* DPS=DummyB->GetPlayerState()) DPS->Destroy(); DummyB->Destroy(); DummyB.Reset(); }
        if (Wall.IsValid()) { Wall->DestroyComponent(); Wall.Reset(); }
        if (Floor.IsValid()) { Floor->DestroyComponent(); Floor.Reset(); }
        if (auto* Hud=PC->GetHUD()) Hud->bShowHUD=false;
        if (!Lens.IsValid())
        {
            Lens=World->SpawnActor<ACameraActor>();
            if (Lens.IsValid())
            {
                Lens->GetCameraComponent()->SetFieldOfView(42.f);
                Lens->GetCameraComponent()->bConstrainAspectRatio=false;
            }
        }
        Runner.UnCrouch();
        Runner.GetCharacterMovement()->StopMovementImmediately();
        Runner.GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        Runner.SetActorLocationAndRotation(GroundSpot,FRotator(0,200,0),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(FRotator(0,200,0));
        if (Lens.IsValid()) PC->SetViewTarget(Lens.Get());

        // Build capture job list:
        // 1) Crouched before/after side view: rifle (MK4-A), SMG (VX-9), shotgun (R-880) x Raven & Hush.
        // 2) Standing before/after side (+ 30fps video frames) & front34: 5 long-gun families (MK4-A, AWX, VX-9, LB-6, T-45) x Raven & Hush.
        Jobs.Reset();
        struct FPick { int32 Design; const TCHAR* Name; };
        static constexpr FPick CrouchPicks[]={{0,TEXT("mk4a")},{7,TEXT("vx9")},{2,TEXT("r880")}};
        static constexpr FPick StandFamilies[]={{0,TEXT("mk4a")},{3,TEXT("awx")},{7,TEXT("vx9")},{11,TEXT("lb6")},{10,TEXT("t45")}};
        for (int32 Body=0;Body<2;++Body)
        {
            for (const auto& P : CrouchPicks)
                for (int32 Ver=0;Ver<2;++Ver)
                    Jobs.Add({Body,P.Design,P.Name,true,Ver==0,0,false});
            for (const auto& P : StandFamilies)
                for (int32 Ver=0;Ver<2;++Ver)
                {
                    Jobs.Add({Body,P.Design,P.Name,false,Ver==0,0,false}); // side stills at exact 0.15 / 0.30 / 0.50 s
                    Jobs.Add({Body,P.Design,P.Name,false,Ver==0,1,false}); // front34 stills at exact 0.15 / 0.30 / 0.50 s
                    Jobs.Add({Body,P.Design,P.Name,false,Ver==0,0,true});  // 30 fps video frames (0.000 .. 0.767 s)
                }
        }
        JobIdx=JobPhase=VideoFrame=0;
        LastShotBody=INDEX_NONE;
        At=Now+.5;
        Stage=13;
        return;
    }
    if (Stage==13)
    {
        if (!Jobs.IsValidIndex(JobIdx))
        {
            PryorsSmash::bCombatBefore=false;
            Stage=14;
            At=Now+.4;
            return;
        }
        const FShotJob& Job=Jobs[JobIdx];
        constexpr double FacingYaw=200.;
        constexpr double ViewOffsets[2]={85.,38.};
        static constexpr const TCHAR* ViewNames[2]={TEXT("side"),TEXT("front34")};
        static constexpr const TCHAR* BodyNames[2]={TEXT("raven"),TEXT("hush")};
        static constexpr double StillTimes[3]={.15,.30,.50};
        static constexpr const TCHAR* Phases[3]={TEXT("windup"),TEXT("contact"),TEXT("recovery")};
        const TCHAR* VerName=Job.bBefore ? TEXT("before") : TEXT("after");

        if (Lens.IsValid())
        {
            PC->SetViewTarget(Lens.Get());
            const double Rad=FMath::DegreesToRadians(FacingYaw+ViewOffsets[Job.View]);
            const FVector Forward(FMath::Cos(FMath::DegreesToRadians(FacingYaw)),FMath::Sin(FMath::DegreesToRadians(FacingYaw)),0.);
            const FVector Focus=GroundSpot+Forward*18.+FVector(0,0,Job.bCrouch ? -22. : 10.);
            const FVector Eye=Focus+FVector(FMath::Cos(Rad),FMath::Sin(Rad),0.)*(Job.bCrouch ? 350. : 420.)+FVector(0,0,14.);
            Lens->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
        }
        if (Now<At) return;

        if (JobPhase==0)
        {
            PryorsSmash::bCombatBefore=Job.bBefore;
            if (Job.bCrouch) Runner.Crouch(); else Runner.UnCrouch();
            Runner.GetCharacterMovement()->StopMovementImmediately();
            Runner.GetCharacterMovement()->SetMovementMode(MOVE_Walking);
            Runner.SetActorLocationAndRotation(GroundSpot,FRotator(0,FacingYaw,0),false,nullptr,ETeleportType::TeleportPhysics);
            PC->SetControlRotation(FRotator(0,FacingYaw,0));
            Runner.WeaponStrikeStamp=Runner.WeaponStrikeReady=Runner.LocalWeaponStrikeReady=0.;
            Runner.WeaponStrikeVisualStart=-10.;
            Runner.bWeaponStrikePending=Runner.bWeaponStrikePredicted=Runner.bWeaponStrikeConfirmed=false;
            const bool bBodyChanged=LastShotBody!=Job.Body;
            if (bBodyChanged)
            {
                if (auto* PS=Runner.GetPlayerState<APryorsPlayerState>())
                {
                    auto Look=PryorsStreet::Hero(Job.Body==0 ? 1 : 0);
                    PryorsStreet::Check(Look);
                    PS->Street=PryorsStreet::Pack(Look);
                }
                LastShotBody=Job.Body;
            }
            EquipWeapon(Job.Design);
            VideoFrame=0;
            At=Now+(bBodyChanged ? 1.1 : .45);
            JobPhase=1;
            return;
        }
        auto SetStrikeAge=[&](double TargetAge)
        {
            if (TargetAge>=0. && TargetAge<PryorsWeaponStrike::HandsBackSeconds)
            {
                Runner.WeaponStrikeVisualStart=Now-TargetAge;
                Runner.WeaponStrikeStamp=FMath::Max(Runner.Clock()-TargetAge,.001);
                Runner.WeaponStrikeVisualToken=Runner.WeaponStrikeStamp;
                Runner.WeaponStrikeWeapon=Job.Design;
                Runner.bWeaponStrikePredicted=true;
                Runner.bWeaponStrikeConfirmed=true;
                Runner.bWeaponStrikePending=false;
            }
            else
            {
                Runner.WeaponStrikeStamp=0.;
                Runner.WeaponStrikeVisualStart=-10.;
                Runner.WeaponStrikeVisualToken=0.;
                Runner.bWeaponStrikePredicted=Runner.bWeaponStrikeConfirmed=Runner.bWeaponStrikePending=false;
            }
        };

        if (JobPhase==1)
        {
            Runner.StartStrike();
            VideoFrame=0;
            SetStrikeAge(Job.bVideo ? 0. : StillTimes[0]);
            JobPhase=2;
            return;
        }
        if (Job.bVideo)
        {
            const double TargetAge=double(VideoFrame)/30.;
            if (JobPhase==2)
            {
                // Settle one rendered tick after any previous PNG I/O stall at the target age.
                SetStrikeAge(TargetAge);
                JobPhase=3;
                return;
            }
            // Re-pin exact age on the capture tick itself BEFORE UpdateRig (line 1271) and render so PNG disk stalls never shift the pose.
            SetStrikeAge(TargetAge);
            const FString FrameDir=ShotDir/TEXT("frames")/FString::Printf(TEXT("%s_%s_%s"),BodyNames[Job.Body],Job.WeaponName,VerName);
            const FString ShotPath=FrameDir/FString::Printf(TEXT("f_%02d.png"),VideoFrame);
            UE_LOG(LogTemp,Display,TEXT("STRIKE_SHOT file=%s/%s target_age=%.3f real_age=%.3f"),
                *FPaths::GetCleanFilename(FrameDir),*FPaths::GetCleanFilename(ShotPath),TargetAge,Runner.WeaponStrikeAge());
            FScreenshotRequest::RequestScreenshot(ShotPath,false,false);
            if (++VideoFrame<24)
            {
                JobPhase=2;
                return;
            }
            JobPhase=0;
            ++JobIdx;
            At=Now+.3;
            return;
        }
        const int32 PIdx=VideoFrame;
        const double TargetAge=StillTimes[PIdx];
        if (JobPhase==2)
        {
            SetStrikeAge(TargetAge);
            JobPhase=3;
            return;
        }
        // Re-pin exact age on the capture tick itself BEFORE UpdateRig so windup=0.150, contact=0.300, recovery=0.500 s exactly.
        SetStrikeAge(TargetAge);
        const FString SubDir=Job.bCrouch ? TEXT("crouch") : TEXT("standing");
        const TCHAR* Prefix=Job.bCrouch ? TEXT("crouch") : TEXT("stand");
        const FString ShotPath=ShotDir/SubDir/FString::Printf(TEXT("%s_%s_%s_%s_%s_%s.png"),Prefix,BodyNames[Job.Body],Job.WeaponName,VerName,ViewNames[Job.View],Phases[PIdx]);
        UE_LOG(LogTemp,Display,TEXT("STRIKE_SHOT file=%s target_age=%.3f real_age=%.3f"),
            *FPaths::GetCleanFilename(ShotPath),TargetAge,Runner.WeaponStrikeAge());
        FScreenshotRequest::RequestScreenshot(ShotPath,false,false);
        if (++VideoFrame<3)
        {
            JobPhase=2;
            return;
        }
        JobPhase=0;
        ++JobIdx;
        At=Now+.3;
        return;
    }
    if (Stage==14)
    {
        PryorsSmash::bCombatBefore=false;
        Done=true;
        UE_LOG(LogTemp,Display,TEXT("STRIKE_RULE_TEST %s failed=%s"),AllOk ? TEXT("PASS") : TEXT("FAIL"),
            Failed.IsEmpty() ? TEXT("none") : *Failed);
    }
}
#endif
