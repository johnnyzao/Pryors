#include "PryorsRaid.h"

#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "PryorsCleanCanvas.h"
#include "PryorsConnection.h"
#include "PryorsDrumCanvas.h"
#include "PryorsKeys.h"
#include "PryorsPrompt.h"
#include "PryorsStore.h"

// The trial raid on the screen: time, warnings, what to press, and the hacking panel. In the clean look, on the
// 1600x900 scale of the HUD: the drawing approved by the player on 25 December 2026.
namespace PryorsRaidScreen
{
    using namespace PryorsHUDCanvas;
    using namespace PryorsRaidRules;

    FString Clock(double Seconds)
    {
        const int32 All=FMath::Max(0,FMath::RoundToInt32(Seconds));
        return FString::Printf(TEXT("%d:%02d"),All/60,All%60);
    }
    FString Thousands(int32 Value)
    {
        FString Text=FString::FromInt(Value);
        for (int32 I=Text.Len()-3;I>0;I-=3) Text.InsertAt(I,TEXT(' '));
        return Text;
    }

    // The hacking panel. Value is what is left to hack, on the right of the tab.
    void DrawHack(const FDrum& P,float W,float H,const PryorsHack::FDial& N,const FString& Name,const FString& Value)
    {
        using namespace PryorsClean;
        // Sizes in pixels of the inventory study, drawn at its 82 %.
        constexpr float S=.82f,Gap=14*S,Turn=128*S,Cell=38*S;
        const FArea A{W*.5f-240*S,H*.5f-288*S,480*S,576*S};
        const FLinearColor White=Paint(0xffffff),Pale=Paint(0xa8bdd0),Gold=Paint(0xffc01a),Lime=Paint(0xb8f25a),Alert=Paint(0xff6b3d);
        const FString Use=PryorsKeys::Name(EPryorsAction::Use);
        PryorsClean::Shade(P,W,H);
        PryorsClean::Veil(P,A,S);
        P.DrawLabel(Caps(TEXT("Terminal")),A.X+Gap,A.Y+28*S,22*S,White,A.W*.62f,0,EFace::Title,0,Paint(0x060d18,.5f));
        Tab(P,{A.X+Gap,A.Y+56*S,A.W-2*Gap,40*S},S,Name,Value);

        const FVector2D Mid(A.CX()+FMath::Sin(N.Bad*25)*N.Bad*7*S,A.Y+270*S);
        const auto Ring=[&](float R,float Thick,float From,float Share,FLinearColor Color) { Arc(P,Mid,R-Thick*.5f,R+Thick*.5f,From,Share,Color,Color); };
        Ring(Turn,14*S,0,1,Paint(0x060d18,.69f));
        Ring(Turn,14*S,0,1,Paint(0xffffff,.14f));
        Ring(Turn,14*S,N.Start,N.Zone,Gold);
        if (N.Good>0) Ring(Turn+(12+(1-N.Good)*12)*S,3*S,0,1,Lime.CopyWithNewOpacity(N.Good));
        const float Angle=N.Hand*UE_TWO_PI;
        const FVector2D Way(FMath::Sin(Angle),-FMath::Cos(Angle));
        Stroke(P,Mid+Way*(Turn-17*S),Mid+Way*(Turn+17*S),N.Bad>0 ? Alert : White,5*S);
        const FArea Cap{float(Mid.X)-36*S,float(Mid.Y)-36*S,72*S,72*S};
        Fill(P,Cap,Paint(0x060d18,.62f),7*S);
        Outline(P,Cap,N.Bad>0 ? Alert : N.Good>0 ? Lime : Paint(0xffffff,.33f),2*S,7*S);
        P.Label(Use,Cap.CX(),Cap.CY(),(Use.Len()>2 ? 20 : 44)*S,White,Cap.W-10*S,true);

        // Hits on the left and mistakes on the right.
        const float Row=A.Y+467*S,Step=Cell+4*S;
        const auto Box=[&](float X,FLinearColor Face,FLinearColor Edge) { const FArea C{X,Row-Cell*.5f,Cell,Cell}; Fill(P,C,Face,3*S); Outline(P,C,Edge,1,3*S); return C; };
        const auto Words=[&](const TCHAR* Text,float X,int32 Align) { P.DrawLabel(Caps(Text),X,Row,16*S,Pale,105*S,Align,EFace::Label,60); };
        Words(TEXT("Hits"),A.X+Gap,0);
        const float First=A.X+Gap+FMath::Min(105*S,PryorsPrompt::Wide(P,Caps(TEXT("Hits")),16*S)*1.08f)+12*S;
        for (int32 I=0;I<N.Hits;++I)
        {
            const bool bOn=I<N.Hit;
            const auto C=Box(First+I*Step,bOn ? Paint(0x262525,.9f) : Paint(0xffffff,.043f),bOn ? Lime.CopyWithNewOpacity(.6f) : Paint(0xffffff,.05f));
            if (!bOn) continue;
            FadePanel(P,C,Lime.CopyWithNewOpacity(0),Lime.CopyWithNewOpacity(.2f),3*S);
            Fill(P,{C.CX()-5*S,C.CY()-5*S,10*S,10*S},Lime,2*S);
        }
        const float Last=A.X+A.W-Gap-3*Cell-8*S;
        Words(TEXT("Mistakes"),Last-12*S,2);
        for (int32 I=0;I<N.Misses;++I)
        {
            const bool bOn=I<N.Miss;
            const auto C=Box(Last+I*Step,bOn ? Alert.CopyWithNewOpacity(.15f) : Paint(0xffffff,.043f),bOn ? Alert.CopyWithNewOpacity(.6f) : Paint(0xffffff,.05f));
            const FVector2D Middle(C.CX(),C.CY()),Down(5*S,5*S),Up(5*S,-5*S);
            const auto Cross=bOn ? Alert : Pale.CopyWithNewOpacity(.3f);
            Stroke(P,Middle-Down,Middle+Down,Cross,2*S);
            Stroke(P,Middle-Up,Middle+Up,Cross,2*S);
        }

        const float Below=A.Y+549*S;
        const auto Hint=[&](float X,const FString& Button,const FString& Text) { P.DrawLabel(Text,PryorsClean::Key(P,X,Below,S,Button)+9*S,Below,16*S,White,290*S,0,EFace::Label,60); };
        Hint(A.X+Gap,PryorsKeys::Name(EKeys::Escape),Caps(TEXT("Leave")));
        const FString When=Caps(TEXT("When the hand is on the gold"));
        Hint(A.X+A.W-Gap-FMath::Min(290*S,PryorsPrompt::Wide(P,When,16*S)*1.08f)-9*S-KeyWide(Use,S),Use,When);
    }
}

void FPryorsRaid::Draw(AHUD& HUD,UCanvas& Canvas,const APryorsPlayerController& PC) const
{
    using namespace PryorsRaidScreen;
    if (Canvas.SizeX<=0 || Canvas.SizeY<=0) return;
    const double Time=PC.GetWorld()->GetTimeSeconds();
    if (!bOn && Time>=DoneUntil) return;
    const float Scale=FMath::Min(Canvas.SizeX/1600.f,Canvas.SizeY/900.f);
    const FClay Board{{HUD,Canvas,Scale},nullptr,nullptr};
    const FDrum P{{Board}};
    const float W=Canvas.SizeX/Scale,H=Canvas.SizeY/Scale;
    // The top left corner, where a match has the minimap. The right one belongs to the kill feed. Clear of the compass.
    constexpr float Edge=32,Column=246,Long=440,Step=30;
    float Row=120;
    const auto Line=[&](const FString& Text,FLinearColor Color) { PryorsPrompt::Ink(P,Text,Edge,Row,20,Color,Long); Row+=Step; };
    const auto Top=[&](const FString& Name,double Seconds,const FString& State,FLinearColor Color)
    {
        PryorsPrompt::Ink(P,PryorsType::Upper(Name),Edge,47,21,Sand,180);
        PryorsPrompt::Ink(P,Clock(Seconds),Edge+Column,47,21,Paper,70,2);
        PryorsPrompt::Ink(P,PryorsType::Upper(State),Edge,82,22,Color,Long,0,PryorsType::EFace::Title);
    };
    const auto Say=[](const TCHAR* Text) { return PryorsText::Show(Text); };
    if (!bOn)
    {
        // What happened, for a few seconds after coming home.
        Top(Say(TEXT("Trial raid over")),DoneSeconds,DoneFirst<0 ? Say(TEXT("The owner knew nothing")) : Say(TEXT("Owner warned after"))+TEXT(" ")+Clock(DoneFirst),DoneFirst<0 ? Paper : Alarm);
        if (bDoneAway) Line(Say(TEXT("Money taken"))+TEXT("  ")+Thousands(DoneMoney)+TEXT("     ")+Say(TEXT("Objects"))+FString::Printf(TEXT("  %d"),DoneObjects),Sea);
        else Line(Say(bDoneBeaten ? TEXT("You were stopped, so nothing was taken") : TEXT("You left without the car, so nothing was taken")),bDoneBeaten ? Alarm : Haze);
        Line(Say(TEXT("Left behind"))+FString::Printf(TEXT("  %d"),DoneBehind)+(bDoneKey ? TEXT("     ")+Say(TEXT("With the key copy")) : FString()),Haze);
        if (DoneWarnings) Line(Say(TEXT("Warnings sent"))+FString::Printf(TEXT("  %d"),DoneWarnings),Haze);
        if (DoneGuards) Line(Say(TEXT("Guards down"))+FString::Printf(TEXT("  %d     "),DoneGuards)+Say(bDoneFree ? TEXT("The gate never opened, so they return free") : TEXT("The owner pays for new ones")),Haze);
        if (DoneOwner!=FPryorsOwner::EState::Away) Line(Say(DoneOwner==FPryorsOwner::EState::Down ? TEXT("You beat the owner") : TEXT("The owner came back")),Haze);
        return;
    }
    const FWarning* First=Raid.First();
    const double In=Raid.OwnerIn();
    using EOwner=FPryorsOwner::EState;
    const bool bHome=Owner.State!=EOwner::Away;
    Top(Say(TEXT("Trial raid")),Raid.Now,
        bHome ? Say(Owner.State==EOwner::Driving ? TEXT("The owner is on the street") : Owner.State==EOwner::Here ? TEXT("The owner is here") : TEXT("The owner is down")) :
        !First ? Say(TEXT("The owner knows nothing")) : Raid.CalledAt()<0 ? Say(TEXT("The owner knows, but the gate is shut")) : Say(TEXT("The owner arrives in"))+TEXT(" ")+Clock(In),
        bHome ? (Owner.State==EOwner::Down ? Sea : Alarm) : First ? Alarm : Paper);
    Line(Say(TEXT("Backpack"))+FString::Printf(TEXT("  %d / %d"),PryorsFieldGrid::Used(Haul.Pack),PryorsFieldGrid::Capacity)+TEXT("     ")+
        Say(TEXT("Car"))+FString::Printf(TEXT("  %d / %d"),PryorsFieldGrid::Used(Haul.Boot),PryorsFieldGrid::Capacity),Paper);
    if (Raid.bKey) Line(Say(TEXT("With the key copy")),Sea);
    if (!Raid.Powered()) Line(Say(TEXT("No power for"))+TEXT(" ")+Clock(Raid.CutAt+PowerSeconds-Raid.Now),Haze);
    if (Raid.bUnitOff) Line(Say(TEXT("Central unit off")),Sea);
    if (Raid.MarkedUntil>Raid.Now) Line(Say(TEXT("You are marked for"))+TEXT(" ")+Clock(Raid.MarkedUntil-Raid.Now),Alarm);
    // What the box holds is only known once somebody is inside it.
    if (Raid.Shielded() && bHacking && Focus.Spot==ESpot::Box && Raid.Box.bAlarm) Line(Say(TEXT("With an alarm")),Alarm);
    bool bListed=false;
    for (int32 K=0;K<Kit::Count;++K)
    {
        if (!Raid.Listed(K) || !Haul.Has(PryorsFieldGrid::Terminal)) continue;
        if (!bListed) { Line(Say(TEXT("The terminal reads")),Sand); bListed=true; }
        for (int32 I=0;I<Kit::Rules[K].Places;++I)
        {
            if (!Raid.Has(K,I)) continue;
            const bool bPlace=K==Kit::Sensor || K==Kit::Camera;
            PryorsPrompt::Ink(P,Say(Devices[K])+(bPlace ? TEXT(" · ")+Say(FRaid::Place(K==Kit::Sensor ? ESpot::Sensor : ESpot::Camera,I)) : FString()),Edge,Row-3,18,Haze,Long);
            Row+=24;
        }
    }
    // A basic camera that is focusing: a ring on it closes until the photo.
    {
        using namespace PryorsNeighbourhoodPlan;
        FWatch List[MostWatches];
        const int32 Total=Watches(Raid.Kind,List);
        for (int32 I=0;I<Total;++I)
        {
            if (bBelow || Raid.Watched[I]<=0) continue;
            const FPoint& Eye=List[I].At;
            FVector2D At;
            if (!PC.ProjectWorldLocationToScreen(Frame.TransformPosition(FVector(Eye.X+(Eye.bAlongX ? Eye.Way*.17 : 0),Eye.Y+(Eye.bAlongX ? 0 : Eye.Way*.17),Eye.Z+.07)*100),At)) continue;
            At/=Scale;
            PryorsClean::Arc(P,At,15,19,0,1,Paint(0x060d18,.6f),Paint(0x060d18,.6f));
            PryorsClean::Arc(P,At,15,19,0,float(FMath::Min(1.,Raid.Watched[I]/FRaid::WatchSeconds)),Alarm,Alarm);
        }
    }
    PryorsPrompt::Ink(P,Say(TEXT("End the raid")),PryorsClean::Key(P,Edge,Row+7,1,PryorsKeys::Name(EPryorsAction::Leave))+9,Row+7,18,Haze,300);
    if (const FWarning* Last=Raid.Last(); Last && Raid.Now-Last->At<6)
    {
        // Under the compass, and above the hacking panel.
        const float Y=bHacking ? 132 : 187;
        PryorsNotice::Show(P,PryorsNotice::EKind::Danger,Say(Last->Text)+TEXT(" / ")+Say(Last->Where),W/2,Y);
    }
    if (bHacking)
    {
        const bool bBox=Focus.Spot==ESpot::Box;
        DrawHack(P,W,H,Dial,bBox ? FString(TEXT("Firewalls")) : FString(FRaid::Place(Focus.Spot,Focus.Index)),bBox ? FString::FromInt(Raid.Box.Firewalls) : FString());
        return;
    }
    if (!bFocus) return;
    const FVector At=Frame.TransformPosition(Focus.At*100);
    const FWay Quiet=Main(Focus),Loud=Extra(Focus);
    // While a key is held, only that action stays, with what is left of it.
    const auto Offer=[&](const FWay& Way,EPryorsAction Action,bool bOther,int32 Slot)
    {
        const bool bNow=Held>0 && bSecond==bOther;
        if (Way.How==EHow::None || (Held>0 && !bNow)) return;
        PryorsPrompt::Action(Board,PC,At,Way.How==EHow::Locked ? PryorsPrompt::Locked : PryorsKeys::Name(Action),Way.Verb,
            Way.How==EHow::Hold ? FMath::Max(.1f,Way.Seconds-(bNow ? Held : 0)) : 0,Held>0 ? 0 : Slot);
    };
    Offer(Quiet,EPryorsAction::Use,false,0);
    Offer(Loud,EPryorsAction::Reload,true,Quiet.How==EHow::None ? 0 : 1);
}
