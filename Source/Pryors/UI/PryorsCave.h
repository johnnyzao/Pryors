#pragma once

#include "CoreMinimal.h"
#include "PryorsCharacter.h"
#include "PryorsCave.generated.h"

class APlayerController;
class APryorsMenuScene;
class UBoxComponent;
class ULocalLightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

// The player's character on foot in the basement of the menu. It has the body, the gait and the steps of a match, without
// weapons and without the match: it is never possessed and only this actor ticks it.
UCLASS(Transient, NotPlaceable)
class APryorsCaveWalker : public APryorsCharacter
{
    GENERATED_BODY()
public:
    APryorsCaveWalker(const FObjectInitializer& ObjectInitializer);
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    // Wears the saved look. Nothing happens while it is the one already on.
    void Dress();
    void Rest(bool bRest);

private:
    FPryorsFootAudio Steps;
    TArray<uint8> Worn;
};

// The basement seen on foot: the whole room, its furniture and the way out, with the models of Assets/Environments/Cave.
// The level MenuBasement keeps the seated picture and the objects of the pages. While the player walks its own walls and benches
// are hidden. Its pieces have no collision then, and the plain boxes here take their place.
UCLASS(Transient, NotPlaceable)
class APryorsCave : public AActor
{
    GENERATED_BODY()
public:
    enum ESpot : int32 { Phone, Map, Settings, Guild, Shelf, File, Store, Wardrobe, Door, Newspaper, Spots };

    APryorsCave();
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    // Builds the room once and leaves the player standing beside the chair.
    void Stand(APryorsMenuScene& Scene);
    // On screen, or resting while a page of another place is open and in the seated menu.
    void Present(bool bShow);
    bool On() const { return bOn; }
    // Share of the lamps of the room that is still lit: 1 on foot, 0 over a page. The lamps of the page take the rest.
    float Share() const { return FMath::Clamp(Lit,0.f,1.f); }
    // Mouse and movement keys. Held is the key that stood the player up, still down.
    void Drive(APlayerController& Player,float Dt,bool bFree,const FKey& Held);
    // Object in reach and in front of the camera, or INDEX_NONE.
    int32 Target() const { return Near; }
    static FVector At(int32 Spot);
    // Third person camera of a match, in the units of the room.
    void View(FVector& Eye,FRotator& Turn);
#if !UE_BUILD_SHIPPING
    void SetTestLook(FRotator Turn) { Look=Turn; }
#endif
    // A page takes the picture: its shot goes from zero to one, the lamps of the room go down and the body leaves the way.
    void Yield(double Page,const FVector& Eye);

private:
    struct FLamp { TWeakObjectPtr<ULocalLightComponent> Light; float Power; };
    UStaticMeshComponent* Piece(UStaticMesh* Mesh,const FTransform& Place,UMaterialInterface* Material=nullptr);
    UStaticMeshComponent* Model(const TCHAR* Name,const FTransform& Place,UMaterialInterface* Material=nullptr);
    void Box(const FVector& Low,const FVector& High,UMaterialInterface* Material);
    // A model standing on Z, centred on X and Y. The front of every furniture mesh is its X.
    void Furniture(const TCHAR* Path,double X,double Y,double Yaw,double Z=0,const FVector& Size=FVector::OneVector);
    UBoxComponent* Block(const FVector& Low,const FVector& High,bool bCamera=true);
    void Lamp(const FVector& From,const FVector& To,const FLinearColor& Tone,float Candelas,float Cone,float Reach);
    void Hang(double X,double Y,double Z,float Candelas);
    void Fixture(const FVector& From,const FVector& To,bool bWall);
    UMaterialInterface* Glow(const FLinearColor& Tone);
    void Build(APryorsMenuScene& Scene);
    void Shell(float Lead);
    void Corner(float Lead);
    void Solids();
    void Shine(float Part);
    void Tidy(bool bPage);

    UPROPERTY() TObjectPtr<APryorsCaveWalker> Walker;
    UPROPERTY() TObjectPtr<UBoxComponent> Chair;
    UPROPERTY() TObjectPtr<UStaticMesh> Cube;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Skin;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Bulbs;
    UPROPERTY() TObjectPtr<UTexture2D> White;
    TArray<FLamp> Lamps;
    TArray<TWeakObjectPtr<UStaticMeshComponent>> Aside;
    TWeakObjectPtr<APryorsMenuScene> Home;
    FRotator Look=FRotator::ZeroRotator;
    float Sensitivity=.12f,Lit=-1,Shining=0;
    int32 Near=INDEX_NONE;
    bool bBuilt=false,bOn=false,bWasFree=false,bResting=true,bTidy=false;
};
