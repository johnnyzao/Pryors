#include "PryorsHUD.h"
#include "PryorsPaperMap.h"
#include "PryorsArena.h"
#include "PryorsBout.h"
#include "PryorsDumpster.h"
#include "PryorsSettings.h"
#include "PryorsOrbit.h"
#include "PryorsPrompt.h"
#include "PryorsLootMarkers.h"
#include "PryorsMaps.h"
#include "PryorsPort.h"
#include "PryorsGuild.h"
#include "Misc/ScopeExit.h"
#include "PryorsHomeMode.h"
#include "PryorsLobbyMode.h"
#include "PryorsInk.h"
#include "PryorsFleetHeight.h"
#include "PryorsText.h"
#include "Engine/Texture2D.h"
#include "UObject/StrongObjectPtr.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsDamageNet.h"
#endif
#include "PryorsCaldera.h"
#include "PryorsCity.h"
#include "PryorsBay.h"
#include "PryorsTrade.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsCombatKits.h"
#include "PryorsFieldCache.h"
#include "Heists/PryorsRecords.h"
#include "PryorsLootGesture.h"
#include "PryorsLootReveal.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsPortoJ1.h"
#include "PryorsPurpleJeweller.h"
#include "PryorsMarket.h"
#include "Heists/PryorsJewellerDisplay.h"
#include "PryorsFieldGrid.h"
#include "Heists/HeistCatalog.h"
#include "PryorsRoles.h"
#include "PryorsBlock.h"
#include "PryorsAlpha.h"
#include "PryorsPracticeCargo.h"
#include "PryorsPortoSales.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsCar.h"
#include "PryorsConnection.h"
#include "PryorsAdminMenu.h"
#include "PryorsHUDViews.h"
#include "PryorsCrosshair.h"
#include "PryorsFpsRules.h"
#include "PryorsPings.h"
#include "PryorsNametags.h"
#include "PryorsShot.h"
#include "PryorsContact.h"
#include "PryorsShoulderCover.h"
#include "PryorsStore.h"
#include "PryorsTurntable.h"
#include "PryorsHUDPen.h"
#include "PryorsNametags.h"
#include "PryorsKillFeed.h"
#include "PryorsDownRules.h"
#include "PryorsKeys.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"

namespace
{
    using namespace PryorsHUDCanvas;


    // Only the local player has a crosshair, so one state per process is enough.
    struct FCrosshairState
    {
        float Move=0;
        bool bAlly=false;
        double NextLook=0;
    };

    void DrawCrosshair(UCanvas& Canvas,const APlayerController& PC,const APryorsCharacter& P,float MoveSpread,double ShotAge)
    {
        static FCrosshairState State;
        const PryorsCrosshair::FStyle& Style=PryorsCrosshair::Current();
        UWorld* World=P.GetWorld();
        const double Now=World->GetTimeSeconds();
        const float Pixel=FMath::Min(Canvas.SizeX/1920.f,Canvas.SizeY/1080.f);
        const float Dot=FMath::Min(Canvas.SizeX/1152.f,Canvas.SizeY/684.f);

        // The same spread the server applies to the shot, projected with the current field of view.
        const double Spread=MoveSpread;
        const float Fov=PC.PlayerCameraManager ? PC.PlayerCameraManager->GetFOVAngle() : 94.f;
        const float Target=float(Spread/FMath::Tan(FMath::DegreesToRadians(Fov*.5f))*Canvas.SizeX*.5/FMath::Max(.01f,Pixel));
        State.Move=FMath::FInterpTo(State.Move,Target,World->GetDeltaSeconds(),18.f);

        if (!Style.bAllyWarning) State.bAlly=false;
        else if (Now>=State.NextLook || Now<State.NextLook-1.)
        {
            State.NextLook=Now+.08;
            FVector Eye;
            FRotator Look;
            PC.GetPlayerViewPoint(Eye,Look);
            FHitResult Hit;
            uint8 Kind=0;
            uint64 Address=0;
            PryorsShot::Resolve(World,Eye,Eye+Look.Vector()*20000.,FCollisionQueryParams(SCENE_QUERY_STAT(PryorsCrosshair),false,&P),Hit,Kind,Address);
            const auto* Other=Cast<APryorsCharacter>(Hit.GetActor());
            State.bAlly=Other && PryorsPings::AreAllies(P,*Other);
        }

        TArray<PryorsCrosshair::FVertex> Points;
        if (State.bAlly) PryorsCrosshair::BuildWarning(Pixel,Points);
        else if (P.ScopeView()) return;
        else PryorsCrosshair::Build(Style,Pixel,Dot,PryorsCrosshair::Opening(Style,State.Move,
            Style.Motion==PryorsCrosshair::EMotion::Dynamic ? -1. : ShotAge),Points);
        if (Points.Num()<3) return;
        const FVector2f Centre(Canvas.SizeX*.5f,Canvas.SizeY*.5f);
        FCanvasTriangleItem Item(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture);
        Item.TriangleList.SetNum(Points.Num()/3);
        Item.BlendMode=SE_BLEND_Translucent;
        for (int32 I=0;I<Item.TriangleList.Num();++I)
        {
            FCanvasUVTri& Tri=Item.TriangleList[I];
            const PryorsCrosshair::FVertex* V=&Points[I*3];
            Tri.V0_Pos=FVector2D(Centre+V[0].At);
            Tri.V1_Pos=FVector2D(Centre+V[1].At);
            Tri.V2_Pos=FVector2D(Centre+V[2].At);
            Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
            Tri.V0_Color=V[0].Color;
            Tri.V1_Color=V[1].Color;
            Tri.V2_Color=V[2].Color;
        }
        Canvas.DrawItem(Item);
    }

    UTexture2D* SupplyIcon(int32 Id)
    {
        static TStrongObjectPtr<UTexture2D> Icons[PryorsTrade::Monstro+1];
        if (!PryorsTrade::Valid(Id) && !PryorsTrade::FieldSupply(Id)) return nullptr;
        if (!Icons[Id].IsValid())
            Icons[Id].Reset(LoadObject<UTexture2D>(nullptr,
                Id>=PryorsTrade::Harbor && Id<=PryorsTrade::Riverside ? TEXT("/Game/Pryors/Equipment/Vest/T_Vest.T_Vest") :
                Id==PryorsTrade::Pills ? TEXT("/Game/Pryors/Equipment/Pills/Icons2D/T_Supply_Painkillers.T_Supply_Painkillers") :
                Id==PryorsTrade::MedicKit ? TEXT("/Game/Pryors/Equipment/MedicKit/Icons2D/V3Adaptive/T_Supply_MedicKit.T_Supply_MedicKit") :
                Id==PryorsTrade::Plate ? TEXT("/Game/Pryors/Equipment/ArmorPlate/V3Adaptive/T_Field_19.T_Field_19") :
                Id==PryorsTrade::RepairKit ? TEXT("/Game/Pryors/Equipment/RepairKit/HD/T_Field_13.T_Field_13") :
                *FString::Printf(TEXT("/Game/Pryors/Art/HUD/Inventory/T_Field_%d.T_Field_%d"),Id,Id)));
        return Icons[Id].Get();
    }

    // The AWX's scope: a round glass over a dark mask, with its own reticle. The rest of the HUD draws on top.
    void DrawScope(UCanvas& Canvas,float Blend)
    {
        const FVector2D Centre(Canvas.SizeX*.5,Canvas.SizeY*.5);
        const double R=Canvas.SizeY*.465,Far=Centre.Size()+4.,Px=FMath::Max(1.,Canvas.SizeY/1080.);
        const FLinearColor Mask(.0035f,.005f,.008f,1.f),Clear=Mask.CopyWithNewOpacity(0.f);
        FCanvasTriangleItem Glass(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture);
        Glass.TriangleList.Reset();
        Glass.BlendMode=SE_BLEND_Translucent;
        const auto Tri=[&](const FVector2D& A,const FVector2D& B,const FVector2D& C,const FLinearColor& CA,const FLinearColor& CB,const FLinearColor& CC)
        {
            FCanvasUVTri& T=Glass.TriangleList.AddDefaulted_GetRef();
            T.V0_Pos=A; T.V1_Pos=B; T.V2_Pos=C;
            T.V0_UV=T.V1_UV=T.V2_UV=FVector2D::ZeroVector;
            T.V0_Color=CA; T.V1_Color=CB; T.V2_Color=CC;
        };
        constexpr int32 Sides=128;
        const auto Ring=[&](double Near,double Out,const FLinearColor& In,const FLinearColor& Edge)
        {
            for (int32 I=0;I<Sides;++I)
            {
                const double A=2.*UE_DOUBLE_PI*I/Sides,B=2.*UE_DOUBLE_PI*(I+1)/Sides;
                const FVector2D U(FMath::Cos(A),FMath::Sin(A)),V(FMath::Cos(B),FMath::Sin(B));
                Tri(Centre+U*Near,Centre+U*Out,Centre+V*Out,In,Edge,Edge);
                Tri(Centre+U*Near,Centre+V*Out,Centre+V*Near,In,Edge,In);
            }
        };
        // The glass clears as the eye settles, which covers the cut from the shoulder.
        const float Dark=FMath::Square(1.f-FMath::Clamp(Blend*1.5f,0.f,1.f));
        if (Dark>.002f) Ring(0.,R,Mask.CopyWithNewOpacity(Dark),Mask.CopyWithNewOpacity(Dark));
        Ring(R*.80,R*.97,Clear,Mask.CopyWithNewOpacity(.55f));
        Ring(R*.97,R,Mask.CopyWithNewOpacity(.55f),Mask);
        Ring(R,Far,Mask,Mask);
        const auto Bar=[&](double X0,double Y0,double X1,double Y1,const FLinearColor& Color)
        {
            const FVector2D A=Centre+FVector2D(X0,Y0),B=Centre+FVector2D(X1,Y1);
            Tri(A,FVector2D(B.X,A.Y),B,Color,Color,Color);
            Tri(A,B,FVector2D(A.X,B.Y),Color,Color,Color);
        };
        // Dark lines with a pale edge, to read over the sand and in the shade. The middle stays open around the dot.
        const FLinearColor Line(.004f,.007f,.012f,.95f),Halo(.94f,.96f,1.f,.22f);
        for (const bool bEdge : {true,false})
        {
            const double G=bEdge ? Px : 0.;
            const FLinearColor& Color=bEdge ? Halo : Line;
            const double Thin=.75*Px+G,Post=2.5*Px+G,Gap=11.*Px-G,Knee=R*.52,End=R*.985;
            const double Tick=R*.1;
            for (const int32 Sign : {-1,1})
            {
                const auto Across=[&](double From,double To,double Half) { Bar(Sign>0 ? From : -To,-Half,Sign>0 ? To : -From,Half,Color); };
                const auto Down=[&](double From,double To,double Half) { Bar(-Half,Sign>0 ? From : -To,Half,Sign>0 ? To : -From,Color); };
                Across(Gap,Knee,Thin);
                Across(Knee-G,End,Post);
                // No post above, and the line stops short of the compass.
                Down(Gap,Sign>0 ? Knee : R*.8,Thin);
                if (Sign>0) Down(Knee-G,End,Post);
                for (int32 I=1;I<=4;++I)
                {
                    const double At=Sign*Tick*I,Half=(I==2 || I==4 ? 7. : 4.)*Px+G;
                    Bar(At-Thin,-Half,At+Thin,Half,Color);
                    Bar(-Half,At-Thin,Half,At+Thin,Color);
                }
            }
            const double Dot=2.*Px+G;
            Bar(-Dot,-Dot,Dot,Dot,bEdge ? FLinearColor(.004f,.007f,.012f,.8f) : FLinearColor(1.f,.11f,.05f));
        }
        Canvas.DrawItem(Glass);
    }

    void DrawDamageFeedback(UCanvas& Canvas,float Scale,double Age)
    {
        constexpr float Duration=.65f;
        if (Age<0 || Age>=Duration) return;

        const float W=Canvas.SizeX,H=Canvas.SizeY;
        const float Inset=48.f*Scale;
        const FVector2D Edge[]={{0,0},{W,0},{W,H},{0,H}};
        const FVector2D Inner[]={{Inset,Inset},{W-Inset,Inset},{W-Inset,H-Inset},{Inset,H-Inset}};
        const float Fade=1.f-FMath::SmoothStep(.14f,Duration,float(Age));
        const auto Tint=Alarm.CopyWithNewOpacity(.94f*Fade);
        const auto Clear=Tint.CopyWithNewOpacity(0.f);

        FCanvasTriangleItem Frame(Edge[0],Edge[1],Inner[0],GWhiteTexture);
        Frame.BlendMode=SE_BLEND_Translucent;
        Frame.TriangleList.Reset(8);
        const auto AddTriangle=[&](FVector2D A,FVector2D B,FVector2D C,FLinearColor AtB)
        {
            auto& Tri=Frame.TriangleList.AddDefaulted_GetRef();
            Tri.V0_Pos=A; Tri.V1_Pos=B; Tri.V2_Pos=C;
            Tri.V0_UV=Tri.V1_UV=Tri.V2_UV=FVector2D::ZeroVector;
            Tri.V0_Color=Tint; Tri.V1_Color=AtB; Tri.V2_Color=Clear;
        };
        for (int32 I=0;I<4;++I)
        {
            const int32 Next=(I+1)%4;
            AddTriangle(Edge[I],Edge[Next],Inner[Next],Tint);
            AddTriangle(Edge[I],Inner[Next],Inner[I],Clear);
        }
        Canvas.DrawItem(Frame);
    }
}

void APryorsHUD::BeginPlay()
{
    Super::BeginPlay();
    HitPoints=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/HitPoints.HitPoints"));
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    const bool bCityChart=State && State->bCity && !State->Block;
    Chart=LoadObject<UTexture2D>(nullptr,bCityChart ?
        PryorsMaps::Chart(GetWorld()).Texture : TEXT("/Game/Pryors/Art/HUD/DefaultChart.DefaultChart"));
    if (bCityChart) MiniChart=LoadObject<UTexture2D>(nullptr,PryorsMaps::Chart(GetWorld()).Mini);
    if (!MiniChart) MiniChart=Chart;
    MapIcons=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Pryors/Art/HUD/MapIcons.MapIcons"));
}

struct FPryorsSocialCanvas
{
    const PryorsHUDCanvas::FHUDShapes& B;
    APlayerController& PC;
    const APryorsGameState& GS;
    float W,H;
};

void UPryorsGuild::DrawSocial(const FPryorsSocialCanvas& View)
{
    using namespace PryorsHUDCanvas;
    const auto& B=View.B;
    auto& PC=View.PC;
    const float X=View.W-335,Y=View.H*.5f-150;
    if (AlertUntil>FPlatformTime::Seconds() && !Notice.IsEmpty())
    {
        // It waits for what the match has to say in the same place.
        const auto* User=Cast<APryorsPlayerController>(&PC);
        if (!User || PryorsPrompt::Refused(*User) || PC.GetWorld()->GetTimeSeconds()>=User->MessageUntil)
            PryorsPrompt::Event(B,Notice,bAlertDanger ? PryorsNotice::EKind::Danger : PryorsNotice::EKind::Info);
    }
    if (!Registered() || !PryorsKeys::Down(&PC,EPryorsAction::Scores)) return;
    struct FRow { FString Id,Name; int32 Kind; };
    TArray<FRow> Rows;
    for (const auto& I:State.Incoming) Rows.Add({I.Id,I.Name,1});
    for (const auto& I:State.Invites) Rows.Add({I.Squad,I.From,2});
    for (const APlayerState* Entry:View.GS.PlayerArray)
        if (const auto* Other=Cast<APryorsPlayerState>(Entry); Other && !Other->IsABot() &&
            !Other->SocialPlayerId.IsEmpty() && Other->SocialPlayerId!=PlayerId)
            Rows.Add({Other->SocialPlayerId,Other->SocialName,0});
    if (Rows.IsEmpty()) return;
    int32 Index=Rows.IndexOfByPredicate([this](const FRow& Row){return Row.Id==Selected;});
    const bool Lost=Index<0 && !Selected.IsEmpty();
    if (Index<0) Index=0;
    if (PC.WasInputKeyJustPressed(EKeys::Down)) Index=(Index+1)%Rows.Num();
    if (PC.WasInputKeyJustPressed(EKeys::Up)) Index=(Index+Rows.Num()-1)%Rows.Num();
    const auto Row=Rows[Index];
    Selected=Row.Id;
    B.Panel(X,Y,312,300,Night.CopyWithNewOpacity(.97f),12);
    B.Say(TEXT("Players and invitations"),X+18,Y+26,20,Sand,276);
    const int32 Start=FMath::Clamp(Index-3,0,FMath::Max(0,Rows.Num()-6));
    for (int32 J=Start;J<FMath::Min(Start+6,Rows.Num());++J)
    {
        const float Top=Y+48+(J-Start)*29;
        if (J==Index) B.Panel(X+10,Top,292,28,Sand.CopyWithNewOpacity(.2f),5);
        B.Say(Rows[J].Name,X+18,Top+14,17,Paper,190);
        if (Rows[J].Kind) B.Say(Rows[J].Kind==1 ? TEXT("Guild") : TEXT("Squad"),X+290,Top+14,15,Mint,86,2);
    }
    const bool Blocked=State.Blocked.ContainsByPredicate([&](const auto& R){return R.Player==Row.Id;});
    const bool CanInvite=State.bGuild && State.Role>0 && !Blocked;
    const bool SquadMate=State.bSquad && State.SquadLeader==PlayerId && State.Find(Row.Id)!=nullptr;
    B.Say(Row.Kind ? TEXT("Enter  Accept     Del  Decline") : Blocked ? TEXT("Del  Unblock") :
        CanInvite ? TEXT("Enter  Invite to guild     Del  Block") : TEXT("Del  Block"),X+18,Y+247,16,Paper,280);
    if (!Row.Kind && SquadMate) B.Say(TEXT("Right  Invite to squad"),X+18,Y+276,16,Mint,280);
    if (Lost || bBusy) return;
    const bool Yes=PC.WasInputKeyJustPressed(EKeys::Enter);
    const bool No=PC.WasInputKeyJustPressed(EKeys::Delete);
    if (!Row.Kind && SquadMate && PC.WasInputKeyJustPressed(EKeys::Right)) Invite(Row.Id);
    else if (Yes || No)
    {
        if (Row.Kind==1) ReplyGuild(Row.Id,Yes);
        else if (Row.Kind==2) { if (Yes) Accept(Row.Id); else Decline(Row.Id); }
        else if (No) Block(Row.Id,!Blocked);
        else if (CanInvite) InviteGuild(Row.Id);
    }
}

namespace
{
    void DrawPipasChevron(AHUD& HUD,APryorsPlayerController& Viewer,float W,float H)
    {
        // GarageVehicle lives on the server. Actor ownership also reaches the requesting client.
        const APryorsCar* Vehicle=Viewer.GarageVehicle.Get();
        if (!Vehicle && !Viewer.HasAuthority())
        {
            for (TActorIterator<APryorsCar> It(Viewer.GetWorld());It;++It)
                if (It->GetOwner()==&Viewer) { Vehicle=*It; break; }
        }
        if (!Vehicle || Vehicle->GetOwner()!=&Viewer || Vehicle->IsHidden()) return;
        auto* Brush=PryorsInk::Texture(PryorsInk::EMark::Brush);
        if (!Brush) return;

        const int32 Model=Vehicle->FleetIndex();
        const double Roof=Model>=7 && Model<int32(UE_ARRAY_COUNT(PryorsFleetHeight::Profiles))
            ? PryorsFleetHeight::Profiles[Model].Target : 2.*Vehicle->CollisionExtent().Z;
        const FVector Anchor=Vehicle->GetActorLocation()+FVector(0,0,Roof);
        const float Unit=FMath::Min(W/1920.f,H/1080.f);
        FVector2D Pixel;
        int32 Side=0;
        if (!Viewer.ProjectWorldLocationToScreen(Anchor,Pixel,true))
        {
            FVector Eye;
            FRotator Facing;
            Viewer.GetPlayerViewPoint(Eye,Facing);
            Side=FVector::DotProduct(Anchor-Eye,Facing.RotateVector(FVector::RightVector))<0 ? -1 : 1;
        }
        else if (Pixel.X<60*Unit || Pixel.X>W-60*Unit) Side=Pixel.X<W*.5f ? -1 : 1;
        const float Bob=FMath::Cos(Viewer.GetWorld()->GetTimeSeconds()*(2*PI/1.65f))*Unit;
        const FVector2D Centre=Side ? FVector2D(Side<0 ? 62*Unit : W-62*Unit,H*.5f+78*Unit) :
            FVector2D(Pixel.X,FMath::Clamp(Pixel.Y-27.5*Unit,24.*Unit,H-24.*Unit));
        // Two dry brush passes from the approved 45% Chevron. Its painted bounds are 37 x 21 at 1080p.
        const double Turn=-90.*Side;
        const auto Stroke=[&](FVector2D Start,FVector2D End,FLinearColor Colour,double Drop)
        {
            const FVector2D Axis=End-Start;
            const FVector2D Mid=Centre+((Start+End)*.5+FVector2D(-.5,11.5)).GetRotated(Turn)*(.675*Unit)
                +FVector2D(0,Bob+Drop*Unit);
            const float Length=(Axis.Size()+4)*.675*Unit;
            const float Thick=13*.675f*Unit;
            HUD.DrawTexture(Brush,Mid.X-Length*.5,Mid.Y-Thick*.5,Length,Thick,0,0,1,1,Colour,
                BLEND_Translucent,1,false,Turn+FMath::RadiansToDegrees(FMath::Atan2(Axis.Y,Axis.X)),FVector2D(.5,.5));
        };
        for (int32 Pass=0;Pass<2;++Pass)
        {
            const auto Colour=Pass ? PryorsInk::Bone : PryorsInk::Ink.CopyWithNewOpacity(.86f);
            Stroke({-22,-20},{0,-1},Colour,1-Pass);
            Stroke({0,-1},{23,-22},Colour,1-Pass);
        }
    }
}

void APryorsHUD::DrawHUD()
{
    Super::DrawHUD();
    UWorld* World=GetWorld();
    auto* PC=GetOwningPlayerController();
    auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    const auto* GS=World ? World->GetGameState<APryorsGameState>() : nullptr;
    if (!Canvas || !P || !GS || Canvas->SizeX<=0 || Canvas->SizeY<=0) return;
    auto* Menu=Cast<APryorsPlayerController>(PC);
    const bool bMenu=Menu && Menu->SettingsOpen();
    if (bMenu || !PryorsSettings::VisualSoundEffects() || P->Out()) SoundArcs.Reset();

    using namespace PryorsHUDCanvas;
    const float W=Canvas->SizeX,H=Canvas->SizeY;
    const float Scale=FMath::Min(W/1152.f,H/684.f);
    const float Width=W/Scale,Height=H/Scale;
    const float X=W*.5f,Y=H*.5f;
    const float CX=Width*.5f,CY=Height*.5f;
    const FLinearColor ReticleShadow(.008f,.016f,.038f,.85f),ReticleLight(.94f,.96f,1);
    const FHUDText Board{{*this,*Canvas,Scale},MapIcons.Get()};
    const double Now=P->Clock();
    if (Menu && GS->Block && !GS->ArenaWinner.IsEmpty() && PryorsArena::Active(World))
    {
        GS->Block->Draw(Board,*Menu,*P,*GS,Width,Height);
        return;
    }
    if (Menu && GS->Block && GS->Block->Shop.Open())
    {
        if (GS->Block->Shop.View==FPryorsBlockShop::EView::Showroom) PryorsTurntable::Draw(Board,*Menu,GS->Block->Shop);
        else if (GS->Block->Shop.View==FPryorsBlockShop::EView::CarDraw)
            PryorsFieldInventoryUI::DrawCarDraw(Board,Width,Height,GS->Block->Shop);
        else if (GS->Block->Shop.View==FPryorsBlockShop::EView::CombatKits ||
            GS->Block->Shop.View==FPryorsBlockShop::EView::Teams)
        {
            auto& Kits=GS->Block->Shop;
            const int32 Hover=Kits.HoverKit(*Menu);
            if (Hover!=INDEX_NONE && Hover!=Kits.LastKitHover) Kits.Row=Hover;
            Kits.LastKitHover=Hover;
            if (Kits.View==FPryorsBlockShop::EView::Teams) PryorsFieldInventoryUI::DrawRoomTeams(Board,Width,Height,Kits.Row,*Menu);
            else
            {
                const float KitScale=PryorsCombatKits::ViewScale(W,H);
                const FHUDText KitBoard{{*this,*Canvas,KitScale},MapIcons.Get()};
                PryorsFieldInventoryUI::DrawCombatKits(KitBoard,W/KitScale,H/KitScale,Kits.Row);
            }
        }
        else PryorsStore::Show(*Menu);
        DrawDamageFeedback(*Canvas,Scale,Now-P->HurtAt);
        return;
    }
    // Noclip and the open menu take the screen. The world stays live behind them.
    if (Menu && Menu->Admin && Menu->AdminMode() && !Menu->SettingsOpen() && Menu->Admin->Draw(*this,*Canvas,*Menu)) return;
    if (Menu && Menu->bCashNear && !Menu->CashAmount && !bMenu)
    {
        const FVector Table=Menu->CashDesk->GetActorLocation();
        PryorsPrompt::Action(Board,*Menu,Table,TEXT("E"),TEXT("Pick up cash"));
    }
    const auto* Lobby=World->GetAuthGameMode<APryorsLobbyMode>();
    if (auto* Venue=APryorsBout::Find(World); Venue && Menu && Venue->Panel.Seated())
    {
        Venue->Panel.Draw(*this,*Canvas,*Menu);
        return;
    }
    if (Lobby && Lobby->Modal())
    {
        if (Menu && !bMenu) Lobby->Draw(*this,*Canvas,Board,*Menu);
        return;
    }
    auto* Home=World->GetAuthGameMode<APryorsHomeMode>();
    // The pages of the house have their own screen. The visit and a raid, hacking included, use the one of the TestZone.
    const bool bHacking=Home && Home->Raid.Modal();
    if (Home && Home->PlantationFloor.Modal())
    {
        if (Menu && !bMenu)
        {
            if (Home->Raid.IsOn())
            {
                DrawDamageFeedback(*Canvas,Scale,Now-P->HurtAt);
            }
            Home->PlantationFloor.Draw(*this,*Canvas,*Menu);
        }
        return;
    }
    const int32 Time=GS->Elapsed();
    // Keep pause controls accessible above the occlusion layer.
    // A flash hides the HUD. Smoke around the camera, which aiming pulls in, only hides the world behind it.
    bool bFlashed=false,bInSmoke=false;
    if (!P->Out() && Now<P->BlindUntil)
    {
        const float A=FMath::Clamp(float((P->BlindUntil-Now)/.6),0.f,1.f);
        DrawRect(FLinearColor::White.CopyWithNewOpacity(A),0,0,W,H);
        bFlashed=true;
    }
    else if (!P->Out() && PC->PlayerCameraManager)
    {
        const FVector Eye=PC->PlayerCameraManager->GetCameraLocation();
        if (Caldera::Obscured(World,Eye,Eye))
        {
            const float Fog=.38f+.03f*FMath::Sin(float(Now)*2.1f);
            DrawRect(FLinearColor(Fog,Fog+.06f,Fog+.1f),0,0,W,H);
            bInSmoke=true;
        }
    }
    const bool bMap=Menu && Menu->MapOpen();
    if (!bFlashed && !bMenu && Menu && !bMap && P->ScopeView()) DrawScope(*Canvas,PryorsPerspective::ScopeBlend(P->Aim));
    if (!bFlashed && !bMenu && !P->Out() && (Now<P->BurnUntil || Now<P->GasUntil))
    {
        const bool Hot=Now<P->BurnUntil;
        const FLinearColor Tint=Caldera::Color(Hot?Caldera::Fire:Caldera::Gas);
        DrawRect(Tint.CopyWithNewOpacity(.13f),0,0,W,H);
    }
    DrawDamageFeedback(*Canvas,Scale,Now-P->HurtAt);
    if (bFlashed && !bMenu && Menu && Menu->FieldOpen())
        PryorsFieldInventoryUI::Draw(Board,Menu->FieldView(),Width,Height);
    if (bMenu || !Menu) return;
    const FHUDShapes MatchBoard{{{*this,*Canvas,FMath::Min(W/1600.f,H/900.f)},MapIcons.Get()}};
    // Under the rest of the HUD: friend and enemy dots, and the stamped name under the crosshair.
    if (GS->bLobby && !P->Ride && !P->Out() && !bFlashed && !bInSmoke && !bMap && !Menu->Trading() && !Menu->FieldOpen())
        DrawPipasChevron(*this,*Menu,W,H);
    if (!bFlashed && !bInSmoke && !bMap) PryorsNametags::Draw(MatchBoard,*PC,*P);
    // Draw after the global shading, including on early returns during a flash.
    ON_SCOPE_EXIT
    {
        if (!bMap && !Menu->Trading() && !Menu->FieldOpen())
            DrawKillFeed(MatchBoard,GS->Kills,World->GetTimeSeconds());
    };
    if (bFlashed) return;
    ON_SCOPE_EXIT
    {
        if (!bMap && !Menu->Trading() && !Menu->FieldOpen())
            if (auto* Social=GetGameInstance()->GetSubsystem<UPryorsGuild>())
                Social->DrawSocial({MatchBoard,*PC,*GS,W/FMath::Min(W/1600.f,H/900.f),H/FMath::Min(W/1600.f,H/900.f)});
    };
    const bool bOwn=P->HasCase(),bDriving=P->Ride!=nullptr;
    const bool bTransport=bDriving && GS->Cargo==P->Ride;

    // One bar for every timed action on foot or in a seat: supplies, plates, the repair kit, gear and the bag.
    const bool bUsing=!P->Downed() && P->Consuming && P->ConsumeEnd>P->ConsumeStart;
    const bool bTaking=!P->Downed() && !bUsing && P->UseStart>0;
    const auto Offer=[&](const FVector& Where,const FString& What,float Seconds=0)
    {
        if (!bUsing && !bTaking && Menu->SaleStart<0) PryorsPrompt::Action(Board,*Menu,Where,What,Seconds);
    };
    if (GetNetMode()==NM_Standalone)
        if (const auto* Link=World->GetGameInstance()->GetSubsystem<UPryorsConnection>(); Link && !Link->Notice.IsEmpty())
            PryorsPrompt::Event(Board,Link->Notice==PryorsConnection::HostLost ? TEXT("Connection lost / Quit and join again") : Link->Notice,
                PryorsNotice::EKind::Danger);
    if (P->Out() && !bMap)
    {
        // In the place of the knocked state, which comes before it.
        const FHUDPen Pen=PryorsPrompt::Pen(Board);
        if (PryorsArena::Active(World) && Now>=P->ReturnAt)
        {
            const FString Key=PryorsKeys::Name(EPryorsAction::Use);
            const FString Other=PryorsText::Show(TEXT("Space"));
            const FString Repeat=PryorsText::Show(TEXT("Repeat last kit"));
            const FString Return=PryorsText::Show(TEXT("Return to vendor"));
            const float Span=PryorsPrompt::Held(Pen,0,0,Key,Repeat,false)+30;
            const float Left=(W/Pen.Scale-Span-PryorsPrompt::Held(Pen,0,0,Other,Return,false))*.5f;
            const float Top=H/Pen.Scale*.5f+77;
            PryorsPrompt::Held(Pen,Left,Top,Key,Repeat,true,false);
            PryorsPrompt::Held(Pen,Left+Span,Top,Other,Return,true,false);
            return;
        }
        PryorsNotice::Show(Pen,PryorsNotice::EKind::Info,PryorsText::Show(TEXT("Down"))+TEXT(" / ")+
            PryorsText::Show(FString::Printf(TEXT("Back in %d s"),FMath::Max(0,FMath::CeilToInt(float(P->ReturnAt-Now))))),
            W/Pen.Scale*.5f,H/Pen.Scale*.5f+77);
        return;
    }
    bool bOrbitActive=false;
    const auto Progress=[&](const FString& Label,double Start,double End,FLinearColor Tint,int32 Item=0,bool Timer=true,bool bRing=false)
    {
        if (bOrbitActive || End<=Start) return;
        bOrbitActive=true;
        OrbitStart=Start;
        OrbitEnd=End;
        OrbitName=Label;
        OrbitItem=Item;
        OrbitTint=Tint;
        bOrbitTimer=Timer;
        bOrbitRing=bRing;
    };
    ON_SCOPE_EXIT
    {
        // Cancel immediately when interrupted. Only a reached deadline can trigger the pulse.
        if (bMap || Menu->Trading() || Menu->FieldOpen() || (!bOrbitActive && Now<OrbitEnd) || Now>=OrbitEnd+.25)
            OrbitName.Reset();
        if (!OrbitName.IsEmpty())
        {
            if (bOrbitRing)
                PryorsOrbit::DrawRing(Board,CX,CY,Now-OrbitStart,OrbitEnd-OrbitStart,OrbitTint);
            else
                PryorsOrbit::Draw(Board,CX,P->Downed() ? Height*5.f/6.f : CY+64.f,OrbitName,Now-OrbitStart,OrbitEnd-OrbitStart,
                    OrbitTint,OrbitItem ? SupplyIcon(OrbitItem) : nullptr,bOrbitTimer);
        }
    };
    if (!bMap)
    {
        const FString UseKey=PryorsKeys::Name(EPryorsAction::Use);
        if (P->Surrendered())
        {
            const FHUDPen Pen=PryorsPrompt::Pen(Board);
            const FString Key=PryorsKeys::Name(EPryorsAction::LookBack);
            const FString State=PryorsText::Show(TEXT("Surrendered"));
            const float Left=(W/Pen.Scale-PryorsPrompt::Held(Pen,0,0,Key,State,false))*.5f;
            PryorsPrompt::Held(Pen,Left,H/Pen.Scale*.5f+77,Key,State,true);
        }
        else if (auto* Bin=APryorsDumpster::Nearby(*P))
            PryorsPrompt::Action(Board,*Menu,Bin->GetActorLocation()+FVector(0,0,135),UseKey,TEXT("Hide"));
        else if (P->bInLocker || P->NearLocker() || P->LockerAction)
        {
            const FVector Handle=FPryorsBlock::Origin+FVector(2315,1120,112);
            if (P->bInLocker)
                PryorsPrompt::Action(Board,*Menu,P->LockerFocus()+P->LockerView.Vector()*250-FVector(0,0,48),UseKey,TEXT("Exit"));
            else if (P->LockerAction)
                Progress(P->LockerAction==1 ? TEXT("Hiding") : TEXT("Checking"),P->LockerStart,P->LockerStart+P->LockerHold(),Sand);
            else
            {
                PryorsPrompt::Action(Board,*Menu,Handle,UseKey,TEXT("Hide"),1);
                PryorsPrompt::Action(Board,*Menu,Handle,PryorsKeys::Name(EPryorsAction::Reload),TEXT("Check"),1,1);
            }
        }
        else if (P->InCustody())
        {
            if (P->Rescuer) Progress(TEXT("Being revived"),P->RescueStart,P->RescueEnd,Sand);
            else Progress(TEXT("Handcuffed"),P->CustodyUntil-PryorsDown::CustodySeconds,P->CustodyUntil,Sand);
        }
        else if (P->Downed())
        {
            // Knock health, then how to get up.
            const bool bInjecting=P->Consuming==PryorsTrade::Syringe;
            PryorsPrompt::Knocked(Board,P->DownHP,P->CarriesSyringe() ? UseKey : FString(),
                P->Rescuer || bInjecting,P->UseStart>0,Now);
            if (P->Rescuer) Progress(TEXT("Being revived"),P->RescueStart,P->RescueEnd,Sand);
            else if (bInjecting) Progress(TEXT("Injecting"),P->ConsumeStart,P->ConsumeEnd,Sand,PryorsTrade::Syringe);
            else if (P->UseStart) Progress(TEXT("Release to cancel"),P->UseStart,P->UseStart+PryorsDown::GiveUpSeconds,Coral);
            else
            {
                if (!P->Consuming && P->ConsumeStart==0 && P->ConsumeEnd>Now && P->CarriesSyringe())
                    PryorsOrbit::Draw(Board,CX,Height*5.f/6.f,TEXT("Injecting"),P->ConsumeEnd-Now,
                        PryorsDown::SyringeSeconds,Muted,SupplyIcon(PryorsTrade::Syringe),false,1.f,true);
            }
        }
        else if (const auto* Down=P->Patient.Get())
        {
            Progress(FString::Printf(TEXT("Reviving %s"),Down->GetPlayerState() ? *Down->GetPlayerState()->GetPlayerName() : TEXT("squad mate")),
                Down->RescueStart,Down->RescueEnd,Sand);
        }
        else if (bUsing)
        {
            // Consumables and armor plates show their progress directly in the hotbar slot (DrawClosedBar).
        }
        // The server waits two seconds at the vault and one at a boot (APryorsGameMode::Interact).
        else if (bTaking) Progress(TEXT("Taking the bag"),P->UseStart,P->UseStart+(GS->bLocked ? 2. : 1.),Sand,0,false);
        else if (P->OnFootNow() && (P->SquadId() || (GS->bCity && !GS->Block)))
        {
            // Match the server's nearest eligible squad mate.
            const APryorsCharacter* Nearest=nullptr;
            double Reach=PryorsDown::ReviveReach;
            for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
            {
                if (!It->Downed() || !P->CanRescue(**It) || It->Rescuer || It->Consuming==PryorsTrade::Syringe) continue;
                const double Distance=FVector::Dist(It->GetActorLocation(),P->GetActorLocation());
                if (Distance<=Reach) { Nearest=*It; Reach=Distance; }
            }
            if (Nearest)
            {
                Offer(Nearest->GetActorLocation(),FString::Printf(TEXT("Revive %s"),
                    Nearest->GetPlayerState() ? *Nearest->GetPlayerState()->GetPlayerName() : TEXT("squad mate")),
                    FMath::RoundToInt32(PryorsDown::ReviveSeconds));
                if (Nearest->RescueEnd>Now)
                    PryorsOrbit::Draw(Board,CX,CY+64.f,
                        FString::Printf(TEXT("Reviving %s"),Nearest->GetPlayerState() ? *Nearest->GetPlayerState()->GetPlayerName() : TEXT("squad mate")),
                        Nearest->RescueEnd-Now,PryorsDown::ReviveSeconds,Muted,nullptr,false,1.f,true);
            }
        }
        const double HoldSeconds=PryorsRules::CaseState::Hold*.001;
        // Collecting runs on the clock of the world, the ring on the one of the character.
        if (const auto& Loot=P->Loot; Loot.Start>=0 && Loot.Cancelled<0)
        {
            const double Age=World->GetTimeSeconds()-Loot.Start;
            const auto Ring=PryorsLootReveal::ReachRing(Age,Loot.Strokes,Menu->bHoldingLoot && Menu->LootAsked==Loot.Strokes);
            if (Ring.To>Ring.From) Progress(TEXT("Collecting"),Now-Age+Ring.From,Now-Age+Ring.To,FLinearColor::White);
        }
        if (bDriving && P->CarHoldFraction()>0)
        {
            const double Start=Now-P->CarHoldFraction()*P->CarHoldSeconds;
            Progress(TEXT("Leave"),Start,Start+P->CarHoldSeconds,FLinearColor::White,0,true,true);
        }
        if (bOwn && GS->HoldStart>=0)
        {
            const double Start=Now-(Time-GS->HoldStart)*.001;
            Progress(TEXT("Boarding"),Start,Start+HoldSeconds,Sand);
        }
        if (GS->bCity && !GS->Block && !Menu->FieldOpen() && Menu->FieldReady() && Menu->SaleStart<0)
        {
            FVector SaleAt;
            FString SaleLabel;
            if (PryorsPortoSales::Prompt(*P,SaleAt,SaleLabel)) Offer(SaleAt,SaleLabel);
        }
        if (!Home && !PryorsArena::Active(World) && PryorsAlpha::Equips(GetWorld()) && !Menu->FieldOpen())
        {
            const FVector Counter=FPryorsBlock::Origin+PryorsAlpha::SalePoints[0]+PryorsAlpha::CounterOffset;
            FVector CargoAt;
            FString CargoAction;
            const auto* Suspect=PryorsAlpha::ArrestTarget(*P);
            if (Suspect) Offer(Suspect->GetActorLocation()+FVector(0,0,124),TEXT("Arrest"));
            else if (PryorsPracticeCargo::Prompt(*Menu,*P,CargoAt,CargoAction)) Offer(CargoAt,CargoAction);
            else if (Menu->FencePoint(*P)!=INDEX_NONE) Offer(Counter+FVector(0,0,253),TEXT("Fence"));
            if (Menu->SafeCash>0)
                Board.Label(FString::Printf(TEXT("Safe   /   $%d"),Menu->SafeCash),36,Height-142,16,Sand,280);
        }
        else if (GS->bCity && !GS->Block && Menu->SaleStart>=0 && P->OnFootNow())
        {
            const double Start=Now+Menu->SaleStart-GS->GetServerWorldTimeSeconds();
            Progress(FString::Printf(TEXT("Selling at the dock   /   $%d"),Menu->Goods().Value()),Start,Start+HoldSeconds,Sand);
        }
        if (const auto* Mine=P->GetPlayerState<APryorsPlayerState>(); Mine && Mine->SquadInviteFrom && !P->Downed() && !P->Surrendered())
            for (const APlayerState* Other : GetWorld()->GetGameState()->PlayerArray)
                if (Other && Other->GetPlayerId()==Mine->SquadInviteFrom)
                {
                    Board.Label(FString::Printf(TEXT("%s invites you to their squad   /   Face them and press %s"),*Other->GetPlayerName(),*UseKey),
                        CX,Height-210,16,Ivory,620,true);
                    break;
                }
    }

    const auto* LocalProfile=P->GetPlayerState<APryorsPlayerState>();
    const bool bSounds=!SoundArcs.IsEmpty() && !bMap && !Menu->Trading() && !Menu->FieldOpen() && !bMenu;
    // The compass boxes go over the dark band that the rest of the HUD paints at the top.
    const bool bCompassSounds=bSounds && PryorsSettings::SoundStyle()==PryorsSettings::ESoundStyle::Compass;
    if (bSounds && !bCompassSounds) DrawSoundArcs(*P,W,H);
    // At the wheel the crosshair is a player's choice. The car's speed is not weapon spread, so it stays closed.
    if (bDriving && P->Ride->Driver==P && PryorsSettings::DrivingCrosshair() && !bMap && !Menu->FieldOpen())
        DrawCrosshair(*Canvas,*PC,*P,0.f,P->ShotAge());
    if (!bMap && !Menu->FieldOpen() && !bHacking && !bOwn && !bDriving && !FPryorsBlockShop::EmptyHands(*P) &&
        !(GS->bCity && LocalProfile && LocalProfile->Profile==PryorsCity::Civil))
    {
        DrawCrosshair(*Canvas,*PC,*P,P->CrosshairSpread(),P->ShotAge());
        if (!P->bInLocker && !P->Utility && !P->HasCase())
        {
            FVector Lens;
            FRotator Look;
            PC->GetPlayerViewPoint(Lens,Look);
            const FVector Eye=P->ShotOrigin();
            FCollisionQueryParams Query(SCENE_QUERY_STAT(PryorsCoverHUD),false,P);
            const auto Path=PryorsShoulderCover::Route(*GetWorld(),*P,Eye,Lens,Look,20000.,Query);
            const FHitResult& Cover=Path.Obstacle;
            if (Path.bBlocked && Path.Kind!=PryorsContact::Glass && !Cast<APryorsCharacter>(Cover.GetActor()))
            {
                const float R=FMath::Max(4.f,Canvas->SizeY/135.f);
                const FVector Screen=Canvas->Project(FVector(Cover.ImpactPoint));
                float BlockX=Screen.X,BlockY=Screen.Y;
                const float CentreOfSightX=Canvas->SizeX*.5f,CentreOfSightY=Canvas->SizeY*.5f;
                // Cars and low cover show the real contact, below the sight.
                const bool SideWall=!Path.Low && FMath::Abs(Cover.ImpactNormal.Z)<=.35 && Screen.Z>0 &&
                    BlockX>=R && BlockX<=Canvas->SizeX-R;
                if (SideWall)
                {
                    BlockY=CentreOfSightY;
                    if (FMath::Abs(BlockX-CentreOfSightX)<2.5f*R)
                        BlockX=CentreOfSightX+(BlockX<CentreOfSightX ? -2.5f : 2.5f)*R;
                }
                // Keep the selected sight readable when the barrel is tucked at a wall.
                if (!SideWall && (Screen.Z<=0 || BlockX<R || BlockY<R || BlockX>Canvas->SizeX-R || BlockY>Canvas->SizeY-R ||
                    FMath::Square(BlockX-CentreOfSightX)+FMath::Square(BlockY-CentreOfSightY)<FMath::Square(2.5f*R)))
                {
                    BlockX=CentreOfSightX;
                    BlockY=CentreOfSightY+3.f*R;
                }
                const auto Cross=[&](FLinearColor Color,float Width)
                {
                    DrawLine(BlockX-R,BlockY-R,BlockX+R,BlockY+R,Color,Width);
                    DrawLine(BlockX-R,BlockY+R,BlockX+R,BlockY-R,Color,Width);
                };
                const float Stroke=FMath::Max(2.f,R*.34f);
                Cross(FLinearColor(0.012f,.004f,.003f,.85f),Stroke+2.f);
                Cross(FLinearColor(1.f,.045f,.025f),Stroke);
            }
        }
        if (P->MarkerSeconds>0)
        {
            const float Duration=P->bLastCleared ? .25f : .14f;
            const float Life=FMath::Clamp(P->MarkerSeconds/Duration,0.f,1.f);
            // Minimalist X hitmarker around the crosshair: compact, clean diagonals only.
            const float Gap=(2.6f+1.4f*Life*Life)*Scale;
            const float End=Gap+2.1f*Scale;
            const float Stroke=1.3f*Scale;
            const float Outline=Stroke+1.2f*Scale;
            const FLinearColor MarkerColor=P->Feedback.Marker(P->bLastCleared,P->bHeadMarker,ReticleLight);
            const FLinearColor Signal=MarkerColor.CopyWithNewOpacity(FMath::Min(1.f,Life*3.5f));
            const FLinearColor Shadow=ReticleShadow.CopyWithNewOpacity(Signal.A*.82f);
            for (int32 DX : {-1,1})
            for (int32 DY : {-1,1})
            {
                DrawLine(X+DX*Gap,Y+DY*Gap,X+DX*End,Y+DY*End,Shadow,Outline);
                DrawLine(X+DX*Gap,Y+DY*Gap,X+DX*End,Y+DY*End,Signal,Stroke);
            }
        }
    }

    if (!bMap && !Menu->FieldOpen())
    {
        const float Unit=FMath::Min(W/960.f,H/540.f);
        using FMarks=FPryorsHitFeedback;
        const auto Mark=[&](const FMarks::FMark* Art,int32 Cell,float DX,float DY)
        {
            UTexture2D* Sheet=Art ? P->Feedback.Sheet(Art) : nullptr;
            if (!Sheet) return;
            const float Side=Art->Size*Unit, Row=1.f/Art->Rows;
            DrawTexture(Sheet,X+DX*Unit-Side*.5f,Y+DY*Unit-Side*.5f,Side,Side,(Cell%8)*.125f,(Cell/8)*Row,.125f,Row,FLinearColor::White);
        };
        int32 Frame=0;
        const auto* Shown=P->Feedback.Badge(Now,Frame);
        Mark(Shown,Frame,0,FMarks::MarkY);
        Shown=P->Feedback.Shield(Now,Frame);
        Mark(Shown,Frame,FMarks::BreakX,FMarks::BreakY);
        P->Feedback.Draw(Now,[&](float Share,int32 Tile,float DX,float DY,float Side,float Alpha)
        {
            UTexture2D* Sheet=HitPoints.Get();
            if (!Sheet) return;
            // White above the line and blue below it, in two bands that never overlap.
            const auto Band=[&](float From,float To,const FLinearColor& Tint)
            {
                if (To>From) DrawTexture(Sheet,X+(DX-Side*.5f)*Unit,Y+(DY+(From-.5f)*Side)*Unit,Side*Unit,(To-From)*Side*Unit,
                    (Tile%8)*.125f,(Tile/8+From)*.125f,.125f,(To-From)*.125f,Tint);
            };
            const float Line=Share<=0 ? 1.f : Share>=1 ? 0.f : FMath::Lerp(FMarks::DigitFoot,FMarks::DigitTop,Share);
            Band(0,Line,FLinearColor(1,1,1,Alpha));
            Band(Line,1,FLinearColor(.018f,.64f,1.f,Alpha));
#if !UE_BUILD_SHIPPING
            if (FPryorsDamageNet::Enabled()) FPryorsDamageNet::ObserveTile(Share,Tile,P->Feedback.HitAt);
#endif
        });
    }
    if (!bMap && !bMenu && !bFlashed && !bInSmoke && !P->Out() && !Menu->Trading() && !Menu->FieldOpen())
    {
        if (!bHacking) PryorsLootMarkers::Draw(MatchBoard,*Menu,*P,*GS);
        const double ServerNow=GS->GetServerWorldTimeSeconds();
        for (TActorIterator<APryorsFieldCache> Bag(World);Bag;++Bag)
        {
            if (Bag->Kind!=APryorsFieldCache::Person || Bag->BagExpiresAt<=ServerNow) continue;
            if (!Bag->CanReach(*P)) continue;
            const FVector Point=Bag->GetActorLocation()+FVector(0,0,32);
            const FVector Pixel=Canvas->Project(Point);
            if (Pixel.Z<=0 || Pixel.X<0 || Pixel.X>W || Pixel.Y<0 || Pixel.Y>H) continue;
            if (PC->PlayerCameraManager && World->LineTraceTestByChannel(PC->PlayerCameraManager->GetCameraLocation(),
                Point,ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(BagMarker),false,P))) continue;
            const int32 Left=FMath::Min(300,FMath::CeilToInt(Bag->BagExpiresAt-ServerNow));
            const float BagX=Pixel.X/MatchBoard.Scale,BagY=Pixel.Y/MatchBoard.Scale-12;
            UTexture2D* Silhouette=PryorsFieldInventoryUI::BagSilhouette();
            const FString Countdown=FString::Printf(TEXT("%02d:%02d"),Left/60,Left%60);
            const float Unit=MatchBoard.Scale;
            const auto DrawMarker=[&](float DX,float DY,FLinearColor Tint)
            {
                if (Silhouette) DrawTexture(Silhouette,(BagX-28)*Unit+DX,(BagY-10)*Unit+DY,
                    20*Unit,20*Unit,0,0,1,1,Tint,BLEND_Translucent);
                MatchBoard.Label(Countdown,BagX+(Silhouette ? 11 : 0)+DX/Unit,BagY+DY/Unit,13,Tint,34,true);
            };
            const float Edge=FMath::Max(1.f,Unit);
            for (float DX : {-Edge,Edge})
                for (float DY : {-Edge,Edge}) DrawMarker(DX,DY,ReticleShadow);
            DrawMarker(0,0,FLinearColor::White);
        }
    }
    // Name of the furniture within reach, and the wait while it opens. The TestZone has the same furniture.
    const auto FurnitureCaption=[&]()
    {
        // Keep the opening bar active even if the player looks away from the records cabinet or container.
        if (const auto* ActiveCabinet=OpeningCabinet.Get())
        {
            if (ActiveCabinet->Opener==P && ActiveCabinet->OpeningUntil>0)
            {
                constexpr double Wait=APryorsRecords::Seconds;
                const double End=Now+ActiveCabinet->OpeningUntil-GS->GetServerWorldTimeSeconds();
                Progress(PryorsText::Show(TEXT("Your file")),End-Wait,End,Sand);
                return;
            }
            OpeningCabinet.Reset();
        }
        for (TActorIterator<APryorsRecords> It(World);It;++It)
        {
            if (It->Opener==P && It->OpeningUntil>0)
            {
                OpeningCabinet=*It;
                constexpr double Wait=APryorsRecords::Seconds;
                const double End=Now+It->OpeningUntil-GS->GetServerWorldTimeSeconds();
                Progress(PryorsText::Show(TEXT("Your file")),End-Wait,End,Sand);
                return;
            }
        }
        if (const auto* ActiveCache=OpeningCache.Get())
        {
            if (!ActiveCache->FurnitureState && ActiveCache->OpeningUntil>0 && ActiveCache->CanReach(*P))
            {
                const double Seconds=ActiveCache->OpenSeconds();
                const double End=Now+ActiveCache->OpeningUntil-GS->GetServerWorldTimeSeconds();
                Progress(PryorsText::Show(ActiveCache->Title),End-Seconds,End,Sand);
                return;
            }
            OpeningCache.Reset();
        }
        if (P->UnlockStart>0 && P->UnlockEnd>0)
        {
            const APryorsFieldCache* Best=nullptr;
            double BestDist=TNumericLimits<double>::Max();
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
            {
                if (It->FurnitureState || It->OpeningUntil<=0 || !It->CanReach(*P)) continue;
                const double Dist=FVector::DistSquared(It->Handle(),P->UnlockAt);
                if (Dist<BestDist) { BestDist=Dist; Best=*It; }
            }
            if (Best)
            {
                OpeningCache=Best;
                const double Seconds=Best->OpenSeconds();
                const double End=Now+Best->OpeningUntil-GS->GetServerWorldTimeSeconds();
                Progress(PryorsText::Show(Best->Title),End-Seconds,End,Sand);
                return;
            }
        }
        const bool bGallery=PortoJ1::Near(P->GetWorld(),P->GetActorLocation());
        if ((GS->Block || bGallery) && Menu->SaleStart<0)
            if (const auto* Entrance=APryorsLegendaryEntrance::Nearby(*P))
            {
                bool bLocked=false;
                const TCHAR* Action=Entrance->Prompt(*P,bLocked);
                if (bLocked) PryorsPrompt::Action(Board,*Menu,Entrance->Focus(),PryorsPrompt::Locked,Action);
                else Offer(Entrance->Focus(),Action);
                return;
            }
        if (GS->Block && Menu->SaleStart<0)
            if (const int32 Slot=APryorsPurpleJeweller::Nearby(*P); Slot!=INDEX_NONE)
            {
                bool bLocked=false;
                const TCHAR* Action=APryorsPurpleJeweller::Prompt(Slot,*Menu,bLocked);
                const FVector At=APryorsPurpleJeweller::Focus(Slot);
                if (bLocked) PryorsPrompt::Action(Board,*Menu,At,PryorsPrompt::Locked,Action);
                else Offer(At,Action);
                return;
            }
        if (Menu->SaleStart<0 && (GS->Block || (GS->bCity && PryorsMaps::IsTwin(GetWorld()) && PryorsRoles::CanRob(*P))))
            if (const int32 Slot=APryorsMarket::Nearby(*P); Slot!=INDEX_NONE)
            {
                Offer(APryorsMarket::Focus(Slot,P->GetWorld()),PryorsFieldGrid::Describe(APryorsMarket::Kind(Slot,P->GetWorld())).Name);
                return;
            }
        if ((GS->Block || bGallery) && Menu->SaleStart<0)
            if (const auto* LoosePiece=APryorsJewellerDisplay::Nearby(*P))
            {
                Offer(LoosePiece->Focus(),PryorsFieldGrid::Describe(LoosePiece->ItemKind()).Name);
                return;
            }
        if (const auto* Cabinet=APryorsRecords::Nearby(*P))
        {
            constexpr double Wait=APryorsRecords::Seconds;
            if (!Cabinet->Opener) Offer(Cabinet->Handle(),TEXT("Steal your file"),Wait);
            else if (Cabinet->Opener==P && Cabinet->OpeningUntil>0)
            {
                OpeningCabinet=Cabinet;
                const double End=Now+Cabinet->OpeningUntil-GS->GetServerWorldTimeSeconds();
                Progress(PryorsText::Show(TEXT("Your file")),End-Wait,End,Sand);
            }
            return;
        }
        int32 ProductId=0;
        if (const auto* Cache=APryorsFieldCache::Nearby(*P,&ProductId))
        {
            if (Cache->Kind==APryorsFieldCache::Person)
            {
                Offer(PryorsPrompt::Middle(*Cache),TEXT("Open bag"));
                return;
            }
            if (Cache->InSight())
            {
                // Name the current target and hide the caption while the hands are busy.
                if ((Cache->FurnitureIndex==INDEX_NONE || PryorsRoles::CanRob(*P)) && Cache->Shown().Num() && PryorsLootGesture::Phase(*P)<0.)
                {
                    const auto* Product=ProductId ? Cache->FindShown(ProductId) : nullptr;
                    FString Name=PryorsText::Show(Product ? PryorsFieldGrid::Describe(Product->Kind).Name : Cache->Title);
                    if (Name.Len()>1 && FChar::IsLower(Name[1])) Name[0]=FChar::ToLower(Name[0]);
                    const FVector At=Product ? Cache->ProductCentre(ProductId) : PryorsPrompt::Middle(*Cache);
                    Offer(At,FString::Printf(TEXT("Loot %s"),*Name));
                }
                return;
            }
            // Loot and furniture that is already open need no caption.
            if (!Cache->FurnitureState && (Cache->FurnitureIndex!=INDEX_NONE ? PryorsRoles::CanRob(*P) : Cache->HeistSite<=-2))
            {
                const double Seconds=Cache->OpenSeconds();
                const FString Label=PryorsText::Show(Cache->Title);
                if (Cache->OpeningUntil>0)
                {
                    OpeningCache=Cache;
                    const double End=Now+Cache->OpeningUntil-GS->GetServerWorldTimeSeconds();
                    Progress(Label,End-Seconds,End,Sand);
                }
                else if (Cache->HeistSite==36 && (Cache->FurnitureIndex==13 || Cache->FurnitureIndex==14 || Cache->FurnitureIndex>=17))
                    Offer(PryorsPrompt::Middle(*Cache),Label);
                // Panels and switches are not opened, so they only show their name.
                else if (BayHeists::IsControl(Cache->HeistSite,Cache->FurnitureIndex))
                    Offer(PryorsPrompt::Middle(*Cache),Label,Seconds);
                else
                {
                    FString Name=Label;
                    if (Name.Len()>1 && FChar::IsLower(Name[1])) Name[0]=FChar::ToLower(Name[0]);
                    Offer(PryorsPrompt::Middle(*Cache),FString::Printf(TEXT("Open %s"),*Name),Seconds);
                }
            }
        }
    };
    const auto DrawFieldHUD=[&](UTexture2D* Map,const FObjective& Target,bool ShowTrade)
    {
        const auto InventoryView=Menu->FieldView();
        if (InventoryView.Mode!=PryorsFieldInventoryUI::EMode::ArenaSafe)
        {
            DrawMatch(MatchBoard,Map,*P,*Menu,*GS,Target);
            if (bCompassSounds) DrawSoundArcs(*P,W,H);
            if (ShowTrade && !Menu->FieldOpen()) PryorsTrade::Draw(Board,*Menu,P,Width,Height);
        }
        PryorsFieldInventoryUI::Draw(Board,InventoryView,Width,Height);
        if (!P->Out() && !bMap && !bFlashed && !bMenu) PryorsFieldInventoryUI::DrawPickupFeed(MatchBoard,*Menu);
    };
    if (GS->Block && GS->Block->Shop.bLab)
    {
        const FObjective Target{P->GetActorLocation()};
        if (!bMap)
        {
            DrawFieldHUD(nullptr,Target,Lobby!=nullptr);
            if (Menu->FieldOpen()) return;
            // Beside the cash table the key takes the money.
            if (Menu->FieldReady() && !Menu->bCashNear && !bHacking) FurnitureCaption();
        }
        GS->Block->Draw(Board,*Menu,*P,*GS,Width,Height);
        if (!bMap && !Menu->FieldOpen())
            if (const auto* Venue=APryorsBout::Find(World))
            {
                const int32 PlaceIndex=Venue->PlaceFor(*P);
                if (PlaceIndex!=INDEX_NONE)
                    PryorsPrompt::Action(Board,*Menu,Venue->PromptPoint(PlaceIndex),PlaceIndex==-2 ? TEXT("Fight queue") : TEXT("Fight bets"));
            }
        // Small bare letters at the edge while the fight lasts. Health stays where it always is.
        if (const auto* Bout=bMap ? nullptr : APryorsBout::Of(*P))
        {
            const FHUDPen Pen=PryorsPrompt::Pen(Board);
            const int32 I=Bout->Side(*P);
            const float Edge=W/Pen.Scale-40,Middle=H/Pen.Scale*.5f;
            const auto Row=[&](const TCHAR* Name,const FString& Value,float At)
            {
                Pen.Say(PryorsText::Show(Name)+TEXT("  ")+Value,Edge,At,18,PryorsInk::Bone,0,2);
            };
            Row(TEXT("Rounds"),FString::Printf(TEXT("%d-%d"),Bout->Wins[I],Bout->Wins[1-I]),Middle-26);
            Row(TEXT("Time"),FString::FromInt(Bout->Seconds),Middle);
            Row(TEXT("Breath"),FString::FromInt(Bout->Air[I]),Middle+26);
        }
        if (Lobby) Lobby->Draw(*this,*Canvas,Board,*Menu);
        if (Home)
        {
            Home->PlantationFloor.Draw(*this,*Canvas,*Menu);
            Home->Raid.Draw(*this,*Canvas,*Menu);
        }
        return;
    }
    if (GS->Block)
    {
        if (const auto* User=Cast<APryorsPlayerController>(PC)) GS->Block->Draw(Board,*User,*P,*GS,Width,Height);
        if (bCompassSounds) DrawSoundArcs(*P,W,H);
        return;
    }
    if (GS->bCity)
    {
        using namespace PryorsCity;
        const auto* User=Cast<APryorsPlayerController>(PC);
        const auto* PS=P->GetPlayerState<APryorsPlayerState>();
        if (!User || !PS) return;
        if (User->Trading())
        {
            PryorsStore::Show(*Menu);
            return;
        }
        const uint8 Job=PS->Profile;
        const FLinearColor Tint=Job==Thief ? Yellow : Job==Police ? Blue : Mint;
        const bool Alert=User->ReportUntil>0;
        FVector Goal=PryorsMaps::Vault(GetWorld());
        FString Task,Detail;
        EMapIcon GoalIcon=EMapIcon::None;
        bool bActiveObjective=true;
        const FVector Desk=PryorsMaps::Dispatch(GetWorld());
        const bool AtDesk=FVector::DistSquared(P->GetActorLocation(),Desk)<=Reach*Reach;
        if (Job==Police && !GS->Block && (!PS->bOnDuty || AtDesk))
        {
            Goal=Desk;
            Task=PS->bOnDuty ? TEXT("End shift") : User->bPoliceKit ? TEXT("Equip uniform and start shift") : TEXT("Collect police kit");
            Detail=TEXT("Bank entrance");
        }
        else if (Job==Police)
        {
            if (Alert) Goal=User->Report;
            Task=Alert ? TEXT("Investigate the report") : TEXT("Patrol the bank");
            Detail=Alert ? TEXT("Last known position") : TEXT("Arrest suspects up close");
        }
        else if (Job==Civil)
        {
            Goal=User->bParcel ? PryorsMaps::Depot(GetWorld(),P->GetActorLocation()) : PryorsMaps::Dispatch(GetWorld());
            Task=User->bParcel ? TEXT("Deliver the package") : TEXT("Pick up a package");
            Detail=User->bParcel ? TEXT("Unloading Dock") : TEXT("Green counter at the bank");
        }
        else if (bOwn || bTransport)
        {
            Goal=PryorsPort::Destination(GetWorld(),P->GetActorLocation());
            GoalIcon=EMapIcon::Luggage;
            Task=bTransport ? TEXT("Park at the dock") : TEXT("Deliver to the dock");
            Detail=bTransport ? TEXT("Take the bag and continue on foot") : TEXT("Unloading Dock");
        }
        else if (User->Goods().Value()+User->FieldLootValue()>0 && !User->bCard)
        {
            Goal=PryorsPort::Destination(GetWorld(),P->GetActorLocation());
            GoalIcon=EMapIcon::Luggage;
            Task=TEXT("Sell the loot at the dock");
            Detail=TEXT("Loading Dock");
        }
        else
        {
            const auto& Entry=PryorsMaps::Entries(GetWorld()).NearestLoot(P->GetActorLocation());
            Goal=Entry.Loot();
            Task=PryorsMaps::Explore(GetWorld());
            bActiveObjective=false;
            Detail=Entry.Name;
        }
        const FVector Delta=Goal-P->GetActorLocation();
        const FObjective Target{Goal,PryorsType::Upper(PryorsCity::Name(Job)),Task,Detail,GoalIcon,bActiveObjective};
        if (bMap)
        {
            const FTeamOverlay Team(*P,*GS);
            if (GS->bCity && !GS->Block && PryorsMaps::IsTwin(GetWorld()))
                PryorsPaperMap::Draw(MatchBoard,*P,*Menu,Target,Team);
            else DrawChart(MatchBoard,Chart.Get(),*P,*Menu,*GS,Target,Team,false);
            return;
        }
        DrawFieldHUD(MiniChart.Get(),Target,true);
        if (Menu->FieldOpen()) return;
        if (Menu->FieldReady() && !P->Surrendered()) FurnitureCaption();
        if (Job==Police && !GS->Block && AtDesk && P->OnFootNow())
        {
            Offer(Desk+FVector(0,0,45),Task);
            if (!PS->bOnDuty && !User->bPoliceKit && User->DutyPoints>0)
            {
                const EPryorsAction Keys[]={EPryorsAction::CipherLeft,EPryorsAction::CipherUp,EPryorsAction::CipherRight};
                const TCHAR* Labels[]={TEXT("Pistol ammo"),TEXT("SMG ammo"),TEXT("Rifle ammo")};
                for (int32 I=0;I<3;++I)
                    PryorsPrompt::Action(Board,*Menu,Desk+FVector(0,0,45),PryorsKeys::Name(Keys[I]),Labels[I],0,I+1);
            }
        }
        if (Job!=Thief && (Job!=Police || GS->Block || PS->bOnDuty))
        {
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
            {
                const auto* Suspect=It->GetPlayerState<APryorsPlayerState>();
                if (!Suspect || Suspect->Profile!=Thief) continue;
                const bool CanCuff=Job==Police && !GS->Block && (It->Downed() || It->Surrendered()) && It->Present() && !It->IsBot();
                if (CanCuff)
                {
                    const double Distance2=FVector::DistSquared(It->GetActorLocation(),P->GetActorLocation());
                    if (Distance2>FMath::Square(It->Surrendered() ? 2500. : 210.) ||
                        !P->OnFootNow() || !PC->LineOfSightTo(*It,P->GetPawnViewLocation()) ||
                        !Caldera::CanSee(*P,It->GetActorLocation())) continue;
                    const FVector At=It->GetActorLocation()+FVector(0,0,It->Surrendered() ? 124. : 85.);
                    if (Distance2>210.*210.)
                    {
                        FVector2D Pixel;
                        if (PC->ProjectWorldLocationToScreen(At,Pixel))
                            FHUDShapes{Board}.Say(TEXT("Surrendered"),Pixel.X/Scale,Pixel.Y/Scale,15,Ivory,118,1);
                    }
                    else if (!It->InCustody() || Now>=It->CustodyUntil-PryorsDown::CustodySeconds+PryorsDown::BookingDelay)
                        Offer(At,It->InCustody() ? TEXT("Arrest") : TEXT("Handcuff"));
                    continue;
                }
                if (!Suspect->IsWanted() || !It->OnFootNow()) continue;
                const double Range=FVector::Dist(It->GetActorLocation(),P->GetActorLocation());
                if (Range>2500 || !PC->LineOfSightTo(*It,P->GetPawnViewLocation()) || !Caldera::CanSee(*P,It->GetActorLocation())) continue;
                FVector2D Pixel;
                if (!PC->ProjectWorldLocationToScreen(It->GetActorLocation()+FVector(0,0,124),Pixel)) continue;
                const float PX=Pixel.X/Scale,PY=Pixel.Y/Scale;
                if (Job==Civil || Range<=210)
                    Offer(It->GetActorLocation()+FVector(0,0,124),Job==Civil ? TEXT("Report") : TEXT("Arrest"));
                else FHUDShapes{Board}.Say(TEXT("Suspect"),PX,PY,15,Alarm,118,1);
            }
        }
        if (Job==Thief && User->Cipher && GS->bLocked && Delta.Size()<=Reach && !bDriving)
            PryorsPrompt::Code(Board,User->Cipher,User->Decoded);
        PryorsPrompt::Notice(Board,*User);
        return;
    }
}
