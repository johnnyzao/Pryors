#pragma once

#include "CoreMinimal.h"

class FSlateWindowElementList;
struct FGeometry;
struct FKey;

// First-entry name step. Keep the existing profile, callers and launch switches.
class FPryorsBooking
{
public:
    static bool Wanted();
    static bool Enabled();
    static bool NeedsLook();
    static bool KeepLook();
    bool bFallback=false;
#if !UE_BUILD_SHIPPING
    float FittingTime=0;
    int32 FittingStep=0;
#endif
    static FString StoredName();

    void Tick(float Dt,class UCameraComponent* Camera);
    bool Finished() const { return bFinished; }
    int32 Paint(const FGeometry& G,FSlateWindowElementList& Out,int32 Layer) const;
    void Key(const FKey& Key);
    void Type(TCHAR C);
    // Position in the 1280x720 frame.
    void Click(FVector2D Pos);

private:
    TSharedPtr<struct FPryorsBookingRoom> Room;
    bool bSigned=false;
    bool CanWrite() const;
    FString Name;
    double Clock=0;
    bool bFinished=false, bSaveFailed=false;
#if !UE_BUILD_SHIPPING
    int32 ProbeStep=0;
#endif
    void Confirm();
    bool NameOk() const;
};
