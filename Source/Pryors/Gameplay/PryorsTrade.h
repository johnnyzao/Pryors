#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsCity.h"
#include "PryorsTrade.generated.h"

class APryorsPlayerController;
class APryorsCharacter;
namespace PryorsHUDCanvas { struct FClay; }

UCLASS()
class APryorsConsignment : public AActor
{
    GENERATED_BODY()
public:
    APryorsConsignment();
    // Server only. No account data, outfit, purchase or personal item lives on a drop.
    PryorsTrade::Goods Contents;
    static APryorsConsignment* Nearby(APryorsCharacter* Runner);
};

namespace PryorsTrade
{
    const TCHAR* ItemName(int Id);
    void Draw(const PryorsHUDCanvas::FClay& Board,const APryorsPlayerController& User,
        APryorsCharacter* Runner,float W,float H);
    void DrawMap(const PryorsHUDCanvas::FClay& Board,const APryorsPlayerController& User,
        const FVector& Position,float L,float T);
}
