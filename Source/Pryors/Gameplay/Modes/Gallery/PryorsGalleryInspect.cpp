#include "PryorsGallery.h"
#include "PryorsFitting.h"
#include "PryorsMenuScene.h"
#include "PryorsWardrobeSet.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"

void APryorsGallery::ClearStage()
{
    for (AActor* A : Display) A->Destroy();
    Display.Reset();
    bFitting=false;
    StreetRig=nullptr;
    WardrobeSet=nullptr;
    StreetHover=INDEX_NONE;
    Status.Reset();
    ClipIndex=-1;
}

void APryorsGallery::OpenWardrobe()
{
    ClearStage();
    // The colour of the picture and the lamps follow the basement of the menu.
    if (!Basement) Basement=GetWorld()->SpawnActor<APryorsMenuScene>();
    WardrobeSet=GetWorld()->SpawnActor<APryorsWardrobeSet>();
    Display.Add(WardrobeSet);
    bFitting=true;
    Street=StreetSaved=PryorsStreet::Read();
    StreetHistory.Reset();
    StreetPieces=StreetPiecesSaved=StreetFitting::Read();
    OpenStreetSection(0);
    AimStreet(0);
    if (PryorsStreet::Available())
    {
        StreetRig=PryorsStreet::Spawn(*WardrobeSet);
        StreetRig->AttachToComponent(WardrobeSet->Stand(),FAttachmentTransformRules::KeepRelativeTransform);
        PryorsStreet::Apply(*StreetRig,Street);
        StreetFitting::Dress(*StreetRig,Street,StreetPieces);
        StreetRig->PrestreamTextures(10.f,true);
    }
    else Status=TEXT("The characters are not installed on this PC");
    SwitchView(EGalleryView::Inspect);
    // After the basement gave back the sun and the sky of the studio.
    WardrobeSet->Dim();
}

void APryorsGallery::Play()
{
    const bool FirstClip=ClipIndex<0;
    if (Clips.Num()) ClipIndex=(ClipIndex+1)%Clips.Num();
    if (FirstClip)
    {
        const int32 Jog=Clips.IndexOfByPredicate([](const FPryorsClip& Clip){return Clip.Path.EndsWith(TEXT("MF_Unarmed_Jog_Fwd"));});
        if (Jog!=INDEX_NONE) ClipIndex=Jog;
    }
    if (ClipIndex<0 || !StreetRig) return;
    if (auto* Clip=LoadObject<UAnimSequence>(nullptr,*Clips[ClipIndex].Path))
    {
        StreetRig->PlayAnimation(Clip,false);
        Status=Clips[ClipIndex].Name;
    }
}
