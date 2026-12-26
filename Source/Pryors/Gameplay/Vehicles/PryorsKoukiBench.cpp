#include "PryorsKoukiBench.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "Components/LineBatchComponent.h"
#include "PryorsKoukiWorkshop.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodPlan.h"
#include "EngineUtils.h"

namespace PryorsKoukiBench
{
    using namespace PryorsNeighbourhoodPlan;

    constexpr double Radius=90;

    // Ground coordinates are relative to the bay, independent of furniture and aim.
    template<class Visitor>
    static bool Circles(const FHome& House,Visitor Visit)
    {
        const auto& A=House.Workshop;
        if (A.X1<=A.X0) return false;
        const double X=House.ShopTurn==0 ? A.X0+4.1 : A.X1-4.1;
        if (Visit(FVector(X*100,A.Y1*100-333,6),A)) return true;
        if (House.Data!=&BrickData) return false;
        const auto& R=House.Rooms.front();
        return Visit(FVector((R.X0+2.25)*100,(R.Y0+R.Y1)*50,6),FArea{R.X0,R.Y0,R.X1,R.Y1});
    }

    static bool Locate(const FHome& House,FVector Position,FVector& Target,FArea& Bay)
    {
        return Circles(House,[&](FVector At,FArea Area)
        {
            if (FVector::Dist2D(Position,At)>Radius || FMath::Abs(Position.Z-At.Z-90)>60) return false;
            Target=At;
            Bay=Area;
            return true;
        });
    }

    // Builds with the legacy bunker have layout data but no active residential plot.
    static const FHome* ActivePlot(UWorld* World=nullptr)
    {
#if __has_include("../Plantation/PryorsPlantationStations.h")
        if (World && APryorsHomeMode::Raiding(World)) return nullptr;
        return &Home[PryorsNeighbourhood::Chosen()];
#else
        return nullptr;
#endif
    }

    bool InCircle(FVector Position,FVector& Target)
    {
        FArea Bay{};
        const auto* Plot=ActivePlot();
        return Plot && Locate(*Plot,Position,Target,Bay);
    }

    void DrawCircles(UWorld& World,FVector Position)
    {
        auto* Lines=World.GetLineBatcher(UWorld::ELineBatcherType::World);
        const auto* Plot=ActivePlot(&World);
        if (!Lines || !Plot) return;
        Circles(*Plot,[&](FVector At,FArea)
        {
            const double D=FVector::Dist2D(Position,At);
            if (D>1600 || FMath::Abs(Position.Z-At.Z)>220) return false;
            const FLinearColor Ink=D<=Radius ? FLinearColor(1.f,.68f,.08f) : FLinearColor(1.f,.95f,.8f);
            FVector Start=At+FVector(Radius,0,0);
            for (int I=1;I<=64;++I)
            {
                const double Angle=2*UE_DOUBLE_PI*I/64;
                const FVector End=At+FVector(FMath::Cos(Angle),FMath::Sin(Angle),0)*Radius;
                Lines->DrawLine(Start,End,Ink,SDPG_World,3.f);
                Start=End;
            }
            return false;
        });
    }

    static bool Inside(const FArea& Bay,const FTransform& Pose)
    {
        if (FMath::Abs(Pose.GetLocation().Z)>120) return false;
        const FVector Extent=APryorsCar::FleetExtent(APryorsCar::KoukiVariant);
        for (double X:{-Extent.X,Extent.X}) for (double Y:{-Extent.Y,Extent.Y})
        {
            const FVector Corner=Pose.TransformPosition(FVector(X,Y,0));
            if (Corner.X<Bay.X0*100 || Corner.X>Bay.X1*100 || Corner.Y<Bay.Y0*100 || Corner.Y>Bay.Y1*100) return false;
        }
        return true;
    }

    static bool LiftPose(const FHome& House,const FArea& Bay,FTransform& Pose)
    {
        auto Place=[&](double X,double Y,double Yaw)
        {
            if (X<Bay.X0 || X>Bay.X1 || Y<Bay.Y0 || Y>Bay.Y1) return false;
            // The nose points towards the floor circle. Keep the parked ground height and scale.
            Pose.SetLocation(FVector(X*100,Y*100,Pose.GetLocation().Z));
            Pose.SetRotation(FRotator(0,Yaw+180,0).Quaternion());
            return Inside(Bay,Pose);
        };
        if (House.Data==&BrickData)
        {
            for (const auto& M:House.Data->Meshes)
                if (FCStringAnsi::Strstr(M.Name,"/SM_CarLift") && Place(M.X,M.Y,M.Turn)) return true;
            return false;
        }
        FVector2D Sum=FVector2D::ZeroVector;
        int Posts=0;
        for (const auto& Group:House.Yard)
            for (const auto& Part:Group)
                if (Part.Kind==EThing::CarPost)
                {
                    Sum+=FVector2D(Part.X0+Part.X1,Part.Y0+Part.Y1)*.5;
                    if (++Posts==2) return Place(Sum.X*.5,Sum.Y*.5,House.ShopTurn);
                }
        return false;
    }

    bool CanUse(APryorsPlayerController& PC,APryorsCar& Car)
    {
        auto* World=PC.GetWorld();
        const auto* Player=Cast<APryorsCharacter>(PC.GetPawn());
        if (!World || !World->GetAuthGameMode<APryorsHomeMode>() ||
            !Player || !Player->OnFootNow() || Car.GetOwner()!=&PC || Car.FleetIndex()!=APryorsCar::KoukiVariant ||
            Car.Driver || Car.Seats() || Car.HasRemainingRiders() || Car.IsAirborne() || Car.IsOverturned() ||
            FMath::Abs(Car.Speed)>1.f || Car.ExitSpeedCmSec()>1.) return false;
        FVector Target;
        FArea Bay{};
        const auto* Plot=ActivePlot(World);
        return Plot && Locate(*Plot,Player->GetActorLocation(),Target,Bay) &&
            Inside(Bay,Car.GetActorTransform());
    }

    APryorsCar* Nearest(APryorsPlayerController& PC)
    {
        APryorsCar* Found=nullptr;
        double Best=DBL_MAX;
        for (TActorIterator<APryorsCar> It(PC.GetWorld());It;++It)
            if (CanUse(PC,**It))
            {
                const double Distance=It->GetSquaredDistanceTo(PC.GetPawn());
                if (Distance<Best) { Best=Distance; Found=*It; }
            }
        return Found;
    }

    bool Open(APryorsPlayerController& PC)
    {
        APryorsCar* Nearest=PryorsKoukiBench::Nearest(PC);
        if (!Nearest || Nearest->WorkshopOperator.IsValid()) return false;
        const auto* Plot=ActivePlot(PC.GetWorld());
        if (!Plot) return false;
        const auto& House=*Plot;
        FVector Target;
        FArea Bay{};
        const FTransform PoseBefore=Nearest->GetActorTransform();
        FTransform Lift=PoseBefore;
        if (!Locate(House,PC.GetPawn()->GetActorLocation(),Target,Bay) || !LiftPose(House,Bay,Lift)) return false;
        FCollisionQueryParams Query;
        Query.AddIgnoredActor(Nearest);
        if (APryorsCar::IsParkingBlocked(*PC.GetWorld(),Nearest->FleetIndex(),Lift.GetLocation(),Query,Lift.GetRotation()))
            return false;
        if (!Nearest->SetActorTransform(Lift,false,nullptr,ETeleportType::TeleportPhysics)) return false;
        PryorsKoukiWorkshop::Open(PC,*Nearest,false);
        if (Nearest->WorkshopOperator.Get()!=&PC)
        {
            Nearest->SetActorTransform(PoseBefore,false,nullptr,ETeleportType::TeleportPhysics);
            return false;
        }
        return true;
    }
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsKoukiBenchTest,"Pryors.Vehicles.KoukiBench",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FPryorsKoukiBenchTest::RunTest(const FString& Parameters)
{
    using namespace PryorsKoukiBench;
    FVector Target;
    FArea Bay{};
    for (const auto* House:{&FirstHome,&SecondHome})
        TestFalse(TEXT("No workshop on this plot"),Locate(*House,FVector(2860,1209,96),Target,Bay));
    const auto Check=[&](const FHome& House,FVector Player)
    {
        const bool bFound=Locate(House,Player,Target,Bay);
        TestTrue(TEXT("Inside ground circle"),bFound);
        if (!bFound) return;
        const FVector Centre((Bay.X0+Bay.X1)*50,(Bay.Y0+Bay.Y1)*50,73);
        FTransform Lift(FRotator(0,93,0),Centre);
        TestTrue(TEXT("Lift inside matching bay"),LiftPose(House,Bay,Lift));
        TestTrue(TEXT("Lift faces circle"),FVector::DotProduct(Lift.GetRotation().GetForwardVector(),Player-Lift.GetLocation())>0);
        TestTrue(TEXT("Parked inside"),Inside(Bay,FTransform(FRotator(0,37,0),Centre)));
        TestFalse(TEXT("Bumper outside"),Inside(Bay,FTransform(FVector(Bay.X0*100+100,Centre.Y,73))));
        TestFalse(TEXT("Below garage"),Inside(Bay,FTransform(Centre-FVector(0,0,1100))));
        TestFalse(TEXT("Beyond circle"),Locate(House,Player+FVector(100,0,0),Target,Bay));
    };
    Check(ThirdHome,FVector(2860,1209,96));
    Check(FourthHome,FVector(2860,1475,96));
    Check(RanchHome,FVector(-1980,1576,96));
    Check(BrickHome,FVector(-1755,369,96));
    Check(BrickHome,FVector(2854,1906,96));
    return true;
}
#endif
