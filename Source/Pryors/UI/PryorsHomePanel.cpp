#include "PryorsHomePanel.h"
#include "PryorsCleanCanvas.h"
#include "PryorsTide.h"

#include "Plantation/PryorsPlantationStore.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHUDPen.h"
#include "PryorsGateBox.h"
#include "PryorsHomeGuards.h"
#include "PryorsHomeKeyRack.h"
#include "PryorsHomeMode.h"
#include "PryorsHomeSecurity.h"
#include "PryorsHouseRules.h"
#include "PryorsKeys.h"
#include "PryorsNeighbourhood.h"
#include "PryorsOnline.h"
#include "PryorsSfx.h"

namespace PryorsHomePage
{
    using namespace PryorsHouseRules;
    using EHomePage=FPryorsHomePanel::EPage;
    using EHomeCue=PryorsSfx::EMenu;
}

void FPryorsHomePanel::Open(APryorsPlayerController& PC,EPage Wanted,int32 PlotNumber)
{
    using namespace PryorsHomePage;
    if (bOpen) return;
    if (Wanted==EPage::KeyRack && (!PC.GetPawn() || !PryorsNeighbourhood::CanUseKeyRack(*PC.GetPawn()))) return;
    if (Wanted==EPage::Rent && (!PryorsNeighbourhood::RentalAvailable(PlotNumber) || PC.GetNetMode()!=NM_Standalone || PryorsOnline::On())) return;
    bAtMei=Wanted==EPage::Mei;
    RentalNumber=PlotNumber;
    if (Wanted==EPage::Rent) PryorsNeighbourhood::HideBoardText(*PC.GetWorld(),true);
    bBrickChoice=false;
    bRentArmed=false;
    bOpen=true;
    bDirect=Wanted!=EPage::House;
    OpenFrame=GFrameCounter;
    OnlineRead=-1;
    bLoaded=Base.Load();
    if (Wanted==EPage::KeyRack && (!bLoaded || !Base.House)) { bOpen=false; return; }
    Stage=Base.House==4 ? 2 : FMath::Clamp(Base.House-1,0,Phases-1);
    Show(Wanted);
    if (auto* Runner=Cast<APryorsCharacter>(PC.GetPawn())) Runner->SuspendMatchInput();
    if (APawn* Pawn=PC.GetPawn(); Pawn && Pawn->InputEnabled())
    {
        Suspended=Pawn;
        Pawn->DisableInput(&PC);
    }
    PC.SetIgnoreMoveInput(true);
    PC.SetIgnoreLookInput(true);
    PC.bShowMouseCursor=true;
    PC.SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    PryorsMenuPen::Warm();
    PryorsSfx::Menu(&PC,EHomeCue::Tab);
}

void FPryorsHomePanel::Close(APryorsPlayerController& PC)
{
    using namespace PryorsHomePage;
    if (!bOpen) return;
    if (Page==EPage::Rent) PryorsNeighbourhood::HideBoardText(*PC.GetWorld(),false);
    bOpen=false;
    bArmoury=false;
    ArmouryLevel=0;
    ArmedDesign=ArmedLevel=INDEX_NONE;
    bArmedUpgrade=false;
    for (auto& Each : Art) Each.Reset();
    PC.FlushPressedKeys();
    PC.SetIgnoreMoveInput(false);
    PC.SetIgnoreLookInput(false);
    if (Suspended.IsValid() && Suspended.Get()==PC.GetPawn()) Suspended->EnableInput(&PC);
    Suspended.Reset();
    PC.bShowMouseCursor=false;
    PC.SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    PryorsSfx::Menu(&PC,EHomeCue::Back);
}

bool FPryorsHomePanel::Commit(APryorsPlayerController& PC,TFunctionRef<bool(PryorsCity::FBase&)> Change,bool bCue)
{
    const auto Before=PryorsHomeKeyRack::Stored(Base);
    PryorsCity::FBase Changed;
    // The plantation writes to the same profile, so both use the same lock.
    const bool bSaved=Changed.Load() && Change(Changed) && PryorsPlantation::WithVaultWrite([&] { return Changed.Save(); });
    bLoaded=Base.Load();
    bError=!bSaved;
    FeedbackUntil=FPlatformTime::Seconds()+2.6;
    if (bCue || bError) PryorsSfx::Menu(&PC,bError ? PryorsSfx::EMenu::Back : PryorsSfx::EMenu::Latch);
    if (auto* Mode=PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>(); bLoaded && Mode)
    {
        if (bSaved) Mode->HomeAccount=Base;
        if (Before!=PryorsHomeKeyRack::Stored(Base)) PryorsNeighbourhood::ShowKeys(*PC.GetWorld(),Base);
    }
    return bSaved;
}

void FPryorsHomePanel::Show(EPage Next)
{
    MeiPending=INDEX_NONE;
    if (PryorsOnline::On())
    {
        if (Next==EPage::Store)
        {
            OnlineRead=-1;
            bLoaded=PryorsOnline::Armoury(Base,OnlineStamp);
        }
        else if (Page==EPage::Store) bLoaded=Base.Load();
    }
    Page=Next;
    if (Next!=EPage::Store)
    {
        bArmoury=false;
        ArmouryLevel=0;
        ArmedDesign=ArmedLevel=INDEX_NONE;
        bArmedUpgrade=false;
    }
    Row=Place=Locker=0;
    Dismiss();
    Passing={};
    Hold={};
    Grab={};
    Pulse={};
    FeedbackUntil=0;
    ChangedAt=FPlatformTime::Seconds();
    // Kept only while the page is on screen.
    const TCHAR* const Names[]={TEXT("T_House_1"),TEXT("T_House_2"),TEXT("T_House_3"),
        Page==EPage::House ? TEXT("T_House_4") : TEXT("T_Safe"),TEXT("T_Safe_Money")};
    static_assert(PryorsHouseRules::Phases==int32(SafeArt)+1);
    Art[SafeArt].Reset();
    static_assert(UE_ARRAY_COUNT(Names)==ArtCount);
    for (int32 I=0;I<ArtCount;++I)
    {
        const bool bWanted=Page==EPage::House || (Page==EPage::Raid && I<SafeArt) || (Page==EPage::Safe && I>=SafeArt);
        if (!bWanted) Art[I].Reset();
        else if (!Art[I].IsValid())
            Art[I].Reset(LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/HUD/Home/%s.%s"),Names[I],Names[I]),nullptr,LOAD_NoWarn|LOAD_Quiet));
    }
}

void FPryorsHomePanel::Enter(APryorsPlayerController& PC,EPage Next)
{
    Show(Next);
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Tab);
}

void FPryorsHomePanel::Leave(APryorsPlayerController& PC)
{
    if (PC.GetPawn() && BackToMei()) return;
    if (!PC.GetPawn() || bDirect || Page==EPage::House) { Close(PC); return; }
    Show(EPage::House);
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Back);
}

void FPryorsHomePanel::Tick(APryorsPlayerController& PC)
{
    using namespace PryorsHomePage;
    if (!bOpen || OpenFrame==GFrameCounter) return;
    if (PC.WasInputKeyJustPressed(EKeys::Escape))
    {
        // A dialog or a card closes before the page.
        if (Dismiss()) PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Back);
        else Leave(PC);
        return;
    }
    if (Page!=EPage::Rent && Doomed.Room==INDEX_NONE && Parting.Room==INDEX_NONE && MeiPending==INDEX_NONE &&
        PryorsKeys::Pressed(&PC,EPryorsAction::Use))
    {
        Close(PC);
        return;
    }
    if (!PC.GetPawn() || (Page==EPage::KeyRack && !PryorsNeighbourhood::CanUseKeyRack(*PC.GetPawn()))) { Close(PC); return; }

    if (bAtMei && Page!=EPage::Safe) TickMei(PC);
    else if (ShowsItems()) TickItems(PC);
    else if (Page==EPage::Rent) TickRent(PC);
    else if (Page==EPage::House) TickHouse(PC);
    else if (Page==EPage::Safe) TickSafe(PC);
    else TickRaid(PC);
}

void FPryorsHomePanel::Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    if (!bOpen || Canvas.SizeX<=0 || Canvas.SizeY<=0) return;
    if (bAtMei && Page!=EPage::Safe) { DrawMei(HUD,Canvas,PC); return; }
    if (ShowsItems()) { DrawItems(HUD,Canvas,PC); return; }
    if (Page==EPage::Rent) { DrawRent(HUD,Canvas,PC); return; }
    if (Page==EPage::House) DrawHouse(HUD,Canvas,PC);
    else if (Page==EPage::Safe) DrawSafe(HUD,Canvas,PC);
    else DrawRaid(HUD,Canvas,PC);
}

namespace PryorsHomePage
{
    PryorsTide::FLayout LeaseLayout(float Width,float Height)
    {
        auto Layout=PryorsTide::Centered(Width,Height);
        Layout.Y-=40*Layout.Scale;
        Layout.Extra=61;
        return Layout;
    }
}

void FPryorsHomePanel::TickRent(APryorsPlayerController& PC)
{
    using namespace PryorsHomePage;
    const auto Sign=PryorsNeighbourhood::RentalSign(RentalNumber);
    const FVector Offset=Sign.InverseTransformPosition(PC.GetPawn()->GetActorLocation());
    if (!PryorsNeighbourhood::RentalAvailable(RentalNumber) || Offset.Y<=0 || Offset.Size2D()>210 ||
        FMath::Abs(Offset.Z)>=150 || PC.GetNetMode()!=NM_Standalone || PryorsOnline::On() ||
        APryorsHomeMode::Raiding(PC.GetWorld()))
    {
        Close(PC);
        return;
    }
    int32 W=0,H=0;
    float X=-1,Y=-1;
    PC.GetViewportSize(W,H);
    auto Modal=LeaseLayout(W,H);
    const bool bStreet=RentalNumber==StreetPlot;
    const auto Options=Modal;
    if (bStreet) Modal.Extra+=46;
    const bool bClick=PC.WasInputKeyJustPressed(EKeys::LeftMouseButton) && PC.GetMousePosition(X,Y);
    if (PC.WasInputKeyJustPressed(EKeys::RightMouseButton) || (bClick && Modal.Button(false).Contains({X,Y})))
    {
        Close(PC);
        return;
    }
    // The use press can reach player input one frame after the sign opened the panel.
    // Require a neutral frame with the terms fully visible before taking a second press.
    if (!bRentArmed)
    {
        bRentArmed=FPlatformTime::Seconds()-ChangedAt>=.21 && !PC.IsInputKeyDown(EKeys::E) &&
            !PC.WasInputKeyJustPressed(EKeys::E) && !PC.IsInputKeyDown(EKeys::LeftMouseButton) && !bClick;
        return;
    }
    if (bStreet)
    {
        if (PC.WasInputKeyJustPressed(EKeys::One) || (bClick && Options.Button(true).Contains({X,Y}))) bBrickChoice=false;
        if (PC.WasInputKeyJustPressed(EKeys::Two) || (bClick && Options.Button(false).Contains({X,Y}))) bBrickChoice=true;
    }
    if (!PC.WasInputKeyJustPressed(EKeys::E) && !(bClick && Modal.Button(true).Contains({X,Y}))) return;
    if (!bLoaded || Base.House || Base.AvailableNotes()<(bStreet ? StreetCost : Cost[0])) return;
    if (!Commit(PC,[this](PryorsCity::FBase& Changed)
        {
            return Changed.LocalRevision==Base.LocalRevision &&
                (RentalNumber==StreetPlot ? BuyStreet(Changed,bBrickChoice) : Rent(Changed,RentalNumber));
        })) return;
    UE_LOG(LogTemp,Display,TEXT("PRIVATE_LEASE saved plot=%d cash=%d"),RentalNumber,Base.Credits);
    Close(PC);
    PryorsNeighbourhood::Forget();
    APryorsHomeMode::Travel(&PC);
}

void FPryorsHomePanel::DrawRent(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsHomePage;
    using namespace PryorsClean;
    const FHUDText Board{{HUD,Canvas,1.f},nullptr};
    auto Modal=LeaseLayout(Canvas.SizeX,Canvas.SizeY);
    Modal.Entry=FMath::SmoothStep(0.f,.21f,float(FPlatformTime::Seconds()-ChangedAt));
    const float S=Modal.Scale;
    float X=-1,Y=-1;
    PC.GetMousePosition(X,Y);
    const auto Box=[&](float L,float T,float W,float H,FLinearColor C,float R) { Board.Panel(L,T,W,H,C,R); };
    const auto Text=[&](float CX,float CY,float Size,const FString& Line,FLinearColor C,bool bTitle)
    {
        const bool bName=bTitle || (Size>15*S && Size<20*S);
        Board.DrawLabel(Line,CX,CY,Size,C,bTitle ? 700*S : 300*S,1,bName ? EFace::Name : EFace::Label,0);
    };
    Board.Panel(0,0,Canvas.SizeX,Canvas.SizeY,PryorsTide::Dim,0);
    const bool bStreet=RentalNumber==StreetPlot;
    const int32 PriceNow=bStreet ? StreetCost : Cost[0];
    const FString Title=bStreet ? FString(TEXT("Buy the street?")) : FString::Printf(TEXT("Rent plot %02d?"),RentalNumber);
    PryorsTide::Heading(Modal,Title,PryorsText::Show(TEXT("Due now"))+TEXT("   ")+Thousands(PriceNow),false,Box,Text);
    const auto Detail=[&](float YOffset,const FString& Line,FLinearColor Color)
    {
        Board.DrawLabel(Line,Modal.X,Modal.Y+YOffset*S,18*S,Color,720*S,1,EFace::Label,0);
    };
    Detail(32,PryorsText::Show(TEXT("Balance"))+TEXT("   ")+Thousands(Base.AvailableNotes())+TEXT("      /      ")+
        (bStreet ? PryorsText::Show(TEXT("No weekly rent")) : PryorsText::Show(TEXT("Weekly rent"))+TEXT("   ")+Thousands(WeeklyRent)),PryorsInk::Bone);
    const bool bShort=Base.AvailableNotes()<PriceNow;
    const bool bFailed=bError && FPlatformTime::Seconds()<FeedbackUntil;
    Detail(60,!bLoaded ? TEXT("Balance unavailable") : Base.House ? TEXT("Already housed") : bShort ? TEXT("Not enough money") :
        bFailed ? TEXT("Not saved. Nothing changed.") : bStreet ? (bBrickChoice ? TEXT("Brick house") : TEXT("Ranch")) : TEXT("First house included. Weekly payments paused."),
        !bLoaded || Base.House || bShort || bFailed ? PryorsTide::Alert : PryorsInk::Bone);
    const FVector2D Mouse(X,Y);
    if (bStreet)
    {
        PryorsTide::Action(Modal,TEXT("1  Ranch"),true,Modal.Button(true).Contains(Mouse),Box,Text);
        PryorsTide::Action(Modal,TEXT("2  Brick"),false,Modal.Button(false).Contains(Mouse),Box,Text);
        Modal.Extra+=46;
    }
    if (bLoaded && !Base.House && !bShort)
        PryorsTide::Action(Modal,bStreet ? TEXT("E  Buy") : TEXT("E  Rent"),true,Modal.Button(true).Contains(Mouse),Box,Text);
    PryorsTide::Action(Modal,TEXT("Esc  Cancel"),false,Modal.Button(false).Contains(Mouse),Box,Text);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeHireTest,"Pryors.Home.Hire",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeHireTest::RunTest(const FString&)
{
    using namespace PryorsHomeGuards;
    constexpr int32 Start=490000;
    FBase Base,Copy;
    Base.Credits=100000;
    TestTrue(TEXT("No guards without the plot"),!Take(Base,Start) && Base.Credits==100000);
    Base.House=1;
    const FString Plain=Base.Encode();
    TestTrue(TEXT("A home without guards reads as before"),Copy.Decode(Plain) && Copy.Encode()==Plain && !Count(Copy));
    TestTrue(TEXT("One post in phase 1"),Take(Base,Start) && !Take(Base,Start) && Base.Credits==94000 && Mask(Base)==1);
    TestTrue(TEXT("Saved without devices or objects"),Copy.Decode(Base.Encode()) && Copy.Encode()==Base.Encode() && Next(Copy)==Start+WeekHours);
    PryorsHomeSecurity::Install(Base,PryorsHomeSecurity::Keypad,0);
    TestTrue(TEXT("And with devices"),Copy.Decode(Base.Encode()) && Copy.Encode()==Base.Encode() && Count(Copy)==1 && Copy.Security.Owned[0]==1);
    Base.House=3;
    TestTrue(TEXT("Three posts in phase 3"),Take(Base,Start+24) && Take(Base,Start+48) && !Take(Base,Start+48) && Count(Base)==3 && Base.Credits==77000);
    TestTrue(TEXT("Nothing before the week ends"),!Settle(Base,Start+WeekHours-1).Paid && Base.Credits==77000);
    TestTrue(TEXT("Each one on its own day"),Settle(Base,Start+WeekHours).Paid==Week && Base.Credits==71000 && Next(Base)==Start+24+WeekHours);
    TestTrue(TEXT("Never twice"),!Settle(Base,Start+WeekHours).Paid);
    Base.Safe=200000;
    Base.Credits=13000;
    const auto Pay=Settle(Base,Start+2*WeekHours-1);
    TestTrue(TEXT("Two paid"),Pay.Paid==2*Week && !Pay.Left && Base.Credits==1000);
    const auto Late=Settle(Base,Start+20*WeekHours);
    TestTrue(TEXT("Unpaid guards leave, never a debt, never from the safe"),!Late.Paid && Late.Left==3 && !Count(Base) && Base.Credits==1000 && Base.Safe==200000);
    Base.Credits=50000;
    Take(Base,Start);
    Take(Base,Start);
    TestTrue(TEXT("Let go gives nothing back, and the gate is the last"),LetGo(Base) && Mask(Base)==1 && Base.Credits==38000 && LetGo(Base) && !LetGo(Base));
    Base.Credits=Hire-1;
    TestTrue(TEXT("Too little money"),Stops(Base)==EStop::Money && !Take(Base,Start));
    const FString Head=TEXT("0,0,0,0,0,0,0,0,0,0,0,1,0,0,,,");
    TestTrue(TEXT("Known text"),Copy.Decode(Head+TEXT("490168.0.0")));
    // Empty, none hired, a post that phase 1 lacks, a sign, too long, too few.
    for (const TCHAR* Bad : {TEXT(""),TEXT("0.0.0"),TEXT("0.490168.0"),TEXT("-5.0.0"),TEXT("99999999.0.0"),TEXT("490168.0")})
        TestFalse(TEXT("Broken text"),Copy.Decode(Head+Bad));

    UWorld* World=UWorld::CreateWorld(EWorldType::Game,false);
    FPryorsGuards Guards;
    Guards.Begin(2,FTransform::Identity,true);
    const auto Bodies=[&] { int32 Total=0; for (const auto& Each : Guards.List) Total+=Each.Body.IsValid() && !Each.Body->IsActorBeingDestroyed(); return Total; };
    for (int32 I=0;I<6;++I) Guards.Patrol(*World,5,I*.25,MAX_uint32);
    TestTrue(TEXT("The hired posts only"),Bodies()==2 && !Guards.List[1].Body.IsValid());
    for (int32 I=6;I<12;++I) Guards.Patrol(*World,1,I*.25,MAX_uint32);
    TestEqual(TEXT("Whoever leaves is gone"),Bodies(),1);
    Guards.Clear();
    World->DestroyWorld(false);
    return true;
}
#endif
