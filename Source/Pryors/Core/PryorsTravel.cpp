#include "PryorsTravel.h"
#include "PryorsProfile.h"

// Contract only. C2 replaces these bodies and keeps the signatures.
bool PryorsTravel::Allowed(EPlace Place,FString* Reason)
{
    const bool bAllowed=Place!=EPlace::House || PryorsProfile::Local().bHouse;
    if (!bAllowed && Reason) *Reason=TEXT("Buy the house first");
    return bAllowed;
}

bool PryorsTravel::Go(UObject*,EPlace) { return false; }

PryorsTravel::EPlace PryorsTravel::Start()
{
    return PryorsProfile::Local().bHouse ? EPlace::House : EPlace::Lobby;
}

bool PryorsTravel::BuyHouse() { return false; }
