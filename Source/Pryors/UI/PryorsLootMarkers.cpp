#include "PryorsLootMarkers.h"
#include "PryorsCaldera.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsGameState.h"
#include "PryorsInk.h"
#include "PryorsLootGesture.h"
#include "PryorsMaps.h"
#include "PryorsMarket.h"
#include "PryorsPortoJ1.h"
#include "PryorsPrompt.h"
#include "PryorsRoles.h"
#include "Heists/HeistCatalog.h"
#include "Heists/PryorsJewellerDisplay.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace PryorsLootMarkers
{
    namespace
    {
        struct FMarker
        {
            FVector2D Screen=FVector2D::ZeroVector;
            float Distance=0.f;
            float MaxDistance=750.f;
            bool bFocused=false;
        };

        // Smooth focus contraction for the currently targeted lootable object (local HUD only).
        struct FFocusAnim
        {
            FVector LastWorld=FVector::ZeroVector;
            double LastSeen=-10.;
            double StartTime=-10.;
        };

        bool IsLootableCache(const APryorsFieldCache& Cache,const APryorsCharacter& Runner)
        {
            if (Cache.Kind==APryorsFieldCache::Person || Cache.Kind==APryorsFieldCache::VehicleCargo) return false;
            if (Cache.bBare || !Cache.HoldsLoot()) return false;
            if (Cache.FurnitureIndex!=INDEX_NONE && BayHeists::IsControl(Cache.HeistSite,Cache.FurnitureIndex)) return false;
            if (Cache.HeistSite==36 && (Cache.FurnitureIndex==13 || Cache.FurnitureIndex==14 || Cache.FurnitureIndex>=17)) return false;
            if (Cache.InSight())
                return (Cache.FurnitureIndex==INDEX_NONE || PryorsRoles::CanRob(Runner)) && Cache.Shown().Num()>0;
            if (Cache.FurnitureState || Cache.OpeningUntil>0) return false;
            return Cache.FurnitureIndex!=INDEX_NONE ? PryorsRoles::CanRob(Runner) : (Cache.HeistSite<=-2 || Cache.HeistSite==INDEX_NONE);
        }

        void DrawDiamond(const PryorsHUDCanvas::FHUDShapes& Board,const FVector2D& Centre,float Radius,const FLinearColor& Color)
        {
            const float R=Radius*Board.Scale;
            const FVector2D C=Centre*Board.Scale;
            const FVector2D Top(C.X,C.Y-R);
            const FVector2D Right(C.X+R,C.Y);
            const FVector2D Bottom(C.X,C.Y+R);
            const FVector2D Left(C.X-R,C.Y);

            FCanvasTriangleItem Item(Top,Right,Bottom,GWhiteTexture);
            Item.BlendMode=SE_BLEND_Translucent;
            Item.TriangleList.Reset(2);

            FCanvasUVTri T;
            T.V0_UV=T.V1_UV=T.V2_UV=FVector2D::ZeroVector;
            T.V0_Color=T.V1_Color=T.V2_Color=Color;

            T.V0_Pos=Top; T.V1_Pos=Right; T.V2_Pos=Bottom;
            Item.TriangleList.Add(T);

            T.V0_Pos=Top; T.V1_Pos=Bottom; T.V2_Pos=Left;
            Item.TriangleList.Add(T);

            Board.Canvas.DrawItem(Item);
        }

        // Proposal 05 (Nítido + Tático, approved 1 January 2027): four sharp tapered diagonal ticks converging inward.
        void DrawConvergingTicks(const PryorsHUDCanvas::FHUDShapes& Board,const FVector2D& Centre,float FocusT,float NowSec)
        {
            if (FocusT<=.02f) return;
            const float S=Board.Scale;
            const FVector2D C=Centre*S;
            const float Breathe=FMath::Sin(NowSec*3.f)*.45f*FocusT;
            const float InnerR=(8.8f-2.3f*FocusT+Breathe)*S;
            const float OuterR=InnerR+(4.8f+2.0f*FocusT)*S;
            const float HalfW=(1.15f+.30f*FocusT)*S;
            const float Pad=1.15f*S;

            const FLinearColor OutlineCol=PryorsInk::Ink.CopyWithNewOpacity(.82f*FocusT);
            const FLinearColor FillCol(1.f,1.f,1.f,FocusT);

            FCanvasTriangleItem Item(FVector2D::ZeroVector,FVector2D::ZeroVector,FVector2D::ZeroVector,GWhiteTexture);
            Item.BlendMode=SE_BLEND_Translucent;
            Item.TriangleList.Reset(8);

            const auto AddTick=[&](float Angle,float ExtraPad,const FLinearColor& Color)
            {
                const float Cos=FMath::Cos(Angle),Sin=FMath::Sin(Angle);
                const FVector2D Dir(Cos,Sin),Normal(-Sin,Cos);
                const FVector2D Tip=C+Dir*(InnerR-ExtraPad);
                const FVector2D Base=C+Dir*(OuterR+ExtraPad);
                const FVector2D Wing=Normal*(HalfW+ExtraPad*.65f);

                FCanvasUVTri& T=Item.TriangleList.AddDefaulted_GetRef();
                T.V0_Pos=Tip;
                T.V1_Pos=Base+Wing;
                T.V2_Pos=Base-Wing;
                T.V0_UV=T.V1_UV=T.V2_UV=FVector2D::ZeroVector;
                T.V0_Color=T.V1_Color=T.V2_Color=Color;
            };

            constexpr float Angles[4]={UE_PI*.25f,UE_PI*.75f,UE_PI*1.25f,UE_PI*1.75f};
            for (float Angle : Angles) AddTick(Angle,Pad,OutlineCol);
            for (float Angle : Angles) AddTick(Angle,0.f,FillCol);
            Board.Canvas.DrawItem(Item);
        }
    }

    void Draw(const PryorsHUDCanvas::FHUDShapes& Board,const APryorsPlayerController& PC,
        const APryorsCharacter& Runner,const APryorsGameState& GS)
    {
        UWorld* World=Runner.GetWorld();
        if (!World || !Runner.OnFootNow() || Runner.Out() || Runner.Downed() || Runner.Surrendered() || Runner.HasCase()) return;
        const bool bBlock=GS.Block!=nullptr;
        const bool bCity=GS.bCity && !bBlock;
        if (!bBlock && !bCity) return;

        FVector Eye=FVector::ZeroVector;
        FRotator Look=FRotator::ZeroRotator;
        PC.GetPlayerViewPoint(Eye,Look);

        const float Width=Board.Canvas.SizeX/Board.Scale;
        const float Height=Board.Canvas.SizeY/Board.Scale;
        const FVector Here=Runner.GetActorLocation();
        const double Now=World->GetTimeSeconds();

        constexpr double CacheRange=750.;
        constexpr double LooseRange=500.;
        constexpr float FadeStart=420.f;
        constexpr float MinSpacing=22.f;
        constexpr int32 MaxMarkers=16;

        static FFocusAnim FocusAnim;
        float FocusT=0.f;

        TArray<FMarker> Markers;
        Markers.Reserve(24);

        const auto TryAdd=[&](const FVector& Point,double MaxRange,const AActor* IgnoreActor,bool bFocused)
        {
            const double DistSq=FVector::DistSquared(Here,Point);
            if (!bFocused && DistSq>FMath::Square(MaxRange)) return;
            FVector2D Pixel=FVector2D::ZeroVector;
            if (!PC.ProjectWorldLocationToScreen(Point,Pixel,true)) return;
            FVector2D Screen=Pixel/Board.Scale;
            if (Screen.X<24.f || Screen.X>Width-24.f || Screen.Y<48.f || Screen.Y>Height-48.f) return;
            if (!bFocused)
            {
                FCollisionQueryParams Trace(SCENE_QUERY_STAT(LootMarker),false,&Runner);
                if (IgnoreActor) Trace.AddIgnoredActor(IgnoreActor);
                if (World->LineTraceTestByChannel(Eye,Point,ECC_Visibility,Trace)) return;
                if (!Caldera::CanSee(Runner,Point)) return;
            }
            else
            {
                const double Gap=FMath::Max(.25,2.*World->GetDeltaSeconds());
                if (Now-FocusAnim.LastSeen>Gap || FVector::DistSquared(FocusAnim.LastWorld,Point)>2500.)
                    FocusAnim.StartTime=Now;
                FocusAnim.LastWorld=Point;
                FocusAnim.LastSeen=Now;
                FocusT=FMath::Clamp(float((Now-FocusAnim.StartTime)/.15),0.f,1.f);
                // Smooth ease-out so the ticks snap cleanly inward above the [E] prompt.
                FocusT=1.f-FMath::Square(1.f-FocusT);
                Screen.Y=FMath::Max(48.f,Screen.Y-20.f*FocusT);
            }
            Markers.Add({Screen,float(FMath::Sqrt(DistSq)),float(MaxRange),bFocused});
        };

        const bool bCanMarket=PC.SaleStart<0 && (bBlock || (bCity && PryorsMaps::IsTwin(World) && PryorsRoles::CanRob(Runner)));
        const bool bGallery=PortoJ1::Near(World,Here);
        const bool bCanJeweller=PC.SaleStart<0 && (bBlock || (bGallery && PryorsRoles::CanRob(Runner)));

        int32 FocusMarketSlot=INDEX_NONE;
        const APryorsJewellerDisplay* FocusDisplay=nullptr;
        const APryorsFieldCache* FocusCache=nullptr;
        int32 FocusProductId=0;

        if (bCanMarket)
        {
            FocusMarketSlot=APryorsMarket::Nearby(Runner);
            if (FocusMarketSlot!=INDEX_NONE)
                TryAdd(APryorsMarket::Focus(FocusMarketSlot,World),CacheRange,nullptr,true);
        }
        if (FocusMarketSlot==INDEX_NONE && bCanJeweller)
        {
            FocusDisplay=APryorsJewellerDisplay::Nearby(Runner);
            if (FocusDisplay)
                TryAdd(FocusDisplay->Focus(),LooseRange,FocusDisplay,true);
        }
        if (FocusMarketSlot==INDEX_NONE && !FocusDisplay)
        {
            FocusCache=APryorsFieldCache::Nearby(Runner,&FocusProductId);
            if (FocusCache && IsLootableCache(*FocusCache,Runner))
            {
                const bool bLootingNow=FocusCache->InSight() && PryorsLootGesture::Phase(Runner)>=0.;
                if (!bLootingNow)
                {
                    const FVector At=(FocusCache->InSight() && FocusProductId)
                        ? FocusCache->ProductCentre(FocusProductId)
                        : PryorsPrompt::Middle(*FocusCache);
                    TryAdd(At,CacheRange,FocusCache,true);
                }
            }
            else FocusCache=nullptr;
        }

        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
        {
            const APryorsFieldCache* Cache=*It;
            if (!Cache || Cache==FocusCache) continue;
            if (FVector::DistSquared(Here,Cache->GetActorLocation())>FMath::Square(CacheRange+220.)) continue;
            if (!IsLootableCache(*Cache,Runner)) continue;
            TryAdd(PryorsPrompt::Middle(*Cache),CacheRange,Cache,false);
        }

        if (bCanMarket)
        {
            TArray<FVector> RackPoints;
            APryorsMarket::NearbyRacks(Runner,CacheRange,RackPoints,FocusMarketSlot);
            for (const FVector& Point : RackPoints)
                TryAdd(Point,CacheRange,nullptr,false);
        }

        if (bCanJeweller)
        {
            for (TActorIterator<APryorsJewellerDisplay> It(World);It;++It)
            {
                const APryorsJewellerDisplay* Display=*It;
                if (!Display || Display==FocusDisplay || Display->IsTaken()) continue;
                TryAdd(Display->Focus(),LooseRange,Display,false);
            }
        }

        if (Markers.IsEmpty()) return;

        Markers.Sort([](const FMarker& A,const FMarker& B)
        {
            if (A.bFocused!=B.bFocused) return A.bFocused;
            return A.Distance<B.Distance;
        });

        TArray<FVector2D> Drawn;
        Drawn.Reserve(MaxMarkers);

        for (const FMarker& M : Markers)
        {
            if (Drawn.Num()>=MaxMarkers) break;
            if (!M.bFocused)
            {
                bool bTooClose=false;
                for (const FVector2D& Existing : Drawn)
                {
                    if (FVector2D::DistSquared(Existing,M.Screen)<FMath::Square(MinSpacing))
                    {
                        bTooClose=true;
                        break;
                    }
                }
                if (bTooClose) continue;
            }
            Drawn.Add(M.Screen);

            const float Fade=M.bFocused ? 1.f : (1.f-FMath::SmoothStep(FMath::Min(FadeStart,M.MaxDistance*.6f),M.MaxDistance,M.Distance));
            const float Alpha=M.bFocused ? 1.f : .78f*Fade;
            if (Alpha<=.04f) continue;

            const float T=M.bFocused ? FocusT : 0.f;
            const float Radius=3.7f+1.4f*T;
            const float Outline=1.45f;
            const FLinearColor CoreColor=M.bFocused
                ? FMath::Lerp(PryorsInk::Bone,FLinearColor::White,T).CopyWithNewOpacity(Alpha)
                : PryorsInk::Bone.CopyWithNewOpacity(Alpha);

            DrawDiamond(Board,M.Screen,Radius+Outline,PryorsInk::Ink.CopyWithNewOpacity(.84f*Alpha));
            DrawDiamond(Board,M.Screen,Radius,CoreColor);
            if (M.bFocused) DrawConvergingTicks(Board,M.Screen,T,float(Now));
        }
    }
}
