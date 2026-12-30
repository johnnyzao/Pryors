#include "Misc/DelayedAutoRegister.h"
#if !UE_BUILD_SHIPPING
#include "PryorsSeats.h"
#include "Heists/HouseRules.h"
#include "PryorsBlock.h"
#include "PryorsInteraction.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsPlayerState.h"
#include "PryorsTradeRules.h"
#include "PryorsAlpha.h"
#include "PryorsDownRules.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsSkinSample.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsKeys.h"
#include "EngineUtils.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

// The rounds in the hand's weapon, for the reload in a seat.
struct FPryorsSeatTest
{
    static void Empty(APryorsCharacter& Runner)
    {
        (Runner.bCompact ? Runner.SpareCharge : Runner.Charge)=0;
        Runner.EquipUntil=0;
        Runner.ForceNetUpdate();
    }
};

// -PryorsSeatTest on a listen server and one client (Tests/seats_network.py).
// The client only presses keys. The host checks who really holds each seat.
namespace
{
    int32 Stage=0;
    double Since=0;
    TWeakObjectPtr<APryorsCar> Car;

    void Verdict(bool bOk,const TCHAR* What,const APryorsCharacter& Guest)
    {
        UE_LOG(LogTemp,Display,TEXT("SEAT_TEST %s %s seat=%d riding=%d driver=%s"),bOk ? TEXT("ok") : TEXT("FAIL"),What,
            int32(Guest.RideSeat),int32(Guest.Ride!=nullptr),Guest.Ride ? *GetNameSafe(Guest.Ride->Driver) : TEXT("-"));
    }

    void Host(UWorld& World,APryorsCharacter& Me,double Now)
    {
        APryorsCharacter* Guest=nullptr;
        for (TActorIterator<APryorsCharacter> It(&World);It;++It)
            if (*It!=&Me && !It->IsBot() && Cast<APlayerController>(It->GetController())) Guest=*It;
        if (!Guest) return;
        for (auto* Runner:{&Me,Guest}) { Runner->HP=100; Runner->ShieldUntil=Runner->Clock()+60; }
        const double Age=Now-Since;
        const auto Next=[&]{ ++Stage; Since=Now; };
        const bool bGuestDrives=Car.IsValid() && Guest->Ride==Car.Get() && Car->Driver==Guest && Guest->RideSeat==0;
        // Each request gets a deadline. A state that must not change gets a fixed wait.
        const auto Expect=[&](bool bOk,const TCHAR* What)
        {
            if (!bOk && Age<12) return false;
            Verdict(bOk,What,*Guest);
            Next();
            return bOk;
        };
        switch (Stage)
        {
        case 0:
            if (!Since) Since=Now;
            if (Now-Since<6) return;
            Car=World.SpawnActor<APryorsCar>(FVector(Me.GetActorLocation().X,Me.GetActorLocation().Y+500,73),FRotator::ZeroRotator);
            if (!Car.IsValid()) { UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL spawn")); Stage=99; return; }
            Car->bEast=Me.East();
            Me.Ride=Car.Get(); Me.RideSeat=0; Car->Driver=&Me;
            Guest->Ride=Car.Get(); Guest->RideSeat=1;
            Next();
            return;
        case 1:
            if (Age<2) return;
            Me.Dismount(false,FRotator::ZeroRotator);
            UE_LOG(LogTemp,Display,TEXT("SEAT_TEST %s driver_left"),Me.Ride ? TEXT("FAIL") : TEXT("ok"));
            Next();
            return;
        case 2:
            if (Age<3) return;
            Verdict(Guest->Ride==Car.Get() && Guest->RideSeat==1 && !Car->Driver,TEXT("passenger_stays"),*Guest);
            Next();
            return;
        case 3:
            Expect(bGuestDrives,TEXT("key_takes_wheel"));
            return;
        case 4:
            Expect(Guest->RideSeat==2 && !Car->Driver,TEXT("key_goes_back"));
            return;
        case 5:
            Me.SetActorLocation(Car->GetActorLocation()+FVector(0,-210,25),false,nullptr,ETeleportType::TeleportPhysics);
            Me.UseCar();
            Verdict(Me.Ride==Car.Get() && Me.RideSeat==0 && Car->Driver==&Me,TEXT("outsider_gets_first_free"),*Guest);
            Me.ServerDrive_Implementation(1,0,false,0);
            Verdict(Car->Gas==0 && FMath::IsNearlyEqual(Car->DriveReadyAt-Now,1.0,.01),TEXT("ignition_forward"),*Guest);
            Me.ServerDrive_Implementation(-1,1,true,0);
            Verdict(Car->Gas==0 && Car->Turn==1 && Car->Brake,TEXT("ignition_reverse"),*Guest);
            Me.ServerDrive_Implementation(0,0,false,0);
            // Straight to the server, as a modified client would ask.
            Guest->ServerChangeSeat_Implementation(0);
            Guest->ServerChangeSeat_Implementation(3);
            Verdict(Guest->RideSeat==2 && Car->Driver==&Me,TEXT("taken_seat_refused"),*Guest);
            Next();
            return;
        case 6:
            if (Age<1.01) return;
            // The client now sees the host at the wheel and moves beside them with the mouse.
            if (!Expect(Guest->RideSeat==1 && Car->Driver==&Me,TEXT("click_moves"))) return;
            Me.ServerDrive_Implementation(1,0,false,0);
            Verdict(Car->Gas==1,TEXT("ignition_ready"),*Guest);
            Me.ServerDrive_Implementation(0,0,false,0);
            Car->Speed=900;
            Me.ServerChangeSeat_Implementation(2);
            Verdict(Me.RideSeat==2 && !Car->Driver && Car->Speed==900,TEXT("driver_moves_while_rolling"),*Guest);
            return;
        case 7:
            if (Age<2) return;
            Verdict(!Car->Driver && Guest->RideSeat==1,TEXT("empty_wheel_stays_empty"),*Guest);
            Next();
            return;
        case 8:
        case 10:
        {
            const int32 Variant=Stage==8 ? 8 : 9;
            auto* Bike=World.SpawnActor<APryorsCar>(Guest->GetActorLocation()+
                FVector(0,Stage==8 ? 450 : -450,0),FRotator::ZeroRotator);
            if (!Bike || !Bike->SelectFleetCar(Variant) || !Bike->IsMotorcycle())
            {
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL spawn bike"));
                Stage=99;
                return;
            }
            Car=Bike;
            Me.Ride=Bike;
            Me.RideSeat=0;
            Bike->TakeWheel(&Me);
            Me.ServerDrive_Implementation(1,0,false,0);
            const double ExpectedBikeIgnition=Stage==8 ? 0.80 : 0.85;
            Verdict(Bike->Gas==0 && FMath::IsNearlyEqual(Bike->DriveReadyAt-Now,ExpectedBikeIgnition,.01),
                Stage==8 ? TEXT("wind_start") : TEXT("spark_start"),*Guest);
            Next();
            return;
        }
        case 9:
        case 11:
            if (Age<(Stage==9 ? 0.81 : 0.86)) return;
            Me.ServerDrive_Implementation(1,0,false,0);
            Verdict(Car->Gas==1,Stage==9 ? TEXT("wind_ready") : TEXT("spark_ready"),*Guest);
            Me.ServerDrive_Implementation(0,0,false,0);
            Next();
            return;
        case 12:
            // The guest still sits in the first car and presses the reload key when the weapon is empty.
            if (Age<1) return;
            Guest->Utility=0;
            FPryorsSeatTest::Empty(*Guest);
            Next();
            return;
        case 13:
            Expect(Guest->Ride && Guest->ReloadUntil>Guest->Clock(),TEXT("seat_reload_starts"));
            return;
        case 14:
            Expect(Guest->Ride && Guest->Ammo()>0,TEXT("seat_reload_fills"));
            return;
        case 15:
            // The fixture gets its two weapons and the real hotbar. The guest then presses the number of the pistol
            // with a reload running.
            CastChecked<APryorsPlayerController>(Guest->GetController())->bHasBase=true;
            CastChecked<APryorsPlayerController>(Guest->GetController())->FieldTick(*Guest);
            Guest->SelectDesign(uint8(Guest->PrimaryDesign));
            Guest->ReloadUntil=Guest->Clock()+30;
            Next();
            return;
        case 16:
            Expect(Guest->bCompact && !Guest->ReloadUntil && Guest->Ride && Guest->RideSeat==1,TEXT("seat_number_takes_pistol"));
            return;
        case 17:
            Expect(!Guest->bCompact && Guest->Ride && Guest->RideSeat==1,TEXT("seat_number_takes_rifle"));
            return;
        case 18:
        {
            using namespace PryorsTrade;
            auto* PC=CastChecked<APryorsPlayerController>(Guest->GetController());
            auto* Seat=Guest->Ride.Get();
            const auto Takes=[&](int32 Id)
            {
                PC->InterruptUse(*Guest);
                PC->StartUse(*Guest,Id);
                PC->TradeTick(Guest);
                return PC->Applying==Id && Guest->Consuming==Id;
            };
            Guest->HP=50;
            Guest->Armor=0;
            Guest->PlateVest=Harbor;
            Seat->Integrity=60;
            for (const float Speed:{0.f,900.f})
            {
                Seat->Speed=Speed;
                for (const int32 Id:{int32(MedicKit),int32(Cocaine),int32(Plate),int32(Pills),Adrenaline,Regenerator})
                    if (!Takes(Id))
                    {
                        UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL seat_supply id=%d speed=%.0f"),Id,Speed);
                        Stage=99;
                    }
            }
            const bool bMoving=Takes(RepairKit);
            Seat->Speed=0;
            const bool bStopped=Takes(RepairKit);
            Verdict(!bMoving && !bStopped,TEXT("seat_refuses_repair_kit"),*Guest);
            const bool bTaking=Takes(MedicKit);
            Guest->HP-=20;
            PC->TradeTick(Guest);
            Verdict(bTaking && !PC->Applying && !Guest->Consuming && !Guest->ConsumeEnd,TEXT("seat_damage_interrupts"),*Guest);
            if (Stage!=99) Verdict(true,TEXT("seat_supplies"),*Guest);
            if (Stage!=99) Next();
            return;
        }
        case 19:
            // Leaves the guest time to see the item go back to the bar.
            if (Age<3) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
            Stage=99;
            return;
        default: return;
        }
    }

    void Guest(UWorld& World,APryorsPlayerController& PC,APryorsCharacter& Me,double Now)
    {
        if (!Me.Ride || !World.GetGameViewport()) { Since=Now; return; }
        const auto Tap=[&](const FKey& Key)
        {
            for (const auto Event:{IE_Pressed,IE_Released})
                PC.InputKey(FInputKeyEventArgs(World.GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    Key,Event,Event==IE_Pressed ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        };
        const double Age=Now-Since;
        const auto Next=[&]{ ++Stage; Since=Now; };
        const bool bEmptyWheel=!Me.Ride->Occupant(0);
        switch (Stage)
        {
        case 0:
            if (!bEmptyWheel) { Since=Now; return; }
            if (Age<4) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s number_needs_picker"),Me.RideSeat==1 ? TEXT("ok") : TEXT("FAIL"));
            Tap(PryorsKeys::Get(EPryorsAction::Slot1));
            Next();
            return;
        case 1:
            if (Age<1) return;
            if (Me.RideSeat!=1) UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT FAIL number moved without the picker"));
            Tap(PryorsKeys::Get(EPryorsAction::Swap));
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s picker_opens"),PryorsSeats::IsOpen(Me) ? TEXT("ok") : TEXT("FAIL"));
            // Real mouse counts through the same path as the player's mouse.
            PC.InputKey(FInputKeyEventArgs(World.GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                EKeys::MouseX,-165.f*.12f/Me.Sensitivity,World.GetDeltaSeconds(),1,FPlatformTime::Cycles64()));
            Next();
            return;
        case 2:
            if (Age<.5) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s pointer_speed x=%.1f"),PryorsSeats::Pointed(3)==0 ? TEXT("ok") : TEXT("FAIL"),PryorsSeats::Pointer().X);
            {
                FString Shot;
                if (FParse::Value(FCommandLine::Get(),TEXT("SeatShot="),Shot)) FScreenshotRequest::RequestScreenshot(Shot,true,false);
            }
            Next();
            return;
        case 3:
            if (Age<1.5) return;
            Tap(PryorsKeys::Get(EPryorsAction::Slot1));
            Next();
            return;
        case 4:
            if (Me.RideSeat!=0 || Age<2) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s picker_closes"),PryorsSeats::IsOpen(Me) ? TEXT("FAIL") : TEXT("ok"));
            Tap(PryorsKeys::Get(EPryorsAction::Swap));
            Tap(PryorsKeys::Get(EPryorsAction::Slot3));
            Next();
            return;
        case 5:
            if (Me.RideSeat!=2 || bEmptyWheel || Age<1) return;
            Tap(PryorsKeys::Get(EPryorsAction::Swap));
            // The wheel is taken: that click must do nothing.
            Me.MoveSeatPointer(-165,82);
            Tap(EKeys::LeftMouseButton);
            Me.MoveSeatPointer(165,0);
            Next();
            return;
        case 6:
            if (Age<.5) return;
            {
                FString Shot;
                if (FParse::Value(FCommandLine::Get(),TEXT("SeatShot="),Shot)) FScreenshotRequest::RequestScreenshot(Shot.Replace(TEXT(".png"),TEXT("-ocupado.png")),true,false);
            }
            Next();
            return;
        case 7:
            if (Age<1.5) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s taken_click_ignored"),Me.RideSeat==2 ? TEXT("ok") : TEXT("FAIL"));
            Tap(EKeys::LeftMouseButton);
            Next();
            return;
        case 8:
            if (Me.Ammo()>0 || Age<1) return;
            Tap(PryorsKeys::Get(EPryorsAction::Reload));
            Next();
            return;
        case 9:
            if (!PC.FieldReady() || Me.bCompact || Me.ReloadUntil<Me.Clock()+15 || Age<1) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s bar_marks_rifle"),PC.FieldView().ActiveSlot==0 ? TEXT("ok") : TEXT("FAIL"));
            Tap(PryorsKeys::Get(EPryorsAction::Slot2));
            Next();
            return;
        case 10:
            if (!Me.bCompact || Age<1) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s bar_marks_pistol"),PC.FieldView().ActiveSlot==1 ? TEXT("ok") : TEXT("FAIL"));
            Tap(PryorsKeys::Get(EPryorsAction::Slot1));
            Next();
            return;
        case 11:
            if (PC.InterruptedKind!=PryorsTrade::MedicKit || Now-PC.InterruptedAt>.5) return;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s bar_shows_interruption"),PC.FieldView().ReturnProgress>=0 ? TEXT("ok") : TEXT("FAIL"));
            Next();
            return;
        default: return;
        }
    }

    // Two Tartan Mulligans. The guest owns the neighbour. The target hull is closer in both layouts.
    void AimPair(UWorld& World,APryorsPlayerController& PC,APryorsCharacter& Me,double Now)
    {
        static TWeakObjectPtr<APryorsCar> Closer;
        const bool CityReturn=FParse::Param(FCommandLine::Get(),TEXT("GarageReturnPair"));
        if (CityReturn && World.GetNetMode()==NM_Client) return;
        const FVector Spot=FPryorsBlock::Origin+FVector(2094,8175,73);
        const FVector Behind=Spot+FVector(-343,110,28),Beside=Spot+FVector(20,-195,28);
        const FVector RearNeighbour=Spot+FVector(0,310,0),SideNeighbour=Spot+FVector(0,-450,0);
        const auto Next=[&]{ ++Stage; Since=Now; };
        if (Stage==99) return;
        if (!Since) Since=Now;
        const double Age=Now-Since;
        if (World.GetNetMode()!=NM_Client)
        {
            if (Stage>=6)
            {
                if (Stage==6)
                {
                    if (Closer.IsValid() && Closer->GetOwner() && Age<30.) return;
                    if (!Closer.IsValid() || !Closer->HasRemainingRiders())
                    {
                        UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL owner_departure"));
                        UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
                        Stage=99;
                        return;
                    }
                    Next();
                }
                else if (Stage==7 && Age>1.)
                {
                    Me.ServerDrive_Implementation(0,1,false,0);
                    Verdict(Closer.IsValid() && Me.Ride==Closer.Get() && Closer->Driver==&Me &&
                        Closer->Turn==1 && !Me.SquadId(),TEXT("owner_departure"),Me);
                    if (CityReturn)
                    {
                        Stage=9;
                        Since=Now;
                        return;
                    }
                    Me.Dismount(true);
                    Next();
                }
                else if (Stage==8 && Age>2.)
                {
                    Verdict(Closer.IsValid() && !Me.Ride && Closer->AllowsStorage(Me) &&
                        !Closer->RetireDelivery(),TEXT("borrowed_parked"),Me);
                    if (Closer.IsValid())
                    {
                        Me.TeleportTo(SideNeighbour+FVector(0,-195,28),FRotator(0,90,0));
                        Me.ServerUseVehicle_Implementation(Closer.Get(),FRotator::ZeroRotator);
                    }
                    Verdict(Closer.IsValid() && Me.Ride==Closer.Get() && Closer->Driver==&Me,TEXT("borrowed_reentry"),Me);
                    Next();
                }
                else if (Stage==9)
                {
                    auto* Buyer=Closer.IsValid() ? Cast<APryorsPlayerController>(Closer->GetOwner()) : nullptr;
                    if (!Buyer && Age<300.) return;
                    int32 Owned=0;
                    for (TActorIterator<APryorsCar> It(&World);It;++It)
                        if (Buyer && It->GetOwner()==Buyer) ++Owned;
                    Verdict(Buyer && Buyer!=&PC && Owned==1 && Buyer->GarageVehicle.Get()==Closer.Get() &&
                        Closer->FleetIndex()==APryorsCar::DefaultCar,
                        TEXT("same_vehicle"),Me);
                    Me.ServerDrive_Implementation(0,-1,false,0);
                    Verdict(Closer.IsValid() && Me.Ride==Closer.Get() && Me.RideSeat==0 && Closer->Driver==&Me && Closer->Turn==-1,
                        TEXT("uninterrupted_driver"),Me);
                    if (CityReturn)
                    {
                        const auto* OwnerPawn=Buyer ? Cast<APryorsCharacter>(Buyer->GetPawn()) : nullptr;
                        Verdict(OwnerPawn && !OwnerPawn->Ride && !Buyer->bPendingTravelDrive,TEXT("owner_on_foot"),Me);
                    }
                    if (Buyer) Buyer->ClientTravel(TEXT("/Game/Pryors/Maps/Menu?Base"),TRAVEL_Absolute);
                    Next();
                }
                else if (Stage==10 && Age>1.)
                {
                    if (Closer.IsValid() && Closer->GetOwner() && Age<20.) return;
                    World.GetAuthGameMode<APryorsGameMode>()->LeavePlay(&PC);
                    Next();
                }
                else if (Stage==11 && Age>1.)
                {
                    Verdict(!Closer.IsValid() && !Me.Ride,TEXT("borrower_return"),Me);
                    UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
                    Stage=99;
                }
                return;
            }
            APryorsCharacter* Guest=nullptr;
            for (TActorIterator<APryorsCharacter> It(&World);It;++It)
                if (*It!=&Me && !It->IsBot() && Cast<APlayerController>(It->GetController())) Guest=*It;
            if (!Guest) { Since=Now; return; }
            Guest->ShieldUntil=Guest->Clock()+60;
            auto* HostState=Me.GetPlayerState<APryorsPlayerState>();
            auto* GuestState=Guest->GetPlayerState<APryorsPlayerState>();
            if (!HostState || !GuestState || CastChecked<APryorsPlayerController>(Guest->GetController())->GarageAccount.IsEmpty()) return;
            if (CityReturn)
            {
                auto* Buyer=CastChecked<APryorsPlayerController>(Guest->GetController());
                if (!Buyer->GarageVehicle.IsValid() || Age<5.) return;
                Closer=Buyer->GarageVehicle;
                HostState->Squad=GuestState->Squad=702;
                Me.Ride=Closer.Get();
                Me.RideSeat=0;
                Closer->TakeWheel(&Me);
                Buyer->ClientTravel(TEXT("/Game/Pryors/Maps/Menu?Base"),TRAVEL_Absolute);
                Stage=6;
                Since=Now;
                return;
            }
            if (Stage==0)
            {
                if (Age<6) return;
                const auto Spawn=[&](FVector Point)
                {
                    auto* Vehicle=World.SpawnActor<APryorsCar>(Point,FRotator::ZeroRotator);
                    if (Vehicle)
                    {
                        Vehicle->SetGarageHome(Point);
                        Vehicle->Park();
                        Vehicle->bEast=Guest->East();
                        Vehicle->SelectFleetCar(APryorsCar::DefaultCar);
                    }
                    return Vehicle;
                };
                // A network TestZone guest has no saved base. Give the fixture an empty
                // in-memory profile so the normal inventory RPCs are available.
                auto* GuestPC=CastChecked<APryorsPlayerController>(Guest->GetController());
                GuestPC->bHasBase=true;
                GuestPC->FieldTick(*Guest);
                Car=Spawn(Spot);
                Closer=Spawn(RearNeighbour);
                if (!Car.IsValid() || !Closer.IsValid()) { UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL spawn")); Stage=99; return; }
                Closer->SetOwner(Guest->GetController());
                Guest->TeleportTo(Behind,FRotator::ZeroRotator);
                Car->SetOwner(Me.GetController());
                for (int32 Model : APryorsCar::GarageCars)
                {
                    const bool Passed=Car->SelectFleetCar(Model) && Car->AllowsOccupant(Me) &&
                        Car->AllowsStorage(Me) && !Car->AllowsOccupant(*Guest) && !Car->AllowsStorage(*Guest);
                    Verdict(Passed,*FString::Printf(TEXT("locked_model_%d"),Model),*Guest);
                    HostState->Squad=GuestState->Squad=701;
                    Verdict(Car->AllowsOccupant(*Guest) && Car->AllowsStorage(*Guest),
                        *FString::Printf(TEXT("squad_model_%d"),Model),*Guest);
                    HostState->Squad=GuestState->Squad=0;
                }
                Car->SelectFleetCar(APryorsCar::DefaultCar);
                HostState->Squad=GuestState->Squad=701;
                Guest->ServerHatch_Implementation(Car.Get());
                Verdict(Car->bOpen && !GuestPC->FieldCarries(BayHeists::PickKind),TEXT("squad_hatch"),*Guest);
                Guest->ServerHatch_Implementation(Car.Get());
                HostState->Squad=GuestState->Squad=0;
                Verdict(Closer->AllowsOccupant(*Guest) && Closer->AllowsStorage(*Guest),TEXT("owner_access"),*Guest);
                Guest->ServerHatch_Implementation(Car.Get());
                Verdict(!Car->bOpen && Car->CanAccessBoot(*Guest),TEXT("locked_hatch"),*Guest);
                GuestPC->ServerFieldAccess_Implementation(0,uint8(PryorsFieldInventoryUI::EMode::Vehicle),Car.Get());
                Verdict(!Car->bOpen && GuestPC->GrantHeistItem(BayHeists::PickKind),TEXT("locked_inventory"),*Guest);
                Next();
            }
            else if (Age>60 || Closer->Driver || Closer->bOpen)
            {
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL stage=%d guest=%s wrong_boot=%d wrong_driver=%d"),Stage,
                    *(Guest->GetActorLocation()-Spot).ToString(),int(Closer->bOpen),int(Closer->Driver!=nullptr));
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
                Stage=99;
            }
            else if (Stage==1 && Car->bOpen)
            {
                Verdict(!Guest->Ride && Guest->GetDistanceTo(Closer.Get())>Guest->GetDistanceTo(Car.Get()) &&
                    FVector::Dist(Guest->GetActorLocation(),Closer->Boot())>FVector::Dist(Guest->GetActorLocation(),Car->Boot()),
                    TEXT("target_boot"),*Guest);
                Next();
            }
            else if (Stage==2 && !Car->bOpen)
            {
                Guest->TeleportTo(Beside,FRotator(0,90,0));
                bool AllDenied=true;
                for (int32 Model : APryorsCar::GarageCars)
                {
                    const bool Selected=Car->SelectFleetCar(Model);
                    Guest->ServerUseVehicle_Implementation(Car.Get(),FRotator::ZeroRotator);
                    AllDenied &= Selected && Car->AllowsStorage(*Guest) && !Car->AllowsOccupant(*Guest) &&
                        !Guest->Ride && !Car->Driver;
                    if (Guest->Ride) break;
                }
                Verdict(AllDenied && Car->SelectFleetCar(APryorsCar::DefaultCar),TEXT("pick_no_entry"),*Guest);
                Guest->Ride=Car.Get();
                Guest->RideSeat=1;
                Guest->ServerChangeSeat_Implementation(0);
                Verdict(Guest->RideSeat==1 && !Car->Driver,TEXT("private_wheel"),*Guest);
                Guest->Ride=nullptr;
                Guest->RideSeat=0;
                HostState->Squad=GuestState->Squad=701;
                Me.Ride=Car.Get();
                Me.RideSeat=0;
                Car->TakeWheel(&Me);
                Guest->ServerUseVehicle_Implementation(Car.Get(),FRotator::ZeroRotator);
                Verdict(Guest->Ride==Car.Get() && Guest->RideSeat==1 && Car->Driver==&Me,TEXT("squad_passenger"),*Guest);
                Me.Ride=nullptr;
                Car->ReleaseDriver(false);
                Guest->ServerChangeSeat_Implementation(0);
                Guest->ServerDrive_Implementation(0,1,false,0);
                Verdict(Car->Driver==Guest && Car->Turn==1,TEXT("squad_driver"),*Guest);
                World.GetAuthGameMode<APryorsGameMode>()->LeaveSquad(GuestState);
                Next();
            }
            else if (Stage==3 && Age>.5)
            {
                Verdict(!Guest->Ride && !Car->Driver && !Car->AllowsOccupant(*Guest),TEXT("squad_left"),*Guest);
                Closer->SetGarageHome(SideNeighbour);
                Closer->Park();
                Guest->TeleportTo(Beside,FRotator(0,90,0));
                Car->SetOwner(nullptr);
                Next();
            }
            else if (Stage==4 && Guest->Ride)
            {
                Verdict(Guest->Ride==Car.Get() && Car->Driver==Guest && !Car->bOpen,TEXT("target_driver"),*Guest);
                Next();
            }
            else if (Stage==5 && Age>3)
            {
                HostState->Squad=GuestState->Squad=702;
                Me.Ride=Closer.Get();
                Me.RideSeat=0;
                Closer->TakeWheel(&Me);
                CastChecked<APlayerController>(Guest->GetController())->ClientTravel(
                    TEXT("/Game/Pryors/Maps/Menu?Base"),TRAVEL_Absolute);
                Next();
            }
            return;
        }
        static double LastReport=0;
        if (Now-LastReport>3.)
        {
            LastReport=Now;
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT waiting stage=%d pos=%s ready=%d cars=%d,%d owner=%d inventory=%d"),Stage,
                *(Me.GetActorLocation()-Spot).ToString(),int(PC.FieldReady()),int(Car.IsValid()),int(Closer.IsValid()),
                int(Closer.IsValid() && Closer->GetOwner()==&PC),int(PC.FieldOpen()));
        }
        if (!World.GetGameViewport() || !PC.FieldReady()) return;
        const auto Tap=[&](FKey Key)
        {
            for (const auto Event:{IE_Pressed,IE_Released})
                PC.InputKey(FInputKeyEventArgs(World.GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    Key,Event,Event==IE_Pressed ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        };
        if (Stage==0 || Stage==3)
        {
            const bool Boot=Stage==0;
            if (FVector::Dist2D(Me.GetActorLocation(),Boot ? Behind : Beside)>12.) return;
            for (TActorIterator<APryorsCar> It(&World);It;++It)
            {
                if (FVector::Dist2D(It->GetActorLocation(),Spot)<10.) Car=*It;
                if (FVector::Dist2D(It->GetActorLocation(),Boot ? RearNeighbour : SideNeighbour)<10.) Closer=*It;
            }
            if (!Car.IsValid() || !Closer.IsValid() || Closer->GetOwner()!=&PC ||
                FVector::Dist2D(Closer->GetActorLocation(),Boot ? RearNeighbour : SideNeighbour)>10.) return;
            PC.SetControlRotation(Boot ? FRotator(-46,-56,0) : FRotator(0,90,0));
            Next();
        }
        else if ((Stage==1 || Stage==4) && Age>1.)
        {
            const FPryorsInteractionRay Ray(Me);
            const bool Rear=Stage==1;
            bool SelectedBoot=false;
            const bool Correct=APryorsCar::UnderCrosshair(Me,SelectedBoot)==Car.Get() && SelectedBoot==Rear &&
                Me.GetDistanceTo(Closer.Get())>Me.GetDistanceTo(Car.Get()) &&
                (Rear ? Ray.Score(Car->Boot(),FVector(34,66,24),Car->GetActorQuat())==DBL_MAX :
                    FMath::Abs(Ray.Direction.Z)<.01 && Ray.Origin.Z>Car->GetActorLocation().Z+Car->CollisionExtent().Z);
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s %s near=%.1f target=%.1f ray=%s"),Correct ? TEXT("ok") : TEXT("FAIL"),
                Rear ? TEXT("bumper_not_lid") : TEXT("adjacent_owned_car"),Me.GetDistanceTo(Closer.Get()),Me.GetDistanceTo(Car.Get()),*Ray.Direction.ToString());
            Tap(EKeys::E);
            Next();
        }
        else if (Stage==2 && PC.FieldOpen() && Car->bOpen && Age>1.)
        {
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s target_inventory"),!Closer->bOpen && !Me.Ride ? TEXT("ok") : TEXT("FAIL"));
            Tap(EKeys::Escape);
            Next();
        }
        else if (Stage==5 && Me.Ride)
        {
            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s target_ride"),Me.Ride==Car.Get() && !PC.FieldOpen() ? TEXT("ok") : TEXT("FAIL"));
            Stage=99;
        }
    }

    // Measure the rendered body against the flat TestZone road, independently
    // of the capsule offset and of the server's view of the character.
    void CheckInjectionFloor(APryorsCharacter& P,double Age)
    {
        FHitResult Floor;
        const FVector Centre=P.GetActorLocation();
        if (P.GetWorld()->LineTraceSingleByChannel(Floor,Centre,Centre-FVector(0,0,200),
            ECC_WorldStatic,FCollisionQueryParams(SCENE_QUERY_STAT(InjectionFloor),false,&P)))
        {
            for (USceneComponent* Child:P.GetMesh()->GetAttachChildren())
            {
                auto* Body=Cast<USkeletalMeshComponent>(Child);
                if (!Body || !Body->ComponentHasTag(TEXT("PryorsStreet")) || !Body->IsVisible()) continue;
                TArray<FVector3f> Rest,Skin;
                if (!PryorsSkinSample::Bind(*Body,Rest)) continue;
                PryorsSkinSample::Skin(*Body,Rest,Skin,1,true);
                if (Skin.IsEmpty()) continue;
                double Gap=DBL_MAX;
                for (const auto& Vertex:Skin)
                    Gap=FMath::Min(Gap,Body->GetComponentTransform().TransformPosition(FVector(Vertex)).Z-Floor.ImpactPoint.Z);
                UE_LOG(LogTemp,Display,TEXT("SEAT_FLOOR time=%.3f gap=%.3f offset=%.2f vertices=%d"),
                    Age,Gap,P.GetMesh()->GetRelativeLocation().Z,Skin.Num());
                return;
            }
        }
        UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT FAIL missing_floor_sample"));
    }

    // The remote opponent uses the ordinary camera, fire input and damage path.
    void ObserveRevival(UWorld& World,APryorsCharacter& Me,double Now)
    {
        const bool Split=FParse::Param(FCommandLine::Get(),TEXT("SplitCredit"));
        const bool Finish=FParse::Param(FCommandLine::Get(),TEXT("FinishOnly"));
        auto* PC=CastChecked<APryorsPlayerController>(Me.GetController());
        if (!World.GetGameViewport()) return;
        const auto Capture=[](const TCHAR* Name)
        {
            FString Path;
            if (FParse::Value(FCommandLine::Get(),TEXT("SeatShot="),Path))
                FScreenshotRequest::RequestScreenshot(FPaths::GetPath(Path)/Name,true,false);
        };
        const auto Fire=[&](bool Press)
        {
            PC->InputKey(FInputKeyEventArgs(World.GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                EKeys::LeftMouseButton,Press ? IE_Pressed : IE_Released,Press ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        };
        static double ReleaseAt=0,NextShot=0;
        static double VisibilityStart=-1.;
        static float FirstVisible=-1.f;
        const bool PartialShot=Finish && FParse::Param(FCommandLine::Get(),TEXT("PartialHit"));
        const bool Recover=FParse::Param(FCommandLine::Get(),TEXT("RecoverAfterHit"));
        static bool SentPartial=false;
        const bool RescueTest=FParse::Param(FCommandLine::Get(),TEXT("SquadLife"));
        const bool CornerTest=RescueTest && FParse::Param(FCommandLine::Get(),TEXT("RescueCorner"));
        const bool WallTest=CornerTest || (RescueTest && FParse::Param(FCommandLine::Get(),TEXT("RescueWall")));
        const FVector RescueOrigin=FPryorsBlock::Origin+FVector(2094,8175,73);
        constexpr double RearFace=204.,SideFace=105.;
        const bool Repeat=FParse::Param(FCommandLine::Get(),TEXT("RepeatKnocker"));
        const bool NewKnock=FParse::Param(FCommandLine::Get(),TEXT("NewKnock"));
        if (ReleaseAt && Now>=ReleaseAt) { Fire(false); ReleaseAt=0; }
        for (TActorIterator<APryorsCharacter> It(&World);It;++It)
        {
            auto* P=*It;
            if (P==&Me || P->IsBot() || !P->GetPlayerState()) continue;
            if (RescueTest)
            {
                if (!Me.GetPlayerState() || P->SquadId()!=703 ||
                    P->GetPlayerState()->GetPlayerId()>=Me.GetPlayerState()->GetPlayerId()) continue;
                if (Stage==0)
                {
                    if (P->GetDistanceTo(&Me)>(Finish ? 210 : 950)) continue;
                    if (WallTest)
                    {
                        for (int32 I=0;I<(CornerTest ? 2 : 1);++I)
                        {
                            auto* Wall=World.SpawnActor<AStaticMeshActor>(RescueOrigin+
                                (I ? FVector(0,SideFace+10,170) : FVector(RearFace+10,0,170)),FRotator::ZeroRotator);
                            if (!Wall) { UE_LOG(LogTemp,Error,TEXT("SEAT_CLIENT FAIL wall spawn")); return; }
                            Wall->SetMobility(EComponentMobility::Movable);
                            auto* Surface=Wall->GetStaticMeshComponent();
                            Surface->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
                            Surface->SetCollisionProfileName(TEXT("BlockAll"));
                            Wall->SetActorScale3D(I ? FVector(12,.2,6) : FVector(.2,12,6));
                            if (!Surface->GetStaticMesh() || Surface->GetCollisionResponseToChannel(ECC_Camera)!=ECR_Block)
                                UE_LOG(LogTemp,Error,TEXT("SEAT_CLIENT FAIL camera blocker"));
                        }
                    }
                    Stage=Finish ? 5 : 3;
                    Since=Now;
                }
            }
            else if ((Split && P->East()==Me.East()) || (Stage==0 && !P->Ride)) continue;
            FVector Eye;
            FRotator Look;
            PC->GetPlayerViewPoint(Eye,Look);
            const FVector Target=P->GetMesh()->GetBoneLocation(TEXT("spine_03"))+
                (Finish && Stage==6 ? FVector(0,0,6) : FVector::ZeroVector);
            if (WallTest && Finish)
            {
                const double Sweep=Me.Patient==P ? FMath::SmoothStep(.5,4.,P->Clock()-P->RescueStart) :
                    (Stage>=8 ? 1. : 0.);
                PC->SetControlRotation(FRotator(-25.,-180.+(CornerTest ? 95. : 26.)*Sweep,0.));
            }
            else PC->SetControlRotation((Target-Eye).Rotation());
            const auto Next=[&]{ ++Stage; Since=Now; };
            const double Age=Now-Since;
            if (RescueTest && Finish && (Stage==6 || (Stage==8 && Age<3.9)))
            {
                static double Started=-1.;
                if (Me.Patient==P && Started<0.) Started=Now;
                if (Started>=0.)
                {
                    const FVector Head=Me.GetMesh()->GetBoneLocation(TEXT("head"));
                    const double Gap=FVector::Distance(Head,Eye);
                    if (WallTest)
                    {
                        double BodyGap=Gap;
                        for (const auto* Runner : {&Me,P})
                        {
                            const auto* Mesh=Runner->GetMesh();
                            BodyGap=FMath::Min(BodyGap,FVector::Distance(Eye,Mesh->GetBoneLocation(TEXT("head"))));
                            BodyGap=FMath::Min(BodyGap,FVector::Distance(Eye,FMath::ClosestPointOnSegment(Eye,
                                Mesh->GetBoneLocation(TEXT("pelvis")),Mesh->GetBoneLocation(TEXT("spine_05")))));
                        }
                        const FVector LocalEye=Eye-RescueOrigin;
                        UE_LOG(LogTemp,Display,TEXT("RESCUE_CLEAR rear=%.2f side=%.2f body=%.2f"),
                            RearFace-LocalEye.X,CornerTest ? SideFace-LocalEye.Y : 999.,BodyGap);
                    }
                    UE_LOG(LogTemp,Display,TEXT("RESCUE_CAMERA seconds=%.3f helping=%d gap=%.2f"),
                        Now-Started,int32(Me.Patient==P),Gap);
                    static int32 Sample=0;
                    if (Me.Patient==P && Sample<4 && Now-Started>=.55+Sample)
                    {
                        Capture(*FString::Printf(TEXT("rescue-%d.png"),Sample));
                        ++Sample;
                    }
                    static bool SavedRise=false;
                    if (Stage==8 && Age>.6 && !SavedRise) { Capture(TEXT("rise.png")); SavedRise=true; }
                    static int32 RiseSample=0;
                    if (Stage==8 && RiseSample<4 && Age>=.95+RiseSample*.8)
                    {
                        Capture(*FString::Printf(TEXT("stand-%d.png"),RiseSample));
                        ++RiseSample;
                    }
                }
            }
            if (NewKnock && Stage==9 && Age>.6 && Age<1.6)
            {
                static bool SavedDown=false;
                if (!SavedDown) { Capture(TEXT("feed-down.png")); SavedDown=true; }
            }
            if (Finish && Stage==0)
            {
                // This client waits through the vehicle knock and the recovery.
                Stage=1;
                return;
            }
            if (Finish && Stage==1)
            {
                if (P->Downed() && P->Consuming==PryorsTrade::Syringe) Stage=2;
                return;
            }
            if (Finish && Stage==2)
            {
                if (P->OnFootNow()) Stage=5;
                return;
            }
            if ((Stage==1 || Stage==2) && P->Consuming==PryorsTrade::Syringe)
            {
                if (Stage==1)
                {
                    Capture(TEXT("injecting.png"));
                    Next();
                }
                const double Elapsed=Now-Since;
                CheckInjectionFloor(*P,Elapsed);
                static int32 Sample=1;
                if (Sample<=3 && Elapsed>=Sample)
                {
                    Capture(*FString::Printf(TEXT("injecting-%d.png"),Sample));
                    ++Sample;
                }
            }
            else if (Stage==0) Next();
            else if (Stage==2 && P->OnFootNow())
            {
                VisibilityStart=-1.;
                FirstVisible=-1.f;
                Next();
            }
            else if (Stage==3 && Age>1.8)
            {
                // A screenshot request precedes rendering. Wait for fresh on-screen
                // timestamps so a slow frame or a shadow pass cannot decide the result.
                const auto* Mesh=P->GetMesh();
                if (VisibilityStart<0.)
                {
                    VisibilityStart=Now;
                    Capture(TEXT("revived.png"));
                    UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT visibility_start time=%.4f last=%.4f"),
                        Now,Mesh->GetLastRenderTimeOnScreen());
                    return;
                }
                int32 Width=0,Height=0;
                PC->GetViewportSize(Width,Height);
                FVector2D Pixel=FVector2D::ZeroVector;
                const bool InView=PC->ProjectWorldLocationToScreen(Target,Pixel) &&
                    Pixel.X>=0 && Pixel.X<Width && Pixel.Y>=0 && Pixel.Y<Height;
                const float Rendered=Mesh->GetLastRenderTimeOnScreen();
                const bool Ready=P->OnFootNow() && !P->IsHidden() && Mesh->IsVisible() && InView;
                if (!Ready) FirstVisible=-1.f;
                if (Ready && FirstVisible<0.f && Rendered>VisibilityStart) FirstVisible=Rendered;
                const bool Visible=Ready && FirstVisible>=0.f && Rendered>FirstVisible;
                if (!Visible && Now-VisibilityStart<4.) return;
                UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT %s opponent_visible distance=%.0f first=%.4f last=%.4f pixel=%.0f,%.0f viewport=%dx%d ready=%d"),
                    Visible ? TEXT("ok") : TEXT("FAIL"),P->GetDistanceTo(&Me),FirstVisible,Rendered,
                    Pixel.X,Pixel.Y,Width,Height,int32(Ready));
                Next();
            }
            else if (Stage==4 && Age>1.) Next();
            else if (Stage==5 && P->Downed())
            {
                Capture(TEXT("knocked-again.png"));
                NextShot=Now+(Finish ? 1.15 : 1.5);
                Next();
            }
            else if (RescueTest && Finish && Stage==6 && P->Downed())
            {
                static bool Requested=false;
                if (!Requested && Age>.7) { Me.PressUse(); Requested=true; }
                static bool Saved=false;
                if (!Saved && Me.Patient==P && Age>2.) { Capture(TEXT("rescue.png")); Saved=true; }
            }
            else if (Recover && Stage==6 && P->OnFootNow() && P->HP>0)
            {
                if (RescueTest && Finish) Me.ReleaseUseKey();
                Capture(TEXT("recovered.png"));
                Next();
                if (NewKnock) { Stage=8; NextShot=Now+(RescueTest ? 4.5 : 2.); }
            }
            else if (NewKnock && Stage==8 && P->Downed())
            {
                Capture(TEXT("new-knock.png"));
                Next();
            }
            else if ((Stage==5 || Stage==6 || (NewKnock && Stage==9)) && P->Out())
            {
                Capture(TEXT("eliminated.png"));
                UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT ok opponent_eliminated"));
                Stage=7;
                Since=Now;
            }
            else if (Stage==7)
            {
                // The score and the victim's state can arrive on different actor channels.
                if ((!Recover || NewKnock) && Age<.55) return;
                if (!Recover || NewKnock)
                {
                    if (const auto* State=World.GetGameState<APryorsGameState>())
                    {
                        if (State->Kills.IsEmpty() || State->Kills.Last().Knocked) return;
                        Capture(TEXT("feed-death.png"));
                    }
                }
                if (Recover && !NewKnock && (Age<PryorsDown::BleedSeconds || !P->OnFootNow() || P->KOs || P->HP<=0)) return;
                if (Split)
                {
                    for (TActorIterator<APryorsCharacter> Ally(&World);Ally;++Ally)
                    {
                        if (*Ally==&Me || *Ally==P || Ally->IsBot() || !Ally->GetPlayerState() || (!RescueTest && Ally->East()!=Me.East())) continue;
                        const int32 First=Finish ? Ally->KOs : Me.KOs;
                        const int32 Last=Finish ? Me.KOs : Ally->KOs;
                        const bool Bleeding=FParse::Param(FCommandLine::Get(),TEXT("RevivalBleed"));
                        const int32 ExpectedFirst=Recover ? 1+int32(Repeat) : int32(Bleeding);
                        const int32 ExpectedLast=Recover ? int32(NewKnock && !Repeat) : int32(!Bleeding);
                        if (First==ExpectedFirst && Last==ExpectedLast && !P->KOs)
                        {
                            UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT ok %s id=%d knock=%d finish=%d"),
                                Finish ? TEXT("finisher_view") : TEXT("knocker_view"),Me.GetPlayerState()->GetPlayerId(),First,Last);
                            Stage=99;
                        }
                    }
                }
                else if (Me.KOs==1)
                {
                    UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT ok replicated_kill kos=%d"),Me.KOs);
                    Stage=99;
                }
            }
            else if (((NewKnock && Stage==8 && Finish!=Repeat && P->OnFootNow()) ||
                (Stage==5 && !Finish) || (Stage==6 && (!Split || (Finish && !FParse::Param(FCommandLine::Get(),TEXT("ControlledFinish")))) &&
                (!FParse::Param(FCommandLine::Get(),TEXT("RevivalBleed")) || (PartialShot && !SentPartial)))) && Now>NextShot)
            {
                UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT firing ammo=%d hp=%d down=%d"),Me.Ammo(),P->HP,P->DownHP);
                Fire(true);
                ReleaseAt=Now+.06;
                if (PartialShot) SentPartial=true;
                // Allow the new knock to replicate before attempting another round.
                NextShot=Now+(RescueTest || (NewKnock && Stage==8) ? 1.5 : .42);
                if (Finish && Me.Ammo()==29) Capture(TEXT("aim.png"));
            }
            return;
        }
    }

    // Both peers must see the body leave the van before the syringe completes.
    void KnockPair(UWorld& World,APryorsCharacter& Me)
    {
        if (Stage==99) return;
        const double Now=World.GetTimeSeconds();
        const bool Visual=FParse::Param(FCommandLine::Get(),TEXT("VisualRevival"));
        const bool Bleed=FParse::Param(FCommandLine::Get(),TEXT("RevivalBleed"));
        static double NextImpact=0;
        const bool Partial=FParse::Param(FCommandLine::Get(),TEXT("PartialHit"));
        const bool During=FParse::Param(FCommandLine::Get(),TEXT("HitDuringInjection"));
        static double InjectionEnd=0.;
        const bool RescueTest=FParse::Param(FCommandLine::Get(),TEXT("SquadLife"));
        const bool NewKnock=FParse::Param(FCommandLine::Get(),TEXT("NewKnock"));
        const bool Recover=FParse::Param(FCommandLine::Get(),TEXT("RecoverAfterHit"));
        static int32 StartAmmo=0,PreviousHealth=0,HitLoss=0;
        const bool Split=FParse::Param(FCommandLine::Get(),TEXT("SplitCredit"));
        const auto Next=[&]{ ++Stage; Since=Now; };
        const auto Detached=[](APryorsCharacter& P)
        {
            return P.Present() && P.GetMesh()->GetAttachParent()==P.GetCapsuleComponent() &&
                P.GetMesh()->IsVisible() && P.GetCapsuleComponent()->IsQueryCollisionEnabled() &&
                P.GetCharacterMovement()->MovementMode!=MOVE_None;
        };
        if (World.GetNetMode()==NM_Client)
        {
            if (Visual) return ObserveRevival(World,Me,Now);
            if (Stage==0 && Me.Ride) Next();
            else if (Stage==1 && Me.Downed() && Detached(Me))
            {
                UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT ok down_outside"));
                Next();
            }
            else if (Stage==2 && Me.OnFootNow() && Detached(Me))
            {
                UE_LOG(LogTemp,Display,TEXT("SEAT_CLIENT ok revived_visible"));
                Next();
            }
            if (Stage==3) Me.AddMovementInput(FVector::ForwardVector);
            return;
        }
        // The driver hosts. The two attackers join in order, on the same side.
        APryorsCharacter* Remote=nullptr;
        APryorsCharacter* Finisher=nullptr;
        for (TActorIterator<APryorsCharacter> It(&World);It;++It)
        {
            if (*It==&Me || It->IsBot() || !It->GetPlayerState() || !Cast<APlayerController>(It->GetController())) continue;
            if (!Remote) Remote=*It;
            else if (Split) Finisher=*It;
        }
        if (!Remote || (Split && !Finisher)) return;
        if (Split && Remote->GetPlayerState()->GetPlayerId()>Finisher->GetPlayerState()->GetPlayerId())
            Swap(Remote,Finisher);
        const bool Repeat=FParse::Param(FCommandLine::Get(),TEXT("RepeatKnocker"));
        auto* Scorer=Split && (!Bleed || (NewKnock && !Repeat)) ? Finisher : Remote;
        auto* OtherAttacker=Scorer==Remote ? Finisher : Remote;
        const int32 ExpectedOther=int32(NewKnock && !Repeat);
        {
            auto* P=Visual ? &Me : Remote;
            auto* PC=Cast<APryorsPlayerController>(P->GetController());
            if (!PC) return;
            if (!Visual) P->ShieldUntil=P->Clock()+60;
            static int32 InitialKills=0;
            if (Stage==0)
            {
                if (Split)
                {
                    PryorsAlpha::JoinTeam(World,*P->GetPlayerState<APryorsPlayerState>(),0);
                    PryorsAlpha::JoinTeam(World,*Remote->GetPlayerState<APryorsPlayerState>(),1);
                    PryorsAlpha::JoinTeam(World,*Finisher->GetPlayerState<APryorsPlayerState>(),RescueTest ? 0 : 1);
                }
                Next();
            }
            else if (Stage==1 && Now-Since>5)
            {
                Verdict(P->CarriesSyringe(),TEXT("alpha_syringe"),*P);
                const FVector Spot=FPryorsBlock::Origin+FVector(2094,8175,73);
                if (Visual)
                {
                    InitialKills=Remote->KOs;
                    Verdict(Remote->East()!=P->East(),TEXT("opposite_teams"),*Remote);
                    Remote->TeleportTo(Spot+FVector(Split ? -100 : 140,-780,24),FRotator(0,90,0));
                    Remote->GetController()->ClientSetRotation(FRotator(0,90,0),true);
                    if (Split)
                    {
                        Verdict(PryorsAlpha::SameTeam(*Finisher,RescueTest ? *P : *Remote) && !PryorsAlpha::SameTeam(*P,*Remote) &&
                            !InitialKills && !Finisher->KOs && !P->KOs,
                            TEXT("three_zero_scores"),*Finisher);
                        UE_LOG(LogTemp,Display,TEXT("SEAT_TEST roles knock=%d finish=%d victim=%d"),
                            Remote->GetPlayerState()->GetPlayerId(),Finisher->GetPlayerState()->GetPlayerId(),P->GetPlayerState()->GetPlayerId());
                        if (RescueTest)
                        {
                            P->TeleportTo(Spot+FVector(0,0,24),FRotator(0,-90,0));
                            Finisher->TeleportTo(Spot+FVector(155,0,24),FRotator(0,180,0));
                            for (auto* Member : {P,Finisher})
                            {
                                auto* Identity=Member->GetPlayerState<APryorsPlayerState>();
                                Identity->Squad=703;
                                Identity->ForceNetUpdate();
                            }
                            Verdict(P->SquadMate(*Finisher) && !P->SquadMate(*Remote),TEXT("rescue_team"),*P);
                            Stage=6;
                            Since=Now;
                            return;
                        }
                        Finisher->TeleportTo(Spot+FVector(140,-780,24),FRotator(0,90,0));
                        Finisher->GetController()->ClientSetRotation(FRotator(0,90,0),true);
                    }
                }
                Car=World.SpawnActor<APryorsCar>(Spot,FRotator::ZeroRotator);
                if (!Car.IsValid() || !Car->SelectFleetCar(APryorsCar::ProxityVariant))
                {
                    UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL spawn"));
                    Stage=99;
                    return;
                }
                Car->SetGarageHome(Spot);
                Car->Park();
                Car->TakeWheel(P);
                P->Ride=Car.Get();
                P->RideSeat=0;
                Next();
            }
            else if (Stage==2 && Now-Since>3)
            {
                Verdict(P->Ride==Car.Get() && Car->Driver==P,TEXT("van_driver"),*P);
                P->HP=0;
                World.GetAuthGameMode<APryorsGameMode>()->Fall(P);
                Next();
            }
            else if (Stage==3 && Now-Since>1)
            {
                const FVector Local=Car->GetActorTransform().InverseTransformPosition(P->GetActorLocation());
                Verdict(P->Downed() && Detached(*P) && !Car->Driver &&
                    FMath::Abs(Local.Y)>Car->CollisionExtent().Y,TEXT("knock_ejected"),*P);
                PC->BeginSyringeHold(*P);
                Verdict(P->Consuming==PryorsTrade::Syringe,TEXT("injecting"),*P);
                Next();
            }
            else if (Visual && Stage==4 && P->OnFootNow())
            {
                Verdict(Detached(*P) && !P->CarriesSyringe(),TEXT("syringe_revived"),*P);
                // The vehicle recovery consumed the initial syringe.
                if (Recover) PC->Wallet.Carry+=PryorsTrade::Unit(PryorsTrade::Syringe);
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST revived hp=%d armor=%d"),P->HP,P->Armor);
                Next();
            }
            else if (Visual && Stage==5)
            {
                if (P->GetActorLocation().X<Car->GetActorLocation().X+310 && Now-Since<1.5)
                    P->AddMovementInput(FVector::ForwardVector);
                else
                {
                    Verdict(P->GetDistanceTo(Car.Get())>350,TEXT("syringe_walk"),*P);
                    Next();
                }
            }
            else if (Visual && Stage==6 && P->Downed())
            {
                Verdict(P->HP==0 && P->DownHP>0,TEXT("enemy_knock"),*P);
                Verdict(Remote->KOs==InitialKills && P->DownCredit.Killer.Get()==Remote && (!Split || !Finisher->KOs),
                    TEXT("credit_pending"),*Remote);
                if (Partial)
                {
                    StartAmmo=Finisher->Ammo();
                    PreviousHealth=P->DownHP;
                    HitLoss=0;
                    if (Recover && During)
                    {
                        PC->BeginSyringeHold(*P);
                        InjectionEnd=P->ConsumeEnd;
                    }
                }
                Next();
            }
            else if (RescueTest && Stage==7 && P->Rescuer==Finisher)
            {
                Verdict(Finisher->Patient==P && P->Downed() && !P->Consuming &&
                    !Remote->KOs && !Finisher->KOs,TEXT("rescue_started"),*P);
                Stage=9;
                Since=Now;
            }
            else if (Visual && Partial && !RescueTest && Stage==7 && P->Downed() && Now-Since<PryorsDown::BleedSeconds+5.)
            {
                if (!HitLoss && PreviousHealth-P->DownHP>5)
                {
                    HitLoss=PreviousHealth-P->DownHP;
                    UE_LOG(LogTemp,Display,TEXT("SEAT_TEST partial before=%d after=%d seconds=%.3f"),PreviousHealth,P->DownHP,Now-Since);
                    Verdict(P->DownHP>0 && Finisher->Ammo()==StartAmmo-1 && P->DownCredit.Killer.Get()==Remote &&
                        !Remote->KOs && !Finisher->KOs && !P->KOs,TEXT("nonlethal_hit"),*Finisher);
                    if (Recover)
                    {
                        if (!During) PC->BeginSyringeHold(*P);
                        Verdict(P->Consuming==PryorsTrade::Syringe && (!During || P->ConsumeEnd==InjectionEnd),
                            TEXT("second_injection"),*P);
                        Stage=9;
                        Since=Now;
                    }
                }
                PreviousHealth=P->DownHP;
            }
            else if (Recover && Stage==9 && P->OnFootNow())
            {
                if (RescueTest)
                {
                    UE_LOG(LogTemp,Display,TEXT("SEAT_TEST teammate=%d seconds=%.3f hp=%d syringe=%d"),
                        Finisher->GetPlayerState()->GetPlayerId(),Now-Since,P->HP,int32(P->CarriesSyringe()));
                    Verdict(Now-Since>=PryorsDown::ReviveSeconds-.5 && !P->Rescuer && !Finisher->Patient &&
                        P->HP==PryorsDown::ReviveHealth && Finisher->Ammo()==StartAmmo,TEXT("teammate_revived"),*P);
                }
                Verdict(Detached(*P) && P->CarriesSyringe()==RescueTest && P->HP>0 && !P->DownCredit.Killer.IsValid(),
                    TEXT("credit_cleared"),*P);
                const auto& Feed=World.GetGameState<APryorsGameState>()->Kills;
                Verdict(!Feed.IsEmpty() && Feed.Last().Knocked && Feed.Last().VictimKey==P->GetUniqueID(),
                    TEXT("no_revival_feed_event"),*P);
                Verdict(!P->KOs && Remote->KOs==1 && !Finisher->KOs,TEXT("revival_credit"),*Remote);
                if (NewKnock)
                {
                    if (!RescueTest) Verdict(Finisher->Ammo()==StartAmmo-1,TEXT("single_round"),*Finisher);
                    InitialKills=Scorer->KOs;
                    StartAmmo=Scorer->Ammo();
                }
                Next();
            }
            else if (NewKnock && Stage==10 && P->Downed())
            {
                Verdict(P->DownCredit.Killer.Get()==Scorer && Remote->KOs==1 && !Finisher->KOs && !P->KOs &&
                    Scorer->Ammo()<StartAmmo,TEXT("new_knock_credit"),*Scorer);
                StartAmmo=Scorer->Ammo();
                Next();
            }
            else if (Recover && !NewKnock && Stage==10)
            {
                if (P->Out() || P->Downed() || P->KOs || Remote->KOs!=1 || Finisher->KOs)
                {
                    UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL unexpected elimination after recovery"));
                }
                else if (Now-Since<PryorsDown::BleedSeconds+4.) return;
                Verdict(Finisher->Ammo()==StartAmmo-1,TEXT("single_round"),*Finisher);
                Verdict(P->OnFootNow() && P->HP>0 && !P->DownCredit.Killer.IsValid() && !P->KOs &&
                    Remote->KOs==1 && !Finisher->KOs,TEXT("revival_counted_once"),*P);
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST final knock=%d finish=%d victim=%d hp=%d elapsed=%.2f"),
                    Remote->KOs,Finisher->KOs,P->KOs,P->HP,Now-Since);
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
                Stage=99;
            }
            else if (Visual && Split && Stage==7 && P->Downed() && Now-Since>2. && Now>NextImpact &&
                FParse::Param(FCommandLine::Get(),TEXT("ControlledFinish")))
            {
                const FVector Contact[]={P->GetActorLocation()+FVector(0,0,40)};
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST controlled impact down=%d"),P->DownHP);
                Finisher->HitRunner(P,MakeArrayView(Contact),1);
                NextImpact=Now+.4;
            }
            else if (Visual && Stage==(NewKnock ? 11 : 7) && P->Out())
            {
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST elimination seconds=%.3f before=%d after=%d"),Now-Since,InitialKills,Scorer->KOs);
                if (NewKnock) Verdict(Scorer->Ammo()==StartAmmo,TEXT("stopped_after_knock"),*Scorer);
                else if (Partial) Verdict(HitLoss>0 && Finisher->Ammo()==StartAmmo-1 && PreviousHealth==1,TEXT("single_round"),*Finisher);
                if (Bleed)
                {
                    const double Expected=PryorsDown::BleedSeconds-(Partial && !NewKnock ? HitLoss/PryorsDown::BleedRate : 0.);
                    Verdict(FMath::Abs(Now-Since-Expected)<.75 && !P->DownHP,TEXT("bled_out"),*P);
                }
                Verdict(Scorer->KOs==InitialKills+1,TEXT("enemy_kill_credit"),*Scorer);
                if (Split) Verdict(OtherAttacker->KOs==ExpectedOther && !P->KOs,NewKnock ? TEXT("both_lives") :
                    Bleed ? TEXT("only_knocker") : TEXT("only_finisher"),*OtherAttacker);
                Stage=8;
                Since=Now;
            }
            else if (Visual && Stage==8 && Now-Since>2.)
            {
                Verdict(Scorer->KOs==InitialKills+1 && (!Split || (OtherAttacker->KOs==ExpectedOther && !P->KOs)),TEXT("counted_once"),*Scorer);
                if (Split) UE_LOG(LogTemp,Display,TEXT("SEAT_TEST final knock=%d finish=%d victim=%d"),Remote->KOs,Finisher->KOs,P->KOs);
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
                Stage=99;
            }
            else if (Visual && Now-Since>(Bleed && (Stage==7 || Stage==11) ? PryorsDown::BleedSeconds+5. : 25.))
            {
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST FAIL stage=%d hp=%d armor=%d down=%d ammo=%d"),Stage,P->HP,P->Armor,P->DownHP,Remote->Ammo());
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
                Stage=99;
            }
            else if (!Visual && Stage==4 && Now-Since>9)
            {
                Verdict(P->OnFootNow() && Detached(*P) && !P->CarriesSyringe(),TEXT("syringe_revived"),*P);
                Verdict(P->GetDistanceTo(Car.Get())>350,TEXT("syringe_walk"),*P);
                UE_LOG(LogTemp,Display,TEXT("SEAT_TEST done"));
                Stage=99;
            }
            return;
        }
    }

    void Tick(UWorld* World,ELevelTick,float)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()==NM_Standalone || !World->GetGameState<APryorsGameState>()) return;
        auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
        auto* Me=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Me || !PC->IsLocalController()) return;
        if (FParse::Param(FCommandLine::Get(),TEXT("VehicleAimPair")))
            return AimPair(*World,*PC,*Me,World->GetTimeSeconds());
        if (FParse::Param(FCommandLine::Get(),TEXT("VehicleKnockPair")))
            return KnockPair(*World,*Me);
        if (World->GetNetMode()==NM_Client) Guest(*World,*PC,*Me,World->GetTimeSeconds());
        else Host(*World,*Me,World->GetTimeSeconds());
    }

    // The packaged executable initializes its command line after static construction.
    FDelayedAutoRegisterHelper GSeatTestStart(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsSeatTest"))) FWorldDelegates::OnWorldTickEnd.AddStatic(&Tick);
    });
}
#endif
