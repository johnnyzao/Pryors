#include "PryorsStoreCase.h"
#include "PryorsPaper.h"
#include "PryorsFonts.h"
#include "PryorsInk.h"
#include "PryorsText.h"
#include "../Commerce/PryorsLocalCommerce.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Slate/WidgetRenderer.h"
#include "UObject/StrongObjectPtr.h"
#include "Widgets/SLeafWidget.h"

// Everything printed in the hard case of the STORE page. Each function writes one sheet, in the units of the approved
// preview, on its own place of the one picture. The light of the room does the rest.
namespace PryorsStoreCase
{
using namespace PryorsSC;
using PryorsPaper::RGB;
using PryorsType::EFace;

namespace
{
    const FLinearColor Ink=RGB(0x1A1818),Red=RGB(0x8E1F1A),Brown=RGB(0x4D3A1F),Paper=RGB(0xD8CEB6),
        Dark=RGB(0x17181A),Soft=RGB(0x3F372B),Umber=RGB(0x3B2A14),Faint=RGB(0x4B4235),Steel=RGB(0x7A7C80),
        OnInk=RGB(0xF3EEE2),OnInkSoft=RGB(0xD6D0C2);
    using PryorsInk::Bone;
    using PryorsInk::EMark;
    // Places on T_StoreArt (2048 by 1536), from Assets/Interface/Menu/Basement/Store/textures.py.
    const FBox2f Kraft(FVector2f(1252,0),FVector2f(1692,595)),Sheet(FVector2f(1252,600),FVector2f(2012,1020)),Coin(FVector2f(1704,0),FVector2f(2024,320));
    constexpr float InkRoom=12, InkBase=68, InkHigh=98;
    struct FWord { const TCHAR* Text; float Left,Top,Wide; };
    const FWord Words[]={
#define STORE_INK(Text,Left,Top,Wide) {Text,Left,Top,Wide},
#include "PryorsStoreSpots.inl"
#undef STORE_INK
    };
    const FWord* Pencilled(const FString& Text) { for (const FWord& Word : Words) if (Text==Word.Text) return &Word; return nullptr; }

    // Only the first letter of a name is a capital. Shady Club is the name of a thing.
    FString NameOf(int32 Id)
    {
        return Say(Products()[Id].Name).Replace(TEXT(" Pack"),TEXT(" pack"),ESearchCase::CaseSensitive).Replace(TEXT(" Pass"),TEXT(" pass"),ESearchCase::CaseSensitive);
    }
    FString Calm(const TCHAR* Text) { return PryorsInk::Calm(Say(Text)); }
    FString WeaponOf(int32 Id) { return Id<CosmeticCount ? FString(Products()[Id].Weapon) : FString(); }
    FString PriceOf(int32 Id) { return Products()[Id].PriceSC ? Price(Products()[Id].PriceSC) : Euros(Products()[Id].PriceCents); }
    FString Day(const FDateTime& Time)
    {
        static const TCHAR* const Months[]={TEXT("Jan##month"),TEXT("Feb##month"),TEXT("Mar##month"),TEXT("Apr##month"),TEXT("May##month"),TEXT("Jun##month"),
            TEXT("Jul##month"),TEXT("Aug##month"),TEXT("Sep##month"),TEXT("Oct##month"),TEXT("Nov##month"),TEXT("Dec##month")};
        return FString::Printf(TEXT("%d %s"),Time.GetDay(),*Say(Months[Time.GetMonth()-1]));
    }

    struct FTag
    {
        FString Sub,Name,Price,Foot,Stamp;
        TArray<TPair<FString,FString>,TInlineAllocator<3>> Rows;
        TArray<FString,TInlineAllocator<3>> Pencil;
        bool bEquipped=false;
    };
    FTag TagOf(const FCase& C,int32 Id)
    {
        const auto& W=Get();
        const auto& P=Products()[Id];
        FTag T;
        static const TCHAR* const Kinds[]={TEXT("Season"),TEXT("Monthly"),TEXT("One-time"),TEXT("Alpha Testers")};
        T.Sub=Id<CosmeticCount ? WeaponOf(Id) : Say(Kinds[Id-PassId]);
        T.Name=NameOf(Id);
        T.Price=PriceOf(Id);
        T.Foot=Id<CosmeticCount ? Calm(TEXT("COSMETIC ONLY. WEAPON STATS STAY THE SAME.")) : Id==PassId ? FString() :
            Id==PryorsBundleId ? Calm(TEXT("2 VEHICLE SKINS AND 13 WEAPON SKINS.")) :
            Calm(Id==ClubId ? TEXT("PASS NOT INCLUDED.") : TEXT("ONE-TIME PACK."));
        const auto Row=[&T](const TCHAR* Label,const FString& Value) { T.Rows.Emplace(Say(Label),Value); };
        const auto Two=[&](int32 Now,int32 Next) { Row(TEXT("You have"),Price(Now)); Row(TEXT("After"),Price(Next)); };
        const auto Short=[&T](int32 Missing)
        {
            if (PryorsText::Portuguese()) T.Pencil={TEXT("faltam"),Number(Missing),TEXT("Pry")};
            else T.Pencil={Number(Missing),TEXT("Pry short")};
        };
        const bool bAnswered=C.bOrder && C.bDone,bPaid=bAnswered && EResult(C.Result)==EResult::Ok;
        const int32 Have=W.Balance(),Level=W.PassLevel();
        const FString Reached=FString::Printf(TEXT("%d / %d"),Level,PassLevels);
        if (C.bOrder && C.Op==EOp::Gift)
        {
            T.Foot=Calm(TEXT("Up to 5 gifts per day."));
            Row(TEXT("Gift to"),Say(TEXT("Test recipient")));
            Row(TEXT("Available Pry"),Price(W.GiftBalance()));
            if (bPaid) T.Stamp=Say(TEXT("Gift sent##stamp"));
            else if (const int32 Missing=P.PriceSC-W.GiftBalance();Missing>0 && !bAnswered) Short(Missing);
        }
        else if (C.bOrder && C.Op==EOp::Refund)
        {
            T.Foot=Calm(TEXT("REFUND. WITHIN 7 DAYS. UP TO 3 PER YEAR."));
            T.Price=TEXT("+")+Price(P.PriceSC);
            if (bPaid) T.Stamp=Say(TEXT("Refunded"));
            else Two(Have,FMath::Min(MaxBalance,Have+P.PriceSC));
        }
        else if (bPaid) T.Stamp=Say(TEXT("Paid"));
        else if (W.Owns(Id))
        {
            T.bEquipped=W.Equipped(Id);
            T.Price=Say(T.bEquipped ? TEXT("Equipped") : TEXT("Owned"));
            if (Id<CosmeticCount || Id==PryorsBundleId)
            {
                const FDateTime Bought=W.BoughtAt(Id);
                if (Bought.GetTicks()) Row(TEXT("Bought"),Day(Bought)); else Row(TEXT("Unlocked"),FString());
                if (W.CanRefund(Id)) Row(TEXT("Refund until"),Day(Bought+FTimespan::FromDays(7)));
            }
            else if (Id==PassId)
            {
                Row(TEXT("Level"),Reached);
                Row(TEXT("Rewards"),W.PassReward() ? TEXT("+")+Price(W.PassReward()) : W.ClaimedPremium() ? Say(TEXT("Claimed")) : Price(700));
            }
            else if (Id==ClubId) Row(TEXT("Active until"),Day(W.ClubUntil()));
        }
        else if (Id==ClubId || Id==FounderId)
        {
            const int32 Given=Id==ClubId ? 1000 : 1500;
            Row(TEXT("You get"),Price(Given));
            Row(TEXT("After"),Price(FMath::Min(MaxBalance,Have+Given)));
        }
        else
        {
            if (Id==PassId) Row(TEXT("Level"),Reached);
            if (const int32 Missing=W.Shortfall(Id)) Short(Missing);
            else Two(Have,Have-P.PriceSC);
        }
        const TCHAR* Bad=nullptr;
        if (bAnswered && !bPaid) switch (EResult(C.Result))
        {
        case EResult::Failed: Bad=TEXT("payment declined"); break;
        case EResult::Pending: Bad=TEXT("payment pending"); break;
        case EResult::Owned: Bad=TEXT("already owned"); break;
        case EResult::Unavailable: Bad=TEXT("unavailable"); break;
        default: Bad=TEXT("not eligible"); break;
        }
        else if (!bAnswered && W.HasPending() && W.PendingProduct()==Id) Bad=TEXT("payment pending");
        if (Bad)
        {
            T.Pencil={Say(Bad)};
            if (T.Rows.Num()>1) T.Rows.SetNum(1);
        }
        return T;
    }

    enum class ESide : uint8 { Left, Middle, Right };
    struct FPress
    {
        const FGeometry& G;
        FSlateWindowElementList& Out;
        int32& Layer;
        UTexture2D* Art;
        FVector2f Origin=FVector2f::ZeroVector;
        float S=1,Wide=0,High=0;
        // Turned pieces: the angle and the point they turn around.
        float Angle=0;
        FVector2f Around=FVector2f::ZeroVector;

        // W is the width of the sheet in its own units.
        void At(int32 Spot,float W)
        {
            const FIntRect& Area=Spots[Spot].Area;
            Origin=FVector2f(Area.Min);
            S=Area.Width()/W; Wide=W; High=Area.Height()/S;
            Angle=0;
        }
        FPaintGeometry Place(float X,float Y,float W,float H,float K=1) const
        {
            const FVector2f Size(W,H);
            const FSlateLayoutTransform Where(S*K,Origin+FVector2f(X,Y)*S);
            if (Angle==0) return G.ToPaintGeometry(Size,Where);
            const FVector2f Pivot((Around.X-X)/FMath::Max(1.f,W*K),(Around.Y-Y)/FMath::Max(1.f,H*K));
            return G.ToPaintGeometry(Size,Where,FSlateRenderTransform(FQuat2D(FMath::DegreesToRadians(Angle))),FVector2D(Pivot));
        }
        void Box(float X,float Y,float W,float H,FLinearColor C,float R=0) const
        {
            const FSlateRoundedBoxBrush Brush(FLinearColor::White,R);
            FSlateDrawElement::MakeBox(Out,++Layer,Place(X,Y,W,H),&Brush,ESlateDrawEffect::None,C);
        }
        void Ring(float X,float Y,float W,float H,FLinearColor C,float Thick,float R=0,FLinearColor Fill=FLinearColor::Transparent) const
        {
            const FSlateRoundedBoxBrush Brush(Fill,R,C,Thick);
            FSlateDrawElement::MakeBox(Out,++Layer,Place(X,Y,W,H),&Brush,ESlateDrawEffect::None,FLinearColor::White);
        }
        // A mark of paint over a place.
        void Paint(EMark Mark,float X,float Y,float W,float H,FLinearColor C=PryorsInk::Ink) const
        {
            const FSlateBrush Brush=PryorsInk::Picture(Mark);
            FSlateDrawElement::MakeBox(Out,++Layer,Place(X,Y,W,H),&Brush,ESlateDrawEffect::None,C);
        }
        // A round of ink with a bone symbol: favourite, or in the rotation.
        void Badge(EMark Mark,float X,float Y,float R) const
        {
            Box(X-R,Y-R,R*2,R*2,PryorsInk::Ink,R);
            Paint(Mark,X-R,Y-R,R*2,R*2,Bone);
        }
        void Rule(float X0,float Y,float X1,float Thick=6,FLinearColor C=Ink) const { Box(X0,Y-Thick*.5f,X1-X0,Thick,C); }
        // A part of T_StoreArt.
        void Print(const FBox2f& From,float X,float Y,float W,float H,FLinearColor Tint=FLinearColor::White) const
        {
            if (!Art) return;
            FSlateBrush Brush;
            Brush.SetResourceObject(Art);
            const FVector2f Full(2048,1536);
            Brush.SetUVRegion(FBox2f((From.Min+FVector2f(.5f))/Full,(From.Max-FVector2f(.5f))/Full));
            FSlateDrawElement::MakeBox(Out,++Layer,Place(X,Y,W,H),&Brush,ESlateDrawEffect::None,Tint);
        }
        void Plate(int32 Id,float X,float Y,float W,float H,float A=1) const
        {
            const FVector2f Corner(Id%2*624,Id/2*288);
            Print(FBox2f(Corner,Corner+FVector2f(620,280)),X,Y,W,H,FLinearColor(1,1,1,A));
        }
        static FSlateFontInfo Font(EFace Face,float Px) { return PryorsType::Font(Face,Px*.75f/PryorsType::Fit(Face)); }
        static float Width(const FString& Text,EFace Face,float Px) { return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text,Font(Face,Px)).X; }
        // Text already in the language of the player, on its baseline. Returns the width it took.
        // After an amount, Pry is written small.
        float Text(float X,float Base,const FString& What,EFace Face,float Px,FLinearColor C=Ink,ESide Side=ESide::Left,float Limit=0) const
        {
            if (What.IsEmpty()) return 0;
            struct FRun { FString Text; FSlateFontInfo Type; float Px,W; };
            TArray<FRun,TInlineAllocator<3>> Runs;
            const auto Measure=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
            float Full=0;
            const auto Add=[&](const FString& Part,EFace Letter,float Size)
            {
                if (Part.IsEmpty()) return;
                const FSlateFontInfo Type=Font(Letter,Size);
                const float W=Measure->Measure(Part,Type).X;
                Runs.Add({Part,Type,Size,W});
                Full+=W;
            };
            const int32 SuffixAt=What.Find(TEXT(" Pry"),ESearchCase::CaseSensitive,ESearchDir::FromEnd);
            if (SuffixAt>0 && FChar::IsDigit(What[SuffixAt-1]))
            {
                Add(What.Left(SuffixAt),Face,Px);
                Add(TEXT(" Pry"),EFace::Label,Px*.58f);
                Add(What.Mid(SuffixAt+4),Face,Px);
            }
            else Add(What,Face,Px);
            const float K=Limit>0 && Full>Limit ? Limit/Full : 1.f;
            float Left=X-(Side==ESide::Middle ? Full*K*.5f : Side==ESide::Right ? Full*K : 0);
            ++Layer;
            for (const FRun& Run : Runs)
            {
                const float Rise=Measure->GetMaxCharacterHeight(Run.Type)+Measure->GetBaseline(Run.Type);
                FSlateDrawElement::MakeText(Out,Layer,Place(Left,Base-Rise*K,Run.W+4,Run.Px*2,K),Run.Text,Run.Type,ESlateDrawEffect::None,C);
                Left+=Run.W*K;
            }
            return Full*K;
        }
        // Names take the letter of the titles, amounts stay in the narrow one.
        static bool Amount(const FString& What) { return !What.IsEmpty() && (FChar::IsDigit(What[0]) || What[0]==TEXT('+') || What[0]==TEXT('-')); }
        float Big(float X,float Base,const FString& What,float Px,FLinearColor C=Ink,ESide Side=ESide::Left,float Limit=0) const
        {
            const bool bAmount=Amount(What);
            return Text(X,Base,What,bAmount ? EFace::Label : EFace::Name,Px*(bAmount ? 1.12f : 1.2f),C,Side,Limit);
        }
        float Lean(float X,float Base,const FString& What,float Px,FLinearColor C=Ink,ESide Side=ESide::Left,float Limit=0) const { return Text(X,Base,What,EFace::Label,Px,C,Side,Limit); }

        // The strip with the name and the price of a plate. Chosen, it is covered with ink.
        void Strip(const FString& Name,const FString& Sub,const FString& Right,bool bEquipped,bool bOn=false,FLinearColor Back=Paper) const
        {
            const float K=Wide/1240,H=132*K,Y=High-H-22*K,Base=Y+92*K;
            const FLinearColor Fore=bOn ? OnInk : Ink;
            Box(24*K,Y,Wide-48*K,H,Back);
            if (bOn) Paint(EMark::Brush,18*K,Y-5*K,Wide-36*K,H+10*K);
            float Edge=Wide-58*K-Lean(Wide-58*K,Base,Right,84*K,Fore,ESide::Right,Wide*.37f);
            if (bEquipped)
            {
                Edge-=62*K;
                Paint(EMark::Brush,Edge,Base-50*K,46*K,46*K,Fore);
            }
            const float N=Big(60*K,Base,Name,78*K,Fore,ESide::Left,Wide*(Sub.IsEmpty() ? .55f : .4f));
            Lean(82*K+N,Base,Sub,62*K,bOn ? RGB(0xC9C3B6) : RGB(0x463A2E),ESide::Left,FMath::Max(30.f,Edge-N-118*K));
        }
        void Frame(float Thick) const { Ring(0,0,Wide,High,Bone,Thick); }
        // A title and the stroke under it.
        void Headline(float X,float Base,const FString& What,float Px,float X0,float X1,float Limit) const
        {
            Big(X,Base,What,Px,Ink,ESide::Left,Limit);
            Paint(EMark::Stroke,X0,Base+16,X1-X0,50);
        }
        void Stamped(const FString& What,float Y)
        {
            Angle=-9; Around=FVector2f(510,Y);
            const float Px=190*FMath::Min(1.f,780/FMath::Max(1.f,Width(What,EFace::Name,190))),W=Width(What,EFace::Name,Px)*.5f+58;
            Paint(EMark::Brush,510-W,Y-118,W*2,236,PryorsInk::Ink.CopyWithNewOpacity(.94f));
            Text(510,Y+Px*.3f,What,EFace::Name,Px,RGB(0xEAD9B8),ESide::Middle);
            Angle=0;
        }
        // Handwriting: words of the picture, one after the other, around the middle.
        void Pencil(TConstArrayView<FString> Line,float X,float Y)
        {
            struct FLetter { const FWord* Word; float At; };
            TArray<FLetter,TInlineAllocator<16>> Letters;
            float Full=0;
            bool bKnown=true;
            for (const FString& Part : Line)
            {
                if (Full>0) Full+=20;
                if (const FWord* Word=Pencilled(Part)) { Letters.Add({Word,Full}); Full+=Word->Wide-2*InkRoom; continue; }
                for (const TCHAR Letter : Part)
                {
                    if (Letter==TEXT(' ')) { Full+=16; continue; }
                    const FWord* Word=Pencilled(FString::Chr(Letter));
                    if (!Word) { bKnown=false; break; }
                    Letters.Add({Word,Full});
                    Full+=Word->Wide-2*InkRoom;
                }
            }
            Angle=-3; Around=FVector2f(X,Y);
            if (!bKnown || Full<=0) { Big(X,Y+44,FString::Join(Line,TEXT(" ")),90,Red,ESide::Middle,850); Angle=0; return; }
            const float K=FMath::Min(134.f/62,850/Full),Left=X-Full*K*.5f;
            for (const FLetter& One : Letters)
                Print(FBox2f(FVector2f(One.Word->Left,One.Word->Top),FVector2f(One.Word->Left+One.Word->Wide,One.Word->Top+InkHigh)),
                    Left+(One.At-InkRoom)*K,Y+44-InkBase*K,One.Word->Wide*K,InkHigh*K,Red);
            Paint(EMark::Stroke,Left,Y+64,Full*K,44,Red);
            Angle=0;
        }

        // ---- sheets
        void Tab(int32 I,const TCHAR* Name,bool bOn)
        {
            At(SpotTab0+I,600);
            Box(0,0,Wide,High,Dark);
            if (bOn) Paint(EMark::Brush,14,6,572,98,Bone);
            Big(300,76,Say(Name),62,bOn ? PryorsInk::Ink : RGB(0xAAA69C),ESide::Middle,520);
        }
        void Finish(int32 Spot,int32 Id,bool bCollection,bool bChosen)
        {
            const auto& W=Get();
            At(Spot,930);
            const FString Name=NameOf(Id);
            if (bCollection && !W.Owns(Id))
            {
                Box(0,0,Wide,High,Dark);
                Plate(Id,0,0,Wide,High,.16f);
                Big(465,370,Name,50,RGB(0x8F8B82),ESide::Middle,820);
                return;
            }
            Plate(Id,0,0,Wide,High);
            if (bChosen) Frame(14);
            Strip(Name,WeaponOf(Id),W.Equipped(Id) ? Say(TEXT("Equipped")) : W.Owns(Id) ? Say(TEXT("Owned")) : PriceOf(Id),W.Equipped(Id),bChosen);
            const auto& Looks=Outfits();
            if (bCollection ? (Looks.RotationMask(Looks.CurrentProfession())>>Id&1)!=0 : W.IsFavorite(Id)) Badge(bCollection ? EMark::Loop : EMark::Star,857,69,36);
        }
        // Each level reached is crossed out with ink.
        void Pass(float Title,float First,float Step,float R,float Digit,float Low)
        {
            const int32 Level=Get().PassLevel();
            Box(0,0,1240,High,Paper);
            Headline(60,Title,NameOf(PassId),118,50,1190,1120);
            for (int32 I=0;I<PassLevels;++I)
            {
                const float X=150+I%5*235,Y=First+I/5*Step;
                const bool bGot=I<Level;
                if (bGot) Paint(EMark::Brush,X-R,Y-R,R*2,R*2);
                else Ring(X-R+3,Y-R+3,R*2-6,R*2-6,Ink,I==PassLevels-1 ? 16 : 6,R-3);
                Lean(X,Y+Digit*.385f,FString::FromInt(I+1),Digit*1.1f,bGot ? OnInk : Ink,ESide::Middle);
            }
            Lean(60,Low,Calm(TEXT("LEVEL 10   UP TO 700 PRY")),92,Soft,ESide::Left,1120);
        }
        void Club()
        {
            Box(0,0,1240,High,RGB(0x131211));
            Print(Coin,64,230,450,450);
            Big(550,430,TEXT("Shady"),190,Bone,ESide::Left,640);
            Big(550,590,TEXT("Club"),190,Bone);
            Lean(556,700,Calm(TEXT("30 DAYS")),88,RGB(0xB9B4A9));
        }
        void PackCard(float Up,int32 Id)
        {
            const float Part=FMath::Min(1.f,High/1240);
            Print(FBox2f(Kraft.Min+FVector2f(0,65),FVector2f(Kraft.Max.X,Kraft.Min.Y+65+440*Part)),0,0,Wide,High);
            Big(620,320-Up,NameOf(Id),168,Ink,ESide::Middle,1120);
            Paint(EMark::Stroke,170,350-Up,900,60);
            Paint(EMark::Brush,200,470-Up,840,270);
            Lean(620,668-Up,Id==PryorsBundleId ? PriceOf(Id) : Price(1500),210,OnInk,ESide::Middle,760);
            Lean(620,850-Up,Say(Id==PryorsBundleId ? TEXT("Alpha Testers") : TEXT("One-time")),84,RGB(0x54432A),ESide::Middle);
        }
        void Offer(int32 Slot,int32 I,bool bChosen)
        {
            const auto& W=Get();
            const int32 Id=PassId+I;
            At(SpotOffer0+Slot,1240);
            // The chosen one lies in the case: its place in the lid stays empty.
            if (bChosen) { Box(0,0,Wide,High,RGB(0x0C0C0E)); return; }
            if (I==0) Pass(175,370,230,88,84,850); else if (I==1) Club(); else PackCard(0,Id);
            // The pass is printed on the same paper as its strip.
            Strip(NameOf(Id),FString(),W.Owns(Id) ? Say(TEXT("Owned")) : PriceOf(Id),W.Owns(Id),false,I==0 ? RGB(0xB9AD90) : Paper);
        }
        void Card(int32 I)
        {
            At(SpotCard,1240);
            if (I==0) Pass(150,310,200,80,78,720); else if (I==1) Club(); else PackCard(140,PassId+I);
        }
        void Tag(const FTag& T)
        {
            At(SpotTag,1020);
            Print(Kraft,0,0,Wide,High);
            Box(422,54,176,176,PryorsInk::Ink,88);
            Ring(465,97,90,90,RGB(0x6B5535),5,45,RGB(0x0E0D0D));
            Lean(510,312,T.Sub,84,Brown,ESide::Middle,890);
            Big(510,455,T.Name,150,Ink,ESide::Middle,890);
            Paint(EMark::Stroke,60,474,900,56);
            if (T.bEquipped)
            {
                Paint(EMark::Brush,46,532,928,228);
                Big(510,696,T.Price,165,RGB(0xF0DFBE),ESide::Middle,820);
            }
            else if (Amount(T.Price)) Lean(510,715,T.Price,230,Ink,ESide::Middle,890);
            else Big(510,715,T.Price,165,Ink,ESide::Middle,890);
            float Y=850;
            for (const auto& Row : T.Rows)
            {
                Rule(70,Y+24,950,3,RGB(0x5D482A));
                const float R=Lean(942,Y,Row.Value,92,Ink,ESide::Right,620);
                Lean(78,Y,Row.Key,84,Umber,ESide::Left,850-R);
                Y+=116;
            }
            Lean(510,1314,T.Foot,56,RGB(0x4A3519),ESide::Middle,890);
            if (!T.Pencil.IsEmpty()) Pencil(T.Pencil,510,T.Rows.IsEmpty() ? 1010 : 1130+(T.Rows.Num()>2 ? 60 : 0));
            if (!T.Stamp.IsEmpty()) Stamped(T.Stamp,T.Rows.Num()>1 ? 1130 : 1060);
        }
        void Pack(int32 I,const FCase& C)
        {
            const auto& P=Packs()[I];
            At(SpotPack0+I,640);
            Print(Sheet,0,0,Wide,High);
            const bool bOn=C.Pack==I;
            if (bOn) Paint(EMark::Brush,18,26,604,152);
            Big(320,145,Price(P.Credits),118,bOn ? OnInk : Ink,ESide::Middle,560);
            Lean(320,302,Euros(P.PriceCents),138,Ink,ESide::Middle);
            if (P.Credits>P.BaseCredits) Lean(320,394,TEXT("+")+Number(P.Credits-P.BaseCredits)+TEXT(" ")+Say(TEXT("BONUS")).ToLower(),74,Soft,ESide::Middle);
            if (C.Paid && C.PaidPack==I)
            {
                const bool bPaid=!FCString::Strcmp(C.Paid,TEXT("Paid"));
                const FString Note=Say(C.Paid);
                Box(20,190,600,225,RGB(0xCEC4AE,.85f));
                Angle=-4.6f; Around=FVector2f(320,300);
                const float Px=112*FMath::Min(1.f,500/FMath::Max(1.f,Width(Note,EFace::Name,112))),W=Width(Note,EFace::Name,Px)*.5f+36;
                Paint(EMark::Brush,320-W,228,W*2,144,bPaid ? PryorsInk::Ink : Red);
                Text(320,300+Px*.3f,Note,EFace::Name,Px,OnInk,ESide::Middle);
                Angle=0;
            }
        }
        void Exact(const FCase& C)
        {
            const int32 Missing=Need(C);
            At(SpotExact,1240);
            Print(FBox2f(Kraft.Min+FVector2f(0,65),Kraft.Max-FVector2f(0,55)),0,0,Wide,High);
            Headline(70,165,Say(TEXT("Exact amount")),118,60,1180,1100);
            float Y=345;
            const TPair<FString,FString> Lines[]={{NameOf(C.Want),PriceOf(C.Want)},{Say(TEXT("You have")),Price(Get().Balance())},{Say(TEXT("Missing")),Price(Missing)}};
            for (const auto& Line : Lines)
            {
                const float R=Lean(1168,Y,Line.Value,104,Ink,ESide::Right);
                Lean(72,Y,Line.Key,99,Umber,ESide::Left,1060-R);
                Y+=140;
            }
            Box(70,730,1100,320,Paper);
            const bool bPaid=C.Paid && C.PaidPack==PackExact;
            if (bPaid || !Missing)
            {
                const FString Note=Say(bPaid ? C.Paid : TEXT("Nothing missing"));
                Big(620,930,Note,120,bPaid && FCString::Strcmp(C.Paid,TEXT("Paid")) ? Red : Ink,ESide::Middle,1020);
            }
            else
            {
                Big(620,865,Price(Missing),120,Ink,ESide::Middle);
                Lean(620,1015,Euros(Missing),140,Ink,ESide::Middle);
            }
            if (C.Pack==PackExact) Frame(18);
        }
        void Origins(const FCase& C)
        {
            const auto& W=Get();
            At(SpotOrigins,1240);
            Print(Sheet,0,0,Wide,High);
            Headline(70,160,Say(TEXT("Your Pry")),118,60,1180,1100);
            static const TCHAR* const Names[]={TEXT("Test Pry"),TEXT("Purchased##credits"),TEXT("Bonus"),TEXT("Pass"),TEXT("Shady Club"),TEXT("Founder's Pack")};
            static_assert(UE_ARRAY_COUNT(Names)==OriginCount);
            for (int32 I=0;I<OriginCount;++I)
            {
                const float Y=318+I*120,R=Lean(1168,Y,Number(W.Balance(EOrigin(I))),88,Ink,ESide::Right);
                Lean(72,Y,Say(Names[I]),82,Soft,ESide::Left,1050-R);
            }
            Rule(70,988,1170,5);
            const float R=Lean(1168,1080,Price(W.Balance()),104,Ink,ESide::Right);
            FString Sum=Say(TEXT("Total"));
            if (!W.HasPending()) Sum+=FString::Printf(TEXT("   (%s %s)"),*Say(TEXT("After")).ToLower(),*Number(FMath::Min(MaxBalance,W.Balance()+(C.Pack==PackExact ? Need(C) : Packs()[C.Pack].Credits))));
            Lean(72,1080,Sum,88,Ink,ESide::Left,1050-R);
        }
        void Sets(const FCase& C)
        {
            const auto& W=Get();
            const auto& Looks=Outfits();
            const EProfession Role=Looks.CurrentProfession();
            const auto List=Looks.List(Role);
            const int32 Focus=C.bSets ? C.Row : INDEX_NONE-1;
            At(SpotSets,1560);
            Print(Sheet,0,0,Wide,High);
            // The chosen line is covered with ink and its words turn to bone.
            const auto Cover=[&](float X,float Y,float W,float H,bool bOn) { if (bOn) Paint(EMark::Brush,X-34,Y,W+66,H); return bOn ? OnInk : Ink; };
            static const TCHAR* const Roles[]={TEXT("Thief"),TEXT("Police"),TEXT("Civilian")};
            for (int32 I=0;I<ProfessionCount;++I)
            {
                const float X=50+I*490;
                const bool bOn=I==int32(Role);
                if (bOn) Paint(EMark::Brush,X,78,470,106);
                Big(X+235,150,Say(Roles[I]),66,bOn ? OnInk : RGB(0x5D5344),ESide::Middle,404);
                if (bOn && Focus==RowRole) Ring(X-10,68,490,126,Ink,7);
            }
            Rule(50,208,1510);
            if (List.IsEmpty()) Lean(780,470,Say(TEXT("No saved sets for this profession.")),58,Faint,ESide::Middle,1400);
            for (int32 I=0;I<5 && List.IsValidIndex(C.SetPage*5+I);++I)
            {
                const FOutfit& Set=List[C.SetPage*5+I];
                const float Y=222+I*104;
                const bool bWriting=C.bNaming && C.NameId==Set.Id,bOn=Focus==I && !bWriting;
                const FLinearColor Fore=Cover(50,Y,1460,98,bOn);
                const float N=Name(74,Y+68,Set.Name,bWriting ? &C : nullptr,58,760,Fore);
                TArray<FString> Parts;
                uint32 Worn=0;
                for (int32 Id=0;Id<CosmeticCount;++Id)
                {
                    if (W.Equipped(Id)) Worn|=1u<<Id;
                    if (Set.EquippedMask>>Id&1 && W.Owns(Id)) Parts.Add(NameOf(Id));
                }
                Lean(1470,Y+68,Parts.IsEmpty() ? Say(TEXT("Original finishes")) : FString::Join(Parts,TEXT(" / ")),48,bOn ? OnInkSoft : Soft,ESide::Right,1350-N);
                if (Set.EquippedMask==Worn) Paint(EMark::Brush,1484,Y+34,32,32,Fore);
            }
            Rule(50,762,1510);
            const bool bAuto=Looks.RotationEnabled(Role);
            struct FCell { int32 Row; const TCHAR* Text; FString Value; };
            const FCell Cells[]={{RowSave,TEXT("Save set"),FString::Printf(TEXT("%d / %d"),List.Num(),OutfitsPerProfession)},
                {RowAuto,TEXT("Auto rotation"),Say(bAuto ? TEXT("ON##rotation") : TEXT("OFF##rotation"))},
                {RowRotate,TEXT("Rotate now"),FString()},{RowRestore,TEXT("Restore manual set"),FString()}};
            for (int32 I=0;I<4;++I)
            {
                const float X=50+I%2*740,Y=780+I/2*92;
                if (I==0 && C.bNaming && C.NameId==INDEX_NONE) { Name(X+22,Y+62,C.Name,&C,58,660,Ink); continue; }
                const bool bOn=Focus==Cells[I].Row;
                const FLinearColor Fore=Cover(X,Y,720,86,bOn);
                const float R=Lean(X+700,Y+60,Cells[I].Value,52,bOn ? OnInkSoft : Soft,ESide::Right);
                Big(X+22,Y+60,Say(Cells[I].Text),52,Fore,ESide::Left,670-R);
            }
            if (C.Note) Lean(780,1014,Say(C.Note),46,Red,ESide::Middle,1300);
            if (List.Num()>5) Lean(1510,1014,FString::Printf(TEXT("%d / %d"),C.SetPage+1,FMath::DivideAndRoundUp(List.Num(),5)),46,Soft,ESide::Right);
        }
        // The name of a set, or the one being written with its caret.
        float Name(float X,float Base,const FString& Known,const FCase* C,float Px,float Limit,FLinearColor Fore)
        {
            const FString& Now=C ? C->Name : Known;
            // The letter never changes while the player writes a name that starts with a number.
            const float W=FMath::Min(Limit,Width(Now,EFace::Name,Px*1.2f));
            if (C)
            {
                Box(X-12,Base-Px*1.05f,Limit+24,Px*1.45f,RGB(0xF4EEDF));
                if (C->bFresh) { Paint(EMark::Brush,X-14,Base-Px*.95f,W+28,Px*1.3f); Fore=OnInk; }
                else Box(X+W+5,Base-Px*.88f,4,Px*1.1f,Ink);
            }
            Text(X,Base,Now,EFace::Name,Px*1.2f,Fore,ESide::Left,Limit);
            return C ? Limit : W;
        }
        static FString Delta(const FReceipt& R) { return R.Delta ? (R.Delta>0 ? TEXT("+") : TEXT("-"))+Number(R.Delta) : FString(TEXT("0")); }
        static FString KindOf(const FReceipt& R) { return Say(R.Kind==EReceipt::Refund ? TEXT("Refund##receipt") : ReceiptText(R.Kind)); }
        void List(const FCase& C,TConstArrayView<FReceipt> History)
        {
            At(SpotList,2400);
            Print(Sheet,0,0,Wide,High);
            struct FColumn { float X; const TCHAR* Name; bool bRight; };
            for (const FColumn& One : {FColumn{70,TEXT("Date"),false},{330,TEXT("Receipt"),false},{1000,TEXT("Item"),false},{1750,TEXT("Pry"),true},{2060,TEXT("Price"),true},{2330,TEXT("Balance"),true}})
                Big(One.X,104,Say(One.Name),50,Ink,One.bRight ? ESide::Right : ESide::Left);
            Rule(60,124,2340);
            if (History.IsEmpty()) Big(1200,470,Say(TEXT("No transactions yet.")),76,Faint,ESide::Middle);
            for (int32 I=0;I<8;++I)
            {
                const int32 At=History.Num()-1-(C.ReceiptPage*8+I);
                if (At<0) break;
                const FReceipt& R=History[At];
                const float Y=134+I*78;
                const bool bOn=I==C.Receipt;
                const FLinearColor Fore=bOn ? OnInk : Ink;
                if (bOn) Paint(EMark::Brush,18,Y-2,2364,80);
                Lean(70,Y+56,Day(R.TimeUtc),56,Fore);
                Lean(330,Y+56,KindOf(R),56,Fore,ESide::Left,640);
                if (R.ProductId>=0) Big(1000,Y+56,NameOf(R.ProductId),50,Fore,ESide::Left,480);
                Lean(1750,Y+56,Delta(R),58,R.Delta<0 && !bOn ? Red : Fore,ESide::Right);
                if (R.PriceCents) Lean(2060,Y+56,Euros(R.PriceCents),56,Fore,ESide::Right);
                Lean(2330,Y+56,Number(R.Balance),56,Fore,ESide::Right,248);
            }
            if (History.Num()>8) Lean(2330,800,FString::Printf(TEXT("%d / %d"),C.ReceiptPage+1,FMath::DivideAndRoundUp(History.Num(),8)),44,Soft,ESide::Right);
        }
        void Slip(const FReceipt& R)
        {
            At(SpotSlip,1400);
            Print(Sheet,0,0,Wide,High);
            Big(70,130,KindOf(R),98,Ink,ESide::Left,960);
            Lean(1330,130,FString::Printf(TEXT("#%lld"),R.Id),76,Soft,ESide::Right);
            Paint(EMark::Stroke,60,148,1280,44);
            const int32 Id=R.ProductId;
            if (Id>=0 && Id<CosmeticCount)
            {
                Plate(Id,70,220,580,262);
                Big(70,560,NameOf(Id),74,Ink,ESide::Left,580);
                Lean(70,634,WeaponOf(Id),62,Soft);
            }
            else if (Id>=0) Big(70,360,NameOf(Id),92,Ink,ESide::Left,580);
            else Print(Coin,200,220,320,320);
            float Y=280;
            const auto Row=[&](const TCHAR* Label,const FString& Value)
            {
                const float Used=Lean(1330,Y,Value,84,Ink,ESide::Right);
                Lean(720,Y,Say(Label),74,Soft,ESide::Left,590-Used);
                Rule(720,Y+24,1330,3,RGB(0x8A7F69));
                Y+=108;
            };
            Row(TEXT("Date"),Day(R.TimeUtc));
            if (R.PriceCents) Row(TEXT("Price"),Euros(R.PriceCents));
            Row(TEXT("Pry"),Delta(R)+TEXT(" Pry"));
            Row(TEXT("Balance"),Price(R.Balance));
            Lean(700,745,Say(TEXT("Simulation only. No charges.")),46,Faint,ESide::Middle);
        }
    };

    class SWriting : public SLeafWidget
    {
    public:
        SLATE_BEGIN_ARGS(SWriting) {}
            SLATE_ARGUMENT(const FCase*,Case)
            SLATE_ARGUMENT(UTexture2D*,Art)
        SLATE_END_ARGS()
        void Construct(const FArguments& Args) { Case=Args._Case; Art=Args._Art; }
        virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(SheetWide,SheetHigh); }
        virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle&,bool) const override
        {
            const FCase& C=*Case;
            FPress P{G,Out,Layer,Art};
            // The rivets of the sheets take their colour from this corner.
            P.Box(2032,0,16,10,Steel);
            static const TCHAR* const Tabs[]={TEXT("Finishes"),TEXT("Offers"),TEXT("Pry"),TEXT("Collection"),TEXT("Receipts")};
            for (int32 I=0;I<TabCount;++I) P.Tab(I,Tabs[I],I==C.Tab);
            const int32 Id=Item(C);
            const bool bFrame=!C.bOrder;
            switch (C.Tab)
            {
            case TabFinishes: for (int32 I=0;I<CosmeticCount;++I) P.Finish(SpotPlate0+I,I,false,bFrame && I==Id); break;
            case TabOffers:
                for (int32 I=0;I<3;++I) P.Offer(I,I+FirstOffer(C),I+FirstOffer(C)==C.Offer);
                P.Card(C.Offer);
                break;
            case TabCredits:
                if (ExactOn(C))
                {
                    if (C.Want<CosmeticCount) P.Finish(SpotWant,C.Want,false,false);
                    else
                    {
                        P.At(SpotWant,930);
                        P.Box(0,0,P.Wide,P.High,RGB(0x131211));
                        P.Print(Coin,345,30,240,240);
                        P.Strip(NameOf(C.Want),FString(),PriceOf(C.Want),false);
                    }
                    P.Exact(C);
                }
                P.Origins(C);
                for (int32 I=0;I<Packs().Num();++I) P.Pack(I,C);
                break;
            case TabCollection:
                for (int32 I=0;I<CosmeticCount;++I) P.Finish(SpotMini0+I,I,true,!C.bSets && I==Id);
                P.Sets(C);
                break;
            default:
            {
                const auto History=Get().History();
                P.List(C,History);
                if (const int32 At=History.Num()-1-(C.ReceiptPage*8+C.Receipt);History.IsValidIndex(At)) P.Slip(History[At]);
            }
            }
            if (Id>=0) P.Tag(TagOf(C,Id));
            return Layer;
        }
    private:
        const FCase* Case=nullptr;
        UTexture2D* Art=nullptr;
    };
}

// One picture for the whole case, made when the page opens and let go on leaving.
class FPad
{
public:
    FPad() :Renderer(false,true),Target(NewObject<UTextureRenderTarget2D>()),
        Art(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/Menu/Basement/T_StoreArt.T_StoreArt")))
    {
        Target->ClearColor=FLinearColor(.004f,.004f,.004f);
        Target->InitCustomFormat(SheetWide,SheetHigh,PF_B8G8R8A8,true);
        Target->UpdateResourceImmediate(true);
    }
    void Write(const FCase& C) { Renderer.DrawWidget(Target.Get(),SNew(SWriting).Case(&C).Art(Art.Get()),FVector2D(SheetWide,SheetHigh),0.f); }
    UTexture* Picture() const { return Target.Get(); }
private:
    FWidgetRenderer Renderer;
    TStrongObjectPtr<UTextureRenderTarget2D> Target;
    TStrongObjectPtr<UTexture2D> Art;
};

TSharedRef<FPad> MakePad() { return MakeShared<FPad>(); }
void Write(FPad& Pad,const FCase& C) { Pad.Write(C); }
UTexture* Picture(const FPad& Pad) { return Pad.Picture(); }
}
