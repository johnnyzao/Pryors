#pragma once
#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
class APryorsCharacter;
class APryorsGallery;
class APryorsPlayerController;
class UPryorsConnection;

// Two real processes open and join an Alpha-Tester room from the menu. See Tests/AlphaNet.ps1.
struct FPryorsAlphaNet
{
    static void Start(UPryorsConnection& Link);
private:
    static void Tick(UPryorsConnection& Link);
    static void CheckGuestCash(APryorsPlayerController& PC);
    static void CheckServerCash(APryorsPlayerController& Officer,APryorsPlayerController& Buyer,APryorsCharacter& Body);
    static void Menu(APryorsGallery& Gallery);
    static void Host(UWorld& World);
    static void Guest(APryorsPlayerController& PC,APryorsCharacter& Runner);
    static FString Fault(const APryorsPlayerController& PC,const APryorsCharacter& Runner,int32 Plates);
};
#endif
