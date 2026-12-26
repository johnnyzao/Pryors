#include "PryorsGallery.h"

#if !UE_BUILD_SHIPPING
#include "PryorsSCView.h"
#include "PryorsMenu.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

// Packaged menu smoke test (-GalleryTest [-GalleryShots=<folder>]): menu art,
// map, base and Wardrobe round trips.
void APryorsGallery::Test()
{
    static int32 Step=0;
    static double Next=1.5;
    const double Now=GetWorld()->GetTimeSeconds();
    if (Now<Next || Step<0) return;
    Next=Now+.5;
    auto Key=[&](FKey K)
    {
        const FKeyEvent E(K,FModifierKeysState(),0,false,0,0);
        FSlateApplication::Get().ProcessKeyDownEvent(E);
        FSlateApplication::Get().ProcessKeyUpEvent(E);
    };
    auto Capture=[](const TCHAR* Filename)
    {
        FString Folder;
        if (FParse::Value(FCommandLine::Get(),TEXT("GalleryShots="),Folder))
            FScreenshotRequest::RequestScreenshot(Folder/Filename,true,false);
    };
    auto Finish=[&](bool Ok)
    {
        UE_LOG(LogTemp,Display,TEXT("GALLERY_TEST %s step=%d view=%d status=%s"),
            Ok ? TEXT("PASS") : TEXT("FAIL"),Step,int(View),*Status);
        Step=-1;
        FPlatformMisc::RequestExit(false);
    };
    if (GetNetMode()!=NM_Standalone || GetWorld()->GetGameState<APryorsGameState>() ||
        GetWorld()->GetAuthGameMode<APryorsGameMode>() || TActorIterator<APryorsCharacter>(GetWorld()) || GetPawn())
        return Finish(false);
    switch (Step)
    {
    case 0:
        if (View!=EGalleryView::Menu || Clips.IsEmpty())
            return Finish(false);
        UE_LOG(LogTemp,Display,TEXT("GALLERY_TEST menu art=%s clips=%d"),NameArt ? TEXT("loaded") : TEXT("fallback"),Clips.Num());
        if (FParse::Param(FCommandLine::Get(),TEXT("OpenSeasonTest")))
        {
            MenuRow=PryorsMenu::Collection;
            Key(EKeys::Enter);
            if (!bCollection) return Finish(false);
            Step=30;
            return;
        }
        Capture(TEXT("menu.png"));
        break;
    case 1:
        MenuRow=PryorsMenu::Map;
        Key(EKeys::Enter);
        if (!bMap || WorldMap.There()) return Finish(false);
        Key(EKeys::Enter); // Skips the camera move.
        if (!WorldMap.There()) return Finish(false);
        break;
    case 2:
        Capture(TEXT("map.png"));
        Key(EKeys::Three);
        break;
    case 3:
        if (WorldMap.Focus!=PryorsWorldMap::Home) return Finish(false);
        Key(EKeys::Enter);
        Next=Now+2; // Allow the entry animation to finish before travel.
        break;
    case 4:
        if (!GetWorld()->URL.HasOption(TEXT("WorldMap")) || bBase || !bMap) return Finish(false);
        break;
    case 5:
        if (bBase || !bMap) return Finish(false);
        Capture(TEXT("regresso.png"));
        Key(EKeys::Escape);
        if (bMap) return Finish(false);
        break;
    case 6:
        if (WorldMap.Fly>0) return; // The camera goes back to the character first.
        // The desktop cursor may already be hovering another item.
        MenuRow=PryorsMenu::Map;
        for (int32 I=0;I<PryorsMenu::Outfit;++I) Key(EKeys::Down);
        if (MenuRow!=PryorsMenu::Outfit) return Finish(false);
        Key(EKeys::Enter);
        break;
    case 7:
    {
        if (View!=EGalleryView::Inspect || !bFitting || Display.Num()!=1) return Finish(false);
        // The characters stay out of Git, so a clean checkout only checks the page.
        if (PryorsStreet::Available() && (!StreetRig || StreetRig->GetBoneIndex(TEXT("head"))==INDEX_NONE)) return Finish(false);
        Capture(TEXT("wardrobe.png"));
        break;
    }
    case 8:
        Key(EKeys::Escape);
        break;
    case 9:
        if (bFitting || View!=EGalleryView::Menu || !Display.IsEmpty()) return Finish(false);
        return Finish(true);
    case 36:
        if (bCollection) return Finish(false);
        Capture(TEXT("menu-return.png"));
        break;
    case 37:
        return Finish(true);
    case 30: case 33:
        if (!CollectionReady()) return;
        if (CollectionIndex()!=(Step==30 ? 0 : 6)) return Finish(false);
        CollectionKey(EKeys::F);
        Next=Now+1.5;
        break;
    case 31: case 34:
        if (!PryorsSCView::OpenSeasonSelected(Step==31 ? 0 : 2)) return Finish(false);
        Capture(Step==31 ? TEXT("MK4A.png") : TEXT("R880.png"));
        break;
    case 32: case 35:
        CollectionClick({110,572});
        if (PryorsSCView::OpenSeasonSelected(Step==32 ? 0 : 2)) return Finish(false);
        if (Step==35)
        {
            CollectionKey(EKeys::Escape);
            Next=Now+2;
            Step=36;
            return;
        }
        for (int32 N=0;N<3;++N) CollectionKey(EKeys::Left);
        break;
    }
    ++Step;
}
#endif
