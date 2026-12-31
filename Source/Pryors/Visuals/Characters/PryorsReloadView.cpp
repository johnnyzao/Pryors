#include "PryorsReloadView.h"
#include "PryorsCylinderReload.h"
#include "PryorsPullReload.h"
#include "PryorsZingut.h"
#include "PryorsWeaponLevels.h"
#include "PryorsGetaway.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsTrialFit.h"
#include "PryorsFpsRules.h"
#include "PryorsBodyMesh.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInterface.h"

namespace
{
    constexpr int32 MK4A=0, PX9S=1, AWX=PryorsBolt::Design, MX7=5, GR12=PryorsDrum::Design, VX9=7, DesertHawk=8;
    constexpr double ExchangeRelease=.23, MX7Return=.38, ExchangeSeat=.71;
    const FVector MX7Pull(4.5,-11.,-.6);
    const FVector MX7ReturnFrom(7.,-13.,-2.8);

    UStaticMeshComponent* Layer(UStaticMeshComponent& Model)
    {
        auto* Part=NewObject<UStaticMeshComponent>(Model.GetOwner());
        Part->SetupAttachment(&Model);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(false);
        Part->SetOnlyOwnerSee(Model.bOnlyOwnerSee);
        Part->SetOwnerNoSee(Model.bOwnerNoSee);
        Part->SetHiddenInGame(true);
        Part->RegisterComponent();
        return Part;
    }
    FTransform About(const FVector& Pivot,const FVector& Delta,const FRotator& Rotation)
    {
        return FTransform(Rotation,Pivot+Delta-Rotation.RotateVector(Pivot));
    }
}

namespace
{
    FTransform BoltPose(double Lift,double Pull)
    {
        return About(FVector(8.2,0,9.1),FVector(-9.*Pull,0,0),FRotator(FQuat(FVector::ForwardVector,FMath::DegreesToRadians(50.*Lift))));
    }
}

FTransform PryorsBolt::At(double Phase)
{
    const auto Ease=[Phase](double A,double B){ return FMath::SmoothStep(A,B,Phase); };
    const double Lift=Ease(.79,.83)-Ease(.92,.96), Pull=Ease(.82,.875)-Ease(.885,.93);
    return BoltPose(Lift,Pull);
}

PryorsBolt::FShot PryorsBolt::Shot(double Seconds,double Share)
{
    const auto Ease=[Seconds](double A,double B){ return FMath::SmoothStep(A,B,Seconds); };
    // Accelerates into the stop, where the sound is, instead of braking before it.
    const auto Hit=[Seconds](double A,double B)
    {
        const double X=FMath::Clamp((Seconds-A)/(B-A),0.,1.);
        return .5*X*X*(3.-2.*X)+.5*X*X;
    };
    FShot Out;
    Out.Lift=Share*(Ease(.56,.67)-Hit(.94,1.03));
    Out.Pull=Share*(Hit(.65,.79)-Hit(.82,.95));
    Out.Hand=Share*(Ease(.25,.545)-Ease(1.035,ShotEnd));
    Out.Open=Share*Ease(.20,.31)*(1.-Ease(1.09,ShotEnd));
    Out.Roll=Share*(2.4*Ease(.54,.66)-4.2*Ease(.66,1.02)+1.8*Ease(1.02,ShotEnd));
    Out.Pitch=Share*(1.1*Ease(.60,.79)-2.*Ease(.79,.95)+.9*Ease(.95,ShotEnd));
    Out.Lean=Share*(Ease(.52,.76)-Ease(.84,1.04));
    return Out;
}

FTransform PryorsBolt::FShot::Lever() const { return BoltPose(Lift,Pull); }

FTransform PryorsMag::Well(double Phase)
{
    const bool bOut=Phase<.5*(AtPouch+Leave);
    const double Down=bOut ? FMath::SmoothStep(Grab,Release+.02,Phase) : 1.-FMath::SmoothStep(AtWell-.03,Seated,Phase);
    // Upright through the well. It only tips once it is clear.
    const double Tip=FMath::SmoothStep(.4,1.,Down);
    return FTransform(FRotator((bOut ? -8. : 7.)*Tip,0.,0.),Centre+FVector(0.,0.,-9.*Down));
}

double PryorsMag::Pouch(double Phase)
{
    return FMath::SmoothStep(Release-.03,AtPouch,Phase)-FMath::SmoothStep(Leave,AtWell,Phase);
}

double PryorsMag::Hand(double Phase)
{
    return FMath::SmoothStep(.04,Grab,Phase)-FMath::SmoothStep(LetGo,Gone,Phase);
}

double PryorsBolt::Hand(double Phase,bool bFree)
{
    return FMath::SmoothStep(bFree ? PryorsMag::LetGo-.01 : .67,.79,Phase)-FMath::SmoothStep(.955,1.,Phase);
}

bool PryorsReload::Running(double Until,double Now,int32 Design)
{
    return Design!=PryorsTrialFit::R38 && Until>0. && Now<Until+(PryorsFps::LoadsByShell(Design) ? .05 : 0.);
}

FTransform PryorsPump::Gate(double Phase)
{
    // Nose up on the way in, level once the thumb pushes.
    const double Push=FMath::SmoothStep(AtGate,Seated,Phase)*(1.-FMath::SmoothStep(Seated,1.,Phase));
    return FTransform(FRotator(16.*(1.-Push),0.,0.),FVector(15.2+2.6*Push,0.,-4.6+.5*Push));
}

FTransform PryorsPump::Shell(double Phase)
{
    FTransform Out=Gate(FMath::Min(Phase,AtGate));
    const double Push=FMath::SmoothStep(AtGate,Seated,Phase);
    Out.SetLocation(FMath::Lerp(Out.GetLocation(),FVector(19.6,0.,-.3),Push));
    Out.SetRotation(FQuat::Slerp(Out.GetRotation(),FQuat::Identity,Push).GetNormalized());
    return Out;
}

double PryorsPump::Pouch(double Phase)
{
    return FMath::SmoothStep(0.,AtPouch,Phase)-FMath::SmoothStep(Leave,AtGate,Phase);
}

double PryorsPump::Back(double Seconds,double Wait,double Length)
{
    const double T=(Seconds-Wait)/Length;
    // Short enough for the wrist to follow it inside its range.
    return 4.5*(FMath::SmoothStep(0.,.46,T)-FMath::SmoothStep(.54,1.,T));
}

const PryorsDrum::FBeats& PryorsDrum::Beats(bool bEmpty)
{
    static constexpr FBeats Partial{.12,.29,.43,.46,.71}, Empty{.12,.266,.37,.39,.632};
    return bEmpty ? Empty : Partial;
}

double PryorsDrum::Handle(double Phase)
{
    return 5.7*(FMath::SmoothStep(.685,.745,Phase)-FMath::SmoothStep(.80,.841,Phase));
}

FTransform PryorsDrum::Pose(double Phase,bool bEmpty)
{
    static const FVector Pivot(19.05,0.,-2.75);
    const auto& Beat=Beats(bEmpty);
    if (Phase<Beat.Reappear)
    {
        const double Pull=FMath::SmoothStep(Beat.Pull,Beat.Release,Phase);
        return About(Pivot,FVector(1.,-2.,-8.5)*Pull,FRotator(-5.*Pull,0.,0.));
    }
    // The drum is wider than the weapon: it comes straight up from below, tipped to the left.
    const double Lift=1.-FMath::SmoothStep(Beat.Lift,Beat.Seat,Phase);
    return About(Pivot,FVector(0.,-4.,-22.)*Lift,FRotator(-4.*Lift,0.,6.*Lift));
}

FTransform PryorsDrum::Box()
{
    // It leans 8.6 degrees, as the drum does.
    static const FTransform Place(FRotator(98.6,0.,0.),FVector(18.864,0.,-4.024));
    return Place;
}

double PryorsDrum::Hand(double Phase,bool bEmpty,bool bHandle)
{
    const auto& Beat=Beats(bEmpty);
    return FMath::Max(FMath::SmoothStep(.01,Beat.Pull,Phase)-FMath::SmoothStep(Beat.Release,Beat.Release+.05,Phase),
        FMath::SmoothStep(Beat.Reappear-.06,Beat.Reappear,Phase)-(bHandle ? FMath::SmoothStep(Beat.Seat,Beat.Seat+.05,Phase) : FMath::SmoothStep(.86,.96,Phase)));
}

double PryorsDrum::HandleHand(double Phase,bool bEmpty)
{
    return bEmpty ? FMath::SmoothStep(.635,.685,Phase)-FMath::SmoothStep(.86,.96,Phase) : 0.;
}

void FPryorsReloadView::ClearFinish(UStaticMeshComponent& Model)
{
    if (Movie)
    {
        Movie->Remove(Model);
        Movie.Reset();
        Current=INDEX_NONE;
    }
    if (Finish)
    {
        Finish->Remove(Model);
        Finish.Reset();
        Current=INDEX_NONE; // Rebind the original materials even when only the finish changed.
    }
}

void FPryorsReloadView::Update(UStaticMeshComponent& Model,int32 Design,float Phase,bool bEmpty)
{
    if (Finish || Movie) ClearFinish(Model);
    PoseLayers(Model,Design,Phase,bEmpty);
}

FPryorsCylinder& FPryorsReloadView::Cylinder()
{
    if (!Wheel) Wheel=MakeShared<FPryorsCylinder>();
    return *Wheel;
}

int32 FPryorsReloadView::GetawayFrame() const
{
    return Movie ? Movie->Frame : INDEX_NONE;
}

bool FPryorsReloadView::UpdateGetaway(UStaticMeshComponent& Model,float Phase,float Dt,int32 Rounds,double Shot,bool bNear,bool bDisplay)
{
    constexpr int32 Rifle=PryorsGetaway::Design;
    if (Finish) ClearFinish(Model);
    const float Pose=bDisplay ? 0.f : bNear ? FMath::Max(0.f,Phase) : Phase;
    if (!Movie || Current!=Rifle || (!bDisplay && Phase>=0) || LastPhase!=Pose)
        PoseLayers(Model,Rifle,Pose,false);
    if (Current!=Rifle || !Piece.IsValid()) return false;
    if (!Movie)
    {
        Movie=MakeShared<FPryorsGetaway>();
        if (!Movie->Bind(Model,*Fixed.Get(),*Piece.Get(),*Loose.Get()))
        {
            Update(Model,Rifle,Phase);
            return false;
        }
    }
    if (bDisplay && Phase>=0)
    {
        const double Pull=FMath::SmoothStep(.12,.405,double(Phase))*(1.-FMath::SmoothStep(.412,.73,double(Phase)));
        Piece->SetRelativeTransform(About(Piece->GetStaticMesh()->GetBoundingBox().GetCenter(),
            FVector(3.2,1.8,-12.8)*Pull,FRotator(-8.88*Pull,0,0)));
    }
    Movie->Tick(Model,*Loose.Get(),Phase,Dt,Rounds,Shot,bNear);
    return true;
}

int32 FPryorsReloadView::ZingutSlices() const
{
    return Finish ? Finish->Count : INDEX_NONE;
}

bool FPryorsReloadView::UpdateZingut(UStaticMeshComponent& Model,float Phase,float Dt,int32 Rounds,double Shot,bool bNear)
{
    if (Movie) ClearFinish(Model);
    // Both views use the original reload parts. At rest leave them seated, with no pose work.
    if (!Finish || Current!=VX9 || Phase>=0 || LastPhase!=0.f || !bNear)
        PoseLayers(Model,VX9,bNear ? FMath::Max(0.f,Phase) : Phase,false);
    if (Current!=VX9 || !Piece.IsValid()) return false;
    if (!Finish)
    {
        Finish=MakeShared<FPryorsZingut>();
        if (!Finish->Bind(Model,*Fixed.Get(),*Piece.Get(),*Loose.Get()))
        {
            Update(Model,VX9,Phase);
            return false;
        }
    }
    Finish->Tick(Model,*Piece.Get(),*Loose.Get(),Phase,Dt,Rounds,Shot,bNear);
    return true;
}

void FPryorsReloadView::PoseLayers(UStaticMeshComponent& Model,int32 Design,float Phase,bool bEmpty)
{
    // Switching out of another reload still needs to retire its layers.
    const bool bWholeOnly=Design<0 || Design>=WeaponDesigns::Count;
    const bool bCylinder=FPryorsCylinder::Loads(Design);
    if (bWholeOnly) Phase=-1.f;
    const bool Slide=Design==PryorsPump::Design;
    // The R-880 also shows its parts while the pump closes, after the reload's clock, and after each shot.
    if (Slide)
    {
        auto* Body=Cast<UPryorsBodyMesh>(Model.GetAttachParent());
        Phase=Body && Body->LoadingShells() ? 0.f : -1.f;
        // The body places them once the hands have their final pose.
        if (Body && Showing()) Body->SetShellParts(Piece.Get(),Loose.Get(),Brass.Get(),Insert.Get(),Spare.Get());
    }
    // The AWX shows its bolt as a part of its own while it is worked after a shot, with the magazine seated.
    const auto* Shooter=Design==AWX ? Cast<UPryorsBodyMesh>(Model.GetAttachParent()) : nullptr;
    const bool bShotBolt=Shooter && Shooter->WorkingBolt();
    if (bShotBolt && Phase<0) Phase=0.f;
    // Another level of the same weapon has another body and may have another magazine.
    const int32 Level=PryorsWeaponLevels::LevelOf(Design,Model.GetStaticMesh());
    const UStaticMesh* Whole=Level!=INDEX_NONE ? Model.GetStaticMesh() : nullptr;
    // A grenade in the hand uses the same component and changes nothing here.
    const bool bGun=Whole || (PryorsWeaponLevels::Has(Design) && Model.GetStaticMesh() &&
        WeaponDesigns::Designs[Design].MeshPath().EndsWith(TEXT("/")+Model.GetStaticMesh()->GetName()));
    if (Design==Current && bGun && Whole!=LevelMesh.Get()) Current=INDEX_NONE;
    if (Phase<0 || Design!=Current)
    {
        if (Showing())
        {
            Model.SetHiddenInGame(false);
            if (Wheel) Wheel->Hide();
            for (auto P:{Fixed,Piece,Loose,Insert,Brass,Spare}) if (P.IsValid()) P->SetHiddenInGame(true);
            if (Style.IsValid())
            {
                if (Design==Current) Style->SetRelativeTransform(StyleBind);
                Style->SetHiddenInGame(false);
            }
            Style.Reset();
            LastPhase=-1;
        }
        if (bWholeOnly || (Phase<0 && Design==Current && Fixed.IsValid())) return;
    }
    const bool bPistol=WeaponDesigns::IsPistol(Design);
    if (!Fixed.IsValid() || Current!=Design)
    {
        const auto& Art=WeaponDesigns::Designs[Design];
        auto* A=LoadObject<UStaticMesh>(nullptr,*PryorsWeaponLevels::ReloadPath(Design,Level,PryorsPull::Of(Design) ? TEXT("_Open") : TEXT("_Fixed")));
        auto* B=LoadObject<UStaticMesh>(nullptr,*PryorsWeaponLevels::ReloadPath(Design,Level,TEXT("_Piece")));
        if (!A || !B) return;
        if (!Fixed.IsValid())
        {
            Fixed=Layer(Model);
            Piece=Layer(Model);
            Loose=Layer(Model);
            Insert=Layer(Model);
            Brass=Layer(Model);
            Spare=Layer(Model);
        }
        // The sight of the PX9-S levels rides on the slide.
        const bool bSight=Design==PX9S && Level>0;
        Insert->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Design==AWX ? *Art.ReloadPath(TEXT("_Bolt")) :
            bSight ? *PryorsWeaponLevels::ReloadPath(Design,Level,TEXT("_Handle")) :
            Design==GR12 || PryorsPull::Of(Design) ? *Art.ReloadPath(TEXT("_Handle")) : TEXT("/Game/Pryors/Art/Clay/SM_Bevel")));
        Insert->EmptyOverrideMaterials();
        // With a slide in Insert, the dark body of a pistol's magazine takes the layer of the spent shell, that only the R-880 needs.
        UStaticMeshComponent* Plug=bPistol && PryorsPull::Of(Design) ? Brass.Get() : Insert.Get();
        if (bPistol) Plug->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/Shared/MI_coal")));
        Fixed->SetStaticMesh(A);
        Piece->SetStaticMesh(B);
        Fixed->EmptyOverrideMaterials();
        Piece->EmptyOverrideMaterials();
        for (int32 SlotIndex=0;SlotIndex<Model.GetNumOverrideMaterials();++SlotIndex)
        {
            Fixed->SetMaterial(SlotIndex,Model.GetMaterial(SlotIndex));
            Piece->SetMaterial(SlotIndex,Model.GetMaterial(SlotIndex));
            if (Design==AWX || Design==GR12 || PryorsPull::Of(Design)) Insert->SetMaterial(SlotIndex,Model.GetMaterial(SlotIndex));
        }
        Loose->SetStaticMesh(Slide ? LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder")) :
            bCylinder ? LoadObject<UStaticMesh>(nullptr,*Art.ReloadPath(TEXT("_Rounds"))) : B);
        Loose->EmptyOverrideMaterials();
        // The magazine that falls wears the same finish as the one in the hand, painted parts included.
        if (!Slide)
            for (int32 SlotIndex=0;SlotIndex<FMath::Min(Model.GetNumOverrideMaterials(),bCylinder ? 1 : Loose->GetNumMaterials());++SlotIndex)
                Loose->SetMaterial(SlotIndex,Model.GetMaterial(SlotIndex));
        // The R-880's shell is the one of the inventory: red hull and brass head, two plain cylinders.
        if (Slide) Loose->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/Shared/MI_red")));
        const bool bPlug=Plug==Brass.Get();
        Brass->SetStaticMesh(Slide ? Loose->GetStaticMesh().Get() : bPlug ? LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Clay/SM_Bevel")) : nullptr);
        // The plug goes wherever the hand takes the magazine.
        Brass->AttachToComponent(bPlug ? static_cast<USceneComponent*>(Piece.Get()) : &Model,FAttachmentTransformRules::KeepRelativeTransform);
        if (!bPlug) Brass->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/Shared/MI_brass")));
        // The second shell in the hand.
        if (Slide)
        {
            Insert->SetStaticMesh(Loose->GetStaticMesh());
            Insert->SetMaterial(0,Loose->GetMaterial(0));
            Spare->SetStaticMesh(Loose->GetStaticMesh());
            Spare->SetMaterial(0,Brass->GetMaterial(0));
        }
        // Read from disk with the weapon in the hand and not at its first reload.
        PryorsReloadClip::Has(Design);
        Current=Design;
        LevelMesh=Whole;
    }
    // Load and register the component layers as soon as the item is equipped.
    // The full model stays visible until the layers have had a render frame.
    if (Phase<0) return;
    if (!Showing())
    {
        Model.SetHiddenInGame(true);
        Fixed->SetHiddenInGame(false);
        if (!Slide)
            for (USceneComponent* C:Model.GetAttachChildren())
                if (C && C->ComponentHasTag(TEXT("PryorsStyle1")))
                {
                    Style=Cast<UStaticMeshComponent>(C);
                    StyleBind=C->GetRelativeTransform();
                    break;
                }
    }
    if (bCylinder)
    {
        Piece->SetHiddenInGame(false);
        Cylinder().Show(Model,*Piece,*Loose);
    }
    if (Slide || bCylinder)
    {
        LastPhase=Phase;
        return;
    }
    const double T=Phase;
    const auto Smooth=[T](double A,double B){ return FMath::SmoothStep(A,B,T); };
    const auto Pivot=Piece->GetStaticMesh()->GetBoundingBox().GetCenter();
    const auto& Drum=PryorsDrum::Beats(bEmpty);
    // With the body's own exchange the old magazine leaves its hand and the new one is seen in it.
    auto* Handler=Cast<UPryorsBodyMesh>(Model.GetAttachParent());
    double HandOut=0., HandIn=0.;
    const bool bExchange=Handler && Handler->Exchange().Running() && Handler->Exchange().Design==Design &&
        PryorsReloadClip::Window(Design,Handler->Exchange().Variant,HandOut,HandIn);
    const double Release=bExchange ? HandOut : Design==GR12 ? Drum.Release : Design==AWX ? PryorsMag::Release : ExchangeRelease;
    const auto* Pulled=PryorsPull::Of(Design);
    // The longer magazine of the KA-47 leaves the belt a moment later.
    const double Reappear=bExchange ? (Design==PryorsGetaway::Design && Level>=2 ? FMath::Max(HandIn,.449) : HandIn) : Pulled ? Pulled->Shown : Design==MX7 ? MX7Return : Design==GR12 ? Drum.Reappear : Design==AWX ? PryorsMag::Take : .43;
    const double Travel=bPistol ? 12. : 17.;
    const auto PullOffset=Design==MX7 ? MX7Pull : Design==GR12 ? FVector(1,-2,-8.5) : FVector(1,-2,-Travel*.38);
    FTransform Pose=FTransform::Identity;
    if (Design==GR12) Pose=PryorsDrum::Pose(T,bEmpty);
    else if (Design==AWX) Pose=FTransform(-PryorsMag::Centre)*PryorsMag::Well(T);
    else if (T<Release)
    {
        const double Pull=Smooth(.10,Release);
        Pose=About(Pivot,PullOffset*Pull,FRotator(-5*Pull,0,0));
    }
    else if (Pulled)
    {
        // Where the hand of the pull holds it.
        const double Lift=1.-Smooth(Pulled->Rise,Pulled->Seat);
        Pose=About(Pivot,FVector(0,-5,-Pulled->Below)*Lift,FRotator(-5*Lift,0,2*Lift));
    }
    else if (Design==MX7)
    {
        // Keep the new piece at the edge of the silhouette before crossing inwards.
        const double Lift=1.-Smooth(.47,ExchangeSeat);
        Pose=About(Pivot,MX7ReturnFrom*Lift,FRotator(-8*Lift,12*Lift,5*Lift));
    }
    else if (Design==MK4A || Design==VX9 || WeaponDesigns::IsTrial(Design))
    {
        // Hold the broad face and constant scale through the final approach.
        const double Seat=WeaponDesigns::IsTrial(Design) ? PryorsFps::ReloadCommitPhase(Design,bEmpty) : ExchangeSeat;
        const double Lift=1.-Smooth(.46,Seat);
        Pose=About(Pivot,FVector(0,-5,-22)*Lift,FRotator(-5*Lift,0,2*Lift));
    }
    else
    {
        const double Lift=1.-Smooth(.43,.73);
        const double Seat=Smooth(.68,.73)-Smooth(.73,.81);
        Pose=About(Pivot,FVector(3*Lift,-10*Lift,-(Travel+12)*Lift+1.1*Seat),FRotator(-15*Lift,6*Lift,9*Lift));
    }
    // The AWX's goes where the hand has it. The body places it with the final pose.
    auto* Carrier=Design==AWX || Pulled || bExchange ? Handler : nullptr;
    const bool bCarried=Carrier && Carrier->SetMagParts(Piece.Get(),Style.Get(),StyleBind);
    if (!bCarried) Piece->SetRelativeTransform(Pose);
    Piece->SetHiddenInGame(T>=Release && T<Reappear);
    if (Style.IsValid())
    {
        if (!bCarried) Style->SetRelativeTransform(StyleBind*Pose);
        Style->SetHiddenInGame(Piece->bHiddenInGame);
    }
    const bool bInsert=bPistol && T>=.18 && T<=.72 && !Piece->bHiddenInGame;
    // The bodies of the AWX, the GR-12 and the weapons with a pull come without bolt and handle, so these show through the whole reload.
    UStaticMeshComponent* Plug=Pulled && bPistol ? Brass.Get() : Insert.Get();
    if (Plug!=Insert.Get()) Plug->SetHiddenInGame(!bInsert);
    Insert->SetHiddenInGame(!bInsert && Design!=AWX && Design!=GR12 && !Pulled);
    if (bInsert)
    {
        // Each magazine body leans with its own grip.
        const bool bDesertHawk=Design==DesertHawk;
        Plug->SetRelativeTransform(FTransform(FRotator(bDesertHawk ? -15. : -12.,0,0),Pivot+FVector(bDesertHawk ? 1.2 : .7,0,4.6),
            bDesertHawk ? FVector(.042,.027,.091) : FVector(.048,.031,.091))*(Plug==Insert.Get() ? Pose : FTransform::Identity));
    }
    if (Design==AWX) Insert->SetRelativeTransform(bShotBolt ? Shooter->BoltState().Lever() : PryorsBolt::At(T));
    else if (Design==GR12) Insert->SetRelativeTransform(FTransform(FVector(bEmpty ? -PryorsDrum::Handle(T) : 0.,0,0)));
    else if (Pulled) Insert->SetRelativeTransform(FTransform(FVector(-PryorsPull::Handle(*Pulled,T*Pulled->Length),0,0)));
    // Detached pieces fall in world space even if the camera turns.
    // The reloads became longer, but a magazine still falls at the pace of the cycle it was made for.
    const double Fall=(T-Release)*PryorsFps::ReloadSeconds(Design)/(Design==PryorsTrialFit::G200 ? 5. : bPistol ? 1.05 : 1.32);
    const bool Drop=Fall>=0 && Fall<(Design==MX7 ? .32 : .55);
    Loose->SetHiddenInGame(!Drop);
#if !UE_BUILD_SHIPPING
    static const bool bTraceContacts=FParse::Param(FCommandLine::Get(),TEXT("PryorsReloadAudioProbe"));
    if (bTraceContacts && !bShotBolt)
        UE_LOG(LogTemp,Display,TEXT("RELOAD_POSE design=%d phase=%.6f dropped=%d hidden=%d z=%.5f"),
            Design,Phase,int32(!Loose->bHiddenInGame),int32(Piece->bHiddenInGame),
            Piece->GetRelativeTransform().TransformPosition(Pivot).Z-Pivot.Z);
#endif
    if (bExchange)
    {
        // It goes from the hand as it was there in the last frame, on the clock of this reload.
        const double Since=(T-Release)*Handler->Exchange().Span;
        bool bFalls=Since>=0. && T<Reappear;
        if (bFalls && (LastPhase<Release || Phase<LastPhase))
        {
            const FTransform Body=Handler->GetComponentTransform();
            DropStart=Piece->GetComponentTransform();
            DropVelocity=Body.TransformVectorNoScale(Handler->Exchange().Speed)+(Model.GetOwner() ? Model.GetOwner()->GetVelocity() : FVector::ZeroVector);
            DropSpin=Body.TransformVectorNoScale(Handler->Exchange().Spin);
            const FVector From=DropStart.TransformPosition(Pivot);
            FCollisionQueryParams Query(SCENE_QUERY_STAT(ReloadDrop),false,Model.GetOwner());
            FHitResult Hit;
            DropFloor=Model.GetWorld()->LineTraceSingleByChannel(Hit,From,From-FVector(0.,0.,400.),ECC_Visibility,Query) ? Hit.ImpactPoint.Z : From.Z-400.;
        }
        const FVector Centre=DropStart.TransformPosition(Pivot)+DropVelocity*Since-FVector(0.,0.,490.*Since*Since);
        bFalls&=Centre.Z>DropFloor;
        Loose->SetHiddenInGame(!bFalls);
        if (bFalls)
        {
            const FQuat Turn=(FQuat(DropSpin.GetSafeNormal(),DropSpin.Size()*Since)*DropStart.GetRotation()).GetNormalized();
            Loose->SetWorldTransform(FTransform(Turn,Centre-Turn.RotateVector(Pivot*DropStart.GetScale3D()),DropStart.GetScale3D()));
        }
    }
    else if (Drop)
    {
        if (LastPhase<Release || Phase<LastPhase)
        {
            DropStart=Design==AWX ? (bCarried ? Carrier->Mag().Part : PryorsMag::Well(Release))*Model.GetComponentTransform() : Model.GetComponentTransform();
            // A moving crouch folds the firing forearm under the well. Cast the empty
            // magazine past it and keep the release velocity fixed in world space.
            DropVelocity=FVector::ZeroVector;
            if (Design==AWX && bCarried)
            {
                const auto* Character=Cast<ACharacter>(Carrier->GetOwner());
                if (Character && Character->bIsCrouched)
                {
                    const double Moving=FMath::SmoothStep(5.,45.,Character->GetVelocity().Size2D());
                    const double Side=2.*Carrier->HandMirror()-1.;
                    DropVelocity=Model.GetComponentTransform().TransformVectorNoScale(FVector(170.,130.*Side,0.))*Moving-FVector::UpVector*(65.*Moving);
                }
            }
        }
        const auto Start=Design==AWX ? FVector::ZeroVector : Pivot+PullOffset;
        const auto Offset=Design==MX7 ? FVector(7,-55,-13) : Design==AWX ? FVector(6,0,-44) : FVector(8,-26,-44);
        const auto Point=DropStart.TransformPosition(Start+Offset*Fall)+DropVelocity*(1.32*Fall)-FVector(0,0,475*Fall*Fall);
        const auto Turn=DropStart.GetRotation()*FRotator((Design==AWX ? 0. : -5.)+Fall*210,Fall*95,Fall*153.).Quaternion();
        const auto Scale=Design==MK4A || Design==MX7 || Design==GR12 || Design==VX9 || WeaponDesigns::IsTrial(Design) ?
            DropStart.GetScale3D() : FVector::OneVector;
        Loose->SetWorldTransform(FTransform(Turn,Point-Turn.RotateVector(Pivot*Scale),Scale));
    }
    LastPhase=Phase;
}
