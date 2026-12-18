#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PryorsChatComponent.generated.h"

struct FPryorsChatLine
{
    FString Author, Text, Time;
    uint8 Channel = 0, Relation = 0;
};

UCLASS()
class UPryorsChatComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    static constexpr int32 MaxMessageLength = 180;

    UPryorsChatComponent();
    void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    void SetVerifiedGuild(const FString& Guild);
    bool CanUse(uint8 Channel) const;
    void Send(uint8 Channel, const FString& Text);

    TArray<FPryorsChatLine> Lines;
    FSimpleMulticastDelegate OnChanged;

private:
    UFUNCTION(Server, Reliable)
    void ServerSend(uint8 Channel, const FString& Text);

    UFUNCTION(Client, Reliable)
    void ClientReceive(uint8 Channel, uint8 Relation, const FString& Author, const FString& Text);

    UFUNCTION()
    void OnRep_GuildAvailable();

    UPROPERTY(ReplicatedUsing=OnRep_GuildAvailable)
    bool bGuildAvailable = false;

    FString VerifiedGuild;
    double LastSent = -1;
};
