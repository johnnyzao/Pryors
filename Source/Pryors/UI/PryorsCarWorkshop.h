#pragma once
#include "PryorsWorkshopBuild.h"
#include "GameFramework/SaveGame.h"
#include "PryorsCarWorkshop.generated.h"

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
namespace PryorsCarWorkshop
{
    APryorsCar* Find(APryorsPlayerController& PC);
    void Open(APryorsPlayerController& PC,APryorsCar& Car,bool bAdminEntry=true);
    void LoadLocal(APryorsPlayerController& PC,APryorsCar& Car);
}
