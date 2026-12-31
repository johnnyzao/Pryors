#include "PryorsGetaway.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/ConfigCacheIni.h"

namespace PryorsGetaway
{
    namespace
    {
        constexpr TCHAR Section[]=TEXT("PRYORS.WeaponSkins");
        constexpr TCHAR Key[]=TEXT("KA47Getaway");
        TOptional<bool> Choice;
    }

    bool Selected()
    {
        if (!Choice.IsSet() && GConfig && !GGameUserSettingsIni.IsEmpty())
        {
            bool bWear=false;
            GConfig->GetBool(Section,Key,bWear,GGameUserSettingsIni);
            Choice=bWear;
        }
        return Choice.Get(false);
    }

    void Select(bool bWear)
    {
        Choice=bWear;
#if !UE_BUILD_SHIPPING
        if (FParse::Param(FCommandLine::Get(),TEXT("GetawayTest")) ||
            FParse::Param(FCommandLine::Get(),TEXT("GetawayPlayTest")) ||
            FParse::Param(FCommandLine::Get(),TEXT("GetawayNetTest"))) return;
#endif
        if (!GConfig || GGameUserSettingsIni.IsEmpty()) return;
        GConfig->SetBool(Section,Key,bWear,GGameUserSettingsIni);
        GConfig->Flush(false,GGameUserSettingsIni);
    }
}

bool FPryorsGetaway::Bind(UStaticMeshComponent& Model,UStaticMeshComponent& Body,UStaticMeshComponent& Piece,UStaticMeshComponent& Loose)
{
    auto* Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/KA47/Getaway/M_Getaway"));
    auto* Strip=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/KA47/Getaway/M_GetawayFilm"));
    auto* Spool=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Weapons/KA47/Getaway/SM_GetawayReel"));
    if (!Ink || !Strip || !Spool) return false;
    Film=Piece.CreateDynamicMaterialInstance(0,Strip);
    Discarded=Loose.CreateDynamicMaterialInstance(0,Strip);
    if (!Film.IsValid() || !Discarded.IsValid()) return false;
    Paint=Ink;
    Body.SetMaterial(0,Ink);
    Model.SetMaterial(0,Ink);
    auto* Drop=NewObject<UStaticMeshComponent>(Model.GetOwner());
    Drop->SetupAttachment(&Model);
    Drop->SetStaticMesh(Spool);
    Drop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Drop->SetCanEverAffectNavigation(false);
    Drop->SetCastShadow(false);
    Drop->SetOnlyOwnerSee(Model.bOnlyOwnerSee);
    Drop->SetOwnerNoSee(Model.bOwnerNoSee);
    Drop->SetVisibility(Model.GetVisibleFlag());
    Drop->SetRelativeLocation(FVector(-21.7,.02,-4.36));
    Drop->RegisterComponent();
    Reel=Drop;
    return true;
}

void FPryorsGetaway::Remove(UStaticMeshComponent& Model)
{
    if (Reel.IsValid()) Reel->DestroyComponent();
    if (Paint.IsValid() && Model.GetMaterial(0)==Paint.Get()) Model.SetMaterial(0,nullptr);
}

void FPryorsGetaway::Tick(UStaticMeshComponent& Model,UStaticMeshComponent& Loose,float Phase,float Dt,int32 Rounds,double Shot,bool bNear)
{
    using namespace PryorsGetaway;
    if (!Film.IsValid() || !Reel.IsValid()) return;
    if (bNear!=bNearLast || !bStarted)
    {
        Reel->SetHiddenInGame(!bNear);
        bNearLast=bNear;
    }
    // Keep the observer estimate even when only the opaque distant model is visible.
    const bool bFire=bStarted && Shot>LastShot && Phase<0;
    const bool bSeat=Phase>=Seat && Previous<Seat;
    if (bFire) Seen=FMath::Min(Capacity,Seen+1);
    if (bSeat) Seen=0;
    LastShot=Shot;
    const bool bPhaseChanged=!bStarted || Phase!=Previous;
    Previous=Phase;
    bStarted=true;
    if (!bNear && Phase<0) { Frame=INDEX_NONE; bWasLoose=false; Strike=Glint=0; return; }
    static const FName FrameKey(TEXT("Frame")),PhaseKey(TEXT("ReloadPhase")),StrikeKey(TEXT("Strike")),GlintKey(TEXT("Glint"));
    const int32 Next=Rounds<0 ? Seen : FMath::Clamp(Capacity-Rounds,0,Capacity);
    const bool bInit=Frame==INDEX_NONE;
    if (!Loose.bHiddenInGame && !bWasLoose && Discarded.IsValid())
        Discarded->SetScalarParameterValue(FrameKey,float(bInit ? Next : Frame));
    bWasLoose=!Loose.bHiddenInGame;
    if (Frame!=Next)
    {
        Frame=Next;
        Film->SetScalarParameterValue(FrameKey,float(Frame));
    }
    if (bInit || bPhaseChanged) Film->SetScalarParameterValue(PhaseKey,Phase<0 ? 1.f : Phase);
    const float D=FMath::Clamp(Dt,0.f,.06667f);
    if (bFire || Strike>0 || bInit)
    {
        Strike=bFire ? 1.f : FMath::Max(0.f,Strike-Dt/.142f);
        Film->SetScalarParameterValue(StrikeKey,Strike*Strike);
    }
    if (bSeat || Glint>0 || bInit)
    {
        Glint=bSeat ? 1.f : FMath::Max(0.f,Glint-Dt/.334f);
        Film->SetScalarParameterValue(GlintKey,Glint);
    }
    if (!bNear || !Model.GetVisibleFlag()) return;
    const FVector Down=Model.GetComponentTransform().InverseTransformVectorNoScale(-FVector::UpVector);
    const bool bMoved=!Down.Equals(LastDown,.0005);
    if (!bInit && !bMoved && !bFire && !bSeat && FMath::Abs(Speed)<.002f)
    {
        const double Pull=Down.X*FMath::Cos(Angle)+Down.Z*FMath::Sin(Angle);
        if (FMath::Abs(Pull)<.0005 || (Angle<=-.87f && Pull<0) || (Angle>=1.05f && Pull>0)) return;
    }
    if (bMoved && !LastDown.IsZero()) Speed+=float(FMath::Clamp(Down.X-LastDown.X,-.17,.17))*5.f;
    LastDown=Down;
    if (bFire) Speed+=.74f;
    if (bSeat) Speed+=1.55f;
    for (int32 I=0;I<6;++I)
    {
        const float Torque=float(Down.X*FMath::Cos(Angle)+Down.Z*FMath::Sin(Angle));
        Speed+=(121*Torque-5.1f*Speed)*D/6;
        Angle=FMath::Clamp(Angle+Speed*D/6,-.87f,1.05f);
    }
    if ((Angle<=-.87f && Speed<0) || (Angle>=1.05f && Speed>0)) Speed=0;
    Reel->SetRelativeRotation(FRotator(FMath::RadiansToDegrees(Angle),10.3+29.2*Angle,-34.4*Down.Y));
}
