#include "PryorsHelicopter.h"
#include "PryorsCharacter.h"
#include "PryorsContact.h"
#include "PryorsImpactRules.h"
#include "PryorsArc.h"
#include "PryorsKeys.h"
#include "PryorsSfx.h"
#include "Components/AudioComponent.h"
#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "Misc/PackageName.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

namespace
{
    TAutoConsoleVariable<int32> FlightLayout(TEXT("Pryors.FlightLayout"),0,
        TEXT("0: assisted, 1: independent yaw and cyclic"));
    constexpr double CentreHeight=145;
    constexpr double MinSupportZ=.978; // about 12 degrees
    // Leave room under the cabin for the runners on uneven ground.
    const FVector CabinExtent(173,98,101);
}

APryorsHelicopter::APryorsHelicopter()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=false;
    auto* Hull=CreateDefaultSubobject<UBoxComponent>(TEXT("Hull"));
    SetRootComponent(Hull);
    Hull->SetBoxExtent(CabinExtent);
    Hull->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Body=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
    Body->SetupAttachment(Hull);
    Body->SetRelativeLocation(FVector(0,0,-CentreHeight));
    MainRotor=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MainRotor"));
    TailRotor=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TailRotor"));
    for (auto* Part : {Body.Get(),MainRotor.Get(),TailRotor.Get()})
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    MainRotor->SetupAttachment(Body);
    MainRotor->SetRelativeLocation(FVector(0,0,305));
    TailRotor->SetupAttachment(Body);
    TailRotor->SetRelativeLocation(FVector(-569.166667,-31,188.333333));
}

APryorsHelicopter* APryorsHelicopter::Create(UWorld& World,FVector Ground,float Heading)
{
    if (World.GetNetMode()!=NM_Standalone) return nullptr;
    auto* Cabin=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Helicopter/SM_Body.SM_Body"));
    auto* Main=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Helicopter/SM_MainRotor.SM_MainRotor"));
    auto* Tail=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Helicopter/SM_TailRotor.SM_TailRotor"));
    auto* BladePiece=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Helicopter/SM_BladePiece.SM_BladePiece"),nullptr,LOAD_NoWarn);
    auto* BrokenHub=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Helicopter/SM_RotorBroken.SM_RotorBroken"),nullptr,LOAD_NoWarn);
    if (!Cabin || !Main || !Tail) return nullptr;
    const FRotator Facing(0,Heading,0);
    if (World.OverlapBlockingTestByChannel(Ground+FVector(0,0,185),Facing.Quaternion(),
        ECC_WorldDynamic,FCollisionShape::MakeBox(FVector(655,445,175)))) return nullptr;
    FActorSpawnParameters Params;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding;
    auto* H=World.SpawnActor<APryorsHelicopter>(Ground+FVector(0,0,CentreHeight+2),Facing,Params);
    if (!H) return nullptr;
    H->Body->SetStaticMesh(Cabin);
    H->MainRotor->SetStaticMesh(Main);
    H->BladePiece=BladePiece;
    H->BrokenHub=BrokenHub;
    H->TailRotor->SetStaticMesh(Tail);
    H->Flight.Heading=Heading;
    H->Flight.Grounded=false;
    return H;
}

void APryorsHelicopter::Stand(const FVector& Ground,float Heading)
{
    if (Rider) return;
    SetActorLocationAndRotation(Ground+FVector(0,0,CentreHeight+2),FRotator(0,Heading,0),false,nullptr,ETeleportType::TeleportPhysics);
    Flight.Heading=Heading;
    Flight.Grounded=false;
}

bool APryorsHelicopter::Board(APryorsCharacter& Pilot)
{
    auto* PC=Cast<APlayerController>(Pilot.GetController());
    if (!PC || Rider || Flight.MainLost || !PryorsFlight::Settled(Flight) || !Pilot.OnFootNow() || Pilot.IsHidden() || !Pilot.GetActorEnableCollision() ||
        GetNetMode()!=NM_Standalone || !Pilot.GetCharacterMovement()->IsMovingOnGround()) return false;
    Rider=&Pilot;
    Pilot.GetCharacterMovement()->StopMovementImmediately();
    Pilot.GetCharacterMovement()->DisableMovement();
    Pilot.SetActorEnableCollision(false);
    Pilot.SetActorHiddenInGame(true);
    Pilot.AttachToActor(this,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
    PC->Possess(this);
    if (PryorsSfx::CanPlay(GetWorld()) && !FindComponentByClass<UAudioComponent>() &&
        FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Audio/HelicopterRotor")))
    {
        if (auto* Wave=LoadObject<USoundWave>(nullptr,TEXT("/Game/Pryors/Audio/HelicopterRotor.HelicopterRotor")))
        {
            PryorsSfx::Route(Wave);
            auto* Loop=NewObject<UAudioComponent>(this);
            Loop->bAutoActivate=false;
            Loop->bAutoDestroy=true;
            Loop->SetupAttachment(RootComponent);
            Loop->SetRelativeLocation(FVector(0,0,145));
            Loop->SetSound(Wave);
            Loop->AttenuationSettings=PryorsSfx::Direction();
            Loop->SetVolumeMultiplier(.01f);
            Loop->SetPitchMultiplier(.45f);
            Loop->RegisterComponent();
            Loop->Play();
        }
    }
    BoardingTime=.5f;
    Orbit=0;
    Elevation=-14;
    return true;
}

void APryorsHelicopter::Disembark(bool Forced)
{
    if (!IsValid(Rider)) return;
    if (!Forced && !CanLeave()) return;
    auto* PC=Cast<APlayerController>(GetController());
    const auto* Capsule=Rider->GetCapsuleComponent();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(FlightExit),false,this);
    Query.AddIgnoredActor(Rider);
    FVector Exit=GetActorLocation()+FVector(0,0,300);
    bool Clear=false;
    for (double Side : {-1.,1.})
    {
        const FVector At=GetActorLocation()+GetActorRightVector()*(Side*195);
        FHitResult Hit;
        if (!GetWorld()->LineTraceSingleByChannel(Hit,At,At-FVector(0,0,215),ECC_Pawn,Query)
            || Hit.ImpactNormal.Z<.75) continue;
        const FVector Spot=Hit.ImpactPoint+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+3);
        if (GetWorld()->OverlapBlockingTestByChannel(Spot,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Query)) continue;
        Exit=Spot;
        Clear=true;
        break;
    }
    if (!Clear && !Forced && !Flight.Down) return;
    auto* Pilot=Rider.Get();
    Rider=nullptr;
    Pilot->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
    Pilot->SetActorLocationAndRotation(Exit,GetActorRotation());
    Pilot->SetActorHiddenInGame(false);
    Pilot->SetActorEnableCollision(true);
    Pilot->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    if (PC) PC->Possess(Pilot);
    BoardingTime=.5f;
}

void APryorsHelicopter::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Reason==EEndPlayReason::Destroyed) Disembark(true);
    Super::EndPlay(Reason);
}

void APryorsHelicopter::Injure(double ClosingSpeed)
{
    if (IsValid(Rider)) Hurt+=PryorsImpact::Cockpit(ClosingSpeed*100);
}

void APryorsHelicopter::HurtPilot()
{
    if (!IsValid(Rider)) Hurt=0;
    if (Hurt<=0) return;
    auto* Pilot=Rider.Get();
    const int32 Health=Pilot->EffectiveHealth();
    const bool bFatal=Hurt>=Health;
    // Nobody drops out of the cabin in mid air. The last point goes on the ground.
    const int32 Loss=bFatal && !Flight.Down ? Health-1 : Hurt;
    Hurt-=Loss;
    if (Loss<=0) return;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_FLIGHT_HURT loss=%d health=%d down=%d"),Loss,Health,Flight.Down);
    if (bFatal && Flight.Down)
    {
        Hurt=0;
        Disembark(true);
    }
    Pilot->ApplyImpactLoss(Loss);
}

bool APryorsHelicopter::CanLeave() const
{
    // A wreck may rest on its belly or on uneven ground. Never trap the pilot in it.
    return PryorsFlight::Settled(Flight) ||
        (Flight.Down && std::hypot(Flight.Vx,Flight.Vy)<1.5 && std::abs(Flight.Vz)<1);
}

FRotator APryorsHelicopter::BodyAttitude() const
{
    // Blend out cyclic tilt as the runners approach the surface. Keep yaw
    // separate so the existing chase camera and the player's controls stay level.
    const FVector Local=GetActorQuat().UnrotateVector(SupportNormal);
    const double Weight=FMath::Clamp(1.-Clearance/2.,0.,1.);
    const double Pitch=FMath::RadiansToDegrees(std::atan2(-Local.X,Local.Z));
    const double Roll=FMath::RadiansToDegrees(std::asin(FMath::Clamp(Local.Y,-1.,1.)));
    if (Flight.Down) return FRotator(Pitch*Weight-Flight.NoseDown,0,Roll*Weight+Flight.Bank);
    return FRotator(FMath::Lerp(-Flight.NoseDown,Pitch,Weight),0,FMath::Lerp(Flight.Bank,Roll,Weight));
}

void APryorsHelicopter::ResolveSkids(double Step,const FCollisionQueryParams& Query)
{
    // Sample the four strut mounts. Project each contact plane to the mast to
    // distinguish a continuous incline from the edge of a roof or a step.
    const FVector Centre=GetActorLocation();
    const FVector Feet=Centre-FVector(0,0,CentreHeight);
    const FVector Forward=GetActorForwardVector(), Right=GetActorRightVector();
    struct FFoot { double Height=-1000; FVector Arm{}, Normal{}; };
    FFoot Pads[4];
    int32 Index=0;
    double Highest=-1000;
    for (double X : {-109.,155.})
    for (double Y : {-118.33,118.33})
    {
        FFoot& Pad=Pads[Index++];
        Pad.Arm=Forward*X+Right*Y;
        const FVector At=Feet+Pad.Arm;
        FHitResult Hit;
        if (!GetWorld()->LineTraceSingleByChannel(Hit,At+FVector(0,0,50),At-FVector(0,0,650),ECC_WorldDynamic,Query)
            || Hit.bStartPenetrating || Hit.ImpactNormal.Z<.7) continue;
        Pad.Normal=Hit.ImpactNormal;
        const double Ground=Hit.ImpactPoint.Z-Feet.Z;
        Pad.Height=Ground+FVector::DotProduct(Pad.Arm,Pad.Normal)/Pad.Normal.Z;
        // Steep surfaces are slides, not landing pads.
        if (Pad.Normal.Z<MinSupportZ) Pad.Height=Ground;
        Highest=FMath::Max(Highest,Pad.Height);
    }

    FVector Normal=FVector::ZeroVector, Missing=FVector::ZeroVector;
    int32 Count=0;
    for (const FFoot& Pad : Pads)
    {
        if (Pad.Height<-650 || Highest-Pad.Height>8)
        {
            Missing+=Pad.Arm.GetSafeNormal();
            continue;
        }
        Normal+=Pad.Normal;
        ++Count;
    }
    Normal=Normal.GetSafeNormal();
    const bool Stable=Count==4 && Normal.Z>=MinSupportZ;
    SupportNormal=Stable ? Normal : FVector::UpVector;
    // Highest is relative to the level runner datum. On an incline the
    // vertical mast height must increase to keep normal separation constant.
    const double SurfaceZ=Feet.Z+Highest;
    const double RestZ=SurfaceZ+CentreHeight/SupportNormal.Z;
    Clearance=(Centre.Z-RestZ)*.01;
    const double Vertical=Flight.Vz+(Flight.Vx*SupportNormal.X+Flight.Vy*SupportNormal.Y)/SupportNormal.Z;
    // Let the supports take the load before a conservative sweep can stop
    // a descending aircraft just above the plane. Never snap during liftoff.
    const double Capture=Flight.Grounded ? .09 : (Stable && !Flight.Rebounding ? .005 : 0.);
    if (!Count || Clearance>Capture || (!Flight.Grounded && (Flight.Vz>0 || Vertical>.01)))
    {
        Flight.Grounded=false;
        return;
    }

    // Only settle after a successful correction. Never teleport through a
    // ceiling or up a large step just because one skid touched its edge.
    // A fall can cross the surface by a whole substep of travel.
    if (Clearance<-(Flight.Down ? .5 : .16)-FMath::Max(0.,-Flight.Vz)*Step)
    {
        Flight.Grounded=false;
        return;
    }
    const FVector Contact(Centre.X,Centre.Y,RestZ);
    if (FMath::Abs(Clearance)>.0005) SetActorLocation(Contact,true);
    Clearance=(GetActorLocation().Z-Contact.Z)*.01;
    if (Stable && FMath::Abs(Clearance)<.005)
    {
        if (!Flight.Grounded)
        {
            const double Sink=-Vertical*SupportNormal.Z;
            if (Sink>3 && Sink>KnockSpeed)
            {
                KnockSpeed=Sink;
                Knock=FHitResult();
                Knock.ImpactPoint=Contact-FVector(0,0,CentreHeight);
                Knock.ImpactNormal=SupportNormal;
            }
            Injure(Sink);
            PryorsFlight::TouchDown(Flight,Sink);
        }
        return;
    }
    if (Flight.Down)
    {
        // The wreck lies where it fell.
        Flight.Grounded=true;
        Flight.Vz=0;
        return;
    }

    // A single rail cannot hold the aircraft level. Slip toward the unsupported
    // side while retaining pilot control, and never permit an exit here.
    Flight.Grounded=false;
    Flight.Rebounding=false;
    Flight.Vz=FMath::Max(0.,Flight.Vz);
    const FVector Slip=(Missing.IsNearlyZero() ? FVector(Normal.X,Normal.Y,0) : Missing).GetSafeNormal();
    Flight.Vx+=Slip.X*3.2*Step;
    Flight.Vy+=Slip.Y*3.2*Step;
}

void APryorsHelicopter::MoveFlight(PryorsFlight::Controls Command,double Step)
{
    const FQuat Previous=GetActorQuat();
    PryorsFlight::Advance(Flight,Command,IsValid(Rider),Step,{},Clearance);
    FCollisionQueryParams Query(SCENE_QUERY_STAT(FlightContact),false,this);
    if (Rider) Query.AddIgnoredActor(Rider);
    FQuat TargetTilt=BodyAttitude().Quaternion();
    double Remaining=Step;
    // Spend the unused part of the substep sliding or rebounding. Limit the
    // contact count for corners and initial overlaps.
    for (int32 Pass=0;Pass<3 && Remaining>1.e-6;++Pass)
    {
        const FVector Start=GetActorLocation();
        const FQuat Facing=FRotator(0,Flight.Heading,0).Quaternion();
        const FVector Delta=FVector(Flight.Vx,Flight.Vy,Flight.Vz)*(100*Remaining);
        const FQuat From=GetActorQuat()*AppliedTilt, To=Facing*TargetTilt;
        const bool Turning=!From.Equals(To,1.e-7);
        if (Delta.IsNearlyZero() && !Turning) break;

        FHitResult First;
        enum class EPart { Airframe, Runner, Tail, Disc };
        EPart Struck=EPart::Airframe;
        auto Sweep=[&](FVector Offset,const FQuat& Local,const FCollisionShape& Shape,EPart Part=EPart::Airframe)
        {
            const FVector A=Start+From.RotateVector(Offset);
            const FVector B=Start+Delta+To.RotateVector(Offset);
            FHitResult Contact;
            if (!GetWorld()->SweepSingleByChannel(Contact,A,B,To*Local,ECC_WorldDynamic,Shape,Query)
                || Contact.Time>=First.Time || (Part==EPart::Runner && Contact.Normal.Z>.7)) return;
            // A sweep uses a fixed orientation. If the proposed rotation alone
            // puts the shape inside an obstacle, keep the last clear attitude.
            const bool RotatedInto=Turning && Contact.bStartPenetrating &&
                !GetWorld()->OverlapBlockingTestByChannel(A,From*Local,ECC_WorldDynamic,Shape,Query);
            if (!RotatedInto && FVector::DotProduct(B-A,Contact.Normal)>=-1.e-6) return;
            First=Contact;
            Struck=Part;
        };
        // Include pitch and roll in the travel of offset parts. Keep the rail
        // sweeps slightly above the soles so only the support probes carry load.
        const FQuat Along(FVector::RightVector,UE_HALF_PI);
        Sweep(FVector(155,0,-12),FQuat::Identity,FCollisionShape::MakeSphere(88));
        Sweep(FVector(-365,0,27),Along,FCollisionShape::MakeCapsule(35,207));
        Sweep(FVector(-569,-31,43),FQuat::Identity,FCollisionShape::MakeSphere(83),EPart::Tail);
        for (double Side : {-118.33,118.33})
            Sweep(FVector(25,Side,-134),Along,FCollisionShape::MakeCapsule(6,175),EPart::Runner);
        if (Flight.Rotor>.15 && !Flight.MainLost)
        {
            // The 4.033 m blades droop by 21 cm at the tips. Six crossed
            // strips cover the disc with at most 15 cm of radial overhang.
            for (int32 I=0;I<6;++I)
                Sweep(FVector(0,0,150),FQuat(FVector::UpVector,I*UE_PI/6.),
                    FCollisionShape::MakeBox(FVector(404,105,14)),EPart::Disc);
        }
        FHitResult Cabin;
        const FQuat Allowed=FQuat::Slerp(GetActorQuat(),Facing,First.Time);
        SetActorLocationAndRotation(Start+Delta*First.Time,Allowed,true,&Cabin);
        if (Cabin.bBlockingHit)
        {
            Cabin.Time*=First.Time;
            First=Cabin;
            Struck=EPart::Airframe;
        }
        AppliedTilt=FQuat::Slerp(AppliedTilt,TargetTilt,First.Time);
        if (!First.bBlockingHit) break;
        const double Closing=-(Flight.Vx*First.Normal.X+Flight.Vy*First.Normal.Y+Flight.Vz*First.Normal.Z);
        const bool Blades=Struck==EPart::Disc || (Struck==EPart::Tail && Flight.Rotor>.15 && !Flight.TailLost);
        if (Blades || Closing>.8)
        {
            // Spinning blades hit hard even when the aircraft barely moves.
            const double Loud=Blades ? FMath::Max(8.,Closing) : Closing;
            if (Loud>KnockSpeed) { KnockSpeed=Loud; Knock=First; }
        }
        if (Struck==EPart::Disc)
        {
            PryorsFlight::StrikeDisc(Flight,First.Normal.X,First.Normal.Y,First.Normal.Z);
            Remaining*=1.-First.Time;
            continue;
        }
        Injure(Closing);
        if (Blades) PryorsFlight::BreakTail(Flight);
        TargetTilt=AppliedTilt;
        const FVector N=First.Normal, Arm=(First.ImpactPoint-GetActorLocation())*.01;
        if (!Previous.Equals(Facing,1.e-6) && Pass==0)
        {
            Flight.Heading=GetActorRotation().Yaw;
            Flight.YawRate*=-.18;
        }
        PryorsFlight::Strike(Flight,N.X,N.Y,N.Z,Arm.X,Arm.Y);
        Remaining*=1.-First.Time;
    }
    SupportCheck-=Step;
    if (SupportCheck<=0 || Rider || !Flight.Grounded || Flight.Rotor>0 ||
        Flight.Vx!=0 || Flight.Vy!=0 || Flight.YawRate!=0)
    {
        ResolveSkids(Step,Query);
        SupportCheck=.1;
    }
    Phase=FMath::Fmod(Phase+Flight.Rotor*1980*Step,360.);
}

void APryorsHelicopter::Throw(UStaticMesh* Mesh,const FTransform& At,const FVector& Velocity,const FVector& Axis,double Spin)
{
    if (!Mesh) return;
    auto* Part=NewObject<UStaticMeshComponent>(this);
    Part->SetStaticMesh(Mesh);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Part->SetupAttachment(RootComponent);
    Part->SetUsingAbsoluteLocation(true);
    Part->SetUsingAbsoluteRotation(true);
    Part->RegisterComponent();
    Part->SetWorldLocationAndRotation(At.GetLocation(),At.GetRotation());
    Pieces.Add(Part);
    auto& Move=Motion.AddDefaulted_GetRef();
    Move.Velocity=Velocity;
    Move.Axis=Axis.GetSafeNormal();
    Move.Spin=Spin;
}

void APryorsHelicopter::ShowDamage(float DeltaSeconds)
{
    const FVector Drift=FVector(Flight.Vx,Flight.Vy,Flight.Vz)*100;
    const bool Sounds=PryorsSfx::CanPlay(GetWorld());
    KnockQuiet-=DeltaSeconds;
    if (Flight.MainLost && !bMainShed)
    {
        bMainShed=true;
        const FTransform Hub=MainRotor->GetComponentTransform();
        for (int32 I=0;I<3;++I)
        {
            // The authored blades start 0.18 radians from the nose.
            const FQuat Turn=Hub.GetRotation()*FRotator(0,-10.3-120*I,0).Quaternion();
            const FVector Out=Turn.GetForwardVector(), Along=Turn.GetRightVector();
            Throw(BladePiece,FTransform(Turn,Hub.GetLocation()+Out*260),
                Drift+Along*FMath::FRandRange(1300.,2400.)*(.3+.7*Flight.Rotor)+Out*FMath::FRandRange(300.,800.)
                    +FVector(0,0,FMath::FRandRange(100.,700.)),
                FVector::UpVector+FMath::VRand()*.45,FMath::FRandRange(500.,900.));
        }
        if (BrokenHub) MainRotor->SetStaticMesh(BrokenHub);
        else MainRotor->SetVisibility(false);
        if (Sounds)
            if (auto* Wreck=PryorsSfx::Load(TEXT("GT_Wreck")))
                UGameplayStatics::PlaySoundAtLocation(this,Wreck,Hub.GetLocation(),.5f,1.f,0.f,PryorsSfx::Fading(1500.f,15500.f,true));  // As far as the rotor.
    }
    if (Flight.TailLost && !bTailShed)
    {
        bTailShed=true;
        Throw(TailRotor->GetStaticMesh(),TailRotor->GetComponentTransform(),
            Drift-GetActorRightVector()*600+FVector(0,0,350),GetActorRightVector()+FMath::VRand()*.4,1100);
        TailRotor->SetVisibility(false);
    }
    if (KnockSpeed>0)
    {
        if (KnockQuiet<=0 || KnockSpeed>8)
        {
            const float Strength=float(FMath::Clamp(KnockSpeed/12.,.12,1.));
            const uint8 Finish=PryorsContact::Look(Knock.GetComponent() ? PryorsContact::Surface(Knock) : uint8(PryorsContact::Stone));
            PryorsContact::ShowCar(GetWorld(),Knock.ImpactPoint,Knock.ImpactNormal,Finish,Strength);
            FPryorsArc::Emit(*this,EPryorsCue::Crash,Knock.ImpactPoint,4500.f);
            if (Sounds)
                if (auto* Crash=PryorsSfx::Load(TEXT("GT_Crash")))
                    UGameplayStatics::PlaySoundAtLocation(this,Crash,Knock.ImpactPoint,.16f+.36f*Strength,1.f,0.f,PryorsSfx::Fading(1500.f,4500.f));
            KnockQuiet=.3;
        }
        KnockSpeed=0;
    }
    Sag=FMath::FInterpTo(Sag,Flight.OnSide ? 33. : Flight.Down ? 18. : 0.,DeltaSeconds,9.);

    FCollisionQueryParams Query(SCENE_QUERY_STAT(FlightPieces),false,this);
    for (int32 I=Pieces.Num()-1;I>=0;--I)
    {
        auto& Move=Motion[I];
        auto* Part=Pieces[I].Get();
        Move.Age+=DeltaSeconds;
        if (!Part || Move.Age>25)
        {
            if (Part) Part->DestroyComponent();
            Pieces.RemoveAt(I);
            Motion.RemoveAt(I);
            continue;
        }
        if (Move.bRest) continue;
        Move.Velocity.Z-=981*DeltaSeconds;
        const FVector From=Part->GetComponentLocation();
        FVector To=From+Move.Velocity*DeltaSeconds;
        FQuat Turn=FQuat(Move.Axis,FMath::DegreesToRadians(Move.Spin*DeltaSeconds))*Part->GetComponentQuat();
        FHitResult Hit;
        if (GetWorld()->LineTraceSingleByChannel(Hit,From,To,ECC_WorldDynamic,Query))
        {
            To=Hit.ImpactPoint+Hit.ImpactNormal*6;
            Move.Velocity=FVector::VectorPlaneProject(Move.Velocity,Hit.ImpactNormal)*.55
                -Hit.ImpactNormal*FVector::DotProduct(Move.Velocity,Hit.ImpactNormal)*.28;
            Move.Spin*=.45;
            if (Hit.ImpactNormal.Z>.6 && Move.Velocity.SizeSquared()<FMath::Square(220.))
            {
                // Lie flat on the surface.
                Move.bRest=true;
                Turn=FRotationMatrix::MakeFromZX(Hit.ImpactNormal,Turn.GetForwardVector()).ToQuat();
            }
        }
        Part->SetWorldLocationAndRotation(To,Turn);
    }
}

void APryorsHelicopter::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    BoardingTime-=DeltaSeconds;
    auto* PC=GetWorld()->GetFirstPlayerController();
    using A=EPryorsAction;
    if (!PC) return;
    if (BoardingTime<=0 && !PC->bShowMouseCursor && PryorsKeys::Pressed(PC,A::Car))
    {
        if (Rider && GetController()==PC) Disembark(false);
        else if (auto* Pilot=Cast<APryorsCharacter>(PC->GetPawn()); Pilot && Flight.Grounded &&
            FVector::DistSquared(Pilot->GetActorLocation(),GetActorLocation())<FMath::Square(285.))
            Board(*Pilot);
    }
    PryorsFlight::Controls Command;
    if (Rider && PC==GetController() && !PC->bShowMouseCursor)
    {
        auto Held=[PC](A Action){return PryorsKeys::Down(PC,Action);};
        float X=0,Y=0;
        PC->GetInputMouseDelta(X,Y);
        const bool Classic=FlightLayout.GetValueOnGameThread()!=0;
        const bool Free=Held(A::Aim);
        const double Scale=1./FMath::Max(.001,DeltaSeconds*420.);
        Command=PryorsFlight::Read({Held(A::Forward),Held(A::Backward),Held(A::Left),Held(A::Right),
            Held(A::Jump),Held(A::Crouch),PC->IsInputKeyDown(EKeys::NumPadEight),PC->IsInputKeyDown(EKeys::NumPadFive),
            PC->IsInputKeyDown(EKeys::NumPadFour),PC->IsInputKeyDown(EKeys::NumPadSix),Free,X*Scale,Y*Scale},Classic);
        Orbit=Free ? FRotator::NormalizeAxis(Orbit+X*.18) : Orbit*std::exp(-5.*DeltaSeconds);
        if (Free || !Classic) Elevation=FMath::Clamp(Elevation+Y*.15,-70.,25.);
    }
    const double Dt=FMath::Clamp(double(DeltaSeconds),0.,.1);
    const int32 Steps=FMath::Max(1,FMath::CeilToInt(Dt*120));
    for (int32 I=0;I<Steps;++I) MoveFlight(Command,Dt/Steps);
    const FQuat Attitude=AppliedTilt;
    Body->SetRelativeLocationAndRotation(Attitude.RotateVector(FVector(0,0,-CentreHeight-100*Flight.Compression))-FVector(0,0,Sag),Attitude);
    MainRotor->SetRelativeRotation(FRotator(0,Phase,0));
    TailRotor->SetRelativeRotation(FRotator(Phase*5,0,0));
    ShowDamage(DeltaSeconds);
    HurtPilot();
    if (auto* Loop=FindComponentByClass<UAudioComponent>())
    {
        if (!Rider && Flight.Rotor<=0) Loop->Stop();
        else
        {
            const auto* Camera=PC->PlayerCameraManager.Get();
            const double Distance=Camera ? FVector::Dist(Camera->GetCameraLocation(),GetActorLocation()) : 0.;
            const double Falloff=FMath::Clamp((15500.-Distance)/14000.,0.,1.);
            Loop->SetVolumeMultiplier(float(.18*Flight.Rotor*Flight.Rotor*Falloff*Falloff));
            Loop->SetPitchMultiplier(float(.45+.55*Flight.Rotor));
            PryorsSfx::SetInside(Loop,IsValid(Rider) && PC==GetController());
        }
    }
}

void APryorsHelicopter::CalcCamera(float DeltaTime,FMinimalViewInfo& View)
{
    View.FOV=94;
    View.Rotation=FRotator(Elevation,Flight.Heading+Orbit,0);
    const FVector Pivot=GetActorLocation()+FVector(0,0,115);
    const FVector End=Pivot-View.Rotation.Vector()*1090;
    FHitResult Hit;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(FlightCamera),false,this);
    View.Location=GetWorld()->SweepSingleByChannel(Hit,Pivot,End,FQuat::Identity,ECC_Camera,
        FCollisionShape::MakeSphere(16),Query) ? Hit.Location : End;
}
