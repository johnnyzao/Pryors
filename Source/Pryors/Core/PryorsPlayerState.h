#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerState.h"
#include "Engine/NetSerialization.h"
#include "PryorsPlayerState.generated.h"

UCLASS()
class APryorsPlayerState : public APlayerState
{
    GENERATED_BODY()
public:
    UPROPERTY(Replicated) bool bOnDuty=false;
    UPROPERTY(Replicated) uint8 Profile = 0;
    UPROPERTY(Replicated) uint8 MarketPack = 0;
    // Saved street look of this player, one byte per field of PryorsStreet::EField.
    UPROPERTY(Replicated) TArray<uint8> Street;
    UPROPERTY(Replicated) bool bZingut = false;
    UPROPERTY(Replicated) bool bGetaway = false;
    UFUNCTION(Server,Reliable) void ServerStreet(const TArray<uint8>& Look,bool bWearZingut,bool bWearGetaway);
    static constexpr uint8 MostWantedThreshold=10;
    UPROPERTY(Replicated) uint8 WantedPoints=0;
    UPROPERTY(Replicated) FVector_NetQuantize WantedLocation=FVector_NetQuantize(0,0,0);
    bool IsWanted() const { return WantedPoints!=0; }
    bool IsMostWanted() const { return WantedPoints>=MostWantedThreshold; }
    void AddCivilianKill(bool bNpc);
    void ClearWanted();
    void UpdateWantedLocation();
    double NextWantedUpdate=0;
    UPROPERTY(Replicated) bool bEast = false;
    // Team in an Alpha room (PryorsAlpha::ETeam). Zero outside a room.
    UPROPERTY(Replicated) int32 RoomTeam = 0;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    UPROPERTY(Replicated) int32 Knockouts = 0;
    // The FFA table needs scores even when a distant pawn is outside net relevance.
    UPROPERTY(Replicated) int32 ArenaKills=0;
    UPROPERTY(Replicated) int32 ArenaDeaths=0;
    UPROPERTY(Replicated) int32 ArenaDeposited=0;
    UPROPERTY(Replicated) bool bReturning = false;
    // Squad of up to three on the same side, inside this room (PryorsSquad.cpp). Zero is solo.
    // Guilds will later fill this id when the squad joins the room together.
    UPROPERTY(Replicated) int32 Squad = 0;
    // Pending invitation: the player id that invited this player, or zero.
    UPROPERTY(Replicated) int32 SquadInviteFrom = 0;
    double SquadInviteUntil = 0, NextLocalInvite = 0;
    // Guild shown on the nametag (UI/PryorsNametags.cpp): exactly three letters A to Z and the
    // packed emblem of PryorsGuildEmblem, or an empty tag and -1 without a guild.
    UPROPERTY(Replicated) FString SocialPlayerId;
    UPROPERTY(Replicated) FString SocialName;
    UPROPERTY(Replicated) FString SocialChallenge;
    UFUNCTION(Server,Reliable) void ServerSocialProof(const FString& Ticket);
    UFUNCTION(Server,Reliable) void ServerSocialChallenge();
    FString ExpectedPlayer,PendingSquad,PendingGuild;
    double ChallengeAt=-100,ProofUntil=0,ReservationUntil=0;
    int32 SquadProfile=INDEX_NONE;
    UPROPERTY(Replicated) FString GuildTag;
    UPROPERTY(Replicated) int32 GuildLook = -1;
    UFUNCTION(Server,Reliable) void ServerGuild(const FString& Tag,int32 Look);
    // Marks of the burned files under the name, as PryorsRecord::FFile::Burned. Only the server writes them.
    UPROPERTY(Replicated) uint8 Burned = 0;
    // Server only: tag and emblem came signed in the guild squad ticket. ServerGuild must not replace them.
    bool bGuildSigned = false;
};
