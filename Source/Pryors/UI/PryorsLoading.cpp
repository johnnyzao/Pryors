#include "PryorsLoading.h"
#include "PryorsInk.h"
#include "PryorsText.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "MoviePlayer.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UObjectGlobals.h"
#include "Widgets/SLeafWidget.h"

namespace
{
    using PryorsLoading::EPlace;

    EPlace Said=EPlace::None;

    const TCHAR* ArtName(EPlace Place)
    {
        switch (Place)
        {
        case EPlace::Porto: return TEXT("T_PortoV4");
        case EPlace::Home: return TEXT("T_Base");
        case EPlace::TestZone: return TEXT("T_TestZone");
        case EPlace::FFA: return TEXT("T_FFA");
        // The Marina is on standby and has no painting.
        default: return TEXT("T_PipasV4");
        }
    }

    // Drawn by the loading thread of Slate, so everything it needs is ready before the load starts.
    class SPryorsLoading : public SLeafWidget
    {
    public:
        SLATE_BEGIN_ARGS(SPryorsLoading) {}
        SLATE_END_ARGS()

        void Construct(const FArguments&,const PryorsLoading::FPage& InPage)
        {
            Page=InPage;
            Art.Reset(PryorsLoading::Art(Page.Place));
            if (Art.IsValid()) Picture.SetResourceObject(Art.Get());
            else Picture.DrawAs=ESlateBrushDrawType::NoDrawType;
            Logo=PryorsInk::Picture(PryorsInk::EMark::Logo);
            Started=FPlatformTime::Seconds();
            SetCanTick(false);
            ForceVolatile(true);
        }
        virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1280,720); }
        virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,
            int32 Layer,const FWidgetStyle&,bool) const override
        {
            return PryorsLoading::Paint(Page,Picture,Logo,FPlatformTime::Seconds()-Started,G,Out,Layer);
        }

    private:
        PryorsLoading::FPage Page;
        TStrongObjectPtr<UTexture2D> Art;
        FSlateBrush Picture,Logo;
        double Started=0;
    };
}

UTexture2D* PryorsLoading::Art(EPlace Place)
{
    if (!FApp::CanEverRender() || Place==EPlace::None) return nullptr;
    const TCHAR* Name=ArtName(Place);
    return LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/Menu/Travel/%s.%s"),Name,Name));
}

const TCHAR* PryorsLoading::Caption(EPlace Place)
{
    switch (Place)
    {
    case EPlace::Pipas: return TEXT("Entering Pipas");
    case EPlace::Porto: return TEXT("Entering Porto");
    case EPlace::Marina: return TEXT("Entering the Marina");
    case EPlace::Home: return TEXT("Entering base");
    case EPlace::TestZone: return TEXT("Entering TestZone");
    case EPlace::FFA: return TEXT("Entering FFA");
    default: return TEXT("Loading map");
    }
}

const TCHAR* PryorsLoading::Tip(EPlace Place)
{
    switch (Place)
    {
    case EPlace::Pipas: return TEXT("Leave the yard on any side to open the map.");
    case EPlace::Porto:
    case EPlace::Marina: return TEXT("Drive out of Pipas to bring your car into the city.");
    case EPlace::Home: return TEXT("Keep spare gear in your home storage.");
    case EPlace::FFA: return TEXT("After a death, you can reuse your last kit.");
    default: return TEXT("Practice does not affect your vault.");
    }
}

void PryorsLoading::Going(EPlace Place) { Said=Place; }

PryorsLoading::EPlace PryorsLoading::Of(const FString& Level,EPlace Before)
{
    const FString Name=FPackageName::GetShortName(Level);
    if (Name==TEXT("PortoGaia")) return EPlace::Porto;
    if (Name==TEXT("Marina")) return EPlace::Marina;
    if (Name==TEXT("TestZone")) return EPlace::TestZone;
    if (Name==TEXT("FFA")) return EPlace::FFA;
    if (Name==TEXT("Menu") && (Before==EPlace::Pipas || Before==EPlace::Home)) return Before;
    return EPlace::None;
}

int32 PryorsLoading::Paint(const FPage& Page,const FSlateBrush& Picture,const FSlateBrush& Logo,double Seconds,
    const FGeometry& G,FSlateWindowElementList& Out,int32 Layer)
{
    using namespace PryorsInk;
    const FVector2f View(G.GetLocalSize());
    const float Unit=FMath::Max(.01f,FMath::Min(View.X/1280,View.Y/720));
    const PryorsPaper::FPaper P(G,Out,Layer,Unit,nullptr);
    const FSlateBrush Plain;
    FSlateDrawElement::MakeBox(Out,++Layer,G.ToPaintGeometry(View,FSlateLayoutTransform()),&Plain,ESlateDrawEffect::None,Ink);
    if (const auto* Art=Cast<UTexture2D>(Picture.GetResourceObject()))
    {
        const FVector2f Pixels(Art->GetSizeX(),Art->GetSizeY());
        const FVector2f Size=Pixels*FMath::Min(View.X/Pixels.X,View.Y/Pixels.Y);
        FSlateDrawElement::MakeBox(Out,++Layer,G.ToPaintGeometry(Size,FSlateLayoutTransform((View-Size)*.5f)),
            &Picture,ESlateDrawEffect::None,FLinearColor::White);
    }
    constexpr float Left=64,Wide=1152,Track=632,Mark=194;
    if (Logo.GetResourceObject())
    {
        const auto Name=[&](float X,float Bottom,FLinearColor Colour)
        {
            FSlateDrawElement::MakeBox(Out,++Layer,P.At(X,Bottom-Mark*LogoRatio,Mark,Mark*LogoRatio),&Logo,ESlateDrawEffect::None,Colour);
        };
        Name(65,608,Ink.CopyWithNewOpacity(.82f));
        Name(63,605,FLinearColor::White);
    }
    // FPaper::Write translates while it writes. These lines come translated.
    const auto Write=[&](PryorsType::EFace Face,float X,float Mid,float Px,const FString& Line,float Limit,bool bRight)
    {
        const FSlateFontInfo Font=PryorsType::Font(Face,Px*.75f);
        const FVector2f Size(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Line,Font));
        const float Fit=Size.X>Limit ? Limit/Size.X : 1.f;
        const FVector2f At=P.Origin+Unit*FVector2f(X-(bRight ? Size.X*Fit : 0),Mid-Size.Y*Fit*.5f);
        const auto Text=[&](FVector2f Offset,FLinearColor Colour)
        {
            FSlateDrawElement::MakeText(Out,++Layer,G.ToPaintGeometry(FVector2f(1280,100),FSlateLayoutTransform(Unit*Fit,At+Offset*Unit)),
                Line,Font,ESlateDrawEffect::None,Colour);
        };
        Text(FVector2f(1,2),PryorsPaper::RGB(0x03121C,.55f));
        Text(FVector2f::ZeroVector,Bone);
    };
    Write(PryorsType::EFace::Name,Left+Wide,598,32,Page.Caption,500,true);
    P.Box(Left,Track-1,Wide,6,Ink.CopyWithNewOpacity(.78f));
    P.Box(Left,Track,Wide,3,Bone.CopyWithNewOpacity(.28f));
    if (Page.Progress<0)
    {
        const float Phase=.5f-.5f*FMath::Cos(float(Seconds)*4.f);
        P.Box(Left+Phase*(Wide-180),Track,180,3,Bone);
    }
    else if (Page.Progress>0) P.Box(Left,Track,Wide*FMath::Min(1.f,Page.Progress),3,Bone);
    Write(PryorsType::EFace::Text,Page.TipX,665,19,Page.Tip,Left+Wide-Page.TipX,false);
    return Layer;
}

bool UPryorsLoading::ShouldCreateSubsystem(UObject* Outer) const
{
    return Super::ShouldCreateSubsystem(Outer) && !GIsEditor && FApp::CanEverRender() && !IsRunningDedicatedServer();
}

void UPryorsLoading::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    // This one is sent just before the engine starts the page of the load.
    FCoreUObjectDelegates::PreLoadMapWithContext.AddUObject(this,&UPryorsLoading::Leave);
}

void UPryorsLoading::Deinitialize()
{
    FCoreUObjectDelegates::PreLoadMapWithContext.RemoveAll(this);
    Super::Deinitialize();
}

void UPryorsLoading::Leave(const FWorldContext& Context,const FString& Level)
{
    using namespace PryorsLoading;
    if (Context.OwningGameInstance!=GetGameInstance()) return;
    const EPlace Before=Said,Place=Of(Level,Before);
    Said=EPlace::None;
    if (!bStarted) { bStarted=true; return; }
    if (Place==EPlace::None || !IsMoviePlayerEnabled() || !GetMoviePlayer()) return;
    FPage Page;
    Page.Place=Place;
    // The TestZone level also serves the trials and the private operations, which are not a visit to the TestZone.
    const bool bTrial=Place==EPlace::TestZone && Before!=EPlace::TestZone;
    Page.Caption=PryorsText::Show(bTrial ? TEXT("Loading map") : Caption(Place));
    Page.Tip=PryorsText::Show(Tip(Place));
    FLoadingScreenAttributes Screen;
    Screen.bAutoCompleteWhenLoadingCompletes=true;
    Screen.bMoviesAreSkippable=false;
    Screen.WidgetLoadingScreen=SNew(SPryorsLoading,Page);
    GetMoviePlayer()->SetupLoadingScreen(Screen);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOADING place=%d level=%s"),int32(Place),*Level);
}
