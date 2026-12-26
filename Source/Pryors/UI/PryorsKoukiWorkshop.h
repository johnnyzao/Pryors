#pragma once
#include "PryorsKoukiBuild.h"
#include "GameFramework/SaveGame.h"
#include "PryorsKoukiWorkshop.generated.h"

UCLASS()
class UKoukiWorkshopSave : public USaveGame
{
    GENERATED_BODY()
public:
    UPROPERTY() int32 Version=1;
    UPROPERTY() FKoukiBuild Build;
};

class APryorsPlayerController;
class APryorsCar;
namespace PryorsKoukiWorkshop
{
    APryorsCar* Find(APryorsPlayerController& PC);
    void Open(APryorsPlayerController& PC,APryorsCar& Car,bool bAdminEntry=true);
    void LoadLocal(APryorsPlayerController& PC,APryorsCar& Car);
}
