#include "PryorsTravel.h"
#include "PryorsProfile.h"
#include "PryorsNotes.h"

bool PryorsTravel::Allowed(EPlace Place,FString* Reason)
{
    if (Reason) Reason->Reset();
    const auto& Profile=PryorsProfile::Local();
    if (Profile.bInBay)
    {
        if (Reason) *Reason=TEXT("Finish your visit first.");
        return false;
    }
    if (Place==EPlace::Lobby || Place==EPlace::Bay) return true;
    if (Place==EPlace::House && Profile.bHouse) return true;
    if (Reason) *Reason=TEXT("Buy the house first");
    return false;
}

bool PryorsTravel::Go(UObject*,EPlace) { return false; }

PryorsTravel::EPlace PryorsTravel::Start()
{
    return PryorsProfile::Local().bHouse ? EPlace::House : EPlace::Lobby;
}

bool PryorsTravel::BuyHouse()
{
    auto& Profile=PryorsProfile::Local();
    if (Profile.bHouse || Profile.bInBay) return false;
    auto Before=Profile;
    if (!PryorsNotes::Pay(HousePrice,Profile.Pack,Profile.Pouch,Profile.Credits)) return false;
    Profile.bHouse=true;
    if (PryorsProfile::Save()) return true;
    Profile=MoveTemp(Before);
    return false;
}
