#include "PryorsCarWorkshop.h"
#include "PryorsCarBench.h"
#include "PryorsCar.h"
#include "PryorsConnection.h"
#include "PryorsPlayerState.h"
#include "PryorsText.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/UObjectIterator.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/HUD.h"
#include "Kismet/GameplayStatics.h"
#include "Widgets/SCompoundWidget.h"
#include "PryorsInk.h"
#include "ImageUtils.h"
#include "UObject/StrongObjectPtr.h"
#include "TimerManager.h"

namespace PryorsCarWorkshop
{
static FString ModelSlot(int32 Model,const FString& Id)
{
    if (Model==APryorsCar::KoukiVariant) return TEXT("Kouki-v1-")+Id;
    return FString::Printf(TEXT("Workshop-v1-%d-%s"),Model,*Id);
}

static FString Slot(APryorsPlayerController& PC,int32 Model)
{
    const auto* PS=PC.GetPlayerState<APryorsPlayerState>();
    const FString Id=PS && !PS->SocialPlayerId.IsEmpty() ? FPaths::MakeValidFileName(PS->SocialPlayerId) :
        FString::Printf(TEXT("Local%d"),PS ? int32(PS->Profile) : 0);
    return ModelSlot(Model,Id);
}

static bool ReadPreset(const UKoukiWorkshopSave* Save,int32 Model,FKoukiBuild& Out)
{
    if (!Save || Save->Version!=1) return false;
    auto Candidate=Save->Build;
    if (!FKoukiBuild::CanPaint(Model)) Candidate.RestoreFactoryPaint();
    if (!Candidate.ValidFor(Model)) return false;
    Out=Candidate;
    return true;
}

static bool Load(APryorsPlayerController& PC,int32 Model,FKoukiBuild& Out)
{
    const FString Key=Slot(PC,Model);
    if (!UGameplayStatics::DoesSaveGameExist(Key,0)) return false;
    auto* Save=Cast<UKoukiWorkshopSave>(UGameplayStatics::LoadGameFromSlot(Key,0));
    return ReadPreset(Save,Model,Out);
}

void LoadLocal(APryorsPlayerController& PC,APryorsCar& Car)
{
    if (!PC.IsLocalController() || !APryorsCar::IsFourWheeled(Car.FleetIndex())) return;
    FKoukiBuild Build;
    if (Load(PC,Car.FleetIndex(),Build)) Car.InstallWorkshop(Build);
}

static bool Parked(APryorsPlayerController& PC,APryorsCar& Car,bool bAdmin=true)
{
    return (bAdmin ? PC.AdminMode() : PryorsCarBench::CanUse(PC,Car)) &&
        Car.GetOwner()==&PC && APryorsCar::IsFourWheeled(Car.FleetIndex()) && !Car.IsAirborne() && !Car.IsOverturned() &&
        !Car.Driver && FMath::Abs(Car.Speed)<=1.f && !Car.Seats() && !Car.HasRemainingRiders();
}

APryorsCar* Find(APryorsPlayerController& PC)
{
    APryorsCar* Best=nullptr;
    const FVector Origin=PC.GetPawn() ? PC.GetPawn()->GetActorLocation() : PC.GetFocalLocation();
    for (TActorIterator<APryorsCar> It(PC.GetWorld());It;++It)
        if (Parked(PC,**It) && !It->WorkshopOperator.IsValid() &&
            (!Best || FVector::DistSquared(Origin,It->GetActorLocation())<FVector::DistSquared(Origin,Best->GetActorLocation())))
            Best=*It;
    return Best;
}

static FText Label(const TCHAR* Key) { return FText::FromString(PryorsText::Show(Key)); }

class SCarWorkshop final : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SCarWorkshop) {}
    SLATE_END_ARGS()
    TWeakObjectPtr<APryorsPlayerController> Player;
    TWeakObjectPtr<APryorsCar> Car;
    TWeakObjectPtr<AActor> LastView;
    TWeakObjectPtr<ACameraActor> Camera;
    TWeakObjectPtr<UGameViewportClient> Viewport;
    FKoukiBuild Draft;
    FText Message;
    int32 Page=2,Model=INDEX_NONE;
    double Azimuth=-60, Distance=490, NextUpdate=0;
    bool bPending=false,bOriginal=false,bClosed=false,bHud=false;
    bool bAdminEntry=false;
    TArray<TWeakObjectPtr<UPrimitiveComponent>> HiddenLifts;
    float EntranceTime=0;
    virtual bool SupportsKeyboardFocus() const override { return true; }
    void View()
    {
        if (!Camera.IsValid() || !Car.IsValid()) return;
        const FVector Centre=Car->GetActorLocation()-FVector(0,0,9);
        const FVector Eye=Centre+Car->GetActorRotation().RotateVector(FRotator(13,Azimuth,0).Vector()*Distance*FMath::Max(1.,APryorsCar::FleetExtent(Model).X/APryorsCar::FleetExtent(APryorsCar::KoukiVariant).X));
        const FRotator Rotation=(Centre-Eye).Rotation();
        const double Offset=-.30;
        Camera->SetActorLocationAndRotation(Eye,Rotation+FRotator(0,FMath::RadiansToDegrees(FMath::Atan(Offset*1.072)),0));
    }
    void ShowBuild()
    {
        bPending=false;
        if (Car.IsValid() && !Car->PreviewWorkshop(bOriginal ? FKoukiBuild{} : Draft))
            Message=Label(TEXT("Could not load the car."));
    }
    void Changed()
    {
        bOriginal=false; bPending=true; Message=FText::GetEmpty();
    }
    virtual void Tick(const FGeometry& G,double Now,float Dt) override
    {
        SCompoundWidget::Tick(G,Now,Dt);
        if (bClosed) return;
        EntranceTime+=Dt;
        SetRenderOpacity(FMath::SmoothStep(.18f,.72f,EntranceTime));
        if (!Player.IsValid() || !Car.IsValid() || !Camera.IsValid() || Car->Driver ||
            FMath::Abs(Car->Speed)>1.f || Car->GetOwner()!=Player.Get() || Car->FleetIndex()!=Model)
        { Close(false); return; }
        if (bSpin) {Azimuth+=Dt*23.;View();}
        if (bPending && Now>=NextUpdate) { ShowBuild(); NextUpdate=Now+.075; }
    }
    void Close(bool bApply)
    {
        if (bClosed) return;
        if (bApply && Player.IsValid() && Car.IsValid())
        {
            if (!Parked(*Player.Get(),*Car.Get(),bAdminEntry) || Car->FleetIndex()!=Model || !Draft.ValidFor(Model)) { Message=Label(TEXT("Park your empty car first")); return; }
            bOriginal=false;
            if (Car->HasAuthority())
            {
                if (!Car->InstallWorkshop(Draft)) { Message=Label(TEXT("Could not load the car.")); return; }
            }
            else
            {
                Car->PreviewWorkshop(Car->InstalledWorkshop);
                Car->ServerWorkshop(Model,Draft);
            }
            auto* Save=NewObject<UKoukiWorkshopSave>();
            Save->Build=Draft;
            if (!UGameplayStatics::SaveGameToSlot(Save,Slot(*Player.Get(),Model),0))
            { Message=Label(TEXT("Save failed")); return; }
        }
        else if (Car.IsValid()) Car->PreviewWorkshop(Car->InstalledWorkshop);
        bClosed=true;
        if (Car.IsValid())
        {
            if (Car->HasAuthority()) Car->HoldForWorkshop(nullptr);
            else Car->ServerWorkshopStand(false);
        }
        if (Player.IsValid())
        {
            for (const auto& Lift:HiddenLifts) Player->HiddenPrimitiveComponents.Remove(Lift);
            Player->SetViewTargetWithBlend(LastView.IsValid()?LastView.Get():Player->GetPawn(),.45f,VTBlend_EaseInOut,2.f,true);
            Player->bShowMouseCursor=false;
            if (auto* HUD=Player->GetHUD()) HUD->bShowHUD=bHud;
            Player->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
            Player->FlushPressedKeys();
        }
        if (Camera.IsValid()) Camera->SetLifeSpan(.55f);
        if (Viewport.IsValid()) Viewport->RemoveViewportWidgetContent(AsShared());
    }
    // Layout and pointer regions use the same coordinates as the approved 1280 x 720 Ink frame.
    enum class ETool : uint8
    {
        Tab, Paint, Colour, Finish, Metal, Rim, Tyre, Wing, Skirts, Lip,
        Fit, ResetFit, RGB, Done, Apply, Load, Reset, Exit, Car, Compare,
        Front, Side, Rear, Spin, Zoom, Light, ResetPaint
    };
    struct FTarget
    {
        ETool Tool;
        int32 Index;
        float X,Y,W,H;
        bool Contains(FVector2D Pt) const { return PryorsPaper::In(Pt,X,Y,W,H); }
        bool Slider() const { return Tool==ETool::Fit || Tool==ETool::RGB; }
    };
    mutable TArray<FTarget> Targets;
    TStrongObjectPtr<UTexture2D> Photos[6];
    int32 Zone=-1, Focus=-1, LastPaint=0;
    bool bTurning=false,bSpin=false,bDim=false;
    double Switched=0;
    TOptional<FTarget> Drag;
    FVector2D Pointer{-1,-1};
    static float ScaleFor(const FGeometry& G)
    {
        const auto Size=G.GetLocalSize();
        return FMath::Max(.01f,FMath::Min(float(Size.X)/1280.f,float(Size.Y)/720.f));
    }
    static FVector2D Local(const FGeometry& G,const FPointerEvent& E)
    {
        const double Scale=ScaleFor(G);
        return (G.AbsoluteToLocal(E.GetScreenSpacePosition())-G.GetLocalSize()*.5)/Scale+FVector2D(640,360);
    }
    static FString Upper(const TCHAR* Key) { return PryorsType::Upper(PryorsText::Show(Key)); }
    static const TCHAR* Area(int32 I)
    {
        static const TCHAR* Names[]={TEXT("Main colour"),TEXT("Second colour"),TEXT("Side reflection"),TEXT("Trim"),TEXT("Rims"),TEXT("Interior")};
        return Names[I];
    }
    static const FColor& Swatch(const FKoukiBuild& B,int32 I)
    {
        const FColor* Colours[]={&B.Body,&B.Secondary,&B.Side,&B.Trim,&B.Rims,&B.Interior};
        return *Colours[I];
    }
    struct FRange { int32 Value,Low,High; };
    FRange Range(ETool Tool,int32 I) const
    {
        if (Tool==ETool::RGB)
        {
            const FColor C=Swatch(Draft,FMath::Max(0,Zone));
            return {I==0?int32(C.R):I==1?int32(C.G):int32(C.B),0,255};
        }
        const FKoukiAxle& A=I%2 ? Draft.Rear : Draft.Front;
        switch(I/2)
        {
            case 0:return {A.Height,FKoukiBuild::MinHeight(Model,I==0,A.Camber),FKoukiBuild::MaxLift(Model,I==0)};
            case 1:return {A.Width,FKoukiBuild::MinWidth(Model,I==2),FKoukiBuild::MaxWidth(Model,I==2)};
            case 2:return {A.Diameter,-10,FKoukiBuild::MaxDiameter(Model,I==4)};
            default:
                const int32 Limit=FKoukiBuild::MaxCamber(Model,I==6);
                return {A.Camber,-Limit,FMath::Min(20,Limit)};
        }
    }
    void Adjust(const FTarget& T,int32 Step)
    {
        const auto R=Range(T.Tool,T.Index);
        const int32 V=FMath::Clamp(Step ? R.Value+Step : FMath::RoundToInt(R.Low+(Pointer.X-T.X)/T.W*(R.High-R.Low)),R.Low,R.High);
        if (T.Tool==ETool::RGB && Zone>=0)
        {
            FColor* Colours[]={&Draft.Body,&Draft.Secondary,&Draft.Side,&Draft.Trim,&Draft.Rims,&Draft.Interior};
            FColor& C=*Colours[Zone];
            if (!T.Index) C.R=V; else if (T.Index==1) C.G=V; else C.B=V;
            Draft.Paint=6;
        }
        else if (T.Tool==ETool::Fit)
        {
            FKoukiAxle& A=T.Index%2 ? Draft.Rear : Draft.Front;
            switch(T.Index/2)
            {
                case 0:A.Height=V;break;
                case 1:A.Width=V;break;
                case 2:A.Diameter=V;break;
                default:A.Camber=V;A.Height=FMath::Max(A.Height,FKoukiBuild::MinHeight(Model,T.Index==6,V));break;
            }
        }
        Changed();
    }
    void Switch(int32 I)
    {
        if (I==2 && !FKoukiBuild::CanPaint(Model)) return;
        Page=I;Zone=-1;Focus=-1;Drag.Reset();Switched=FPlatformTime::Seconds();
    }
    void Activate(FTarget T,int32 Step=1)
    {
        if (!FKoukiBuild::CanPaint(Model) && (T.Tool==ETool::Paint || T.Tool==ETool::Colour ||
            T.Tool==ETool::Finish || T.Tool==ETool::Metal || T.Tool==ETool::RGB || T.Tool==ETool::ResetPaint)) return;
        if (T.Slider()) { Adjust(T,Step);return; }
        switch(T.Tool)
        {
            case ETool::Tab:Switch(T.Index);return;
            case ETool::Paint:LastPaint=T.Index;Draft.Preset(T.Index);Zone=-1;break;
            case ETool::Colour:Zone=T.Index;Focus=-1;return;
            case ETool::Done:Zone=-1;Focus=-1;return;
            case ETool::Finish:Draft.Finish=(Draft.Finish+5+Step)%5;Draft.Paint=6;break;
            case ETool::Metal:Draft.bMetal=!Draft.bMetal;Draft.Paint=6;break;
            case ETool::Rim:Draft.Rim=(Draft.Rim+3+Step)%3;break;
            case ETool::Tyre:Draft.Tire=1-Draft.Tire;break;
            case ETool::Wing:Draft.bSpoiler=!Draft.bSpoiler;break;
            case ETool::Skirts:Draft.bSkirts=!Draft.bSkirts;break;
            case ETool::Lip:Draft.bLip=!Draft.bLip;break;
            case ETool::ResetFit:Draft.Front={};Draft.Rear={};break;
            case ETool::ResetPaint:Draft.Preset(LastPaint);break;
            case ETool::Apply:Close(true);return;
            case ETool::Load:
                if (!Player.IsValid() || !Load(*Player.Get(),Model,Draft)) {Message=Label(TEXT("No saved setup"));return;}
                LastPaint=Draft.Paint<6?Draft.Paint:0;Zone=-1;break;
            case ETool::Reset:Draft={};LastPaint=0;Zone=-1;break;
            case ETool::Exit:Close(false);return;
            case ETool::Car:case ETool::Compare:
                bOriginal=T.Tool==ETool::Compare && !bOriginal;ShowBuild();return;
            case ETool::Light:
                bDim=T.Index!=0;
                if (Camera.IsValid())
                    if (auto* Light=Camera->FindComponentByClass<UPointLightComponent>()) Light->SetIntensity(bDim?480:4200);
                return;
            case ETool::Spin:bSpin=!bSpin;return;
            case ETool::Zoom:Distance=Distance>400?360:490;View();return;
            case ETool::Front:case ETool::Side:case ETool::Rear:
                bSpin=false;Azimuth=T.Tool==ETool::Front?-48:T.Tool==ETool::Side?-90:-140;View();return;
        }
        Changed();
    }
    virtual FReply OnPreviewKeyDown(const FGeometry& G,const FKeyEvent& E) override
    {
        const FKey K=E.GetKey();
        if (K==EKeys::Escape) { if (Zone>=0) Zone=-1;else Close(false); }
        else if (K==EKeys::One || K==EKeys::Two || K==EKeys::Three) Switch(K==EKeys::One?0:K==EKeys::Two?1:2);
        else if (K==EKeys::Tab || K==EKeys::Up || K==EKeys::Down)
        {
            const int32 N=Targets.Num();
            if (N) Focus=(Focus+N+((K==EKeys::Up || E.IsShiftDown())?-1:1))%N;
        }
        else if (K==EKeys::Left || K==EKeys::Right)
        {
            const int32 D=K==EKeys::Left?-1:1;
            if (Targets.IsValidIndex(Focus)) Activate(Targets[Focus],D);
            else {bSpin=false;Azimuth+=D*5;View();}
        }
        else if ((K==EKeys::Enter || K==EKeys::SpaceBar) && Targets.IsValidIndex(Focus)) Activate(Targets[Focus]);
        else return SCompoundWidget::OnPreviewKeyDown(G,E);
        return FReply::Handled();
    }
    virtual FReply OnMouseButtonDown(const FGeometry& G,const FPointerEvent& E) override
    {
        Pointer=Local(G,E);Focus=-1;
        if (E.GetEffectingButton()!=EKeys::LeftMouseButton && E.GetEffectingButton()!=EKeys::RightMouseButton) return FReply::Handled();
        for (const auto& T:Targets) if (T.Contains(Pointer))
        {
            if (T.Slider()) {Drag=T;Adjust(T,0);return FReply::Handled().CaptureMouse(AsShared());}
            Activate(T,E.GetEffectingButton()==EKeys::RightMouseButton?-1:1);
            return FReply::Handled();
        }
        if (Pointer.X>410) {bTurning=true;bSpin=false;return FReply::Handled().CaptureMouse(AsShared());}
        return FReply::Handled();
    }
    virtual FReply OnMouseButtonUp(const FGeometry&,const FPointerEvent&) override
    {
        bTurning=false;Drag.Reset();return FReply::Handled().ReleaseMouseCapture();
    }
    virtual void OnMouseCaptureLost(const FCaptureLostEvent& E) override
    {
        bTurning=false;Drag.Reset();SCompoundWidget::OnMouseCaptureLost(E);
    }
    virtual FReply OnMouseMove(const FGeometry& G,const FPointerEvent& E) override
    {
        const auto Before=Pointer;Pointer=Local(G,E);
        if (Drag.IsSet()) Adjust(Drag.GetValue(),0);
        else if (bTurning) {Azimuth-=(Pointer.X-Before.X)*.4;View();}
        return FReply::Handled();
    }
    virtual FReply OnMouseWheel(const FGeometry& G,const FPointerEvent& E) override
    {
        Pointer=Local(G,E);
        for (const auto& T:Targets) if (T.Slider() && T.Contains(Pointer))
        {Adjust(T,E.GetWheelDelta()>0?1:-1);return FReply::Handled();}
        Distance=FMath::Clamp(Distance-E.GetWheelDelta()*24.,280.,810.);View();
        return FReply::Handled();
    }
    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,
        int32 Layer,const FWidgetStyle&,bool) const override
    {
        using namespace PryorsInk;
        Targets.Reset();
        if (bClosed || EntranceTime<=.18f) return Layer;
        const float S=ScaleFor(G);
        PryorsPaper::FPaper P(G,Out,Layer,S,nullptr);
        const float Left=-P.Origin.X/S, Top=-P.Origin.Y/S;
        const float W=1280-2*Left,H=720-2*Top;
        const float Entry=FMath::SmoothStep(.18f,.72f,EntranceTime);
        P.Origin.X-=S*440*(1-Entry);
        const auto Clear=FLinearColor(Ink.R,Ink.G,Ink.B,0);
        P.Box(Left,Top,360-Left,H,Ink);
        P.Shade(360,Top,145,H,Ink,Clear,true);
        P.Shade(360,Top,W-360,140-Top,Ink,Clear);
        P.Shade(360,490,W-360,230-Top,Clear,Ink);
        auto Hit=[&](ETool Tool,int32 I,float X,float Y,float Width,float Height)
        {
            const int32 ID=Targets.Add(FTarget{Tool,I,X,Y,Width,Height});
            return ID==Focus || Targets[ID].Contains(Pointer);
        };
        auto Word=[&](ETool Tool,int32 I,float X,float Y,float Width,const TCHAR* Key,bool Selected=false,float Size=18)
        {
            const bool Hot=Hit(Tool,I,X,Y-18,Width,36);
            P.Label(X+Width*.5f,Y,Size,Upper(Key),Hot||Selected?Bone:Steel,Width-5,true,true);
            if (Selected || Hot)
            {
                const float Q=Tool==ETool::Tab ? FMath::Clamp(float(FPlatformTime::Seconds()-Switched)/.3f,0.f,1.f) : 1.f;
                Stamp(P,EMark::Stroke,X+2,Y+8,Width-4,17,Bone,Q);
            }
        };
        P.Label(45,55,17,Upper(bAdminEntry?TEXT("Administration"):TEXT("Home workshop")),Steel,340);
        P.Label(44,95,46,Upper(APryorsCar::FleetName(Model)),Bone,340);
        Word(ETool::Tab,0,40,167,68,TEXT("Parts"),Page==0,20);
        Word(ETool::Tab,1,118,167,92,TEXT("Tuning"),Page==1,20);
        if (FKoukiBuild::CanPaint(Model)) Word(ETool::Tab,2,220,167,88,TEXT("Paint"),Page==2,20);
        auto Line=[&](ETool Tool,int32 I,float Y,const TCHAR* Key,const TCHAR* Value,const FColor* Colour=nullptr)
        {
            const bool Hot=Hit(Tool,I,45,Y-18,342,36);
            P.Label(45,Y,18,Key,Hot?FLinearColor::White:Bone,170);
            if (Colour)
            {
                Stamp(P,EMark::Dab,323,Y-11,64,26,Hot?Bone:Steel);
                Stamp(P,EMark::Dab,325,Y-10,60,24,FLinearColor::FromSRGBColor(*Colour));
            }
            else
            {
                P.Label(293,Y,17,Upper(Value),Hot?FLinearColor::White:Bone,145,true);
                P.Chevron(379,Y,1,Hot?Bone:Steel);
            }
            P.Box(45,Y+18,342,1,FLinearColor(Bone.R,Bone.G,Bone.B,Hot?.7f:.12f));
        };
        auto Slider=[&](ETool Tool,int32 I,float X,float Y,float Length)
        {
            const auto R=Range(Tool,I);
            const float Fraction=float(R.Value-R.Low)/FMath::Max(1,R.High-R.Low);
            const bool Hot=Hit(Tool,I,X,Y-14,Length,28);
            P.Box(X,Y-2,Length,5,Steel,2);
            P.Box(X,Y-2,Length*Fraction,5,Bone,2);
            const float Radius=Hot?7:5;
            P.Box(X+Length*Fraction-Radius,Y-Radius,2*Radius,2*Radius,Bone,Radius);
        };
        if (Page==0)
        {
            static const TCHAR* Rims[]={TEXT("Original"),TEXT("Five spokes"),TEXT("Split spokes")};
            Line(ETool::Rim,0,231,TEXT("Rims"),Rims[Draft.Rim]);
            Line(ETool::Tyre,0,285,TEXT("Tyres"),Draft.Tire?TEXT("Sport"):TEXT("Original"));
            if (FKoukiBuild::HasWing(Model)) Line(ETool::Wing,0,339,TEXT("GT wing"),Draft.bSpoiler?TEXT("On"):TEXT("Off"));
            Line(ETool::Skirts,0,393,TEXT("Side skirts"),Draft.bSkirts?TEXT("On"):TEXT("Off"));
            Line(ETool::Lip,0,447,TEXT("Front lip"),Draft.bLip?TEXT("On"):TEXT("Off"));
        }
        else if (Page==1)
        {
            P.Label(45,218,17,Upper(TEXT("Front")),Steel);
            P.Label(225,218,17,Upper(TEXT("Rear")),Steel);
            static const TCHAR* Names[]={TEXT("Ride height"),TEXT("Tyre width"),TEXT("Rim diameter"),TEXT("Camber")};
            for (int32 I=0;I<8;++I)
            {
                const float X=I%2?225:45,Y=247+(I/2)*73;
                if (!(I%2)) P.Label(45,Y,17,Names[I/2],Bone);
                const int32 V=Range(ETool::Fit,I).Value;
                const FString Text=I<4?FString::Printf(TEXT("%+d mm"),V):FString::Printf(TEXT("%+.1f%s"),V*.1,I<6?TEXT("″"):TEXT("°"));
                P.Label(X,Y+22,16,Text,Bone,148);
                Slider(ETool::Fit,I,X,Y+42,160);
            }
            Word(ETool::ResetFit,0,40,551,145,TEXT("Reset tuning"),false,16);
        }
        else if (Zone>=0)
        {
            const FColor& C=Swatch(Draft,Zone);
            P.Label(45,230,21,Upper(Area(Zone)),Bone,245);
            Stamp(P,EMark::Dab,305,214,80,40,FLinearColor::FromSRGBColor(C));
            static const TCHAR* Labels[]={TEXT("Red"),TEXT("Green"),TEXT("Blue")};
            for (int32 I=0;I<3;++I)
            {
                const float Y=292+I*65;
                P.Label(45,Y,18,Labels[I],Bone);
                P.Label(344,Y,18,FString::FromInt(Range(ETool::RGB,I).Value),Bone);
                Slider(ETool::RGB,I,45,Y+26,340);
            }
            Word(ETool::Done,0,44,503,94,TEXT("Done"),true);
        }
        else
        {
            static const TCHAR* Finishes[]={TEXT("Gloss"),TEXT("Metallic"),TEXT("Matte"),TEXT("Satin"),TEXT("Colour shift")};
            float Y=223;
            auto Colour=[&](int32 I){Line(ETool::Colour,I,Y,Area(I),nullptr,&Swatch(Draft,I));Y+=38;};
            Colour(0);
            Colour(1);
            Line(ETool::Finish,0,Y,TEXT("Finish"),Finishes[Draft.Finish]);Y+=38;
            if (Draft.Finish==4) Colour(2);
            Colour(3);Colour(4);
            Line(ETool::Metal,0,Y,TEXT("Rim finish"),Draft.bMetal?TEXT("Metal"):TEXT("Painted"));Y+=38;
            Colour(5);
            Word(ETool::ResetPaint,0,40,Y+12,75,TEXT("Reset"),false,16);
        }
        const bool ApplyHot=Hit(ETool::Apply,0,43,594,172,46);
        Stamp(P,EMark::Paint,42,594,175,76,Bone,1,ApplyHot?1:.63f);
        P.Label(129,616,18,Upper(TEXT("Apply and save")),Ink,155,true);
        Word(ETool::Load,0,226,616,83,TEXT("Load"),false,16);
        Word(ETool::Reset,0,318,616,75,TEXT("Reset"),false,16);
        P.Note(45,669,14,Message.ToString(),Steel,338);
        if (Entry<.96f) return Layer;
        Word(ETool::Car,0,438,57,62,TEXT("Car"),!bOriginal);
        Word(ETool::Compare,0,511,57,98,TEXT("Compare"),bOriginal);
        Word(ETool::Light,0,990,57,54,TEXT("Day"),!bDim);
        Word(ETool::Light,1,1054,57,62,TEXT("Night"),bDim);
        Stamp(P,EMark::Key,1174,43,35,32,Bone);
        P.Label(1191,56,15,TEXT("ESC"),Ink,28,true);
        Word(ETool::Exit,0,1207,57,58,TEXT("Exit"));
        Hit(ETool::Exit,0,1174,43,34,32);
        static const TCHAR* PaintNames[]={TEXT("Original"),TEXT("Azulejo"),TEXT("Wine"),TEXT("Eucalyptus"),TEXT("Yolk"),TEXT("Tide")};
        for (int32 I=0;FKoukiBuild::CanPaint(Model) && I<6;++I)
        {
            const float X=427+I*128;
            const bool Selected=Draft.Paint==I && !bOriginal;
            const bool Hot=Hit(ETool::Paint,I,X,525,113,99);
            const float Y=Selected||Hot?526:535;
            P.Box(X,Y,113,81,Selected||Hot?Bone:Wet);
            if (Photos[I].IsValid())
            {
                FSlateBrush Brush;
                Brush.SetResourceObject(Photos[I].Get());
                FSlateDrawElement::MakeBox(Out,++Layer,P.At(X+4,Y+4,105,52),&Brush,ESlateDrawEffect::None,FLinearColor::White);
            }
            else
            {
                FKoukiBuild Sample;
                Sample.Preset(I);
                P.Box(X+4,Y+4,105,52,FLinearColor::FromSRGBColor(Sample.Body));
                P.Box(X+4,Y+43,105,13,FLinearColor::FromSRGBColor(Sample.Secondary));
                Stamp(P,EMark::Dab,X+13,Y+17,86,20,FLinearColor::FromSRGBColor(Sample.Trim));
            }
            P.Label(X+56,Y+67,14,Upper(PaintNames[I]),Selected||Hot?Ink:Bone,104,true);
        }
        Word(ETool::Front,0,568,669,80,TEXT("Front"));
        Word(ETool::Side,0,658,669,75,TEXT("Side"));
        Word(ETool::Rear,0,743,669,80,TEXT("Rear"));
        Word(ETool::Spin,0,837,669,84,bSpin?TEXT("Stop"):TEXT("Rotate"),bSpin);
        Word(ETool::Zoom,0,935,669,95,TEXT("Zoom"));
        return Layer;
    }

    void Construct(const FArguments&,APryorsPlayerController* PC,APryorsCar* Vehicle,bool FromAdmin)
    {
        bAdminEntry=FromAdmin;
        Model=Vehicle->FleetIndex();
        if (!FKoukiBuild::CanPaint(Model)) Page=0;
        SetRenderOpacity(0.f);
        Car=Vehicle;Player=PC;LastView=PC->GetViewTarget();Viewport=PC->GetWorld()->GetGameViewport();
        // Only the inspecting player's view hides lift posts. Collision stays intact.
        for (TObjectIterator<UStaticMeshComponent> It;It;++It)
        {
            if (It->GetWorld()!=PC->GetWorld() || !It->GetStaticMesh() ||
                !It->GetStaticMesh()->GetName().EndsWith(TEXT("CarLift"))) continue;
            TWeakObjectPtr<UPrimitiveComponent> Lift(*It);
            if (!PC->HiddenPrimitiveComponents.Contains(Lift))
            {
                PC->HiddenPrimitiveComponents.Add(Lift);
                HiddenLifts.Add(Lift);
            }
        }
        Draft=Car->InstalledWorkshop;
        Camera=PC->GetWorld()->SpawnActor<ACameraActor>();
        if (Camera.IsValid())
        {
            Camera->GetCameraComponent()->SetFieldOfView(94.f);
            Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
            // A movable inspection light follows the camera and is destroyed with it.
            auto* Light=NewObject<UPointLightComponent>(Camera.Get());
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetupAttachment(Camera->GetRootComponent());
            Light->SetRelativeLocation(FVector(230,0,180));
            Light->SetCastShadows(false);
            Light->SetAttenuationRadius(780);
            Light->SetIntensity(4200);
            Light->RegisterComponent();
            View(); PC->SetViewTargetWithBlend(Camera.Get(),.72f,VTBlend_EaseInOut,2.4f,true);
        }
        if (auto* HUD=PC->GetHUD()) { bHud=HUD->bShowHUD; HUD->bShowHUD=false; }
        SetVisibility(EVisibility::Visible);
        SetCanTick(true);
        ForceVolatile(true);
        PryorsInk::Warm();
        LastPaint=Draft.Paint<6?Draft.Paint:0;
        int32 Loaded=0;
        for (int32 I=0; FKoukiBuild::CanPaint(Model) && I<6; ++I)
        {
            const FString Path=FPaths::ProjectContentDir()/(Model==APryorsCar::KoukiVariant ?
                FString::Printf(TEXT("Pryors/Fleet/KoukiMenu/Paint%d.png"),I) :
                FString::Printf(TEXT("Pryors/Fleet/WorkshopMenu/%d/Paint%d.png"),Model,I));
            Photos[I].Reset(FImageUtils::ImportFileAsTexture2D(Path));
            Loaded+=Photos[I].IsValid()?1:0;
        }
        UE_LOG(LogTemp,Display,TEXT("KOUKI menu photos=%d"),Loaded);
    }
};

void Open(APryorsPlayerController& PC,APryorsCar& Car,bool bAdminEntry)
{
    auto* Viewport=PC.GetWorld()->GetGameViewport();
    if (!Viewport || Car.WorkshopOperator.IsValid() || !Parked(PC,Car,bAdminEntry)) return;
    if (Car.HasAuthority()) Car.HoldForWorkshop(&PC);
    else Car.ServerWorkshopStand(true);
    auto Panel=SNew(SCarWorkshop,&PC,&Car,bAdminEntry);
#if WITH_EDITOR
    if (FParse::Param(FCommandLine::Get(),TEXT("FleetWorkshopShots")) && !FKoukiBuild::CanPaint(Car.FleetIndex()))
    {
        using ETool=SCarWorkshop::ETool;
        Panel->Switch(2);
        Panel->Activate({ETool::Paint,4,0,0,0,0});
        Panel->Activate({ETool::Compare,0,0,0,0,0});
        Panel->Activate({ETool::Compare,0,0,0,0,0});
        FKoukiBuild Bad=Panel->Draft;
        Bad.Preset(4);
        Car.ServerWorkshop(Car.FleetIndex(),Bad);
        if (Panel->Page==2 || Panel->Draft.Paint || Car.Workshop.Paint || Car.InstalledWorkshop.Paint)
        {
            UE_LOG(LogTemp,Error,TEXT("WORKSHOP service paint lock failed"));
        }
        else
        {
            UE_LOG(LogTemp,Display,TEXT("WORKSHOP service paint lock PASS"));
        }
    }
#endif
    Viewport->AddViewportWidgetContent(Panel,150);
    PC.bShowMouseCursor=true;
    PC.SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Panel).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    UE_LOG(LogTemp,Display,TEXT("KOUKI workshop open model=%d"),Car.FleetIndex());
}
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWorkshopModelsTest,"Pryors.Vehicles.WorkshopModels",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FWorkshopModelsTest::RunTest(const FString& Parameters)
{
    // Check both localisations against the pilot captions without changing the player's language.
    const TCHAR* Captions[][2]={
        {TEXT("Kouki workshop"),TEXT("Car workshop")},
        {TEXT("Your parked Kouki Touge"),TEXT("Your parked car")},
        {TEXT("Park your empty Kouki first"),TEXT("Park your empty car first")},
        {TEXT("Park your Kouki here"),TEXT("Park your car here")}
    };
    for (const auto& Pair:Captions)
    {
        const FString Caption=PryorsText::Show(Pair[1]);
        TestFalse(TEXT("Fleet caption still names the pilot"),Caption.Contains(TEXT("Kouki")));
        TestTrue(TEXT("Fleet caption replaces pilot"),!Caption.IsEmpty() && Caption!=PryorsText::Show(Pair[0]));
    }
    TSet<FString> Keys;
    for (int32 Model=7;Model<=21;++Model)
    {
        FKoukiBuild Setup;
        const bool Supported=Model!=8 && Model!=9;
        TestEqual(TEXT("Stock eligibility"),Setup.ValidFor(Model),Supported);
        if (!Supported) continue;
        const FString Key=PryorsCarWorkshop::ModelSlot(Model,TEXT("Local0"));
        TestFalse(TEXT("Independent model slot"),Keys.Contains(Key));
        Keys.Add(Key);
        if (Model==14) TestEqual(TEXT("Existing save"),Key,FString(TEXT("Kouki-v1-Local0")));
        Setup.Preset(4);
        if (!FKoukiBuild::CanPaint(Model))
        {
            Setup.Rim=2;
            TestFalse(TEXT("Reject service paint"),Setup.ValidFor(Model));
            Setup.Paint=0;
            TestFalse(TEXT("Reject custom colours without recipe"),Setup.ValidFor(Model));
            auto* Old=NewObject<UKoukiWorkshopSave>();
            Old->Build=Setup;
            Old->Build.Paint=4;
            TestTrue(TEXT("Load service setup"),PryorsCarWorkshop::ReadPreset(Old,Model,Setup));
            TestTrue(TEXT("Migrate service save"),Setup.ValidFor(Model) && Setup.Rim==2);
        }
        Setup.bSpoiler=FKoukiBuild::HasWing(Model);
        Setup.bLip=Setup.bSkirts=true;
        Setup.Tire=1;
        for (int32 Choice=0;Choice<=2;++Choice)
        {
            Setup.Rim=Choice;
            TestTrue(TEXT("Wheel choice"),Setup.ValidFor(Model));
        }
        for (bool Front:{true,false})
        {
            auto& A=Front ? Setup.Front : Setup.Rear;
            A.Camber=-FKoukiBuild::MaxCamber(Model,Front);
            A.Width=FKoukiBuild::MaxWidth(Model,Front);
            A.Diameter=FKoukiBuild::MaxDiameter(Model,Front);
            A.Height=FKoukiBuild::MinHeight(Model,Front,A.Camber);
            TestTrue(TEXT("Full build"),Setup.ValidFor(Model));
            --A.Height;
            TestFalse(TEXT("Beyond arch"),Setup.ValidFor(Model));
            ++A.Height;
            ++A.Width;
            TestFalse(TEXT("Beyond width"),Setup.ValidFor(Model));
            --A.Width;
            ++A.Diameter;
            TestFalse(TEXT("Beyond diameter"),Setup.ValidFor(Model));
            --A.Diameter;
        }
        auto* Save=NewObject<UKoukiWorkshopSave>();
        Save->Build=Setup;
        TArray<uint8> Bytes;
        if (!UGameplayStatics::SaveGameToMemory(Save,Bytes)) return false;
        auto* Copy=Cast<UKoukiWorkshopSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
        if (!Copy || !FKoukiBuild::StaticStruct()->CompareScriptStruct(&Setup,&Copy->Build,0)) return false;
        Setup.Front.Height=FKoukiBuild::MaxLift(Model,true);
        Setup.Rear.Width=FKoukiBuild::MinWidth(Model,false);
        TestTrue(TEXT("Measured limits"),Setup.Front.Height>0 && Setup.Rear.Width<0 && Setup.ValidFor(Model));
        ++Setup.Front.Height;
        TestFalse(TEXT("Beyond lift"),Setup.ValidFor(Model));
        --Setup.Front.Height;
        Setup.Front.Camber=-51;
        TestFalse(TEXT("Invalid camber"),Setup.ValidFor(Model));
        Setup={};
        const FKoukiBuild Stock;
        TestTrue(TEXT("Reset"),FKoukiBuild::StaticStruct()->CompareScriptStruct(&Setup,&Stock,0));
        Setup.bSpoiler=true;
        TestEqual(TEXT("Wing compatibility"),Setup.ValidFor(Model),FKoukiBuild::HasWing(Model));
    }
    return Keys.Num()==13;
}
#endif
