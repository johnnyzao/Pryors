#include "PryorsGallery.h"
#include "PryorsPeople.h"
#include "PryorsLook.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"

// The Vestuário model: the playable character with the saved look, resting on the idle pose.
AActor* APryorsGallery::Model(const FPryorsEntry& T,FVector Base)
{
    auto* A=GetWorld()->SpawnActor<AActor>();
    auto* Root=NewObject<USceneComponent>(A);
    A->SetRootComponent(Root);
    Root->RegisterComponent();
    A->SetActorLocation(Base);
    auto* Skin=LoadObject<USkeletalMesh>(nullptr,PryorsPeople::MainMesh);
    if (!Skin) { Status=TEXT("Mesh unavailable"); return A; }
    auto* C=NewObject<USkeletalMeshComponent>(A);
    C->SetupAttachment(Root);
    C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    C->RegisterComponent();
    C->SetSkeletalMesh(Skin);
    C->SetRelativeRotation(FRotator(0,90,0));
    if (T.Kind==EExhibit::Person) PryorsLook::Restore(C,T.Name);
    if (auto* Idle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")))
    {
        C->PlayAnimation(Idle,false);
        C->Stop();
    }
    return A;
}
