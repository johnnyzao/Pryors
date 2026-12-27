#if !UE_BUILD_SHIPPING
#include "PryorsHelicopter.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "UnrealClient.h"

// Exercise the real swept shapes and collision channels, then put the same
// aircraft back at the start of the player-controlled flight.
struct FPryorsFlightContactTest
{
    static bool Run(APryorsHelicopter& H,FVector Site)
    {
        const FVector Spawn=H.GetActorLocation();
        auto& Q=H.Flight;
        auto Reset=[&](FVector Position,double Heading=0.)
        {
            Q={};
            Q.Grounded=false;
            Q.Heading=Heading;
            H.Clearance=1000;
            H.AppliedTilt=FQuat::Identity;
            H.SupportCheck=0;
            H.SupportNormal=FVector::UpVector;
            H.Phase=0;
            H.KnockSpeed=0;
            H.SetActorLocationAndRotation(Position,FRotator(0,Heading,0));
        };
        auto Simulate=[&](int32 Steps)
        {
            for (int32 I=0;I<Steps;++I) H.MoveFlight({},1./120.);
        };
        const FVector Rest=Site+FVector(0,0,145);
        Reset(Rest+FVector(0,0,1));
        Q.Vz=-.8;
        Simulate(2);
        const bool Soft=Q.Grounded && !Q.Rebounding && !PryorsFlight::Settled(Q);
        Reset(Rest+FVector(0,0,1));
        Q.Vz=-6;
        Simulate(1);
        const bool Hard=Q.Rebounding && !Q.Grounded;
        Simulate(13);
        const double Rise=H.GetActorLocation().Z-Rest.Z;
        Simulate(106);
        const bool Landed=PryorsFlight::Settled(Q) && Rise>3 && Rise<9;

        Reset(Rest+FVector(0,10000,1));
        Simulate(60);
        const bool Edge=!Q.Grounded && Q.Vy>.5;
        UE_LOG(LogTemp,Display,TEXT("FLIGHT_CONTACT soft=%d hard=%d rise_cm=%.2f settled=%d edge=%d"),
            Soft,Hard,Rise,Landed,Edge);

        auto* Wall=H.GetWorld()->SpawnActor<AActor>();
        auto* Box=NewObject<UBoxComponent>(Wall);
        Wall->SetRootComponent(Box);
        Box->SetBoxExtent(FVector(25,2000,600));
        Box->SetCollisionProfileName(TEXT("BlockAll"));
        Box->RegisterComponent();
        const FVector Start=Site+FVector(0,0,1300);
        Wall->SetActorLocation(Start+FVector(900,0,0));
        auto Impact=[&](double Heading,double Rotor,double Side)
        {
            Reset(Start,Heading);
            Q.Vx=20;
            Q.Vy=Side;
            Q.Rotor=Rotor;
            double Peak=0;
            for (int32 I=0;I<60;++I)
            {
                Simulate(1);
                Peak=FMath::Max(Peak,H.GetActorLocation().X-Start.X);
            }
            UE_LOG(LogTemp,Display,TEXT("FLIGHT_CONTACT heading=%.0f rotor=%.1f x_cm=%.1f vx=%.2f vy=%.2f vz=%.2f lost=%d"),
                Heading,Rotor,Peak,Q.Vx,Q.Vy,Q.Vz,Q.MainLost);
            return Peak;
        };
        const double Nose=Impact(0,0,12);
        const bool Slide=Q.Vx<-.5 && Q.Vy>4 && Nose>600 && Nose<650;
        const double Tail=Impact(180,0,0);
        const bool Rear=Q.Vx<-.5 && Tail>200 && Tail<255;
        // The blades shatter on the wall and the airframe carries on into it.
        const double Disc=Impact(0,1,0);
        // Friction on the wall holds back part of the fall.
        const bool RotorHit=Q.MainLost && Q.Vz<-1 && Disc>560 && Disc<660;
        const double Oblique=Impact(15,1,0);
        const bool AngledHit=Q.MainLost && Oblique>540 && Oblique<670;
        Reset(Start+FVector(200,0,0),180);
        Q.Vx=4;
        Q.Rotor=1;
        Simulate(24);
        const bool TailHit=Q.TailLost && !Q.MainLost && Q.Shock>.5;
        // A low wall touches the nose only, below the disc.
        Box->SetBoxExtent(FVector(25,300,30));
        Wall->SetActorLocation(Start+FVector(290,0,-60));
        Reset(Start);
        Q.Vx=2;
        Q.Rotor=1;
        Simulate(30);
        const bool Nudge=Q.Shock>.4 && !Q.MainLost && !Q.TailLost;
        const double Shock=Q.Shock;
        Wall->SetActorLocation(Start+FVector(0,0,3000));
        Reset(Start);
        Q.Rotor=1;
        Q.Vx=5;
        PryorsFlight::BreakMain(Q);
        Simulate(720);
        const double Lie=H.GetActorLocation().Z-Rest.Z;
        const bool Wreck=Q.Down && H.CanLeave() && FMath::Abs(Lie)<60;
        UE_LOG(LogTemp,Display,TEXT("FLIGHT_DAMAGE disc=%d tail=%d nudge=%d shock=%.2f wreck=%d grounded=%d height_cm=%.1f bank=%.1f speed=%.2f"),
            RotorHit && AngledHit,TailHit,Nudge,Shock,Wreck,Q.Grounded,Lie,Q.Bank,std::hypot(Q.Vx,Q.Vy));
        Box->SetBoxExtent(FVector(1000,1000,25));
        Wall->SetActorLocation(Start+FVector(0,0,235));
        Reset(Start);
        // The fastest turn a knock can give throws the tail against the ceiling.
        Q.Shock=1;
        Q.NoseRate=230;
        double TailTop=0;
        for (int32 I=0;I<30;++I)
        {
            Simulate(1);
            TailTop=FMath::Max(TailTop,H.GetActorLocation().Z-Start.Z+H.AppliedTilt.RotateVector(FVector(-569,-31,43)).Z+83);
        }
        const bool Ceiling=TailTop>200 && TailTop<=211;
        Box->SetBoxExtent(FVector(25,2000,12.5));
        Wall->SetActorLocation(Site+FVector(500,0,12.5));
        Reset(Rest);
        Q.Grounded=true;
        Q.Vx=10;
        Simulate(48);
        const double Travel=H.GetActorLocation().X-Site.X;
        const bool Curb=Travel>180 && Travel<280 && Q.Vx<=0;
        UE_LOG(LogTemp,Display,TEXT("FLIGHT_CONTACT tail_top_cm=%.2f curb_travel_cm=%.2f"),TailTop,Travel);
        const FRotator Incline(7,0,0);
        Box->SetBoxExtent(FVector(1000,1000,40));
        Wall->SetActorLocationAndRotation(Start-Incline.RotateVector(FVector(0,0,40)),Incline);
        Reset(Start+FVector(0,0,154));
        Simulate(120);
        const double Pitch=H.AppliedTilt.Rotator().Pitch;
        const double Gap=FMath::Abs(FVector::DotProduct(H.GetActorLocation()-Start,Incline.RotateVector(FVector::UpVector))-145.);
        const bool Slope=PryorsFlight::Settled(Q) && FMath::Abs(Pitch-7.)<.25 && Gap<.5;
        UE_LOG(LogTemp,Display,TEXT("FLIGHT_CONTACT incline=7 pitch=%.2f error_cm=%.3f stable=%d"),Pitch,Gap,Slope);
        const FRotator Diagonal(12,30,0);
        const FVector Up=Diagonal.RotateVector(FVector::UpVector);
        Wall->SetActorLocationAndRotation(Start-Up*40,Diagonal);
        Reset(Start+FVector(0,0,154));
        for (int32 I=0;I<120;++I)
        {
            Simulate(1);
            if (I==12 || I==24 || I==119)
                UE_LOG(LogTemp,Display,TEXT("FLIGHT_CONTACT slope_step=%d height_cm=%.3f gap_cm=%.3f normal_z=%.6f ground=%d support_s=%.3f speed=%.3f vz=%.3f yaw_rate=%.3f"),
                    I+1,H.GetActorLocation().Z-Start.Z,H.Clearance*100,H.SupportNormal.Z,Q.Grounded,
                    Q.SupportedTime,std::hypot(Q.Vx,Q.Vy),Q.Vz,Q.YawRate);
        }
        const double Alignment=FVector::DotProduct(H.AppliedTilt.RotateVector(FVector::UpVector),Up);
        const double HeightError=FMath::Abs(FVector::DotProduct(H.GetActorLocation()-Start,Up)-145.);
        const bool CrossSlope=PryorsFlight::Settled(Q) && Alignment>.9999 && HeightError<.5;
        UE_LOG(LogTemp,Display,TEXT("FLIGHT_CONTACT incline=12 yaw=30 alignment=%.5f error_cm=%.3f stable=%d"),Alignment,HeightError,CrossSlope);
        Wall->Destroy();
        Reset(Spawn);
        const bool Passed=Soft && Hard && Landed && Edge && Slide && Rear &&
            RotorHit && AngledHit && TailHit && Nudge && Wreck && Ceiling && Curb && Slope && CrossSlope;
        UE_LOG(LogTemp,Display,TEXT("FLIGHT_CONTACT %s"),Passed ? TEXT("PASS") : TEXT("FAIL"));
        return Passed;
    }
    static bool Broken(const APryorsHelicopter& H) { return H.Flight.MainLost && H.bMainShed; }
    static bool Lying(const APryorsHelicopter& H) { return H.Flight.Down && H.CanLeave(); }
};

namespace
{
    void TestFlight(UWorld* World,ELevelTick,float)
    {
        static int32 Step=0;
        static double Since=0;
        static bool ContactsPassed=false;
        static TWeakObjectPtr<APryorsHelicopter> Aircraft;
        static TWeakObjectPtr<APryorsCharacter> Pilot;
        if (!World || !World->IsGameWorld() || !World->GetMapName().EndsWith(TEXT("TestZone")) || Step<0) return;
        auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
        if (!PC) return;
        const double Now=World->GetTimeSeconds();
        const double Age=Now-Since;
        const FVector Site(0,0,18000);
        auto Finish=[](const TCHAR* Result)
        {
            UE_LOG(LogTemp,Display,TEXT("FLIGHT_TEST %s"),Result);
            Step=-1;
            FPlatformMisc::RequestExit(false);
        };
        auto Key=[PC](EPryorsAction Action,bool Down)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(PryorsKeys::Get(Action),
                Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
        };
        using A=EPryorsAction;
        if (Age>25) return Finish(TEXT("timeout"));
        if (Step && (!Aircraft.IsValid() || !Pilot.IsValid())) return Finish(TEXT("lost actor"));
        switch (Step)
        {
        case 0:
        {
            if (Now<3 || !PC->FieldReady()) return;
            Pilot=Cast<APryorsCharacter>(PC->GetPawn());
            if (!Pilot.IsValid()) return;
            auto* Pad=World->SpawnActor<AActor>();
            auto* Floor=NewObject<UBoxComponent>(Pad);
            Pad->SetRootComponent(Floor);
            Floor->SetBoxExtent(FVector(10000,10000,50));
            Floor->SetCollisionProfileName(TEXT("BlockAll"));
            Floor->RegisterComponent();
            Pad->SetActorLocation(Site-FVector(0,0,50));
            Aircraft=APryorsHelicopter::Create(*World,Site,0);
            if (!Aircraft.IsValid()) return Finish(TEXT("spawn failed"));
            ContactsPassed=FPryorsFlightContactTest::Run(*Aircraft.Get(),Site);
            Pilot->SetActorLocation(Site+FVector(0,-195,95));
            break;
        }
        case 1:
            if (Age<1) return;
            Key(A::Car,true);
            break;
        case 2:
            Key(A::Car,false);
            if (PC->GetPawn()!=Aircraft.Get()) return Finish(TEXT("boarding failed"));
            Key(A::Jump,true);
            break;
        case 3:
            if (Age<5) return;
            Key(A::Jump,false);
            if (Aircraft->GetActorLocation().Z<Site.Z+1000) return Finish(TEXT("climb failed"));
            Key(A::Forward,true);
            break;
        case 4:
            if (Age<2) return;
            if (Aircraft->GetActorLocation().X<Site.X+200) return Finish(TEXT("forward failed"));
            if (FParse::Param(FCommandLine::Get(),TEXT("FlightCrash")))
            {
                // Keep flying forward into a wall. A weak pilot must go down on the ground, not in the air.
                if (FParse::Param(FCommandLine::Get(),TEXT("FlightFatal"))) Pilot->HP=30;
                auto* Wall=World->SpawnActor<AActor>();
                auto* Box=NewObject<UBoxComponent>(Wall);
                Wall->SetRootComponent(Box);
                Box->SetBoxExtent(FVector(50,4000,4000));
                Box->SetCollisionProfileName(TEXT("BlockAll"));
                Box->RegisterComponent();
                Wall->SetActorLocation(Aircraft->GetActorLocation()+FVector(2200,0,0));
                Step=19;
                break;
            }
            Key(A::Forward,false);
            Key(A::Car,true);
            break;
        case 20:
            if (!FPryorsFlightContactTest::Broken(*Aircraft.Get())) return;
            break;
        case 21:
            if (Age<.12) return;
            Key(A::Forward,false);
            Key(A::Jump,true); // full climb must not save it
            break;
        case 22:
            if (Age<.6) return;
            break;
        case 23:
            if (FParse::Param(FCommandLine::Get(),TEXT("FlightFatal")))
            {
                if (PC->GetPawn()!=Pilot.Get()) return;
                UE_LOG(LogTemp,Display,TEXT("FLIGHT_PILOT hp=%d downed=%d out=%d height_cm=%.0f"),Pilot->HP,
                    Pilot->Downed(),Pilot->Out(),Pilot->GetActorLocation().Z-Site.Z);
                const bool bRight=(Pilot->Downed() || Pilot->Out()) && !Pilot->IsHidden() &&
                    FMath::Abs(Pilot->GetActorLocation().Z-Site.Z)<450 && FPryorsFlightContactTest::Broken(*Aircraft.Get());
                return Finish(!bRight ? TEXT("fatal fall") : ContactsPassed ? TEXT("PASS") : TEXT("contacts failed"));
            }
            if (!FPryorsFlightContactTest::Lying(*Aircraft.Get())) return;
            break;
        case 24:
            if (Age<2) return;
            Key(A::Jump,false);
            if (FMath::Abs(Aircraft->GetActorLocation().Z-Site.Z-145)>60) return Finish(TEXT("wreck height"));
            Key(A::Car,true);
            break;
        case 25:
            Key(A::Car,false);
            if (PC->GetPawn()!=Pilot.Get() || Pilot->IsHidden()) return Finish(TEXT("wreck exit failed"));
            UE_LOG(LogTemp,Display,TEXT("FLIGHT_PILOT hp=%d"),Pilot->HP);
            if (Pilot->HP<=0 || Pilot->HP>70) return Finish(TEXT("pilot health"));
            return Finish(ContactsPassed ? TEXT("PASS") : TEXT("contacts failed"));
        case 5:
            Key(A::Car,false);
            if (PC->GetPawn()!=Aircraft.Get()) return Finish(TEXT("air exit"));
            if (Pilot->HP!=100) return Finish(TEXT("hurt without a knock"));
            Key(A::Crouch,true);
            break;
        case 6:
            if (Age<9) return;
            Key(A::Crouch,false);
            if (FMath::Abs(Aircraft->GetActorLocation().Z-Site.Z-145)>4) return Finish(TEXT("landing failed"));
            Key(A::Car,true);
            break;
        case 7:
            Key(A::Car,false);
            if (PC->GetPawn()!=Pilot.Get() || Pilot->IsHidden() || !Pilot->GetActorEnableCollision())
                return Finish(TEXT("exit failed"));
            return Finish(ContactsPassed ? TEXT("PASS") : TEXT("contacts failed"));
        }
        FString Folder;
        if ((Step==1 || Step==3 || Step==4 || Step==6 || Step==21 || Step==22 || Step==24) &&
            FParse::Value(FCommandLine::Get(),TEXT("FlightShots="),Folder))
            FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("step%d.png"),Step),false,false);
        UE_LOG(LogTemp,Display,TEXT("FLIGHT_TEST step=%d position=%s"),Step,*Aircraft->GetActorLocation().ToString());
        Since=Now;
        ++Step;
    }

    FDelayedAutoRegisterHelper RegisterFlightTest(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("TestHelicopter")))
            FWorldDelegates::OnWorldPostActorTick.AddStatic(&TestFlight);
    });
}
#endif
