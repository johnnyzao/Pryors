#include "PryorsGame.h"
#include "PryorsStreet.h"
#include "Misc/App.h"

void APryorsPlayerState::ServerStreet_Implementation(const TArray<uint8>& Look)
{
    // Never forward what a client sends as it is: every field returns to its valid range.
    PryorsStreet::FLook Valid;
    if (!PryorsStreet::Unpack(Look,Valid)) return;
    Street=PryorsStreet::Pack(Valid);
    ForceNetUpdate();
}

void APryorsCharacter::UpdateStreet(bool bLocal)
{
    auto* PS=GetPlayerState<APryorsPlayerState>();
    if (bLocal && PS && !bStreetSent)
    {
        bStreetSent=true;
        PS->ServerStreet(PryorsStreet::Pack(PryorsStreet::Read()));
    }
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender()) return;
    const double Now=GetWorld()->GetTimeSeconds();
    if (!StreetSince) StreetSince=Now;
    TArray<uint8> Wanted;
    if (PS) Wanted=PS->Street;
    if (Wanted.IsEmpty())
    {
        // Bots never send a look. A player without one gets the same character after a short wait.
        if (!IsBot() && Now-StreetSince<3.) return;
        Wanted=PryorsStreet::Pack(PryorsStreet::Hero((PS ? PS->GetPlayerId() : 0)%PryorsStreet::Heroes));
    }
    if (Wanted==StreetWorn) return;
    PryorsStreet::FLook Look;
    if (!PryorsStreet::Unpack(Wanted,Look)) return;
    StreetWorn=MoveTemp(Wanted);
#if !UE_BUILD_SHIPPING
    FString Codes;
    for (const uint8 Value : StreetWorn) Codes+=FString::Printf(TEXT("%d."),Value);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_STREET local=%d bot=%d look=%s"),bLocal,IsBot(),*Codes);
#endif
    PryorsStreet::Wear(*GetMesh(),Look,false);
    if (bLocal) PryorsStreet::Wear(*Arms,Look,true);
}
