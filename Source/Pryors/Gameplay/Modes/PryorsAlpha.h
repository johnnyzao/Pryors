#pragma once
#include "CoreMinimal.h"

class APryorsGameMode;
class APryorsCharacter;
class APryorsPlayerState;
class UWorld;

// Alpha-Tester: an open duel in TestZone. The host opens a listen room, the server equips everyone.
namespace PryorsAlpha
{
    inline constexpr TCHAR Room[]=TEXT("listen?Alpha?MaxPlayers=4");
    inline constexpr TCHAR WrongRoom[]=TEXT("There is no TESTZONE room at this address.");
    // One full stack of each supply on every life: five plates, three medkits, three repair kits,
    // ten cocaine bags and one syringe. The solo TestZone hands out the same kit.
    inline constexpr int32 Plates=5, Kits=3, Syringes=1, Cocaines=10, RepairKits=3;
    // Each team has its own ring facing the delivery bays.
    inline constexpr int32 EntryCount=6;
    inline constexpr double EntryRadius=330;
    // Standing position in front of the truck window beside the car dealer, local to the town.
    inline const FVector SalePoints[]={{-2010,-2110,0}};
    inline constexpr double SaleRadius=100;
    inline const FVector CounterOffset(-145,0,0);
    APryorsCharacter* ArrestTarget(const APryorsCharacter& Officer);
    // Four named teams. From FirstSolo on, each id is a team with a single player.
    enum ETeam : int32 { NoTeam, FirstTeam, FirstSolo=5 };
    inline constexpr int32 TeamCount=FirstSolo-FirstTeam;
    // Row of the team list that always makes a team for that player alone.
    inline constexpr int32 SoloChoice=TeamCount;
    // Players in a row of the team list, in the same order on every machine.
    TArray<const APryorsPlayerState*> Members(const UWorld* World,int32 Choice);
    FVector EntryCentre(bool bEast);
    // Every new life gets time to choose a weapon and a car. Attacking ends it.
    inline constexpr double EntryProtection=10;

    bool Active(const UWorld* World);
    bool IsPracticeTarget(const APryorsCharacter& Runner);
    // The room, or a solo TestZone opened with the Kit option. Both hand out free equipment.
    bool Equips(const UWorld* World);
    // Server only. Choice is a row of the team list.
    void JoinTeam(const UWorld& World,APryorsPlayerState& Player,int32 Choice);
    // Room teams inside a room, otherwise West against East. In a room a bot only sides with its squad.
    bool SameTeam(const APryorsCharacter& A,const APryorsCharacter& B);
    FTransform Entry(const APryorsPlayerState& Player,int32 Index);
    void Step(APryorsGameMode& Game);

    // Private and local IPv4 addresses of this computer, with the private network first.
    const TArray<FString>& HostAddresses();
    FString LoadAddress(const FString& Fallback);
    void SaveAddress(const FString& Address);
}
