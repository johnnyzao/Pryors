#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryCity.h"
#include "PryTrade.generated.h"

class APryPlayerController;
class APryCharacter;
namespace PryHUDCanvas { struct FClay; }

UCLASS()
class APryConsignment : public AActor
{
    GENERATED_BODY()
public:
    APryConsignment();
    // Server only. No account data, outfit, purchase or personal item lives on a drop.
    PryTrade::Goods Contents;
    static APryConsignment* Nearby(APryCharacter* Runner);
};

namespace PryTrade
{
    const TCHAR* ItemName(int Id);
    void Draw(const PryHUDCanvas::FClay& Board,const APryPlayerController& User,
        APryCharacter* Runner,float W,float H);
    void DrawMap(const PryHUDCanvas::FClay& Board,const APryPlayerController& User,
        const FVector& Position,float L,float T);
}
