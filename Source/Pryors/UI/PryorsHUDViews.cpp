#include "PryorsHUDViews.h"
#include "PryorsMinimap.h"
#include "PryorsPaperMap.h"
#include "TextureResource.h"
#include "PryorsPlayerState.h"
#include "PryorsMaps.h"
#include "PryorsCity.h"
#include "PryorsHUDPen.h"
#include "PryorsChart.h"
#include "PryorsHeistMap.h"
#include "PryorsMatinePlan.h"
#include "PryorsBlock.h"
#include "PryorsAlpha.h"
#include "PryorsPracticeCargo.h"
#include "PryorsConnection.h"
#include "PryorsTrade.h"
#include "PryorsPings.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsCar.h"
#include "EngineUtils.h"

namespace PryorsHUDCanvas
{
    const TCHAR* District(const UWorld* World,const FVector& Position)
    {
        const double X=Position.X*.01,Y=FMath::Abs(Position.Y)*.01;
        if (PryorsMaps::IsTwin(World))
            return Position.Y>0 ? TEXT("Gaia") : TEXT("Porto");
        if (PryorsMaps::IsMarina(World))
        {
            // Marina plan axes, turned 19.65 degrees from the world.
            const double East=X+180.,South=Position.Y*.01-1012.;
            const double U=East*.94174+South*.33633,V=South*.94174-East*.33633;
            return V>284 ? TEXT("Peninsula") : U>250 ? TEXT("Hillside") : TEXT("Marina");
        }
        if (Position.Y>88000) return TEXT("Marina");
        if (Position.Y>50000 && X<-425) return TEXT("Middle Island");
        if (Position.Y>50000) return TEXT("Gaia");
        if (Position.Y>26000) return TEXT("Porto");
        if (X>=163 && Y<18) return TEXT("Deck");
        if (X>=147 && Y<61) return TEXT("Loading Dock");
        if (X>112 || Y>202) return TEXT("Waterfront");
        if (X<-114 && Y>=102 && Y<128)
            return Position.Y<0 ? TEXT("West Garage") : TEXT("East Garage");
        if (X<-87) return TEXT("Avenue");
        if (X>=8 && X<15 && Y<18) return TEXT("Balcony");
        if (X>=-17 && X<8 && Y<13) return TEXT("Exchange");
        if (X>=-49 && X<8 && Y<15) return TEXT("Exchange Square");
        if (X>46 && Y<24) return TEXT("Fish Market");
        if (Y<24) return TEXT("Exchange Street");
        return Position.Y<0 ? TEXT("Downtown West") : TEXT("Downtown East");
    }

    namespace
    {
        void SheetTitle(const FHUDShapes& B,float X,float Y,const APryorsGameState& State,bool Table)
        {
            const float I=X+21;
            if (Table)
            {
                B.Line(I-11,Y-14,I+11,Y-14,Sand,3);
                for (int Sign : {-1,1})
                {
                    B.Line(I+11*Sign,Y-14,I+9*Sign,Y+1,Sand,3);
                    B.Line(I+9*Sign,Y+1,I,Y+7,Sand,3);
                    B.Line(I+11*Sign,Y-10,I+18*Sign,Y-10,Sand,3);
                    B.Line(I+18*Sign,Y-10,I+16*Sign,Y-2,Sand,3);
                    B.Line(I+16*Sign,Y-2,I+9*Sign,Y,Sand,3);
                }
                B.Box(I-1.5f,Y+6,3,9,Sand);
                B.Box(I-9,Y+14,18,3,Sand);
            }
            else
            {
                for (int J=0;J<4;++J)
                {
                    float U=X+4+J*11,V=Y-12-5*(J%2);
                    B.Box(U,V,2.7f,30,Sand);
                    if (J==3) break;
                    for (int Off : {0,29}) B.Line(U,V+Off,U+11,V+Off+(J%2 ? 5 : -5),Sand,2.6f);
                }
            }
            B.SayTitle(Table ? TEXT("Scoreboard") : PryorsMaps::Name(State.GetWorld()),X+58,Y,48,Paper,700);
            B.Say(TEXT("Open city"),X+956,Y,31,Sand,225,2);
        }

        void Direction(const FHUDShapes& B,float X,float Y,float Angle,float Size)
        {
            const FVector2D V=FVector2D(0,-Size).GetRotated(Angle);
            const FVector2D Tip=FVector2D(X,Y)+V;
            B.Shape(X,Y,Size+3,false,Night);
            for (float S : {-1.f,1.f})
            {
                const auto Edge=FVector2D(X,Y)+V.GetRotated(S*140.f);
                B.Line(Tip.X,Tip.Y,Edge.X,Edge.Y,Paper,2.6f);
                B.Line(Edge.X,Edge.Y,X-V.X*.34,Y-V.Y*.34,Paper,2.6f);
            }
        }

        // Solid white arrow with a dark edge, readable over the light streets.
        void MiniArrow(const FHUDShapes& B,const FVector2D& At,float Angle)
        {
            const auto Draw=[&](float Tip,float Side,float Tail,float Notch,const FLinearColor& Tint)
            {
                const auto P=[&](float X,float Y) { return At+FVector2D(X,Y).GetRotated(Angle); };
                for (const float S : {-1.f,1.f})
                    FHUDPen{B}.Fan({P(0,-Tip),P(S*Side,Tail),P(0,Notch)},Tint,Tint);
            };
            Draw(14,10.5f,11.5f,6.5f,Night);
            Draw(10,7.5f,8,4,Paper);
        }

        void KeyIcon(const FHUDShapes& B,float X,float Y,int Type,FLinearColor C)
        {
            if (Type==2 && B.MapIcon(EMapIcon::Car,X,Y,24)) return;
            if (Type==3 && B.MapIcon(EMapIcon::Luggage,X,Y,24)) return;
            if (Type==0) Direction(B,X,Y,35,11);
            if (Type==1)
            {
                B.Ring(X,Y-6,4,C,2);
                B.Line(X-8,Y+8,X-6,Y+3,C,2); B.Line(X-6,Y+3,X+6,Y+3,C,2); B.Line(X+6,Y+3,X+8,Y+8,C,2);
            }
            if (Type==2)
            {
                B.Frame(X-11,Y-3,22,9,C,2);
                B.Line(X-8,Y-3,X-5,Y-8,C); B.Line(X+8,Y-3,X+5,Y-8,C); B.Line(X-5,Y-8,X+5,Y-8,C);
                for (int S : {-1,1}) B.Shape(X+S*6,Y+6,3,false,C);
            }
            if (Type==3)
            {
                B.Frame(X-10,Y-6,20,14,C,2); B.Frame(X-4,Y-10,8,6,C,2); B.Line(X-9,Y,X+9,Y,C,2);
            }
            if (Type==4) { B.Ring(X,Y,9,C,2); B.Shape(X,Y,3,false,C); }
        }
    }

    FTeamOverlay::FTeamOverlay(const APryorsCharacter& Player,const APryorsGameState& State,bool IncludeAllies)
        : Markers(PryorsPings::Active(Player))
    {
        // Player states stay relevant even when a distant pawn is culled.
        if (State.bCity && !State.Block)
            for (const APlayerState* Entry : State.PlayerArray)
                if (const auto* Suspect=Cast<APryorsPlayerState>(Entry);
                    Suspect && Suspect!=Player.GetPlayerState() && Suspect->IsMostWanted())
                    MostWanted.Add(Suspect->WantedLocation);
        if (!IncludeAllies) return;
        for (TActorIterator<APryorsCharacter> It(Player.GetWorld());It;++It)
            if (*It!=&Player && (State.bCity ? PryorsPings::AreAllies(Player,**It) : It->East()==Player.East()))
                Allies.Add(*It);
    }

    void DrawYard(const FHUDShapes& B,const APryorsCharacter& Player,const APryorsPlayerController& PC,const FTeamOverlay& Team)
    {
        using namespace PryorsMatinePlan;
        const auto Config=PryorsMinimap::Read();
        if (!Config.Visible) return;
        const float L=MiniColumn::L,T=MiniColumn::T,W=MiniColumn::W*Config.Scale,H=MiniColumn::H*Config.Scale;
        // The whole yard, with the screen at the top.
        const auto View=Hill::Fit(W,H,16); // Includes the rotated arrow at minimum HUD scale.
        const auto At=[&](double X,double Y)
        {
            const FSpot Q=View.Map(X,Y);
            return FVector2D(L+Q.X,T+Q.Y);
        };
        const auto Block=[&](double X,double Y,double Wide,double Deep,double Turn,const FLinearColor& Tint)
        {
            const FHouse Place{X,Y,Turn};
            TArray<FVector2D> Corners;
            for (const auto& [A,D] : {TPair<double,double>(-1,-1),TPair<double,double>(1,-1),TPair<double,double>(1,1),TPair<double,double>(-1,1)})
            {
                const FSpot P=PryorsMatinePlan::At(Place,A*Wide/2,D*Deep/2);
                Corners.Add(At(P.X,P.Y));
            }
            const auto Shade=Tint.CopyWithNewOpacity(Tint.A*Config.Opacity);
            FHUDPen{B}.Fan(Corners,Shade,Shade);
        };
        B.Panel(L,T,W,H,Paint(0x262a33,.65f*Config.Opacity),3);
        const auto Ground=Paint(0x8f8878,.92f),House=Paint(0xd8d3c6),Line=Paint(0xb9b2a1);
        Block((Left+Right)/2,(Near+Far)/2,Right-Left-4,Far-Near-4,0,Ground);
        const auto Stroke=[&](const auto& A,const auto& D,double Width,const FLinearColor& Tint)
        {
            const auto U=At(A.X,A.Y),V=At(D.X,D.Y);
            B.Line(U.X,U.Y,V.X,V.Y,Tint.CopyWithNewOpacity(Tint.A*Config.Opacity),Width);
        };
        // Trace the actual concave perimeter. A fan would paint across the two joins.
        for (int I=0;I<Hill::Count;++I)
            Stroke(Hill::Edge[I],Hill::Edge[(I+1)%Hill::Count],1,Line);
        for (int I=1;I<UE_ARRAY_COUNT(Hill::Climb);++I)
            Stroke(Hill::Climb[I-1],Hill::Climb[I],View.Scale*Hill::PathWidth,House);
        for (const auto& Deck:Hill::Decks)
            Block((Deck.X0+Deck.X1)/2,(Deck.Y0+Deck.Y1)/2,Deck.X1-Deck.X0,Deck.Y1-Deck.Y0,0,House);
        for (const auto& Flight:Hill::Flights)
            Block((Flight.X0+Flight.X1)/2,(Flight.Y0+Flight.Y1)/2,std::abs(Flight.X1-Flight.X0),Flight.Y1-Flight.Y0,0,Line);
        const auto SandCentre=At(Ring.X,Ring.Y);
        B.Ring(SandCentre.X,SandCentre.Y,Hill::SandRadius*View.Scale,Paper.CopyWithNewOpacity(Config.Opacity),1.5f);
        for (int32 I=0;I<Bays;++I) Block(Bay(I).X-Pitch/2,Bay(I).Y,.35,5,0,Line);
        for (int32 Row=0;Row<Rows;++Row) Block(Post(Row,Columns).X,Bay(Row*Columns).Y,.35,5,0,Line);
        Block(Bar.X,Bar.Y,BarWide,BarDeep,Bar.Turn,House);
        Block(Booth.X,Booth.Y,2.8,2.6,Booth.Turn,House);
        Block(Screen.X,Screen.Y,ScreenWide,1.6,0,Paper);
        const auto Inside=[&](const FVector& Where)
        {
            const auto Q=At(Where.Y/100,Where.X/100);
            return FVector2D(FMath::Clamp(Q.X,double(L+10),double(L+W-10)),FMath::Clamp(Q.Y,double(T+10),double(T+H-10)));
        };
        for (TActorIterator<APryorsCar> It(Player.GetWorld());It;++It)
        {
            if (Player.Ride==*It) continue;
            const auto Q=Inside(It->GetActorLocation());
            B.MapIcon(EMapIcon::Car,Q.X,Q.Y,16,true);
        }
        for (const auto* Ally : Team.Allies)
        {
            const auto Q=Inside(Ally->Ride ? Ally->Ride->GetActorLocation() : Ally->GetActorLocation());
            B.Shape(Q.X,Q.Y,6,false,Night);
            B.Shape(Q.X,Q.Y,4,false,Mint);
        }
        const AActor& Mover=Player.Ride ? static_cast<const AActor&>(*Player.Ride) : Player;
        MiniArrow(B,Inside(Mover.GetActorLocation()),Mover.GetActorRotation().Yaw);
        for (const auto& M : Team.Markers)
        {
            const auto Q=Inside(M.Point);
            const auto C=M.bOwn ? Sea : Mint;
            B.Shape(Q.X,Q.Y,7,false,Night);
            B.Ring(Q.X,Q.Y,6,C,2.3f);
            B.Shape(Q.X,Q.Y,2.8f,false,C);
        }
    }

    void DrawChart(const FHUDShapes& B,UTexture2D* Map,const APryorsCharacter& Player,
        const APryorsPlayerController& PC,const APryorsGameState& State,const FObjective& Target,
        const FTeamOverlay& Team,bool Mini)
    {
        const FPryorsChart Chart(B.Canvas.SizeX,B.Canvas.SizeY,false,State.bCity && !State.Block,false,Player.GetWorld());
        const FVector Loc=Player.GetActorLocation();
        const auto Config=PryorsMinimap::Read();
        if (Mini && !Config.Visible) return;
        const float W=Mini ? MiniColumn::W*Config.Scale : Chart.W,H=Mini ? MiniColumn::H*Config.Scale : Chart.H;
        const float L=Mini ? MiniColumn::L : Chart.L,T=Mini ? MiniColumn::T : Chart.T;
        if (State.Block && Mini)
        {
            const FPryorsChart Dock(B.Canvas.SizeX,B.Canvas.SizeY,true);
            const auto XY=[&](FVector Pos)
            {
                auto Q=Dock.Project(Pos);
                return FVector2D(L+(Q.X-Dock.L)*W/Dock.W,T+(Q.Y-Dock.T)*H/Dock.H);
            };
            B.Box(L,T,W,H,Paint(0x7d817f,Config.Opacity));
            B.Box(L,T+H*.09f,W,H*.195f,Paint(0x495969,Config.Opacity));
            B.Box(L+W*.48f,T+H*.39f,W*.04f,H*.22f,Faint.CopyWithNewOpacity(Config.Opacity));
            B.Box(L+W*.27f,T+H*.73f,W*.43f,H*.18f,Paint(0xc5b6a2,Config.Opacity));
            B.Box(L+W*.86f,T+H*.65f,W*.13f,H*.14f,Paint(0xdacdb6,Config.Opacity));
            B.Frame(L,T,W,H,Faint.CopyWithNewOpacity(Config.Opacity));
            if (Config.Locations && !State.Block->bHome && PryorsAlpha::Equips(Player.GetWorld()))
            {
                const auto Truck=XY(FPryorsBlock::Origin+PryorsAlpha::SalePoints[0]+PryorsAlpha::CounterOffset);
                const float TX=FMath::Clamp(float(Truck.X),L+9,L+W-9),TY=FMath::Clamp(float(Truck.Y),T+9,T+H-9);
                B.Shape(TX,TY,8,false,Night);
                B.Ring(TX,TY,8,Sand,1.5f);
                B.Say(TEXT("$"),TX,TY,13,Sand,16,1);
                const auto Safe=XY(FPryorsBlock::Origin+PryorsPracticeCargo::SafePoint);
                const float SX=FMath::Clamp(float(Safe.X),L+9,L+W-9),SY=FMath::Clamp(float(Safe.Y),T+9,T+H-9);
                B.Shape(SX,SY,8,false,Night);
                B.Ring(SX,SY,8,Mint,1.5f);
                B.Say(TEXT("S"),SX,SY,12,Mint,16,1);
            }
            const auto A=XY(Target.Point);
            if (!B.MapIcon(Target.Icon,A.X,A.Y,16,true)) B.Ring(A.X,A.Y,7,Sand,2,4);
            const auto Q=XY(Loc);
            Direction(B,Q.X,Q.Y,90+Player.GetActorRotation().Yaw,9);
            for (const auto& M : Team.Markers)
            {
                const auto Dot=XY(M.Point);
                const float PX=FMath::Clamp(float(Dot.X),L+6,L+W-6),PY=FMath::Clamp(float(Dot.Y),T+6,T+H-6);
                B.Shape(PX,PY,7,false,Night);
                B.Ring(PX,PY,6,Sea,2);
                B.Shape(PX,PY,2,false,Sea);
            }
            return;
        }
        // Use the same transform for landmarks, teammates and the chart's texture coordinates.
        const float Span=Chart.Bay ? Chart.Span : 48000.f;
        const float West=Chart.Bay ? Chart.West : -24000.f,North=Chart.Bay ? Chart.North : 19000.f;
        const float Depth=Span*368.f/480.f;
        const float Yaw=Player.GetActorRotation().Yaw;
        const float Rotation=Mini && Config.Rotate ? -Yaw : 0;
        const double Pixels=W/(Config.Range*100.);
        const FVector2D Mid(L+W*.5,T+H*.5);
        const auto Origin=Config.Center ? Mid : Mid+FVector2D(0,H*.2).GetRotated(Yaw+Rotation);
        const auto Point=[&](const FVector& A)
        {
            if (!Mini) return Chart.Project(A);
            return Origin+FVector2D(A.Y-Loc.Y,Loc.X-A.X).GetRotated(Rotation)*Pixels;
        };
        const auto In=[&](const FVector2D& Q)
        {
            return Q.X>L+9 && Q.X<L+W-9 && Q.Y>T+9 && Q.Y<T+H-9;
        };
        const auto Edge=[&](FVector2D Q)
        {
            const auto Start=Mini ? Origin : Mid;
            const auto D=Q-Start;
            const double DX=D.X<0 ? Start.X-L-11 : L+W-11-Start.X;
            const double DY=D.Y<0 ? Start.Y-T-11 : T+H-11-Start.Y;
            return Start+D/FMath::Max3(1.,FMath::Abs(D.X)/DX,FMath::Abs(D.Y)/DY);
        };
        if (!Mini)
        {
            B.Veil(L+478,T-132,753,1190);
            SheetTitle(B,L,T-60,State,false);
        }
        if (Mini)
        {
            auto* Plate=Chart.Bay && PryorsMaps::IsTwin(Player.GetWorld()) ? PryorsPaperMap::MiniChart(PC) : nullptr;
            if (Plate) Map=Plate;
            else B.Panel(L,T,W,H,Paint(0x262a33,.65f*Config.Opacity),3);
            if (Map && Map->GetResource())
            {
                // Rotate the sampling window only. Clip unbounded charts before their UVs can wrap.
                const auto UV=[&](FVector2D P)
                {
                    const auto Delta=(P-Origin).GetRotated(-Rotation)/Pixels;
                    return FVector2D((Loc.Y-West+Delta.X)/Span,(North-Loc.X+Delta.Y)/Depth);
                };
                using FPolygon=TArray<FVector2D,TInlineAllocator<12>>;
                FPolygon Corners={{L+3,T},{L+W-3,T},{L+W,T+3},{L+W,T+H-3},
                    {L+W-3,T+H},{L+3,T+H},{L,T+H-3},{L,T+3}};
                if (!Plate)
                    for (int Side=0;Side<4 && Corners.Num();++Side)
                    {
                        const auto Distance=[&](FVector2D P)
                        {
                            const auto Coord=UV(P);
                            const double Value=Side<2 ? Coord.X : Coord.Y;
                            return Side%2 ? 1.-Value : Value;
                        };
                        FPolygon Clipped;
                        auto Previous=Corners.Last();
                        double A=Distance(Previous);
                        for (const auto& Current:Corners)
                        {
                            const double D=Distance(Current);
                            if ((A>=0)!=(D>=0)) Clipped.Add(Previous+(Current-Previous)*(A/(A-D)));
                            if (D>=0) Clipped.Add(Current);
                            Previous=Current;
                            A=D;
                        }
                        Corners=MoveTemp(Clipped);
                    }
                FCanvasTriangleItem Tile(Mid,Mid,Mid,Map->GetResource());
                Tile.BlendMode=SE_BLEND_Translucent;
                Tile.TriangleList.Reset(Corners.Num());
                for (int I=2;I<Corners.Num();++I)
                {
                    auto& Tri=Tile.TriangleList.AddDefaulted_GetRef();
                    Tri.V0_Pos=Corners[0]*B.Scale; Tri.V1_Pos=Corners[I-1]*B.Scale; Tri.V2_Pos=Corners[I]*B.Scale;
                    Tri.V0_UV=UV(Corners[0]); Tri.V1_UV=UV(Corners[I-1]); Tri.V2_UV=UV(Corners[I]);
                    Tri.V0_Color=Tri.V1_Color=Tri.V2_Color=FLinearColor(1,1,1,Config.Opacity);
                }
                if (Tile.TriangleList.Num()) B.Canvas.DrawItem(Tile);
            }
            if (Plate) PryorsPaperMap::MiniPaper(B,PC,L,T,W,H,Config.Opacity);
            if (Chart.Bay && Config.Locations)
                PryorsPaperMap::DrawMiniLocations(B,Player,PC,Point,In,Rotation,Config.Opacity);
        }
        else
        {
            B.Box(L-3,T-3,W+6,H+6,Paint(0x081421,.65f));
            if (Map)
            {
                B.HUD.DrawTexture(Map,L*B.Scale,T*B.Scale,W*B.Scale,H*B.Scale,0,0,1,1,Paper);
                B.Box(L,T,W,H,Night.CopyWithNewOpacity(.24f));
            }
            B.Frame(L,T,W,H,Paper.CopyWithNewOpacity(.55f),1);
        }
        if (!Mini)
        {
            const auto Place=[&](float A,float D,float Size,const TCHAR* Caption,EMapIcon Icon=EMapIcon::None)
            {
                const float X=L+A*W,Y=T+D*H;
                B.Box(X-Size/2,Y-15,Size,30,Night.CopyWithNewOpacity(.90f));
                const bool HasIcon=B.MapIcon(Icon,X-Size*.5f+14,Y,18);
                B.Say(Caption,X+(HasIcon ? 9 : 0),Y,19,Paper,Size-(HasIcon ? 28 : 10),1);
            };
            if (Chart.Bay)
            {
                const auto Mark=[&](double X,double Y,float Size,const TCHAR* Caption,EMapIcon Icon=EMapIcon::None)
                {
                    Place((Y*100-Chart.West)/Chart.Span,(Chart.North-X*100)/Depth,Size,Caption,Icon);
                };
                if (PryorsMaps::IsMarina(Player.GetWorld()))
                {
                    Mark(-345,1125,90,TEXT("Dock"),EMapIcon::Luggage); Mark(-180,960,99,TEXT("Marina"));
                    Mark(150,1080,96,TEXT("Hillside")); Mark(-350,1520,115,TEXT("Peninsula"));
                }
                else
                {
                    Mark(390,-430,88,TEXT("Porto"));
                    Mark(390,430,85,TEXT("Gaia"));
                    const auto* World=Player.GetWorld();
                    for (int32 I=0;I<PryorsMaps::Counters(World);++I)
                    {
                        const auto At=PryorsMaps::Quay(World,I).TransformPosition(PryorsCity::Exchange);
                        const auto Q=Chart.Project(At);
                        // Keep the sale pin clear above the counter and point back to it.
                        B.Line(Q.X,Q.Y,Q.X,Q.Y+18,Paper,2);
                        Place((Q.X-L)/W,(Q.Y+33-T)/H,76,TEXT("Dock"),EMapIcon::Luggage);
                    }
                }
            }
            else
            {
            Place(.64f,.06f,90,TEXT("Ferry"),EMapIcon::Ferry); Place(.69f,.27f,96,TEXT("Market"));
            Place(.37f,.54f,92,TEXT("Exchange")); Place(.13f,.89f,84,TEXT("West")); Place(.87f,.89f,107,TEXT("East"));
            }
            const float A=L+689;
            B.Say(Target.Task,A,T+54,30,Sand,270);
            B.Say(FString::Printf(TEXT("%s  ·  %.0f m"),*Target.Detail,FVector::Dist(Loc,Target.Point)*.01),A,T+95,20,Faint,270);
            if (Chart.Bay) DrawHeistMap(B,Chart,Player,PC);
            if (State.bCity) PryorsTrade::DrawMap(B,PC,Loc,L,T);
            else
            {
                const TCHAR* Captions[]={TEXT("You"),TEXT("Team"),TEXT("Vehicle"),TEXT("Bag"),TEXT("Ping")};
                for(int J=0;J<5;++J)
                {
                    KeyIcon(B,A+12,T+159+49*J,J,J==4 ? Sea : Paper);
                    B.Say(Captions[J],A+40,T+159+49*J,23,Paper);
                }
            }
            B.SayNote(TEXT("Open city  ·  The game keeps running"),
                L,T+551,19,Faint,706);
            B.Frame(L+743,T+522,213,56,Faint);
            B.Say(TEXT("Back to match"),L+849,T+550,21,Paper,190,1);
        }
        const auto Symbol=[&](const FVector& Pos,int Kind,FLinearColor Tint)
        {
            const auto Q=Point(Pos);
            if (!In(Q)) return;
            const auto Icon=Kind==2 ? EMapIcon::Car : Kind==3 ? EMapIcon::Luggage : EMapIcon::None;
            if (B.MapIcon(Icon,Q.X,Q.Y,Mini ? 16.f : 24.f,true)) return;
            if (Mini)
            {
                B.Shape(Q.X,Q.Y,6,Kind==2,Night);
                B.Shape(Q.X,Q.Y,4,Kind==2,Tint);
            }
            else
            {
                B.Shape(Q.X,Q.Y,16,false,Night);
                B.Ring(Q.X,Q.Y,16,Tint);
                KeyIcon(B,Q.X,Q.Y,Kind,Tint);
            }
        };
        if (!State.bCity)
            for (TActorIterator<APryorsCar> It(Player.GetWorld());It;++It)
                if (It->bEast==Player.East()) Symbol(It->GetActorLocation(),2,Paper);
        for (const auto* Ally : Team.Allies)
            if (!Ally->Out()) Symbol(Ally->GetActorLocation(),1,Mint);
        for (const FVector& At : Team.MostWanted)
        {
            const auto Q=Point(At);
            if (!In(Q)) continue;
            const float Radius=Mini ? 7.f : 11.f;
            B.Shape(Q.X,Q.Y,Radius+1,false,Night);
            B.Ring(Q.X,Q.Y,Radius,Alarm,2);
            B.Shape(Q.X,Q.Y,Radius*.45f,false,Paper);
        }
        if (!Mini && !State.bCity && !State.bLocked && !Player.HasCase() &&
            (Target.Icon!=EMapIcon::Luggage || !B.MapAtlas))
            Symbol((State.Cargo || State.Courier) ? State.Beacon : State.Bag,3,Sand);
        if (!Mini || Target.bActive)
        {
            const auto Goal=Edge(Point(Target.Point));
            const bool bGoalIcon=B.MapIcon(Target.Icon,Goal.X,Goal.Y,Mini ? 16.f : 24.f,true);
            if (!bGoalIcon && Mini)
                for (const auto& [R,Tint] : {TPair<float,FLinearColor>(10.6f,Night),TPair<float,FLinearColor>(7.8f,Sand)})
                    FHUDPen{B}.Fan({Goal+FVector2D(0,-R),Goal+FVector2D(R,0),Goal+FVector2D(0,R),Goal+FVector2D(-R,0)},Tint,Tint);
            else if (!bGoalIcon)
            {
                B.Shape(Goal.X,Goal.Y,13,true,Night);
                B.Ring(Goal.X,Goal.Y,11,Sand,2.5f,4);
                B.Shape(Goal.X,Goal.Y,2,false,Sand);
            }
        }
        if (!Player.Out())
        {
            const auto Q=Edge(Point(Loc));
            if (Mini) MiniArrow(B,Q,Yaw+Rotation);
            else Direction(B,Q.X,Q.Y,Player.GetActorRotation().Yaw,12);
        }
        for (const auto& M : Team.Markers)
        {
            const auto Q=Edge(Point(M.Point));
            const auto C=M.bOwn ? Sea : Mint;
            const float R=Mini ? 6 : 11;
            const float Wave=FMath::Frac(float(M.ExpiresAt-Player.Clock()));
            B.Shape(Q.X,Q.Y,R+1,false,Night);
            B.Ring(Q.X,Q.Y,R,C,2.3f);
            B.Shape(Q.X,Q.Y,R*.47f,false,C);
            if (Wave>0) B.Ring(Q.X,Q.Y,R*(2-Wave),C.CopyWithNewOpacity(Wave),1.6f);
            if (!Mini)
            {
                const float TX=FMath::Clamp(float(Q.X),L+85,L+W-85);
                float TY=Q.Y<T+52 ? Q.Y+35 : Q.Y-35;
                const FVector2D Names[]={{.64,.06},{.69,.27},{.37,.54},{.13,.89},{.87,.89}};
                for (const auto& Name : Names)
                    if (FMath::Abs(TX-L-Name.X*W)<136 && FMath::Abs(TY-T-Name.Y*H)<35)
                    {
                        const float Other=Q.Y+(TY<Q.Y ? 35.f : -35.f);
                        if (Other>T+15 && Other<T+H-15) TY=Other;
                    }
                B.Box(TX-82,TY-15,164,30,Night.CopyWithNewOpacity(.92f));
                B.Say(FString::Printf(TEXT("%s  ·  %.0f m"),M.bOwn ? TEXT("You") : *M.Author,
                    FVector::Dist(Loc,M.Point)/100),TX,TY,18,C,152,1);
            }
        }
    }

}
