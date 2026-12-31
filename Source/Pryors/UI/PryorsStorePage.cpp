#include "PryorsGallery.h"
#include "PryorsBooking.h"
#include "PryorsMenuScene.h"
#include "PryorsPremiumStore.h"
#include "PryorsSCView.h"
#include "PryorsSfx.h"
#include "Kismet/GameplayStatics.h"

// STORE in the main menu. The case uses PryorsStoreCase. The flat Store remains a fallback when the room is unavailable.
void APryorsGallery::OpenStore(int32 Finish,bool bAtOnce,int32 Tab)
{
    if (!Basement || Basement->Missing()) { PryorsPremiumStore::Open(*this,Finish<0 ? 0 : 10+Finish); return; }
    PryorsStoreCase::Open(Store,Finish,bAtOnce,Tab);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_STORE open finish=%d"),Store.Finish);
}

void APryorsGallery::StoreTick(float Dt)
{
    if (bBase || View!=EGalleryView::Menu || Booking || IsMenuLoading()) return;
    PryorsStoreCase::Tick(Store,Dt);
    // The measured level of the approved preview against the room of the game.
    constexpr float Gain=.45f, LampGain=.225f;
    for (int32 I=0;I<Store.Cues.Num();)
    {
        auto& Cue=Store.Cues[I];
        if ((Cue.Wait-=Dt)>0) { ++I; continue; }
        const FString Name=Cue.Take==INDEX_NONE ? FString(TEXT("Cave_"))+Cue.Name : FString::Printf(TEXT("Cave_Store%s%d"),Cue.Name,Cue.Take+1);
        if (!LampLit(*Name,Store.View.Fly)) PryorsSfx::PlayMenu(this,*Name,Cue.Take==INDEX_NONE ? LampGain : Gain);
        Store.Cues.RemoveAt(I);
    }
    if (Store.Trial<0) return;
    const int32 Id=Store.Trial;
    Store.Trial=INDEX_NONE;
    PryorsSCView::Trial(*this,Id);
}
