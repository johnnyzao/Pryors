#include "PryorsGallery.h"
#include "PryorsCar.h"
#include "../Commerce/PryorsPryorsBundle.h"
#include "PryorsConnection.h"
#include "PryorsInk.h"
#include "PryorsKeyArt.h"
#include "PryorsCollectionWeapons.h"
#include "PryorsSCView.h"
#include "PryorsZingut.h"
#include "PryorsGetaway.h"
#include "PryorsReloadView.h"
#include "PryorsFleetMeshes.h"
#include "PryorsSfx.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "PryorsCollectionRoom.inl"

namespace CollectionView
{
    constexpr int32 Weapons[]={0,4,5,1,8,7,2,6,3,9,10,11,12};
    static_assert(UE_ARRAY_COUNT(Weapons)==PryorsCollectionWeapons::Count);
    constexpr int32 PryorsLook=2;
    constexpr int32 Cars[]={14,16,15,12,11,13,7,10,17,18};
    constexpr int32 Speeds[]={115,140,125,120,105,125,150,110,75,90};
    static_assert(UE_ARRAY_COUNT(Speeds)==UE_ARRAY_COUNT(Cars));
    constexpr const TCHAR* Sections[]={TEXT("Weapons"),TEXT("Garage"),TEXT("Equipment")};
    constexpr const TCHAR* Gear[]={TEXT("Medic kit"),TEXT("Repair kit"),TEXT("Painkillers"),TEXT("Syringe")};
    constexpr const TCHAR* Paths[]={TEXT("MedicKit/SM_MedicKit_Closed"),TEXT("RepairKit/HD/SM_RepairKit_Case"),TEXT("Pills/SM_Pills"),TEXT("Syringe/SM_Syringe")};
    constexpr float Tabs[]={490,640,790};
    const FVector Origin(0,93000,0);
    constexpr float Cut=.42f;
    const FVector Entry(-312,-42,136),EntryAim(0,-18,114);
    const FVector Eyes[]={{-63,1.8,236},{-693,530,163},{-107,16,172}};
    const FVector Looks[]={{-1,0,83},{0,530,79},{0,0,91}};
    template<class T> T* Part(AActor& Room,USceneComponent* Parent)
    {
        auto* C=NewObject<T>(&Room);
        C->SetMobility(EComponentMobility::Movable);
        if (Parent) C->SetupAttachment(Parent);
        else Room.SetRootComponent(C);
        C->RegisterComponent();
        return C;
    }
}

struct FCollectionStage
{
    TWeakObjectPtr<AActor> Room,Before;
    TWeakObjectPtr<ACameraActor> Camera;
    USceneComponent *Plate=nullptr,*Stand=nullptr;
    UStaticMeshComponent* Model=nullptr;
    FPryorsReloadView Special;
    bool IsVX9() const { return Tab==0 && CollectionView::Weapons[Row()]==PryorsZingut::Design; }
    bool IsKA47() const { return Tab==0 && CollectionView::Weapons[Row()]==PryorsGetaway::Design; }
    const TCHAR* FinishName() const { return IsKA47() ? TEXT("GETAWAY") : IsVX9() ? TEXT("ZINGUT") : TEXT("Open Season"); }
    bool HasFilm() const { return Special.GetawayFrame()!=INDEX_NONE; }
    FKey Trigger;
    int32 Rounds=PryorsGetaway::Capacity;
    float Reload=-1;
    double Fired=-10,NextShot=0;
    bool WearSpecial(bool bWear)
    {
        Trigger=FKey();
        Rounds=PryorsGetaway::Capacity;
        Reload=-1; Fired=-10; NextShot=0;
        if (bWear && IsKA47()) return Special.UpdateGetaway(*Model,-1,0,Rounds,Fired);
        if (bWear) return Special.UpdateZingut(*Model,-1,0,32,-10);
        Special.Update(*Model,HasFilm() ? PryorsGetaway::Design : PryorsZingut::Design,-1);
        return true;
    }
    void Shoot(FKey Key)
    {
        if (Reload>=0 || !Rounds || Age<NextShot) return;
        const bool bRepeat=Trigger.IsValid();
        Trigger=Key;
        --Rounds;
        Fired=Age;
        NextShot=(bRepeat ? NextShot : double(Age))+PryorsFps::KA47Interval;
    }
    void Wind()
    {
        Trigger=FKey();
        if (Reload<0 && Rounds<PryorsGetaway::Capacity) Reload=0;
    }
    void AdvanceFilm(float D)
    {
        if (Reload>=0)
        {
            Reload+=D/float(PryorsFps::ReloadSeconds(PryorsGetaway::Design));
            if (Reload>=PryorsGetaway::Seat) Rounds=PryorsGetaway::Capacity;
            if (Reload>=1) Reload=-1;
        }
        else if (Trigger.IsValid()) Shoot(Trigger);
        Special.UpdateGetaway(*Model,Reload,D,Rounds,Fired,true,true);
    }
    TArray<TObjectPtr<UStaticMeshComponent>> Pieces;
    int32 Tab=0,Selected[3]={},Parked=-1;
    bool bInspect=false,bDrag=false,bClosing=false,bFailed=false;
    FVector2D Last{};
    FVector Eye=CollectionView::Entry,Aim=CollectionView::EntryAim,From,Focus;
    float Time=0,Duration=1.22f,Age=0,Exit=0,Arrival=0,MarkFrom=0;
    float Spin=0,Tilt=0,Zoom=1,Yaw=0,Pitch=0,Scale=1,Lift=0,Rest=0;
    FQuat DragTarget=FQuat::Identity,DragPose=FQuat::Identity;
    void TurnWeapon(double X,double Y)
    {
        // Move the near face with the pointer, even after turning the weapon over.
        const FRotationMatrix View((Aim-Eye).Rotation());
        const FVector Axis=-X*View.GetUnitAxis(EAxis::Z)-Y*View.GetUnitAxis(EAxis::Y);
        if (!Axis.IsNearlyZero())
            DragTarget=(FQuat(Axis.GetSafeNormal(),FMath::DegreesToRadians(Axis.Size()))*DragTarget).GetNormalized();
    }
    int32 Count() const { return Tab==2 ? UE_ARRAY_COUNT(CollectionView::Gear) : Tab==1 ? UE_ARRAY_COUNT(CollectionView::Cars) :
        (PryorsSCView::HasPryors(0) ? int32(UE_ARRAY_COUNT(CollectionView::Weapons)) : PryorsCollectionWeapons::StandardCount); }
    int32 Row() const { return Selected[Tab]; }
    // Indicator "Traços", chosen by the player on 26 December 2026: one dash for each object, and the chosen one
    // opens room for the paint, so the paint never covers a neighbour.
    static constexpr float DashWide=15,DashGap=7,PaintWide=44;
    // 1 on the painted dash, 0 on the others, shared by two neighbours while the paint moves.
    float Painted(int32 I) const { return FMath::Max(0.f,1-FMath::Abs(I-Mark())); }
    float DashSize(int32 I) const { return FMath::Lerp(DashWide,PaintWide,Painted(I)); }
    float LineWide() const { return (Count()-1)*(DashWide+DashGap)+PaintWide; }
    float DashX(int32 I) const
    {
        float X=640-LineWide()*.5f;
        for (int32 Left=0;Left<I;++Left) X+=DashSize(Left)+DashGap;
        return X+DashSize(I)*.5f;
    }
    float Mark() const { return FMath::InterpEaseOut(MarkFrom,float(Row()),FMath::Min(1.f,Arrival/.22f),3.f); }
    float Arrow() const { return LineWide()*.5f+30; }
    // What the car on show can wear, side by side over its name: the original first, then the drawings made for it.
    // The choice is worn at once and stays on that car.
    struct FLook { int32 Skin; const TCHAR* Name; float X,Wide; };
    static constexpr float LooksY=572,LookPx=19;
    TArray<FLook,TInlineAllocator<4>> Looks() const
    {
        TArray<FLook,TInlineAllocator<4>> Out;
        float X=92;
        const auto Add=[&](int32 Skin,const TCHAR* Name)
        {
            const float W=PryorsDrumMenu::FPen::Width(Name,LookPx,PryorsType::EFace::Name);
            Out.Add({Skin,Name,X,W});
            X+=W+34;
        };
        if (IsVX9() || IsKA47() || (Tab==0 && PryorsSCView::HasOpenSeason(CollectionView::Weapons[Row()])))
        {
            Add(0,TEXT("Original"));
            Add(1,FinishName());
        }
        if (Tab==0 && PryorsSCView::HasPryors(CollectionView::Weapons[Row()]))
        {
            if (Out.IsEmpty()) Add(0,TEXT("Original"));
            Add(CollectionView::PryorsLook,TEXT("PRYORS"));
        }
        if (Tab!=1) return Out;
        const auto Skins=APryorsCar::Skins();
        for (int32 I=1;I<Skins.Num();++I)
        {
            if (!PryorsSC::WearableSkin(I,CollectionView::Cars[Row()])) continue;
            if (Out.IsEmpty()) Add(0,TEXT("Original"));
            Add(I,Skins[I].Name);
        }
        return Out;
    }
    int32 CurrentLook() const
    {
        if (Tab==0 && PryorsSCView::PryorsSelected(CollectionView::Weapons[Row()])) return CollectionView::PryorsLook;
        if (IsKA47()) return int32(PryorsGetaway::Selected());
        if (IsVX9()) return int32(PryorsZingut::Selected());
        return Tab==0 ? int32(PryorsSCView::OpenSeasonSelected(CollectionView::Weapons[Row()])) :
            UPryorsConnection::CarSkin(CollectionView::Cars[Selected[1]]);
    }
    void Wear(int32 Skin)
    {
        if (Tab==0)
        {
            if (!Model || !Model->GetStaticMesh() || Skin==CurrentLook()) return;
            const int32 Design=CollectionView::Weapons[Row()];
            const bool bPryors=Skin==CollectionView::PryorsLook;
            if (bPryors && !PryorsSCView::HasPryors(Design)) return;
            if (IsVX9() || IsKA47())
            {
                if (Skin!=1 && (HasFilm() || Special.ZingutSlices()!=INDEX_NONE)) WearSpecial(false);
                Model->EmptyOverrideMaterials();
                if (Skin==1 && !WearSpecial(true)) { Pick(Row()); return; }
                if (bPryors && !PryorsSCView::ApplyPryors(*Model,Design)) { Pick(Row()); return; }
                if (IsKA47()) PryorsGetaway::Select(Skin==1);
                else PryorsZingut::Select(Skin==1);
            }
            else
            {
                if (PryorsSCView::HasOpenSeason(Design))
                    PryorsSCView::SelectOpenSeason(*Model,Design,Skin==1);
                else Model->EmptyOverrideMaterials();
                if (bPryors && !PryorsSCView::ApplyPryors(*Model,Design)) { Pick(Row()); return; }
            }
            PryorsSCView::SelectPryors(Design,bPryors);
            // Switching finishes replaces the material after Pick streamed the original.
            Model->PrestreamTextures(5.f,true);
            return;
        }
        const int32 Id=CollectionView::Cars[Row()];
        if (Tab!=1 || Parked!=Id || Skin==UPryorsConnection::CarSkin(Id)) return;
        UPryorsConnection::WearCarSkin(Id,Skin);
        Parked=-1;
        Park();
    }
    void NextLook()
    {
        const auto All=Looks();
        const int32 Worn=CurrentLook();
        const int32 I=All.IndexOfByPredicate([Worn](const FLook& Look){return Look.Skin==Worn;});
        if (!All.IsEmpty()) Wear(All[(I+1)%All.Num()].Skin);
    }
    void Reset()
    {
        Spin=Tab==1 ? 125.f : Tab==2 ? -18.f : 0.f;
        DragTarget=FQuat::Identity;
        Tilt=0; Zoom=1; bInspect=bDrag=false;
    }
    void Park()
    {
        using namespace CollectionView;
        const int32 Id=Cars[Selected[1]];
        if (Parked==Id || !PryorsFleetMeshes::PrepareGarageCar(Id)) return;
        for (auto& Piece:Pieces) if (Piece) Piece->DestroyComponent();
        Pieces.Reset();
        Parked=Id;
        Plate->SetVisibility(true);
        if (!APryorsCar::Display(Id,*Plate,Pieces,UPryorsConnection::CarSkin(Id)) || Pieces.IsEmpty()) return;
        FBox Box(ForceInit);
        for (auto& Piece:Pieces) Box+=Piece->GetStaticMesh()->GetBoundingBox().TransformBy(Piece->GetRelativeTransform());
        const FVector Centre(Box.GetCenter().X,Box.GetCenter().Y,Box.Min.Z);
        for (auto& Piece:Pieces) Piece->AddRelativeLocation(-Centre);
        Plate->SetRelativeScale3D(FVector(FMath::Min(1.,518./FMath::Max(1.,Box.GetSize().X))));
    }
    void Pick(int32 Index)
    {
        using namespace CollectionView;
        MarkFrom=Mark();
        if (HasFilm() || Special.ZingutSlices()!=INDEX_NONE) WearSpecial(false);
        Selected[Tab]=(Index+Count())%Count();
        Reset(); DragPose=DragTarget; Yaw=Spin; Pitch=Lift=Arrival=0; Scale=1; bFailed=false;
        if (Tab==1) { Park(); Plate->SetVisibility(Parked==Cars[Row()],true); return; }
        const FString Path=Tab==0 ? PryorsCollectionWeapons::Appearance(Weapons[Row()]).MeshPath() : FString(TEXT("/Game/Pryors/Equipment/"))+Paths[Row()];
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
        Model->EmptyOverrideMaterials();
        Model->SetStaticMesh(Mesh);
        bFailed=!Mesh;
        if (!Mesh) return;
        if (Tab==0 && CurrentLook()==CollectionView::PryorsLook) bFailed=!PryorsSCView::ApplyPryors(*Model,Weapons[Row()]);
        else if ((IsVX9() || IsKA47()) && CurrentLook()) bFailed=!WearSpecial(true);
        else if (Tab==0 && CurrentLook()) PryorsSCView::ApplyOpenSeason(*Model,Weapons[Row()]);
        const FBox Bounds=Mesh->GetBoundingBox();
        const FVector Size=Bounds.GetSize();
        Model->SetRelativeLocation(-Bounds.GetCenter());
        const double K=Tab==0 ? FMath::Min(109./FMath::Max(1.,Size.X),43.5/FMath::Max(1.,Size.Z)) :
            (Size.Z>Size.X ? 37.:47.5)/FMath::Max(1.,Size.GetMax());
        Stand->SetRelativeScale3D(FVector(K));
        Rest=78.6f+float((Tab==0 ? Size.Y : Size.Z)*K*.5);
        Model->PrestreamTextures(5.f,true);
    }
    void Travel(int32 Next,bool bFirst=false)
    {
        if (Tab!=1)
        {
            Stand->SetRelativeLocationAndRotation(FVector(0,0,Rest),FRotator(0,Tab==0 ? -85 : -18,Tab==0 ? 90 : 0));
        }
        From=Eye; Focus=Aim;
        Duration=bFirst ? 1.22f : Tab==1 || Next==1 ? 1.37f : .79f;
        Tab=Next; Time=0; Pick(Row());
    }
    void Inspect()
    {
        if (bInspect) Reset();
        else { bInspect=true; if (Tab==1) Zoom=FMath::Max(Zoom,1.12f); }
    }
};

void APryorsGallery::BrowseCollection(int32 Tab)
{
    using namespace CollectionView;
    if (bCollection) { if (Collection->Tab!=Tab) Collection->Travel(Tab); return; }
    Collection=MakeShared<FCollectionStage>();
    auto& S=*Collection;
    AActor* Room=GetWorld()->SpawnActor<AActor>();
    S.Room=Room;
    auto* Root=Part<USceneComponent>(*Room,nullptr);
    Room->SetActorLocation(Origin);
    CollectionRoom::BuildCollectionRoom(*Room);
    S.Stand=Part<USceneComponent>(*Room,Root);
    S.Model=Part<UStaticMeshComponent>(*Room,S.Stand);
    S.Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    S.Plate=Part<USceneComponent>(*Room,Root);
    S.Plate->SetRelativeLocationAndRotation(FVector(0,530,.8),FRotator(0,125,0));
    S.Before=GetViewTarget();
    S.Camera=GetWorld()->SpawnActor<ACameraActor>();
    auto* Cam=S.Camera->GetCameraComponent();
    Cam->bConstrainAspectRatio=false;
    Cam->bOverrideAspectRatioAxisConstraint=true;
    Cam->SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV);
    auto& Post=Cam->PostProcessSettings;
    Post.bOverride_AutoExposureMethod=true; Post.AutoExposureMethod=AEM_Manual;
    Post.bOverride_AutoExposureApplyPhysicalCameraExposure=true; Post.AutoExposureApplyPhysicalCameraExposure=false;
    Post.bOverride_AutoExposureBias=true; Post.AutoExposureBias=0;
    Post.bOverride_VignetteIntensity=true; Post.VignetteIntensity=.54f;
    bCollection=true;
    S.Travel(Tab,true);
    SetViewTarget(S.Camera.Get());
    TickCollection(0);
}

void APryorsGallery::ReleaseCollection()
{
    if (!Collection) return;
    if (Collection->Before.IsValid()) SetViewTarget(Collection->Before.Get());
    if (Collection->Camera.IsValid()) Collection->Camera->Destroy();
    if (Collection->Room.IsValid()) Collection->Room->Destroy();
    Collection.Reset();
    bCollection=false;
}

bool APryorsGallery::CollectionReady() const
{
    return Collection && Collection->Time>=Collection->Duration && !Collection->bClosing && !Collection->bFailed &&
        (Collection->Tab!=1 || (Collection->Parked==CollectionView::Cars[Collection->Row()] && !Collection->Pieces.IsEmpty()));
}

int32 APryorsGallery::CollectionIndex() const
{
    return Collection ? Collection->Tab*100+Collection->Row() : INDEX_NONE;
}

void APryorsGallery::TickCollection(float Dt)
{
    using namespace CollectionView;
    auto& S=*Collection;
    const float D=FMath::Min(.06f,Dt);
    S.Age+=D; S.Arrival+=D;
    if (S.bClosing)
    {
        S.Exit+=D;
        if (S.Exit>=.57f) { ReleaseCollection(); return; }
        if (S.Exit>=.29f && S.Before.IsValid() && GetViewTarget()!=S.Before.Get()) SetViewTarget(S.Before.Get());
    }
    else if (S.Age>=Cut && GetViewTarget()!=S.Camera.Get()) SetViewTarget(S.Camera.Get());
    if (S.Tab==1 || S.Age>1.3f) S.Park();
    S.Time=FMath::Min(S.Duration,S.Time+D);
    const double T=FMath::InterpEaseInOut(0.,1.,double(S.Time/S.Duration),3.);
    const FVector Goal=S.bClosing ? Entry : Eyes[S.Tab];
    S.Eye=FMath::Lerp(S.From,Goal,T);
    S.Aim=FMath::Lerp(S.Focus,S.bClosing ? EntryAim : Looks[S.Tab],T);
    S.Eye+=FVector(FMath::Abs(Goal.Y-S.From.Y)>200 ? -182 : -21,0,38)*FMath::Sin(T*UE_DOUBLE_PI);
    const float A=1-FMath::Exp(-12*D);
    S.Yaw+=(S.Spin-S.Yaw)*A; S.Pitch+=(S.Tilt-S.Pitch)*A;
    S.Scale+=(S.Zoom-S.Scale)*A; S.Lift+=((S.bInspect ? 1.f:0.f)-S.Lift)*A;
    if (S.Tab==1)
    {
        S.Plate->SetRelativeRotation(FRotator(0,S.Yaw,0));
        S.Eye.Z+=S.Pitch*5.4*T;
    }
    else
    {
        const bool GearView=S.Tab==2;
        float Rise=(GearView ? 15.5f : 30.5f)*S.Lift;
        const float EntryDrop=9*FMath::Pow(1-FMath::Min(1.f,S.Arrival/.43f),3.f);
        FQuat Rotation=FRotator(S.Pitch,(GearView ? 0.f:-85.f)+S.Yaw,GearView ? 0.f:90.f-22.f*S.Lift).Quaternion();
        if (!GearView)
        {
            S.DragPose=FQuat::Slerp(S.DragPose,S.DragTarget,1.-FMath::Exp(-28.*D));
            Rotation=S.DragPose*Rotation;
            if (const UStaticMesh* Mesh=S.Model->GetStaticMesh())
            {
                const FVector Extent=Mesh->GetBoundingBox().GetExtent()*S.Stand->GetRelativeScale3D();
                const double Depth=FVector::DotProduct(Rotation.UnrotateVector(FVector::UpVector).GetAbs(),Extent);
                Rise=FMath::Max(Rise,float(78.6+Depth-S.Rest));
            }
        }
        S.Stand->SetRelativeLocationAndRotation(FVector(0,0,S.Rest+Rise+EntryDrop),Rotation);
        if (S.HasFilm()) S.AdvanceFilm(D);
        else if (S.Special.ZingutSlices()!=INDEX_NONE) S.Special.UpdateZingut(*S.Model,-1,D,32,-10);
        S.Aim.Z+=Rise*T;
    }
    // Push towards the workbench on the live menu camera before crossing the fade.
    if (!S.bClosing && S.Age<Cut && S.Before.IsValid())
    {
        if (const auto* Original=S.Before->FindComponentByClass<UCameraComponent>())
        {
            const float Push=FMath::SmoothStep(0.f,.62f,S.Age);
            const FVector Track=Original->GetForwardVector()*92-Original->GetRightVector()*38;
            S.Camera->SetActorLocationAndRotation(Original->GetComponentLocation()+Track*Push,
                Original->GetComponentRotation()+FRotator(-2*Push,-13*Push,0));
            S.Camera->GetCameraComponent()->SetFieldOfView(Original->FieldOfView*(1-.25f*Push));
            S.Camera->GetCameraComponent()->PostProcessBlendWeight=0;
            return;
        }
    }
    S.Camera->GetCameraComponent()->PostProcessBlendWeight=1;
    S.Camera->SetActorLocationAndRotation(Origin+S.Eye,(S.Aim-S.Eye).Rotation());
    int32 W,H; GetViewportSize(W,H);
    const double Ratio=H>0 ? double(W)/H : 16./9;
    S.Camera->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2*FMath::Atan(.286745*FMath::Max(1.65,Ratio)/S.Scale)));
}

int32 APryorsGallery::CollectionFilmFrame() const
{
    return Collection ? Collection->Special.GetawayFrame() : INDEX_NONE;
}

void APryorsGallery::CollectionRelease(FKey Key)
{
    if (Collection && (!Key.IsValid() || Collection->Trigger==Key)) Collection->Trigger=FKey();
}

void APryorsGallery::CollectionKey(FKey Key)
{
    auto& S=*Collection;
    if (S.bClosing) return;
    if (S.HasFilm() && Key==EKeys::SpaceBar) { S.Shoot(Key); return; }
    if (S.HasFilm() && Key==EKeys::R) { S.Wind(); return; }
    if (Key==EKeys::Escape)
    {
        S.Trigger=FKey();
        if (S.bInspect) S.Reset();
        else
        {
            S.From=S.Eye; S.Focus=S.Aim; S.Time=0; S.Duration=.84f; S.bClosing=true; S.bDrag=false;
        }
        PryorsSfx::Menu(this,PryorsSfx::EMenu::Back);
        return;
    }
    if (Key==EKeys::Tab || Key==EKeys::E || Key==EKeys::Down) S.Travel((S.Tab+1)%3);
    else if (Key==EKeys::Q || Key==EKeys::Up) S.Travel((S.Tab+2)%3);
    else if (Key==EKeys::Left || Key==EKeys::A) S.Pick(S.Row()-1);
    else if (Key==EKeys::Right || Key==EKeys::D) S.Pick(S.Row()+1);
    else if (Key==EKeys::R || Key==EKeys::Home) S.Reset();
    else if (Key==EKeys::F && !S.Looks().IsEmpty()) S.NextLook();
    else if (Key==EKeys::Enter || Key==EKeys::SpaceBar) S.Inspect();
    else if (Key==EKeys::J || Key==EKeys::L)
    {
        S.bInspect=true;
        const float Turn=Key==EKeys::J ? -11.f : 11.f;
        if (S.Tab==0) S.TurnWeapon(Turn,0);
        else S.Spin+=Turn;
        return;
    }
    else if (Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown || Key==EKeys::Add || Key==EKeys::Subtract || Key==EKeys::Equals || Key==EKeys::Hyphen)
    {
        const bool In=Key==EKeys::MouseScrollUp || Key==EKeys::Add || Key==EKeys::Equals;
        S.Zoom=FMath::Clamp(S.Zoom*(In ? 1.14f : 1.f/1.14f),.76f,2.45f);
        return;
    }
    else return;
    PryorsSfx::Menu(this,PryorsSfx::EMenu::Move);
}

void APryorsGallery::CollectionClick(FVector2D Position)
{
    auto& S=*Collection;
    if (S.bClosing) return;
    const auto Hit=[&](float X,float Y,float W){return FMath::Abs(Position.X-X)<W && FMath::Abs(Position.Y-Y)<25;};
    if (Hit(100,50,65)) { S.bInspect=false; CollectionKey(EKeys::Escape); return; }
    for (int32 I=0;I<3;++I) if (Hit(CollectionView::Tabs[I],50,74)) { BrowseCollection(I); return; }
    if (S.Time<S.Duration) return;
    if (Hit(1062,645,59)) { CollectionKey(EKeys::Enter); return; }
    if (Hit(1180,645,56)) { CollectionKey(EKeys::Home); return; }
    if (S.HasFilm() && Hit(1041,580,77)) { S.Shoot(EKeys::LeftMouseButton); return; }
    if (S.HasFilm() && Hit(1177,580,57)) { S.Wind(); return; }
    if (Hit(640-S.Arrow(),653,20)) { CollectionKey(EKeys::Left); return; }
    if (Hit(640+S.Arrow(),653,20)) { CollectionKey(EKeys::Right); return; }
    for (const auto& Look:S.Looks()) if (Hit(Look.X+Look.Wide*.5f,S.LooksY,Look.Wide*.5f+15))
    {
        S.Wear(Look.Skin);
        PryorsSfx::Menu(this,PryorsSfx::EMenu::Move);
        return;
    }
    for (int32 I=0;I<S.Count();++I) if (Hit(S.DashX(I),653,(S.DashSize(I)+S.DashGap)*.5f+.01f)) { S.Pick(I); return; }
    S.Last=Position; S.bDrag=true;
}

void APryorsGallery::DragCollection(FVector2D Position,bool bHeld)
{
    auto& S=*Collection;
    if (!bHeld) { S.bDrag=false; CollectionRelease(EKeys::LeftMouseButton); }
    if (!S.bDrag) return;
    const FVector2D Delta=Position-S.Last;
    if (!S.bInspect && Delta.SizeSquared()<9) return;
    if (!S.bInspect) S.Inspect();
    S.Last=Position;
    if (S.Tab==0) { S.TurnWeapon(Delta.X*.28,Delta.Y*.28); return; }
    S.Spin+=float(Delta.X)*.28125f;
    S.Tilt=FMath::Clamp(S.Tilt+float(Delta.Y)*.295f,S.Tab==1 ? -16.f:-89.f,S.Tab==1 ? 30.f:89.f);
}

void APryorsGallery::PaintCollection(const PryorsDrumMenu::FPen& Pen,FVector2D Cursor) const
{
    using namespace CollectionView;
    const auto& S=*Collection;
    const float Fade=S.bClosing ? FMath::Min(FMath::SmoothStep(0.f,.28f,S.Exit),1-FMath::SmoothStep(.3f,.57f,S.Exit)) :
        FMath::Min(FMath::SmoothStep(Cut-.16f,Cut-.03f,S.Age),1-FMath::SmoothStep(Cut+.03f,Cut+.23f,S.Age));
    const FVector2f Border=Pen.Origin/Pen.S;
    const float Width=1280+2*Border.X,Height=720+2*Border.Y;
    const auto Black=[](float A){return FLinearColor(0,0,0,A);};
    if (Fade>0) Pen.Box(-Border.X,-Border.Y,Width,Height,Black(Fade));
    const float A=FMath::SmoothStep(.78f,1.15f,S.Age)*(1-FMath::SmoothStep(0.f,.23f,S.Exit));
    if (A<=0) return;
    Pen.Shade(-Border.X,-Border.Y,Width,140+Border.Y,Black(.78f*A),Black(0));
    Pen.Shade(-Border.X,500,Width,220+Border.Y,Black(0),Black(.91f*A));
    using PryorsInk::Stamp;
    using PryorsInk::EMark;
    const auto Bone=PryorsInk::Bone.CopyWithNewOpacity(A);
    const auto Steel=PryorsInk::Steel.CopyWithNewOpacity(A);
    const auto Upper=[](const FString& Text){return PryorsType::Upper(PryorsText::Show(Text));};
    const auto Hot=[&](float X,float Y,float W){return FMath::Abs(Cursor.X-X)<W && FMath::Abs(Cursor.Y-Y)<25;};
    PryorsKeyArt::Key(Pen,56,50,35,21,13,TEXT("Esc"),A);
    Pen.Gothic(99,50,17,TEXT("Back"),Hot(100,50,65)?Bone:Steel,70,false,true);
    for (int32 I=0;I<3;++I)
    {
        const FString Name=Sections[I];
        Pen.Gothic(Tabs[I],50,20.5f,Name,S.Tab==I || Hot(Tabs[I],50,74)?Bone:Steel,138,true,true);
        const float W=FMath::Min(138.f,PryorsDrumMenu::FPen::Width(Name,20.5f,PryorsType::EFace::Name));
        if (I==S.Tab) Stamp(Pen,EMark::Stroke,Tabs[I]-W*.5f-10,73,W+22,22,Bone);
    }
    Pen.Label(1168,50,20,FString::Printf(TEXT("%02d"),S.Row()+1),Bone,32,true,true);
    Pen.Label(1203,50,20,FString::Printf(TEXT("/  %02d"),S.Count()),Steel,44,true,true);
    if (S.Time<S.Duration) return;
    if (!CollectionReady()) Pen.Label(640,350,22,S.bFailed || S.Parked==Cars[S.Selected[1]] ? TEXT("Model unavailable"):TEXT("Loading model"),Steel,400,true,true);
    const int32 I=S.Row();
    FString Name,Detail;
    if (S.Tab==0) { const auto D=PryorsCollectionWeapons::Appearance(Weapons[I]); Name=D.Name; Detail=S.CurrentLook()==PryorsLook ? TEXT("PRYORS") : S.CurrentLook() ? S.FinishName() : D.Finish; }
    else if (S.Tab==1) { Name=APryorsCar::FleetName(Cars[I]); Detail=FString::Printf(TEXT("%d km/h"),Speeds[I]); }
    else { Name=Gear[I]; Detail=I==1 ? TEXT("Tools"):TEXT("Medical"); }
    const float Slide=10*(1-FMath::SmoothStep(0.f,.42f,S.Arrival));
    Pen.Label(58,618+Slide,17,Upper(Detail),Steel,400,false,true);
    Pen.Gothic(58,655+Slide,50,Name,Bone,420,false,true);
    if (const auto Choice=S.Looks();!Choice.IsEmpty())
    {
        const float Y=S.LooksY+Slide;
        const int32 Worn=S.CurrentLook();
        PryorsKeyArt::Key(Pen,58,Y,21,21,13,TEXT("F"),A);
        for (const auto& Look:Choice)
        {
            const bool bOn=Look.Skin==Worn;
            Pen.Gothic(Look.X,Y,S.LookPx,Look.Name,bOn || Hot(Look.X+Look.Wide*.5f,Y,Look.Wide*.5f+15)?Bone:Steel,0,false,true);
            if (bOn) Stamp(Pen,EMark::Stroke,Look.X-6,Y+13,Look.Wide+14,16,Bone);
        }
    }
    for (int32 Dash=0;Dash<S.Count();++Dash)
    {
        const float X=S.DashX(Dash),W=S.DashSize(Dash),Paint=S.Painted(Dash);
        const bool bHot=FMath::Abs(Cursor.X-X)<(W+S.DashGap)*.5f && FMath::Abs(Cursor.Y-653)<20;
        if (Paint<1) Pen.Box(X-W*.5f,651,W,4,(bHot ? Bone : Steel).CopyWithNewOpacity(A*(1-Paint)));
        if (Paint>0) Stamp(Pen,EMark::Stroke,X-W*.5f-1,646,W+2,21,Bone.CopyWithNewOpacity(A*Paint));
    }
    for (float Sign:{-1.f,1.f})
    {
        const float X=640+Sign*S.Arrow();
        Pen.Line({{X-5*Sign,641},{X+5*Sign,653},{X-5*Sign,665}},Hot(X,653,20)?Bone:Steel,4);
    }
    if (S.HasFilm())
    {
        PryorsKeyArt::Key(Pen,977,580,57,21,13,TEXT("Space"),A);
        Pen.Gothic(1044,580,17,TEXT("Fire"),Hot(1041,580,77) || S.Trigger.IsValid()?Bone:Steel,70,false,true);
        PryorsKeyArt::Key(Pen,1127,580,21,21,13,TEXT("R"),A);
        Pen.Gothic(1157,580,17,TEXT("Reload"),Hot(1177,580,57) || S.Reload>=0?Bone:Steel,87,false,true);
    }
    Pen.Gothic(1062,645,17,S.bInspect ? TEXT("Put back"):TEXT("Inspect"),Hot(1062,645,59)?Bone:Steel,109,true,true);
    Pen.Gothic(1180,645,17,TEXT("Reset view"),Hot(1180,645,56)?Bone:Steel,102,true,true);
    Pen.Note(1110,670,14,TEXT("Drag to rotate. Scroll to zoom."),Steel,240,true,true);
}
