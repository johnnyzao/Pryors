#pragma once

#include "CoreMinimal.h"

class FJsonObject;
namespace PryorsCity { struct FBase; }

// Which progress this computer shows: practice, saved here, or online, kept by the service. They never mix.
// Online while playing on one of our match servers, and in the menu with -PryorsOnline.
namespace PryorsOnline
{
    bool On();
    bool ReadWeapons(const FJsonObject& Json,PryorsCity::FBase& Base,bool Match);
    bool Armoury(PryorsCity::FBase& Base,FString& Stamp);
    bool Ordering();
    int32 OrderResult();
    void OrderWeapon(const FString& Stamp,const TCHAR* Action,int32 Design,int32 Level,int32 Index=INDEX_NONE);
    void Enter();
    // A city that keeps nothing online, even with -PryorsOnline.
    void Practice();
    // Out of any city.
    void Leave();
    // The answer of GET /v1/progress, for the pages of the menu. False when it cannot be read.
    bool Read(const FJsonObject& Json,const FString& OrderRevision=FString());
    void MarkStale();
    // Marks of the burned files in a profile of the service, as PryorsRecord::FFile::Burned.
    int32 Burned(const FJsonObject& Profile);
    // Last wallet read, as in Base-v1.txt. Empty before the first answer.
    const FString& Wallet();
    int32 Credits();
    struct FStanding
    {
        FString Alias,Tag;
        TArray<uint8> Street;
        int32 Money=0;
        bool operator==(const FStanding&) const = default;
    };
    const TArray<FStanding>& Ranking();
    bool RankingAvailable();
    const FString& MostWanted();
    // Grows with every answer, so a page knows when to look again.
    int32 Answers();

    // Where the police file is: station, carried, ground, held (by another player) or home.
    const FString& FileState();
    // The object that stays is chosen, so the file can be stolen.
    bool Planned();
    // What somebody asks for this player's file, 0 while they ask nothing, and when it goes back to the station.
    int32 Price();
    double Until();
    // Whole hours left, at least one.
    int32 Hours(double Until);
    // Files of other players in this player's hands. Most is the highest ransom.
    struct FHeld { FString Owner,Alias; int32 Number=0,Price=0,Most=0; double Until=0; };
    const TArray<FHeld>& Holding();
    // Ransoms paid to this player that they have not seen yet.
    struct FPaid { FString Alias; int32 Id=0,Amount=0; };
    const TArray<FPaid>& Paid();
    // Asks the service, through the player's identity (Online/PryorsGuild.cpp). bOk comes once, later.
    using FAnswer=TFunction<void(bool bOk)>;
    // Why the service refused the last request, as in progress.js. Empty when it did not answer.
    const FString& Refusal();
    void Refuse(const FString& Code);
    using FRoute=TFunction<void(const FString& Path,const TSharedRef<FJsonObject>& Body,const FAnswer& Done)>;
    void SetRoute(FRoute Next);
    // The object that stays. With it chosen, the file can be stolen from the station.
    void Plan(int32 Keep,FAnswer Done);
    void Burn(int32 Keep,FAnswer Done);
    // PryorsRecord::ETheme of the file that has just arrived.
    void Choose(int32 Theme,FAnswer Done);
    void Ask(const FString& Owner,int32 Price,FAnswer Done);
    void Pay(int32 Price,FAnswer Done);
    // Up to that payment.
    void SeenPaid(int32 Last);
}
