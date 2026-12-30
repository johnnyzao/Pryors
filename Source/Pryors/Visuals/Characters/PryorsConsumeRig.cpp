#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsConsume.h"
#include "PryorsPlateMotion.h"
#include "PryorsTradeRules.h"
#include "PryorsBodyMesh.h"
#include "PryorsSnortClip.h"
#include "PryorsMonstro.h"
#include "PryorsMedkit.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Components/CapsuleComponent.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectHash.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsSyringe.inl"

namespace
{
    UStaticMeshComponent* MakeSupply(APryorsCharacter* Owner,USceneComponent* Hand,const TCHAR* Name)
    {
        auto* Part=NewObject<UStaticMeshComponent>(Owner,Name);
        Part->SetupAttachment(Hand,TEXT("HandGrip_R"));
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Part->RegisterComponent();
        return Part;
    }

    // The existing replicated repair timer owns both props. Place the closed case
    // once per use, independently of the hand, so turning does not drag it around.
    void RepairCase(APryorsCharacter& Runner, bool Active)
    {
        static const FName Name(TEXT("RepairKitCase"));
        auto* Case=FindObjectFast<UStaticMeshComponent>(&Runner,Name);
        if (!Active)
        {
            if (Case && Case->GetStaticMesh())
            {
                Case->SetVisibility(false);
                Case->SetStaticMesh(nullptr);
            }
            return;
        }
        if (Case && Case->GetStaticMesh()) return;
        UWorld* World=Runner.GetWorld();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(RepairKitGround),false,&Runner);
        const FVector Origin=Runner.GetActorLocation();
        const FVector Right=Runner.GetActorRightVector();
        const FVector Forward=Runner.GetActorForwardVector();
        for (const FVector& Offset : {Right*55.,-Right*55.,-Forward*52.})
        {
            const FVector At=Origin+Offset;
            FHitResult Hit;
            if (!World->LineTraceSingleByChannel(Hit,At,At-FVector(0,0,165),ECC_Visibility,Query) ||
                Hit.ImpactNormal.Z<.85 || FMath::Abs(Hit.ImpactPoint.Z-(Origin.Z-Runner.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()))>22.) continue;
            const FVector Up=Hit.ImpactNormal;
            const FQuat Rotation=FRotationMatrix::MakeFromZY(Up,-Forward).ToQuat();
            if (World->OverlapBlockingTestByChannel(Hit.ImpactPoint+Up*9.,Rotation,ECC_Visibility,
                FCollisionShape::MakeBox(FVector(16.2,9.5,8.2)),Query)) continue;
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,
                TEXT("/Game/Pryors/Equipment/RepairKit/HD/SM_RepairKit_Case.SM_RepairKit_Case"));
            if (!Mesh) return;
            if (!Case)
            {
                Case=NewObject<UStaticMeshComponent>(&Runner,Name);
                Case->SetCanEverAffectNavigation(false);
                Case->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Case->SetGenerateOverlapEvents(false);
                Case->RegisterComponent();
            }
            Case->SetWorldLocationAndRotation(Hit.ImpactPoint,Rotation);
            Case->SetStaticMesh(Mesh);
            Case->SetVisibility(true);
            return;
        }
    }

    // Cocaine: the bag rides hand_r as recorded from the study, the pinch of powder sits in the
    // thumb's hollow on the back of the left hand. Both follow PryorsSnortClip's timeline.
    void PlaceInHand(UStaticMeshComponent* Part,const USkeletalMeshComponent& Body,FName Bone,const FTransform& InHand)
    {
        const FTransform Hand=Body.GetSocketTransform(Bone);
        const FTransform Socket=Body.GetSocketTransform(Part->GetAttachSocketName());
        const FVector Place=Hand.TransformPositionNoScale(InHand.GetLocation());
        const FQuat Turn=Hand.GetRotation()*InHand.GetRotation();
        Part->SetRelativeLocationAndRotation(Socket.InverseTransformPositionNoScale(Place),Socket.GetRotation().Inverse()*Turn);
    }

    void ShowPowder(APryorsCharacter* Owner,bool bShow,const FVector& InHand,bool bOwnerNoSee)
    {
        auto* Powder=FindObjectFast<UStaticMeshComponent>(Owner,TEXT("SupplyPowder"));
        if (!Powder && !bShow) return;
        if (!Powder)
        {
            Powder=NewObject<UStaticMeshComponent>(Owner,TEXT("SupplyPowder"));
            Powder->SetupAttachment(Owner->GetMesh(),TEXT("hand_l"));
            Powder->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Powder->SetGenerateOverlapEvents(false);
            Powder->SetCastShadow(false);
            Powder->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
            if (auto* Paint=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Cocaine/MI_Equip_powder.MI_Equip_powder")))
                Powder->SetMaterial(0,Paint);
            // A small heap of 1.1 x 1.1 x 0.6 cm.
            Powder->SetRelativeScale3D(FVector(.011,.011,.006));
            Powder->SetHiddenInGame(true);
            Powder->RegisterComponent();
        }
        if (bShow) Powder->SetRelativeLocation(InHand);
        if (Powder->bOwnerNoSee!=bOwnerNoSee) Powder->SetOwnerNoSee(bOwnerNoSee);
        if (Powder->bHiddenInGame==bShow) Powder->SetHiddenInGame(!bShow);
        if (Powder->IsVisible()!=bShow) Powder->SetVisibility(bShow);
    }
}

uint8 APryorsCharacter::SupplyInHand() const
{
    return Consuming;
}

bool APryorsCharacter::ShowConsumeGesture() const
{
    if (Out() || !SupplyInHand()) return false;
    // ADREX and ORVEX leave the weapon in the hand (PryorsDrink.cpp).
    if (PryorsTrade::TrialKit(SupplyInHand())) return false;
    // Knocked: only the legendary syringe, injected even while crawling.
    if (Downed() && SupplyInHand()!=PryorsTrade::Syringe) return false;
    const double Now=Clock();
    // Give attacks the hands without changing the replicated application timer.
    const double ShotAt=IsLocallyControlled() ? LastShotAt : RemoteAt;
    // The server cancels the plate and the medkit on a shot. The shooter drops the gesture ahead of the reply.
    if (IsLocallyControlled() && PryorsConsume::ShotCancels(Consuming) && ShotAt>ConsumeStart+.05 && Now-ShotAt<1.) return false;
    if (Consuming && PryorsConsume::GestureBeat(Consuming,ConsumeStart,ConsumeEnd,Now)!=PryorsConsume::EBeat::Hands) return false;
    return Now<ConsumeEnd && Now-ShotAt>PryorsConsume::ShotPause(Consuming);
}

void APryorsCharacter::UpdateConsume(bool bCarry)
{
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    // In a seat the hands stay on the wheel and hold nothing.
    const uint8 Item=!Ride && ShowConsumeGesture() ? SupplyInHand() : 0;
    const auto Gesture=PryorsConsume::For(Item);
    const bool bUsing=Gesture!=PryorsConsume::EGesture::None;
    if (Gesture==PryorsConsume::EGesture::Repair || DressedSupply==PryorsTrade::RepairKit)
        RepairCase(*this,Gesture==PryorsConsume::EGesture::Repair && !bRagdoll && OnFootNow());
    const bool bKit=Gesture==PryorsConsume::EGesture::Kit && !bRagdoll && OnFootNow();
    const bool bRibs=(bKit || bSupplyShown) && PryorsMedkit::Props(*this,bKit,
        bKit ? PryorsConsume::HandProgress(Consuming,ConsumeStart,ConsumeEnd,Clock()) : 0.);
    const bool bTablets=Gesture==PryorsConsume::EGesture::Eat && !bRagdoll && OnFootNow();
    const bool bToss=(bTablets || bSupplyShown) && PryorsMedkit::PillProps(*this,bTablets,
        bTablets ? PryorsConsume::HandProgress(Consuming,ConsumeStart,ConsumeEnd,Clock()) : 0.);
    if (!bUsing && !bSupplyShown)
    {
        // Parent visibility changes propagate to children when switching poses.
        if (BodySupply && BodySupply->IsVisible()) BodySupply->SetVisibility(false);
        ShowPowder(this,false,FVector::ZeroVector,false);
        return;
    }
    if (bUsing && !BodySupply) BodySupply=MakeSupply(this,GetMesh(),TEXT("SupplyBody"));
    if (!BodySupply) return;
    // A recursive visibility change on the body must never resurrect a spent item.
    if (!bUsing && DressedSupply)
    {
        BodySupply->SetStaticMesh(nullptr);
        DressedSupply=0;
    }
    if (bUsing && DressedSupply!=Item)
    {
        PryorsConsume::Dress(BodySupply,Item);
        DressedSupply=Item;
    }
    // Vests are put on with empty hands.
    const float Phase=!Consuming ? .35f : PryorsConsume::HandProgress(Consuming,ConsumeStart,ConsumeEnd,Clock());
    const bool bPlate=Gesture==PryorsConsume::EGesture::Plate;
    const bool bArcPlate=bPlate && PryorsConsume::PlateB();
    FTransform PlateCentre;
    bool bOnChest=false;
    const bool bPalm=bPlate && PryorsMedkit::PlateClip();
    const bool bPalmHeld=bPalm && PryorsMedkit::PlacePlate(*this,Phase,PlateCentre,bOnChest) && Phase<.81f;
    const bool bInject=Gesture==PryorsConsume::EGesture::Inject;
    // Cocaine follows the recorded clip: the bag is out from 0.6 to 1.3 s, the powder from 0.9 to 1.36 s.
    const bool bSnort=Gesture==PryorsConsume::EGesture::Snort && PryorsSnortClip::Seconds()>0.;
    const double SnortAt=Consuming ? PryorsSnortClip::Seconds()*Phase : .8;
    FTransform BagInHand;
    FVector PowderInHand;
    const bool bBag=bSnort && PryorsSnortClip::Bag(SnortAt,BagInHand);
    const bool bPowder=bSnort && Consuming && PryorsSnortClip::Powder(SnortAt,PowderInHand);
    const bool bEnergy=Gesture==PryorsConsume::EGesture::Energy;
    FTransform CanInHand;
    float TabAngle=0.f;
    const bool bCan=bEnergy && PryorsMonstro::Grip(CastChecked<UPryorsBodyMesh>(GetMesh())->bRavenHands,Phase,CanInHand,TabAngle);
    const bool bProp=(!bEnergy || bCan) && BodySupply->GetStaticMesh()!=nullptr && (!bPlate || (bPalm ? bPalmHeld : bArcPlate ? Phase>=.1f && Phase<.84f : PryorsConsume::PlateMotion(Phase).Held)) &&
        (!bInject || PryorsConsume::SyringeHeld(Phase)) && (!bSnort || bBag);
    // Follow the own-body hiding in tight corners, which only walks the components that existed at the time.
    if (BodySupply->bOwnerNoSee!=GetMesh()->bOwnerNoSee) BodySupply->SetOwnerNoSee(GetMesh()->bOwnerNoSee);
    BodySupply->SetVisibility(bUsing && bProp && !bRagdoll && !bRibs && !bToss);
    if (Gesture==PryorsConsume::EGesture::Repair && bUsing && bProp &&
        BodySupply->GetStaticMesh()->GetFName()==TEXT("SM_RepairKit"))
    {
        // Locate the cylinder OUTSIDE the palm, tangent to the closed fingers.
        // The tool and knuckles share one rigid frame even when turning or leaning.
        const USkeletalMeshComponent& Body=*GetMesh();
        const FVector Wrist=Body.GetSocketLocation(TEXT("hand_r"));
        const FVector Knuckle=Body.GetSocketLocation(TEXT("middle_01_r"));
        const FVector Along=(Knuckle-Wrist).GetSafeNormal();
        const FVector Span=Body.GetSocketLocation(TEXT("index_01_r"))-Body.GetSocketLocation(TEXT("pinky_01_r"));
        const FVector Normal=(Along^Span).GetSafeNormal();
        // The little-finger knuckle sits about 14 mm closer to the wrist.
        const FVector Axis=((Along^Normal)-.2*Along).GetSafeNormal();
        const double Hold=Consuming ? PryorsConsume::HandBlend(Consuming,ConsumeStart,ConsumeEnd,Clock()) : 1.;
        // The driver is back in the pocket before the hand leaves for the weapon.
        BodySupply->SetVisibility(Hold>.72 && Phase<.955f && !Axis.IsNearlyZero() && !bRagdoll);
        if (!Axis.IsNearlyZero())
        {
            const FTransform Socket=Body.GetSocketTransform(BodySupply->GetAttachSocketName());
            const FVector Handle=Knuckle-2.1*Along+3.48*Normal;
            // The centre of the 11 cm handle is 6.5 cm behind the mesh origin.
            const FQuat ToolFrame=FRotationMatrix::MakeFromZX(Axis,Along).ToQuat();
            BodySupply->SetRelativeScale3D(FVector(.9375,.9375,1.));
            BodySupply->SetRelativeLocationAndRotation(Socket.InverseTransformPosition(Handle+6.5*Axis),
                Socket.GetRotation().Inverse()*ToolFrame);
        }
    }
    // On the chest the plate rides the spine, so the slap of the hand does not drag it for a frame.
    const FName PlateSocket=bPalmHeld && bOnChest ? TEXT("spine_05") : TEXT("HandGrip_R");
    if (BodySupply->GetAttachSocketName()!=PlateSocket)
        BodySupply->AttachToComponent(GetMesh(),FAttachmentTransformRules::KeepRelativeTransform,PlateSocket);
    if (bPalmHeld && bProp)
    {
        const FTransform Socket=GetMesh()->GetSocketTransform(PlateSocket);
        const FVector Middle=BodySupply->GetStaticMesh()->GetBoundingBox().GetCenter()*BodySupply->GetRelativeScale3D();
        const FVector Origin=PlateCentre.GetLocation()-PlateCentre.GetRotation().RotateVector(Middle);
        BodySupply->SetRelativeLocationAndRotation(Socket.InverseTransformPosition(Origin),
            Socket.GetRotation().Inverse()*PlateCentre.GetRotation());
    }
    if (bArcPlate && bProp)
    {
        // Start on the solved wrist, then hand the plate to the chest as it seats.
        const auto K=PryorsConsume::PlateArc(Phase);
        const auto& Body=*GetMesh();
        const FVector L=Body.GetSocketLocation(TEXT("upperarm_l")),R=Body.GetSocketLocation(TEXT("upperarm_r"));
        const FVector Up=GetActorUpVector();
        const FVector Left=FVector::VectorPlaneProject(L-R,Up).GetSafeNormal();
        const FVector Forward=(Up^Left).GetSafeNormal();
        const FVector Centre=(L+R)*.5;
        const double Align=FMath::SmoothStep(1.04,1.32,K.Time);
        const double Seat=FMath::SmoothStep(1.34,1.57,K.Time);
        const double Edge=FMath::SmoothStep(.83,1.04,K.Time)*(1.-FMath::SmoothStep(1.56,1.66,K.Time));
        const FVector Held=Body.GetSocketLocation(TEXT("hand_r"))+Left*(5.+3.3*Edge)-Forward*(K.Clearance+4.5)-Up*12.7;
        const FVector Pocket=Centre+Forward*12.+Up*FMath::Lerp(K.Up-12.7,-16.,Seat);
        const FVector Position=FMath::Lerp(Held,Pocket,Align);
        const FBox Bounds=BodySupply->GetStaticMesh()->GetBoundingBox();
        const FVector Size=Bounds.GetSize();
        const FQuat Facing=FRotationMatrix::MakeFromZX(Up,Size.X<Size.Y ? Forward : -Left).ToQuat();
        const FQuat Rotation=FQuat(Forward,FMath::DegreesToRadians(-K.Roll))*Facing;
        const FTransform Socket=Body.GetSocketTransform(BodySupply->GetAttachSocketName());
        const FVector Origin=Position-Rotation.RotateVector(Bounds.GetCenter()*BodySupply->GetComponentScale());
        BodySupply->SetRelativeLocationAndRotation(Socket.InverseTransformPosition(Origin),Socket.GetRotation().Inverse()*Rotation);
    }
    if (bInject || bSupplyShown) PryorsSyringe::Update(*this,*BodySupply,bInject && bUsing && bProp,Phase);
    if (bEnergy || bSupplyShown)
    {
        auto* Tab=FindObjectFast<UStaticMeshComponent>(this,TEXT("MonstroPullTab"));
        if (bCan && bProp)
        {
            PlaceInHand(BodySupply,*GetMesh(),TEXT("hand_r"),CanInHand);
            if (!Tab)
            {
                Tab=NewObject<UStaticMeshComponent>(this,TEXT("MonstroPullTab"));
                Tab->SetupAttachment(BodySupply);
                Tab->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Tab->SetGenerateOverlapEvents(false);
                Tab->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Monstro/SM_MonstroTab.SM_MonstroTab")));
                Tab->RegisterComponent();
            }
            Tab->SetRelativeLocationAndRotation(FVector(0,0,16.4),FQuat(FVector::ForwardVector,FMath::DegreesToRadians(double(TabAngle))));
        }
        if (Tab)
        {
            const bool Visible=bCan && BodySupply->IsVisible();
            Tab->SetOwnerNoSee(GetMesh()->bOwnerNoSee);
            Tab->SetVisibility(Visible);
            Tab->SetHiddenInGame(!Visible);
        }
    }
    if (bBag && bUsing && bProp) PlaceInHand(BodySupply,*GetMesh(),TEXT("hand_r"),BagInHand);
    ShowPowder(this,bUsing && bPowder && !bRagdoll,PowderInHand,GetMesh()->bOwnerNoSee);
    if (bUsing)
    {
        // Arco takes the weapon to the sling in UpdateRig.
        const double ThrowAge=ThrowPoseAge();
        const bool Releasing=!Utility && !bCarry && ThrowAge>=0. && ThrowAge<.36;
        if ((!bArcPlate || bCarry || Utility || Releasing || !OuterProp->GetStaticMesh() || OuterProp->GetAttachSocketName()!=TEXT("HandGrip_R")) &&
            OuterProp->GetVisibleFlag()) OuterProp->SetVisibility(false,true);
    }
    else OuterProp->SetVisibility(!bCarry,true);
    bSupplyShown=bUsing;
}
