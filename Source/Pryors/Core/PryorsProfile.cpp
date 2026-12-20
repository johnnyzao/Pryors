#include "PryorsProfile.h"

// Contract only. A1 replaces these bodies and keeps the signatures.
FPryorsProfile PryorsProfile::Fresh()
{
    FPryorsProfile Profile;
    FPryorsFieldItem Pouch;
    Pouch.Id=1;
    Pouch.Kind=PryorsFieldGrid::PouchBase+1;
    Pouch.Cell=PryorsFieldGrid::PouchMount;
    Profile.Equipment.Add(Pouch);
    return Profile;
}

FString PryorsProfile::Encode(const FPryorsProfile&) { return {}; }
bool PryorsProfile::Decode(const FString&,FPryorsProfile&) { return false; }

FPryorsProfile& PryorsProfile::Local()
{
    static FPryorsProfile Profile=Fresh();
    return Profile;
}

bool PryorsProfile::Save() { return false; }

FPryorsProfile PryorsProfile::Settle(const FPryorsProfile& Before,const FPryorsProfile& Now,EEnd End)
{
    return End==EEnd::Failure ? Before : Now;
}
