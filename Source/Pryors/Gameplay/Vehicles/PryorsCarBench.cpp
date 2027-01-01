#include "PryorsCarBench.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "PryorsInteraction.h"
#include "PryorsCarWorkshop.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodPlan.h"
#include "EngineUtils.h"

namespace PryorsCarBench
{
    using namespace PryorsNeighbourhoodPlan;

    static bool Locate(const FHome& House,FVector Position,FVector& Target,FArea& Bay,
        const FPryorsInteractionRay* Ray=nullptr)
    {
        const auto& Yard=House.Workshop;
        if (Yard.X1<=Yard.X0) return false;
        // Match the footprint used by the scenery. Either end remains reachable beside a parked car.
        auto TryBench=[&](double X,double Y,double Turn,FArea Area)
        {
            const FVector Centre(X*100,Y*100,120);
            const double BenchFacing=Turn==0 ? 1. : -1.;
            const FVector Delta=Position-Centre;
            if (Delta.X*BenchFacing<0 || FMath::Abs(Delta.Z)>100 ||
                FMath::Square(FMath::Max(0.,FMath::Abs(Delta.X)-42.))+
                FMath::Square(FMath::Max(0.,FMath::Abs(Delta.Y)-120.))>FMath::Square(180.)) return false;
            if (Ray && Ray->Score(Centre,FVector(42,120,80))==DBL_MAX) return false;
            Target=Centre;
            Bay=Area;
            return true;
        };
        if (House.Data==&BrickData)
        {
            const auto& Room=House.Rooms.front();
            for (const auto& M:House.Data->Meshes)
                if (FCStringAnsi::Strstr(M.Name,"/SM_Workbench") &&
                    TryBench(M.X,M.Y,M.Turn,M.X<Yard.X0 ? FArea{Room.X0,Room.Y0,Room.X1,Room.Y1} : Yard)) return true;
        }
        else
            for (const auto& Group:House.Yard)
                for (const auto& Part:Group)
                    if (Part.Kind==EThing::ToolBench &&
                        TryBench((Part.X0+Part.X1)*.5,(Part.Y0+Part.Y1)*.5,House.ShopTurn,Yard)) return true;
        return false;
    }

    bool AtBench(FVector Position,const FPryorsInteractionRay& Ray,FVector& Target)
    {
        FArea Bay{};
        return Locate(Home[PryorsNeighbourhood::Chosen()],Position,Target,Bay,&Ray);
    }

    bool BehindCar(UWorld& World,const FPryorsInteractionRay& Ray,FVector Target)
    {

        const double Score=Ray.Score(Target,FVector(42,120,80));
        const double Hit=Score>=Ray.Depth ? Score-Ray.Depth : Score;
        for (TActorIterator<APryorsCar> It(&World);It;++It)
            if (Ray.Score(It->GetActorLocation(),It->CollisionExtent(),It->GetActorQuat())<Hit) return true;
        return false;
    }

    static bool Inside(const FArea& Bay,const FTransform& Pose,int32 Model)
    {
        if (FMath::Abs(Pose.GetLocation().Z)>120) return false;
        const FVector Extent=APryorsCar::WorkshopExtent(Model);
        for (double X:{-Extent.X,Extent.X}) for (double Y:{-Extent.Y,Extent.Y})
        {
            const FVector Corner=Pose.TransformPosition(FVector(X,Y,0));
            if (Corner.X<Bay.X0*100 || Corner.X>Bay.X1*100 || Corner.Y<Bay.Y0*100 || Corner.Y>Bay.Y1*100) return false;
        }
        return true;
    }

    static bool LiftPose(const FHome& House,const FArea& Bay,FTransform& Pose,int32 Model)
    {
        auto Place=[&](double X,double Y,double Yaw)
        {
            if (X<Bay.X0 || X>Bay.X1 || Y<Bay.Y0 || Y>Bay.Y1) return false;
            // Keep the parked ground height and scale.
            Pose.SetLocation(FVector(X*100,Y*100,Pose.GetLocation().Z));
            Pose.SetRotation(FRotator(0,Yaw+180,0).Quaternion());
            return Inside(Bay,Pose,Model);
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
        if (!World || !World->GetAuthGameMode<APryorsHomeMode>() || APryorsHomeMode::Raiding(World) ||
            PryorsNeighbourhood::Vacant(PryorsNeighbourhood::ResidentIndex()) ||
            !Player || !Player->OnFootNow() || Car.GetOwner()!=&PC || !APryorsCar::IsFourWheeled(Car.FleetIndex()) ||
            Car.Driver || Car.Seats() || Car.HasRemainingRiders() || Car.IsAirborne() || Car.IsOverturned() ||
            FMath::Abs(Car.Speed)>1.f || Car.ExitSpeedCmSec()>1.) return false;
        FVector Target;
        FArea Bay{};
        return Locate(Home[PryorsNeighbourhood::Chosen()],Player->GetActorLocation(),Target,Bay) &&
            Inside(Bay,Car.GetActorTransform(),Car.FleetIndex());
    }

    APryorsCar* Nearest(APryorsPlayerController& PC)
    {
        APryorsCar* Found=nullptr;
        double Best=DBL_MAX;
        for (TActorIterator<APryorsCar> It(PC.GetWorld());It;++It)
            if (!It->WorkshopOperator.IsValid() && CanUse(PC,**It))
            {
                const double Distance=It->GetSquaredDistanceTo(PC.GetPawn());
                if (Distance<Best) { Best=Distance; Found=*It; }
            }
        return Found;
    }

    bool Open(APryorsPlayerController& PC)
    {
        APryorsCar* Nearest=PryorsCarBench::Nearest(PC);
        if (!Nearest || Nearest->WorkshopOperator.IsValid()) return false;
        const auto& House=Home[PryorsNeighbourhood::Chosen()];
        FVector Target;
        FArea Bay{};
        const FTransform PoseBefore=Nearest->GetActorTransform();
        FTransform Lift=PoseBefore;
        if (!Locate(House,PC.GetPawn()->GetActorLocation(),Target,Bay) || !LiftPose(House,Bay,Lift,Nearest->FleetIndex())) return false;
        FCollisionQueryParams Query;
        Query.AddIgnoredActor(Nearest);
        if (APryorsCar::IsParkingBlocked(*PC.GetWorld(),Nearest->FleetIndex(),Lift.GetLocation(),Query,Lift.GetRotation()))
            return false;
        if (!Nearest->SetActorTransform(Lift,false,nullptr,ETeleportType::TeleportPhysics)) return false;
        PryorsCarWorkshop::Open(PC,*Nearest,false);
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
    using namespace PryorsCarBench;
    FVector Target;
    FArea Bay{};
    for (const auto* House:{&FirstHome,&SecondHome})
        TestFalse(TEXT("No workshop on this plot"),Locate(*House,FVector(2860,1209,96),Target,Bay));
    const auto Check=[&](const FHome& House,FVector Player)
    {
        const bool bFound=Locate(House,Player,Target,Bay);
        TestTrue(TEXT("Within workbench reach"),bFound);
        if (!bFound) return;
        TestFalse(TEXT("Behind workbench"),Locate(House,Target+(Target-Player),Target,Bay));
        TestFalse(TEXT("Out of reach"),Locate(House,Player+FVector(0,450,0),Target,Bay));
        const FVector Centre((Bay.X0+Bay.X1)*50,(Bay.Y0+Bay.Y1)*50,73);
        FTransform Lift(FRotator(0,93,0),Centre);
        for (int32 Model=7;Model<=21;++Model)
            if (APryorsCar::IsFourWheeled(Model))
                TestTrue(APryorsCar::FleetName(Model),LiftPose(House,Bay,Lift,Model));
        TestTrue(TEXT("Lift faces workbench"),FVector::DotProduct(Lift.GetRotation().GetForwardVector(),Player-Lift.GetLocation())>0);
        TestTrue(TEXT("Parked inside"),Inside(Bay,FTransform(FRotator(0,37,0),Centre),APryorsCar::KoukiVariant));
        TestFalse(TEXT("Bumper outside"),Inside(Bay,FTransform(FVector(Bay.X0*100+100,Centre.Y,73)),APryorsCar::KoukiVariant));
        TestFalse(TEXT("Below garage"),Inside(Bay,FTransform(Centre-FVector(0,0,1100)),APryorsCar::KoukiVariant));
        TestFalse(TEXT("Below workbench"),Locate(House,Player-FVector(0,0,400),Target,Bay));
    };
    Check(ThirdHome,FVector(3050,1362,96));
    Check(FourthHome,FVector(3050,1628,96));
    Check(RanchHome,FVector(-2170,1729,96));
    Check(BrickHome,FVector(-1800,369,96));
    Check(BrickHome,FVector(3050,2059,96));
    return true;
}
#endif
