#include "PryorsWorkshopBuild.h"
#include "PryorsCar.h"
#include "PryorsConnection.h"
#include "LotFourAudio.h"

void FKoukiBuild::Preset(int32 Index)
{
    struct FRecipe { uint32 Main,Roof,Shift,Stripe,Wheel,Cabin; int32 Surface; bool Metallic; };
    static constexpr FRecipe Recipes[]={
        {0xf7ead5,0xf7ead5,0x8a5cff,0xad3b40,0xa0a4aa,0x414d59,0,true},
        {0x0f3fa8,0xf3efe2,0x2fd0ff,0xf3efe2,0xeeeae0,0xb9b29f,0,false},
        {0x7a0f22,0x17090c,0xff7a3c,0xd3b27a,0xd9dce0,0xa8683a,1,true},
        {0x5f6f55,0x23271f,0xc9b36a,0xe07a2c,0x94785a,0x6b5a42,2,true},
        {0xf2a900,0x121314,0xff5a1f,0x121314,0x15161a,0x2a2c30,3,false},
        {0x0aa595,0x0c0f16,0x7a22d8,0xb48cff,0x3b3f4c,0x5a3f8c,4,true}
    };
    Paint=FMath::Clamp(Index,0,5);
    const auto& R=Recipes[Paint];
    auto RGB=[](uint32 V){return FColor(uint8(V>>16),uint8(V>>8),uint8(V),255);};
    Body=RGB(R.Main); Secondary=RGB(R.Roof); Side=RGB(R.Shift);
    Trim=RGB(R.Stripe); Rims=RGB(R.Wheel); Interior=RGB(R.Cabin);
    Finish=R.Surface; bMetal=R.Metallic;
}

bool FKoukiBuild::ValidFor(int32 Model) const
{
    if (!APryorsCar::IsFourWheeled(Model) || !Valid()) return false;
    if (Model==APryorsCar::KoukiVariant) return true;
    if (!CanPaint(Model))
    {
        const FKoukiBuild Original;
        if (Paint || Finish || Body!=Original.Body || Secondary!=Original.Secondary || Side!=Original.Side ||
            Trim!=Original.Trim || Rims!=Original.Rims || Interior!=Original.Interior || bMetal!=Original.bMetal) return false;
    }
    const auto Fits=[Model](const FKoukiAxle& A,bool FrontAxle)
    {
        if (!A.Height && !A.Width && !A.Diameter && !A.Camber) return true;
        const int32 Limit=MaxCamber(Model,FrontAxle);
        return A.Height>=MinHeight(Model,FrontAxle,A.Camber) && A.Height<=MaxLift(Model,FrontAxle) &&
            A.Width>=MinWidth(Model,FrontAxle) && A.Width<=MaxWidth(Model,FrontAxle) &&
            A.Diameter<=MaxDiameter(Model,FrontAxle) && A.Camber>=-Limit && A.Camber<=FMath::Min(20,Limit);
    };
    return Fits(Front,true) && Fits(Rear,false) && (!bSpoiler || HasWing(Model));
}

bool APryorsCar::PreviewWorkshop(const FKoukiBuild& Build)
{
    if (!Build.ValidFor(FleetVariant)) return false;
    const FKoukiBuild Old=Workshop;
    Workshop=Build;
    if (!FleetReady || !FApp::CanEverRender() || GetNetMode()==NM_DedicatedServer) return true;
    if ((FleetVariant!=KoukiVariant && (Old.Paint==0)!=(Build.Paint==0)) || Old.Rim!=Build.Rim || Old.Tire!=Build.Tire || Old.bSpoiler!=Build.bSpoiler ||
        Old.bSkirts!=Build.bSkirts || Old.bLip!=Build.bLip ||
        Old.Front.Diameter!=Build.Front.Diameter || Old.Rear.Diameter!=Build.Rear.Diameter)
    {
        if (ApplyFleetVariant(FleetVariant)) return true;
        Workshop=Old;
        return false;
    }
    if (Old.Paint!=Build.Paint || Old.Finish!=Build.Finish || Old.Body!=Build.Body ||
        Old.Secondary!=Build.Secondary || Old.Side!=Build.Side || Old.Trim!=Build.Trim ||
        Old.Rims!=Build.Rims || Old.Interior!=Build.Interior || Old.bMetal!=Build.bMetal) ApplyCoat();
    return true;
}

void APryorsCar::OnRep_Workshop()
{
    if (IsFourWheeled(FleetVariant)) PreviewWorkshop(InstalledWorkshop);
    else Workshop=InstalledWorkshop; // The variant may arrive in the same initial bunch.
}

bool APryorsCar::InstallWorkshop(const FKoukiBuild& Build)
{
    if (!HasAuthority() || Driver || Seats() || HasRemainingRiders() || FMath::Abs(Speed)>1.f ||
        !PreviewWorkshop(Build)) return false;
    const FKoukiBuild Before=InstalledWorkshop;
    InstalledWorkshop=Build;
    ForceNetUpdate();
    // Loading an existing save, browsing parts and replaying replication are silent.
    if (WorkshopOperator.IsValid() && WorkshopOperator.Get()==GetOwner())
    {
        const auto AxleChanged=[](const FKoukiAxle& A,const FKoukiAxle& B)
        {
            return A.Diameter!=B.Diameter || A.Camber!=B.Camber || A.Width!=B.Width || A.Height!=B.Height;
        };
        const bool FrontChanged=AxleChanged(Before.Front,Build.Front);
        const bool RearChanged=AxleChanged(Before.Rear,Build.Rear);
        const bool NewWheels=Before.Rim!=Build.Rim || Before.Tire!=Build.Tire;
        if (Before.Body!=Build.Body || Before.Secondary!=Build.Secondary || Before.Side!=Build.Side ||
            Before.Trim!=Build.Trim || Before.Rims!=Build.Rims || Before.Interior!=Build.Interior ||
            Before.Finish!=Build.Finish || Before.bMetal!=Build.bMetal)
            VehicleContactSound(LotFourAudio::Paint,GetActorTransform().TransformPosition(FVector(0.,-CollisionExtent().Y,10.)));
        if (FrontChanged || RearChanged || NewWheels)
        {
            const FVector Hub=WheelHub(FrontChanged || NewWheels ? 0 : 2);
            VehicleContactSound(LotFourAudio::Wrench,GetActorTransform().TransformPosition(Hub-FVector(0.,0.,59.)));
        }
    }
    UE_LOG(LogTemp,Display,TEXT("KOUKI installed rim=%d tire=%d paint=%d height=%d/%d camber=%d/%d"),
        Build.Rim,Build.Tire,Build.Paint,Build.Front.Height,Build.Rear.Height,Build.Front.Camber,Build.Rear.Camber);
    return true;
}

void APryorsCar::HoldForWorkshop(AController* Operator)
{
    if (!HasAuthority()) return;
    if (Operator)
    {
        if (WorkshopOperator.IsValid() || Operator!=GetOwner() || !IsFourWheeled(FleetVariant) ||
            Driver || Seats() || HasRemainingRiders() || IsAirborne() || IsOverturned() || FMath::Abs(Speed)>1.f) return;
        WorkshopAnchor=GetActorTransform();
        Speed=0; Brake=true; ClearContact(); ResetMotion();
    }
    WorkshopOperator=Operator;
    ForceNetUpdate();
}

void APryorsCar::ServerWorkshopStand_Implementation(bool bEngage)
{
    auto* PC=Cast<APryorsPlayerController>(GetOwner());
    if (PC && (!bEngage || PC->AdminMode())) HoldForWorkshop(bEngage ? PC : nullptr);
}

void APryorsCar::ServerWorkshop_Implementation(int32 Model,const FKoukiBuild& Build)
{
    auto* PC=Cast<APryorsPlayerController>(GetOwner());
    if (!PC || !PC->AdminMode() || WorkshopOperator.Get()!=PC || Model!=FleetVariant || !Build.ValidFor(Model)) return;
    if (!InstallWorkshop(Build)) PC->CityNotice(TEXT("Park your empty car first"),true);
}
