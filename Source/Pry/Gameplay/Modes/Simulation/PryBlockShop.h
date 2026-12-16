#pragma once
#include "CoreMinimal.h"

class APryCharacter;
class APryPlayerController;
namespace PryHUDCanvas { struct FClay; struct FBruma; }

// Owned by the standalone simulation, never by the profile or the shared city.
struct FPryBlockShop
{
    inline static const FVector Counter{-1500,555,0};
    enum class EView : uint8 { Closed, Shop, Inventory, Cars };
    bool bLab=false;
    inline static const FVector EquipmentDesk{-3850,825,0};
    inline static const FVector CarDesk{-3850,-825,0};
    TArray<TWeakObjectPtr<class APryCar>> Fleet;
    bool AtCars(const APryCharacter& P) const;
    static class UTexture2D* ItemPhoto(int32 Id);
    void PreloadCarPhotos();
    TArray<TSoftObjectPtr<UTexture2D>> CarPhotos;
    TSharedPtr<struct FStreamableHandle> CarPhotoLoad;
    void ClearFleet();
    void BuyCar(APryPlayerController& PC);
    EView View=EView::Closed;
    TArray<int32> Slots;
    int32 Selected=INDEX_NONE,Previous=INDEX_NONE,Row=0;
    bool Open() const { return View!=EView::Closed; }
    static FPryBlockShop* For(const APryCharacter& P);
    static bool Near(const APryCharacter& P);
    static bool Available(const APryCharacter& P);
    static bool EmptyHands(const APryCharacter& P);
    void SetView(APryPlayerController& PC,EView Next);
    void Reset(APryPlayerController& PC,APryCharacter& P);
    void Select(int32 Id,APryCharacter& P);
    bool Input(APryPlayerController& PC,const FKey& Key);
    void Draw(const PryHUDCanvas::FClay& Board,const APryPlayerController& PC) const;
    void DrawGear(const PryHUDCanvas::FBruma& B,const APryCharacter& P) const;
};
