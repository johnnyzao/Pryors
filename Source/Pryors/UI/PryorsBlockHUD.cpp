#include "Misc/NetworkVersion.h"
#include "PryorsArena.h"
#include "PryorsFFACash.h"
#include "PryorsFieldGrid.h"
#include "PryorsAlpha.h"
#include "PryorsText.h"
#include "PryorsBlock.h"
#include "Modes/Hardcore/PryorsHardcoreMode.h"
#include "PryorsKeys.h"
#include "PryorsHUDViews.h"
#include "PryorsChart.h"
#include "PryorsCaldera.h"
#include "PryorsCity.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsHUDPen.h"
#include "PryorsPrompt.h"
#include "PryorsCar.h"
#include "PryorsConnection.h"
#include "Engine/World.h"

void FPryorsBlock::Draw(const PryorsHUDCanvas::FHUDText& B,const APryorsPlayerController& PC,const APryorsCharacter& P,
                      const APryorsGameState& GS,float W,float H) const
{
    using namespace PryorsHUDCanvas;
    const auto* PS=P.GetPlayerState<APryorsPlayerState>();
    if (!PS) return;
    const uint8 Job=PS->Profile;
    const float Mid=W*.5f;
    const double Now=P.GetWorld()->GetTimeSeconds();
    const auto Light=Paint(0xFFFDF8),Gold=Paint(0xFFFFFF),Red=Paint(0xFF8065),Black=Paint(0x101C29,.90f);
    // White arrow with a dark edge for the player, the same as on the city minimap.
    const auto Arrow=[&](const FVector2D& At)
    {
        const float Turn=90+PC.GetControlRotation().Yaw;
        const auto Side=[&](float Size,const FLinearColor& Tint)
        {
            const auto Corner=[&](float X,float Y) { return At+FVector2D(X,Y).GetRotated(Turn)*Size; };
            for (const float S : {-1.f,1.f})
                FHUDPen{{B}}.Fan({Corner(0,-10),Corner(S*7.5f,8),Corner(0,4)},Tint,Tint);
        };
        Side(1.4f,Black);
        Side(1.f,Light);
    };
    const auto Label=[&](FString Text,float X,float Y,float Size,FLinearColor Color,float Limit,bool Centre=false)
    {
        B.Label(Text,X+1.2f,Y+1.4f,Size,Black,Limit,Centre);
        B.Label(Text,X,Y,Size,Color,Limit,Centre);
    };
    const auto Tint=[](int32 Profile){return Profile==PryorsCity::Civil ? Mint : Profile==PryorsCity::Thief ? Yellow : Blue;};
    if (PryorsArena::Active(P.GetWorld()))
    {
        if (!GS.ArenaWinner.IsEmpty())
        {
            Label(PryorsText::Show(TEXT("Winner"))+FString(TEXT("   "))+GS.ArenaWinner,Mid,H*.3f,30,Light,W*.8f,true);
            return;
        }
        if (PC.SettingsOpen() || PC.FieldOpen() || P.Out()) return;
        if (PC.MapOpen() || PryorsKeys::Down(&PC,EPryorsAction::Scores))
        {
            const FHUDShapes UI{{{B.HUD,B.Canvas,B.Scale},B.MapAtlas}};
            const FPryorsChart Chart(B.Canvas.SizeX,B.Canvas.SizeY,true,false,true,P.GetWorld());
            UI.Panel(Chart.L-22,Chart.T-22,Chart.W+44,Chart.H+44,Paint(0x101010,.97f),12);
            UI.Frame(Chart.L,Chart.T,Chart.W,Chart.H,Faint,1);
            for (const FVector& House:PryorsFFAScene::Buildings())
            {
                const auto Pt=Chart.Project(House);
                UI.Box(Pt.X-8,Pt.Y-6,16,12,Faint);
            }
            const auto Mark=[&](FVector Point,const TCHAR* Caption,bool Below=false)
            {
                const auto Pt=Chart.Project(Point);
                UI.Shape(Pt.X,Pt.Y,4,false,Paper);
                Label(PryorsText::Show(Caption),Pt.X,Pt.Y+(Below ? 10 : -23),14,Light,88,true);
            };
            for (const auto& Point:PryorsFFAScene::Markets) Mark(Point,TEXT("Market"));
            for (const auto& Point:PryorsFFAScene::Electronics) Mark(Point,TEXT("Electronics"));
            for (const auto& Point:PryorsFFAScene::Pharmacies) Mark(Point,TEXT("Pharmacy"),true);
            for (const auto& Point:PryorsFFAScene::Buyers) Mark(Point,TEXT("Buyer"));
            Mark(PryorsFFAScene::Safe,TEXT("Safe"),true);
            if (PryorsFFAScene::IsSafe(P.GetActorLocation()))
                Label(PryorsText::Show(TEXT("Combat kits")),Mid,Chart.T+Chart.H+5,14,Light,200,true);
            else Arrow(Chart.Project(P.GetActorLocation()));
            return;
        }
        const FVector Lift(0,0,125);
        const auto Focus=PryorsArena::Near(P);
        if (Focus==PryorsArena::Kit) PryorsPrompt::Action(B,PC,PryorsFFAScene::Counter+Lift,TEXT("Combat kits"));
        if (Focus==PryorsArena::Drive) PryorsPrompt::Action(B,PC,PryorsFFAScene::Car+Lift,TEXT("Choose car"));
        if (Focus==PryorsArena::Walk) PryorsPrompt::Action(B,PC,PryorsFFAScene::Exit+Lift,TEXT("Enter on foot"));
        if (Focus==PryorsArena::Deposit) PryorsPrompt::Action(B,PC,PryorsFFAScene::Safe+Lift,TEXT("Deposit cash"));
        if (Focus==PryorsArena::Sell)
            PryorsPrompt::Action(B,PC,PryorsFFAScene::Buyers[PryorsArena::BuyerAt(P)]+Lift,TEXT("Sell loot"));
        if (Focus==PryorsArena::Collect)
        {
            const int32 Index=PryorsFFACash::Nearby(P);
            PryorsPrompt::Action(B,PC,PryorsFFACash::Point(Index)+FVector(0,0,40),
                PryorsText::Show(TEXT("Take cash"))+FString::Printf(TEXT("   /   $%d"),PryorsFFACash::Balance(*P.GetWorld(),Index)));
        }
        if (Now<PC.MessageUntil) PryorsPrompt::Notice(B,PC);
        Label(FString::Printf(TEXT("%s   %d     %s   %d / 1 000 000"),*PryorsText::Show(TEXT("Cash")),
            PryorsFieldGrid::Units(PC.SeizablePack(),PryorsFieldGrid::Cash),*PryorsText::Show(TEXT("Safe")),P.ArenaBank),24,160,15,Light,420);
        const float Ratio=float(P.KOs)/FMath::Max(1,P.ArenaDeaths);
        Label(FString::Printf(TEXT("FFA   %d / %d    K/D %.2f"),P.KOs,P.ArenaDeaths,Ratio),24,110,16,Light,280);
        if (P.GetWorld()->GetNetMode()==NM_ListenServer && GS.PlayerArray.Num()==1)
        {
            const auto& Addresses=PryorsAlpha::HostAddresses();
            if (!Addresses.IsEmpty()) Label(FString::Printf(TEXT("%s:%d"),*Addresses[0],P.GetWorld()->URL.Port),24,135,15,Light,270);
        }
        return;
    }
    if (Shop.bLab)
    {
        const FHUDShapes UI{{{B.HUD,B.Canvas,B.Scale},B.MapAtlas}};
        if (PC.bRoomOpen)
        {
            const float X=Mid-224,Y=H*.5f-130;
            UI.Panel(0,0,W,H,Paint(0x061021,.64f),0);
            UI.Panel(X-24,Y-64,496,390,Paint(0x0C1726,.98f),12);
            UI.Say(TEXT("TESTZONE     /     ROOM"),X,Y-33,19,Paper);
            UI.Say(FNetworkVersion::GetProjectVersion(),X+322,Y-33,14,Sand,126);
            const FString Labels[]={TEXT("Create room"),PC.RoomAddress,TEXT("Join room"),
                TEXT("Back")};
            for (int32 I=0;I<UE_ARRAY_COUNT(Labels);++I)
            {
                const bool Focus=I==PC.RoomRow;
                const float Top=Y+52*I;
                UI.Panel(X,Top,448,44,Focus ? Sand : Paint(0x1B304A),6);
                if (I==1) UI.Say(TEXT("IP AND PORT"),X+16,Top+22,12,Focus ? Black : Sand,116);
                UI.Say(Labels[I]+(I==1 && Focus ? TEXT("|") : TEXT("")),X+(I==1 ? 144 : 16),Top+22,17,Focus ? Black : Paper,290);
            }
            UI.Say(PC.RoomStatus.IsEmpty() ? TEXT("Opening a room restarts practice for up to 4 players.") : PC.RoomStatus,
                X,Y+271,14,Sand,448);
            UI.Say(TEXT("The host must stay in the room. Use the same game version."),X,Y+298,13,Paper,448);
            return;
        }
        int32 People=0;
        if (GS.bAlpha)
            for (const APlayerState* Player:GS.PlayerArray)
                if (Player && !Player->IsABot() && !Player->IsInactive() && ++People>=2) break;
        if (GS.bAlpha && People<2)
        {
            const UWorld* World=P.GetWorld();
            const FHUDPen Bare{UI};
            const bool Hosting=World->GetNetMode()==NM_ListenServer;
            PryorsPrompt::Ink(Bare,Hosting ? TEXT("Waiting for a player") : World->GetNetMode()==NM_Client ? TEXT("Alone in the room") : TEXT("Could not open the room"),24,113,15,PryorsInk::Bone,305);
            if (Hosting)
            {
                // The private network address comes first. The port is the one the room really opened.
                const auto& Addresses=PryorsAlpha::HostAddresses();
                PryorsPrompt::Ink(Bare,Addresses.IsEmpty() ? TEXT("No local network available") :
                    FString::Printf(TEXT("%s:%d"),*Addresses[0],World->URL.Port),24,138,18,PryorsInk::Bone,305);
            }
        }
        if (Shop.Available(P) && (Shop.Near(P) || Shop.AtCars(P)))
        {
            const bool bCars=Shop.AtCars(P);
            PryorsPrompt::Action(B,PC,Origin+(bCars ? FPryorsBlockShop::CarDesk : FPryorsBlockShop::EquipmentDesk)+FVector(0,0,110),
                bCars ? TEXT("Buy car") : TEXT("Buy equipment"));
        }
        if (Now<PC.MessageUntil) PryorsPrompt::Notice(B,PC);
        else if (Now<NoticeUntil) PryorsPrompt::Event(B,Bulletin);
        if (!bHome && (PryorsKeys::Down(&PC,EPryorsAction::Scores) || PC.MapOpen()))
        {
            UI.Panel(Mid-326,H*.5f-217,652,434,Paint(0x0C1726,.98f),12);
            UI.Say(TEXT("TESTZONE     /     CIRCUIT"),Mid-290,H*.5f-184,19,Paper);
            const FPryorsChart Chart(B.Canvas.SizeX,B.Canvas.SizeY,true,false,true);
            const auto Mark=[&](double X,double Y,const TCHAR* Caption)
            {
                const auto Pt=Chart.Project(Origin+FVector(X,Y,0));
                UI.Say(Caption,Pt.X,Pt.Y,15,Paper,135,1);
            };
            UI.Frame(Mid-255,H*.5f-154,510,308,Sand,3);
            Mark(-5000,0,TEXT("SHOPS")); Mark(3000,-3500,TEXT("RAMPS"));
            Mark(5200,5000,TEXT("IMPACT")); Mark(-1100,3530,TEXT("TARGETS")); Mark(-7000,4000,TEXT("SLALOM"));
            for (const auto& Agent:Agents) if (Agent.Pawn.IsValid())
            {
                const auto Pt=Chart.Project(Agent.Pawn->GetActorLocation());
                UI.Shape(Pt.X,Pt.Y,4,false,Agent.Pawn->Out() ? Muted : Mint);
            }
            for (const auto& Car:Shop.Fleet) if (Car.IsValid())
            {
                auto Pt=Chart.Project(Car->GetActorLocation());
                UI.Shape(Pt.X,Pt.Y,5,false,Gold);
            }
            auto Here=Chart.Project(P.GetActorLocation());
            Arrow(Here);
            if (GS.bAlpha) UI.Say(PryorsKeys::Name(EPryorsAction::Leave)+TEXT("   Leave room"),Mid,H*.5f+185,17,Faint,600,1);
            else UI.Say(PryorsKeys::Name(EPryorsAction::Leave)+TEXT("   Menu"),Mid,H*.5f+185,17,Faint,600,1);
        }
        return;
    }
    const auto* Operation=P.GetWorld()->GetAuthGameMode<APryorsHardcoreMode>();
    const int32 Courier=Operation ? Operation->Courier() : 0;
    if (PryorsKeys::Down(&PC,EPryorsAction::Scores) || PC.MapOpen())
    {
        FHUDShapes{B}.Veil(Mid,H*.5f-238,476,1070);
        const float L=Mid-436,T=H*.5f-210;

        B.Label(Operation ? TEXT("Hardcore") : TEXT("TESTZONE"),L+31,T+35,20,Light,460);
        B.Label(bPaused ? TEXT("Activity paused") : TEXT("Activity running"),L+627,T+35,17,Gold,212);
        const FPryorsChart Chart(B.Canvas.SizeX,B.Canvas.SizeY,true);
        const auto Point=[&](FVector At){ return Chart.Project(At); };
        B.Panel(L+46,T+64,516,318,Slate,5);
        B.Panel(L+110,T+112,388,220,Ink,5);
        B.Label(TEXT("CIRCUIT"),L+268,T+75,14,Gold,100);
        B.Label(TEXT("TARGETS"),L+260,T+133,14,Gold,90);
        B.Label(TEXT("SLALOM"),L+408,T+182,14,Mint,90);
        B.Label(TEXT("PRACTICE"),L+150,T+182,14,Mint,90);
        B.Label(TEXT("DOCK 09"),L+269,T+342,14,Gold,94);
        if (!Operation) B.Label(PryorsKeys::Name(EPryorsAction::Flight)+TEXT("  Noclip"),L+53,T+386,14,Light,490);
        const auto Store=Point(Origin+FPryorsBlockShop::Counter);
        B.Shape(Store.X,Store.Y,6,false,Sea);
        B.Label(TEXT("SHOP"),Store.X-18,Store.Y+10,13,Light,55);
        for (auto Spot : {Card,Vault,Dispatch,Depot})
        {
            const auto XY=Point(Spot);
            B.Shape(XY.X,XY.Y,5,true,Gold);
        }
        const auto Dock=Point(Ferry);
        if (!B.MapIcon(EMapIcon::Ferry,Dock.X,Dock.Y,22,true)) B.Shape(Dock.X,Dock.Y,5,true,Gold);
        for (auto Car : Cars)
            if (Car.IsValid())
            {
                const auto XY=Point(Car->GetActorLocation());
                if (!B.MapIcon(EMapIcon::Car,XY.X,XY.Y,24,true)) B.Shape(XY.X,XY.Y,5,false,Gold);
            }
        for (auto& Agent : Agents)
            if (auto* Bot=Agent.Pawn.Get(); Bot && Caldera::CanSee(P,Bot->GetActorLocation()))
            {
                const auto XY=Point(Bot->GetActorLocation());
                const auto* Profile=Bot->GetPlayerState<APryorsPlayerState>();
                if (Profile) B.Shape(XY.X,XY.Y,6,false,Bot->Out() ? Red : Tint(Profile->Profile));
            }
        const auto Here=Point(P.GetActorLocation());
        Arrow(Here);
        for (const auto& M : PryorsPings::Active(P))
        {
            const auto XY=Point(M.Point);
            if (XY.X<L+46 || XY.X>L+562 || XY.Y<T+64 || XY.Y>T+382) continue;
            B.Shape(XY.X,XY.Y,9,false,Black);
            B.Shape(XY.X,XY.Y,6,false,Sea);
        }
        const int32 Counts[]={Crashes,Falls,Reports,Arrests,Deliveries,Hauls};
        const TCHAR* Captions[]={TEXT("Pair collisions"),TEXT("Downs"),TEXT("Reports"),TEXT("Arrests"),TEXT("Deliveries"),TEXT("Extractions")};
        for (int32 I=0;I<6;++I)
        {
            float Y=T+98+I*45;
            B.Label(Captions[I],L+603,Y,18,Light,188);
            B.Label(FString::FromInt(Counts[I]),L+806,Y,21,Gold,40,true);
        }
        B.Note(Operation ? TEXT("Death or quitting costs your kit.") : TEXT("Practice does not affect your vault."),L+603,T+369,15,Muted,240);
        return;
    }


    FVector Goal=Card;
    FString Objective;
    EMapIcon GoalIcon=EMapIcon::None;
    if (Operation)
    {
        if (Courier)
        {
            if (const auto* Bot=Agents[Courier].Pawn.Get()) Goal=Bot->GetActorLocation();
            Objective=Courier==2 ? TEXT("Eliminate courier 02") : TEXT("Eliminate courier 05");
        }
        else
        {
            Goal=Ferry;
            GoalIcon=EMapIcon::Ferry;
            Objective=TEXT("Board the ferry");
        }
    }
    else if (Job==PryorsCity::Police)
    {
        const bool Alert=PC.ReportUntil>GS.GetServerWorldTimeSeconds();
        Goal=Alert ? PC.Report : Vault;
        Objective=Alert ? TEXT("Investigate the report") : TEXT("Patrol the bank");
    }
    else if (Job==PryorsCity::Civil)
    {
        Goal=PC.bParcel ? Depot : Dispatch;
        Objective=PC.bParcel ? TEXT("Deliver to the dock") : TEXT("Pick up the package");
    }
    else if (P.HasCase() || (P.Ride && GS.Cargo==P.Ride))
    {
        Goal=Ferry;
        GoalIcon=EMapIcon::Ferry;
        Objective=P.Ride ? TEXT("Take the bag") : TEXT("Board the ferry");
    }
    else if (!GS.bLocked)
    {
        Goal=GS.Bag;
        GoalIcon=EMapIcon::Luggage;
        Objective=TEXT("Recover the bag");
    }
    else if (PC.bCard)
    {
        Goal=Vault;
        Objective=!GS.bSealBroken ? TEXT("Destroy the seal") : PC.Cipher ? TEXT("Decode the vault") : TEXT("Connect the decoder");
    }
    else Objective=TEXT("Pick up the keycard");
    const auto Delta=Goal-P.GetActorLocation();
    const FHUDShapes Overlay{{{B.HUD,B.Canvas,FMath::Min(B.Canvas.SizeX/1600.f,B.Canvas.SizeY/900.f)},B.MapAtlas}};
    const FObjective Target{Goal,PryorsType::Upper(PryorsCity::Name(Job)),Objective,
        Goal==Ferry || Goal==Depot ? TEXT("Dock") : Operation ? TEXT("Courier") : TEXT("Bank"),GoalIcon};
    DrawMatch(Overlay,nullptr,P,PC,GS,Target);
    if (!Operation && Shop.Available(P) && Shop.Near(P))
        PryorsPrompt::Action(B,PC,Origin+FPryorsBlockShop::Counter+FVector(0,0,110),TEXT("Practice shop"));
    FVector2D Screen;
    for (const auto& Agent : Agents)
    {
        auto* Bot=Agent.Pawn.Get();
        if (!Bot || Bot->Out() || FVector::Dist2D(P.GetActorLocation(),Bot->GetActorLocation())>2050 ||
            !P.GetController() || !P.GetController()->LineOfSightTo(Bot,P.GetPawnViewLocation()) ||
            !Caldera::CanSee(P,Bot->GetActorLocation())) continue;
        const auto* Other=Bot->GetPlayerState<APryorsPlayerState>();
        if (!Other || !PC.ProjectWorldLocationToScreen(Bot->GetActorLocation()+FVector(0,0,126),Screen)) continue;
        Screen/=B.Scale;
        if (Screen.Y<108 || Screen.Y>H-115) continue;
        Label(Courier && Bot->BotNumber==Courier ? TEXT("Courier") : Other->IsWanted() ? TEXT("Wanted") : PryorsCity::Name(Other->Profile),Screen.X,Screen.Y,15,
            Other->IsWanted() ? Red : Tint(Other->Profile),102,true);
    }
    if (PC.Cipher && GS.bLocked && PC.bCard && Delta.Size()<=PryorsCity::Reach)
        PryorsPrompt::Code(B,PC.Cipher,PC.Decoded);
    if (Now<PC.MessageUntil) PryorsPrompt::Notice(B,PC);
    else if (Now<NoticeUntil) PryorsPrompt::Event(B,Bulletin);
}
