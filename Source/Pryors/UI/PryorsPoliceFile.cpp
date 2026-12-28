#include "PryorsPoliceFile.h"
#include "PryorsCar.h"
#include "PryorsDrumMenu.h"
#include "PryorsFonts.h"
#include "PryorsKeyArt.h"
#include "PryorsMenu.h"
#include "PryorsInk.h"
#include "PryorsMugshot.h"
#include "PryorsRecord.h"
#include "PryorsStreet.h"
#include "PryorsText.h"
#include "PryorsTrust.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "ImageUtils.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Slate/WidgetRenderer.h"
#include "UObject/StrongObjectPtr.h"
#include "Widgets/SLeafWidget.h"

namespace PryorsPoliceFile
{
namespace
{
    using PryorsDrumMenu::Part;
    using PryorsHaze::RGB;
    using PryorsRecord::ChargeCount;
    using PryorsRecord::PerSheet;
    using PryorsRecord::Sheets;
    using PryorsText::Show;
    using PryorsType::EFace;

    // In the order of PryorsRecord::ECharge. Words in [brackets] stay blacked out until the charge is proven.
    const TCHAR* const Charges[]={
        TEXT("[Emptied] the Bay Bank"),TEXT("[Opened four] cash machines in one night"),
        TEXT("Walked into the police station with [a real pass]"),TEXT("Got away from [ten] alarms"),
        TEXT("[Drilled] the captain\u2019s safe [unnoticed]"),TEXT("[Emptied a vault] without a single shot"),
        TEXT("[Cleared out all] [four] jewelry [displays]"),TEXT("Sold [gold bars] at the dock"),
        TEXT("Burgled [ten] houses"),TEXT("Took the [medicine] from the hospital"),
        TEXT("Lost the police [on a motorcycle]"),TEXT("Filled [a whole trunk] with loot"),
        TEXT("[Carried] three gold bars [over the bridge]"),TEXT("Broke into the [pawn shop] gun cabinet"),
        TEXT("Opened a wall safe with [one lockpick]"),TEXT("[Opened twelve] safe deposit boxes in one night"),
        TEXT("Switched off the [cameras] before going in"),TEXT("Finished [ten] jobs"),
        TEXT("Got away with [no armour] left"),TEXT("Robbed [the bank] and [the jewelry store] in one night"),
        TEXT("Cleaned out the [corner store]"),TEXT("Opened the [dock] container"),
        TEXT("[Emptied the bank] alone"),TEXT("Crossed the bridge [with the siren on]")};
    static_assert(UE_ARRAY_COUNT(Charges)==ChargeCount);
    // First sheet of a file with a theme, in the order of PryorsRecord::EThemeCharge.
    struct FTheme { const TCHAR* Title; const TCHAR* Known; const TCHAR* Idea; const TCHAR* Pick; const TCHAR* List[PerSheet]; };
    const FTheme Themes[]={
        {TEXT("GHOST"),TEXT("The Ghost"),TEXT("Nobody saw you"),TEXT("Choose Ghost"),{
            TEXT("Emptied the jewelry store [with no alarm]"),TEXT("Robbed the bank and [no alarm rang]"),
            TEXT("Turned off [three] alarm panels in one night"),TEXT("Burgled [five] houses in one night, no alarm"),
            TEXT("Took the captain\u2019s safe [in silence]"),TEXT("Blinded [four] security cameras in one night"),
            TEXT("Left the hospital [before anyone knew]"),TEXT("Sold [50 000] in a night with no alarm")}},
        {TEXT("DRIVER"),TEXT("The Driver"),TEXT("Settled on the road"),TEXT("Choose Driver"),{
            TEXT("Escaped with a full trunk [and police behind]"),TEXT("Lost the police [three] times in one night"),
            TEXT("Crossed the bridge [with gold] and the siren on"),TEXT("Got away in [five] different cars"),
            TEXT("Took [the whole squad] out of a robbery"),TEXT("Got away on a motorcycle [with a gold bar]"),
            TEXT("Sold loot from [a stolen police car]"),TEXT("Reached the dock [on the rims]")}}};
    constexpr int32 ThemeSheets=UE_ARRAY_COUNT(Themes);
    static_assert(ThemeSheets==PryorsRecord::ThemeCount-1);
    const TCHAR* const Months[]={TEXT("Jan##month"),TEXT("Feb##month"),TEXT("Mar##month"),TEXT("Apr##month"),TEXT("May##month"),TEXT("Jun##month"),
        TEXT("Jul##month"),TEXT("Aug##month"),TEXT("Sep##month"),TEXT("Oct##month"),TEXT("Nov##month"),TEXT("Dec##month")};

    // Seconds of the cover, of a sheet and of a charge that is being proven.
    constexpr float OpenLength=.95f, ShutLength=.75f, TurnLength=.62f, ProveLength=1, ProveStep=.62f;
    // Folder and papers over the edge of the bench, the note leaving, the theme being written, and F held down to pay.
    constexpr float HereLength=.76f, PropsLength=.6f, SentLength=.62f, NamingLength=1.2f, StampAt=.94f, PressLength=.9f;
    constexpr int32 PriceStep=1000;
    // The sheet has 1400 by 1880 units. The words outside the cover and the photograph have their own.
    constexpr float SheetWide=1400, StampWide=905;
    const FIntPoint Sizes[PictureCount]={{1024,1376},{1024,1376},{1024,1376},{512,344},{704,400},{1024,1376}};
    constexpr float EscMid=676;
    const FLinearColor Ink=RGB(0x15161A), Bar=RGB(0x101114), Soft=RGB(0x3B3D44), Line=RGB(0x888888), Red=RGB(0x8D1D16);
    constexpr const TCHAR* Section=TEXT("PoliceFile");

    uint32 SheetMask(int32 Sheet) { return ((1u<<PerSheet)-1)<<(Sheet*PerSheet); }
    uint32 ProvenMask(const PryorsRecord::FFile& File)
    {
        uint32 Mask=0;
        for (int32 I=0;I<ChargeCount;++I) if (File.Day[I]) Mask|=1u<<I;
        return Mask;
    }
    FString Number(int32 Value)
    {
        FString Out=FString::FromInt(Value);
        for (int32 At=Out.Len()-3;At>0;At-=3) Out.InsertAt(At,TEXT(' '));
        return Out;
    }
    // A translated text with one number, or two.
    FString Count(const TCHAR* Text,int32 First,int32 Second=0)
    {
        FString Out=Show(Text);
        for (const int32 Value : {First,Second})
            if (const int32 At=Out.Find(TEXT("%d"));At!=INDEX_NONE) Out=Out.Left(At)+FString::FromInt(Value)+Out.Mid(At+2);
        return Out;
    }
    // A translated text with its %s, in order.
    FString Say(const TCHAR* Text,std::initializer_list<FString> Values)
    {
        FString Out=Show(Text);
        for (const FString& Value : Values)
            if (const int32 At=Out.Find(TEXT("%s"));At!=INDEX_NONE) Out=Out.Left(At)+Value+Out.Mid(At+2);
        return Out;
    }
    FString DayOf(int32 Day) { return FString::Printf(TEXT("%02d %s"),Day%100,*Show(Months[FMath::Clamp(Day/100,1,12)-1])); }

    // The typewriter of the police. Without its file the page is written in the text face.
    FSlateFontInfo Typed(float Points)
    {
        static const TSharedRef<FCompositeFont> Face=[]
        {
            const TCHAR* File=TEXT("CourierPrime-Bold.ttf");
            return PryorsFace(FPaths::FileExists(FPaths::ProjectContentDir()/TEXT("Slate/Fonts")/File) ? File : TEXT("Barlow-Medium.ttf"));
        }();
        return FSlateFontInfo(Face,Points);
    }

    // Draws in units of the paper. The height of a word is that of its letters, as in the preview, and Y is its base line.
    struct FPress
    {
        const FGeometry& G;
        FSlateWindowElementList& Out;
        int32 Layer;
        float K;

        void Box(float X,float Y,float W,float H,FLinearColor C,int32 Over=0,const FSlateBrush* Brush=nullptr) const
        {
            if (W<=0) return;
            FSlateDrawElement::MakeBox(Out,Layer+Over,G.ToPaintGeometry(FVector2f(W,H)*K,FSlateLayoutTransform(FVector2f(X,Y)*K)),
                Brush ? Brush : FCoreStyle::Get().GetBrush("WhiteBrush"),ESlateDrawEffect::None,C);
        }
        void Frame(float X,float Y,float W,float H,float Wide,FLinearColor C) const
        {
            const float A=Wide*.5f;
            Box(X-A,Y-A,W+Wide,Wide,C,1);
            Box(X-A,Y+H-A,W+Wide,Wide,C,1);
            Box(X-A,Y-A,Wide,H+Wide,C,1);
            Box(X+W-A,Y-A,Wide,H+Wide,C,1);
        }
        // Points around the centre of a mark, in hundredths of its radius.
        void Stroke(FVector2f Centre,float R,TArray<FVector2f> Points,float Wide,FLinearColor C,int32 Over) const
        {
            const FQuat2f Tilt(-.1f);
            for (FVector2f& Point : Points) Point=(Centre+Tilt.TransformPoint(Point)*(R*.01f))*K;
            FSlateDrawElement::MakeLines(Out,Layer+Over,G.ToPaintGeometry(),MoveTemp(Points),ESlateDrawEffect::None,C,true,Wide*R*.01f*K);
        }
        // Rubber stamp of a theme: an eye crossed out, or a steering wheel.
        void Mark(int32 Theme,float X,float Y,float R,FLinearColor C) const
        {
            const FVector2f At(X,Y);
            const auto Arc=[](float Wide) { TArray<FVector2f> Out; for (int32 I=0;I<=32;++I) Out.Add(FVector2f(FMath::Cos(I*UE_TWO_PI/32),FMath::Sin(I*UE_TWO_PI/32))*Wide); return Out; };
            Stroke(At,R,Arc(11),22,C,3);
            if (Theme==PryorsRecord::Ghost)
            {
                TArray<FVector2f> Eye;
                for (int32 I=0;I<=40;++I)
                {
                    const float T=I%20/20.f,Side=I<20 ? 88 : -88;
                    Eye.Add(I==40 ? FVector2f(-88,0) : FVector2f(Side*(2*T-1),-Side*2*T*(1-T)));
                }
                Stroke(At,R,MoveTemp(Eye),12,C,3);
                Stroke(At,R,{{-66,68},{66,-68}},34,FLinearColor::White,4);
                Stroke(At,R,{{-72,74},{72,-74}},12,C,5);
                return;
            }
            Stroke(At,R,Arc(86),12,C,3);
            for (const float Way : {UE_HALF_PI,UE_PI*7/6+.1f,UE_PI*11/6-.1f}) Stroke(At,R,{{0,0},FVector2f(FMath::Cos(Way),FMath::Sin(Way))*84},17,C,3);
        }
        // The approved dark letters, never typed in a font. Middle is the height of their centre. Returns where they end.
        float Name(float X,float Middle,float H,int32 Over=2) const
        {
            static TStrongObjectPtr<UTexture2D> Art;
            if (!Art.IsValid()) Art.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/Menu/Ink/T_InkLogoDark.T_InkLogoDark")));
            const float W=H/PryorsInk::LogoRatio;
            if (Art.IsValid())
            {
                FSlateBrush Brush;
                Brush.SetResourceObject(Art.Get());
                Brush.ImageSize=FVector2f(W,H);
                Box(X,Middle-H*.5f,W,H,FLinearColor::White,Over,&Brush);
            }
            return X+W;
        }
        FSlateFontInfo Type(float Px,float Spacing=0) const { return Spaced(Typed(Px*K*.75f),Px,Spacing); }
        FSlateFontInfo Face(EFace Which,float Px,float Spacing=0) const
        {
            FSlateFontInfo Font=PryorsType::Font(Which,Px*K*.75f);
            Font.Size/=PryorsType::Fit(Which);
            return Spaced(Font,Px,Spacing);
        }
        float Wide(const FString& Words,const FSlateFontInfo& Font) const { return Measure().Measure(Words,Font).X/K; }
        // Align: 0 from X to the right, .5 around it and 1 ending there.
        void Words(const FString& Text,float X,float Y,const FSlateFontInfo& Font,FLinearColor C=Ink,float Align=0,int32 Over=2) const
        {
            if (Text.IsEmpty()) return;
            const FVector2f Size(Measure().Measure(Text,Font));
            const float Base=Measure().GetMaxCharacterHeight(Font)+Measure().GetBaseline(Font);
            FSlateDrawElement::MakeText(Out,Layer+Over,G.ToPaintGeometry(Size,FSlateLayoutTransform(FVector2f(X*K-Size.X*Align,Y*K-Base))),
                Text,Font,ESlateDrawEffect::None,C);
        }
    private:
        static FSlateFontInfo Spaced(FSlateFontInfo Font,float Px,float Spacing)
        {
            Font.LetterSpacing=FMath::RoundToInt32(1000*Spacing/Px);
            return Font;
        }
        static FSlateFontMeasure& Measure() { return *FSlateApplication::Get().GetRenderer()->GetFontMeasureService(); }
    };

    // One charge in lines. A hidden word is one that waits for the proof.
    struct FWordAt { FString Word; float X=0,Wide=0; int32 Line=0; bool bHidden=false; };
    TArray<FWordAt> Lay(const FString& Charge,const FPress& P,const FSlateFontInfo& Font,int32& Lines)
    {
        constexpr float Column=996;
        TArray<FString> Words;
        Charge.ParseIntoArray(Words,TEXT(" "));
        const float Space=P.Wide(TEXT("n n"),Font)-2*P.Wide(TEXT("n"),Font);
        TArray<FWordAt> Out;
        bool bHidden=false;
        float X=0;
        Lines=1;
        for (FString& Word : Words)
        {
            if (Word.RemoveFromStart(TEXT("["))) bHidden=true;
            const bool bLast=Word.RemoveFromEnd(TEXT("]"));
            const float Wide=P.Wide(Word,Font);
            if (X>0 && X+Wide>Column) { X=0; ++Lines; }
            Out.Add({Word,X,Wide,Lines-1,bHidden});
            X+=Wide+Space;
            if (bLast) bHidden=false;
        }
        return Out;
    }

    class SPrint : public SLeafWidget
    {
    public:
        SLATE_BEGIN_ARGS(SPrint) {}
            SLATE_ARGUMENT(const FDossier*,Page)
            SLATE_ARGUMENT(EPicture,Which)
            SLATE_ARGUMENT(int32,Sheet)
            SLATE_ARGUMENT(UTexture2D*,Portrait)
            SLATE_ARGUMENT(UTexture*,LeaderPhoto)
        SLATE_END_ARGS()
        void Construct(const FArguments& Args) { Page=Args._Page; Which=Args._Which; Sheet=Args._Sheet; Portrait=Args._Portrait; LeaderPhoto=Args._LeaderPhoto; }
        virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Sizes[Which]); }
        // The widget is drawn once, inside Print, while the page is there.
        virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle&,bool) const override
        {
            const FVector2f Size(G.GetLocalSize());
            const FPress P{G,Out,Layer+1,Page->View.bNewspaper ? Size.X/2048.f : Size.X/(Which==Stamp ? StampWide : Which==Photo ? float(Sizes[Photo].X) : SheetWide)};
            P.Box(0,0,Size.X/P.K,Size.Y/P.K,FLinearColor::White);
            if (Page->View.bNewspaper) { Newspaper(P); return Layer+10; }
            switch (Which)
            {
            case Left: Totals(P); break;
            case Stamp: Outside(P); break;
            case Photo: Portraits(P); break;
            case Note: Ransom(P); break;
            default: List(P); break;
            }
            return Layer+8;
        }
    private:
        void Newspaper(const FPress& P) const
        {
            // Measure the actual face, including fallback glyphs. Never abbreviate a balance or a player name.
            const auto FitText=[&P](const FString& Value,EFace Face,float Size,float Width)
            {
                FSlateFontInfo Font=P.Face(Face,Size);
                for (int32 Pass=0;Pass<3;++Pass)
                {
                    const float Measured=P.Wide(Value,Font);
                    if (Measured<=Width) break;
                    Size*=.985f*Width/Measured;
                    Font=P.Face(Face,Size);
                }
                return Font;
            };
            const auto Upper=[](const FString& Value) { return PryorsType::Upper(Value); };
            const FSlateBrush PaintMark=PryorsInk::Picture(PryorsInk::EMark::Paint);
            const FSlateBrush BrushMark=PryorsInk::Picture(PryorsInk::EMark::Brush);
            // The masthead is a printed name, the same in both languages.
            const FSlateFontInfo Masthead=P.Face(EFace::Name,236);
            const FString First=TEXT("The");
            P.Words(First,48,168,Masthead);
            P.Words(TEXT("Post"),P.Name(48+P.Wide(First,Masthead)+40,109,200)+40,168,Masthead);
            P.Box(1552,25,466,153,Ink,1,&BrushMark);
            const FString Edition=Upper(Show(TEXT("Latest edition")));
            P.Words(Edition,1785,93,FitText(Edition,EFace::Label,52,382),FLinearColor::White,.5f);
            P.Words(Upper(Show(TEXT("Porto · Gaia"))),1785,145,P.Face(EFace::Label,42),FLinearColor::White,.5f);
            P.Box(48,212,1952,8,Ink);
            P.Box(48,1348,1952,7,Ink);

            if (!Page->bRankingAvailable || Page->Standings.IsEmpty())
            {
                const FString Status=Page->bRankingAvailable ? Show(TEXT("No players ranked yet")) : Show(TEXT("Ranking unavailable"));
                P.Words(Status,1024,852,FitText(Status,EFace::Title,116,1840),Ink,.5f);
                return;
            }

            const auto IsReader=[this](const PryorsOnline::FStanding& Entry)
            {
                if (Entry.Tag!=Page->ReaderTag) return false;
                return !Page->ReaderAlias.IsEmpty() && Entry.Alias==Page->ReaderAlias;
            };
            const auto Pencil=[&P](float X,float Y,float Width,float Weight)
            {
                TArray<FVector2f> Points;
                for (const FVector2f& Point : {FVector2f(0,0),FVector2f(.23f,-.5f),FVector2f(.61f,-.3f),FVector2f(.94f,-.85f),FVector2f(1,-.7f)})
                    Points.Add(FVector2f(X+Width*Point.X,Y+Weight*Point.Y)*P.K);
                FSlateDrawElement::MakeLines(P.Out,P.Layer+3,P.G.ToPaintGeometry(),MoveTemp(Points),ESlateDrawEffect::None,Red,true,Weight*P.K);
            };
            const auto& Leader=Page->Standings[0];
            // The ink runs down either side of the mugshot. Leave the entire police height wall in frame.
            constexpr float Centre=504,PhotoWidth=552,PhotoHeight=690,PhotoTop=392;
            constexpr float PhotoLeft=Centre-PhotoWidth*.5f;
            P.Box(26,242,956,302,Ink,1,&PaintMark);
            const FString Headline=Show(TEXT("Most wanted"));
            P.Words(Headline,Centre,356,FitText(Headline,EFace::Name,122,822),FLinearColor::White,.5f,3);
            P.Box(PhotoLeft-9,PhotoTop-9,PhotoWidth+18,PhotoHeight+18,Ink,2);
            if (LeaderPhoto)
            {
                FSlateBrush Mugshot;
                Mugshot.SetResourceObject(LeaderPhoto);
                Mugshot.ImageSize=FVector2f(PhotoWidth,PhotoHeight);
                P.Box(PhotoLeft,PhotoTop,PhotoWidth,PhotoHeight,FLinearColor::White,3,&Mugshot);
            }
            else
            {
                const FString Missing=Show(TEXT("Photo unavailable"));
                P.Words(Missing,Centre,PhotoTop+PhotoHeight*.5f+20,FitText(Missing,EFace::Label,62,490),FLinearColor::White,.5f,3);
            }
            const FSlateFontInfo LeadFace=FitText(Leader.Alias,EFace::Title,116,889);
            P.Words(Leader.Alias,Centre,1198,LeadFace,Ink,.5f);
            const float LeadWidth=P.Wide(Leader.Alias,LeadFace);
            if (IsReader(Leader)) Pencil(Centre-LeadWidth*.5f,1225,LeadWidth,7);
            const FString Fortune=TEXT("$ ")+Number(Leader.Money);
            P.Words(Fortune,Centre,1316,FitText(Fortune,EFace::Label,103,876),Ink,.5f);

            P.Box(1002,252,4,1064,Ink);
            P.Box(1029,236,991,157,Ink,1,&BrushMark);
            P.Words(Show(TEXT("Top 10")),1100,344,P.Face(EFace::Name,116),FLinearColor::White);
            const FString Balance=Upper(Show(TEXT("Balance")));
            P.Words(Balance,1945,340,FitText(Balance,EFace::Label,52,366),FLinearColor::White,1);
            const int32 Entries=FMath::Min(10,Page->Standings.Num());
            for (int32 I=0;I<Entries;++I)
            {
                const auto& Entry=Page->Standings[I];
                const float Y=465+92*I;
                const FString Amount=TEXT("$ ")+Number(Entry.Money);
                const FSlateFontInfo AmountFace=FitText(Amount,EFace::Label,I==0 ? 71 : 62,379);
                const FSlateFontInfo AliasFace=FitText(Entry.Alias,EFace::Label,I==0 ? 74 : 66,824-P.Wide(Amount,AmountFace));
                if (I) P.Box(1058,Y-66,926,2,Line);
                P.Words(FString::FromInt(I+1),1115,Y,P.Face(EFace::Label,47),Soft,1);
                P.Words(Entry.Alias,1141,Y,AliasFace);
                P.Words(Amount,1984,Y,AmountFace,Ink,1);
                if (IsReader(Entry)) Pencil(1138,Y+14,P.Wide(Entry.Alias,AliasFace)+7,5);
            }
        }
        void Head(const FPress& P,const FString& Corner) const
        {
            P.Words(Show(TEXT("Police")),P.Name(86,94,84)+18,122,P.Face(EFace::Title,46));
            P.Words(PryorsType::Upper(Corner),1310,120,P.Face(EFace::Label,36),Ink,1);
            P.Box(90,140,1220,8,Ink,1);
        }
        FString FileNumber() const { return Show(TEXT("File no."))+TEXT(" ")+FString::FromInt(Page->File.Number); }
        void Totals(const FPress& P) const
        {
            const auto& File=Page->File;
            Head(P,FileNumber());
            P.Words(Page->Name,90,1100,P.Type(150,-6));
            FString Heists=Show(TEXT("None yet"));
            if (File.Heists || File.CaughtTimes)
                Heists=Number(File.Heists)+TEXT(", ")+(!File.CaughtTimes ? Show(TEXT("never caught")) : File.CaughtTimes==1 ? Show(TEXT("caught once")) :
                    Count(TEXT("caught %d times"),File.CaughtTimes));
            const int32 Earlier=File.Number-1;
            const bool bNamed=File.Theme || Page->Mode==EMode::Theme;
            const float Named=Page->Naming<0 ? 1 : Page->Naming/NamingLength;
            const FString Known=File.Theme ? Show(Themes[File.Theme-1].Known) : FString();
            const FString Rows[][2]={
                {PryorsOnline::On() ? TEXT("Most wanted") : TEXT("Fame"),
                    PryorsOnline::On() ? (PryorsOnline::MostWanted().IsEmpty() ? Show(TEXT("None yet")) : PryorsOnline::MostWanted().Left(14)) : Number(File.Fame)},
                {TEXT("Stolen so far"),TEXT("$ ")+Number(File.Stolen)},
                {TEXT("Heists##file"),Heists},
                {TEXT("Known contact"),Page->Contact.IsEmpty() ? Show(TEXT("None##contact")) : Page->Contact},
                {bNamed ? TEXT("Known as") : TEXT("Last seen in"),bNamed ? Known.Left(FMath::RoundToInt32(Known.Len()*Part(Named,0,.6f))) : Page->Car.IsEmpty() ? Show(TEXT("On foot")) : Page->Car},
                {TEXT("Earlier files"),Earlier ? Count(TEXT("%d, burned"),Earlier) : Show(TEXT("None##files"))}};
            constexpr float Top=1152,Step=92;
            for (int32 I=0;I<int32(UE_ARRAY_COUNT(Rows));++I)
            {
                const float Y=Top+I*Step;
                P.Box(90,Y,1220,3,Line,1);
                P.Words(PryorsType::Upper(Show(Rows[I][0])),90,Y+60,P.Face(EFace::Label,37),Soft);
                P.Words(Rows[I][1],520,Y+61,P.Type(45));
            }
            P.Box(90,Top+UE_ARRAY_COUNT(Rows)*Step,1220,3,Line,1);
            if (const float Down=Part(Named,.78f,.88f);File.Theme && Down>0) P.Mark(File.Theme,1165,1045,86*(1.35f-.35f*Down),Red.CopyWithNewOpacity(.92f*Down));
            // Marks of the burned files, beside their count.
            float X=1270;
            for (int32 Theme=ThemeSheets;Theme>0;--Theme) if (File.Marks>>Theme&1) { P.Mark(Theme,X,Top+(UE_ARRAY_COUNT(Rows)-.5f)*Step,30,Ink); X-=84; }
        }
        void List(const FPress& P) const
        {
            const auto& File=Page->File;
            const bool bChoosing=Page->Mode==EMode::Theme;
            const int32 Named=bChoosing ? Sheet+1 : Sheet ? 0 : File.Theme;
            const FTheme* Theme=Named ? &Themes[Named-1] : nullptr;
            constexpr float Top=392,Step=160;
            // Under the list on the sheet of a theme, where its idea takes the usual place.
            const float Counts=Theme ? Top+PerSheet*Step+74 : 356;
            Head(P,bChoosing ? FileNumber() : Page->Name);
            P.Words(Show(Theme ? Theme->Title : TEXT("CHARGES")),86,292,P.Face(EFace::Title,112,-4));
            if (Theme)
            {
                P.Words(PryorsType::Upper(Show(Theme->Idea)),90,356,P.Face(EFace::Label,42));
                P.Mark(Named,1225,262,80,Red);
            }
            if (bChoosing) P.Words(TEXT("+ ")+PryorsType::Upper(Show(TEXT("and the 16 usual charges"))),90,Counts,P.Face(EFace::Label,42));
            else
            {
                P.Words(PryorsType::Upper(Count(TEXT("%d of %d proven"),File.ProvenCount(),ChargeCount)),90,Counts,P.Face(EFace::Label,42));
                P.Words(FString::Printf(TEXT("%d / %d"),Sheet+1,int32(Sheets)),1310,Counts,P.Face(EFace::Label,42),Ink,1);
            }
            const FSlateFontInfo Font=P.Type(45);
            for (int32 I=0,Turn=0;I<PerSheet;++I)
            {
                const int32 Charge=Sheet*PerSheet+I;
                const float Y=Top+I*Step;
                // 0 blacked out, 1 proven. The new ones of this sheet go one after the other.
                float Done=!bChoosing && File.Day[Charge] ? 1 : 0;
                if (!bChoosing && Page->Fresh>>Charge&1) Done=Page->Proving>=0 && Sheet==Page->Sheet ? Part(Page->Proving-ProveStep*Turn++,0,ProveLength) : 0;
                int32 Lines=1;
                const TArray<FWordAt> Words=Lay(Show(Theme ? Theme->List[I] : Charges[Charge]),P,Font,Lines);
                const float Base=Y+80-(Lines-1)*28;
                P.Box(90,Y,1220,3,Line,1);
                P.Frame(92,Y+59,42,42,5,Ink);
                for (const FWordAt& Word : Words) P.Words(Word.Word,164+Word.X,Base+Word.Line*56+14,Font,Done>0 ? Ink : RGB(0x33353B));
                // Hidden words side by side share one bar, which goes away to the right.
                const float Hidden=1-Part(Done,0,.45f);
                for (int32 W=0;W<Words.Num() && Hidden>0;++W)
                {
                    if (!Words[W].bHidden) continue;
                    const FWordAt& First=Words[W];
                    while (Words.IsValidIndex(W+1) && Words[W+1].bHidden && Words[W+1].Line==First.Line) ++W;
                    const float End=Words[W].X+Words[W].Wide+6,Wide=(End-First.X+6)*Hidden;
                    P.Box(164+End-Wide,Base+First.Line*56-22,Wide,46,Bar,3);
                }
                if (const float Cross=Part(Done,.6f,.72f);Cross>0)
                    P.Words(TEXT("X"),113,Y+81+22*(1.5f-.5f*Cross),P.Type(66*(1.5f-.5f*Cross)),Ink.CopyWithNewOpacity(Cross),.5f,4);
                if (Done>=.75f)
                {
                    const FString Day=DayOf(File.Day[Charge]);
                    P.Words(Day.Left(FMath::FloorToInt32(Part(Done,.75f,1)*Day.Len()+.001f)),1310,Y+94,P.Face(EFace::Label,38),Ink,1);
                }
            }
            P.Box(90,Top+PerSheet*Step,1220,3,Line,1);
        }
        void Outside(const FPress& P) const
        {
            P.Frame(82,68,740,470,9,Ink);
            constexpr float NameHigh=104,NameGap=20;
            const FString Police=PryorsType::Upper(Show(TEXT("Police")));
            const FSlateFontInfo PoliceFace=P.Face(EFace::Title,62);
            const float NameLeft=452-(NameHigh/PryorsInk::LogoRatio+NameGap+P.Wide(Police,PoliceFace))*.5f;
            P.Words(Police,P.Name(NameLeft,137,NameHigh)+NameGap,158,PoliceFace);
            P.Box(82,198,740,7,Ink,1);
            // The folder of another player has their name on it.
            const bool bOther=Page->Mode==EMode::Ask || Page->Mode==EMode::Paid;
            const FString Name=bOther ? PryorsType::Upper(Page->Deal.Alias) : Page->Name;
            const float Fits=FMath::Min(1.f,690/FMath::Max(1.f,P.Wide(Name,P.Type(128))));
            P.Words(Name,452,348-20*(1-Fits),P.Type(128*Fits),Ink,.5f);
            P.Words(PryorsType::Upper(bOther ? Show(TEXT("File no."))+TEXT(" ")+FString::FromInt(Page->Deal.Number) : FileNumber()),452,468,P.Face(EFace::Label,74),Ink,.5f);
        }
        // One line of letters cut from the newspaper. Each place keeps its own cut, so only the digits that change move.
        static void Cut(const FPress& P,const FString& Words,float Y,float Size,int32 Seed)
        {
            static const FLinearColor Papers[][2]={{RGB(0xD9CFB4),Ink},{RGB(0xE9E3D2),Ink},{RGB(0x1B1B1D),RGB(0xEFE9DA)},{RGB(0xC9C0AA),Ink},{RGB(0x9C2019),RGB(0xF3ECDD)},{RGB(0xE2D8BF),Ink}};
            struct FScrap { FString Letter; float X,Wide,Px,High,Tilt,Down; int32 Face,Paper; };
            const auto Font=[&P](int32 Face,float Px) { return Face==0 ? P.Face(EFace::Title,Px) : Face==1 ? P.Face(EFace::Label,Px) : Face==2 ? P.Face(EFace::Text,Px) : P.Type(Px); };
            TArray<FScrap> Scraps;
            float All=0;
            for (int32 I=0;I<Words.Len();++I)
            {
                if (Words[I]==TEXT(' ')) { All+=Size*.42f; continue; }
                FRandomStream Chance(Seed*9973+I*131+int32(Words[I]));
                Chance.GetUnsignedInt();
                const int32 Face=Chance.RandRange(0,3);
                const float Px=Size*Chance.FRandRange(.86f,1.12f);
                const FString Letter=Words.Mid(I,1);
                const float Wide=P.Wide(Letter,Font(Face,Px))+Size*.24f;
                const float High=Px*(Face==3 ? .60f : .70f)+Size*Chance.FRandRange(.20f,.30f);
                Scraps.Add({Letter,All,Wide,Px,High,float(Chance.FRandRange(-.085f,.085f)),float(Size*Chance.FRandRange(-.06f,.06f)),Face,Chance.RandRange(0,int32(UE_ARRAY_COUNT(Papers))-1)});
                All+=Wide+Size*.035f;
            }
            const float Fits=FMath::Min(1.f,1190/FMath::Max(1.f,All));
            for (const FScrap& Scrap : Scraps)
            {
                const FVector2f Paper=FVector2f(Scrap.Wide,Scrap.High)*Fits;
                const auto Turned=[&](FVector2f Move)
                {
                    const FVector2f At=FVector2f(700+(Scrap.X-All*.5f)*Fits,Y+Scrap.Down*Fits-Paper.Y*.5f)+Move;
                    return P.G.MakeChild(Paper*P.K,FSlateLayoutTransform(At*P.K),FSlateRenderTransform(FQuat2f(Scrap.Tilt)),FVector2f(.5f,.5f));
                };
                const auto* White=FCoreStyle::Get().GetBrush("WhiteBrush");
                for (const float Blur : {5.f,9.f}) FSlateDrawElement::MakeBox(P.Out,P.Layer+1,Turned({Blur,Blur*1.3f}).ToPaintGeometry(),White,ESlateDrawEffect::None,RGB(0,.28f));
                const FGeometry Scrapped=Turned(FVector2f::ZeroVector);
                FSlateDrawElement::MakeBox(P.Out,P.Layer+2,Scrapped.ToPaintGeometry(),White,ESlateDrawEffect::None,Papers[Scrap.Paper][0]);
                const FPress Inside{Scrapped,P.Out,P.Layer,P.K};
                const float Px=Scrap.Px*Fits;
                Inside.Words(Scrap.Letter,Paper.X*.5f,Paper.Y*.5f+Px*(Scrap.Face==3 ? .30f : .35f),Font(Scrap.Face,Px),Papers[Scrap.Paper][1],.5f,3);
            }
        }
        void Ransom(const FPress& P) const
        {
            Cut(P,Show(TEXT("I HAVE")),330,190,1);
            Cut(P,Show(TEXT("YOUR FILE")),610,190,2);
            Cut(P,Number(Page->Deal.Price),1010,330,3);
            Cut(P,Show(TEXT("OR NO DEAL")),1450,150,4);
        }
        // Two prints side by side with a white edge: one side and the other.
        void Portraits(const FPress& P) const
        {
            if (!Portrait) return;
            constexpr float Edge=18,Gap=10,Wide=(704-2*Edge-Gap)*.5f,High=400-2*Edge;
            for (int32 I=0;I<2;++I)
            {
                FSlateBrush Brush;
                Brush.SetResourceObject(Portrait);
                Brush.ImageSize=FVector2f(Wide,High);
                // The frame is a little wider than the picture, which loses its lower edge.
                Brush.SetUVRegion(FBox2f(FVector2f(0,0),FVector2f(1,FMath::Min(1.f,High/Wide*Portrait->GetSizeX()/FMath::Max(1,Portrait->GetSizeY())))));
                if (I) Brush.Mirroring=ESlateBrushMirrorType::Horizontal;
                P.Box(Edge+I*(Wide+Gap),Edge,Wide,High,FLinearColor::White,1+I,&Brush);
            }
        }
        const FDossier* Page=nullptr;
        EPicture Which=Left;
        int32 Sheet=0;
        UTexture2D* Portrait=nullptr;
        UTexture* LeaderPhoto=nullptr;
    };
}

class FPad
{
public:
    FPad() :Renderer(false,true) {}
    void Print(const FDossier& Page,EPicture Which,int32 Sheet=0,UTexture* PressPhoto=nullptr)
    {
        const FIntPoint Extent=Page.View.bNewspaper ? FIntPoint(2048,1400) : Sizes[Which];
        auto& Into=Target[Which];
        if (!Into.IsValid())
        {
            Into.Reset(NewObject<UTextureRenderTarget2D>());
            Into->ClearColor=FLinearColor::White;
            Into->InitCustomFormat(Extent.X,Extent.Y,PF_B8G8R8A8,true);
            Into->UpdateResourceImmediate(true);
        }
        if (Which==Photo && Known!=Page.Portrait)
        {
            Known=Page.Portrait;
            Portrait.Reset(FPaths::FileExists(Known) ? FImageUtils::ImportFileAsTexture2D(Known) : nullptr);
        }
        Renderer.DrawWidget(Into.Get(),SNew(SPrint).Page(&Page).Which(Which).Sheet(Sheet).Portrait(Portrait.Get()).LeaderPhoto(PressPhoto),FVector2D(Extent),0.f);
    }
    // The sheet below is now the one on top.
    void Swap() { ::Swap(Target[Right],Target[Under]); }
    UTexture* Picture(EPicture Which) const { return Target[Which].Get(); }
private:
    FWidgetRenderer Renderer;
    TStrongObjectPtr<UTextureRenderTarget2D> Target[PictureCount];
    TStrongObjectPtr<UTexture2D> Portrait;
    FString Known;
};

UTexture* FDossier::Paper(EPicture Which) const { return Pad ? Pad->Picture(Which) : nullptr; }

namespace
{
    // The photograph of the wardrobe with the hair the character has now, already in front of the lines of the police.
    void Identify(FDossier& Page)
    {
        using namespace PryorsStreet;
        const FLook Look=Read();
        const bool bRaven=Look[Sex]==1 && RavenAvailable();
        const int32 Hair=bRaven ? (Look[HideHair] ? 0 : Look[Cut]+1) : Look[HideHair] ? 0 : Look[Cut];
        Page.Name=PryorsType::Upper(bRaven ? RavenName : HushName);
        Page.Portrait=FPaths::ProjectContentDir()/FString::Printf(TEXT("Pryors/People/Street/Photos/%sHair%d.jpg"),bRaven ? TEXT("Raven") : TEXT("Hush"),Hair);
        const auto& Ksum=PryorsTrust::Ksum();
        Page.Contact=Ksum.Trust>0 ? TEXT("Ksum Nole") : TEXT("");
        Page.Car.Reset();
        if (!Page.File.Car) return;
        const FString Model=APryorsCar::FleetName(Page.File.Model());
        const auto Coats=APryorsCar::Coats();
        if (Model.IsEmpty()) return;
        const FString Colour=Coats.IsValidIndex(Page.File.Coat()) ? Show(Coats[Page.File.Coat()].Name) : FString();
        // The colour goes before the car in English and after it in Portuguese.
        Page.Car=Colour.IsEmpty() ? Model : PryorsText::Portuguese() ? Model+TEXT(" ")+Colour.ToLower() : Colour+TEXT(" ")+Model;
    }
    void Seen(FDossier& Page)
    {
        const uint32 Mask=SheetMask(Page.Sheet);
        if (!(Page.Fresh&Mask)) return;
        Page.Fresh&=~Mask;
        // Automatic runs never write what the player has read.
        if (FApp::IsUnattended() || FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen"))) return;
        GConfig->SetInt(Section,TEXT("Seen"),int32(ProvenMask(Page.File)&~Page.Fresh),GGameUserSettingsIni);
    }
    // Stops the typewriter with everything of this sheet proven.
    void Rest(FDossier& Page)
    {
        if (Page.Proving<0) return;
        Seen(Page);
        Page.Proving=-1;
        Page.Pad->Print(Page,Right,Page.Sheet);
    }
    EBench BenchOf(EMode Mode)
    {
        return Mode==EMode::Ask || Mode==EMode::Paid ? EBench::Ask : Mode==EMode::Pay || Mode==EMode::Gone || Mode==EMode::Home ? EBench::Pay : EBench::File;
    }
    bool Reads(const FDossier& Page) { return Page.Mode==EMode::Read || Page.Mode==EMode::Theme; }
    bool WantsFolder(const FDossier& Page) { return Page.Mode!=EMode::Paid && Page.Mode!=EMode::Pay && Page.Mode!=EMode::Gone && Page.Coin<=0; }
    bool WantsProps(const FDossier& Page) { return !Reads(Page) && Page.Mode!=EMode::Gone; }
    bool WantsLight(const FDossier& Page) { return BenchOf(Page.Mode)!=EBench::Ask; }
    // Everything in its place and nothing on its way: only then does the page take an order.
    bool Idle(const FDossier& Page)
    {
        const FView& View=Page.View;
        return Page.bOpen && View.There() && !Page.bSwap && View.Bench==BenchOf(Page.Mode) && !Page.Answer && Page.To==INDEX_NONE && Page.Naming<0 && Page.Coin<=0 &&
            View.Here==(WantsFolder(Page) ? 1.f : 0.f) && View.Props==(WantsProps(Page) ? 1.f : 0.f) && View.Sent==(Page.bSent ? 1.f : 0.f) && (!Reads(Page) || View.Open>=1);
    }

    // What the page can show now: the player's own file, the ransoms that were paid and the files of other players.
    struct FSight { EMode Mode; int32 Held=INDEX_NONE; };
    EMode Own()
    {
        if (PryorsOnline::On() && PryorsOnline::FileState()==TEXT("held")) return PryorsOnline::Price()>0 ? EMode::Pay : EMode::Gone;
        return PryorsRecord::Current().Choosing() ? EMode::Theme : EMode::Read;
    }
    TArray<FSight> Sights()
    {
        TArray<FSight> Out={{Own()}};
        if (!PryorsOnline::On()) return Out;
        if (!PryorsOnline::Paid().IsEmpty()) Out.Add({EMode::Paid});
        for (int32 I=0;I<PryorsOnline::Holding().Num();++I) Out.Add({EMode::Ask,I});
        return Out;
    }
    int32 At(const FDossier& Page,const TArray<FSight>& All)
    {
        return All.IndexOfByPredicate([&Page](const FSight& Sight)
        {
            return Sight.Mode==Page.Mode && (Sight.Mode!=EMode::Ask || PryorsOnline::Holding()[Sight.Held].Owner==Page.Deal.Owner);
        });
    }
    // A new file and a note come before the business with others, and that comes before reading.
    FSight First(const TArray<FSight>& All)
    {
        return All.Num()>1 && All[0].Mode!=EMode::Theme && All[0].Mode!=EMode::Pay ? All[1] : All[0];
    }
    void Collect(FDossier& Page)
    {
        Page.Mode=EMode::Paid;
        Page.bSent=true;
        Page.Gain=0;
        const auto& Paid=PryorsOnline::Paid();
        for (const auto& One : Paid) Page.Gain+=One.Amount;
        Page.Deal.Alias=Paid.Num()==1 ? Paid[0].Alias : FString();
        Page.LastPaid=Paid.Num() ? Paid.Last().Id : 0;
    }
    void Take(FDossier& Page,const FSight& Sight)
    {
        Page.bFailed=false;
        Page.bSent=false;
        Page.Pressed=-1;
        Page.Told=0;
        Page.Naming=-1;
        Page.Proving=-1;
        if (Sight.Mode==EMode::Paid) { Collect(Page); return; }
        Page.Mode=Sight.Mode;
        if (Sight.Mode==EMode::Ask)
        {
            Page.Deal=PryorsOnline::Holding()[Sight.Held];
            Page.bSent=Page.Deal.Price>0;
            // It starts at half of the most, in thousands.
            if (!Page.bSent) Page.Deal.Price=FMath::Clamp(Page.Deal.Most/2/PriceStep*PriceStep,FMath::Min(PriceStep,Page.Deal.Most),Page.Deal.Most);
        }
        else
        {
            Page.Deal={};
            Page.Deal.Price=PryorsOnline::Price();
            Page.Deal.Until=PryorsOnline::Until();
        }
    }
    void Load(FDossier& Page)
    {
        Page.File=PryorsRecord::Current();
        int32 Known=0;
        GConfig->GetInt(Section,TEXT("Seen"),Known,GGameUserSettingsIni);
        const uint32 Proven=ProvenMask(Page.File);
        Page.Fresh=Proven&~uint32(Known);
        // It opens on the sheet with something new.
        Page.Sheet=Page.Fresh && Page.Mode==EMode::Read ? FMath::CountTrailingZeros(Page.Fresh)/PerSheet : 0;
        Page.To=INDEX_NONE;
        Page.View.Turn=0;
        Page.Proving=-1;
        Identify(Page);
    }
    // Lays the next thing on an empty bench and prints what it shows.
    void Dress(FDossier& Page)
    {
        Page.View.Bench=BenchOf(Page.Mode);
        Page.View.Sent=Page.bSent ? 1 : 0;
        Page.bSwap=false;
        Load(Page);
        Page.Pad->Print(Page,Stamp);
        if (Reads(Page))
        {
            Page.Pad->Print(Page,Left);
            Page.Pad->Print(Page,Right,Page.Sheet);
            Page.Pad->Print(Page,Photo);
        }
        else if (Page.Mode!=EMode::Gone) Page.Pad->Print(Page,Note);
    }
    void Switch(FDossier& Page,const FSight& Sight)
    {
        Take(Page,Sight);
        Page.bSwap=true;
    }
    // The owner can have less money now than when the note was written.
    void Limit(FDossier& Page)
    {
        if (Page.Deal.Price<=Page.Deal.Most) return;
        Page.Deal.Price=Page.Deal.Most;
        Page.bFailed=false;
        Page.Pad->Print(Page,Note);
    }
    // Something changed in the service while the page is open.
    void React(FDossier& Page)
    {
        if (!PryorsOnline::On() || Page.Answers==PryorsOnline::Answers() || !Idle(Page) || Page.Proving>=0) return;
        Page.Answers=PryorsOnline::Answers();
        if (Page.Mode==EMode::Paid || Page.Mode==EMode::Home) return;
        if (Page.Mode==EMode::Ask)
        {
            const auto& All=PryorsOnline::Holding();
            if (const auto* Now=All.FindByPredicate([&Page](const auto& One) { return One.Owner==Page.Deal.Owner; }))
            {
                Page.Deal.Most=Now->Most;
                Page.Deal.Until=Now->Until;
                if (!Page.bSent) Limit(Page);
            }
            else if (Page.bSent && !PryorsOnline::Paid().IsEmpty())
            {
                Collect(Page);
                Page.Cues.Add({TEXT("Cave_StoreCoin1"),.24f});
            }
            else Switch(Page,First(Sights()));
            return;
        }
        if (Own()!=Page.Mode) { Switch(Page,{Own()}); return; }
        if (Page.Mode==EMode::Read && PryorsRecord::Current().Encode()!=Page.File.Encode())
        {
            // The same sheet stays on top.
            const int32 Sheet=Page.Sheet;
            Load(Page);
            Page.Sheet=Sheet;
            for (const auto Part : {Stamp,Left,Photo}) Page.Pad->Print(Page,Part);
            Page.Pad->Print(Page,Right,Sheet);
        }
        else if (Page.Mode==EMode::Read || Page.Mode==EMode::Theme) Page.Pad->Print(Page,Left);
        if (Page.Mode!=EMode::Pay) return;
        Page.Deal.Until=PryorsOnline::Until();
        if (Page.Deal.Price==PryorsOnline::Price()) return;
        Page.Deal.Price=PryorsOnline::Price();
        Page.Pressed=-1;
        Page.bFailed=false;
        Page.Pad->Print(Page,Note);
        Page.Cues.Add({TEXT("Cave_PanelPaper"),.2f});
    }

    PryorsOnline::FAnswer Wait(FDossier& Page)
    {
        Page.bFailed=false;
        Page.Answer=MakeShared<int32>(0);
        return [Answer=Page.Answer](bool bOk) { *Answer=bOk ? 1 : -1; };
    }
    // The theme is written on the left and stamped.
    void Name(FDossier& Page)
    {
        Page.File=PryorsRecord::Current();
        Page.Mode=EMode::Read;
        Page.Naming=0;
        Page.Sheet=0;
        Page.Cues.Add({TEXT("Cave_Pencil"),.2f});
    }
    void Choose(FDossier& Page)
    {
        const int32 Theme=Page.Sheet+1;
        if (PryorsOnline::On()) PryorsOnline::Choose(Theme,Wait(Page));
        else if (PryorsRecord::Change([Theme](PryorsRecord::FFile& File) { return File.Choose(Theme); })) Name(Page);
        else Page.bFailed=true;
    }
    void Price(FDossier& Page,int32 Way)
    {
        const int32 Most=Page.Deal.Most,Least=FMath::Min(PriceStep,Most),Was=Page.Deal.Price;
        const int32 Next=Way>0 ? (Was/PriceStep+1)*PriceStep : FMath::DivideAndRoundUp(Was,PriceStep)*PriceStep-PriceStep;
        Page.Deal.Price=FMath::Clamp(Next,Least,Most);
        Page.bFailed=false;
        if (Page.Deal.Price==Was) return;
        Page.Pad->Print(Page,Note);
        Page.Cues.Add({TEXT("Cave_PanelPaper"),.2f});
    }
    void Answered(FDossier& Page)
    {
        const bool bOk=*Page.Answer>0;
        Page.Answer.Reset();
        Page.bFailed=!bOk;
        if (!bOk) return;
        if (Page.Mode==EMode::Theme) Name(Page);
        else if (Page.Mode==EMode::Ask)
        {
            Page.bSent=true;
            Page.Cues.Add({TEXT("Cave_PanelPaper"),.2f});
        }
        else if (Page.Mode==EMode::Pay)
        {
            Page.Mode=EMode::Home;
            Page.Coin=.35f;
            Page.Told=2.8f;
            Page.Cues.Add({TEXT("Cave_StoreCoin1"),.24f});
        }
    }
    // Folder and papers come and go over the near edge, always with the cover shut.
    void Move(FDossier& Page,float Step)
    {
        FView& View=Page.View;
        const auto Go=[Step](float& Value,bool bIn,float Length)
        {
            const float Was=Value;
            Value=FMath::Clamp(Value+(bIn ? Step : -Step)/Length,0.f,1.f);
            return Was;
        };
        Page.Coin=FMath::Max(0.f,Page.Coin-Step);
        const bool bOther=View.Bench!=BenchOf(Page.Mode);
        const bool bRead=!Page.bSwap && !bOther && Reads(Page) && View.Here>=1;
        const float Cover=View.Open;
        if (bRead)
        {
            if (Cover<=0) Page.Cues.Add({TEXT("Cave_FileOpen"),.24f});
            View.Open=FMath::Min(1.f,Cover+Step/OpenLength);
            Go(View.Light,true,PropsLength);
            return;
        }
        View.Open=FMath::Max(0.f,Cover-Step/ShutLength);
        if (Cover>.36f && View.Open<=.36f) Page.Cues.Add({TEXT("Cave_FileShut"),.18f});
        if (View.Open>0) return;
        const bool bFolder=!Page.bSwap && WantsFolder(Page),bProps=!Page.bSwap && !bOther && WantsProps(Page);
        const float Here=Go(View.Here,bFolder,HereLength),Props=Go(View.Props,bProps,PropsLength);
        Go(View.Light,WantsLight(Page) && View.Bench!=EBench::Ask,PropsLength);
        if (Here<.55f && View.Here>=.55f) Page.Cues.Add({TEXT("Cave_FileShut"),.18f});
        else if ((Here>=1 && View.Here<1) || (Props<=0 && View.Props>0) || (Props>=1 && View.Props<1)) Page.Cues.Add({TEXT("Cave_PanelPaper"),.2f});
        if (!Page.bSwap && !bOther) Go(View.Sent,Page.bSent,SentLength);
        else if (View.Props<=0 && (!Page.bSwap || View.Here<=0) && (WantsLight(Page) || View.Light<=0)) Dress(Page);
    }
    void Turn(FDossier& Page,int32 By)
    {
        const bool bTheme=Page.Mode==EMode::Theme;
        // The themes go round. The sheets of a file end.
        const int32 To=bTheme ? (Page.Sheet+ThemeSheets+By)%ThemeSheets : Page.Sheet+By;
        if (!Reads(Page) || !Idle(Page) || To<0 || To>=Sheets) return;
        Rest(Page);
        Page.Told=0;
        Page.bFailed=false;
        Page.To=To;
        Page.bForward=By>0;
        // Forward the top sheet is pulled away. Back it comes in over the one that is there.
        if (By<0)
        {
            Page.Pad->Print(Page,Under,To);
            Page.Pad->Swap();
            Page.View.Turn=1;
        }
        else Page.Pad->Print(Page,Under,To);
        Page.Cues.Add({TEXT("Cave_FilePage"),.2f});
    }
    void Leave(FDossier& Page)
    {
        if (Page.To!=INDEX_NONE) { Page.bLeave=true; return; }
        if (Page.Naming>=0) { Page.Naming=-1; Page.Pad->Print(Page,Left); Page.Pad->Print(Page,Right,Page.Sheet); }
        if (Page.View.Open>=1) Rest(Page);
        Page.bLeave=false;
        Page.bOpen=false;
        Page.Pressed=-1;
    }

    constexpr float KeyPx=14.4f, ActionPx=16, KeyGap=8, WordGap=26, KeyHigh=21;
    // A key with what it does. The mouse presses the same key.
    struct FHint
    {
        const TCHAR* Key;
        FString Action;
        FKey Press;
        bool bMain=false,bOff=false;
        float X=0,Mid=0,Alpha=1;
        float KeyWide() const { return FMath::Max(KeyHigh,PryorsDrumMenu::FPen::Width(Key,KeyPx)+14); }
        float Wide() const { using PryorsDrumMenu::FPen; return KeyWide()+KeyGap+FPen::Width(Action,ActionPx,EFace::Text); }
    };
    struct FLine { FString Text; float X=0,Mid=0,Px=17; bool bCenter=true; EFace Face=EFace::Text; };
    struct FCaptions
    {
        TArray<FHint> Hints;
        TArray<FLine> Lines;
        // From X to the right, or around it.
        float Row(float X,float Mid,TArray<FHint> Row,bool bCenter,float Alpha=1)
        {
            float All=-WordGap;
            for (const FHint& Hint : Row) All+=Hint.Wide()+WordGap;
            if (bCenter) X-=All*.5f;
            for (FHint& Hint : Row)
            {
                Hint.X=X; Hint.Mid=Mid; Hint.Alpha=Alpha;
                X+=Hint.Wide()+WordGap;
                Hints.Add(MoveTemp(Hint));
            }
            return X;
        }
        // Title and sentence to the right of X. Gives the middle of the next line.
        float Block(float X,float Mid,const FString& Title,const FString& Text)
        {
            using PryorsDrumMenu::FPen;
            Lines.Add({Title,X,Mid,28,false,EFace::Title});
            Mid+=36;
            TArray<FString> Words;
            Text.ParseIntoArray(Words,TEXT(" "));
            FString Now;
            for (const FString& Word : Words)
            {
                const FString Next=Now.IsEmpty() ? Word : Now+TEXT(" ")+Word;
                if (!Now.IsEmpty() && FPen::Width(Next,19,EFace::Text)>435) { Lines.Add({Now,X,Mid,19,false}); Mid+=26; Now=Word; }
                else Now=Next;
            }
            Lines.Add({Now,X,Mid,19,false});
            return Mid+34;
        }
    };
    // With the 24 charges proven and something on the shelf to keep.
    bool CanBurn(const FDossier& Page) { return Page.Mode==EMode::Read && Idle(Page) && Page.File.CanBurn(); }
    void Burn(FDossier& Page)
    {
        if (!CanBurn(Page)) return;
        Page.bBurn=true;
        Leave(Page);
    }
    bool CanSwitch(const FDossier& Page)
    {
        if (!PryorsOnline::On() || !Idle(Page) || Page.Mode==EMode::Home) return false;
        const auto All=Sights();
        return All.Num()>1 || At(Page,All)==INDEX_NONE;
    }
    void SwitchNext(FDossier& Page)
    {
        if (!CanSwitch(Page)) return;
        const auto All=Sights();
        if (Page.Mode==EMode::Read) Rest(Page);
        Switch(Page,All[(At(Page,All)+1)%All.Num()]);
    }
    bool CanPay(const FDossier& Page) { return PryorsOnline::Credits()>=Page.Deal.Price; }
    bool CanTurn(const FDossier& Page,int32 Way) { return Way ? Page.Sheet<Sheets-1 : Page.Sheet>0; }

    FCaptions Captions(const FDossier& Page)
    {
        FCaptions Out;
        TArray<FHint> Always={{TEXT("Esc"),TEXT("Close"),EKeys::Escape}};
        if (Page.View.bNewspaper)
        {
            Out.Row(PryorsMenu::Edge,EscMid,MoveTemp(Always),false,Page.Back);
            return Out;
        }
        if (CanBurn(Page)) Always.Add({TEXT("F"),TEXT("Burn the file"),EKeys::F});
        if (CanSwitch(Page)) Always.Add({TEXT("Tab"),TEXT("Next file"),EKeys::Tab});
        Out.Row(PryorsMenu::Edge,EscMid,MoveTemp(Always),false,Page.Back);
        if (!Idle(Page)) return Out;
        const FString Failed=!Page.bFailed ? FString() : PryorsOnline::Refusal()==TEXT("in_match") ? Show(TEXT("Your last match is still closing. Try again in a few minutes.")) :
            Show(TEXT("The service did not answer. Try again."));
        const auto& Deal=Page.Deal;
        switch (Page.Mode)
        {
        case EMode::Read:
            if (Page.Told>0) Out.Lines.Add({Show(TEXT("Prove all 24 and burn this file: the mark stays on your name.")),890,670});
            else if (Page.bSpot)
            {
                // Under the right side of the folder, and never out of the picture.
                TArray<FHint> Turns;
                if (CanTurn(Page,0)) Turns.Add({TEXT("Q"),TEXT("Previous sheet"),EKeys::Q});
                if (CanTurn(Page,1)) Turns.Add({TEXT("E"),TEXT("Next sheet"),EKeys::E,true});
                Out.Row(Page.Spot.X,FMath::Min(Page.Spot.Y+18,694.),MoveTemp(Turns),true);
            }
            break;
        case EMode::Theme:
            if (Page.bFailed) Out.Lines.Add({Failed,890,632});
            Out.Row(890,662,{{TEXT("A"),TEXT("Other theme"),EKeys::A},{TEXT("Enter"),Themes[Page.Sheet].Pick,EKeys::Enter,true}},true);
            break;
        case EMode::Ask:
            if (!Page.bSent && Deal.Most<1) Out.Lines.Add({Show(TEXT("The owner has no money. There is nothing to ask for.")),806,622});
            else if (!Page.bSent)
            {
                Out.Lines.Add({Page.bFailed ? Failed : Say(TEXT("You get %s. The other half is lost."),{Number(Deal.Price/2)})+
                    (Deal.Price>=Deal.Most ? TEXT(" ")+Show(TEXT("No more than this.")) : FString()),806,612});
                Out.Row(806,644,{{TEXT("A"),TEXT("Less"),EKeys::A,false,Deal.Price<=FMath::Min(PriceStep,Deal.Most)},{TEXT("D"),TEXT("More"),EKeys::D,false,Deal.Price>=Deal.Most},
                    {TEXT("Enter"),TEXT("Send"),EKeys::Enter,true}},true);
            }
            else
            {
                const float Mid=Out.Block(653,572,Show(TEXT("Note sent")),Say(TEXT("%s has %s h to pay %s. Then the file goes back to the station."),
                    {Deal.Alias,FString::FromInt(PryorsOnline::Hours(Deal.Until)),Number(Deal.Price)}));
                Out.Row(653,Mid,{{TEXT("E"),TEXT("Change the price"),EKeys::E}},false);
            }
            break;
        case EMode::Paid:
            Out.Block(128,274,TEXT("+ ")+Number(Page.Gain),Deal.Alias.IsEmpty() ? Show(TEXT("The owners paid and have their files back.")) : Say(TEXT("%s paid and has the file back."),{Deal.Alias}));
            break;
        case EMode::Pay:
            if (CanPay(Page)) Out.Row(640,630,{{TEXT("F"),Say(TEXT("Hold to pay %s"),{Number(Deal.Price)}),EKeys::F,true}},true);
            else Out.Lines.Add({Show(TEXT("You do not have enough money.")),640,630});
            Out.Lines.Add({Page.bFailed ? Failed : Say(TEXT("If you do not pay, it goes back to the station in %s h."),{FString::FromInt(PryorsOnline::Hours(Deal.Until))}),640,662});
            break;
        case EMode::Gone:
            Out.Block(384,316,Show(TEXT("Your file is gone")),Say(TEXT("Somebody has it and has not asked for anything yet. In %s h it goes back to the station."),{FString::FromInt(PryorsOnline::Hours(Deal.Until))}));
            break;
        case EMode::Home:
            Out.Lines.Add({Show(TEXT("Your file is back. You can burn it.")),512,670});
            break;
        }
        return Out;
    }
}

static void PrintEdition(FDossier& Page)
{
    const bool Available=PryorsOnline::RankingAvailable();
    const auto& Board=PryorsOnline::Ranking();
    const bool bSame=Page.Pad && Page.bRankingAvailable==Available && (!Available || Page.Standings==Board);
    if (bSame && !Page.bWaitingForPhoto) return;
    const bool bKnown=Available && !Board.IsEmpty() && !Board[0].Street.IsEmpty();
    UTexture* PhotoOfLeader=bKnown ? PryorsMugshot::Newspaper(Board[0].Street) : nullptr;
    if (bSame && !PhotoOfLeader) return;
    Page.bWaitingForPhoto=bKnown && !PhotoOfLeader;
    if (!Page.Pad) Page.Pad=MakeShared<FPad>();
    Page.bRankingAvailable=Available;
    Page.Standings.Reset();
    if (Available) Page.Standings=PryorsOnline::Ranking();
    Page.Pad->Print(Page,Right,0,PhotoOfLeader);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_NEWSPAPER available=%d rows=%d portrait=%d"),Available,Page.Standings.Num(),PhotoOfLeader!=nullptr);
}

void OpenNewspaper(FDossier& Page,const FString& Alias,const FString& Tag)
{
    const float Fly=Page.View.bNewspaper ? Page.View.Fly : 0;
    Page=FDossier{};
    Page.View.bNewspaper=true;
    Page.View.Fly=Fly;
    Page.bOpen=true;
    Page.ReaderAlias=Alias;
    Page.ReaderTag=Tag;
    PrintEdition(Page);
}

void Open(FDossier& Page)
{
    if (Page.View.bNewspaper) Page=FDossier{};
    PryorsRecord::Reload();
    PryorsTrust::Reload();
    if (!Page.Pad) Page.Pad=MakeShared<FPad>();
    Page.Answer.Reset();
    Page.Answers=PryorsOnline::Answers();
    Page.Coin=0;
    Page.bLeave=false;
    Page.bHeld=false;
    Page.bOpen=true;
    const EMode Was=Page.Mode;
    Take(Page,First(Sights()));
    FView& View=Page.View;
    // The camera is still coming back and sees the bench: what is there leaves first.
    if (View.Fly>0 && (Was!=Page.Mode || !Reads(Page) || View.Bench!=BenchOf(Page.Mode) || View.Props>0)) { Page.bSwap=true; return; }
    if (View.Fly<=0)
    {
        View.Open=0;
        // A new file has just arrived, so it comes in over the edge.
        View.Here=WantsFolder(Page) && Page.Mode!=EMode::Theme ? 1 : 0;
        View.Props=WantsProps(Page) ? 1 : 0;
        View.Light=WantsLight(Page) ? 1 : 0;
    }
    Dress(Page);
}

void Tick(FDossier& Page,float Dt)
{
    using namespace PryorsWorldMap;
    // A long frame must not swallow the shot.
    const float Step=FMath::Min(Dt,.05f),Before=Page.View.Fly,Cover=Page.View.Open;
    // On the way back the cover is already falling when the camera leaves.
    if (Page.bOpen) Page.View.Fly=FMath::Min(Length,Before+Step);
    else if (Cover<=.3f) Page.View.Fly=FMath::Max(0.f,Before-1.2f*Step);
    if (Page.bOpen && Before<LampAt && Page.View.Fly>=LampAt) Page.Cues.Add({TEXT("Cave_Lamp"),.225f});

    if (Page.View.bNewspaper)
    {
        Page.Rows=FMath::Clamp(Page.Rows+Step*(!Page.bOpen && Page.View.Fly<NearMenu ? 2.4f : -3.2f),0.f,1.f);
        Page.Back=FMath::Clamp(Page.Back+Step*(Page.bOpen && Page.View.Fly>=LampAt ? 3.3f : -7.f),0.f,1.f);
        if (Page.bOpen) PrintEdition(Page);
        else if (Page.View.Fly<=0) Page=FDossier{};
        return;
    }
    if (Page.bOpen && Page.View.There())
    {
        if (Page.Answer && *Page.Answer) Answered(Page);
        Move(Page,Step);
        React(Page);
    }
    else if (!Page.bOpen)
    {
        Page.View.Open=FMath::Max(0.f,Cover-Step/ShutLength);
        if (Cover>.36f && Page.View.Open<=.36f) Page.Cues.Add({TEXT("Cave_FileShut"),.18f});
    }
    if (!Page.bOpen && Page.View.Fly<=0) Page.Pad.Reset();

    const auto Ease=[Dt](float& Value,bool bIn,float In,float Out) { Value=FMath::Clamp(Value+(bIn ? Dt/In : -Dt/Out),0.f,1.f); };
    Ease(Page.Rows,!Page.bOpen && Page.View.Fly<NearMenu,.42f,.31f);
    Ease(Page.Back,Page.bOpen && Page.View.Fly>=LampAt,.3f,.14f);

    if (Page.To!=INDEX_NONE)
    {
        Page.View.Turn=FMath::Clamp(Page.View.Turn+(Page.bForward ? Step : -Step)/TurnLength,0.f,1.f);
        if (Page.View.Turn==(Page.bForward ? 1.f : 0.f))
        {
            if (Page.bForward) Page.Pad->Swap();
            Page.View.Turn=0;
            Page.Sheet=Page.To;
            Page.To=INDEX_NONE;
            if (Page.bLeave) Leave(Page);
        }
    }
    if (!Page.bOpen || !Page.Pad) return;
    if (Page.Naming>=0)
    {
        const float Was=Page.Naming;
        Page.Naming+=Step;
        if (Was<StampAt && Page.Naming>=StampAt) Page.Cues.Add({TEXT("Cave_StoreStamp1"),.24f});
        if (Page.Naming>=NamingLength)
        {
            Page.Naming=-1;
            Page.Told=7;
            Page.Pad->Print(Page,Right,Page.Sheet);
        }
        Page.Pad->Print(Page,Left);
        return;
    }
    if (!Idle(Page)) return;
    // Only now is the money on the bench, in front of the player.
    if (Page.Mode==EMode::Paid && Page.LastPaid) { PryorsOnline::SeenPaid(Page.LastPaid); Page.LastPaid=0; }
    if (Page.Told>0)
    {
        Page.Told=FMath::Max(0.f,Page.Told-Step);
        // The folder is home: the note leaves and it opens.
        if (Page.Told<=0 && Page.Mode==EMode::Home) { Page.Mode=EMode::Read; return; }
    }
    if (Page.Mode==EMode::Pay && Page.Pressed>=0)
    {
        Page.Pressed+=Step;
        if (Page.Pressed<PressLength) return;
        Page.Pressed=-1;
        PryorsOnline::Pay(Page.Deal.Price,Wait(Page));
        return;
    }
    if (Page.Mode!=EMode::Read) return;
    // The new charges of the sheet on top are typed, with one pencil stroke each. Nothing else prints the page again.
    const uint32 New=Page.Fresh&SheetMask(Page.Sheet);
    if (!New) return;
    const int32 Count=FMath::CountBits(New);
    const float Was=Page.Proving;
    Page.Proving=Was<0 ? 0 : Was+Step;
    for (int32 I=0;I<Count;++I)
        if (const float At=I*ProveStep;Was<At && Page.Proving>=At) Page.Cues.Add({TEXT("Cave_Pencil"),.2f});
    if (Page.Proving>=(Count-1)*ProveStep+ProveLength) Rest(Page);
    else Page.Pad->Print(Page,Right,Page.Sheet);
}

int32 Paint(const FDossier& Page,const FGeometry& G,FSlateWindowElementList& Out,int32 Layer)
{
    using namespace PryorsHaze;
    if (Page.Back<=.005f) return Layer;
    const FVector2f View(G.GetLocalSize());
    const float S=FMath::Max(.01f,FMath::Min(View.X/1280.f,View.Y/720.f));
    const PryorsDrumMenu::FPen Pen(G,Out,Layer,S,nullptr);
    const FCaptions All=Captions(Page);
    for (const FHint& Hint : All.Hints)
    {
        const float A=Hint.Alpha*(Hint.bOff ? .3f : 1);
        PryorsKeyArt::Key(Pen,Hint.X,Hint.Mid,Hint.KeyWide(),KeyHigh,KeyPx,Hint.Key,A);
        Pen.Note(Hint.X+Hint.KeyWide()+KeyGap,Hint.Mid,ActionPx,Hint.Action,Ivory.CopyWithNewOpacity(A),0,false,true);
        if (Page.Mode==EMode::Pay && Page.Pressed>=0 && Hint.Press==EKeys::F)
            Pen.Box(Hint.X,Hint.Mid+17,Hint.Wide()*FMath::Min(1.f,Page.Pressed/PressLength),3,PryorsInk::Bone);
    }
    for (const FLine& Said : All.Lines) Pen.Write(Said.Face,Said.X,Said.Mid,Said.Px,Said.Text,Ivory,0,Said.bCenter,true);
    return Layer;
}

void Key(FDossier& Page,const FKey& K)
{
    if (K==EKeys::Escape) { Leave(Page); return; }
    // A second press skips the shot.
    if (!Page.View.There()) { if (K==EKeys::Enter || K==EKeys::SpaceBar) Page.View.Fly=PryorsWorldMap::Length; return; }
    if (Page.View.bNewspaper) return;
    const bool bAgain=K==EKeys::F && Page.bHeld;
    if (K==EKeys::F) Page.bHeld=true;
    if (!Idle(Page)) return;
    const int32 Way=K==EKeys::Left || K==EKeys::A || K==EKeys::MouseScrollUp ? -1 : K==EKeys::Right || K==EKeys::D || K==EKeys::MouseScrollDown ? 1 : 0;
    if (K==EKeys::Tab) SwitchNext(Page);
    else if (Page.Mode==EMode::Read)
    {
        if (K==EKeys::F) { if (!bAgain) Burn(Page); }
        else if (K==EKeys::Q || (Way<0 && K!=EKeys::A)) Turn(Page,-1);
        else if (K==EKeys::E || (Way>0 && K!=EKeys::D)) Turn(Page,1);
    }
    else if (Page.Mode==EMode::Theme)
    {
        if (Way) Turn(Page,Way);
        else if (K==EKeys::Enter) Choose(Page);
    }
    else if (Page.Mode==EMode::Ask)
    {
        if (Page.bSent) { if (K==EKeys::E) { Page.bSent=false; Limit(Page); Page.Cues.Add({TEXT("Cave_PanelPaper"),.2f}); } }
        else if (Page.Deal.Most<1) return;
        else if (Way) Price(Page,K==EKeys::MouseScrollUp ? 1 : K==EKeys::MouseScrollDown ? -1 : Way);
        else if (K==EKeys::Enter) PryorsOnline::Ask(Page.Deal.Owner,Page.Deal.Price,Wait(Page));
    }
    else if (Page.Mode==EMode::Pay && K==EKeys::F && !bAgain && CanPay(Page)) { Page.bFailed=false; Page.Pressed=0; }
}

void KeyUp(FDossier& Page,const FKey& K) { if (K==EKeys::F) Release(Page); }

void MouseDown(FDossier& Page,FVector2D At)
{
    for (const FHint& Hint : Captions(Page).Hints)
        if (PryorsHaze::In(At,Hint.X-10,Hint.Mid-16,Hint.Wide()+20,32)) { Key(Page,Hint.Press); return; }
}

void Release(FDossier& Page)
{
    Page.Pressed=-1;
    Page.bHeld=false;
}
}
