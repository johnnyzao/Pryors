#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsCity.h"
#include "PryorsTrade.generated.h"

class APryorsPlayerController;
class APryorsCharacter;
namespace PryorsHUDCanvas { struct FHUDText; }
namespace PryorsStore { struct FPage; }

UCLASS()
class APryorsConsignment : public AActor
{
    GENERATED_BODY()
public:
    APryorsConsignment();
    // Server only. No account data, outfit, purchase or personal item lives on a drop.
    PryorsTrade::Goods Contents;
    bool CanTake(const APryorsCharacter& Runner) const;
    static APryorsConsignment* Nearby(APryorsCharacter* Runner);
};

namespace PryorsTrade
{
    const TCHAR* ItemName(int Id);
    void Draw(const PryorsHUDCanvas::FHUDText& Board,const APryorsPlayerController& User,
        APryorsCharacter* Runner,float W,float H);
    // Tide House and the cargo, on the same page as the other shops.
    void Page(const APryorsPlayerController& User,PryorsStore::FPage& Out);
    void DrawMap(const PryorsHUDCanvas::FHUDText& Board,const APryorsPlayerController& User,
        const FVector& Position,float L,float T);
}
