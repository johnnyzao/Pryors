#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "PryorsArena.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsGameMode.h"
#include "PryorsGameState.h"
#include "PryorsRoles.h"
#include "Camera/CameraActor.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/DelayedAutoRegister.h"

namespace ShelfInputTest
{
    static FDelayedAutoRegisterHelper Register(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FApp::IsUnattended() || !FParse::Param(FCommandLine::Get(),TEXT("ShelfInputTest"))) return;
        static FDelegateHandle Handle;
        Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || World->GetNetMode()==NM_Client) return;
            static double Next=4;
            if (World->GetTimeSeconds()<Next) return;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            auto* GS=World->GetGameState<APryorsGameState>();
            auto* View=World->GetGameViewport();
            if (!P || !GS || !PC->FieldReady() || !View || !View->Viewport) return;
            static int32 Phase=0,Before=0,Batch=0,Packed=0;
            auto Units=[PC]()
            {
                int32 Count=0;
                for (const auto& Item:PC->SeizablePack()) Count+=Item.Count;
                return Count;
            };
            static TWeakObjectPtr<APryorsFieldCache> Target;
            Next=World->GetTimeSeconds()+1.;
            const bool Arena=PryorsArena::Active(World);
            if (Phase==0 && Arena)
            {
                P->SetActorLocation(PryorsFFAScene::Counter+FVector(175,0,100));
                auto& Shop=GS->Block->Shop;
                Shop.OpenKits(*PC);
                Shop.Row=2;
                Shop.Input(*PC,EKeys::Enter);
                P->SetActorLocation(PryorsFFAScene::Exit+FVector(0,-195,100));
                PC->ServerArena(PryorsArena::Walk,-1);
                Phase=1;
                return;
            }
            if (Phase==0 && World->GetMapName().EndsWith(TEXT("Marina")))
            {
                // Exercise the same fixture on maps without a pharmacy.
                auto* Game=World->GetAuthGameMode<APryorsGameMode>();
                auto* Shelf=APryorsFieldCache::Create(*World,APryorsFieldCache::Crate,
                    P->GetActorLocation()+FVector(-115,0,-94),TEXT("Shop shelf"),{});
                if (!Shelf || !Game) return;
                Shelf->HeistSite=-12;
                for (int32 I=0;I<6;++I)
                    PryorsFieldGrid::Insert(Shelf->Stock,FPryorsFieldItem{Game->AllocateFieldItem(),PryorsFieldGrid::Watch});
                Shelf->SetBare(false);
                Shelf->SetFurnitureState(0);
                Shelf->Dress();
                UE_LOG(LogTemp,Display,TEXT("SHELF_INPUT temporary fixture"));
                Phase=1;
            }
            if (Phase<2)
            {
                for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                {
                    if (It->HeistSite!=-12 || It->Stock.Num()<3) continue;
                    if (Arena && FVector::Dist2D(It->GetActorLocation(),PryorsFFAScene::Pharmacies[0])>1950) continue;
                    const auto Facing=It->GetActorRotation();
                    const FVector At=It->GetActorLocation()+Facing.Vector()*115+FVector(0,0,100);
                    if (!P->TeleportTo(At,FRotator(0,Facing.Yaw+180,0)) || !It->CanReach(*P)) continue;
                    PC->SetControlRotation(FRotator(-20,Facing.Yaw+180,0));
                    const FVector Lens=P->GetActorLocation()+FVector(0,0,50);
                    const auto Aim=(It->GetActorLocation()+FVector(0,0,95)-Lens).Rotation();
                    PC->SetViewTarget(World->SpawnActor<ACameraActor>(Lens,Aim));
                    Target=*It;
                    P->GetCharacterMovement()->StopMovementImmediately();
                    Phase=2;
                    return;
                }
                UE_LOG(LogTemp,Error,TEXT("SHELF_INPUT no fixture"));
                FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
                return;
            }
            auto Key=[&](bool Down)
            {
                PC->InputKey(FInputKeyEventArgs(View->Viewport,FInputDeviceId::CreateFromInternalId(0),EKeys::E,
                    Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            if (Phase==2)
            {
                auto* Focus=APryorsFieldCache::Nearby(*P);
                if (!Target.IsValid() || Target.Get()!=Focus)
                {
                    UE_LOG(LogTemp,Error,TEXT("SHELF_INPUT no focus hit=%d reach=%d at=%s"),Focus ? Focus->HeistSite : 0,
                        int32(Target.IsValid() && Target->CanReach(*P)),*P->GetActorLocation().ToString());
                    FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
                    return;
                }
                Before=Target->Stock.Num();
                Packed=Units();
                Batch=Target->PickupSize();
                Key(true);
                Key(false);
                UE_LOG(LogTemp,Display,TEXT("SHELF_INPUT before=%d batch=%d rob=%d accepted=%d"),Before,Batch,int32(PryorsRoles::CanRob(*P)),int32(!PC->CanPickUpNow()));
                Phase=3;
                Next+=1.;
                return;
            }
            if (Phase==3 && Target.IsValid() && Target->Stock.Num()==Before-Batch && Units()-Packed==Batch)
            {
                Key(true);
                Phase=4;
                Next+=3.;
                return;
            }
            Key(false);
            const int32 Left=Target.IsValid() ? Target->Stock.Num() : -1;
            const int32 Gained=Units()-Packed;
            bool Complete=Phase==4 && Left>=0 && Gained>Batch && Gained+Left==Before;
            // A starter bag may fill before the last pass. Every leftover must actually be blocked.
            if (Complete && Left)
            {
                const auto& Pack=PC->SeizablePack();
                for (const auto& Item:Target->Stock)
                    if (PryorsFieldGrid::FirstFit(Pack,Item,0,PC->FieldPackCells())!=INDEX_NONE ||
                        PryorsFieldGrid::FindStack(Pack,Item)!=INDEX_NONE) Complete=false;
            }
            UE_LOG(LogTemp,Display,TEXT("SHELF_INPUT %s left=%d gained=%d"),Complete ? TEXT("PASS") : TEXT("FAIL"),Left,Gained);
            FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
        });
    });
}
#endif
