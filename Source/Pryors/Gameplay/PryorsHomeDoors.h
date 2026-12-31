#pragma once

#include "CoreMinimal.h"

class APryorsPlayerController;

// Outer doors of the own house. The owner opens and shuts each one by hand, and a door left open stays open.
// Rule of the player, 25 December 2026. One bit for each door, in the order of Doorways: 1 is open. Practice only for now.
struct FPryorsHomeDoors
{
    static constexpr float OpenSeconds=.7f, ShutSeconds=.6f;

    // False when it could not be saved: then nothing moves.
    bool Use(APryorsPlayerController& PC,int32 Door);
    void Tick(UWorld& World,float Dt);
    uint32 Open() const { return Mask; }
    bool Moving(int32 Door) const { return Swings.ContainsByPredicate([Door](const FSwing& Each) { return Each.Door==Door; }); }

    // How the house is found at the start of a visit. A plot that was not bought, or a house of the practice menu, starts open.
    static uint32 Saved();
    // What the use key looks at, in the world: the middle of the leaf and its half size.
    struct FAim { FVector At=FVector::ZeroVector,Size=FVector::ZeroVector; };
    static FAim Aim(int32 Kind,int32 Door,bool bOpen);
    static int32 Count(int32 Kind);
    void Begin() { Mask=Saved(); Swings.Reset(); }

private:
    struct FSwing { int32 Door=0; bool bOpen=false; float Gone=0; TWeakObjectPtr<class UAudioComponent> Running={}; };
    static bool Keep(APryorsPlayerController* PC,uint32 Doors);
    // Somebody stands where the leaf shuts.
    static bool Taken(UWorld& World,int32 Door,double Share);
    TArray<FSwing> Swings;
    uint32 Mask=0;
};
