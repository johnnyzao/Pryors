#pragma once

#include "PryorsAdminMenu.h"

namespace PryorsHeistAdmin
{
    // Groups of the admin menu. Keep the existing RPC kind.
    enum ESection : int32 { Loot = FPryorsAdminMenu::CategoryCount, Pieces, Sites, Missions, Events };

    inline constexpr int32 Open = 710000, Item = 711000, Piece = 712000, Site = 713000,
        Mission = 714000, Event = 715000;

    void Append(TArray<FPryorsAdminMenu::FEntry>& Items);
    const TCHAR* Verb(int32 Index);
    // A container with loot or a piece of scenery, resting on the ground. Authority, or the preview of one machine.
    AActor* Spawn(UWorld& World, int32 Model, const FVector& At, const FRotator& Facing);
    void Apply(FPryorsAdminMenu& Menu, APryorsPlayerController& PC, APryorsCharacter& Runner,
        int32 Index, FVector (*SpawnPoint)(const APryorsCharacter&, float, float));
}
