#pragma once

#include "CoreMinimal.h"
#include "PryorsWorldMap.h"

class APlayerController;

// What a choice on the city map does. The paper map of the basement and the flat one of the lobby both travel from here.
namespace PryorsMapTravel
{
    struct FTrip
    {
        FString Level;      // on this computer, when there is no address. Empty is Porto/Gaia
        FString Address;    // on a server
        int32 Profile=0,Car=0;
        int32 Coat=0,Skin=0;
        bool bDrive=false;
        bool bAdmin=false;
    };

    bool ValidEndpoint(const FString& Value);
    void Go(APlayerController& PC,const FTrip& Trip);
    // Profile is the last one the player chose. Live gives the map back when the servers answer, or null if it closed meanwhile.
    // Nothing happens for None and Close, which belong to whoever shows the map.
    void Carry(APlayerController& PC,const PryorsWorldMap::FMap& Map,PryorsWorldMap::EResult Result,int32 Profile,
        TFunction<PryorsWorldMap::FMap*()> Live);
}
