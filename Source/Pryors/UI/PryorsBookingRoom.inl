#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "PryorsSkinSample.h"
#include "GameFramework/PlayerController.h"
#include "PryorsMenuScene.h"
#include "PryorsFitting.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SpotLightComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "Containers/Ticker.h"
#include "Widgets/Images/SImage.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Components/AudioComponent.h"
#include "PryorsSfx.h"
#include "Slate/WidgetRenderer.h"
#include "Widgets/SLeafWidget.h"

#include "PryorsExpression.h"
#include "PryorsSupportGrip.h"

struct FPryorsBookingRoom;
namespace BookingSet
{
    bool Build(FPryorsBookingRoom& Room);
}
namespace BookingLight
{
    bool Open(FPryorsBookingRoom& Room);
    void Advance(FPryorsBookingRoom& Room, float Time, float Live);
    void Grade(FPostProcessSettings& Look, float Time);
}

namespace BookingRoom
{
    class SPrint : public SLeafWidget
    {
    public:
        SLATE_BEGIN_ARGS(SPrint) {}
            SLATE_ARGUMENT(FString,Line)
            SLATE_ARGUMENT(bool,Chart)
            SLATE_ARGUMENT(UTexture2D*,Plaster)
        SLATE_END_ARGS()
        void Construct(const FArguments& Args)
        {
            Line=Args._Line;
            if (!Line.IsEmpty()) Line[0]=FChar::ToUpper(Line[0]);
            Chart=Args._Chart;
            Plaster=Args._Plaster;
        }
        FVector2D ComputeDesiredSize(float) const override { return FVector2D(1280,720); }
        int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,
            int32 Layer,const FWidgetStyle&,bool) const override
        {
            using namespace PryorsInk;
            const PryorsPaper::FPaper P(G,Out,Layer,Chart ? 2.f/2.2f : 1.f,nullptr);
            if (!Chart) P.Box(0,0,1280,720,Ink);
            if (Chart)
            {
                FSlateBrush Render;
                Render.SetResourceObject(Plaster);
                FSlateDrawElement::MakeBox(Out,++Layer,P.At(-768,-432,2816,1584),&Render,ESlateDrawEffect::None,FLinearColor::White);
                for (int I=0;I<=60;++I)
                {
                    float Y=670-I*10;
                    float W=I%5 ? 43 : 1050;
                    P.Box(115,Y,W,I%5 ? 1 : 3,Ink);
                    if (I%5) P.Box(1165-W,Y,W,1,Ink);
                    else for (float X : {70.f,1210.f}) P.Note(X,Y,23,FString::FromInt(90+I*2),Ink,80,true);
                }
            }
            else
            {
                P.Box(16,16,1248,688,Wet);
                P.Box(237,302,806,3,Steel);
                P.Box(237,541,806,3,Steel);
                auto Font=PryorsType::Font(PryorsType::EFace::Name,90);
                const auto Metrics=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
                const float Width=Metrics->Measure(Line,Font).X;
                if (Width>778) Font.Size=FMath::FloorToInt(Font.Size*778.f/Width);
                const FVector2f Size(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Line,Font));
                FSlateDrawElement::MakeText(Out,++Layer,P.At(640-Size.X/2,420-Size.Y/2,1000,200),Line,Font,ESlateDrawEffect::None,Bone);
            }
            if (Chart) Stamp(P,EMark::Logo,512,5,128,55,Ink);
            else Logo(P,368,232,290);
            const auto PoliceFont=PryorsType::Font(Chart ? PryorsType::EFace::Label : PryorsType::EFace::Name,Chart ? 25 : 61);
            FSlateDrawElement::MakeText(Out,++Layer,P.At(Chart ? 663 : 702,Chart ? 12 : 105,300,160),FString(TEXT("Police")),PoliceFont,ESlateDrawEffect::None,Chart ? Ink : Bone);
            if (!Chart) P.Gothic(640,610,66,TEXT("Porto"),Bone,350,true);
            FRandomStream Wear(1623);
            for (int I=0;I<(Chart ? 3200 : 740);++I)
            {
                const float X=Chart ? Wear.FRandRange(-768.f,2048.f) : Wear.FRand()*1270;
                const bool Rim=!Chart && I<340;
                const float Y=Rim ? (I%2 ? 701.f : 12.f)+Wear.FRand()*6 : Chart ? Wear.FRandRange(-432.f,1152.f) : Wear.FRand()*718;
                P.Box(X,Y,1+Wear.FRand()*(Rim ? 32 : 9),1+Wear.FRand()*2,
                    (I%3 ? Ink : Bone).CopyWithNewOpacity(Rim ? .29f : Chart ? .14f : .07f));
            }
            return Layer;
        }
    private:
        FString Line;
        bool Chart=false;
        UTexture2D* Plaster=nullptr;
    };
}

struct FPryorsBookingRoom
{
    TWeakObjectPtr<AActor> Set;
    TWeakObjectPtr<UCameraComponent> Lens;
    FTransform Original;
    FPostProcessSettings Previous;
    float OldFov=90;
    bool OverrideAxis=false;
    TEnumAsByte<EAspectRatioAxisConstraint> OldAxis=AspectRatio_MaintainXFOV;
    USkeletalMeshComponent* Rig=nullptr;
    UStaticMeshComponent* Board=nullptr;
    UStaticMeshComponent* Back=nullptr;
    bool Hush=false;
    USpotLightComponent* Lamp=nullptr;
    USpotLightComponent* Bounce=nullptr;
    USpotLightComponent* Edge=nullptr;
    USpotLightComponent* Burst=nullptr;
    USceneCaptureComponent2D* Capture=nullptr;
    TStrongObjectPtr<UTextureRenderTarget2D> Prints[4];
    TSharedPtr<FStreamableHandle> OpeningArt;
    TStrongObjectPtr<UMaterialInstanceDynamic> UnlitWall;
    TSharedPtr<FSlateBrush> WallBrush;
    TSharedPtr<SImage> WallPanel;
    TWeakObjectPtr<UGameViewportClient> WallViewport;
    FWidgetRenderer Printer{false,true};
    FString Written;
    float Time=0,Live=0;
    bool Complete=true;
    const FVector Origin{0,0,32000};
    ~FPryorsBookingRoom()
    {
        if (CinemaPlayer.IsValid()) CinemaPlayer->FadeOut(.03f,0.f);
        if (WallPanel && WallViewport.IsValid()) WallViewport->RemoveViewportWidgetContent(WallPanel.ToSharedRef());
        if (Lens.IsValid())
        {
            Lens->SetWorldTransform(Original);
            Lens->PostProcessSettings=Previous;
            Lens->SetFieldOfView(OldFov);
            Lens->SetAspectRatioAxisConstraint(OldAxis);
            Lens->bOverrideAspectRatioAxisConstraint=OverrideAxis;
        }
        if (Set.IsValid()) Set->Destroy();
    }
    template<class T> T* Part()
    {
        auto* C=NewObject<T>(Set.Get());
        C->SetupAttachment(Set->GetRootComponent());
        C->RegisterComponent();
        return C;
    }
    UStaticMeshComponent* Prop(const TCHAR* Path,FVector Centre,FVector Size,FRotator Rot=FRotator::ZeroRotator,const TCHAR* Surface=nullptr)
    {
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,Path);
        if (!Mesh) { Complete=false; return nullptr; }
        auto* C=Part<UStaticMeshComponent>();
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetStaticMesh(Mesh);
        const FBox Box=Mesh->GetBoundingBox();
        const FVector Scale=Size/Box.GetSize().ComponentMax(FVector(.01));
        C->SetRelativeTransform(FTransform(Rot,Centre-Rot.RotateVector(Box.GetCenter()*Scale),Scale));
        if (Surface)
        {
            auto* M=LoadObject<UMaterialInterface>(nullptr,Surface);
            if (!M) Complete=false;
            else C->SetMaterial(0,M);
        }
        return C;
    }
    // The player can hold the board indefinitely. Only the room tone loops.
    enum class EPhase : uint8 { Intro, Wait, Exit };
    TStrongObjectPtr<USoundWave> Cinema[3];
    TWeakObjectPtr<UAudioComponent> CinemaPlayer;
    EPhase Phase=EPhase::Intro;
    bool HasCinema=false;

    void PlayPhase(EPhase Next)
    {
        if (CinemaPlayer.IsValid()) CinemaPlayer->FadeOut(.03f,0.f);
        Phase=Next;
        auto* Wave=Cinema[int32(Next)].Get();
        CinemaPlayer=UGameplayStatics::SpawnSound2D(Set.Get(),Wave);
        HasCinema=CinemaPlayer.IsValid();
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BOOKING audio=%s playing=%d loop=%d time=%.3f"),
            *Wave->GetName(),int32(HasCinema && CinemaPlayer->IsPlaying()),int32(Wave->IsLooping()),Time);
    }

    void OpenCinema()
    {
        if (!PryorsSfx::CanPlay(Set->GetWorld())) return;
        const TCHAR* Parts[]={TEXT("Intro"),TEXT("Wait"),TEXT("Exit")};
        for (int32 I=0;I<3;++I)
        {
            const FString Path=FString::Printf(TEXT("/Game/Pryors/Audio/BookingCinema/%s%s"),
                Hush ? TEXT("Hush") : TEXT("Raven"),Parts[I]);
            auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
            if (!Wave || Wave->IsLooping()!=(I==1))
            {
                UE_LOG(LogTemp,Warning,TEXT("Invalid first entry clip %s"),*Path);
                return;
            }
            PryorsSfx::Route(Wave);
            Cinema[I].Reset(Wave);
        }
        PlayPhase(EPhase::Intro);
    }

    void Sound(const TCHAR* Cue)
    {
        if (auto* S=LoadObject<USoundWave>(nullptr,Cue))
        {
            PryorsSfx::Route(S);
            UGameplayStatics::PlaySound2D(Set.Get(),S,.18f);
        }
    }
    void Print(int Index,const FString& Line)
    {
        if (!Index) Written=Line;
        auto* Plaster=Index ? LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/Booking/Set/T_LineupPlaster"),nullptr,LOAD_NoWarn) : nullptr;
        if (Index && !Plaster) Plaster=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Environments/Homes/Third/T_ThirdOldPlaster_BaseColor"));
        if (Index && !Plaster) { Complete=false; return; }
        Printer.DrawWidget(Prints[Index].Get(),SNew(BookingRoom::SPrint).Line(Line).Chart(Index==1).Plaster(Plaster),Index ? FVector2D(2560,1440) : FVector2D(1280,720),0.f);
    }
    // Keep the initial, unpainted cell ready before the gallery creates its
    // transient drip texture. The live opening owns all subsequent frames.
    void PrepareWall()
    {
        if (UnlitWall.IsValid()) return;
        auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Menu/Entry/M_EntryCell"));
        if (!Material) return;
        UnlitWall.Reset(UMaterialInstanceDynamic::Create(Material,GetTransientPackage()));
        // The shader reads a texel for every run even before the first stroke.
        const uint8 Empty[128*sizeof(FLinearColor)]={};
        auto* Runs=UTexture2D::CreateTransient(128,1,PF_A32B32G32R32F,NAME_None,TConstArrayView64<uint8>(Empty,sizeof(Empty)));
        Runs->SRGB=false;
        Runs->UpdateResource();
        UnlitWall->SetTextureParameterValue(TEXT("Drips"),Runs);
        for (const TCHAR* Key : {TEXT("On"),TEXT("Brush"),TEXT("NumberOn")})
            UnlitWall->SetScalarParameterValue(Key,0.f);
        // APryorsIntro::View at the start of the first stroke.
        constexpr float Zoom=1.09f,Margin=1.f-1.f/Zoom;
        UnlitWall->SetVectorParameterValue(TEXT("Eye"),FLinearColor(-.95f*Margin*1.7f,-.35f*Margin,4.1f/Zoom,0.f));
        int32 W=0,H=0;
        if (auto* Player=Set->GetWorld()->GetFirstPlayerController()) Player->GetViewportSize(W,H);
        const float Height=FMath::Min(W*9.f/16.f,float(H));
        if (Height>0) UnlitWall->SetVectorParameterValue(TEXT("Fit"),FLinearColor(W/Height,H/Height,0,0));
        WallBrush=MakeShared<FSlateBrush>();
        WallBrush->DrawAs=ESlateBrushDrawType::Image;
        WallBrush->SetResourceObject(UnlitWall.Get());
        WallPanel=SNew(SImage).Image(WallBrush.Get()).Visibility(EVisibility::HitTestInvisible);
        // Prime Slate's material resource on a small surface, never on a live frame.
        auto* Sample=NewObject<UTextureRenderTarget2D>();
        Sample->InitCustomFormat(16,16,PF_B8G8R8A8,true);
        Sample->UpdateResourceImmediate(true);
        Printer.DrawWidget(Sample,WallPanel.ToSharedRef(),FVector2D(16,16),0.f);
    }

    void ShowWall()
    {
        if (!Set.IsValid() || !WallPanel || WallViewport.IsValid()) return;
        auto* Viewport=Set->GetWorld()->GetGameViewport();
        if (!Viewport) return;
        WallViewport=Viewport;
        // UMG reserves ten layers beneath a panel added with AddToViewport().
        Viewport->AddViewportWidgetContent(WallPanel.ToSharedRef(),11);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BOOKING wall at %.3f"),Time);
    }

    void HandOver()
    {
        ShowWall();
        auto* Viewport=WallViewport.Get();
        if (!Viewport || !WallPanel) return;
        // Keep the panel through the first gallery draw, including offscreen views.
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(Viewport,
            [Viewport,Wall=WallPanel.ToSharedRef(),Brush=WallBrush,Material=UnlitWall,Frame=GFrameCounter](float)
            {
                if (GFrameCounter<=Frame+1) return true;
                Viewport->RemoveViewportWidgetContent(Wall);
                return false;
            }));
        WallPanel.Reset();
    }

    bool Open(UCameraComponent* Camera)
    {
        if (!Camera || !PryorsStreet::Available()) return false;
        // Prepare the existing wall while the room is visible. Its actor and cues
        // still start at the normal handover, after the last look.
        OpeningArt=UAssetManager::GetStreamableManager().RequestAsyncLoad(TArray<FSoftObjectPath>{
            FSoftObjectPath(TEXT("/Game/Pryors/Art/Menu/Entry/M_EntryCell.M_EntryCell")),
            FSoftObjectPath(TEXT("/Game/Pryors/Art/Menu/Entry/T_EntryDust.T_EntryDust")),
            FSoftObjectPath(TEXT("/Game/Pryors/Art/Menu/Ink/T_InkLogo.T_InkLogo"))});
        Lens=Camera;
        Original=Camera->GetComponentTransform();
        Previous=Camera->PostProcessSettings;
        OldFov=Camera->FieldOfView;
        OverrideAxis=Camera->bOverrideAspectRatioAxisConstraint;
        OldAxis=Camera->AspectRatioAxisConstraint;
        Camera->bOverrideAspectRatioAxisConstraint=true;
        Camera->SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV);
        Set=Camera->GetWorld()->SpawnActor<AActor>();
        if (!Set.IsValid()) return false;
        auto* Root=NewObject<USceneComponent>(Set.Get());
        Set->SetRootComponent(Root);
        Root->RegisterComponent();
        Root->SetWorldLocation(Origin);
        Rig=PryorsStreet::Spawn(*Set.Get());
        if (!Rig) return false;
        const auto Look=PryorsStreet::Read();
        PryorsStreet::Apply(*Rig,Look);
        StreetFitting::Dress(*Rig,Look,StreetFitting::Read());
        if (!Rig->GetSkeletalMeshAsset()) return false;
        Hush=PryorsStreet::IsHushBody(Rig->GetSkeletalMeshAsset()->GetFName());
        Rig->SetForcedLOD(1);
        PryorsInk::Warm();
        Rig->SetAnimationMode(EAnimationMode::AnimationBlueprint);
        Rig->SetAnimInstanceClass(UPryorsMenuPose::StaticClass());
        if (!Cast<UPryorsMenuPose>(Rig->GetAnimInstance())) return false;
        const TCHAR* Cube=TEXT("/Engine/BasicShapes/Cube");
        if (!BookingSet::Build(*this)) return false;
        for (int I=0;I<4;++I)
        {
            Prints[I].Reset(NewObject<UTextureRenderTarget2D>());
            Prints[I]->InitCustomFormat(I==1 ? 2560 : I ? 640 : 1280,I==1 ? 1440 : I ? 800 : 720,PF_B8G8R8A8,true);
            Prints[I]->UpdateResourceImmediate(true);
            if (I>=2) continue;
            const TCHAR* Page=TEXT("/Game/Pryors/Art/Arrival/M_ArrivalPage");
            auto* Sheet=Prop(TEXT("/Engine/BasicShapes/Plane"),I ? FVector(0,-56,152) : FVector(0,33,117),
                I ? FVector(563.2,316.8,1) : FVector(48,27,1),FRotator(0,0,90),Page);
            if (!Sheet || !Complete) return false;
            auto* Ink=Sheet->CreateDynamicMaterialInstance(0);
            if (!Ink) return false;
            Ink->SetTextureParameterValue(TEXT("Textura"),Prints[I].Get());
            Print(I,TEXT(""));
            if (!I) Board=Sheet;
        }
        Back=Prop(Cube,{0,32.43,117},{48.2,1.08,27.2},{0,0,0},TEXT("/Game/Pryors/Art/Arrival/MI_black"));
        if (!Back) return false;
        if (!BookingLight::Open(*this)) return false;
        Capture=Part<USceneCaptureComponent2D>();
        Capture->bCaptureEveryFrame=false;
        Capture->bCaptureOnMovement=false;
        Capture->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;
        Capture->SetRelativeRotation(FRotator(0,-90,0));
        Capture->FOVAngle=28;
        if (Complete) OpenCinema();
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BOOKING room=%d body=%s"),int32(Complete),*Rig->GetSkeletalMeshAsset()->GetName());
        return Complete;
    }
    // Pelvis yaw, support shift and ankle clearances sampled at 10 Hz.
    // Time is stretched to keep the second step legible in the wide shot.
    struct FStep { double Yaw,X,Y,Z,Left,Right; };
    FStep StepAt() const
    {
        static constexpr FStep Keys[]={
            {0,0,0,0,0,0},{-13.3,-1.3,-4.1,-.2,.7,0},{-25.2,-3.6,-7.7,0,2,0},
            {-34.2,-4.8,-8.7,.54,3,.2},{-49.3,-3.4,-8,.17,1.5,2.3},{-64,-2.4,-8.4,.49,.2,7.6},
            {-76.4,-2.6,-7.6,.87,0,4.1},{-87.5,-3.1,-5.1,.24,0,1.6},{-92.5,-4,-1.9,-.53,0,.3},
            {-93.3,-4.3,0,-.46,0,0},{-92.6,-4.1,.9,-.26,0,0},{-91.2,-3.5,1.1,-.16,0,0},
            {-90.7,-2.6,.9,-.12,0,0},{-90.4,-1.8,.6,-.04,0,0},{-90.3,-1.2,.4,-.03,0,0},
            {-90,-.7,.3,0,0,0},{-90,-.3,.1,0,0,0},{-90,0,0,0,0,0}
        };
        const double At=FMath::Clamp((Time-10.55)*6.,0.,17.);
        const int I=FMath::Min(16,FMath::FloorToInt(At));
        const auto& A=Keys[I];
        const auto& B=Keys[I+1];
        const double M=At-I;
        return {FMath::Lerp(A.Yaw,B.Yaw,M),FMath::Lerp(A.X,B.X,M),FMath::Lerp(A.Y,B.Y,M),
            FMath::Lerp(A.Z,B.Z,M),FMath::Lerp(A.Left,B.Left,M),FMath::Lerp(A.Right,B.Right,M)};
    }
    // All rotations here are in the rig's frame (+Y forward, +X left).
    // Only the breathing and the listening loop keep running during name entry.
    float Ease(float Start,float End) const { return FMath::SmoothStep(Start,End,Time); }
    float Beat(float Start,float Peak,float End) const { return Ease(Start,Peak)-Ease(Peak,End); }

    struct FAct
    {
        FVector Offset;
        FTransform Slate;
        double ChestYaw,Slouch,Lean,Shoulders,LookYaw,Chin,Tilt,Squeeze;
    };

    FAct Performance(const FStep& Move) const
    {
        const double Breath=FMath::Sin(Live*(Hush ? 1.43 : 1.71)+.24*FMath::Sin(Live*.96));
        const double LampShock=Beat(.59f,.83f,1.66f);
        const double Kick=Beat(9.65f,9.82f,10.43f)+.76*Beat(15.06f,15.23f,15.91f);
        const double Rouse=Ease(.93f,2.38f);
        const double Voice=Ease(1.05f,2.27f)-Ease(3.08f,4.35f);
        const double Resist=Beat(2.84f,3.31f,3.98f);
        const double Lower=Ease(5.08f,6.42f)-Ease(7.23f,8.48f);
        const double Hold=Ease(7.26f,8.76f)-Ease(9.61f,9.87f);
        const double Lead=Ease(10.49f,11.02f)-Ease(11.13f,12.19f);
        const double Glance=Ease(17.67f,Hush ? 19.67f : 19.39f);
        const double Follow=Ease(18.17f,19.92f);
        const double Fatigue=Ease(15.41f,17.92f);
        const double Grip=Beat(5.21f,5.94f,6.67f)+.73*Beat(8.42f,8.91f,9.42f)+.58*Beat(12.03f,12.38f,13.12f);
        const double Weight=(Hush ? -1. : 1.)*(1.9-3.85*Ease(1.1f,2.82f)+2.5*Ease(4.17f,5.87f)
            -1.4*Ease(7.18f,8.8f)+.85*Ease(9.7f,10.49f)+2.2*Ease(12.4f,14.f)-3.4*Ease(15.3f,17.85f));
        FAct Act;
        Act.Offset=FRotator(0,-Move.Yaw,0).RotateVector({.78*Move.X,.66*Move.Y,0.});
        Act.Offset+=FVector(Weight+.47*FMath::Sin(Live*.96),-.9*Kick,
            -.38+.09*Breath+.32*Move.Z-.48*Kick-.22*LampShock);
        Act.ChestYaw=(Hush ? -3. : 4.)*Voice-12.*Lead+10.*Follow+1.1*Breath;
        Act.Slouch=(Hush ? 4.8 : 3.6)*(1.-Rouse)+1.2*Lower-1.6*Hold+2.6*Fatigue
            -(Hush ? 3.2 : 4.5)*(Kick+.68*LampShock)+.48*Breath;
        Act.Lean=.66*Weight+(Hush ? 1.3 : -1.7)*Voice+1.5*Lead-1.45*Follow;
        Act.Shoulders=1.5*Breath+(Hush ? 6. : 8.)*(Kick+LampShock)+2.4*Hold+2.*Grip-3.3*Fatigue;
        Act.LookYaw=(Hush ? -17. : 15.)*Voice+(Hush ? 6. : -4.)*(1.-Rouse)
            -29.*(Ease(10.3f,10.94f)-Ease(11.07f,12.23f))+(Hush ? 46. : 48.)*Glance+.61*Breath;
        Act.Chin=16.-10.*Rouse+2.5*Resist-10.*Ease(3.22f,4.48f)+3.6*Ease(4.58f,5.02f)
            +10.*Lower+(Hush ? 4.3 : 1.9)*Hold+7.*LampShock+(Hush ? 6.4 : 9.2)*Kick
            +3.8*Lead+4.*Fatigue-3.6*Glance+.6*Breath;
        Act.Tilt=(Hush ? -2. : 4.)*Voice+2.*Kick+(Hush ? 1. : -3.2)*Glance-.4*Breath;
        Act.Squeeze=Grip;
        // The hands follow the chest with a delay. Use the same rigid transform
        // for the print, solid backing and both wrist goals.
        const double Up=Ease(4.48f,6.31f);
        const double Catch=Beat(9.72f,9.94f,10.52f)+.73*Beat(15.13f,15.33f,15.96f);
        const double Level=(Hush ? 114. : 107.)+14.*Up+1.45*Grip+.43*Breath+1.45*Catch-4.9*Fatigue;
        const double Twist=-8.*(Ease(10.61f,11.18f)-Ease(11.28f,12.33f))+5.*Follow+1.3*Voice;
        const FQuat LevelTurn=FRotator(0,Twist,0).Quaternion();
        Act.Slate=FTransform(LevelTurn*FRotator(.85*Weight+1.15*Grip+.4*Breath,0,0).Quaternion(),
            Act.Offset+LevelTurn.RotateVector({-.44*Weight,32.43+1.1*Lower-1.95*Catch,Level}));
        return Act;
    }

    void Expression()
    {
        const float Shift=Hush ? .11f : 0.f;
        const float Wary=Ease(.68f,1.25f)-Ease(4.51f,5.97f)+.4f*Beat(10.22f,10.82f,12.9f);
        const float Contempt=Ease(7.34f,8.17f)-Ease(9.7f,9.86f)+.48f*(Ease(12.8f,14.2f)-Ease(15.1f,15.25f));
        const float Flinch=Beat(.56f,.71f,1.25f)+Beat(9.7f,9.79f,10.32f)+.87f*Beat(15.1f,15.2f,15.73f);
        const float Smirk=Ease(Hush ? 19.27f : 19.06f,20.18f);
        const TMap<EPryorsMood,float> Weights={
            {EPryorsMood::Wary,Wary*(1.f-Flinch)}, {EPryorsMood::Contempt,Contempt},
            {EPryorsMood::Flinch,Flinch}, {EPryorsMood::Smirk,Smirk*(Hush ? .81f : .91f)}};
        auto BlinkAt=[&](float At){ return Beat(At,At+.066f,At+.205f); };
        float Blink=1.f-Ease(.82f,1.16f);
        for (float At : {1.38f+Shift,3.01f+Shift,5.01f-Shift,7.62f+Shift,9.7f,11.91f+Shift,15.1f,16.58f-Shift,18.19f+Shift})
            Blink=FMath::Max(Blink,BlinkAt(At));
        const float Wait=FMath::Fmod(Live-7.f,9.37f);
        const float Reading=Ease(6.08f,6.97f)-Ease(7.f,7.36f);
        auto PauseBlink=[&](float At){ return FMath::SmoothStep(At,At+.07f,Wait)-FMath::SmoothStep(At+.07f,At+.22f,Wait); };
        Blink=FMath::Max(Blink,Reading*(PauseBlink(1.36f+Shift)+PauseBlink(5.77f)+PauseBlink(6.12f+Shift)));
        const float Search=Ease(.98f,1.13f)-Ease(2.79f,2.94f);
        const float Pivot=Ease(10.08f,10.26f)-Ease(10.72f,11.31f);
        const float Return=Ease(17.53f,17.68f)-Ease(18.28f,19.56f);
        const float Across=(Hush ? -9.f : 8.f)*Search+(Hush ? 11.f : -10.f)*Beat(2.78f,3.08f,4.04f)
            -15.f*Pivot+14.f*Return+Reading*3.f*FMath::Sin(2.5f*Live);
        const float Up=6.f*Search+3.f*Beat(3.04f,3.33f,4.3f)-8.f*(Ease(4.98f,5.47f)-Ease(7.06f,7.31f))
            +2.f*Return;
        PryorsExpression::Apply(*Rig,Weights,Blink,FVector2f(FMath::Clamp(Across,-10.f,10.f),FMath::Clamp(Up,-7.f,7.f)));
    }

    int32 GripView=0;
    bool Traced=false;
    void Pose(const FStep& Move,FAct& Act)
    {
        auto* Anim=Cast<UPryorsMenuPose>(Rig->GetAnimInstance());
        if (!Anim) { Complete=false; return; }
        const auto& Bones=Rig->GetSkeletalMeshAsset()->GetRefSkeleton();
        auto Local=Bones.GetRefBonePose(),World=Local;
        auto Update=[&](){
            for (int I=0;I<Local.Num();++I)
            {
                int Parent=Bones.GetParentIndex(I);
                World[I]=Parent<0 ? Local[I] : Local[I]*World[Parent];
            }
        };
        Update();
        const auto Rest=World;
        auto Find=[&](const FString& N){ return Bones.FindBoneIndex(FName(*N)); };
        auto Rotate=[&](int I,FQuat Q){
            Local[I].SetRotation((World[Bones.GetParentIndex(I)].GetRotation().Inverse()*Q).GetNormalized());
            Update();
        };
        const int Head=Find(TEXT("head")),Pelvis=Find(TEXT("pelvis")),Chest=Find(TEXT("spine_03"));
        const int Upper=Find(TEXT("spine_05")),Neck=Find(TEXT("neck_01")),Atlas=Find(TEXT("neck_02"));
        if (FMath::Min3(Head,Pelvis,Chest)<1 || FMath::Min3(Upper,Neck,Atlas)<1) { Complete=false; return; }
        // Each ankle is stationary in the room except during its own step.
        // Lower the hips only as far as the longer reach requires.
        struct FPlant { int A,B,C; FQuat Turn; FVector Goal; } Feet[2];
        double Drop=0.;
        for (int Side : {-1,1})
        {
            const FString S=Side<0 ? TEXT("_r") : TEXT("_l");
            auto& Foot=Feet[Side>0];
            Foot.A=Find(TEXT("thigh")+S);
            Foot.B=Find(TEXT("calf")+S);
            Foot.C=Find(TEXT("foot")+S);
            if (FMath::Min3(Foot.A,Foot.B,Foot.C)<1) { Complete=false; return; }
            const double Step=Side>0 ? Ease(10.59f,11.18f) : Ease(11.18f,12.02f);
            Foot.Turn=FRotator(0,-90.*Step-Move.Yaw,0).Quaternion();
            Foot.Goal=Foot.Turn.RotateVector(Rest[Foot.C].GetLocation());
            // Plant the leading sole before unloading the other heel.
            Foot.Goal.Z+=Side>0 ? .64*Move.Left*(1.-Ease(10.97f,11.18f)) : .34*Move.Right*Ease(11.18f,11.37f);
            const double Length=Local[Foot.B].GetLocation().Size()+Local[Foot.C].GetLocation().Size()-.12;
            const FVector Delta=Rest[Foot.A].GetLocation()+Act.Offset-Foot.Goal;
            Drop=FMath::Max(Drop,Delta.Z-FMath::Sqrt(FMath::Max(0.,Length*Length-Delta.X*Delta.X-Delta.Y*Delta.Y)));
        }
        Act.Offset.Z-=Drop;
        Act.Slate.AddToTranslation({0.,0.,-Drop});
        Local[Pelvis].AddToTranslation(Act.Offset);
        Update();
        const FQuat Trunk=FRotator(Act.Lean,Act.ChestYaw,Act.Slouch).Quaternion();
        Rotate(Chest,FQuat::Slerp(FQuat::Identity,Trunk,.55)*Rest[Chest].GetRotation());
        Rotate(Upper,Trunk*Rest[Upper].GetRotation());
        const FQuat Look=FRotator(Act.Tilt,Act.LookYaw,Act.Chin).Quaternion();
        Rotate(Neck,FQuat::Slerp(Trunk,Look,.32)*Rest[Neck].GetRotation());
        Rotate(Atlas,FQuat::Slerp(Trunk,Look,.63)*Rest[Atlas].GetRotation());
        Rotate(Head,Look*Rest[Head].GetRotation());
        auto Reach=[&](int A,int B,int C,FVector Goal,FVector Pole)
        {
            FVector Base=World[A].GetLocation(),Axis=Goal-Base;
            double L=Local[B].GetLocation().Size(),R=Local[C].GetLocation().Size();
            double D=FMath::Clamp(Axis.Size(),FMath::Abs(L-R)+.01,L+R-.01);
            Axis.Normalize();
            double U=(D*D+L*L-R*R)/(2*D);
            FVector Joint=Base+Axis*U+FVector::VectorPlaneProject(Pole,Axis).GetSafeNormal()*FMath::Sqrt(FMath::Max(0.,L*L-U*U));
            auto Aim=[&](int I,int J,FVector P){
                FVector V=World[I].GetLocation();
                Rotate(I,FQuat::FindBetweenNormals((World[J].GetLocation()-V).GetSafeNormal(),(P-V).GetSafeNormal())*World[I].GetRotation());
            };
            Aim(A,B,Joint);
            Aim(B,C,Goal);
        };
        for (int Side : {-1,1})
        {
            FString S=Side<0 ? TEXT("_r") : TEXT("_l");
            int Shoulder=Find(TEXT("clavicle")+S);
            int Arm=Find(TEXT("upperarm")+S),Elbow=Find(TEXT("lowerarm")+S),Hand=Find(TEXT("hand")+S);
            int Mid=Find(TEXT("middle_01")+S),Index=Find(TEXT("index_01")+S),Little=Find(TEXT("pinky_01")+S);
            if (Shoulder<1 || FMath::Min3(Arm,Elbow,Hand)<1 || FMath::Min3(Mid,Index,Little)<1) { Complete=false; return; }
            const auto& Foot=Feet[Side>0];
            const FQuat KneeAxis=FQuat::Slerp(FQuat::Identity,Foot.Turn,.72);
            // Turn the knee with the stepping foot before the two-bone solve.
            // A pole direction alone would leave the entire twist in the ankle.
            Rotate(Foot.A,KneeAxis*Rest[Foot.A].GetRotation());
            Reach(Foot.A,Foot.B,Foot.C,Foot.Goal,KneeAxis.RotateVector({0,1,0}));
            Rotate(Foot.C,Foot.Turn*Rest[Foot.C].GetRotation());
            const double Rise=Act.Shoulders*(Side>0 ? .87 : 1.)+Side*Act.Lean;
            Rotate(Shoulder,FRotator(Side*Rise,Side*(3.+.24*Rise),0).Quaternion()*World[Shoulder].GetRotation());
            // LOD0 skin fit in board space. Wrist XY, wrist yaw, then three joint
            // offsets for each digit starting at the thumb. Rows are left/right per body.
            static constexpr double Grip[4][18]={
                {0.3306991, 0.7196339, 0.0294916, -0.0830943, 0.0685901, -0.0084214, 0.0107953, 0.5310651, 0.1999026, 0.0098508, 0.5375804, 0.2026720, -0.1220507, 0.4982592, 0.1948371, -0.1763739, 0.6326426, 0.2480269},
                {0.3527240, 0.7981774, 0.0285331, -0.0582993, 0.0466850, -0.0166859, -0.0007562, 0.5872973, 0.2129203, 0.0166486, 0.5479920, 0.2050986, -0.1125341, 0.5028755, 0.1960876, -0.1174704, 0.5613859, 0.2227548},
                {1.0296947, 0.5716049, 0.0582484, 0.1977842, -0.4239389, -0.1651936, -0.4972539, 1.2991916, 0.4094269, -0.0570878, 0.5169859, 0.2066091, -0.1405411, 0.4839400, 0.1885567, -0.1839687, 0.5088124, 0.2656708},
                {-0.3972196, -0.6618836, -0.1631668, 0.2607376, -0.3060812, -0.1291640, -0.4003385, 1.3209960, 0.4339966, 0.0370225, 0.5728750, 0.2261272, -0.0561757, 0.5384810, 0.2083290, -0.2179797, 0.6696201, 0.3580401}
            };
            const double* Pad=Grip[(Hush ? 2 : 0)+(Side<0 ? 1 : 0)];
            const double Slide=(Side>0 ? .66 : -.43)*Act.Squeeze;
            // The web between finger and thumb spans the rim between skin samples.
            // Leave 1.6 mm laterally so the entire triangles clear the solid.
            const FVector Wrist=Act.Slate.TransformPosition({(28.16+Pad[0])*Side,25.6+Pad[1]-32.43,Slide});
            Reach(Arm,Elbow,Hand,Wrist,Trunk.RotateVector({.33*Side,-.55,-1}));
            FQuat From=FRotationMatrix::MakeFromXZ(Rest[Mid].GetLocation()-Rest[Hand].GetLocation(),Rest[Index].GetLocation()-Rest[Little].GetLocation()).ToQuat();
            FQuat To=FRotationMatrix::MakeFromXZ({-.27*Side,1,0},{0,0,1}).ToQuat();
            Rotate(Hand,Act.Slate.GetRotation()*FQuat(FVector::UpVector,Pad[2]*Side)*To*From.Inverse()*Rest[Hand].GetRotation());
            // Keep the thumb pad behind the board while the other fingers wrap over the edge.
            static constexpr const TCHAR* Fingers[]={TEXT("thumb"),TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};
            static constexpr double Curl[]={0,.70,.62,.59,.35};
            for (int Digit=0;Digit<5;++Digit)
                for (int J=1;J<=3;++J)
                {
                    int I=Find(FString::Printf(TEXT("%s_0%d"),Fingers[Digit],J)+S);
                    if (I<=0) { Complete=false; return; }
                    const double Bend=Digit ? (J==1 ? Curl[Digit] : -.08) : 0;
                    const double Angle=Pad[2+3*Digit+J]+(!Digit && J==1 ? .39 : 0);
                    // Rock the index and little finger along the face, preserving pad depth.
                    if (J==1 && (Digit==1 || Digit==4))
                    {
                        const double Fan=(Digit==1 ? -.046 : .035)*Side*Act.Squeeze;
                        Rotate(I,FQuat(Act.Slate.GetRotation().GetAxisY(),Fan)*World[I].GetRotation());
                    }
                    const FVector Axis=Act.Slate.GetRotation().GetAxisZ();
                    Rotate(I,FQuat(Axis,Angle*Side)*World[I].GetRotation()*FQuat(FVector(0,0,-1),Bend));
                }
            PryorsSupportGrip::Forearm(World,Bones,1.,Side<0);
            for (const TCHAR* Prefix : {TEXT("lowerarm_twist_01"),TEXT("lowerarm_twist_02")})
            {
                const int I=Find(Prefix+S);
                if (I>0) Local[I].SetRotation((World[Elbow].GetRotation().Inverse()*World[I].GetRotation()).GetNormalized());
            }
        }
#if !UE_BUILD_SHIPPING
        FString TraceFolder;
        if (FParse::Value(FCommandLine::Get(),TEXT("PryorsGripTrace="),TraceFolder))
        {
            Update();
            FString Frames,BindText;
            auto Row=[](const FTransform& M,double Z){
                const FVector V=M.GetLocation();
                const FQuat Q=M.GetRotation();
                return FString::Printf(TEXT("%.7f %.7f %.7f %.9f %.9f %.9f %.9f"),V.X,V.Y,V.Z-Z,Q.X,Q.Y,Q.Z,Q.W);
            };
            for (int I=0;I<World.Num();++I)
            {
                if (!Traced) BindText+=FString::Printf(TEXT("%s %d %s\n"),*Bones.GetBoneName(I).ToString(),Bones.GetParentIndex(I),*Row(Rest[I],0));
                FTransform Relative=World[I].GetRelativeTransform(Act.Slate);
                Relative.AddToTranslation({0,32.43,0});
                Frames+=Row(Relative,0)+TEXT("\n");
            }
            using Encoding=FFileHelper::EEncodingOptions;
            if (!Traced)
            {
                FFileHelper::SaveStringToFile(BindText,*(TraceFolder/TEXT("bones.txt")),Encoding::ForceUTF8WithoutBOM);
                TArray<FVector3f> Points;
                const auto* Data=PryorsSkinSample::Lod(*Rig);
                const auto* Weights=Rig->GetSkinWeightBuffer(0);
                FString Skin;
                if (Data && PryorsSkinSample::Bind(*Rig,Points))
                for (int V=0;V<Points.Num();++V)
                {
                    int Section=0,Offset=0;
                    Data->GetSectionFromVertexIndex(V,Section,Offset);
                    const auto P=Points[V];
                    Skin+=FString::Printf(TEXT("%d %f %f %f"),V,P.X,P.Y,P.Z);
                    for (uint32 K=0;K<Weights->GetMaxBoneInfluences();++K)
                        if (const uint16 W=Weights->GetBoneWeight(V,K))
                            Skin+=FString::Printf(TEXT(" %d %d"),int(Data->RenderSections[Section].BoneMap[Weights->GetBoneIndex(V,K)]),int(W));
                    Skin+=TEXT("\n");
                }
                FFileHelper::SaveStringToFile(Skin,*(TraceFolder/TEXT("skin.txt")),Encoding::ForceUTF8WithoutBOM);
                FString Tri;
                if (Data)
                {
                    const auto* Buffer=Data->MultiSizeIndexContainer.GetIndexBuffer();
                    if (Buffer) for (int I=0;I<int(Buffer->Num());I+=3)
                        Tri+=FString::Printf(TEXT("%u %u %u\n"),Buffer->Get(I),Buffer->Get(I+1),Buffer->Get(I+2));
                }
                FFileHelper::SaveStringToFile(Tri,*(TraceFolder/TEXT("tri.txt")),Encoding::ForceUTF8WithoutBOM);
            }
            FFileHelper::SaveStringToFile(Frames,*(TraceFolder/TEXT("poses.txt")),Encoding::ForceUTF8WithoutBOM,&IFileManager::Get(),Traced ? FILEWRITE_Append : 0);
            const FVector Centre=Act.Slate.GetLocation();
            const FQuat Q=Act.Slate.GetRotation();
            const FString Track=FString::Printf(TEXT("%.6f %.6f %.6f %.6f %.6f %.9f %.9f %.9f %.9f\n"),
                Time,Move.Yaw,Centre.X,Centre.Y,Centre.Z,Q.X,Q.Y,Q.Z,Q.W);
            FFileHelper::SaveStringToFile(Track,*(TraceFolder/TEXT("track.txt")),Encoding::ForceUTF8WithoutBOM,&IFileManager::Get(),Traced ? FILEWRITE_Append : 0);
            Traced=true;
        }
#endif
        Anim->Pose.Reset();
        for (int I=0;I<Local.Num();++I) Anim->Pose.Emplace(I,Local[I]);
    }
    void Advance(float Delta,bool Signed,const FString& Name)
    {
        if (!Set.IsValid() || !Lens.IsValid() || !IsValid(Rig)) { Complete=false; return; }
        const float Before=Time;
        Live+=Delta;
        Time=FMath::Min(Signed ? 22.f : 7.f,Time+Delta);
        const float T=Time;
        if (T>=5.f) PrepareWall();
        if (T>=21.94f) ShowWall();
        if (Before<.5f && T>=.5f) { Print(1,TEXT("")); Print(0,Name); }
        else if (Written!=Name) Print(0,Name);
        if (HasCinema && T>=7.f)
        {
            const EPhase Next=Signed ? EPhase::Exit : EPhase::Wait;
            if (Next!=Phase) PlayPhase(Next);
        }
        if (!HasCinema && ((Before<.55f && T>=.55f) || (Before<21 && T>=21))) Sound(TEXT("/Game/Pryors/Audio/Booking/Booking_Switch"));
        const FStep Move=StepAt();
        const float Turn=float(Move.Yaw);
        FAct Act=Performance(Move);
        Pose(Move,Act);
        if (!Complete) return;
        Expression();
        const FQuat Heading=FRotator(0,Turn,0).Quaternion();
        Rig->SetRelativeRotation(Heading);
        const FQuat BoardTurn=Heading*Act.Slate.GetRotation();
        const FVector Centre=Heading.RotateVector(Act.Slate.GetLocation());
        Back->SetRelativeLocationAndRotation(Centre,BoardTurn);
        Board->SetRelativeLocationAndRotation(Centre+BoardTurn.GetAxisY()*.57,BoardTurn*FRotator(0,0,90).Quaternion());
        // Expose the print with the portrait lights. The flash and recoil are
        // for the viewing camera, after the shutter has caught the expression.
        for (int I=0;I<2;++I)
        {
            const float At=I ? 15.f : 9.6f;
            if (Before<At && T>=At)
            {
                Capture->SetRelativeLocation({I ? 9. : 0.,169.,Hush ? 141. : 137.});
                Capture->PostProcessSettings=Lens->PostProcessSettings;
                Capture->PostProcessSettings.AutoExposureBias-=.4f;
                Capture->PostProcessSettings.DepthOfFieldFocalDistance=158.f;
                Capture->PostProcessSettings.DepthOfFieldFstop=8.f;
                Capture->TextureTarget=Prints[I+2].Get();
                Capture->CaptureScene();
                if (!HasCinema) Sound(TEXT("/Game/Pryors/Audio/Booking/Booking_Flash"));
            }
        }
        BookingLight::Advance(*this,T,Live);
        // Move past the police camera before settling on the subject.
        const double RollIn=Ease(-.23f,2.52f);
        const double EyeLine=Hush ? 171. : 162.5;
        FVector Eye(191.-138.*RollIn,318.-47.*RollIn,160.-16.*RollIn);
        FVector Focus(0,0,105.+19.*RollIn);
        float Fov=59.f-6.f*float(RollIn);
        if (T>=17.5f)
        {
            // Let the eyes find the lens, then close the distance without cutting.
            const double Push=Ease(17.36f,21.32f);
            Eye={99.-26.*Push,102.-19.*Push,EyeLine+3.-2.*Push};
            Focus={3.+1.8*Push,6.,EyeLine-2.8};
            Fov=Hush ? 35.f : 33.f;
        }
        else if (T>=13.5f)
        {
            Eye={0,169,EyeLine-9.};
            Focus={9.,0.,EyeLine-17.};
            Fov=43.f;
        }
        else if (T>=10.f)
        {
            const double Track=Ease(9.65f,13.89f);
            Eye={47.+18.*Track,331.-13.*Track,129.-7.*Track};
            Focus={4.+3.*Track,0.,89.};
            Fov=60.f;
        }
        else if (T>=8.19f)
        {
            Eye={0.,131.-6.*Ease(8.15f,9.95f),EyeLine+1.};
            Focus={2.,9.,EyeLine-3.1};
            Fov=Hush ? 32.f : 31.f;
        }
        else if (T>=5.6f)
        {
            // The lower edge must stay above the name hint at 520/720.
            const double Lift=Ease(5.5f,6.94f);
            const double Body=Hush ? 8. : 0.;
            Eye={7.*(1.-Lift),157.+13.*Lift,138.+Body};
            Focus={0.,18.,124.4+Body+1.4*Lift};
            Fov=67.f;
        }
        else if (T>=2.4f)
        {
            const double Find=Ease(2.13f,5.81f);
            Eye={-22.+19.*Find,135.-10.*Find,EyeLine+3.};
            Focus={1.6,10.,EyeLine-3.1+Find};
            Fov=Hush ? 34.f : 32.f;
        }
        Eye.X+=.31*FMath::Sin(Live*1.27);
        Eye.Z+=.22*FMath::Sin(Live*1.94);
#if !UE_BUILD_SHIPPING
        FString HandFolder;
        if (GripView>0 && GripView<=8 && Lamp)
        {
            Lamp->SetRelativeLocation({129.58,99.4,203.58});
            Lamp->SetRelativeRotation((FVector(0,0,145)-Lamp->GetRelativeLocation()).Rotation());
            if (GripView==8) ++GripView;
        }
        if (Lamp && GripView<8 && Live>2+.35*GripView && FParse::Value(FCommandLine::Get(),TEXT("PryorsBookingHands="),HandFolder))
        {
            const double Side=GripView<4 ? 1. : -1.;
            const FVector Angles[]={{0,46,0},{-6*Side,-20,4},{46*Side,0,0},{0,0,46}};
            Focus=Centre+BoardTurn.RotateVector({24*Side,0,-1});
            Eye=Focus+BoardTurn.RotateVector(Angles[GripView%4]);
            Fov=GripView%4==1 ? 89 : 47;
            // Raking light for the contact inspection only, including the unlit thumb.
            Lamp->SetRelativeLocation(Eye+FVector(0,0,8));
            Lamp->SetRelativeRotation((Focus-Lamp->GetRelativeLocation()).Rotation());
            Lamp->SetIntensity(GripView%4==1 ? 130 : 620);
            FScreenshotRequest::RequestScreenshot(HandFolder/FString::Printf(TEXT("hand%d.png"),GripView),true,false);
            ++GripView;
        }
#endif
        Lens->SetWorldLocationAndRotation(Origin+Eye,(Focus-Eye).Rotation());
        // The Wardrobe's 16:9 safe area stays centred at wider ratios.
        int32 Width=0,WindowHeight=0;
        if (auto* Player=Set->GetWorld()->GetFirstPlayerController()) Player->GetViewportSize(Width,WindowHeight);
        const double Wide=WindowHeight>0 ? FMath::Max(1.,double(Width)/WindowHeight/(16./9.)) : 1.;
        const double Slope=FMath::Tan(FMath::DegreesToRadians(.5*Fov));
        Lens->SetFieldOfView(float(FMath::RadiansToDegrees(2.*FMath::Atan(Wide*Slope))));
        auto& PP=Lens->PostProcessSettings;
        BookingLight::Grade(PP,T);
        PP.bOverride_DepthOfFieldFocalDistance=true;
        PP.DepthOfFieldFocalDistance=(Eye-Focus).Size();
        PP.bOverride_DepthOfFieldFstop=true;
        PP.DepthOfFieldFstop=Fov<36 ? 2.8f : 8.f;
    }
};

#include "PryorsBookingSet.inl"
#include "PryorsBookingLight.inl"
