#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PryorsAdminMenu.h"
#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFleetMeshes.h"
#include "PryorsGameState.h"
#include "PryorsKeys.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "UnrealClient.h"
#include "PryorsFlatMap.h"

// Pryors.TestLobbyCar, in the lobby: the machine by the snack bar, the parking bays and a drive through the yard.
// Pictures go to -LobbyChevronShots=<folder>.
struct FPryorsLobbyCarProbe
{
    using FKeyOf=TWeakObjectPtr<APryorsPlayerController>;
    TWeakObjectPtr<UWorld> World;
    TWeakObjectPtr<APryorsLobbyMode> Lobby;
    TWeakObjectPtr<APryorsPlayerController> PC;
    TWeakObjectPtr<APryorsCharacter> Runner;
    TWeakObjectPtr<APryorsCar> Car;
    TArray<TWeakObjectPtr<APryorsPlayerController>> Others;
    FString Folder,Failure;
    int32 Stage=0,Frames=0,Model=0,Long=0,Coat=0,Skin=0;
    double Waited=0;

    // The drive.
    TArray<FVector> Parked;
    TArray<TWeakObjectPtr<APryorsCar>> ParkedCars;
    FVector Last=FVector::ZeroVector;
    int32 Point=0,Freed=0,Lap=0;
    TArray<int32> Laps; // every other model of the garage, before the long drive with the chosen one
    double Metres=0,Grass=0,Fastest=0,Low=DBL_MAX,High=-DBL_MAX,Upright=1,Still=0,Backing=0,Drove=0;
    bool bOutOfBay=false,bTouched=false;

    static FVector Plan(double X,double Y,double Z=0) { return PryorsMatine::Point(X,Y,Z); }
    void Next() { ++Stage; Frames=0; Waited=0; }
    bool Check(bool bGood,const TCHAR* What)
    {
        UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR %s %s"),bGood ? TEXT("ok") : TEXT("BAD"),What);
        if (!bGood && Failure.IsEmpty()) Failure=What;
        return bGood;
    }
    void Shot(const TCHAR* Name) const
    {
        if (!Folder.IsEmpty()) FScreenshotRequest::RequestScreenshot(Folder/Name,true,false);
    }
    void Send(EPryorsAction Action,bool bDown) const
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(PryorsKeys::Get(Action),bDown ? IE_Pressed : IE_Released,bDown ? 1.f : 0.f));
    }
    void Hold(EPryorsAction Action,bool bDown) const { if (PC->IsInputKeyDown(PryorsKeys::Get(Action))!=bDown) Send(Action,bDown); }
    void Stand(const FVector& At,const FVector& Look,double Pitch=-8) const
    {
        Runner->SetActorLocation(At+FVector(0,0,100),false,nullptr,ETeleportType::TeleportPhysics);
        const double Yaw=(Look-At).Rotation().Yaw;
        Runner->SetActorRotation(FRotator(0,Yaw,0));
        PC->SetControlRotation(FRotator(Pitch,Yaw,0));
    }
    int32 Cars() const { int32 Count=0; for (TActorIterator<APryorsCar> It(World.Get());It;++It) ++Count; return Count; }
    APryorsCar* Of(const APryorsPlayerController& Who,int32* Count=nullptr) const
    {
        APryorsCar* Found=nullptr;
        for (TActorIterator<APryorsCar> It(World.Get());It;++It) if (It->GetOwner()==&Who) { Found=*It; if (Count) ++*Count; }
        return Found;
    }
    int32 BayOf(APryorsPlayerController& Who) const
    {
        const int32* Bay=Lobby->ReservedBays.Find(FKeyOf(&Who));
        return Bay ? *Bay : INDEX_NONE;
    }
    // Where the car really stands, not what was written down for it.
    static bool In(const APryorsCar& Which,int32 Bay)
    {
        return Bay!=INDEX_NONE && FVector::Dist2D(Which.GetActorLocation(),PryorsMatine::Bay(Bay).GetLocation())<5 &&
            Which.GetActorRotation().Equals(FRotator::ZeroRotator,3.) && FMath::Abs(Which.Speed)<1;
    }
    bool Apart() const
    {
        for (TActorIterator<APryorsCar> It(World.Get());It;++It)
        {
            FCollisionQueryParams Query(SCENE_QUERY_STAT(LobbyCarProbe),false,*It);
            Query.AddIgnoredActor(Runner.Get());
            if (APryorsCar::IsParkingBlocked(*World,It->FleetIndex(),It->GetActorLocation(),Query,It->GetActorQuat())) return false;
        }
        return true;
    }
    APryorsPlayerController* Join()
    {
        auto* Who=World->SpawnActor<APryorsPlayerController>();
        if (Who) Others.Add(Who);
        return Who;
    }
    void Ask(APryorsPlayerController& Who,int32 Which) const { Who.CityMessage.Reset(); Lobby->RequestCar(Who,Which,Coat,0); }

    // Everything that needs no frames in between. The bays are decided inside each call.
    void Bays()
    {
        APryorsCar& Own=*Car;
        const int32 Bay=BayOf(*PC);
        const FVector Home=Own.GetActorLocation(),Aisle=Plan(14,19.5,.73);

        Runner->SetActorLocation(Home+FVector(0,130,30),false,nullptr,ETeleportType::TeleportPhysics);
        Ask(*PC,Model);
        Check(PC->CityMessage==TEXT("Your car is already here") && Own.GetActorLocation().Equals(Home,1.) && Cars()==1,TEXT("asking again leaves a parked car alone, with a player beside it"));

        Runner->SetActorLocation(Plan(0,2,1),false,nullptr,ETeleportType::TeleportPhysics);
        Own.SetActorLocationAndRotation(Aisle,FRotator(0,70,0));
        Own.Speed=600;
        Ask(*PC,Model);
        Check(In(Own,Bay) && BayOf(*PC)==Bay && Cars()==1,TEXT("a car left rolling outside comes back stopped to its bay"));

        Own.SetActorLocationAndRotation(Aisle,FRotator(0,20,180));
        Ask(*PC,Model);
        Check(In(Own,Bay) && !Own.IsOverturned() && Cars()==1,TEXT("an overturned car comes back upright"));

        Own.SetActorLocationAndRotation(Aisle,FRotator(0,70,0));
        Own.TakeWheel(Runner.Get());
        Runner->Ride=&Own;
        Ask(*PC,Model);
        Check(PC->CityMessage==TEXT("Your car is occupied") && Own.GetActorLocation().Equals(Aisle,1.),TEXT("a car with somebody inside is not touched"));
        Own.TakeWheel(nullptr);
        Runner->Ride=nullptr;
        Ask(*PC,Model);

        auto *Second=Join(),*Third=Join(),*Fourth=Join();
        if (!Check(Second && Third && Fourth,TEXT("more players"))) return;
        Ask(*Second,Long);
        Ask(*Third,Model);
        Check(Of(*Second) && Of(*Third) && In(*Of(*Second),BayOf(*Second)) && In(*Of(*Third),BayOf(*Third)) &&
            BayOf(*Second)!=BayOf(*Third) && BayOf(*Second)!=Bay && BayOf(*Third)!=Bay && Apart(),TEXT("two requests at the same instant get two bays"));

        const int32 Taken=Lobby->AvailableBay(*Fourth);
        Runner->SetActorLocation(PryorsMatine::Bay(Taken).GetLocation()+FVector(250,0,100),false,nullptr,ETeleportType::TeleportPhysics);
        const int32 Beside=Lobby->AvailableBay(*Fourth);
        Check(Beside!=INDEX_NONE && Beside!=Taken,TEXT("a bay with a player in it is not given"));
        auto* Thing=World->SpawnActor<AStaticMeshActor>(PryorsMatine::Bay(Beside).GetLocation()+FVector(-200,60,30),FRotator::ZeroRotator);
        Thing->SetMobility(EComponentMobility::Movable);
        Thing->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        Thing->SetActorScale3D(FVector(.5));
        Ask(*Fourth,Model);
        Check(Of(*Fourth) && BayOf(*Fourth)!=Taken && BayOf(*Fourth)!=Beside && In(*Of(*Fourth),BayOf(*Fourth)) && Apart(),TEXT("nor one with an object in it"));
        Thing->Destroy();
        Runner->SetActorLocation(Plan(0,2,1),false,nullptr,ETeleportType::TeleportPhysics);
        Check(!Lobby->BayOccupied(Taken) && !Lobby->BayOccupied(Beside),TEXT("both are free again once cleared"));

        APryorsCar& Coming=*Of(*Fourth);
        Coming.SetActorLocationAndRotation(PryorsMatine::Bay(Taken).GetLocation()+FVector(-1100,0,73),FRotator::ZeroRotator);
        const bool bFar=!Lobby->BayOccupied(Taken);
        Coming.Speed=900;
        Check(bFar && Lobby->BayOccupied(Taken),TEXT("nor one that a moving car is about to reach"));
        Coming.Speed=0;
        Ask(*Fourth,Model);

        while (Others.Num()<PryorsMatinePlan::Bays-1) if (auto* Who=Join()) Ask(*Who,Others.Num()%2 ? Long : Model); else break;
        TSet<int32> Used;
        bool bAll=In(Own,Bay);
        Used.Add(BayOf(*PC));
        for (const auto& Who:Others) { Used.Add(BayOf(*Who)); bAll&=Of(*Who) && In(*Of(*Who),BayOf(*Who)); }
        Check(bAll && Used.Num()==PryorsMatinePlan::Bays && Cars()==PryorsMatinePlan::Bays && Apart(),TEXT("24 players fill 24 bays and no car touches another"));

        auto* Late=Join();
        if (!Check(Late!=nullptr,TEXT("one player too many"))) return;
        Ask(*Late,Model);
        Check(Late->CityMessage==TEXT("No free parking bay") && !Of(*Late) && Cars()==PryorsMatinePlan::Bays,TEXT("with every bay taken the next one gets a notice and no car"));

        // Somebody drives off. The bay serves whoever asks, and nobody is stacked on the way back.
        APryorsCar& Away=*Of(*Second);
        const int32 Empty=BayOf(*Second);
        const FVector Outside=Plan(30,-1,.73);
        Away.SetActorLocationAndRotation(Outside,FRotator(0,90,0));
        Ask(*Late,Model);
        Check(Of(*Late) && BayOf(*Late)==Empty && In(*Of(*Late),Empty) && BayOf(*Second)==INDEX_NONE,TEXT("a bay whose car is out serves the next one"));
        Ask(*Second,Long);
        Check(Second->CityMessage==TEXT("No free parking bay") && Away.GetActorLocation().Equals(Outside,1.) && Apart(),TEXT("the car left outside stays there while the yard is full"));

        const int32 Left=BayOf(*Third);
        TWeakObjectPtr<APryorsCar> Gone=Of(*Third);
        Lobby->ReleasePlayer(*Third);
        Check(!Gone.IsValid() && !Of(*Third) && !Lobby->BayOccupied(Left),TEXT("whoever leaves takes the car and frees the bay"));
        Ask(*Second,Long);
        Check(BayOf(*Second)==Left && In(*Of(*Second),Left) && Apart(),TEXT("the freed bay takes the car that was outside"));

        // Back from a lost connection, with the car still in the yard but no bay written down.
        Lobby->ReservedBays.Remove(FKeyOf(PC.Get()));
        Own.SetActorLocationAndRotation(Outside,FRotator(0,90,0));
        Ask(*PC,Model);
        int32 Mine=0;
        Of(*PC,&Mine);
        Check(Mine==1 && In(Own,BayOf(*PC)),TEXT("a returning player keeps one car"));
    }

    bool Boarded() const { return Runner->Ride==Car.Get() && Car->Driver==Runner.Get(); }
    void BesideDoor() const
    {
        const FVector At=Car->GetActorTransform().TransformPosition(FVector(20,-Car->CollisionExtent().Y-75,0));
        Stand(FVector(At.X,At.Y,0),FVector(Car->GetActorLocation().X,Car->GetActorLocation().Y,0));
    }
    bool Chosen() const { return Lap>=Laps.Num(); }
    void Fresh()
    {
        Point=Freed=0;
        Metres=Grass=Fastest=Still=Backing=Drove=0;
        Low=DBL_MAX;
        High=-DBL_MAX;
        Upright=1;
        bOutOfBay=bTouched=false;
        Last=Car->GetActorLocation();
    }
    double Pushed() const
    {
        double Most=0;
        for (int32 I=0;I<ParkedCars.Num();++I) Most=FMath::Max(Most,ParkedCars[I].IsValid() ? FVector::Dist2D(ParkedCars[I]->GetActorLocation(),Parked[I]) : 1e6);
        return Most;
    }
    // What the drive measured, and whether it was a clean one. Motorcycles lean into the bends.
    void Report(double Way,double OnGrass)
    {
        const TCHAR* Name=APryorsCar::FleetName(Car->FleetIndex());
        UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR DRIVE %s seconds=%.1f metres=%.0f grass=%.0f fastest=%.0fkmh height=%.1f..%.1fcm upright=%.3f stops=%d pushed=%.1fcm"),
            Name,Drove,Metres,Grass,Fastest*.036,Low,High,Upright,Freed,Pushed());
        Check(Low>40 && High<130 && Upright>(Car->IsMotorcycle() ? .6 : .94) && Metres>Way && Grass>OnGrass && Freed==0 && Pushed()<1,
            *FString::Printf(TEXT("%s drives on the ground and the grass, without getting stuck or touching a parked car"),Name));
    }
    void Pedals(int32 Gas,int32 Wheel) const
    {
        Hold(EPryorsAction::Forward,Gas>0);
        Hold(EPryorsAction::Backward,Gas<0);
        Hold(EPryorsAction::Right,Wheel>0);
        Hold(EPryorsAction::Left,Wheel<0);
    }
    void Measure(double Dt)
    {
        const FVector Here=Car->GetActorLocation();
        const double Step=FVector::Dist2D(Here,Last)/100;
        Last=Here;
        Drove+=Dt;
        Metres+=Step;
        // The apron ends three metres inside the yard and grass goes on from there.
        const double X=Here.Y/100,Y=Here.X/100;
        using namespace PryorsMatinePlan;
        if (X<PryorsMatinePlan::Left+3 || X>Right-3 || Y<Near+3 || Y>Far-3) Grass+=Step;
        Fastest=FMath::Max(Fastest,double(FMath::Abs(Car->Speed)));
        Low=FMath::Min(Low,Here.Z);
        High=FMath::Max(High,Here.Z);
        Upright=FMath::Min(Upright,Car->GetActorUpVector().Z);
        if (!bTouched && Pushed()>=1)
        {
            bTouched=true;
            UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR note touched a parked car at X %.1f Y %.1f m, going to point %d"),X,Y,Point);
        }
    }
    // Steers towards the point with the keys a player has. True when it gets there.
    bool Towards(const FVector& Goal,double Dt)
    {
        const FVector Way=Goal-Car->GetActorLocation();
        if (Way.Size2D()<260) return true;
        const double Off=FRotator::NormalizeAxis(Way.Rotation().Yaw-Car->GetActorRotation().Yaw);
        // Already beside it: a long car would only go round and round.
        if (Way.Size2D()<800 && FMath::Abs(Off)>75) return true;
        const double Pace=FMath::Abs(Off)>15 ? 420 : 1100;
        Still=FMath::Abs(Car->Speed)<40 ? Still+Dt : 0;
        if (Backing<=0 && Still>1.5) { Backing=1.3; Still=0; ++Freed; }
        if (Backing>0) { Backing-=Dt; Pedals(-1,Off>0 ? -1 : 1); return false; }
        Pedals(Car->Speed<Pace ? 1 : Car->Speed>Pace*1.35 ? -1 : 0,Off>6 ? 1 : Off<-6 ? -1 : 0);
        return false;
    }

    bool End()
    {
        if (Failure.IsEmpty())
        {
            UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR PASS machine, bays and drive"));
        }
        else { UE_LOG(LogTemp,Error,TEXT("LOBBY_CAR FAIL %s"),*Failure); }
        FPlatformMisc::RequestExit(false);
        return false;
    }

    int32 EdgeRoute=0,EdgeShot=0;
    FVector EdgeFrom=FVector::ZeroVector;
    bool Edges()
    {
        struct FRun {double X,Y,Yaw;};
        constexpr FRun Runs[]={{32,72,0},{48,29,90},{1.5,-16,180},{-32,29,-90},{48,72,45},{48,-16,135},{-32,-16,-135},{-32,72,-45}};
        const bool Drive=EdgeRoute>=8;
        const auto R=Runs[EdgeRoute%8];
        const FVector Dir=FRotator(0,R.Yaw,0).Vector();
        const FVector StartAt=Plan(R.X,R.Y)-Dir*(EdgeRoute%8<4?1250:1350);
        const auto Capture=[&](int32 Num){Shot(*FString::Printf(TEXT("route%02d_%02d.png"),EdgeRoute,Num));};
        if (Frames>490) { UE_LOG(LogTemp,Error,TEXT("EDGE timeout route=%d stage=%d"),EdgeRoute,Stage); FPlatformMisc::RequestExit(false);return false; }
        switch (Stage){
        case 0:
            if (Frames<90) return true;
            if (Drive && !Car.IsValid()) {Ask(*PC,APryorsCar::DefaultCar);Next();return true;}
            Stage=3; Frames=0; return true;
        case 1:
            Car=Of(*PC);
            if (!Car.IsValid() || !Lobby->PendingCars.IsEmpty()) return true;
            BesideDoor(); Next(); return true;
        case 2:
            if (Frames==28) Hold(EPryorsAction::Use,true);
            if (Frames==30) Hold(EPryorsAction::Use,false);
            if (Frames>50 && Boarded()) Next();
            return true;
        case 3:
            if (Drive) { Car->Stand(StartAt+FVector(0,0,75),R.Yaw);Runner->CarLook=FPryorsCarLook();Runner->CarLook.BeginView(R.Yaw); }
            else Stand(StartAt,StartAt+Dir*500,-7);
            PC->SetControlRotation(FRotator(-7,R.Yaw,0));
            EdgeShot=0;Next();return true;
        case 4:
            if (Frames<48) return true;
            EdgeFrom=Drive?Car->GetActorLocation():Runner->GetActorLocation();
            Next();return true;
        case 5:{
            const FVector Pos=Drive?Car->GetActorLocation():Runner->GetActorLocation();
            const double M=FVector::Dist2D(Pos,EdgeFrom)/100.;
            const double Room=PryorsMatinePlan::Room(Pos.Y/100,Pos.X/100);
            if (PryorsFlatMap::IsOpen()){
                Pedals(0,0);
                const bool Ok=Room<0 && M>9 && (!Drive || Boarded()) && Lobby->Away.Contains(FKeyOf(PC.Get()));
                UE_LOG(LogTemp,Display,TEXT("EDGE %s route=%02d metres=%.2f room=%.2f X=%.2f Y=%.2f shots=%d"),Ok?TEXT("PASS"):TEXT("FAIL"),EdgeRoute,M,Room,Pos.Y/100,Pos.X/100,EdgeShot);
                Next();return true;
            }
            if (Frames==1 || (EdgeShot<9 && M>=1.5*EdgeShot)) Capture(EdgeShot++);
            Pedals(1,0);

            if (Frames==240) UE_LOG(LogTemp,Display,TEXT("EDGE stalled route=%d metres=%.2f pos=%s"),EdgeRoute,M,*Pos.ToString());
            return true;}
        case 6:
            if (Frames==40) Capture(99);
            if (Frames==48) PryorsFlatMap::Press(EKeys::Escape);
            if (Frames>55 && !PryorsFlatMap::IsOpen() && !Lobby->Away.Contains(FKeyOf(PC.Get()))){
                ++EdgeRoute;
                if (EdgeRoute==16){UE_LOG(LogTemp,Display,TEXT("EDGE finished")); FPlatformMisc::RequestExit(false);return false;}
                Stage=EdgeRoute==8?0:3;Frames=0;
            }
            return true;
        }
        return true;
    }
    bool Tick(float Dt)
    {
        UWorld* Now=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
        if (!Now || !Now->HasBegunPlay()) return true;
        if (!World.IsValid())
        {
            Lobby=Now->GetAuthGameMode<APryorsLobbyMode>();
            PC=Cast<APryorsPlayerController>(Now->GetFirstPlayerController());
            Runner=PC.IsValid() ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Lobby.IsValid() || !Runner.IsValid()) return true;
            World=Now;
            FParse::Value(FCommandLine::Get(),TEXT("LobbyChevronShots="),Folder);
        }
        if (World!=Now || !Runner.IsValid() || !Lobby.IsValid()) { Check(false,TEXT("the lobby went away")); return End(); }
        ++Frames;
        if (FParse::Param(FCommandLine::Get(),TEXT("EdgeRoutes"))) return Edges();
        Waited+=Dt;
        const FVector Machine=Plan(PryorsMatinePlan::CarMachine.X,PryorsMatinePlan::CarMachine.Y);
        const auto Spot=PryorsMatinePlan::At(PryorsMatinePlan::Bar,PryorsMatinePlan::MachineAlong,-4.25);
        const auto Before=[](double X,double Y){ const auto P=PryorsMatinePlan::At(PryorsMatinePlan::Bar,X,Y); return Plan(P.X,P.Y,PryorsMatinePlan::BarFloor); };
        switch (Stage)
        {
        case 0:
        {
            if (Frames<40) return true;
            const auto* Link=World->GetGameInstance()->GetSubsystem<UPryorsConnection>();
            Model=APryorsCar::GarageSelection(Link ? Link->LastGarageCar : APryorsCar::DefaultCar);
            Coat=Link ? Link->LastGarageCoat : 0;
            Skin=UPryorsConnection::CarSkin(Model);
            Long=APryorsCar::GarageCars[0];
            for (const int32 Each:APryorsCar::GarageCars) if (APryorsCar::FleetExtent(Each).X>APryorsCar::FleetExtent(Long).X) Long=Each;
            Check(Cars()==0,TEXT("no car in the yard on arrival"));
            auto& Shop=World->GetGameState<APryorsGameState>()->Block->Shop;
            Shop.DeliverCar(*PC,Model);
            PC->ServerTestZoneCar(Model);
            Check(PC->AdminMode() && Cars()==0,TEXT("the shop and the admin order give no car here"));
            auto& Panel=PC->AdminMenu();
            Panel.SetOpen(*PC,true);
            Check(Panel.Items.Num()>0 && !Panel.Items.ContainsByPredicate([](const FPryorsAdminMenu::FEntry& Item){ return Item.Kind==FPryorsAdminMenu::DrivableCar; }),
                TEXT("the admin list offers no car here"));
            Panel.SetOpen(*PC,false);
            Stand(Before(3.2,-9.5),Before(4.6,-2.7),-4);
            Next();
            return true;
        }
        case 1: // from afar, then in front of it
            if (Frames==60) Shot(TEXT("machine-far.png"));
            if (Frames==64) Stand(Plan(Spot.X,Spot.Y,PryorsMatinePlan::BarFloor),Machine);
            if (Frames==110) Shot(TEXT("machine-near.png"));
            if (Frames==112) Stand(Before(3.9,-3.5),Before(3.9,-2.3));
            if (Frames==150) Shot(TEXT("machine-cans.png"));
            if (Frames<152) return true;
            Stand(Plan(Spot.X,Spot.Y,PryorsMatinePlan::BarFloor),Machine);
            Next();
            return true;
        case 2: // the real key at the machine
        {
            if (Frames<12) return true;
            const bool bLoading=!PryorsFleetMeshes::PrepareGarageCar(Model);
            Send(EPryorsAction::Use,true);
            Send(EPryorsAction::Use,false);
            if (bLoading) Check(Cars()==0 && Lobby->PendingCars.Num()==1,TEXT("a model still loading waits, with no car in the yard"));
            else UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR note model %d was already loaded"),Model);
            Next();
            return true;
        }
        case 3:
            if (!Of(*PC)) { if (Waited<60) return true; Check(false,TEXT("the machine gave no car")); return End(); }
            Car=Of(*PC);
            UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR note car %d in bay %d after %.2f s"),Car->FleetIndex(),BayOf(*PC),Waited);
            Check(Car->FleetIndex()==Model && Cars()==1 && In(*Car,BayOf(*PC)) && Lobby->PendingCars.IsEmpty(),TEXT("the machine puts the chosen car in a bay"));
            Next();
            return true;
        case 4: // the marker over it, seen from the machine and beside it
            if (Frames==2) Stand(Plan(Spot.X,Spot.Y,PryorsMatinePlan::BarFloor),Car->GetActorLocation(),-6);
            if (Frames==40) Shot(TEXT("from-machine.png"));
            if (Frames==44) Stand(Plan(7.5,5.8),Car->GetActorLocation(),-6);
            if (Frames==80) Shot(TEXT("parked.png"));
            if (Frames<84) return true;
            Next();
            return true;
        case 5: // the longest car too, before the bays are filled
            if (!PryorsFleetMeshes::PrepareGarageCar(Long)) { if (Waited<60) return true; Check(false,TEXT("the longest car did not load")); return End(); }
            Bays();
            Next();
            return true;
        case 6: // the full yard, then only the neighbours that a driver has to mind
        {
            if (Frames==4) Stand(Plan(3,7),Plan(16,30),-10);
            if (Frames==60) Shot(TEXT("full.png"));
            if (Frames<64) return true;
            for (const auto& Who:Others)
            {
                const int32 Bay=BayOf(*Who);
                if (Bay==1 || Bay==6 || Bay==7 || Bay==12) { ParkedCars.Add(Of(*Who)); Parked.Add(Of(*Who)->GetActorLocation()); }
                else Lobby->ReleasePlayer(*Who);
            }
            Ask(*PC,Model);
            Check(Cars()==1+ParkedCars.Num() && In(*Car,BayOf(*PC)),TEXT("only the neighbours stay"));
            {
                // -LobbyCarLaps=0 or 1 drives half of the garage, so that two runs side by side share it.
                int32 Half=INDEX_NONE,Index=0;
                FParse::Value(FCommandLine::Get(),TEXT("LobbyCarLaps="),Half);
                for (const int32 Each:APryorsCar::GarageCars) if (APryorsCar::IsCivilianCar(Each) && Each!=Model && (Half==INDEX_NONE || Index++%2==Half)) Laps.Add(Each);
            }
            Next();
            return true;
        }
        case 7: // the next car, in the same bay
        {
            const int32 Which=Chosen() ? Model : Laps[Lap];
            if (Frames==1) Ask(*PC,Which);
            if (Car->FleetIndex()!=Which || !Lobby->PendingCars.IsEmpty()) { if (Waited<60) return true; Check(false,TEXT("a model did not load")); return End(); }
            Check(In(*Car,BayOf(*PC)) && Cars()==1+ParkedCars.Num(),*FString::Printf(TEXT("%s waits in the bay"),APryorsCar::FleetName(Which)));
            BesideDoor();
            Next();
            return true;
        }
        case 8: // in with the same key
        {
            if (Frames==25 && Chosen()) Shot(TEXT("door.png"));
            if (Frames==28) Hold(EPryorsAction::Use,true);
            if (Frames==30) Hold(EPryorsAction::Use,false);
            if (Frames<45) return true;
            if (!Check(Boarded(),*FString::Printf(TEXT("the use key enters the %s"),APryorsCar::FleetName(Car->FleetIndex())))) return End();
            Fresh();
            Next();
            return true;
        }
        case 9: // out of the bay backwards and over the grass on the near side. The chosen car goes on between two rows and to the grass on the right
        {
            static const double Route[][2]={{14,3},{25,3},{31,-3},{25,-8},{12,-6},{4,-1},{1.5,8},{2,16.5},{4.6,18.7},{9,19.3},{16,19.5},{28,19.5},{37,20},{41,27}};
            Measure(Dt);
            if (!bOutOfBay)
            {
                // Straight until clear of the car beside it, then the wheel to the left brings the nose round to the right.
                const bool bClear=FVector::Dist2D(Car->GetActorLocation(),PryorsMatine::Bay(BayOf(*PC)).GetLocation())>700;
                Pedals(Car->Speed>-450 ? -1 : 0,bClear ? -1 : 0);
                bOutOfBay=FMath::Abs(Car->GetActorRotation().Yaw)>70 || Waited>9;
                return true;
            }
            if (Waited>60)
            {
                const FVector At=Car->GetActorLocation();
                Check(false,*FString::Printf(TEXT("%s never got to point %d: at X %.1f Y %.1f m, %.0f m driven, held up %d times"),
                    APryorsCar::FleetName(Car->FleetIndex()),Point,At.Y/100,At.X/100,Metres,Freed));
                return End();
            }
            if (!Towards(Plan(Route[Point][0],Route[Point][1]),Dt)) return true;
            if (Chosen() && Point==9) Shot(TEXT("drive-rows.png"));
            if (Chosen() && Point==13) Shot(TEXT("drive-grass.png"));
            if (++Point<(Chosen() ? int32(UE_ARRAY_COUNT(Route)) : 5)) return true;
            Pedals(0,0);
            Next();
            return true;
        }
        case 10: // out with the key, wherever it is
            Measure(Dt);
            if (Waited<4 && FMath::Abs(Car->Speed)>5) { Hold(EPryorsAction::Jump,true); Frames=0; return true; }
            Hold(EPryorsAction::Jump,false);
            if (Frames==5) Hold(EPryorsAction::Use,true);
            if (Frames<45) return true;
            if (Frames==45)
            {
                Hold(EPryorsAction::Use,false);
                if (!Check(!Runner->Ride,*FString::Printf(TEXT("holding the use key leaves the %s"),APryorsCar::FleetName(Car->FleetIndex())))) return End();
                if (!Chosen())
                {
                    Report(50,12);
                    ++Lap;
                    Stage=7;
                    Frames=0;
                    Waited=0;
                    return true;
                }
            }
            if (Frames==60) BesideDoor();
            if (Frames==80) Hold(EPryorsAction::Use,true);
            if (Frames==82) Hold(EPryorsAction::Use,false);
            if (Frames<100) return true;
            if (!Check(Boarded(),TEXT("the same key gets back in on the grass"))) return End();
            Point=0;
            Last=Car->GetActorLocation();
            Next();
            return true;
        case 11:
        {
            static const double Route[][2]={{38,40},{33,48},{32.5,58},{33,90}};
            const bool bAway=Lobby->Away.Contains(FKeyOf(PC.Get()));
            const FVector Here=Car->GetActorLocation();
            if (!bAway)
            {
                Measure(Dt);
                if (Waited>40) { Check(false,TEXT("never reached the edge")); return End(); }
                if (Towards(Plan(Route[Point][0],Route[Point][1]),Dt) && Point<int32(UE_ARRAY_COUNT(Route))-1) ++Point;
                return true;
            }
            Pedals(0,0);
            Check(PryorsMatinePlan::Room(Here.Y/100,Here.X/100)<0,TEXT("driving out of the yard opens the map"));
            UE_LOG(LogTemp,Display,TEXT("LOBBY_CAR note map opened at X %.1f Y %.1f m"),Here.Y/100,Here.X/100);
            Report(120,30);
            Next();
            return true;
        }
        default:
            if (Frames==60) Shot(TEXT("map.png"));
            if (Frames<70) return true;
            return End();
        }
    }
};

namespace
{
FAutoConsoleCommand LobbyCarTest(TEXT("Pryors.TestLobbyCar"),TEXT("Pipas: the car machine, the parking bays and a drive through the yard."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe=MakeShared<FPryorsLobbyCarProbe>()](float Dt)
        {
            return Probe->Tick(Dt);
        }));
    }));
}
#endif
