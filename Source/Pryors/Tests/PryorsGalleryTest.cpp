#include "PryorsGallery.h"

#if !UE_BUILD_SHIPPING
#include "PryorsSCView.h"
#include "PryorsCar.h"
#include "PryorsConnection.h"
#include "PryorsCollectionWeapons.h"
#include "PryorsMenu.h"
#include "PryorsZingut.h"
#include "PryorsGetaway.h"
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
    const bool bFilm=FParse::Param(FCommandLine::Get(),TEXT("GetawayTest"));
    const auto Equipped=[bFilm](){ return bFilm ? PryorsGetaway::Selected() : PryorsZingut::Selected(); };
    switch (Step)
    {
    case 0:
        if (View!=EGalleryView::Menu || Clips.IsEmpty())
            return Finish(false);
        UE_LOG(LogTemp,Display,TEXT("GALLERY_TEST menu art=%s clips=%d"),NameArt ? TEXT("loaded") : TEXT("fallback"),Clips.Num());
        if (bFilm || FParse::Param(FCommandLine::Get(),TEXT("ZingutTest")))
        {
            if (bFilm) PryorsGetaway::Select(false);
            else PryorsZingut::Select(false);
            MenuRow=PryorsMenu::Collection;
            Key(EKeys::Enter);
            if (!bCollection) return Finish(false);
            Step=40;
            return;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsBundleTest")))
        {
            if (!PryorsSCView::HasPryors(0)) return Finish(false);
            MenuRow=PryorsMenu::Collection;
            Key(EKeys::Enter);
            if (!bCollection) return Finish(false);
            Step=100;
            return;
        }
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
    case 40:
        if (!CollectionReady()) return;
        for (int32 N=0;N<(bFilm ? 1 : 5);++N) CollectionKey(EKeys::Right);
        Next=Now+1.5;
        break;
    case 41:
        if (CollectionIndex()!=(bFilm ? 1 : 5) || Equipped()) return Finish(false);
        Capture(TEXT("original.png"));
        break;
    case 42:
        CollectionKey(EKeys::F);
        if (!Equipped()) return Finish(false);
        Next=Now+2;
        break;
    case 43:
        if (bFilm && CollectionFilmFrame()!=0) return Finish(false);
        Capture(bFilm ? TEXT("getaway.png") : TEXT("zingut.png"));
        break;
    case 44:
        CollectionKey(EKeys::Enter);
        for (int32 N=0;N<4;++N) CollectionKey(EKeys::MouseScrollUp);
        Next=Now+1.;
        break;
    case 45:
        Capture(TEXT("detail.png"));
        break;
    case 46:
        for (int32 N=0;N<16;++N) CollectionKey(EKeys::J);
        Next=Now+1.;
        break;
    case 47:
        Capture(TEXT("reverse.png"));
        if (bFilm) { Step=57; return; }
        break;
    case 57:
        Key(EKeys::SpaceBar);
        Next=Now+.4;
        break;
    case 58:
        if (CollectionFilmFrame()!=1) return Finish(false);
        CollectionKey(EKeys::R);
        Next=Now+.35;
        break;
    case 59:
        CollectionKey(EKeys::Left);
        CollectionKey(EKeys::Right);
        if (CollectionFilmFrame()!=0) return Finish(false);
        CollectionKey(EKeys::Enter);
        for (int32 N=0;N<6;++N) CollectionKey(EKeys::MouseScrollUp);
        Next=Now+1.;
        break;
    case 60:
        CollectionKey(EKeys::SpaceBar);
        CollectionRelease(EKeys::SpaceBar);
        break;
    case 61:
        if (CollectionFilmFrame()!=1) return Finish(false);
        Capture(TEXT("first.png"));
        CollectionClick({1041,580});
        Next=Now+.1;
        break;
    case 62:
        if (CollectionFilmFrame()<15) { Next=Now+.03; return; }
        Capture(TEXT("half.png"));
        break;
    case 63:
        if (CollectionFilmFrame()!=PryorsGetaway::Capacity) { Next=Now+.06; return; }
        DragCollection({},false);
        Capture(TEXT("empty.png"));
        break;
    case 64:
        Key(EKeys::R);
        Next=Now+1.05;
        break;
    case 65:
        Capture(TEXT("leader.png"));
        Next=Now+.7;
        break;
    case 66:
        if (CollectionFilmFrame()!=0) return Finish(false);
        Step=48;
        return;
    case 48:
        CollectionKey(EKeys::Left);
        CollectionKey(EKeys::Right);
        Next=Now+1.;
        break;
    case 49:
        if (!CollectionReady() || !Equipped()) return Finish(false);
        CollectionClick({110,572});
        if (Equipped()) return Finish(false);
        break;
    case 50:
        if (CollectionFilmFrame()!=INDEX_NONE) return Finish(false);
        Capture(TEXT("restored.png"));
        break;
    case 51:
        CollectionKey(EKeys::Escape);
        Next=Now+2;
        Step=36;
        return;
    case 100: case 101: case 102:
    {
        if (!CollectionReady()) return;
        static constexpr int32 Models[]={0,4,5,1,8,7,2,6,3,9,10,11,12};
        const int32 Row=CollectionIndex();
        if (Row<0 || Row>=int32(UE_ARRAY_COUNT(Models))) return Finish(false);
        const int32 Design=Models[Row];
        if (Step==100)
        {
            CollectionClick({110,572});
            for (int32 N=0;N<2 && !PryorsSCView::PryorsSelected(Design);++N) CollectionKey(EKeys::F);
            if (!PryorsSCView::PryorsSelected(Design)) return Finish(false);
            Next=Now+1.;
        }
        else if (Step==101)
        {
            Capture(*FString::Printf(TEXT("weapon-%s.png"),PryorsCollectionWeapons::Appearance(Design).Id));
        }
        else
        {
            CollectionClick({110,572});
            if (PryorsSCView::PryorsSelected(Design)) return Finish(false);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST weapon=%s restored"),PryorsCollectionWeapons::Appearance(Design).Id);
            if (Row==12) { CollectionKey(EKeys::E); Step=103; }
            else { CollectionKey(EKeys::Right); Step=100; }
            return;
        }
        break;
    }
    case 103: case 104: case 105: case 106: case 107: case 108:
    {
        if (!CollectionReady()) return;
        const bool bSturm=Step>=106;
        const int32 Target=bSturm ? 106 : 104;
        const int32 Model=bSturm ? APryorsCar::LamboVariant : APryorsCar::TartanVariant;
        if (Step==103 || Step==106)
        {
            if (CollectionIndex()<100 || CollectionIndex()>Target) return Finish(false);
            if (CollectionIndex()<Target) { CollectionKey(EKeys::Right); return; }
            CollectionClick({110,572});
            CollectionKey(EKeys::F);
            if (bSturm) CollectionKey(EKeys::F);
            Next=Now+1.25;
        }
        else if (Step==104 || Step==107)
        {
            const int32 Worn=UPryorsConnection::CarSkin(Model);
            if (APryorsCar::SkinAsset(Worn,Model)!=FName(bSturm ? TEXT("pryorssturm") : TEXT("breakout"))) return Finish(false);
            Capture(bSturm ? TEXT("sturm.png") : TEXT("mulligan.png"));
        }
        else
        {
            CollectionClick({110,572});
            if (UPryorsConnection::CarSkin(Model)!=0) return Finish(false);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST car=%d restored"),Model);
            if (bSturm) { CollectionKey(EKeys::Escape); Next=Now+2; Step=36; return; }
        }
        break;
    }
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
