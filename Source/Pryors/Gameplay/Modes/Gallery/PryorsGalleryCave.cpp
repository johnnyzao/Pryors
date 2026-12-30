// The basement of the menu on foot. The seated picture and its bar stay as they were: a movement key stands up, Esc sits down,
// and every object opens the same page as its word in the bar.
#include "PryorsGallery.h"
#include "PryorsLobbyMode.h"
#include "PryorsCave.h"
#include "PryorsMenu.h"
#include "PryorsMenuScene.h"
#include "PryorsPremiumStore.h"
#include "PryorsSfx.h"
#include "Camera/PlayerCameraManager.h"
#include "Framework/Application/SlateApplication.h"
#include "TimerManager.h"

namespace
{
    // The room is built and the body changes while the picture is black.
    constexpr float CutAt=.58f,CutEnd=1.30f;
}

bool APryorsGallery::PageOpen() const
{
    return bCollection || bSettings || bMap || Phone.bOpen || Dossier.bOpen || Shelf.bOpen || GuildPage.bOpen || Store.bOpen || PryorsPremiumStore::IsOpen();
}

float APryorsGallery::FootBlack() const
{
    if (FootCut<0) return 0;
    return FootCut<CutAt ? FMath::SmoothStep(.32f,CutAt-.04f,FootCut)
        : 1.f-FMath::SmoothStep(CutAt+.04f,CutEnd-.14f,FootCut);
}

int32 APryorsGallery::FootTarget() const
{
    return bOnFoot && Cave && FootCut<0 && !PageOpen() && !Away() ? Cave->Target() : INDEX_NONE;
}

bool APryorsGallery::LampLit(const TCHAR* Sound,float Fly) const
{
    // Later than this the click is another one: the lamp of the shelf goes out and comes back inside its page.
    return bOnFoot && Fly<PryorsWorldMap::LampAt+.2f && !FCString::Strcmp(Sound,TEXT("Cave_Lamp"));
}

bool APryorsGallery::StandUp(FKey Key)
{
    // The arrows stay with the bar.
    if (Key==EKeys::Left || Key==EKeys::Right || Key==EKeys::Up || Key==EKeys::Down) return false;
    bool bMove=false;
    for (const EPryorsAction Way : {EPryorsAction::Forward,EPryorsAction::Backward,EPryorsAction::Left,EPryorsAction::Right})
        bMove|=PryorsKeys::Is(Way,Key);
    return bMove && EnterCave(Key);
}

// Also the PLAY of the short menu, with no key held.
bool APryorsGallery::EnterCave(FKey Held)
{
    if (!Basement || !Basement->Shown() || FootCut>=0) return false;
    FootKeyHeld=Held;
    bFootNext=true;
    FootCut=0;
    return true;
}

void APryorsGallery::FootAction(FKey Key)
{
    using PryorsSfx::EMenu;
    if (FootCut>=0 || Away()) return;
    if (Key==EKeys::Escape)
    {
        PryorsSfx::Menu(this,EMenu::Back);
        bFootNext=false;
        FootCut=0;
        return;
    }
    // The map from anywhere in the room, with the key of a match.
    if (PryorsKeys::Is(EPryorsAction::Map,Key) && !PryorsMenu::Full())
    {
        PryorsSfx::Menu(this,EMenu::Latch,true);
        OpenMap();
        return;
    }
    const int32 Spot=FootTarget();
    if (Spot==INDEX_NONE || !PryorsKeys::Is(EPryorsAction::Use,Key)) return;
    if (Spot!=APryorsCave::Door) PryorsSfx::Menu(this,EMenu::Latch,true);
    switch (Spot)
    {
    case APryorsCave::Phone: OpenPhone(); break;
    case APryorsCave::Map: OpenMap(); break;
    case APryorsCave::Settings: OpenSettings(); break;
    case APryorsCave::Guild: OpenGuild(); break;
    case APryorsCave::Shelf: OpenShelf(); break;
    case APryorsCave::Newspaper: OpenNewspaper(); break;
    case APryorsCave::File: OpenFile(); break;
    case APryorsCave::Store: OpenStore(); break;
    case APryorsCave::Wardrobe: OpenWardrobe(); break;
    case APryorsCave::Door:
        // The transition cue must outlive the menu world.
        if (PryorsSfx::CanPlay(GetWorld()))
            if (auto* Wave=PryorsSfx::LoadOwn(TEXT("Door_Open")))
                UGameplayStatics::SpawnSound2D(this,Wave,.07f,1.f,0.f,nullptr,true);
        APryorsLobbyMode::Travel(this);
        break;
    }
}

void APryorsGallery::FootTick(float Dt)
{
    // My Base is another place.
    if (bBase) { bOnFoot=false; FootCut=-1; }
    if (FootCut>=0)
    {
        const float Before=FootCut;
        FootCut+=FMath::Min(Dt,.05f);
        if (Before<CutAt && FootCut>=CutAt)
        {
            bOnFoot=bFootNext && Basement!=nullptr;
            if (bOnFoot)
            {
                if (!Cave) Cave=GetWorld()->SpawnActor<APryorsCave>();
                bOnFoot=Cave!=nullptr;
                if (Cave) Cave->Stand(*Basement);
            }
            if (!bOnFoot) SetCursorMode(true);
            if (PlayerCameraManager) PlayerCameraManager->SetGameCameraCutThisFrame();
        }
        if (FootCut>=CutEnd) FootCut=-1;
    }
    if (Basement)
    {
        // Move into the scene before the hidden body swap, then settle behind the walker.
        Basement->FootTravel=FootCut<0 ? 0.f : FootCut<CutAt
            ? FMath::SmoothStep(0.f,CutAt,FootCut) : 1.f-FMath::SmoothStep(CutAt,CutEnd,FootCut);
    }
    if (!bOnFoot)
    {
        if (FootCut<0) FootKeyHeld=FKey();
        return;
    }
    if (View!=EGalleryView::Menu) return;
    if (!FSlateApplication::Get().IsActive()) FootKeyHeld=FKey();
    // The mouse looks around the room and is a cursor in the pages.
    const bool bFree=!PageOpen();
    if (bShowMouseCursor==bFree) SetCursorMode(!bFree);
    if (Cave) Cave->Drive(*this,Dt,bFree && !Away() && !GetWorldTimerManager().IsTimerActive(Leaving),FootKeyHeld);
}
