// PLAY enters the basement on foot. The lobby handles travel.
// Everything else is an object of the room (PryorsGalleryCave.cpp). Pryors.FullMenu=1 brings back the bar with nine words.
#include "PryorsGallery.h"
#include "PryorsMenu.h"
#include "PryorsInk.h"
#include "PryorsMenuScene.h"

#include "HAL/IConsoleManager.h"

namespace
{
    TAutoConsoleVariable<int32> CVarFullMenu(TEXT("Pryors.FullMenu"),0,
        TEXT("Main menu. 0: PLAY enters the basement with the Workbench layout. 1: the original full bar."));

    constexpr float PlayLeft=414,PlayTop=600,PlayHigh=66,PlayLeast=200,PlayPx=35,WordsGap=30;
    constexpr int32 ShortWords[]={PryorsMenu::Settings,PryorsMenu::Quit};
    struct FPrint { int32 Row; float X,W,H,Angle; const TCHAR* Caption; };
    constexpr FPrint Prints[]={
        {PryorsMenu::Outfit,56,126,168,-5,TEXT("Wardrobe##page")},
        {PryorsMenu::Offer,202,164,134,-2,TEXT("Season pass")},
        {PryorsMenu::Premium,386,164,134,2.6f,TEXT("Collection")}
    };
    // The words of this menu, with only the first letter as a capital.
    const TCHAR* ShortWord(int32 Row)
    {
        return Row==PryorsMenu::Enter ? TEXT("Play") : Row==PryorsMenu::Phone ? TEXT("Ksum is calling") :
            Row==PryorsMenu::Settings ? TEXT("Settings") : TEXT("Quit");
    }
    float ShortWide(int32 Row) { return PryorsMenuPen::FPen::Width(ShortWord(Row),17,PryorsType::EFace::Name); }
    const FPrint* Photo(int32 Row)
    {
        for (const auto& Print : Prints) if (Print.Row==Row) return &Print;
        return nullptr;
    }
}

namespace PryorsMenu
{
    bool Full() { return CVarFullMenu.GetValueOnAnyThread()!=0; }

    FNamePlace NamePlace()
    {
        return Full() ? FNamePlace{NameLeft,NameMiddle,NameWide} : FNamePlace{52,622.4f,335};
    }
}

// Without the basement there is nowhere to walk, so every page keeps its word.
bool APryorsGallery::ShortMenu() const { return !PryorsMenu::Full() && Basement && !Basement->Missing(); }

TArray<int32,TInlineAllocator<8>> APryorsGallery::ShortRows() const
{
    using namespace PryorsMenu;
    TArray<int32,TInlineAllocator<8>> Rows={Enter};
    // Ksum is on the line only while his phone rings.
    if (Phone.Ringing()) Rows.Add(ERow::Phone);
    for (const auto& Print : Prints) Rows.Add(Print.Row);
    for (const int32 Word : ShortWords) Rows.Add(Word);
    return Rows;
}

FBox2f APryorsGallery::ShortArea(int32 Row) const
{
    using namespace PryorsMenu;
    const float Button=PlayLeast;
    const auto Box=[](float X,float Y,float W,float H) { return FBox2f(FVector2f(X,Y),FVector2f(X+W,Y+H)); };
    if (Row==Enter) return Box(PlayLeft,PlayTop,Button,PlayHigh);
    if (Row==ERow::Phone) return Box(646,616,ShortWide(Row)+38,40);
    if (const auto* P=Photo(Row)) return Box(P->X,366-P->H,P->W,P->H);
    float All=-WordsGap,Before=0,Own=0;
    for (const int32 Other : ShortWords)
    {
        const float Long=ShortWide(Other);
        if (Other==Row) { Before=All+WordsGap; Own=Long; }
        All+=Long+WordsGap;
    }
    if (Own<=0) return FBox2f(ForceInit);
    return Box(WorkbenchRight-All+Before-WordsGap*.5f,616,Own+WordsGap,40);
}

int32 APryorsGallery::ShortHit(FVector2D At) const
{
    for (const int32 Row : ShortRows())
    {
        const FBox2f Area=ShortArea(Row);
        FVector2D Local=At;
        if (const auto* P=Photo(Row))
        {
            const FVector2D Centre(Area.GetCenter());
            Local=Centre+(At-Centre).GetRotated(-P->Angle);
        }
        if (PryorsPaper::In(Local,Area.Min.X,Area.Min.Y,Area.Max.X-Area.Min.X,Area.Max.Y-Area.Min.Y)) return Row;
    }
    return INDEX_NONE;
}

void APryorsGallery::StepMenu(bool bNext)
{
    const int32 Way=bNext ? 1 : -1;
    if (!ShortMenu()) { MenuRow=(MenuRow+PryorsMenu::Count+Way)%PryorsMenu::Count; return; }
    const auto Rows=ShortRows();
    MenuRow=Rows[(FMath::Max(0,Rows.Find(MenuRow))+Rows.Num()+Way)%Rows.Num()];
}

void APryorsGallery::NewMenu()
{
    MenuRow=PryorsMenu::Full() ? int32(PryorsMenu::Map) : PryorsMenu::Enter;
    if (!PryorsMenu::Full() && WorkbenchPhotos.IsEmpty())
        for (const TCHAR* Id : {TEXT("Hush"),TEXT("Raven"),TEXT("Pass"),TEXT("Collection")})
            WorkbenchPhotos.Add(LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/Menu/Ink/T_Ink%s.T_Ink%s"),Id,Id)));
}

void APryorsGallery::SettleMenu()
{
    if (View!=EGalleryView::Menu || bBase || bOnFoot || PageOpen() || Away()) return;
    if (ShortMenu()) { if (!ShortRows().Contains(MenuRow)) MenuRow=PryorsMenu::Enter; }
    else if (MenuRow>=PryorsMenu::Count) MenuRow=PryorsMenu::Map;
}

void APryorsGallery::PaintShortMenu(const PryorsMenuPen::FPen& Pen,float A,float Drop) const
{
    using namespace PryorsMenu;
    using PryorsPaper::RGB;
    using PryorsInk::Stamp;
    using PryorsInk::EMark;
    const auto Bone=PryorsInk::Bone.CopyWithNewOpacity(A);
    const auto Ink=PryorsInk::Ink.CopyWithNewOpacity(A);
    static TWeakObjectPtr<const APryorsGallery> PaintController;
    static int32 Selected=INDEX_NONE;
    static float Since=0;
    if (PaintController.Get()!=this || Selected!=MenuRow || Stage.Entered<Since)
    {
        PaintController=this;
        Selected=MenuRow;
        Since=Stage.Entered;
    }
    const float Age=Stage.Entered-Since;
    const auto Fade=[A](uint32 C,float Alpha=1) { return RGB(C,Alpha*A); };
    for (const int32 Row : ShortRows())
    {
        const FBox2f At=ShortArea(Row);
        const float X=At.Min.X,Y=At.Min.Y,Mid=At.GetCenter().Y;
        const bool bOn=Row==MenuRow;
        if (Row==Enter)
        {
            const float Down=bOn ? .58f+.42f*FMath::SmoothStep(0.f,.5f,Age) : 1.f;
            Stamp(Pen,EMark::Paint,410,594.5f-Drop,210,116,bOn ? Bone : PryorsInk::Wet.CopyWithNewOpacity(A),1,Down);
            Pen.Gothic(440,Mid-Drop,PlayPx,ShortWord(Row),bOn ? Ink : Bone,154);
        }
        else if (const auto* P=Photo(Row))
        {
            const float Scale=bOn ? 1.05f : 1.f;
            const float W=P->W*Scale,H=P->H*Scale;
            const auto Geo=Pen.G.MakeChild(FVector2f(W,H)*Pen.S,
                FSlateLayoutTransform(Pen.Origin+FVector2f(X+(P->W-W)*.5f,Y+(P->H-H)*.5f-Drop-(bOn ? 8.f : 0.f))*Pen.S),
                FSlateRenderTransform(FQuat2f(FMath::DegreesToRadians(P->Angle))),FVector2f(.5f,.5f));
            PryorsPaper::FPaper Paper(Geo,Pen.Out,Pen.L,Pen.S,nullptr);
            Paper.Origin=FVector2f::ZeroVector;
            for (int32 I=1;I<=5;++I) Paper.Box(2-I,5-I,W+2*I,H+2*I,Fade(0x040608,.12f),I);
            Paper.Box(0,0,W,H,bOn ? Bone : Fade(0x15120F));
            const int32 Index=Row==Outfit ? (Basement->UsesRaven() ? 1 : 0) : Row==Offer ? 2 : 3;
            if (WorkbenchPhotos.IsValidIndex(Index) && WorkbenchPhotos[Index])
            {
                UTexture2D* Image=WorkbenchPhotos[Index];
                const float Ratio=(W-11)*Image->GetSizeY()/((H-37.5f)*Image->GetSizeX());
                const FVector2f Half(.5f*FMath::Min(1.f,Ratio),.5f*FMath::Min(1.f,1.f/Ratio));
                const FVector2f Centre(.5f,.5f);
                FSlateBrush Brush;
                Brush.SetResourceObject(Image);
                Brush.SetUVRegion(FBox2f(Centre-Half,Centre+Half));
                FSlateDrawElement::MakeBox(Pen.Out,++Pen.L,Paper.At(5.5f,5.5f,W-11,H-37.5f),&Brush,ESlateDrawEffect::None,
                    bOn ? Fade(0xFFFFFF) : FLinearColor(.47f,.47f,.47f,A));
            }
            Paper.Gothic(W*.5f,H-16,15,P->Caption,bOn ? Ink : Bone,W-10,true);
            Stamp(Paper,EMark::Dab,W*.5f-32,-10,64,27,bOn ? Bone : Fade(0x0B0A09));
        }
        else
        {
            const bool Calling=Row==ERow::Phone;
            const float WordLeft=X+(Calling ? 26.f : WordsGap*.5f);
            if (Calling) Pen.Box(X+8,Mid-Drop-4.25f,8.5f,8.5f,Bone.CopyWithNewOpacity(A*FMath::Max(.25f,Phone.View.Glow)),4);
            Pen.Gothic(WordLeft,Mid-Drop,17,ShortWord(Row),Bone,0,false,true);
            if (bOn) Stamp(Pen,EMark::Stroke,WordLeft-6,Y+32-Drop,ShortWide(Row)+14,21,Bone,FMath::SmoothStep(0.f,.3f,Age));
        }
    }
}
