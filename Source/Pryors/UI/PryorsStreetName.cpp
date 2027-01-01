#include "PryorsStreetName.h"

#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFonts.h"
#include "PryorsNeighbourhood.h"
#include "PryorsSettings.h"
#include "PryorsText.h"
#include "Engine/GameViewportClient.h"
#include "Misc/ConfigCacheIni.h"
#include "Widgets/Input/SEditableText.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
    constexpr const TCHAR* StreetKey=TEXT("StreetName");

    bool Allowed(TCHAR C) { return C==' ' || C=='-' || C=='\'' || (C<256 && FChar::IsAlnum(C)); }
    // While typing, a space at the end is still wanted.
    FString Typed(const FString& Wanted)
    {
        FString Name;
        for (const TCHAR C : PryorsType::Upper(Wanted))
            if (Allowed(C) && (C!=' ' || (!Name.IsEmpty() && !Name.EndsWith(TEXT(" "))))) Name.AppendChar(C);
        return Name.Left(PryorsStreetName::MaxLength);
    }
}

class SPryorsStreetName final : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SPryorsStreetName) {}
    SLATE_END_ARGS()

    void Construct(const FArguments&,APryorsPlayerController* Owner)
    {
        PC=Owner;
        Draft=PryorsStreetName::Get();
        const auto* White=FCoreStyle::Get().GetBrush("WhiteBrush");
        const auto Font=[](PryorsType::EFace Face,float Size) { return PryorsType::Font(Face,Size); };
        ChildSlot
        [
            SNew(SDPIScaler).DPIScale_Lambda([this]{return Units;})
            [
                SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(FMargin(0,0,0,150))
                [
                    SNew(SBorder).BorderImage(White).BorderBackgroundColor(FLinearColor::FromSRGBColor(FColor(58,52,56,200))).Padding(FMargin(16,12))
                    [
                        SNew(SBox).WidthOverride(330)
                        [
                            SNew(SVerticalBox)
                            +SVerticalBox::Slot().AutoHeight()
                            [
                                SNew(SHorizontalBox)
                                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,10,0)
                                [
                                    SNew(STextBlock).Text(FText::FromString(PryorsText::Show(TEXT("STREET"))))
                                    .Font(Font(PryorsType::EFace::Label,20)).ColorAndOpacity(FLinearColor(.72f,.76f,.82f))
                                ]
                                +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
                                [
                                    SAssignNew(Edit,SEditableText).Text(FText::FromString(Draft))
                                    .Font(Font(PryorsType::EFace::Label,20)).ColorAndOpacity(FLinearColor::White)
                                    .SelectAllTextWhenFocused(true)
                                    .OnTextChanged(this,&SPryorsStreetName::Changed)
                                    .OnKeyDownHandler(this,&SPryorsStreetName::KeyDown)
                                ]
                                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(8,0,0,0)
                                [
                                    SNew(STextBlock).Font(Font(PryorsType::EFace::Label,11))
                                    .Text_Lambda([this]{return FText::FromString(FString::Printf(TEXT("%d/%d"),Draft.Len(),PryorsStreetName::MaxLength));})
                                ]
                            ]
                            +SVerticalBox::Slot().AutoHeight().Padding(0,8,0,0)
                            [
                                SNew(STextBlock).Text(FText::FromString(PryorsText::Show(TEXT("Enter  Save     Esc  Cancel"))))
                                .Font(Font(PryorsType::EFace::Label,11))
                            ]
                        ]
                    ]
                ]
            ]
        ];
    }

    void Begin()
    {
        if (auto* Player=Cast<APryorsCharacter>(PC->GetPawn())) Player->SuspendMatchInput();
        PC->FlushPressedKeys();
        PC->bShowMouseCursor=true;
        PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Edit).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    }

    void End()
    {
        if (!PC.IsValid()) return;
        PC->FlushPressedKeys();
        PC->bShowMouseCursor=false;
        PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    }

    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override
    {
        SCompoundWidget::Tick(Geometry,Time,Delta);
        const FVector2D Size=Geometry.GetAbsoluteSize();
        Units=FMath::Max(.1f,float(FMath::Min(Size.X/1152.,Size.Y/684.))/FMath::Max(.1f,Geometry.GetAccumulatedLayoutTransform().GetScale()));
    }

    virtual FReply OnMouseButtonDown(const FGeometry&,const FPointerEvent&) override
    {
        FSlateApplication::Get().SetKeyboardFocus(Edit);
        return FReply::Handled();
    }

private:
    void Changed(const FText& Value)
    {
        Draft=Typed(Value.ToString());
        if (!Value.ToString().Equals(Draft,ESearchCase::CaseSensitive)) Edit->SetText(FText::FromString(Draft));
    }

    FReply KeyDown(const FGeometry&,const FKeyEvent& Event)
    {
        const FKey Key=Event.GetKey();
        if (Key!=EKeys::Enter && Key!=EKeys::Escape) return FReply::Unhandled();
        if (Event.IsRepeat()) return FReply::Handled();
        if (Key==EKeys::Enter && PC.IsValid())
        {
            PryorsStreetName::Set(Draft);
            PryorsNeighbourhood::ShowName(*PC->GetWorld());
        }
        PryorsStreetName::Close();
        return FReply::Handled();
    }

    TWeakObjectPtr<APryorsPlayerController> PC;
    TSharedPtr<SEditableText> Edit;
    FString Draft;
    float Units=1;
};

namespace
{
    // The viewport owns it, so leaving the level removes it too.
    TWeakPtr<SPryorsStreetName> Shown;
    TWeakObjectPtr<UGameViewportClient> ShownIn;
}

FString PryorsStreetName::Clean(const FString& Wanted) { return Typed(Wanted).TrimStartAndEnd(); }

FString PryorsStreetName::Get()
{
    FString Name;
    if (PryorsSettings::UsesFile()) GConfig->GetString(PryorsSettings::Section,StreetKey,Name,GGameUserSettingsIni);
    return Clean(Name);
}

void PryorsStreetName::Set(const FString& Name)
{
    if (!PryorsNeighbourhood::OwnsStreet() || !PryorsSettings::UsesFile()) return;
    GConfig->SetString(PryorsSettings::Section,StreetKey,*Clean(Name),GGameUserSettingsIni);
    PryorsSettings::Commit();
}

bool PryorsStreetName::IsOpen() { return Shown.IsValid(); }

void PryorsStreetName::Open(APryorsPlayerController& PC)
{
    auto* Viewport=PC.GetWorld()->GetGameViewport();
    if (!PryorsNeighbourhood::OwnsStreet() || IsOpen() || !Viewport || !PC.IsLocalController()) return;
    const auto Widget=SNew(SPryorsStreetName,&PC);
    Shown=Widget;
    ShownIn=Viewport;
    Viewport->AddViewportWidgetContent(Widget,30);
    Widget->Begin();
}

void PryorsStreetName::Close()
{
    const auto Widget=Shown.Pin();
    if (!Widget) return;
    Shown.Reset();
    Widget->End();
    if (ShownIn.IsValid()) ShownIn->RemoveViewportWidgetContent(Widget.ToSharedRef());
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsStreetNameTest,"Pryors.Home.StreetName",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsStreetNameTest::RunTest(const FString& Parameters)
{
    using PryorsStreetName::Clean;
    TestEqual(TEXT("Capitals and single spaces"),Clean(TEXT("  do   norte ")),FString(TEXT("DO NORTE")));
    TestEqual(TEXT("Limit"),Clean(TEXT("abcdefghijklmnopqrs")).Len(),PryorsStreetName::MaxLength);
    TestEqual(TEXT("No space left at the limit"),Clean(TEXT("abcdefghijklm nop")),FString(TEXT("ABCDEFGHIJKLM")));
    TestEqual(TEXT("Marks removed"),Clean(TEXT("a<b>%s\n\"c\"")),FString(TEXT("ABSC")));
    TestTrue(TEXT("Empty"),Clean(TEXT("  ")).IsEmpty());
    return true;
}
#endif
