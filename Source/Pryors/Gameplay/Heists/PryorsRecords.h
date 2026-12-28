#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsRecords.generated.h"

class APryorsCharacter;
class APryorsPlayerController;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;
class UTextRenderComponent;

// The last theft, enough for every machine to draw it by itself.
USTRUCT()
struct FPryorsRecordTheft
{
    GENERATED_BODY()
    UPROPERTY() TObjectPtr<APryorsCharacter> Runner;
    UPROPERTY() FString Name;
    UPROPERTY() int32 Number=1;
    // Server time of the opening. Zero with the drawer shut.
    UPROPERTY() double At=0;
};

// The police archive of the station (Docs/Wipe.md): one drawer, which opens only for whoever still has a file here.
UCLASS()
class APryorsRecords : public AActor
{
    GENERATED_BODY()
public:
    // Same wait as the evidence box.
    static constexpr double Seconds=1.5;

    APryorsRecords();
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;

    // On the floor, with the drawers towards +X. The one of the TestZone is for everybody and gives nothing.
    static APryorsRecords* Create(UWorld& World,const FTransform& At,AActor* Owner,bool bTrial);
    // The cabinet this player is looking at and can use now. Null for whoever has no file in it.
    static APryorsRecords* Nearby(const APryorsCharacter& Runner);
    // Server: the use key goes down or comes up.
    void Hold(APryorsPlayerController& Player,bool bDown);
    // Middle of the drawer, for the caption and the hands.
    FVector Handle() const;

    UPROPERTY(Replicated)
    TObjectPtr<APryorsCharacter> Opener;
    UPROPERTY(ReplicatedUsing=OnRep_Theft)
    double OpeningUntil=0;

private:
    UPROPERTY(ReplicatedUsing=OnRep_Theft)
    FPryorsRecordTheft Theft;
    UPROPERTY(Replicated)
    bool bTrial=false;
    UFUNCTION()
    void OnRep_Theft();

    UPROPERTY() TObjectPtr<UStaticMeshComponent> Case;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Drawer;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> File;
    // Name on the drawer, only on the machine of its owner.
    UPROPERTY() TObjectPtr<UTextRenderComponent> Label;
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Frame;
    UPROPERTY() TArray<TObjectPtr<UTextRenderComponent>> Stamp;
    // The approved letters beside the first line of the stamp.
    UPROPERTY() TObjectPtr<UStaticMeshComponent> StampName;

    TWeakObjectPtr<APryorsPlayerController> Holding;
    int32 Health=0;
    FTimerHandle Timer,NameTimer;
    // Opening whose sound has already been dealt with on this machine.
    double Heard=0;
    // Where the drawer was when it began to shut.
    double Out=0;

    bool Serves(const APryorsCharacter& Runner) const;
    bool Reaches(const APryorsCharacter& Runner) const;
    void Advance();
    void Release();
    void Publish();
    double Clock() const;
    // Seconds since the last theft. Negative with the drawer shut.
    double Since() const;
    void LayOut();
    void ShowName();
};
