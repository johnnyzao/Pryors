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
    static FString StoredName();

    void Tick(float Dt);
    bool Finished() const { return bFinished; }
    int32 Paint(const FGeometry& G,FSlateWindowElementList& Out,int32 Layer) const;
    void Key(const FKey& Key);
    void Type(TCHAR C);
    // Position in the 1280x720 frame.
    void Click(FVector2D Pos);

private:
    FString Name;
    double Clock=0;
    bool bFinished=false, bSaveFailed=false;
#if !UE_BUILD_SHIPPING
    int32 ProbeStep=0;
#endif
    void Confirm();
    bool NameOk() const;
};
