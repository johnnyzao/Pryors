#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PryorsTurntable.generated.h"

class APryorsPlayerController;
struct FPryorsBlockShop;
namespace PryorsHUDCanvas { struct FHUDText; }

// The turntable of the TestZone car dealer. Every machine has its own, so each player sees the car they are choosing.
UCLASS(NotPlaceable,Transient)
class APryorsTurntable : public AActor
{
    GENERATED_BODY()
public:
    APryorsTurntable();
    virtual void Tick(float Dt) override;

    // Centre of the disc, from the origin of the TestZone. Same place as SPIN in Assets/Environments/TownInteriors/rooms.py.
    inline static const FVector Place{-3930,-825,9};

private:
    void Watch(APryorsPlayerController& PC,FPryorsBlockShop& Shop);
    void Turn(APryorsPlayerController& PC,FPryorsBlockShop& Shop,float Dt);
    void Park(int32 Variant,int32 Skin);

    UPROPERTY() TObjectPtr<class USceneComponent> Plate;
    UPROPERTY() TObjectPtr<class UStaticMeshComponent> Disc;
    UPROPERTY() TObjectPtr<class UBoxComponent> Hull;
    UPROPERTY() TObjectPtr<class USpotLightComponent> Lamp;
    UPROPERTY() TObjectPtr<class UCameraComponent> Eye;
    UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> Pieces;
    int32 Parked=INDEX_NONE,ParkedSkin=0,Coat=INDEX_NONE;
    bool bWatched=false;
    // Seconds until the disc turns by itself again, and where the pointer was on the previous frame.
    float Rest=0;
    TOptional<double> Held;
};

// The bar under the car while a player chooses. Positions in the 1280 by 720 frame of the menus.
namespace PryorsTurntable
{
    enum class EZone : uint8 { None, Bar, Previous, Next, Coat, Skin, Buy };
    struct FHit { EZone Zone=EZone::None; int32 Coat=INDEX_NONE,Skin=0; };
    // Drawings made for the car of that row, as indices of APryorsCar::Skins.
    TArray<int32,TInlineAllocator<4>> Skins(int32 Row);
    FHit Under(FVector2D Pt,int32 Row);
    void Draw(const PryorsHUDCanvas::FHUDText& Board,const APryorsPlayerController& PC,const FPryorsBlockShop& Shop);
}
