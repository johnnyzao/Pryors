#include "PryorsSeats.h"
#include "PryorsCar.h"
#include "PryorsPassengerPose.h"
#include "PryorsCharacter.h"
#include "PryorsKeys.h"
#include "EngineUtils.h"
#include "Engine/World.h"

namespace
{
    // Only the local player opens the picker, so one per process is enough.
    struct
    {
        TWeakObjectPtr<const APryorsCharacter> Who;
        TWeakObjectPtr<const APryorsCar> Car;
        uint8 From=0;
        FVector2D Pointer=FVector2D::ZeroVector;
    } GPicker;
}

bool PryorsSeats::IsOpen(const APryorsCharacter& Runner)
{
    // Arriving at another seat closes the picker.
    return GPicker.Who==&Runner && Runner.Ride && GPicker.Car==Runner.Ride.Get() &&
        GPicker.From==Runner.RideSeat && !Runner.Out() && !Runner.bKnocked;
}
FVector2D PryorsSeats::Pointer() { return GPicker.Pointer; }
int32 PryorsSeats::Pointed(int32 Count)
{
    for (int32 Seat=0;Seat<Count;++Seat)
        if (Tile(Seat).IsInsideOrOn(GPicker.Pointer)) return Seat;
    return INDEX_NONE;
}
void PryorsSeats::Close(const APryorsCharacter& Runner)
{
    if (GPicker.Who==&Runner) GPicker={};
}

int32 APryorsCar::SeatCount() const { return IsMotorcycle() ? 1 : PryorsPassengerPose::HasSeat(FleetVariant,2) ? 3 : 2; }
APryorsCharacter* APryorsCar::Occupant(int32 Seat) const
{
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
        if (It->Ride==this && It->RideSeat==Seat) return *It;
    return nullptr;
}

bool APryorsCharacter::SeatInput(const FKey& Key)
{
    if (!Ride || Out() || bKnocked) return false;
    const bool bOpen=PryorsSeats::IsOpen(*this);
    if (PryorsKeys::Is(EPryorsAction::Swap,Key))
    {
        if (bOpen) PryorsSeats::Close(*this);
        else
        {
            const FBox2D Own=PryorsSeats::Tile(RideSeat);
            GPicker={this,Ride.Get(),RideSeat,FVector2D(Own.Max.X-14,Own.GetCenter().Y)};
        }
        return true;
    }
    if (!bOpen) return false;
    if (Key==EKeys::Escape) { PryorsSeats::Close(*this); return true; }
    const bool bClick=Key==EKeys::LeftMouseButton;
    const int32 Slot=PryorsKeys::SlotOf(Key);
    if (!bClick && Slot==INDEX_NONE) return false;
    const int32 Seat=bClick ? PryorsSeats::Pointed(Ride->SeatCount()) : Slot;
    if (Seat>=0 && Seat<Ride->SeatCount() && !Ride->Occupant(Seat)) ServerChangeSeat(uint8(Seat));
    return true;
}
bool APryorsCharacter::MoveSeatPointer(float DX,float DY)
{
    if (!PryorsSeats::IsOpen(*this)) return false;
    GPicker.Pointer.X=FMath::Clamp(GPicker.Pointer.X+DX,0.,double(PryorsSeats::Width));
    GPicker.Pointer.Y=FMath::Clamp(GPicker.Pointer.Y-DY,0.,double(PryorsSeats::Height(Ride->SeatCount())));
    return true;
}
void APryorsCharacter::ServerChangeSeat_Implementation(uint8 Seat)
{
    auto* Car=Ride.Get();
    if (!Car || !Car->AllowsOccupant(*this) || Out() || bKnocked || Seat>=Car->SeatCount() || Car->Occupant(Seat)) return;
    const bool bLeavesWheel=Car->Driver==this;
    RideSeat=Seat;
    if (Seat==2) Car->bRearAccessLeft=false; // Moved from inside: the rear seat is on the right.
    // The car rolls on as it does when the driver jumps out.
    if (bLeavesWheel) Car->ReleaseDriver(true);
    if (Seat==0)
    {
        Car->TakeWheel(this);
        Car->Gas=Car->Turn=0;
        Car->Brake=false;
        Car->InputTime=GetWorld()->TimeSeconds;
        Car->ForceNetUpdate();
    }
    ForceNetUpdate();
}
