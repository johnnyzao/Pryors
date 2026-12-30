#pragma once

#include "PryorsPracticeCargo.h"
#include "PryorsPortoSales.generated.h"

// A separate replicated counter for each truck. The map already owns the tables.
UCLASS()
class APryorsPortoSale : public APryorsPracticeCargo
{
    GENERATED_BODY()
public:
    void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    void BeginPlay() override;
    UPROPERTY(Replicated) bool bCargo=false;
};

namespace PryorsPortoSales
{
    constexpr uint8 CollectRequest=254;
    constexpr int32 Inventory=2, Cargo=3;
    constexpr uint8 CargoKind=134;

    void Start(UWorld& World);
    APryorsPracticeCargo* Post(const APryorsCharacter& Runner);
    int32 PriceList(const APryorsCharacter& Runner);
    APryorsPortoSale* CashAt(const APryorsCharacter& Runner,FVector* At=nullptr);
    void Collect(APryorsPlayerController& PC,APryorsCharacter& Runner,AActor* Target);
    bool Prompt(const APryorsCharacter& Runner,FVector& At,FString& Label);
}
