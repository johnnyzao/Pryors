#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InputCoreTypes.h"
#include "PryorsVoiceComponent.generated.h"

class APryorsPlayerState;
struct FPryorsVoiceSession;

// Replicates only on the owning controller. The server selects each listener.
UCLASS()
class UPryorsVoiceComponent final : public UActorComponent
{
    GENERATED_BODY()
public:
    UPryorsVoiceComponent();
    void BeginPlay() override;
    void EndPlay(const EEndPlayReason::Type Reason) override;
    void TickComponent(float Delta, ELevelTick Type, FActorComponentTickFunction* Tick) override;
    void Press(const FKey& Key);
    void Release(const FKey& Key);
    void StopTalking();
    bool Speaking(const APryorsPlayerState* Player) const;
#if !UE_BUILD_SHIPPING
    void ProbeVoice(const FString& Verb,const FString& Arg);
#endif
private:
    UFUNCTION(Server, Unreliable)
    void ServerAudio(int32 Squad, uint16 Sequence, const TArray<uint8>& Packet);
    UFUNCTION(Client, Unreliable)
    void ClientAudio(APryorsPlayerState* Speaker, int32 Squad, uint16 Sequence, const TArray<uint8>& Packet);

    void SendFrame(const int16* Samples);
    TSharedPtr<FPryorsVoiceSession> Session;
    double LastPacket=0;
    float Credits=5;
};
