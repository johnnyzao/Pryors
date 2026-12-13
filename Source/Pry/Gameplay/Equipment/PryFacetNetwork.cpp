#include "PryGame.h"
#include "PryCity.h"
#include "PryConnection.h"
#include "PrySettings.h"
#include "GameFramework/PlayerController.h"

void APryCharacter::FacetInput(Facetas::EClip Action)
{
    const auto* PC=Cast<APryPlayerController>(Controller);
    if (!PC || PC->SettingsOpen() || !OnFootNow() || HasCase() || !Facet || Utility ||
        FacetView.Index!=Facet-1 || Clock()<EquipUntil) return;
    if (FacetView.Play(Action,Clock())) ServerFacetGesture(Facet,uint8(Action));
}

void APryCharacter::ServerFacetGesture_Implementation(uint8 Selection,uint8 Gesture)
{
    if (!Facet || Facet!=Selection || Facet>Facetas::Count || !OnFootNow() || Utility || HasCase() ||
        !GetController() || Clock()<EquipUntil || Gesture<uint8(Facetas::EClip::Inspect) ||
        Gesture>uint8(Facetas::EClip::Right)) return;
    if (const auto* PS=GetPlayerState<APryPlayerState>(); PS && PS->Profile==PryCity::Civil) return;
    const auto Action=Facetas::EClip(Gesture);
    const double Now=Clock();
    if (FacetEvent.Choice==Facet && FacetEvent.Active(Now) &&
        !(FacetEvent.Action==Facetas::EClip::Inspect && Facetas::Attack(Action))) return;
    if (Facetas::Attack(Action))
    {
        const auto* GS=GetWorld()->GetGameState<APryGameState>();
        if (!GS || GS->Outcome || GS->Elapsed()<0) return;
        ShieldUntil=0;
    }
    FacetEvent.Begin(Facet,Action,Now);
    MulticastFacetGesture(Facet,Gesture,FacetEvent.Take);
}

void APryCharacter::MulticastFacetGesture_Implementation(uint8 Selection,uint8 Gesture,uint8 Variation)
{
    if (GetNetMode()==NM_DedicatedServer || IsLocallyControlled() || !Facet || Facet!=Selection) return;
    auto Action=Facetas::EClip(Gesture);
    if (!HasAuthority()) FacetEvent.Begin(Selection,Action,Clock());
    FacetRemote.Play(this,Selection-1,Action,Variation,false);
}

void APryCharacter::FacetTick()
{
    if (!Facet || FacetEvent.Choice!=Facet || Utility || !OnFootNow() || HasCase())
    {
        FacetEvent.Pending=false;
        FacetRemote.Stop();
        return;
    }
    if (!HasAuthority() || !FacetEvent.Due(Clock())) return;
    // Evaluate the current view at the animation cue, once. No client-supplied hit or damage.
    const FVector Origin=GetActorLocation()+FVector(0,0,bIsCrouched ? 29 : 68);
    FVector Contact;
    AActor* Actor=nullptr;
    const auto Kind=Facetas::Trace(this,Origin,GetBaseAimRotation().Vector(),Contact,&Actor);
    const auto* GS=GetWorld()->GetGameState<APryGameState>();
    if (GS && !GS->Outcome && GS->Elapsed()>=0 && Kind==Facetas::ETouch::Body)
        HitRunner(Cast<APryCharacter>(Actor),MakeArrayView(&Contact,1));
    if (Kind!=Facetas::ETouch::Air)
        MulticastFacetContact(FVector_NetQuantize10(Contact),uint8(Kind),FacetEvent.Take);
}

void APryCharacter::MulticastFacetContact_Implementation(FVector_NetQuantize10 Point,uint8 Surface,uint8 Variation)
{
    if (GetNetMode()!=NM_DedicatedServer)
        Facetas::ImpactSound(this,Facetas::ETouch(Surface),Variation,Point,IsLocallyControlled());
}
