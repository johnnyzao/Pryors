#pragma once

#include "CoreMinimal.h"
#include "PryKeys.h"
#include "PrySettingsPanel.h"
#include "GameFramework/PlayerController.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PryCity.h"
#include "PryFieldGrid.h"
#include "PryConnection.generated.h"

class APryCharacter;
namespace PryFieldInventoryUI { struct FView; }

namespace PryConnection
{
    inline constexpr TCHAR Full[]=TEXT("Partida cheia (6/6).");
}

// Keep the reason across the engine's return to the local map.
UCLASS()
class UPryConnection : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
    FString Notice;
    FString LastAddress=TEXT("127.0.0.1:7777");
    FString LastSale;
    int32 LastProfile=0;
    int32 LastGarageCar=1;
#if !UE_BUILD_SHIPPING
    // A client travel creates a new controller. Consume each probe command once.
    FString LastProbeCommand;
#endif
};

UCLASS()
class APryPlayerController : public APlayerController
{
    GENERATED_BODY()
public:
    virtual void PawnLeavingGame() override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual bool InputKey(const FInputKeyEventArgs& Args) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    UPROPERTY(Replicated) bool bParcel=false;
    UPROPERTY(Replicated) bool bCard=false;
    UPROPERTY(Replicated) int32 Cipher=0;
    UPROPERTY(Replicated) int32 Decoded=0;
    UPROPERTY(Replicated) FVector Report=FVector::ZeroVector;
    UPROPERTY(Replicated) double ReportUntil=0;
    double NextReport=0;
    double NextAction=0;
    double MessageUntil=0;
    FString CityMessage;
    UFUNCTION(Client,Reliable) void CityNotice(const FString& Message);
    // The local base supplies a single initial profile. Only the server changes it during a visit.
    PryCity::FBase Wallet;
    bool bAskedForBase=false, bHasBase=false;
    FString LastSavedBase;
    TWeakObjectPtr<class APryCar> GarageVehicle;
    UPROPERTY(Replicated) int32 Cloth=0;
    UPROPERTY(Replicated) int32 Watches=0;
    UPROPERTY(Replicated) double SaleStart=-1;
    UPROPERTY(Replicated) int32 Applying=0;
    UPROPERTY(Replicated) double ApplyEnd=0;
    UPROPERTY(Replicated) double CoffeeUntil=0;
    double CoffeeReady=0, NextTrade=0, NextHeal=0;
    int32 Bandages=0, Meals=0, HealthAtUse=0,ArmorAtUse=0;
    bool bWaterUsed=false;
    TWeakObjectPtr<class APryCar> RepairTarget;
    int32 ShopTab=0, ShopRow=0;
    bool bShop=false, bBagMenu=false;
    bool Trading() const { return bShop || bBagMenu; }
    bool FieldOpen() const { return FieldLocalMode!=0; }
    bool FieldReady() const { return bFieldReady; }
    bool FieldInput(const FInputKeyEventArgs& Args,APryCharacter& Runner);
    static class APryCar* FieldNearbyBoot(APryCharacter& Runner);
    PryFieldInventoryUI::FView FieldView() const;
    void FieldTick(APryCharacter& Runner);
    void ResetPatioInventory(APryCharacter& Runner);
    bool EquipPatioItem(APryCharacter& Runner,int32 Design);
    void ClearFieldLoot(APryCharacter* Runner,bool bDrop);
    void CloseFieldInventory();
    int32 FieldLootValue() const;
    bool FieldOwnsDesign(uint8 Design) const;
    bool FieldFitsCase() const;
    bool FieldFitsTradeItem(uint8 Kind) const;
    bool ConsumeFieldSupply(int32 Kind);
    UFUNCTION(Server,Reliable) void ServerFieldAccess(int32 Request,uint8 Mode,AActor* Target);
    UFUNCTION(Server,Reliable) void ServerFieldMove(int32 Request,int32 Item,uint8 Zone,int32 Cell);
    UFUNCTION(Server,Reliable) void ServerFieldUse(int32 Item);
    UFUNCTION(Client,Reliable) void ClientFieldAccess(int32 Request,uint8 Mode);
    PryTrade::Goods Goods() const { return {Cloth,Watches}; }
    void CityReward(uint8 Job,int32 Sale=0,bool Bank=false);
    void TradeTick(APryCharacter* Runner);
    void LoseGoods(APryCharacter* Runner,bool Drop);
    void TradeMenu(bool Shop,bool Bag);
    void TradeInput(FKey Key);
    void FinishOrder(int32 Id,bool Store);
    void UpdateMarketVest(APryCharacter& Runner,uint8 Vest,bool bResetArmor);
    void StartUse(APryCharacter& Runner,int32 Id);
    UFUNCTION(Client,Reliable) void ClientAskBase();
    UFUNCTION(Server,Reliable) void ServerEnterCity(const FString& Data);
    UFUNCTION(Client,Reliable) void ClientStatement(const FString& Data,int32 Job,int32 Value);
    UFUNCTION(Client,Reliable) void ClientMarket();
    UFUNCTION(Server,Reliable) void ServerTrade(int32 Id,bool Store,bool Use);
    UFUNCTION(Server,Reliable) void ServerCityAction(int32 Choice);
    bool SettingsOpen() const { return bSettingsOpen; }
    bool MapOpen() const { return bMapOpen; }
    bool AdminMode() const { return bAdminMode; }
    TSharedPtr<struct FPryAdminMenu> Admin;
    FKey PingButton() const;
    const TCHAR* PingButtonName() const;
    bool ControlsOpen() const { return SettingsPanel.OnKeys(); }
    bool CapturingKey() const { return SettingsPanel.Keys.bCapture; }
    const PryKeys::FEditor& Keys() const { return SettingsPanel.Keys; }
    int32 SettingsSelection() const { return SettingsPanel.Row; }
    const PrySettingsPanel::FPanel& Settings() const { return SettingsPanel; }
    PrySettings::FValues MatchPrefs() const;
    // Position in the 1280 × 720 menu space of the shared Definições panel.
    bool SettingsMouse(FVector2D& MenuPosition) const;
    void SettingsPoint(FVector2D MenuPosition,bool bClick);
    void SettingsRelease();
private:
    UPROPERTY(Replicated)
    bool bFieldReady=false;
    UPROPERTY(Replicated)
    TArray<FPryFieldItem> FieldPack;
    UPROPERTY(Replicated)
    TArray<FPryFieldItem> FieldEquipment;
    UPROPERTY(Replicated)
    TArray<int32> FieldShortcuts;
    UPROPERTY(Replicated)
    TArray<FPryFieldItem> FieldExternal;
    UPROPERTY(Replicated)
    FString FieldTitle;
    UPROPERTY(Replicated)
    FString FieldSubtitle;
    int32 FieldRequest=0,FieldAuthorityRequest=0;
    uint8 FieldLocalMode=0,FieldAuthorityMode=0;
    TWeakObjectPtr<AActor> FieldTarget;
    int32 FieldSelected=0,FieldPressed=0,FieldApplying=0;
    FVector2D FieldPressPoint=FVector2D::ZeroVector;
    FIntPoint FieldGrabOffset=FIntPoint::ZeroValue;
    bool bFieldPointerDown=false;
    void SetFieldMode(uint8 Mode);
    void RequestField(uint8 Mode,AActor* Target=nullptr);
    void BeginField(APryCharacter& Runner);
    void SyncFieldPack(APryCharacter& Runner);
    void SyncFieldTarget(APryCharacter& Runner);
    bool CanAccessFieldTarget(const APryCharacter& Runner) const;
    bool FieldMouse(FVector2D& Position,float& Width,float& Height) const;
    void FieldButton(int32 Action);
    void FieldDefaultWeapon(APryCharacter& Runner);
    bool bAdminMode=false;
    void SetSettingsOpen(bool bOpen);
    void SetMapOpen(bool bOpen);
    void SelectPingButton(int32 Step);
    int32 PingChoice=0;
    bool bMapOpen=false;
    void SettingsInput(APryCharacter& Runner,const FKey& Key,bool bRepeat);
    bool bSettingsOpen=false;
    PrySettingsPanel::FPanel SettingsPanel;
    UPROPERTY() TObjectPtr<class UPrySettingsWidget> SettingsView;
    void SettingsResult(PrySettingsPanel::EResult Result);
    bool SettingsStep(int32 Row,int32 Direction);
    bool SettingsSlide(int32 Row,float Fraction);
    TSet<FKey> MenuKeys;
#if !UE_BUILD_SHIPPING
    void Probe();
    FString ProbePath;
    FTimerHandle ProbeTimer;
#endif
};
