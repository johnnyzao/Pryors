#if !UE_BUILD_SHIPPING
#include "PryorsCharacter.h"
#include "PryorsBlock.h"
#include "PryorsGameState.h"
#include "PryorsKeys.h"
#include "PryorsPerspective.h"
#include "Components/CapsuleComponent.h"
#include "PryorsPlayerState.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

// One dedicated TestZone server, two rendered clients. Only readiness uses files.
void TickBoxingNet(APryorsCharacter& Runner)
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
    if (!FPaths::GetCleanFilename(Dir).StartsWith(TEXT("boxing-net-"))) return;
    const FVector Origin(-12000,-11500,5000);
    static TWeakObjectPtr<UBoxComponent> Floor;
    if (!Floor.IsValid())
    {
        auto* Box=NewObject<UBoxComponent>(World->GetWorldSettings(),TEXT("BoxingNetFloor"));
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
    auto* Boxer=Observer ? Other : &Runner;
    auto* Target=Observer ? &Runner : Other;
    const double Now=World->GetTimeSeconds();
    static const double Joined=Now;
    static bool Placed=false;
    if (Server && !Placed)
    {
        if (Now-Joined<3.) return;
        for (auto* Player : {Boxer,Target})
        {
            Player->GetCharacterMovement()->StopMovementImmediately();
            Player->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
            Player->SetActorLocationAndRotation(Origin+FVector(Player==Boxer ? 0. : 90.,0,0),
                FRotator(0,Player==Boxer ? 0. : 180.,0),false,nullptr,ETeleportType::TeleportPhysics);
            Player->bHolstered=true;
            Player->ShieldUntil=Player==Boxer ? Now+20. : 0.;
            Player->EquipUntil=Player->ReloadUntil=0.;
            Player->HP=100;
            Player->Armor=Player->TemporaryHP=Player->PlateVest=0;
            Player->ForceNetUpdate();
        }
        Placed=true;
        UE_LOG(LogTemp,Display,TEXT("BOX_NET placed"));
        return;
    }

    const TCHAR* Role=Server ? TEXT("server") : Observer ? TEXT("observer") : TEXT("owner");
    const FString Ready=Dir/TEXT("observer-ready");
    static double Start=-1.;
    if (!Server) Runner.GetController()->SetControlRotation(FRotator(0,Observer ? 180. : 0.,0));
    if (Start<0.)
    {
        if (!Boxer->bHolstered || !Boxer->OnFootNow() || !Target->OnFootNow() ||
            FVector::Dist2D(Boxer->GetActorLocation(),Origin)>3. ||
            FVector::Dist2D(Target->GetActorLocation(),Origin+FVector(90,0,0))>3. ||
            !Runner.GetCharacterMovement()->IsMovingOnGround() || Target->HP!=100 || Target->Armor) return;
        if (Observer) FFileHelper::SaveStringToFile(TEXT("ready"),*Ready);
        if (!Server && !Observer && !FPaths::FileExists(Ready)) return;
        Start=Now;
        UE_LOG(LogTemp,Display,TEXT("BOX_NET ready role=%s"),Role);
    }

    static const int32 Ammo=Boxer->Ammo();
    static int32 Clicks=0,Strikes=0,Losses=0,LastHP=100;
    static double LastStamp=0.,LastPress=0.,MovedAt=-1.;
    static bool Release=false,Valid=true,SawGuard=false;
    static int32 Samples[3]={};
    static bool CheckedContact=false;
    if (!CheckedContact)
    {
        CheckedContact=true;
        const auto* Capsule=Boxer->GetCapsuleComponent();
        FHitResult Block;
        const FVector From=Boxer->GetActorLocation();
        const bool Stopped=World->SweepSingleByChannel(Block,From,From+FVector(150,0,0),FQuat::Identity,
            Capsule->GetCollisionObjectType(),Capsule->GetCollisionShape(),
            FCollisionQueryParams(NAME_None,false,Boxer),FCollisionResponseParams(Capsule->GetCollisionResponseToChannels()));
        Valid&=Stopped && Block.GetActor()==Target && Block.Distance<15.;
        const FVector Eye=From+FVector(Block.Distance,0,68);
        for (float Side : {-1.f,1.f})
            for (float Zoom : {0.f,1.f})
            {
                FRotator Rotation;
                const FVector Lens=PryorsPerspective::Place(*World,Boxer,Eye,FRotator::ZeroRotator,Zoom,Rotation,0.f,Side);
                Valid&=Eye.X-Lens.X>=89. && (Lens.Y-Eye.Y)*Side>=61.;
            }
        UE_LOG(LogTemp,Display,TEXT("BOX_NET collision role=%s stopped=%d travel=%.2f framing=%d"),Role,int(Stopped),Block.Distance,int(Valid));
    }
    static double MinX[3]={1000.,1000.,1000.},MaxX[3]={-1000.,-1000.,-1000.};
    Valid&=Boxer->bHolstered && !Target->Armor && (Observer || Boxer->Ammo()==Ammo);
    static bool StandingComplete=false;
    static double KnockTime=-1.;
    static int32 PreviousDownHP=0;
    if (StandingComplete)
    {
        if (Now-Start>30.)
        {
            Done=true;
            UE_LOG(LogTemp,Error,TEXT("BOX_NET FAIL knocked timeout role=%s hp=%d"),Role,Target->DownHP);
            return;
        }
        if (Server && !Target->Downed())
        {
            if (!FPaths::FileExists(Dir/TEXT("owner-standing")) || !FPaths::FileExists(Dir/TEXT("observer-standing"))) return;
            Target->SetActorLocation(Origin+FVector(90,0,0),false,nullptr,ETeleportType::TeleportPhysics);
            Target->Knock();
        }
        if (!Target->Downed()) return;
        if (KnockTime<0.) KnockTime=Now;
        if (!Server && !Observer)
        {
            auto* PC=CastChecked<APlayerController>(Runner.GetController());
            PC->SetControlRotation(FRotator(-45,0,0));
            if (Release || (Clicks==3 && Now-KnockTime>1.5))
            {
                PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    PryorsKeys::Get(EPryorsAction::Fire),Release ? IE_Released : IE_Pressed,Release ? 0.f : 1.f,false,FPlatformTime::Cycles64()));
                if (!Release) ++Clicks;
                Release=!Release;
            }
        }
        const int32 Loss=PreviousDownHP-Target->DownHP;
        PreviousDownHP=Target->DownHP;
        if (Loss<15) return;
        Valid&=Loss<=19 && Boxer->BoxingStamp!=0.;
        Done=true;
        UE_LOG(LogTemp,Display,TEXT("BOX_NET knocked role=%s loss=%d hp=%d"),Role,Loss,Target->DownHP);
        UE_LOG(LogTemp,Display,TEXT("BOX_NET %s role=%s hp=%d hits=%d strikes=%d frames=%d/%d/%d wrist_cm=%.1f/%.1f/%.1f"),
            Valid ? TEXT("PASS") : TEXT("FAIL"),Role,LastHP,Losses,Strikes,Samples[0],Samples[1],Samples[2],
            MaxX[0]-MinX[0],MaxX[1]-MinX[1],MaxX[2]-MinX[2]);
        return;
    }
    if (Boxer->BoxingStamp!=0. && Boxer->BoxingStamp!=LastStamp)
    {
        LastStamp=Boxer->BoxingStamp;
        ++Strikes;
        if (Server) Valid&=Boxer->ShieldUntil==0.;
        Valid&=Strikes<=3 && Boxer->BoxingCross()==(Strikes==2);
        UE_LOG(LogTemp,Display,TEXT("BOX_NET punch role=%s n=%d cross=%d estimated_age=%.3f played_age=%.3f"),
            Role,Strikes,int(Boxer->BoxingCross()),Boxer->Clock()-FMath::Abs(LastStamp),Boxer->BoxingAge());
    }
    if (!Target->Downed() && Target->HP!=LastHP)
    {
        const int32 Damage=LastHP-Target->HP;
        ++Losses;
        Valid&=Losses<=2 && Damage==15;
        LastHP=Target->HP;
        UE_LOG(LogTemp,Display,TEXT("BOX_NET damage role=%s n=%d loss=%d hp=%d"),Role,Losses,Damage,LastHP);
    }
    if (!Server && Strikes>=1 && Strikes<=3 && Boxer->BoxingPhase()>=0.f && Boxer->BoxingGuard()>0.f)
    {
        const int32 I=Strikes-1;
        const FVector Wrist=Boxer->GetMesh()->GetSocketLocation(Boxer->BoxingCross() ? TEXT("hand_r") : TEXT("hand_l"));
        const double Forward=(Wrist-Boxer->GetActorLocation())|Boxer->GetActorForwardVector();
        MinX[I]=FMath::Min(MinX[I],Forward);
        MaxX[I]=FMath::Max(MaxX[I],Forward);
        ++Samples[I];
    }
    if (Strikes==2 && Boxer->BoxingCross() && Boxer->BoxingPhase()<0.f && Boxer->BoxingGuard()>.95f)
        SawGuard=true;
    // Move the target only after the two punches, then exercise a fresh jab beyond reach.
    if (Server && Strikes==2 && Boxer->BoxingStamp==0. && MovedAt<0.)
    {
        Target->SetActorLocation(Origin+FVector(300,0,0),false,nullptr,ETeleportType::TeleportPhysics);
        Target->ForceNetUpdate();
        MovedAt=Now;
    }
    if (!Server && !Observer)
    {
        auto* PC=CastChecked<APlayerController>(Runner.GetController());
        const bool MissReady=Clicks==2 && Boxer->BoxingStamp==0. && FVector::Dist2D(Target->GetActorLocation(),Origin)>250.;
        if (Release || (!Clicks && Now-Start>=1.2 && Boxer->CanBox()) || (Clicks==1 && Now-LastPress>=.66) || MissReady)
        {
            PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                PryorsKeys::Get(EPryorsAction::Fire),Release ? IE_Released : IE_Pressed,Release ? 0.f : 1.f,false,FPlatformTime::Cycles64()));
            if (!Release) { ++Clicks; LastPress=Now; }
            Release=!Release;
        }
    }
    if (Strikes>=3 && !Boxer->BoxingStamp && !Release)
    {
        Valid&=SawGuard && Strikes==3 && Losses==2 && LastHP==70 && Boxer->BoxingGuard()==0.f &&
            Boxer->BoxingPhase()<0.f && (Server || Observer || Clicks==3);
        if (!Server)
            for (int32 I=0;I<3;++I) Valid&=Samples[I]>=3 && MaxX[I]-MinX[I]>5.;
        StandingComplete=true;
        if (!Server) FFileHelper::SaveStringToFile(TEXT("ready"),*(Dir/(FString(Role)+TEXT("-standing"))));
    }
    else if (Now-Start>25.)
    {
        Done=true;
        UE_LOG(LogTemp,Error,TEXT("BOX_NET FAIL timeout role=%s clicks=%d punches=%d hp=%d can_box=%d"),
            Role,Clicks,Strikes,Target->HP,int(Boxer->CanBox()));
    }
}
#endif
