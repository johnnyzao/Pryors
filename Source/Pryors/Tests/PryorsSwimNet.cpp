#if UE_BUILD_DEVELOPMENT
#include "PryorsCharacter.h"
#include "PryorsBodyMesh.h"
#include "PryorsPlayerState.h"
#include "PryorsSwimRules.h"
#include "PryorsStreet.h"
#include "PryorsMaps.h"
#include "Engine/SkeletalMesh.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/WorldSettings.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

// Exercise the actual city sheet without a physics volume, platform or override.
// The server restores the original dry spawn after the swim.
static void SwimCity(APryorsCharacter& Runner,const FString& Folder,bool IsRaven,bool WeaponVisible)
{
    UWorld* World=Runner.GetWorld();
    const bool Solo=World->GetNetMode()==NM_Standalone;
    const bool Server=World->GetNetMode()==NM_DedicatedServer;
    const bool Owner=Runner.IsLocallyControlled();
    if (Solo && !Owner) return;
    const auto* State=Runner.GetPlayerState<APryorsPlayerState>();
    if (!State || (!Solo && State->GetPlayerName()!=TEXT("SwimA"))) return;
    const bool Porto=PryorsMaps::IsTwin(World);
    if (!Porto && !PryorsMaps::IsMarina(World)) return;
    const auto& Sheet=Porto ? PryorsSwim::Porto : PryorsSwim::Marina;
    const FVector Water(Porto ? 100000. : 120000.,Porto ? -40000. : 95000.,Sheet.Centre());
    const FString Role=Server ? TEXT("server") : Owner ? TEXT("owner") : TEXT("observer");
    const bool Raven=FParse::Param(FCommandLine::Get(),TEXT("SwimRaven"));
    static int32 Phase=0;
    if (Phase==4) return;
    APryorsCharacter* Viewer=nullptr;
    if (!Solo)
    {
        for (TActorIterator<APryorsCharacter> It(World);It;++It)
            if (const auto* Other=It->GetPlayerState<APryorsPlayerState>(); Other && Other->GetPlayerName()==TEXT("SwimB"))
                Viewer=*It;
        if (!Viewer) return;
    }
    const double Now=World->GetTimeSeconds();
    const FVector Here=Runner.GetActorLocation();
    const auto* Body=CastChecked<UPryorsBodyMesh>(Runner.GetMesh());
    const auto Put=[](APryorsCharacter& Player,const FVector& To)
    {
        auto* Move=Player.GetCharacterMovement();
        Move->StopMovementImmediately();
        Player.SetActorLocationAndRotation(To,FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
        Move->SetMovementMode(MOVE_Falling);
        Player.ForceNetUpdate();
    };
    static const bool Shore=FParse::Param(FCommandLine::Get(),TEXT("SwimShore"));
    const FVector Out=FRotator(0,Porto ? -FMath::RadiansToDegrees(657./700.) : 109.654,0).Vector();
    const FVector Start=Porto ? Out*85000. : FVector(-31638.4,117088.5,0)+Out*5200.;
    const double Progress=FVector::DotProduct(Here-Start,Out);
    static FVector Dry,OtherDry;
    static double Began=-1.,Entered=-1.,Left=-1.,Bottom=1000.,Top=-1000.,Worst=0.;
    static bool Moving=false,Rest=false,Valid=true;
    const bool Wet=Runner.Swimming();
    if (Phase==0)
    {
        static double NextReport=0.;
        if (Now>=NextReport)
        {
            NextReport=Now+5.;
            UE_LOG(LogTemp,Display,TEXT("SWIM_CITY waiting %s foot=%d raven=%d hands=%d position=%s"),
                *Role,Runner.OnFootNow(),IsRaven,Body->bRavenHands,*Here.ToString());
        }
        // Random city starts may be too far apart for either client to see its peer.
        if (Server && Viewer && Runner.GetCharacterMovement()->IsMovingOnGround() &&
            FVector::Dist2D(Here,Viewer->GetActorLocation())>1500.)
            Put(*Viewer,Here+FVector(0,-180,30));
        if (Now<3. || !Runner.OnFootNow() || IsRaven!=Raven) return;
        if (!Server)
        {
            bool Found=false;
            for (USceneComponent* Child:Body->GetAttachChildren())
                if (auto* Skin=Cast<USkeletalMeshComponent>(Child); Skin && Skin->ComponentHasTag(TEXT("PryorsStreet")) &&
                    Skin->GetSkeletalMeshAsset() && Skin->IsVisible() &&
                    Skin->GetSkeletalMeshAsset()->GetName()==(Raven ? PryorsStreet::RavenMeshName : PryorsStreet::HushMeshName)) Found=true;
            if (!Found || Body->bRavenHands!=Raven) return;
            FFileHelper::SaveStringToFile(TEXT("ready"),*(Folder/(Role+TEXT(".ready"))));
        }
        if (Runner.HasAuthority())
        {
            if (!Runner.GetCharacterMovement()->IsMovingOnGround() || (!Solo &&
                (!FPaths::FileExists(Folder/TEXT("owner.ready")) || !FPaths::FileExists(Folder/TEXT("observer.ready"))))) return;
            if (Shore)
            {
                FHitResult Floor;
                if (!World->LineTraceSingleByChannel(Floor,Start+FVector(0,0,500),Start-FVector(0,0,500),ECC_Pawn) ||
                    Floor.ImpactPoint.Z<=Sheet.Surface)
                {
                    UE_LOG(LogTemp,Error,TEXT("SWIM_NET FAIL dry start %s"),*Floor.ImpactPoint.ToString());
                    Phase=4;
                    return;
                }
                // Place once on the dry approach. From here only the owning client's input drives the trip.
                Dry=Floor.ImpactPoint+FVector(0,0,110);
                if (Viewer) Put(*Viewer,Dry+FVector(-Out.Y,Out.X,0)*110.-Out*190.);
                Put(Runner,Dry);
            }
            else
            {
            Dry=Here;
            if (Viewer) { OtherDry=Viewer->GetActorLocation(); Put(*Viewer,Water+FVector(250,-360,140)); }
            Put(Runner,Water+FVector(0,0,180));
            }
        }
        Phase=1;
        Began=Now;
        UE_LOG(LogTemp,Display,TEXT("SWIM_CITY ready %s %s at %s"),*Role,Raven ? TEXT("Raven") : TEXT("Hush"),*Here.ToString());
        return;
    }
    const auto Shot=[&](const TCHAR* Step)
    {
        if (!Server) FScreenshotRequest::RequestScreenshot(Folder/(Role+TEXT("-")+Step+TEXT(".png")),false,false);
    };
    if (Shore)
    {
        static double ReadyAt=-1.,TurnAt=-1.,LastLog=-1.,Entry=0.,Farthest=0.;
        const bool Ground=Runner.GetCharacterMovement()->IsMovingOnGround();
        if (Now-LastLog>.5)
        {
            LastLog=Now;
            UE_LOG(LogTemp,Display,TEXT("SHORE %s phase=%d ground=%d wet=%d along=%.1f at %s"),
                *Role,Phase,Ground,Wet,Progress,*Here.ToString());
        }
        if (Now-Began>45. || (FMath::Abs(Progress)>5000. && ReadyAt>=0.))
        {
            UE_LOG(LogTemp,Error,TEXT("SWIM_NET FAIL shore %s phase=%d"),*Role,Phase);
            Phase=4;
            return;
        }
        if (ReadyAt<0.)
        {
            if (FVector::Dist2D(Here,Start)>70. || !Ground || Wet || Here.Z<Sheet.Surface+85.) return;
            ReadyAt=Now;
            Shot(TEXT("start"));
        }
        if (!Server)
        {
            auto* PC=Owner ? Runner.GetController() : Viewer->GetController();
            if (PC) PC->SetControlRotation(Owner ? FRotator(-14,Out.Rotation().Yaw+(TurnAt>=0. ? 180. : 0.),0) :
                (Here-Viewer->GetActorLocation()).Rotation());
        }
        if (Phase==1 && Wet)
        {
            Entry=Progress;
            Valid&=Entry>200.;
            Phase=2;
            Entered=Now;
            UE_LOG(LogTemp,Display,TEXT("SWIM_NET edge role=%s wet=1 clock=%.3f"),*Role,Runner.Clock());
            Shot(TEXT("entry"));
        }
        if (Phase==2 && Wet)
        {
            Farthest=FMath::Max(Farthest,Progress);
            const double Speed=Runner.GetVelocity().Size2D();
            if (Now-Entered>.85)
            {
                Worst=FMath::Max(Worst,FMath::Abs(Here.Z-Sheet.Centre()));
                Valid&=(!Runner.HasAuthority() || Runner.bHolstered) && (Server || !WeaponVisible);
                if (Speed>100.)
                {
                    const double Wrist=Body->GetSocketLocation(TEXT("hand_r")).Z-Here.Z;
                    Bottom=FMath::Min(Bottom,Wrist);
                    Top=FMath::Max(Top,Wrist);
                    if (!Moving) { Moving=true; Shot(TEXT("stroke")); }
                }
                if (!Rest && Speed<3. && Farthest>Entry+300.)
                {
                    Rest=true;
                    TurnAt=Now+1.;
                    Shot(TEXT("idle"));
                }
            }
        }
        if (Phase==2 && !Wet)
        {
            Valid&=Rest && Farthest-Progress>250.;
            Phase=3;
            UE_LOG(LogTemp,Display,TEXT("SWIM_NET edge role=%s wet=0 clock=%.3f"),*Role,Runner.Clock());
            Shot(TEXT("exit"));
        }
        if (Owner && Now-ReadyAt>2.)
        {
            if (Phase==1 || (Phase==2 && Farthest<Entry+470.)) Runner.AddMovementInput(Out);
            else if (TurnAt>=0. && Now>TurnAt && Progress>45.) Runner.AddMovementInput(-Out);
        }
        if (Phase==3)
        {
            Valid&=!Wet;
            if (Ground && Here.Z>Sheet.Surface+85. && FVector::Dist2D(Here,Start)<170. &&
                Runner.GetVelocity().Size2D()<5.)
            {
                if (Left<0.) Left=Now;
                if (Now-Left>.7)
                {
                    Phase=4;
                    Shot(TEXT("land"));
                    Valid&=Moving && Rest && Worst<1.2 && (Server || Top-Bottom>4.);
                    UE_LOG(LogTemp,Display,TEXT("SWIM_NET %s role=%s entry=%.1f far=%.1f return=%.1f height_error=%.2f wrist_span=%.2f"),
                        Valid ? TEXT("PASS") : TEXT("FAIL"),*Role,Entry,Farthest,Progress,Worst,Server ? 0. : Top-Bottom);
                }
            }
            else Left=-1.;
        }
        return;
    }
    if (Phase==1 && Wet && FVector::Dist2D(Here,Water)<650.)
    {
        Phase=2;
        Entered=Now;
        UE_LOG(LogTemp,Display,TEXT("SWIM_NET edge role=%s wet=1 clock=%.3f"),*Role,Runner.Clock());
    }
    if (!Server)
    {
        auto* PC=Owner ? Runner.GetController() : Viewer->GetController();
        if (PC) PC->SetControlRotation(Owner ? FRotator(-14,0,0) : (Here-Viewer->GetActorLocation()).Rotation());
    }
    if (Phase==2)
    {
        const double Age=Now-Entered;
        if (Wet && Owner && Age>1. && Age<4.) Runner.AddMovementInput(FVector::ForwardVector);
        if (Wet && Age>.8)
        {
            Worst=FMath::Max(Worst,FMath::Abs(Here.Z-Water.Z));
            const double Speed=Runner.GetVelocity().Size2D();
            // The replicated holster flag can precede a teleport correction by one client tick.
            // Check authority throughout and the actual rendered prop on every wet client frame.
            static bool PendingExit=false;
            const bool Stowed=(!Runner.HasAuthority() || Runner.bHolstered) &&
                (Server || !WeaponVisible) && !PendingExit;
            PendingExit=!Runner.bHolstered;
            if (!Stowed || Speed>PryorsSwim::Speed+2.)
                UE_LOG(LogTemp,Display,TEXT("SWIM_CITY mismatch %s age=%.3f holstered=%d visible=%d speed=%.2f"),*Role,Age,Runner.bHolstered,WeaponVisible,Speed);
            Valid&=Stowed && Speed<=PryorsSwim::Speed+2.;
            if (Speed>120.)
            {
                const double Wrist=Body->GetSocketLocation(TEXT("hand_r")).Z-Here.Z;
                Bottom=FMath::Min(Bottom,Wrist);
                Top=FMath::Max(Top,Wrist);
                if (!Moving && Age>2.) { Moving=true; Shot(TEXT("stroke")); }
            }
            if (!Rest && Speed<3. && Age>5.) { Rest=true; Shot(TEXT("idle")); }
        }
        if (Wet && Runner.HasAuthority() && Age>7.)
        {
            Put(Runner,Dry+FVector(0,0,10));
            if (Viewer) Put(*Viewer,OtherDry+FVector(0,0,10));
        }
        if (!Wet)
        {
            Left=Now;
            Phase=3;
            UE_LOG(LogTemp,Display,TEXT("SWIM_NET edge role=%s wet=0 clock=%.3f"),*Role,Runner.Clock());
        }
    }
    if (Phase==3 && Now-Left>1.5)
    {
        Phase=4;
        Shot(TEXT("land"));
        UE_LOG(LogTemp,Display,TEXT("SWIM_CITY land %s wet=%d grounded=%d position=%s"),
            *Role,Wet,Runner.GetCharacterMovement()->IsMovingOnGround(),*Here.ToString());
        Valid&=!Wet && Moving && Rest && Worst<1.2 && (Server || Top-Bottom>4.) && Runner.GetCharacterMovement()->IsMovingOnGround();
        UE_LOG(LogTemp,Display,TEXT("SWIM_NET %s role=%s moving=%d rest=%d height_error=%.2f wrist_span=%.2f"),
            Valid ? TEXT("PASS") : TEXT("FAIL"),*Role,Moving,Rest,Worst,Server ? 0. : Top-Bottom);
    }
    else if (Now-Began>28.)
    {
        UE_LOG(LogTemp,Error,TEXT("SWIM_NET FAIL role=%s phase=%d position=%s"),*Role,Phase,*Here.ToString());
        Phase=4;
    }
}

// Local, dedicated TestZone. The peers share only a readiness file and the position
// of the collision deck. All movement and hand state travel through normal replication.
void TickSwimNet(APryorsCharacter& Runner)
{
    static bool Done=false;
    if (Done || Runner.IsBot()) return;
    auto* World=Runner.GetWorld();
    const bool Server=World->GetNetMode()==NM_DedicatedServer;
    static const FString Folder=[]
    {
        FString File;
        FParse::Value(FCommandLine::Get(),TEXT("abslog="),File);
        FPaths::NormalizeFilename(File);
        return FPaths::GetPath(File);
    }();
    if (!FPaths::GetCleanFilename(Folder).StartsWith(TEXT("swim-net-"))) return;
    if (FParse::Param(FCommandLine::Get(),TEXT("SwimCity")))
    {
        SwimCity(Runner,Folder,Runner.WearsRaven(),Runner.OuterProp && Runner.OuterProp->IsVisible());
        return;
    }
    if ((!Server && World->GetNetMode()!=NM_Client) || !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
    const auto* State=Runner.GetPlayerState<APryorsPlayerState>();
    if (!State || State->GetPlayerName()!=TEXT("SwimA")) return;
    const bool Owner=!Server && Runner.IsLocallyControlled();
    const TCHAR* Role=Server ? TEXT("server") : Owner ? TEXT("owner") : TEXT("observer");
    const FVector Origin(-180,-11500,5094);
    static TWeakObjectPtr<UBoxComponent> Deck;
    if (!Deck.IsValid())
    {
        auto* Box=NewObject<UBoxComponent>(World->GetWorldSettings(),TEXT("SwimNetDeck"));
        Box->SetNetAddressable();
        Box->SetMobility(EComponentMobility::Static);
        Box->InitBoxExtent(FVector(1600,1200,20));
        Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Box->SetCollisionResponseToAllChannels(ECR_Block);
        Box->SetWorldLocation(Origin-FVector(0,0,114));
        Box->RegisterComponent();
        Deck=Box;
    }
    APryorsCharacter* Viewer=nullptr;
    for (TActorIterator<APryorsCharacter> It(World);It;++It)
        if (const auto* Other=It->GetPlayerState<APryorsPlayerState>(); Other && Other->GetPlayerName()==TEXT("SwimB"))
        {
            Viewer=*It;
            break;
        }
    if (!Viewer || (Server && (!Runner.GetController() || !Viewer->GetController()))) return;
    const double Now=World->GetTimeSeconds();
    const FVector Watch=Origin+FVector(80,-370,0);
    static double Joined=Now;
    static bool Placed=false;
    if (Server && !Placed)
    {
        if (Now-Joined<3.) return;
        for (auto* Player:{&Runner,Viewer})
        {
            Player->GetCharacterMovement()->StopMovementImmediately();
            Player->SetActorLocationAndRotation(Player==Viewer ? Watch : Origin,FRotator::ZeroRotator,
                false,nullptr,ETeleportType::TeleportPhysics);
            Player->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
            Player->bHolstered=Player==Viewer;
            Player->ForceNetUpdate();
        }
        Placed=true;
        UE_LOG(LogTemp,Display,TEXT("SWIM_NET placed"));
        return;
    }
    const FVector Here=Runner.GetActorLocation();
    if (!Server)
    {
        auto* PC=Owner ? Runner.GetController() : Viewer->GetController();
        if (!PC) return;
        PC->SetControlRotation(Owner ? FRotator(-12,0,0) : (Here-Watch-FVector(0,0,85)).Rotation());
    }
    static double Start=-1.,Entered=-1.,Turn=-1.,Back=-1.;
    static int32 Ammo=0,Design=0,Moving=0,Rest=0,Changes=0;
    static bool WasWet=false,Valid=true,Checked=false;
    static double Low=1000.,High=-1000.,WorstZ=0.;
    const auto* Mesh=CastChecked<UPryorsBodyMesh>(Runner.GetMesh());
    const bool Weapon=!Server && Runner.OuterProp && Runner.OuterProp->IsVisible() && Runner.OuterProp->GetStaticMesh();
    if (Start<0.)
    {
        if (FVector::Dist(Here,Origin)>4. || FVector::Dist(Viewer->GetActorLocation(),Watch)>4. ||
            Runner.bHolstered || (!Server && !Weapon)) return;
        const FString Ready=Folder/TEXT("observer-ready");
        if (!Server && !Owner) FFileHelper::SaveStringToFile(TEXT("ready"),*Ready);
        if (Owner && !FPaths::FileExists(Ready)) return;
        Start=Now;
        Ammo=Runner.Ammo();
        Design=Runner.DesignIndex();
        UE_LOG(LogTemp,Display,TEXT("SWIM_NET ready role=%s design=%d"),Role,Design);
    }
    const bool Wet=Runner.Swimming();
    if (Wet!=WasWet)
    {
        ++Changes;
        WasWet=Wet;
        if (Wet) Entered=Now;
        else Back=Now;
        UE_LOG(LogTemp,Display,TEXT("SWIM_NET edge role=%s wet=%d x=%.2f z=%.2f clock=%.3f"),Role,int(Wet),Here.X,Here.Z,Runner.Clock());
    }
    if (Owner && Now-Start>1.5)
    {
        if (Turn<0. && Here.X>350.) Turn=Now;
        if (Turn<0.) Runner.AddMovementInput(FVector::ForwardVector);
        else if (Now-Turn>2.3 && Here.X>-160.) Runner.AddMovementInput(-FVector::ForwardVector);
        if (Wet && Now-Entered>1. && !Checked)
        {
            Checked=true;
            Runner.StartFire();
            Runner.StartAim();
            Runner.ServerViewAttempt(FRotator::ZeroRotator,0,127);
            Runner.ServerSwap();
            Runner.ServerReload();
            Runner.ServerUtility(1);
        }
    }
    const double Speed=Runner.GetVelocity().Size2D();
    if (Wet && Now-Entered>.75)
    {
        WorstZ=FMath::Max(WorstZ,FMath::Abs(Here.Z-(5180.-PryorsSwim::CentreDepth)));
        Valid&=Runner.bHolstered && !Runner.Utility && !Runner.ReloadUntil && !Weapon && Speed<=PryorsSwim::Speed+1. &&
            Runner.DesignIndex()==Design && (!Owner || Runner.Aim<.01f);
        if (Speed>130. && Here.X>65.)
        {
            if (!Server)
            {
                const double Wrist=Mesh->GetSocketLocation(TEXT("hand_r")).Z-Here.Z;
                Low=FMath::Min(Low,Wrist);
                High=FMath::Max(High,Wrist);
                if (!Moving) FScreenshotRequest::RequestScreenshot(Folder/(FString(Role)+TEXT("-stroke.png")),false,false);
            }
            ++Moving;
        }
        if (Speed<2. && Here.X>300.)
        {
            if (!Server && Rest==8) FScreenshotRequest::RequestScreenshot(Folder/(FString(Role)+TEXT("-idle.png")),false,false);
            ++Rest;
        }
    }
    if (Back>=0. && Now-Back>1.5 && Here.X<-100. && !Wet && Speed<2.)
    {
        Done=true;
        Valid&=Changes==2 && !Runner.bHolstered && Runner.DesignIndex()==Design && Moving>=8 && Rest>=5 &&
            WorstZ<1.2 && FMath::Abs(Here.Z-Origin.Z)<4. && (Server || (Weapon && High-Low>4.)) &&
            ((!Server && !Owner) || Runner.Ammo()==Ammo) && (!Owner || Checked);
        if (!Server) FScreenshotRequest::RequestScreenshot(Folder/(FString(Role)+TEXT("-land.png")),false,false);
        UE_LOG(LogTemp,Display,TEXT("SWIM_NET %s role=%s changes=%d moving=%d rest=%d height_error=%.2f wrist_span=%.2f"),
            Valid ? TEXT("PASS") : TEXT("FAIL"),Role,Changes,Moving,Rest,WorstZ,Server ? 0. : High-Low);
    }
    else if (Now-Start>35.)
    {
        Done=true;
        UE_LOG(LogTemp,Error,TEXT("SWIM_NET FAIL role=%s timeout at %s"),Role,*Here.ToString());
    }
}
#endif
