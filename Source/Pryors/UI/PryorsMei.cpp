#include "PryorsHomePanel.h"
#include "PryorsConnection.h"
#include "PryorsHomeStore.h"
#include "PryorsHUDText.h"
#include "PryorsInk.h"
#include "PryorsOnline.h"
#include "PryorsTrade.h"
#include "PryorsTide.h"

namespace PryorsMei
{
    using PageType=FPryorsHomePanel::EPage;
    struct FOffer { uint8 Kind; int32 Price,Unlock; };
    constexpr FOffer Goods[]={{PryorsTrade::Plate,100,0},{PryorsTrade::Regenerator,200,250},{PryorsTrade::Adrenaline,250,500}};
    constexpr int32 OfferCount=UE_ARRAY_COUNT(Goods);
    constexpr float Width=312,Step=45;
    bool Trade(PryorsCity::FBase& Account,int32 Index,bool Unlock,FString& Reason)
    {
        if (Index<0 || Index>=OfferCount || Unlock!=(Index>Account.MeiAccess)) return false;
        if (Index>Account.MeiAccess+1) { Reason=TEXT("Unlock ORVEX first"); return false; }
        const auto& Offer=Goods[Index];
        const int32 Cost=Unlock ? Offer.Unlock : Offer.Price;
        if (Account.AvailableNotes()<Cost) { Reason=TEXT("Not enough money"); return false; }
        if (Unlock)
        {
            Account.MeiAccess=uint8(Index);
            Account.PayNotes(Cost);
            return true;
        }
        FPryorsFieldItem Item{};
        Item.Kind=Offer.Kind;
        Item.Count=1;
        Item.Rarity=PryorsFieldGrid::Describe(Item.Kind).Rarity;
        if (!PryorsHomeStore::Arrive(Account,Item)) { Reason=TEXT("No storage space"); return false; }
        Account.PayNotes(Cost);
        return true;
    }
    PryorsTide::FLayout Confirmation(float W,float H)
    {
        auto Layout=PryorsTide::Centered(W,H);
        Layout.Y-=24*Layout.Scale;
        Layout.Extra=38;
        return Layout;
    }
    struct FLayout
    {
        float Scale,X,Y;
        int32 Rows;
        FLayout(int32 W,int32 H,PageType Page)
        {
            Scale=FMath::Max(.01f,FMath::Min(W/1280.f,H/720.f));
            X=W/Scale*.64f;
            Rows=Page==PageType::Market ? UE_ARRAY_COUNT(Goods)+1 : 3;
            Y=H/Scale*.5f-Rows*Step*.5f;
        }
        int32 Hit(FVector2D P) const
        {
            P/=Scale;
            const int32 I=FMath::FloorToInt((P.Y-Y)/Step);
            return P.X>=X && P.X<X+Width && I>=0 && I<Rows ? I : INDEX_NONE;
        }
    };
}

bool FPryorsHomePanel::BackToMei()
{
    if (!bAtMei || Page==EPage::Mei) return false;
    if (MeiPending!=INDEX_NONE) { MeiPending=INDEX_NONE; return true; }
    const int32 Previous=Page==EPage::Market ? 0 : Page==EPage::Safe ? 1 : 2;
    Show(EPage::Mei);
    Row=Previous;
    return true;
}

void FPryorsHomePanel::TickMei(APryorsPlayerController& PC)
{
    using namespace PryorsMei;
    int32 W=0,H=0;
    PC.GetViewportSize(W,H);
    const FLayout L(W,H,Page);
    float X=-1,Y=-1;
    PC.GetMousePosition(X,Y);
    const FVector2D Pointer(X,Y);
    const int32 Hover=L.Hit(Pointer);
    const bool Click=PC.WasInputKeyJustPressed(EKeys::LeftMouseButton);
    if (MeiPending!=INDEX_NONE)
    {
        const auto Modal=Confirmation(W,H);
        if (PC.WasInputKeyJustPressed(EKeys::RightMouseButton) || (Click && Modal.Button(false).Contains(Pointer)))
        {
            MeiPending=INDEX_NONE;
            return;
        }
        if ((!Click || !Modal.Button(true).Contains(Pointer)) && !PC.WasInputKeyJustPressed(EKeys::Enter)) return;
        const int32 Index=MeiPending;
        MeiPending=INDEX_NONE;
        Feedback=TEXT("Purchase failed");
        if (Commit(PC,[&](PryorsCity::FBase& Account)
        {
            return !PryorsOnline::On() && PC.GetNetMode()==NM_Standalone && Trade(Account,Index,bMeiUnlock,Feedback);
        })) Feedback=bMeiUnlock ? TEXT("Unlocked") : TEXT("Bought");
        return;
    }
    if (Hover!=INDEX_NONE && (Click || Pointer!=LastPointer)) Row=Hover;
    LastPointer=Pointer;
    if (PC.WasInputKeyJustPressed(EKeys::Up)) Row=(Row+L.Rows-1)%L.Rows;
    if (PC.WasInputKeyJustPressed(EKeys::Down)) Row=(Row+1)%L.Rows;
    if (PC.WasInputKeyJustPressed(EKeys::RightMouseButton)) { Leave(PC); return; }
    if (!(Click && Hover!=INDEX_NONE) && !PC.WasInputKeyJustPressed(EKeys::Enter)) return;
    if (Page==EPage::Mei)
    {
        Enter(PC,Row==0 ? EPage::Market : Row==1 ? EPage::Safe : EPage::Conversation);
        return;
    }
    if (Row==L.Rows-1) { BackToMei(); return; }
    if (Page==EPage::Conversation)
    {
        Feedback=Row==0 ? TEXT("Banknotes") : TEXT("Your locker. No house? Your backpack.");
        FeedbackUntil=FPlatformTime::Seconds()+6;
        bError=false;
        return;
    }
    if (PryorsOnline::On() || PC.GetNetMode()!=NM_Standalone)
    {
        Feedback=TEXT("Only in practice for now");
        FeedbackUntil=FPlatformTime::Seconds()+3;
        bError=true;
        return;
    }
    bMeiUnlock=Row>Base.MeiAccess;
    if (!bLoaded || Row>Base.MeiAccess+1 || Base.AvailableNotes()<(bMeiUnlock ? Goods[Row].Unlock : Goods[Row].Price))
    {
        Feedback=!bLoaded ? TEXT("Balance unavailable") : Row>Base.MeiAccess+1 ? TEXT("Unlock ORVEX first") : TEXT("Not enough money");
        FeedbackUntil=FPlatformTime::Seconds()+2.6;
        bError=true;
        return;
    }
    FeedbackUntil=0;
    MeiPending=Row;
    ChangedAt=FPlatformTime::Seconds();
}

void FPryorsHomePanel::DrawMei(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsMei;
    using PryorsType::EFace;
    const FLayout L(Canvas.SizeX,Canvas.SizeY,Page);
    const PryorsHUDCanvas::FHUDText B{{HUD,Canvas,L.Scale},nullptr};
    const TCHAR* Choices[]={TEXT("Black market"),TEXT("Safe"),TEXT("Talk")};
    const TCHAR* Questions[]={TEXT("How do I pay?"),TEXT("Where do purchases go?"),TEXT("Back")};
    const bool Market=Page==EPage::Market;
    const auto Label=[&](const FString& S,float Y,float Size,EFace Face,bool Selected=false)
    {
        B.DrawLabel(S,L.X+16,Y,Size,Selected ? PryorsInk::Ink : PryorsInk::Bone,Width-32,0,Face,0,
            Selected ? FLinearColor::Transparent : PryorsInk::Ink);
    };
    B.DrawLabel(Market ? TEXT("Black market") : TEXT("Mei"),L.X+16,L.Y-34,35,PryorsInk::Bone,
        Market ? 154 : Width-32,0,EFace::Name,0,PryorsInk::Ink);
    if (Market) B.DrawLabel(PryorsText::Show(TEXT("Balance"))+TEXT("  ")+FString::FromInt(Base.AvailableNotes()),
        L.X+Width-14,L.Y-32,19,PryorsInk::Bone,120,2,EFace::Label,0,PryorsInk::Ink);
    for (int32 I=0;I<L.Rows;++I)
    {
        const float Top=L.Y+I*Step;
        const bool Selected=I==Row;
        if (auto* Brush=PryorsInk::Texture(PryorsInk::EMark::Brush))
            HUD.DrawTexture(Brush,L.X*L.Scale,Top*L.Scale,Width*L.Scale,Step*L.Scale,0,0,1,1,
                Selected ? PryorsInk::Bone : PryorsInk::Ink,BLEND_Translucent);
        if (Market && I<L.Rows-1)
        {
            const auto& Offer=Goods[I];
            const auto Ink=Selected ? PryorsInk::Ink : PryorsInk::Bone;
            B.DrawLabel(PryorsTrade::ItemName(Offer.Kind),L.X+16,Top+22,23,Ink,148,0,EFace::Name,0);
            const FString Price=I>Base.MeiAccess ? PryorsText::Show(TEXT("Unlock"))+TEXT("  ")+FString::FromInt(Offer.Unlock) : FString::FromInt(Offer.Price);
            B.DrawLabel(Price,L.X+Width-22,Top+22,20,Ink,120,2,EFace::Label,0);
        }
        else Label(Market ? TEXT("Back") : Page==EPage::Mei ? Choices[I] : Questions[I],Top+22,24,EFace::Name,Selected);
    }
    const float Below=L.Y+Step*L.Rows+24;
    if (Market && Row<OfferCount)
    {
        const auto& Offer=Goods[Row];
        Label(PryorsText::Show(TEXT("Unit price"))+TEXT("  ")+FString::FromInt(Offer.Price),Below,20,EFace::Label);
        Label(Row>Base.MeiAccess+1 ? TEXT("Unlock ORVEX first") : Row>Base.MeiAccess ? TEXT("One-time fee. Item sold separately.") :
            Base.House ? TEXT("Storage or backpack") : TEXT("Backpack"),Below+24,18,EFace::Text);
    }
    if (FPlatformTime::Seconds()<FeedbackUntil)
        Label(Feedback,Below+(Market ? 52 : 0),20,EFace::Text);
    if (MeiPending==INDEX_NONE) return;
    const auto& Offer=Goods[MeiPending];
    auto M=Confirmation(Canvas.SizeX,Canvas.SizeY);
    M.Entry=FMath::SmoothStep(0.f,.21f,float(FPlatformTime::Seconds()-ChangedAt));
    const PryorsHUDCanvas::FHUDText Screen{{HUD,Canvas,1.f},nullptr};
    Screen.Panel(0,0,Canvas.SizeX,Canvas.SizeY,PryorsTide::Dim,0);
    const auto Box=[&](float X,float Y,float W,float H,FLinearColor C,float R){ Screen.Panel(X,Y,W,H,C,R); };
    const auto Text=[&](float X,float Y,float Size,const FString& Line,FLinearColor C,bool Title)
    {
        Screen.DrawLabel(Line,X,Y,Size,C,400*M.Scale,1,Title ? EFace::Name : EFace::Label,0);
    };
    const FString Subject=PryorsText::Show(PryorsTrade::ItemName(Offer.Kind))+TEXT("   ")+FString::FromInt(bMeiUnlock ? Offer.Unlock : Offer.Price);
    PryorsTide::Heading(M,bMeiUnlock ? TEXT("Unlock") : TEXT("Buy"),Subject,false,Box,Text);
    Text(M.X,M.Y+36*M.Scale,18*M.Scale,bMeiUnlock ? TEXT("One-time fee. Item sold separately.") :
        Base.House ? TEXT("Storage or backpack") : TEXT("Backpack"),PryorsInk::Bone,false);
    float MX=-1,MY=-1;
    PC.GetMousePosition(MX,MY);
    PryorsTide::Action(M,TEXT("Enter  Confirm"),true,M.Button(true).Contains({MX,MY}),Box,Text);
    PryorsTide::Action(M,TEXT("Esc  Cancel"),false,M.Button(false).Contains({MX,MY}),Box,Text);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsMeiTest,"Pryors.Pipas.Mei",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FPryorsMeiTest::RunTest(const FString&)
{
    using namespace PryorsMei;
    for (int32 I=0;I<OfferCount;++I)
    {
        PryorsCity::FBase Account;
        FString Reason;
        const auto& Offer=Goods[I];
        Account.Pouch=Offer.Unlock;
        if (I)
        {
            if (I==2) TestFalse(TEXT("No skipped prerequisite"),Trade(Account,I,true,Reason));
            Account.MeiAccess=uint8(I-1);
            TestFalse(TEXT("No locked sale"),Trade(Account,I,false,Reason));
            TestTrue(TEXT("Access only"),Trade(Account,I,true,Reason) && !Account.Pouch && Account.Rooms[Account.Backpack].IsEmpty());
            PryorsCity::FBase Restored;
            TestTrue(TEXT("Access survives reload"),Restored.Decode(Account.Encode()) && Restored.MeiAccess==I);
            Account.Pouch=Offer.Unlock;
            TestTrue(TEXT("No repeat fee"),!Trade(Account,I,true,Reason) && Account.Pouch==Offer.Unlock);
        }
        Account.Pouch=Offer.Price-1;
        const FString Before=Account.Encode();
        TestTrue(TEXT("No debit on refusal"),!Trade(Account,I,false,Reason) && Account.Encode()==Before);
        ++Account.Pouch;
        TestTrue(TEXT("Exact price"),Trade(Account,I,false,Reason) && Account.Pouch==0);
        PryorsCity::FBase Loaded;
        TestTrue(TEXT("Purchase survives reload"),Loaded.Decode(Account.Encode()) &&
            Loaded.Rooms[Loaded.Backpack].Num()==1 && Loaded.Rooms[Loaded.Backpack][0].Kind==Offer.Kind && Loaded.MeiAccess==I);
    }
    for (const FIntPoint Size : {FIntPoint(1280,720),FIntPoint(1920,1080),FIntPoint(1280,960)})
    {
        const FLayout L(Size.X,Size.Y,PageType::Mei);
        for (int32 I=0;I<3;++I)
            TestEqual(TEXT("Choice at cursor"),L.Hit(FVector2D(L.X+20,L.Y+(I+.5f)*Step)*L.Scale),I);
        TestEqual(TEXT("Outside"),L.Hit(FVector2D::ZeroVector),INDEX_NONE);
    }
    return true;
}
#endif
