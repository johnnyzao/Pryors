#include "PryorsPaperMap.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsCity.h"
#include "PryorsFieldGrid.h"
#include "PryorsInk.h"
#include "PryorsMaps.h"
#include "PryorsPortoSales.h"
#include "PryorsPortoItems.h"
#include "PryorsPortoLoot.h"
#include "PryorsPlayerState.h"
#include "PryorsRiver.h"
#include "PryorsRoles.h"
#include "Heists/PryorsHouse.h"
#include "Heists/Missions/HeistMissions.h"
#include "Heists/Events/HeistEvents.h"
#include "Engine/TargetPoint.h"
#include "EngineUtils.h"
#include "UObject/StrongObjectPtr.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#endif

namespace PryorsPaperMap
{
using PryorsHUDCanvas::FHUDShapes;
using PryorsHUDCanvas::FTeamOverlay;
using PryorsHUDCanvas::FObjective;
using PryorsType::EFace;
namespace
{
    constexpr double Width=2040,Height=1564;
    const TCHAR* const Filters[]={TEXT("All"),TEXT("Sites"),TEXT("Exits"),TEXT("Squares")};
    struct FSpot
    {
        FVector At;
        FString Name;
        int Icon;
        FString Action,Tool,Alarm;
        int Status=-1;
        double Angle=0;
        bool bCarriedKey=false;
        FSpot(FVector InAt,FString InName,int InIcon,FString InAction={},FString InTool={},FString InAlarm={},int InStatus=-1,double InAngle=0)
            :At(InAt),Name(MoveTemp(InName)),Icon(InIcon),Action(MoveTemp(InAction)),Tool(MoveTemp(InTool)),Alarm(MoveTemp(InAlarm)),Status(InStatus),Angle(InAngle){}
    };
    struct FSheet
    {
        FVector2D Centre{0,0},Down{0,0},Origin{0,0};
        double Zoom=1;
        int Filter=0;
        bool Held=false,Dragging=false,Expanded=true,Missions=false;
        FVector Goal=FVector::ZeroVector;
        TArray<FSpot> Spots;
        TMap<uint8,TWeakObjectPtr<ATargetPoint>> KeyLandmarks;
        double NextLandmarkScan=0;
        TStrongObjectPtr<UTexture2D> Chart,Streets,Icons,Grain;
        FSheet()
        {
            Chart.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/PaperMap/Chart.Chart")));
            Streets.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/PaperMap/Streets.Streets")));
            Icons.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/PaperMap/Icons.Icons")));
            Grain.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/PaperMap/Grain.Grain")));
        }
        void Limit()
        {
            Centre.X=FMath::Clamp(Centre.X,-Width/2,Width/2);
            Centre.Y=FMath::Clamp(Centre.Y,-Height/2,Height/2);
        }
    };
    using FOwner=TWeakObjectPtr<const APryorsPlayerController>;
    TMap<FOwner,TUniquePtr<FSheet>> Sheets;
    FSheet& Sheet(const APryorsPlayerController& PC)
    {
        auto& Value=Sheets.FindOrAdd(FOwner(&PC));
        if (!Value) Value=MakeUnique<FSheet>();
        return *Value;
    }
    FVector2D Metres(FVector At) { return {At.Y*.01,-At.X*.01}; }
    struct FView
    {
        double Scale,W,H,K;
        FVector2D Mid;
        FView(int X,int Y,double Zoom):Scale(FMath::Min(X/1600.,Y/900.)),W(X/Scale),H(Y/Scale),
            K(FMath::Min((W-60)/1840.,(H-115)/1550.)*Zoom),Mid(W*.5,H*.5+23){}
        FVector2D Project(const FSheet& S,FVector At) const { return Mid+(Metres(At)-S.Centre)*K; }
        FVector2D Local(FVector2D P) const { return (P-Mid)/K; }
        bool Inside(FVector2D P,double Margin=0) const
        {
            return P.X>=24+Margin && P.X<=W-24-Margin && P.Y>=76+Margin && P.Y<=H-30-Margin;
        }
        void Drag(FSheet& S,FVector2D Mouse) const
        {
            if (!S.Held) return;
            const auto Delta=Mouse-S.Down;
            if (Delta.SizeSquared()>16) S.Dragging=true;
            if (S.Dragging) { S.Centre=S.Origin-Delta/K; S.Limit(); }
        }
        int Hit(const FSheet& S,FVector2D Mouse) const
        {
            int Best=INDEX_NONE;
            double Distance=19;
            for (int I=S.Spots.Num()-1;I>=0;--I)
            {
                const auto Q=Project(S,S.Spots[I].At);
                const double D=(Mouse-Q).Size();
                if (Inside(Q,15) && D<Distance) { Best=I; Distance=D; }
            }
            return Best;
        }
    };

    struct FJob { int First,Last,Icon; const TCHAR *Name,*Action,*Tool,*Alarm; };
    const FJob Jobs[]={
        {0,5,0,TEXT("Small House"),TEXT("Safe · Lockpick"),nullptr,TEXT("Silent alarm possible")},
        {6,8,0,TEXT("Corner Store"),TEXT("Register · 3 s"),TEXT("Store key for the safe"),TEXT("Alarm 20 s after first pickup")},
        {9,10,7,TEXT("Gas Station"),TEXT("Workshop · Crowbar"),TEXT("Open in 4 s"),TEXT("Alarm 20 s after first pickup")},
        {11,14,10,TEXT("ATM"),TEXT("Cash · Crowbar for 25 s"),TEXT("Immediate alarm"),nullptr},
        {15,24,8,TEXT("Street crate"),TEXT("No tool needed"),nullptr,TEXT("No alarm")},
        {25,27,0,TEXT("Townhouse"),TEXT("Lockpick"),nullptr,TEXT("Alarm panel · 30 s")},
        {28,28,1,TEXT("Fabric Shop"),TEXT("Storeroom locker"),TEXT("Lockpick · 1.5 s"),TEXT("Alarm 20 s after first pickup")},
        {29,29,3,TEXT("Electronics Store"),TEXT("Display case · Crowbar"),TEXT("Server disables nearby cameras"),TEXT("Immediate alarm")},
        {30,30,6,TEXT("Pawn Shop"),TEXT("Display case · Crowbar"),TEXT("Gun cabinet · Pass or drill"),TEXT("Alarm 20 s after first pickup")},
        {31,31,9,TEXT("Hospital"),TEXT("Public reception"),TEXT("Restricted door · Medical pass"),TEXT("Pharmacy · Silent alarm in 15 s")},
        {32,32,4,TEXT("Jewelry Store"),TEXT("Four display cases · Crowbar"),TEXT("Safe · Drill for 60 s"),TEXT("Immediate siren")},
        {33,33,8,TEXT("Dock Warehouse"),TEXT("Check the dispatch"),TEXT("Container · Code or drill"),TEXT("Immediate alarm · Cameras")},
        {35,35,5,TEXT("Police Station"),TEXT("Entrance · Police pass"),TEXT("Armoury · Pass or drill"),TEXT("Immediate siren")},
        {36,36,2,TEXT("Bay Bank"),TEXT("Bank vault"),TEXT("Lockpicks and drill"),TEXT("Alarm in 30 or 90 s · Siren 15 s later")},
    };
    const FJob* VisibleJob(const APryorsHouse& House,bool Rob,bool Police)
    {
        const int Id=House.SiteId;
        const bool Reported=Police && Id>=31 && House.SiteStatus==2;
        if ((!Rob && !Reported) || House.SitePoint.IsZero() || House.SiteStatus>2) return nullptr;
        for (const auto& Job:Jobs) if (Id>=Job.First && Id<=Job.Last) return &Job;
        return nullptr;
    }
    // Keep an existing business on the sheet when its key leaves the pack.
    bool HasSiteKey(const TArray<FPryorsFieldItem>& Pack,int32 Site)
    {
        const int32 Kind=Site==31 ? BayHeists::MedicalPass :
            Site>=6 && Site<=8 ? BayHeists::ContainerAt(Site,2).RequiredItem : 0;
        return Kind && PryorsFieldGrid::Units(Pack,uint8(Kind))>0;
    }

    void CarriedLocks(const TArray<FPryorsFieldItem>& Pack,TFunctionRef<void(const PryorsPortoItems::FItem&)> Visit)
    {
        uint32 Seen=0;
        static_assert(PryorsPortoItems::KeyCount<=32);
        for (const auto& Entry:Pack)
        {
            if (!PryorsPortoItems::IsCredential(Entry.Kind)) continue;
            const uint32 Bit=1u<<(Entry.Kind-PryorsPortoItems::First);
            if (!(Seen & Bit)) Visit(*PryorsPortoItems::Find(Entry.Kind));
            Seen|=Bit;
        }
    }

    void CarriedLandmarks(const TArray<FPryorsFieldItem>& Pack,TFunctionRef<void(const PryorsPortoKeys::FKey&)> Visit)
    {
        for (const auto& Key:PryorsPortoKeys::Items)
            if (PryorsFieldGrid::Units(Pack,Key.Kind)>0) Visit(Key);
    }

#if WITH_DEV_AUTOMATION_TESTS
    IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPortoCarriedKeysTest,"Pryors.City.CarriedKeys",
        EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter)

    bool FPortoCarriedKeysTest::RunTest(const FString&)
    {
        constexpr int Sites[]={5,10,11,18,22,23};
        TArray<FPryorsFieldItem> Cargo;
        for (int32 Kind=PryorsPortoItems::Last;Kind>=PryorsPortoItems::First;--Kind)
        {
            for (int32 Copy=0;Copy<2;++Copy)
                Cargo.Add(FPryorsFieldItem{Cargo.Num()+1,uint8(Kind),uint8(Cargo.Num()),false});
            TSet<uint8> Seen;
            int32 Calls=0;
            CarriedLocks(Cargo,[&](const PryorsPortoItems::FItem& Item){ Seen.Add(Item.Kind); ++Calls; });
            if (!TestEqual(TEXT("One marker per key, none for clues"),Calls,FMath::Max(0,int32(PryorsPortoItems::C06)-Kind+1))
                || !TestEqual(TEXT("Unique destinations"),Seen.Num(),Calls)) return false;
        }
        for (int Combination=0;Combination<729;++Combination)
        {
            TArray<FPryorsFieldItem> Pack;
            TArray<int32> Expected,Actual;
            int Remaining=Combination;
            for (int I=0;I<6;++I,Remaining/=3)
            {
                if (Remaining%3) Expected.Add(Sites[I]);
                for (int Copy=0;Copy<Remaining%3;++Copy)
                    Pack.Add(FPryorsFieldItem{Pack.Num()+1,uint8(181+I),uint8(Pack.Num()),false});
            }
            CarriedLandmarks(Pack,[&](const PryorsPortoKeys::FKey& Key){ Actual.Add(Key.Site); });
            if (!TestTrue(TEXT("One destination per carried landmark"),Actual==Expected)) return false;
        }
        constexpr int Businesses[]={6,7,8,31};
        for (int Mask=0;Mask<16;++Mask)
        {
            TArray<FPryorsFieldItem> Pack;
            for (int I=0;I<4;++I)
                if (Mask & (1<<I)) Pack.Add(FPryorsFieldItem{I+1,uint8(102+I),uint8(I),false});
            for (int I=0;I<4;++I)
                if (!TestEqual(TEXT("Only matching sites"),HasSiteKey(Pack,Businesses[I]),bool(Mask & (1<<I)))) return false;
        }
        return true;
    }
#endif

    // Locations belong to the level. Never infer the contents of a reserve
    // from a replicated display, or hide a destination when a rival takes it.
    void KeyDestinations(FSheet& S,const APryorsPlayerController& PC,
        TFunctionRef<void(const FVector&,const TCHAR*,const TCHAR*)> Visit)
    {
        auto* World=PC.GetWorld();
        const auto& Pack=PC.SeizablePack();
        if (Pack.IsEmpty() || !PryorsMaps::IsTwin(World)) return;
        CarriedLocks(Pack,[&](const PryorsPortoItems::FItem& Item)
        {
            FVector At;
            if (UPryorsPortoLoot::Destination(World,Item.Kind,At)) Visit(At,Item.Destination,Item.Name);
        });
        CarriedLandmarks(Pack,[&](const PryorsPortoKeys::FKey& Key)
        {
            auto* Point=S.KeyLandmarks.FindRef(Key.Site).Get();
            if ((!Point || Point->GetWorld()!=World) && FPlatformTime::Seconds()>=S.NextLandmarkScan)
            {
                S.KeyLandmarks.Reset();
                S.NextLandmarkScan=FPlatformTime::Seconds()+1.;
                for (TActorIterator<ATargetPoint> It(World);It;++It)
                {
                    if (!It->ActorHasTag(TEXT("PortoLandmarkMission"))) continue;
                    for (const auto& Entry:PryorsPortoKeys::Items)
                        if (It->ActorHasTag(FName(*FString::Printf(TEXT("PortoMission%02d"),int32(Entry.Site)))))
                            S.KeyLandmarks.Add(Entry.Site,*It);
                }
                Point=S.KeyLandmarks.FindRef(Key.Site).Get();
            }
            if (Point && Point->GetWorld()==World) Visit(Point->GetActorLocation(),PryorsPortoFinds::Location(Key.Site),Key.Name);
        });
    }
    void Collect(FSheet& S,const APryorsCharacter& Player,const APryorsPlayerController& PC,
        const FTeamOverlay& Team,const FObjective& Target)
    {
        S.Spots.Reset();
        auto* World=Player.GetWorld();
        const auto* PS=Player.GetPlayerState<APryorsPlayerState>();
        const bool Police=PS && PS->Profile==PryorsCity::Police;
        const bool Rob=PryorsRoles::CanRob(Player);
        if (S.Filter<=1 || Police)
        {
            for (TActorIterator<APryorsHouse> It(World);It;++It)
            {
                if (const auto* Job=VisibleJob(**It,Rob && S.Filter<=1,Police))
                {
                    FString Name=PryorsText::Show(Job->Name);
                    if (Job->Last>Job->First) Name+=FString::Printf(TEXT(" %d"),It->SiteId-Job->First+1);
                    auto& Spot=S.Spots.Emplace_GetRef(It->SitePoint,Name,Job->Icon,Job->Action,Job->Tool ? Job->Tool : TEXT(""),
                        Job->Alarm ? Job->Alarm : TEXT(""),It->SiteStatus);
                    Spot.bCarriedKey=Rob && HasSiteKey(PC.SeizablePack(),It->SiteId);
                }
            }
            if (Rob && S.Filter<=1)
            {
                KeyDestinations(S,PC,[&](const FVector& At,const TCHAR* Place,const TCHAR* Name)
                {
                    S.Spots.Emplace_GetRef(At,Place,12,Name).bCarriedKey=true;
                });
                for (TActorIterator<APryorsPortoSale> Buyer(World);Buyer;++Buyer)
                {
                    S.Spots.Emplace(Buyer->GetActorLocation(),Buyer->bCargo ? TEXT("Special cargo") : TEXT("Sell loot"),
                        8,TEXT("Buyer"));
                }
            }
            if (Police && PC.ReportUntil>0) S.Spots.Emplace(PC.Report,TEXT("Alarm"),15);
            if (S.Filter<=1)
                for (int I=0;I<PryorsMaps::Counters(World);++I)
                {
                    S.Spots.Emplace(PryorsMaps::Shop(World,I).TransformPosition(PryorsCity::Market),TEXT("Tide House"),0);
                    S.Spots.Emplace(PryorsMaps::Quay(World,I).TransformPosition(PryorsCity::Exchange),TEXT("Dock · Sell"),8);
                }
        }
        if (S.Filter==0 || S.Filter==2)
            for (const auto& Gate:PryorsRiver::Gates)
                S.Spots.Emplace(Gate.Point(),TEXT("City exit"),11,TEXT(""),TEXT(""),TEXT(""),-1,Gate.Yaw+90.);
        if (S.Filter==3)
        {
            S.Spots.Emplace(FVector(-5200,-19850,0),TEXT("Praça da Ribeira"),12);
            S.Spots.Emplace(FVector(-14800,-51600,0),TEXT("Largo de São Domingos"),12);
            S.Spots.Emplace(FVector(31000,-54800,0),TEXT("Praça da Batalha"),12);
            S.Spots.Emplace(FVector(-5600,19650,0),TEXT("Largo Miguel Bombarda"),12);
            S.Spots.Emplace(FVector(-15600,53700,0),TEXT("Largo de Santa Marinha"),12);
            S.Spots.Emplace(FVector(25500,72700,0),TEXT("Largo Joaquim Magalhães"),12);
        }
        if (const auto* Events=AHeistEvents::Find(World))
        {
            FVector At;
            if (Events->Marker(At)) S.Spots.Emplace(At,Events->Summary(),15);
        }
        S.Goal=Target.Point;
        if (Target.bActive) S.Spots.Emplace(Target.Point,Target.Task,12,Target.Detail);
        for (const auto* Ally:Team.Allies)
            if (!Ally->Out()) S.Spots.Emplace(Ally->GetActorLocation(),TEXT("Team"),13,TEXT(""),TEXT(""),TEXT(""),-1,Ally->GetActorRotation().Yaw);
        for (const FVector& At:Team.MostWanted)
            S.Spots.Emplace(At,TEXT("Most wanted"),15);
        for (const auto& M:Team.Markers)
        {
            if (M.bOwn) S.Goal=M.Point;
            S.Spots.Emplace(M.Point,M.bOwn ? FString(TEXT("Marker")) : M.Author,14,M.bOwn ? TEXT("Click to clear") : TEXT(""));
        }
        if (!Player.Out()) S.Spots.Emplace(Player.GetActorLocation(),TEXT("You"),13,TEXT("Centre map"),TEXT(""),TEXT(""),-1,Player.GetActorRotation().Yaw);
    }
    void CentreOn(FSheet& S,FVector Point)
    {
        S.Centre=Metres(Point);
        S.Zoom=FMath::Max(S.Zoom,1.6);
        S.Limit();
    }
    constexpr double TabStep=108;
    double TabX(const FView& V,int I) { return V.W*.5+(I-1.5)*TabStep; }
    void MissionClick(APryorsPlayerController& PC,FVector2D P)
    {
        auto* Board=PC.FindComponentByClass<UHeistMissions>();
        if (!Board || P.X<50 || P.X>370) return;
        if (!Board->ActiveName().IsEmpty())
        {
            if (FMath::Abs(P.Y-415)<20) Board->CancelMission();
            return;
        }
        if (FMath::Abs(P.Y-114)<20) Board->NextOffers();
        for (int I=0;I<3;++I)
            if (!Board->Journal() && !Board->OfferName(I).IsEmpty() && FMath::Abs(P.Y-327-I*218)<20) Board->Choose(I);
    }
}

UTexture2D* MiniChart(const APryorsPlayerController& PC)
{
    return Sheet(PC).Chart.Get();
}

void MiniPaper(const FHUDShapes& B,const APryorsPlayerController& PC,float L,float T,float W,float H,float Opacity)
{
    if (auto* Grain=Sheet(PC).Grain.Get())
        B.HUD.DrawTexture(Grain,(L+1)*B.Scale,(T+1)*B.Scale,(W-2)*B.Scale,(H-2)*B.Scale,
            0,0,W/512,H/512,FLinearColor(1,1,1,.65f*Opacity));
    const auto Crease=PryorsInk::Ink.CopyWithNewOpacity(.05f*Opacity);
    for (float Fold:{.333f,.666f})
    {
        B.Box(L+W*Fold,T,1,H,Crease);
        B.Box(L+W*Fold+1,T,1,H,FLinearColor(1,1,1,.17f*Opacity));
    }
    B.Box(L,T+H*.5f,W,1,Crease);
}

void DrawMiniLocations(const FHUDShapes& B,const APryorsCharacter& Player,const APryorsPlayerController& PC,
    TFunctionRef<FVector2D(const FVector&)> Project,TFunctionRef<bool(const FVector2D&)> Inside,
    float Rotation,float Opacity)
{
    auto* Atlas=Sheet(PC).Icons.Get();
    if (!Atlas) return;
    const auto Black=PryorsInk::Ink.CopyWithNewOpacity(Opacity);
    const auto Bone=PryorsInk::Bone.CopyWithNewOpacity(Opacity);
    TArray<FVector2D,TInlineAllocator<24>> Occupied;
    Occupied.Add(Project(Player.GetActorLocation()));
    const auto Pin=[&](const FVector& At,int Icon,float Angle=0,bool CarriedKey=false)
    {
        const auto Q=Project(At);
        if (!Inside(Q)) return;
        for (const auto& P:Occupied) if ((Q-P).SizeSquared()<19*19) return;
        Occupied.Add(Q);
        const bool Exit=Icon==11;
        if (!Exit)
        {
            if (CarriedKey) B.Ring(Q.X,Q.Y,10,Black,1.5f);
            B.Shape(Q.X,Q.Y,9,false,Bone);
            B.Shape(Q.X,Q.Y,8,false,Black);
        }
        const float Size=Exit ? 16 : 12;
        B.HUD.DrawTexture(Atlas,(Q.X-Size*.5)*B.Scale,(Q.Y-Size*.5)*B.Scale,Size*B.Scale,Size*B.Scale,
            (Icon%4)*.25f,(Icon/4)*.25f,.25f,.25f,Exit ? Black : Bone,BLEND_Translucent,1,false,Angle,FVector2D(.5,.5));
    };
    auto* World=Player.GetWorld();
    if (PryorsMaps::IsTwin(World))
        for (const auto& Gate:PryorsRiver::Gates) Pin(Gate.Point(),11,Gate.Yaw+90.+Rotation);
    for (int I=0;I<PryorsMaps::Counters(World);++I)
    {
        Pin(PryorsMaps::Shop(World,I).TransformPosition(PryorsCity::Market),0);
        Pin(PryorsMaps::Quay(World,I).TransformPosition(PryorsCity::Exchange),8);
    }
    const auto* PS=Player.GetPlayerState<APryorsPlayerState>();
    const bool Police=PS && PS->Profile==PryorsCity::Police;
    if (Police && PC.ReportUntil>0) Pin(PC.Report,15);
    const bool Rob=PryorsRoles::CanRob(Player);
    if (!Rob && !Police) return;
    const bool PortoKeys=Rob && PryorsMaps::IsTwin(World);
    if (PortoKeys) KeyDestinations(Sheet(PC),PC,[&](const FVector& At,const TCHAR*,const TCHAR*){ Pin(At,12,0,true); });
    for (TActorIterator<APryorsHouse> It(World);It;++It)
        if (const auto* Job=VisibleJob(**It,Rob,Police)) Pin(It->SitePoint,Job->Icon,0,PortoKeys && HasSiteKey(PC.SeizablePack(),It->SiteId));
}

FVector2D Probe(int32 W,int32 H,double U,double V)
{
    const FView View(W,H,1);
    return (View.Mid+FVector2D((U-.5)*Width,(V-.5)*Height)*View.K)*View.Scale;
}
void Reset(const APryorsPlayerController& PC)
{
    for (auto It=Sheets.CreateIterator();It;++It)
        if (!It.Key().IsValid() || It.Key().Get()==&PC) It.RemoveCurrent();
}
void Input(APryorsPlayerController& PC,APryorsCharacter& Player,FKey Key,EInputEvent Event,bool Ping)
{
    const bool Left=Key==EKeys::LeftMouseButton;
    if (!Left && !Ping && Key!=EKeys::RightMouseButton && Key!=EKeys::MouseScrollUp && Key!=EKeys::MouseScrollDown) return;
    auto& S=Sheet(PC);
    int W=0,H=0;
    float X=0,Y=0;
    PC.GetViewportSize(W,H);
    if (!W || !H || !PC.GetMousePosition(X,Y)) { S.Held=false; return; }
    const FView V(W,H,S.Zoom);
    const FVector2D P=FVector2D(X,Y)/V.Scale;
    if (Left && Event==IE_Released)
    {
        if (!S.Held) return;
        V.Drag(S,P);
        S.Held=false;
        if (S.Dragging) { S.Dragging=false; return; }
    }
    else if (Event==IE_Pressed || Event==IE_DoubleClick)
    {
        if (Left && P.Y<76)
        {
            if (P.X<200) S.Missions=!S.Missions;
            else for (int I=0;I<4;++I)
                if (FMath::Abs(P.X-TabX(V,I))<TabStep*.5) S.Filter=I;
            return;
        }
        if (S.Missions && P.X<388)
        {
            if (Left) MissionClick(PC,P);
            return;
        }
        if (Key==EKeys::RightMouseButton && !Ping)
        {
            for (const auto& M:PryorsPings::Active(Player)) if (M.bOwn) PryorsPings::Mark(Player,M.Point);
            return;
        }
        const bool Tools=Left && P.X>V.W-98 && P.Y>V.H-196;
        if (Tools && FMath::Abs(P.Y-V.H+114)<24) { CentreOn(S,Player.GetActorLocation()); return; }
        if (Tools || Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown)
        {
            const double New=FMath::Clamp(S.Zoom*((Tools ? P.Y<V.H-114 : Key==EKeys::MouseScrollUp) ? 1.3 : 1./1.3),.7,5.);
            if (!Tools) S.Centre+=V.Local(P)*(1.-S.Zoom/New);
            S.Zoom=New;
            S.Limit();
            S.Held=false;
            return;
        }
        if (Left && P.X<365 && P.Y>V.H-162)
        {
            if (P.Y<V.H-115) S.Expanded=!S.Expanded;
            else if (S.Expanded) CentreOn(S,S.Goal);
            return;
        }
        if (Left)
        {
            S.Down=P; S.Origin=S.Centre; S.Held=V.Inside(P); S.Dragging=false;
            return;
        }
        if (!Ping) return;
    }
    else return;
    if (!V.Inside(P)) return;
    const int Index=V.Hit(S,P);
    if (Index!=INDEX_NONE)
    {
        const auto& Spot=S.Spots[Index];
        if (Spot.Icon==13 && Spot.At.Equals(Player.GetActorLocation(),1.)) CentreOn(S,Spot.At);
        else PryorsPings::Mark(Player,Spot.At);
        return;
    }
    const FVector2D At=S.Centre+V.Local(P);
    if (FMath::Abs(At.X)<=Width*.5 && FMath::Abs(At.Y)<=Height*.5)
        PryorsPings::Mark(Player,FVector(-At.Y*100,At.X*100,0));
}
void Draw(const FHUDShapes& B,const APryorsCharacter& Player,APryorsPlayerController& PC,
    const FObjective& Target,const FTeamOverlay& Team)
{
    auto& S=Sheet(PC);
    const FView V(B.Canvas.SizeX,B.Canvas.SizeY,S.Zoom);
    const float W=V.W,H=V.H,D=B.Scale;
    const auto Black=PryorsInk::Ink,Bone=PryorsInk::Bone;
    float MX=0,MY=0;
    const auto Mouse=PC.GetMousePosition(MX,MY) ? FVector2D(MX/D,MY/D) : FVector2D(-1,-1);
    if (Mouse.X>=0) V.Drag(S,Mouse);
    Collect(S,Player,PC,Team,Target);
    const auto Text=[&](const FString& T,float X,float Y,float Size,FLinearColor C,float Limit,int Align=0,EFace Face=EFace::Label)
    {
        B.DrawLabel(T,X,Y,Size,C,Limit,Align,Face,0);
    };
    const auto Brush=[&](float X,float Y,float Size)
    {
        if (auto* Stamp=PryorsInk::Texture(PryorsInk::EMark::Brush))
            B.HUD.DrawTexture(Stamp,(X-Size*.5f)*D,(Y-19)*D,Size*D,38*D,0,0,1,1,Black);
        else B.Box(X-Size*.5f,Y-19,Size,38,Black);
    };
    const auto Symbol=[&](int Id,float X,float Y,float Size,FLinearColor C,float Angle=0)
    {
        if (S.Icons.IsValid()) B.HUD.DrawTexture(S.Icons.Get(),(X-Size*.5f)*D,(Y-Size*.5f)*D,Size*D,Size*D,
            (Id%4)*.25f,(Id/4)*.25f,.25f,.25f,C,BLEND_Translucent,1,false,Angle,FVector2D(.5,.5));
    };
    B.Box(0,0,W,H,Black.CopyWithNewOpacity(.45f));
    B.Box(24,22,W-48,H-44,Bone);
    const FVector2D Start=V.Mid-(S.Centre+FVector2D(Width*.5,Height*.5))*V.K;
    const double CW=Width*V.K,CH=Height*V.K;
    const double L=FMath::Max(24.,Start.X),T=FMath::Max(76.,Start.Y);
    const double R=FMath::Min(V.W-24,Start.X+CW),Bottom=FMath::Min(V.H-30,Start.Y+CH);
    const auto Layer=[&](UTexture2D* Tex)
    {
        if (Tex && R>L && Bottom>T)
            B.HUD.DrawTexture(Tex,L*D,T*D,(R-L)*D,(Bottom-T)*D,(L-Start.X)/CW,(T-Start.Y)/CH,(R-L)/CW,(Bottom-T)/CH);
    };
    Layer(S.Chart.Get());
    if (V.K>.65) Layer(S.Streets.Get());
    if (S.Grain.IsValid()) B.HUD.DrawTexture(S.Grain.Get(),24*D,22*D,(W-48)*D,(H-44)*D,0,0,(W-48)/512,(H-44)/512,FLinearColor(1,1,1,.65f));
    for (float Fold:{.333f,.666f})
    {
        B.Box(W*Fold-5,22,6,H-44,Black.CopyWithNewOpacity(.027f));
        B.Box(W*Fold,22,1,H-44,Black.CopyWithNewOpacity(.05f));
        B.Box(W*Fold+1,22,2,H-44,FLinearColor(1,1,1,.17f));
    }
    B.Box(24,H*.5f,W-48,2,Black.CopyWithNewOpacity(.045f));
    const auto Label=[&](double X,double Y,const TCHAR* Name)
    {
        const auto Q=Start+FVector2D(CW*X,CH*Y);
        if (!V.Inside(Q,65)) return;
        for (int I:{-2,2}) for (int J:{-2,2}) Text(Name,Q.X+I,Q.Y+J,35,Bone,150,1,EFace::Name);
        Text(Name,Q.X,Q.Y,35,Black,150,1,EFace::Name);
    };
    if (V.K<=.65) { Label(.33,.30,TEXT("Ribeira")); Label(.66,.55,TEXT("Gaia")); }
    const auto Bridge=Start+FVector2D(CW*.5,CH*.5);
    const bool OnBridge=S.Spots.ContainsByPredicate([&](const FSpot& Spot)
    {
        const auto Delta=V.Project(S,Spot.At)-Bridge;
        return FMath::Abs(Delta.X)<65 && FMath::Abs(Delta.Y+19)<30;
    });
    if (V.Inside(Bridge,60)) Text(TEXT("Ponte Luís I"),Bridge.X,Bridge.Y-(OnBridge ? 51 : 19),17,Black,110,1);
    const auto River=Start+FVector2D(CW*.5,CH*.27);
    if (V.Inside(River,45))
    {
        const FString Name=FString(TEXT("Douro")).ToUpper();
        for (int I=0;I<Name.Len();++I) Text(Name.Mid(I,1),River.X,River.Y+17*(I-2),14,Black,18,1);
    }
    const int Hover=S.Dragging || (S.Missions && Mouse.X<388) ? INDEX_NONE : V.Hit(S,Mouse);
    const FSpot* Own=nullptr;
    // Draw the hovered site last so a close neighbour cannot obscure it.
    for (int Pass=0;Pass<S.Spots.Num()+(Hover!=INDEX_NONE ? 1 : 0);++Pass)
    {
        if (Pass==Hover) continue;
        const int I=Pass<S.Spots.Num() ? Pass : Hover;
        const auto& A=S.Spots[I];
        if (A.Icon==14 && !A.Action.IsEmpty()) Own=&A;
        const auto Q=V.Project(S,A.At);
        if (!V.Inside(Q,15)) continue;
        const float X=Q.X,Y=Q.Y;
        float Radius=Hover==I ? 20 : 16;
        if (Hover!=I && A.Icon<11)
        {
            for (const auto& Other:S.Spots)
            {
                if (&Other==&A || Other.Icon>=11) continue;
                const double Gap=FVector::Dist2D(A.At,Other.At)*V.K*.01;
                Radius=FMath::Min(Radius,float(FMath::Max(7.,Gap*.5-1.6)));
            }
        }
        if (A.Icon==11) { Symbol(11,X,Y,Radius*1.6f,Black,A.Angle); continue; }
        const bool Light=A.Icon>=13;
        const auto Tint=A.Status==2 || A.Icon==15 ? PryorsInk::Danger : A.Status==1 ? PryorsInk::Steel : Black;
        if (A.Icon==13 || A.Icon==15)
        {
            const float Phase=FMath::Frac(Player.GetWorld()->GetTimeSeconds()*.7f);
            B.Ring(X,Y,Radius+Phase*12,Tint.CopyWithNewOpacity(1-Phase),1.6f);
        }
        if (A.bCarriedKey) B.Ring(X,Y,Radius+3,Black,1.6f);
        B.Shape(X,Y,Radius+1.6f,false,Light ? Tint : Bone);
        B.Shape(X,Y,Radius,false,Light ? Bone : Tint);
        Symbol(A.Icon,X,Y,Radius*1.25f,Light ? Tint : Bone,A.Angle);
    }
    for (int I=0;I<4;++I)
    {
        const float X=TabX(V,I);
        if (I==S.Filter) Brush(X,50,100);
        Text(Filters[I],X,50,20,I==S.Filter ? Bone : Black,90,1);
    }
    if (S.Missions) Brush(110,50,135);
    Text(TEXT("Missions"),110,50,20,S.Missions ? Bone : Black,125,1);
    Text(TEXT("N"),W-62,46,16,Black,30,1);
    Symbol(13,W-62,69,21,Black,-90);
    Text(TEXT("+"),W-62,H-164,28,Black,38,1);
    B.Ring(W-62,H-114,8,Black,2);
    B.Shape(W-62,H-114,4,false,Black);
    Text(TEXT("−"),W-62,H-64,28,Black,38,1);
    const int Metre=S.Zoom<1.6 ? 250 : S.Zoom<3 ? 100 : 50;
    const float Bar=Metre*V.K;
    B.Box(W-115-Bar,H-48,Bar,2,Black);
    Text(FString::Printf(TEXT("%d m"),Metre),W-115-Bar*.5f,H-62,15,Black,95,1);
    const FVector Here=Player.GetActorLocation();
    const auto Distance=[&](FVector At){return FString::Printf(TEXT("%.0f m"),FVector::Dist2D(Here,At)*.01);};
    if (!S.Missions)
    {
        B.Box(39,H-161,326,S.Expanded ? 128 : 47,Bone.CopyWithNewOpacity(.91f));
        Text(PryorsText::Show(TEXT("Objectives"))+(S.Expanded ? TEXT(" −") : TEXT(" +")),53,H-139,31,Black,285,0,EFace::Name);
        if (S.Expanded)
        {
            Text(Own ? Own->Name : Target.Task,53,H-100,22,Black,302);
            Text(Distance(S.Goal),53,H-68,18,Black,290);
        }
    }
    if (Hover!=INDEX_NONE && V.Inside(Mouse) && !(Mouse.X<365 && Mouse.Y>H-162))
    {
        const auto& A=S.Spots[Hover];
        TArray<FString,TInlineAllocator<4>> Lines;
        const TCHAR* Status[]={TEXT("Ready"),TEXT("Robbed"),TEXT("Alarm")};
        if (A.Status>=0 && A.Status<3) Lines.Add(Status[A.Status]);
        for (const auto* Line:{&A.Action,&A.Tool,&A.Alarm}) if (!Line->IsEmpty()) Lines.Add(*Line);
        const float HeightTip=54+Lines.Num()*23;
        const float X=FMath::Clamp(float(Mouse.X+22<W-400 ? Mouse.X+22 : Mouse.X-390),30.f,W-400);
        const float Y=FMath::Clamp(float(Mouse.Y-HeightTip-22),80.f,H-HeightTip-30);
        B.Box(X,Y,368,HeightTip,Black);
        Text(PryorsText::Show(A.Name)+TEXT(" · ")+Distance(A.At),X+14,Y+22,21,Bone,340);
        if (Lines.Num()) B.Box(X+14,Y+41,340,1,PryorsInk::Steel);
        for (int I=0;I<Lines.Num();++I) Text(Lines[I],X+14,Y+59+I*23,16,Bone,340,0,EFace::Text);
    }
    if (S.Missions)
    {
        B.Box(34,80,354,745,Black);
        const auto* Board=PC.FindComponentByClass<UHeistMissions>();
        const auto Paragraph=[&](const FString& Message,int Y)
        {
            TArray<FString> Words;
            PryorsText::Show(Message).ParseIntoArrayWS(Words);
            FString Row;
            for (const auto& Word:Words)
            {
                if (Row.Len()+Word.Len()>36) { Text(Row,53,Y,16,Bone,315,0,EFace::Text); Row.Reset(); Y+=20; }
                if (!Row.IsEmpty()) Row+=TEXT(" ");
                Row+=Word;
            }
            Text(Row,53,Y,16,Bone,315,0,EFace::Text);
        };
        const auto Button=[&](const TCHAR* Caption,int Y)
        {
            B.Box(50,Y-19,320,38,Bone);
            Text(Caption,210,Y,18,Black,300,1);
        };
        if (Board && !Board->ActiveName().IsEmpty())
        {
            Text(Board->ActiveName(),53,115,26,Bone,315,0,EFace::Name);
            Paragraph(Board->ProgressText(),157);
            Paragraph(Board->CancelHint(),345);
            Button(TEXT("Cancel mission"),415);
        }
        else if (Board)
        {
            Button(TEXT("More missions"),114);
            Paragraph(Board->ProgressText(),150);
            for (int I=0;I<3;++I)
            {
                const auto Name=Board->OfferName(I);
                const int Y=198+I*218;
                Text(Name.IsEmpty() ? FString(TEXT("No mission available")) : Name,53,Y,23,Bone,315,0,EFace::Name);
                if (Name.IsEmpty()) continue;
                Paragraph(Board->OfferDetail(I),Y+29);
                if (!Board->Journal()) Button(TEXT("Accept mission"),Y+129);
            }
        }
    }
}
}
