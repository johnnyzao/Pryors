#include "PryorsPlayerState.h"
#include "PryorsCharacter.h"
#include "PryorsStreet.h"
#include "PryorsZingut.h"
#include "PryorsGetaway.h"
#include "PryorsBodyMesh.h"
#include "Misc/App.h"

void APryorsPlayerState::ServerStreet_Implementation(const TArray<uint8>& Look,bool bWearZingut,bool bWearGetaway)
{
    // Never forward what a client sends as it is: every field returns to its valid range.
    PryorsStreet::FLook Valid;
    if (!PryorsStreet::Unpack(Look,Valid)) return;
    Street=PryorsStreet::Pack(Valid);
    bZingut=bWearZingut;
    bGetaway=bWearGetaway;
    ForceNetUpdate();
}

namespace
{
    // Runners without a saved look, bots included, get the same character on every machine.
    TArray<uint8> DefaultStreet(const APryorsPlayerState* PS)
    {
        return PryorsStreet::Pack(PryorsStreet::Hero((PS ? PS->GetPlayerId() : 0)%PryorsStreet::Heroes));
    }
}

bool APryorsCharacter::WearsRaven() const
{
    const auto* PS=GetPlayerState<APryorsPlayerState>();
    PryorsStreet::FLook Look;
    return PryorsStreet::Unpack(PS && !PS->Street.IsEmpty() ? PS->Street : DefaultStreet(PS),Look) && Look[PryorsStreet::Sex]==1;
}

void APryorsCharacter::UpdateStreet(bool bLocal)
{
    auto* PS=GetPlayerState<APryorsPlayerState>();
    if (bLocal && PS && !bStreetSent)
    {
        bStreetSent=true;
        PS->ServerStreet(PryorsStreet::Pack(PryorsStreet::Read()),PryorsZingut::Selected(),PryorsGetaway::Selected());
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
        Wanted=DefaultStreet(PS);
    }
    if (PS && PS->bOnDuty)
    {
        PryorsStreet::FLook Uniform;
        if (!PryorsStreet::Unpack(Wanted,Uniform)) return;
        Uniform[PryorsStreet::Outfit]=1;
        Wanted=PryorsStreet::Pack(Uniform);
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
    PryorsStreet::Wear(*GetMesh(),Look);
    if (auto* Body=Cast<UPryorsBodyMesh>(GetMesh()))
    {
        // The hands follow the body that is drawn here.
        const bool bHush=PryorsStreet::HushAvailable() && (PryorsStreet::IsHush(Look) || !PryorsStreet::RavenAvailable());
        Body->Throw.bHush=bHush;
        Body->bRavenHands=!bHush;
    }
}
