#include "PryorsHUDViews.h"
#include "PryorsConnection.h"

#if !UE_BUILD_SHIPPING
#include "PryorsChatComponent.h"
#include "PryorsVoiceComponent.h"
#include "Framework/Application/SlateApplication.h"
#include "PryorsAdminMenu.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsKeys.h"
#include "PryorsCaldera.h"
#include "PryorsCity.h"
#include "PryorsMaps.h"
#include "PryorsAuthoring.h"
#include "PryorsTrade.h"
#include "PryorsTradeRules.h"
#include "PryorsFieldGrid.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsCedarEstate.h"
#include "PryorsMarket.h"
#include "PryorsPlateDeadline.h"
#include "PryorsFieldProbe.h"
#include "Heists/PryorsHouse.h"
#include "Heists/Security/HeistSecurity.h"
#include "Heists/TierThreeLayout.h"
#include "Heists/TierFourLayout.h"
#include "Heists/Missions/HeistMissions.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsFieldCache.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "PryorsBlock.h"
#include "PryorsTestTown.h"
#include "PryorsContact.h"
#include "PryorsCar.h"
#include "PryorsSettings.h"
#include "PryorsCrosshair.h"
#include "PryorsChart.h"
#include "PryorsPaperMap.h"
#include "PryorsStore.h"
#include "Slate/SceneViewport.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"
#include "TimerManager.h"

// Local test process only. No RPC, URL option or replicated field enables fixtures.
void APryorsPlayerController::Probe()
{
    auto* World=GetWorld();
    auto* GS=World->GetGameState<APryorsGameState>();
    auto* PS=GetPlayerState<APryorsPlayerState>();
    if (!GS || !PS || !GetPawn() || !World->GetGameViewport()) return;
#if !UE_BUILD_SHIPPING
    // One local listen host per test process. Drive normal forward input until braking distance.
    static TWeakObjectPtr<APawn> WalkingPawn;
    static FVector WalkGoal;
    if (WalkingPawn.IsValid() && WalkingPawn.Get()==GetPawn())
    {
        const FVector Delta=WalkGoal-GetPawn()->GetActorLocation();
        const double Speed=GetPawn()->GetVelocity().Size2D();
        if (Delta.Size2D()<=FMath::Max(12.,Speed*.085))
        {
            WalkingPawn.Reset();
            InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,
                FInputDeviceId::CreateFromInternalId(0),EKeys::W,IE_Released,0.f,false,FPlatformTime::Cycles64()));
        }
        else SetControlRotation(FVector(Delta.X,Delta.Y,0).Rotation());
    }
    // Release on the game frame that crosses the lane. Polling a log at low FPS can miss the far edge.
    if (GetPawn()->ActorHasTag(TEXT("HeistTestWalkQuay")) && PryorsMaps::Quay(World,0).InverseTransformPosition(GetPawn()->GetActorLocation()).X>=15040 &&
        FParse::Param(FCommandLine::Get(),TEXT("HeistTest")))
    {
        GetPawn()->Tags.Remove(TEXT("HeistTestWalkQuay"));
        InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,
            FInputDeviceId::CreateFromInternalId(0),EKeys::W,IE_Released,0.f,false,FPlatformTime::Cycles64()));
    }
#endif
    FString& LastCommand=GetGameInstance()->GetSubsystem<UPryorsConnection>()->LastProbeCommand;
    FString Command;
    if (FPaths::FileExists(ProbePath) && FFileHelper::LoadFileToString(Command,*ProbePath) &&
        !Command.IsEmpty() && Command!=LastCommand)
    {
        LastCommand=Command;
        FString Verb, Arg;
        Command.Split(TEXT(" "),&Verb,&Arg);
        auto Key=[&](FKey K,bool Down){
            InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,
                FInputDeviceId::CreateFromInternalId(0),K,Down ? IE_Pressed : IE_Released,
                Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        };
        if (GS->bCity)
        {
            if (FParse::Param(FCommandLine::Get(),TEXT("PryorsCustodyTest")))
            {
                if (Verb==TEXT("surrender")) Key(PryorsKeys::Get(EPryorsAction::LookBack),Arg==TEXT("on"));
                if (Verb==TEXT("policefire")) Key(PryorsKeys::Get(EPryorsAction::Fire),Arg==TEXT("on"));
            }
#include "HeistNetwork.inl"
#include "HeistTierOne.inl"
#include "HeistTierTwo.inl"
#include "HeistTierThree.inl"
#include "HeistBank.inl"
#include "HeistTestZone.inl"
#include "PurpleHouseProbe.inl"
#include "HouseYProbe.inl"
#include "CedarEstateProbe.inl"
#include "HideLockerProbe.inl"
#include "HeistPerf.inl"
#include "HeistAdmin.inl"
#include "HeistMissionsTest.inl"
            if (Verb==TEXT("revivenet") && FParse::Param(FCommandLine::Get(),TEXT("ChatTest")))
            {
                auto* Self=Cast<APryorsCharacter>(GetPawn());
                APryorsCharacter* Peer=nullptr;
                for (TActorIterator<APryorsCharacter> It(World);It;++It)
                    if (*It!=Self && !It->IsBot() && It->GetPlayerState<APryorsPlayerState>())
                    {
                        if (Peer) return;
                        Peer=*It;
                    }
                if (!Self || !Peer) return;
                if (Arg==TEXT("setup") && HasAuthority())
                {
                    for (auto* Member : {Self,Peer})
                    {
                        auto* Identity=Member->GetPlayerState<APryorsPlayerState>();
                        Identity->Squad=77;
                        Identity->ForceNetUpdate();
                        if (GS->bAlpha)
                        {
                            auto* MemberPC=Cast<APryorsPlayerController>(Member->GetController());
                            if (!MemberPC || !MemberPC->FieldReady()) return;
                            auto& Stock=MemberPC->Wallet.Carry;
                            Stock-=PryorsTrade::Unit(PryorsTrade::Syringe)*PryorsTrade::Amount(Stock,PryorsTrade::Syringe);
                            MemberPC->SyncFieldPack(*Member);
                        }
                        Member->ShieldUntil=Member->Clock()+120;
                    }
                    Peer->TeleportTo(Self->GetActorLocation()+FVector(0,145,0),Peer->GetActorRotation());
                }
                if (HasAuthority() && (Arg==TEXT("host") || Arg==TEXT("remote")))
                {
                    if (!Self->SquadMate(*Peer) || Self->CarriesSyringe() || Peer->CarriesSyringe()) return;
                    auto* Target=Arg==TEXT("host") ? Self : Peer;
                    Target->HP=0;
                    World->GetAuthGameMode<APryorsGameMode>()->Fall(Target);
                }
                if (HasAuthority() && (Arg==TEXT("pair-host") || Arg==TEXT("pair-remote")))
                {
                    if (!Self->SquadMate(*Peer) || Self->CarriesSyringe() || Peer->CarriesSyringe()) return;
                    auto* Carrier=Arg==TEXT("pair-host") ? Self : Peer;
                    auto* Mate=Carrier==Self ? Peer : Self;
                    auto* CarrierController=Cast<APryorsPlayerController>(Carrier->GetController());
                    if (!CarrierController || !Carrier->OnFootNow() || !Mate->OnFootNow()) return;
                    CarrierController->Wallet.Carry+=PryorsTrade::Unit(PryorsTrade::Syringe);
                    if (GS->bAlpha) CarrierController->SyncFieldPack(*Carrier);
                    CarrierController->ForceNetUpdate();
                    for (auto* Member : {Mate,Carrier})
                    {
                        Member->HP=0;
                        World->GetAuthGameMode<APryorsGameMode>()->Fall(Member);
                    }
                }
                if (HasAuthority() && Arg==TEXT("hit-helper"))
                {
                    auto* Helper=Self->Patient ? Self : Peer;
                    auto* Patient=Helper->Patient.Get();
                    if (!Patient || Patient->Rescuer!=Helper || Helper->HP<=10) return;
                    const double End=Patient->RescueEnd;
                    const double PreviousReaction=Helper->ReactAt;
                    Helper->ApplyEffectiveDamage(Helper->EffectiveHealth()-10,Helper->Armor);
                    Helper->UseStart=0;
                    Helper->React(FVector::RightVector);
                    Helper->ForceNetUpdate();
                    if (Helper->ReactAt==PreviousReaction && Helper->HurtAt>PreviousReaction &&
                        Patient->Rescuer==Helper && Patient->RescueEnd==End)
                        UE_LOG(LogTemp,Display,TEXT("REVIVE_HIT steady hp=%d"),Helper->HP);
                }
                if (Arg==TEXT("press")) Self->PressUse();
                if (Arg==TEXT("release")) Self->ReleaseUseKey();
                UE_LOG(LogTemp,Display,TEXT("REVIVE_NET %s squad=%d self=%d,%d,%d peer=%d,%d,%d linked=%d injecting=%d,%d range=%.0f"),
                    *Arg,int32(Self->SquadMate(*Peer)),Self->HP,int32(Self->Downed()),int32(Self->Out()),
                    Peer->HP,int32(Peer->Downed()),int32(Peer->Out()),
                    int32((Self->Patient==Peer && Peer->Rescuer==Self) || (Peer->Patient==Self && Self->Rescuer==Peer)),
                    int32(Self->Consuming==PryorsTrade::Syringe),int32(Peer->Consuming==PryorsTrade::Syringe),
                    Self->GetDistanceTo(Peer));
                if (HasAuthority())
                    UE_LOG(LogTemp,Display,TEXT("REVIVE_STOCK %s host=%d remote=%d"),*Arg,int32(Self->CarriesSyringe()),int32(Peer->CarriesSyringe()));
                return;
            }
            if (GS->Block && FParse::Param(FCommandLine::Get(),TEXT("ChatTest")))
            {
                if (FParse::Param(FCommandLine::Get(),TEXT("VoiceTest")))
                {
                    if (Verb==TEXT("voicerange") && HasAuthority() && IsLocalController())
                    {
                        const float Meters=FMath::Clamp(FCString::Atof(*Arg),2.f,60.f);
                        for (auto It=World->GetPlayerControllerIterator();It;++It)
                        {
                            APawn* Target=It->Get()->GetPawn();
                            if (!Target || !Target->GetPlayerState() ||
                                Target->GetPlayerState()->GetPlayerName()!=TEXT("Ines")) continue;
                            Target->SetActorLocation(GetPawn()->GetActorLocation()+FVector(Meters*100,0,0),
                                false,nullptr,ETeleportType::TeleportPhysics);
                            Target->ForceNetUpdate();
                            UE_LOG(LogTemp,Display,TEXT("VOICE_RANGE cm=%.0f"),GetPawn()->GetDistanceTo(Target));
                        }
                    }
                    if (Verb==TEXT("voicegroups") && HasAuthority() && IsLocalController())
                    {
                        for (auto It=World->GetPlayerControllerIterator();It;++It)
                        {
                            auto* Identity=It->Get()->GetPlayerState<APryorsPlayerState>();
                            if (!Identity) continue;
                            const bool Split=Arg==TEXT("split") && Identity->GetPlayerName()==TEXT("Ines");
                            Identity->Squad=Arg==TEXT("solo") ? 0 : Split ? 78 : 77;
                            Identity->ForceNetUpdate();
                        }
                    }
                    if (auto* Voice=FindComponentByClass<UPryorsVoiceComponent>())
                    {
                        Voice->ProbeVoice(Verb,Arg);
                        if (Verb==TEXT("voice"))
                            Key(PryorsKeys::Get(EPryorsAction::PushToTalk),Arg!=TEXT("stop"));
                    }
                }
                // Only the local host of the TestZone can assign the synthetic memberships.
                if (Verb==TEXT("chatgroups") && HasAuthority() && IsLocalController())
                {
                    for (auto It=World->GetPlayerControllerIterator();It;++It)
                    {
                        auto* Member=Cast<APryorsPlayerController>(It->Get());
                        auto* Identity=Member ? Member->GetPlayerState<APryorsPlayerState>() : nullptr;
                        if (!Identity) continue;
                        const FString Name=Identity->GetPlayerName();
                        Identity->Squad=Name==TEXT("Bia") ? 0 : 77;
                        Member->Chat->SetVerifiedGuild(Name==TEXT("Vasco") ? FString() : FString(TEXT("TestGuild")));
                        Identity->ForceNetUpdate();
                    }
                }
                // Local TestZone fixture: observe the replicated squad HUD from a remote player.
                if (Verb==TEXT("orbit") && HasAuthority() && IsLocalController() && AdminMode())
                {
                    auto* Host=Cast<APryorsCharacter>(GetPawn());
                    for (auto It=World->GetPlayerControllerIterator();Host && It;++It)
                    {
                        auto* Mate=Cast<APryorsCharacter>(It->Get()->GetPawn());
                        if (!Mate || !Mate->SquadMate(*Host)) continue;
                        const bool First=Mate->GetPlayerState()->GetPlayerName()==TEXT("Vasco");
                        if (Arg==TEXT("vest")) { Mate->SetPlateVest(9,true); Mate->Armor=100; }
                        if (Arg==TEXT("damage")) { Mate->Armor=First ? 0 : 55; if (First) Mate->HP=40; }
                        if (Arg==TEXT("critical") && First) Mate->HP=25;
                        if (Arg==TEXT("down") && First) Mate->Knock();
                        if (Arg==TEXT("both") && !First) Mate->Knock();
                        if (Arg==TEXT("rescue") && First && Mate->Downed())
                        {
                            Mate->TeleportTo(Host->GetActorLocation()+FVector(0,120,0),Mate->GetActorRotation());
                            World->GetAuthGameMode<APryorsGameMode>()->SquadInteract(Host);
                        }
                        Mate->ForceNetUpdate();
                    }
                }
                if (Verb==TEXT("chatsend") && Arg.IsNumeric())
                    Chat->Send(FCString::Atoi(*Arg),TEXT("Channel test"));
                if (Verb==TEXT("chatreport"))
                {
                    FString Received;
                    for (const auto& Line:Chat->Lines) Received+=FString::Printf(TEXT("%d%d,"),Line.Channel,Line.Relation);
                    UE_LOG(LogTemp,Display,TEXT("CHAT_REPORT %s channels=%d%d%d lines=%s"),*Arg,
                        int32(Chat->CanUse(0)),int32(Chat->CanUse(1)),int32(Chat->CanUse(2)),*Received);
                }
                if (Verb==TEXT("chatkey"))
                {
                    const FKey Button{FName(*Arg)};
                    auto& App=FSlateApplication::Get();
                    const FKeyEvent Event(Button,FModifierKeysState(),0,false,0,0);
                    App.ProcessKeyDownEvent(Event);
                    App.ProcessKeyUpEvent(Event);
                }
                if (Verb==TEXT("chattype"))
                    for (TCHAR C:Arg) FSlateApplication::Get().ProcessKeyCharEvent(FCharacterEvent(C,FModifierKeysState(),0,false));
            }
            if (Verb==TEXT("testzone") && Arg==TEXT("reset-bot") && AdminMode() && GS->Block &&
                GS->Block->Shop.bLab && FParse::Param(FCommandLine::Get(),TEXT("DockShopTest")))
            {
                if (auto* Bot=GS->Block->Agents[7].Pawn.Get())
                    World->GetAuthGameMode<APryorsGameMode>()->Eliminate(Bot);
            }
            // Loot corner of the warehouse: stand before the chest of drawers or the cash table, or go back to the entrance.
            if (Verb==TEXT("testzone") && (Arg==TEXT("drawers") || Arg==TEXT("cash") || Arg==TEXT("entrance")) &&
                HasAuthority() && AdminMode() && GS->Block && GS->Block->Shop.bLab && GetPawn() &&
                FParse::Param(FCommandLine::Get(),TEXT("HeistTest")))
            {
                FVector Spot=GS->Block->Spawn(0);
                FRotator Aim=FRotator::ZeroRotator;
                if (Arg!=TEXT("entrance"))
                {
                    FTransform Place=PryorsTestTown::CashTable();
                    // The first chest of the plan is the one in the warehouse. The shops and houses add theirs after it.
                    if (Arg==TEXT("drawers"))
                        for (const auto& Piece:PryorsTestTown::Pieces())
                            if (!Piece.Model) { Place=FTransform(FRotator(0,Piece.Yaw,0),Piece.At); break; }
                    // Offset the pawn so the right shoulder ray hits the drawers, not the gap beside them.
                    const FVector Stand=Arg==TEXT("drawers") ? FVector(135,60,100) : FVector(85,0,100);
                    Spot=FPryorsBlock::Origin+Place.TransformPosition(Stand);
                    Aim=FRotator(-24,Place.Rotator().Yaw+180,0);
                }
                GetPawn()->SetActorLocation(Spot,false,nullptr,ETeleportType::TeleportPhysics);
                SetControlRotation(Aim);
            }
            if (Verb==TEXT("catalog") && GS->Block && GS->Block->Shop.bLab && AdminMode() &&
                FParse::Param(FCommandLine::Get(),TEXT("TestZonePhotos")) && Arg.IsNumeric())
            {
                const int32 Model=FCString::Atoi(*Arg);
                const FVector At=FPryorsBlock::Origin+FVector(-6500,-4100,73);
                auto& Shop=GS->Block->Shop;
                Shop.ClearFleet();
                auto* Car=World->SpawnActor<APryorsCar>(At,FRotator::ZeroRotator);
                if (!Car || !Car->SelectFleetCar(Model)) return;
                Shop.Fleet.Add(Car);
                Car->SetGarageHome(At);
                const auto Size=Car->CollisionExtent();
                const FVector Aim=At+FVector(0,0,Size.Z*.45-35);
                const FRotator Rotation(-13,137,0);
                auto* Camera=World->SpawnActor<ACameraActor>(Aim-Rotation.Vector()*Size.X*4.25,Rotation);
                Camera->GetCameraComponent()->bConstrainAspectRatio=false;
                Camera->GetCameraComponent()->FieldOfView=34;
                SetViewTarget(Camera);
                if (auto* HUD=GetHUD()) HUD->bShowHUD=false;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_CATALOG ready=%d"),Model);
            }
            if (Verb==TEXT("field")) PryorsFieldProbe::Run(*this,Arg);
            if (Verb==TEXT("panels") && GS->Block && HasAuthority() && World->GetNetMode()==NM_Standalone)
            {
                auto* GT=GS->Block->Cars[2].Get();
                const auto Origin=FPryorsBlock::Origin;
                const auto Trace=[&](const FVector& A,const FVector& B,uint8 Expected,APryorsCar* Target)
                {
                    uint8 Kind=0;
                    uint64 Anchor=0;
                    FHitResult Contact;
                    PryorsContact::Resolve(World,Origin+A,Origin+B,FCollisionQueryParams::DefaultQueryParam,Contact,Kind,Anchor);
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_PANELS expected=%d kind=%d hit=%s local=%s"),int(Expected),int(Kind),
                        *GetNameSafe(Contact.GetActor()),*(Contact.ImpactPoint-Origin).ToString());
                    if (!Contact.bBlockingHit || Kind!=Expected || Contact.GetActor()==nullptr) return false;
                    if (!Target) return Contact.GetActor()->ActorHasTag("PryorsBlockScene");
                    if (Contact.GetActor()!=Target) return false;
                    Target->RegisterPulse(Anchor);
                    return true;
                };
                // The actual parked GT in Doca 09. The centre wall must occlude
                // it, and a mullion must win over the shop window behind it.
                const bool Pass=GT && GT->Pits.IsEmpty() &&
                    Trace({-2420,1600,116},{-2420,2020,116},PryorsContact::Glass,nullptr) &&
                    Trace({-2500,1600,116},{-2500,2020,116},PryorsContact::Stone,nullptr) &&
                    Trace({500,303,63},{-2450,303,63},PryorsContact::Stone,nullptr) &&
                    Trace({-1960,303,63},{-2360,303,63},PryorsContact::Metal,GT) &&
                    Trace({-2360,620,65},{-2360,303,65},PryorsContact::Metal,GT) &&
                    Trace({-2382,620,110},{-2382,303,110},PryorsContact::Glass,GT) &&
                    GT->Pits.Num()==3 && GT->Integrity==98 && GT->CriticalCount()==1 && !GT->Crumple && !GT->SideFolds;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_PANELS %s marks=%d"),Pass ? TEXT("PASS") : TEXT("FAIL"),GT ? GT->Pits.Num() : -1);
            }
            if (Verb==TEXT("kit") && FParse::Param(FCommandLine::Get(),TEXT("CalderaTest")))
            {
                if (Arg.StartsWith(TEXT("fall ")) && HasAuthority() && IsLocalController() && GS->Block &&
                    FParse::Param(FCommandLine::Get(),TEXT("PryorsLandingProbe")))
                {
                    auto* Runner=Cast<APryorsCharacter>(GetPawn());
                    if (!Runner || !Runner->GetCharacterMovement()->IsMovingOnGround()) return;
                    // Release from rest. Unreal handles gravity, collision and the landing callback.
                    const float Height=FMath::Clamp(FCString::Atof(*Arg.Mid(5)),0.f,150.f);
                    Runner->GetCharacterMovement()->StopMovementImmediately();
                    Runner->SetActorLocation(Runner->GetActorLocation()+FVector(0,0,Height),true);
                    Runner->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_DROP z=%.1f"),Runner->GetActorLocation().Z);
                    return;
                }
                if (Arg.StartsWith(TEXT("reset")) && HasAuthority())
                {
                    for(TActorIterator<APryorsCloud> It(World);It;++It) It->Destroy();
                    for(TActorIterator<APryorsCharacter> It(World);It;++It)
                    {
                        const auto* User=It->GetPlayerState<APryorsPlayerState>();
                        if (!User || It->IsBot())continue;
                        const bool Host=User->Profile==PryorsCity::Thief;
                        const FVector Base=GS->Block ? FPryorsBlock::Origin+FVector(-2180,0,100) : FVector(14800,0,100);
                        It->StartLife(Base+FVector(Host ? 0 : 675,Host ? 0 : 75,0),FRotator::ZeroRotator);
                        It->ShieldUntil=0;
                        It->Armor=0;
                        if (auto* C=It->GetController()) C->SetControlRotation(FRotator(Host?-9:0,Host?0:180,0));
                    }
                    if (auto* D=GS->Block.Get())
                    {
                        D->bPaused=true;
                        const auto At=FPryorsBlock::Origin+FVector(-1505,0,100);
                        for (int32 I=1;I<=3;++I)
                            if (auto* Bot=D->Agents[I].Pawn.Get())
                            {
                                Bot->StartLife(At+FVector(I==1 ? -90 : I==3 ? 90 : 0,I==2 ? 75 : -85,0),FRotator(0,180,0));
                                Bot->ShieldUntil=0;
                            }
                    }
                }
                // Drop at a measured offset to separate effect range from throw distance.
                if (Arg.StartsWith(TEXT("drop ")) && HasAuthority())
                {
                    auto* Runner=CastChecked<APryorsCharacter>(GetPawn());
                    int32 Type=INDEX_NONE, Distance=0;
                    if (FParse::Value(*Arg,TEXT("type="),Type) && Caldera::IsActive(Type) &&
                        FParse::Value(*Arg,TEXT("cm="),Distance) && Distance>=0 && Distance<=2000)
                    {
                        FActorSpawnParameters Params;
                        Params.Instigator=Runner;
                        const FVector At=Runner->GetActorLocation()+FVector(Distance,0,-70);
                        if (Arg.Contains(TEXT("remote")) && FParse::Param(FCommandLine::Get(),TEXT("CalderaTest")))
                        {
                            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                                if (*It!=Runner && It->IsPlayerControlled() && !It->IsBot())
                                {
                                    Runner=*It;
                                    break;
                                }
                            Params.Instigator=Runner;
                        }
                        if (auto* Cloud=World->SpawnActor<APryorsCloud>(At,FRotator::ZeroRotator,Params))
                            Cloud->Launch(*Runner,uint8(Type),FVector::ZeroVector);
                    }
                }
                if (Arg.StartsWith(TEXT("select ")))
                    CastChecked<APryorsCharacter>(GetPawn())->ServerUtility(uint8(FCString::Atoi(*Arg.Mid(7))));
                if (Arg.StartsWith(TEXT("look"))) SetControlRotation(FRotator(-9,0,0));
                if (Arg.StartsWith(TEXT("back"))) SetControlRotation(FRotator(-10,180,0));
                if (Arg==TEXT("high")) SetControlRotation(FRotator(42,180,0));
                if (Arg.StartsWith(TEXT("angle ")))
                    SetControlRotation(FRotator(FMath::Clamp(FCString::Atof(*Arg.Mid(6)),-85.f,85.f),180,0));
                if (Arg.StartsWith(TEXT("pace ")))
                {
                    Key(EKeys::LeftShift,Arg==TEXT("pace sprint"));
                    Key(EKeys::W,Arg==TEXT("pace sprint") || Arg==TEXT("pace run"));
                }
                if (Arg==TEXT("level")) SetControlRotation(FRotator(0,180,0));
                if (Arg==TEXT("film") && World->GetNetMode()==NM_Client && World->URL.Host==TEXT("127.0.0.1") &&
                    FParse::Param(FCommandLine::Get(),TEXT("GrenadeFilm")))
                {
                    const FString Prefix=ProbePath+TEXT(".");
                    const double Start=FPlatformTime::Seconds();
                    TSharedRef<FTimerHandle> Handle=MakeShared<FTimerHandle>();
                    World->GetTimerManager().SetTimer(*Handle,FTimerDelegate::CreateWeakLambda(this,[this,Handle,Prefix,Start]()
                    {
                        const double T=FPlatformTime::Seconds();
                        if (T-Start>3.6) { GetWorld()->GetTimerManager().ClearTimer(*Handle); return; }
                        if (!FScreenshotRequest::IsScreenshotRequested())
                            FScreenshotRequest::RequestScreenshot(Prefix+FString::Printf(TEXT("%.6f.png"),T),false,false);
                    }),.032f,true);
                }
                if (Arg.StartsWith(TEXT("low"))) SetControlRotation(FRotator(-82,0,0));
                if (Arg.StartsWith(TEXT("flat"))) SetControlRotation(FRotator(0,0,0));
                const FKey Buttons[]={EKeys::U,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven};
                if (Arg.IsNumeric() && FCString::Atoi(*Arg)>=0 && FCString::Atoi(*Arg)<8)
                {
                    const auto K=Buttons[FCString::Atoi(*Arg)];
                    Key(K,true); Key(K,false);
                }
                if (Arg.StartsWith(TEXT("click"))) Key(EKeys::LeftMouseButton,Arg==TEXT("click on"));
                if (Arg.StartsWith(TEXT("mist")) && HasAuthority())
                {
                    auto* Runner=CastChecked<APryorsCharacter>(GetPawn());
                    FActorSpawnParameters Params;
                    Params.Instigator=Runner;
                    auto* Mist=World->SpawnActor<APryorsCloud>(Runner->GetActorLocation()-FVector(0,0,90),FRotator::ZeroRotator,Params);
                    Mist->Launch(*Runner,Caldera::Mist,FVector::ZeroVector);
                    Mist->Origin=Mist->GetActorLocation();
                    Mist->ActiveAt=Mist->Clock();
                }
                if (Arg.StartsWith(TEXT("aim"))) Key(EKeys::RightMouseButton,Arg==TEXT("aim on"));
                if (Arg.StartsWith(TEXT("cancel"))){Key(EKeys::RightMouseButton,true);Key(EKeys::RightMouseButton,false);}
            }
            if (Verb==TEXT("flight") && AdminMode())
            {
                const FKey FlightKey=PryorsKeys::Get(EPryorsAction::Flight);
                Key(FlightKey,true);
                Key(FlightKey,false);
            }
            if (GS->Block && Verb==TEXT("block"))
            {
                auto& Block=*GS->Block;
                if (Arg==TEXT("flight"))
                {
                    const FKey K=PryorsKeys::Get(EPryorsAction::Flight);
                    Key(K,true);
                    Key(K,false);
                }
                else if (auto* Game=World->GetAuthGameMode<APryorsGameMode>())
                {
                    if (Arg==TEXT("F5") || Arg==TEXT("F6")) Block.Reset(*Game,Arg==TEXT("F6"));
                    else if (Arg==TEXT("F7")) Block.Traffic(*Game,true);
                    else if (Arg==TEXT("F8"))
                    {
                        APryorsCharacter* Nearest=nullptr;
                        double Best=MAX_dbl;
                        for (int32 Id : {4,5,1,2})
                            if (auto* Bot=Block.Agents[Id].Pawn.Get(); Bot && !Bot->Out())
                            {
                                const double Distance=FVector::Dist2D(GetPawn()->GetActorLocation(),Bot->GetActorLocation());
                                if (Distance<Best) { Best=Distance; Nearest=Bot; }
                            }
                        if (Nearest) Game->Eliminate(Nearest);
                    }
                    else if (Arg==TEXT("P")) Block.bPaused=!Block.bPaused;
                }
            }
            if (GS->Block && Verb==TEXT("shop") && FParse::Param(FCommandLine::Get(),TEXT("DockShopTest")))
            {
                const auto Tap=[&](FKey K){Key(K,true); Key(K,false);};
                if (Arg.StartsWith(TEXT("click ")))
                {
                    if (auto* View=World->GetGameViewport()->GetGameViewport())
                    {
                        const int32 Id=FCString::Atoi(*Arg.Mid(6));
                        const FIntPoint Size=View->GetSizeXY();
                        const FGeometry Geo=View->GetCachedGeometry();
                        const FVector2D Offset=PryorsStore::CardCentre(Id)-FVector2D(640,360);
                        const FVector2D Pt=FVector2D(Size)*.5+Offset*FMath::Min(Size.X/1280.,Size.Y/720.);
                        const auto Pos=Geo.LocalToAbsolute(Pt*Geo.GetLocalSize()/FVector2D(Size));
                        const TSet<FKey> Buttons;
                        View->OnMouseMove(Geo,FPointerEvent(0,Pos,Pos,Buttons,EKeys::Invalid,0,FModifierKeysState()));
                        Tap(EKeys::LeftMouseButton);
                    }
                }
                else if (Arg.StartsWith(TEXT("strafe"))) Key(EKeys::D,Arg==TEXT("strafe on"));
                else if (Arg.StartsWith(TEXT("fire"))) Key(EKeys::LeftMouseButton,Arg==TEXT("fire on"));
                else if (Arg==TEXT("cars") || Arg==TEXT("equipment"))
                {
                    auto& Shop=GS->Block->Shop;
                    using ViewType=FPryorsBlockShop::EView;
                    const auto Next=Arg==TEXT("cars") ? ViewType::Cars : ViewType::Shop;
                    Shop.SetView(*this,Shop.View==Next ? ViewType::Closed : Next);
                }
                else if (Arg==TEXT("kiosk") && HasAuthority() && AdminMode() && GS->Block->Shop.bLab && GetPawn())
                {
                    GetPawn()->SetActorLocation(FPryorsBlock::Origin+FPryorsBlockShop::CarDesk+FVector(-205,-70,100),
                        false,nullptr,ETeleportType::TeleportPhysics);
                    SetControlRotation(FRotator(-16,0,0));
                }
                else if (Arg==TEXT("targets")) GS->Block->GoToTargets(*this);
                else if (Arg==TEXT("restart") || Arg==TEXT("clear"))
                {
                    auto& Panel=AdminMenu();
                    Panel.SetOpen(*this,true);
                    Panel.Tab=FPryorsAdminMenu::Testing;
                    Panel.Filter();
                    const int32 Action=Arg==TEXT("restart") ? 3 : 4;
                    Panel.Row=Panel.Visible.IndexOfByPredicate([&](int32 Id){return Panel.Items[Id].Kind==FPryorsAdminMenu::TestAction && Panel.Items[Id].Index==Action;});
                    if (Panel.Row!=INDEX_NONE) Panel.Input(*this,EKeys::Enter);
                }
                else if (Arg.StartsWith(TEXT("key "))) Tap(FKey(FName(*Arg.Mid(4))));
            }
            if (Verb==TEXT("tap"))
            {
                const FKey K=Arg.StartsWith(TEXT("report")) ? EKeys::C :
                    Arg.StartsWith(TEXT("enter")) ? EKeys::Enter : Arg.StartsWith(TEXT("down")) ? EKeys::Down :
                    Arg.StartsWith(TEXT("bag")) ? PryorsKeys::Get(EPryorsAction::Inventory) :
                    Arg.StartsWith(TEXT("store")) ? EKeys::BackSpace : Arg.StartsWith(TEXT("tab")) ? EKeys::Tab :
                    Arg.StartsWith(TEXT("drop")) ? EKeys::G : Arg.StartsWith(TEXT("close")) ? EKeys::Escape :
                    Arg.StartsWith(TEXT("left")) ? EKeys::Left : Arg.StartsWith(TEXT("right")) ? EKeys::Right :
                    Arg.StartsWith(TEXT("up")) ? EKeys::Up : Arg.StartsWith(TEXT("home")) ? EKeys::Home : EKeys::E;
                Key(K,true);
                Key(K,false);
            }
            if (HasAuthority() && Verb==TEXT("pursuit") && FParse::Param(FCommandLine::Get(),TEXT("PryorsWantedTest")))
            {
                APryorsCharacter *ThiefPawn=nullptr,*CivilPawn=nullptr,*OfficerPawn=nullptr;
                for (TActorIterator<APryorsCharacter> It(World);It;++It)
                    if (const auto* TestRole=It->GetPlayerState<APryorsPlayerState>(); TestRole && !It->IsBot())
                    {
                        if (It->ActorHasTag(TEXT("CustodyHelper"))) { CivilPawn=*It; continue; }
                        if (TestRole->Profile==PryorsCity::Civil) CivilPawn=*It;
                        if (TestRole->Profile==PryorsCity::Police) OfficerPawn=*It;
                        if (TestRole->Profile==PryorsCity::Thief) ThiefPawn=*It;
                    }
                if (ThiefPawn && OfficerPawn && CivilPawn)
                {
                    auto* Suspect=ThiefPawn->GetPlayerState<APryorsPlayerState>();
#include "PoliceCustody.inl"
                    const FVector Hit[]={CivilPawn->GetActorLocation()};
                    if (Arg==TEXT("damage"))
                    {
                        CivilPawn->ShieldUntil=0;
                        CivilPawn->Armor=CivilPawn->TemporaryHP=0;
                        CivilPawn->HP=100;
                        OfficerPawn->HitRunner(CivilPawn,Hit,0);
                        CivilPawn->UtilityDamage(25,OfficerPawn,Hit[0]);
                        const int Protected=CivilPawn->HP;
                        ThiefPawn->HitRunner(CivilPawn,Hit,0);
                        const int AfterShot=CivilPawn->HP;
                        CivilPawn->UtilityDamage(500,ThiefPawn,Hit[0]);
                        const bool Knock=CivilPawn->Downed() && !Suspect->IsWanted();
                        if (Knock) CivilPawn->StandUp(100);
                        UE_LOG(LogTemp,Display,TEXT("PRYORS_PURSUIT protected=%d hit=%d knock=%d revived=%d"),
                            Protected,int32(AfterShot<100),int32(Knock),int32(!CivilPawn->Downed() && !Suspect->IsWanted()));
                    }
                    if (Arg==TEXT("kill"))
                    {
                        CivilPawn->ShieldUntil=0;
                        for (int I=0;I<2;++I) CivilPawn->UtilityDamage(500,ThiefPawn,Hit[0]);
                    }
                    if (Arg==TEXT("npc")) Suspect->AddCivilianKill(true);
                    if (Arg==TEXT("arrest")) World->GetAuthGameMode<APryorsGameMode>()->ClearJob(ThiefPawn,true);
                    if (Arg==TEXT("death")) World->GetAuthGameMode<APryorsGameMode>()->Eliminate(ThiefPawn);
                }
            }
            if (HasAuthority() && Verb==TEXT("place"))
            {
                // Spots are authored once. Each city turns them with its shop or quay.
                const FTransform Shop=PryorsMaps::Shop(World,0),Quay=PryorsMaps::Quay(World,0);
                const auto Put=[](APryorsCharacter& Who,const FTransform& At,const FVector& Spot)
                {
                    Who.StartLife(At.TransformPosition(Spot),At.Rotator());
                };
                for (TActorIterator<APryorsCharacter> It(World);It;++It)
                {
                    const auto* Member=It->GetPlayerState<APryorsPlayerState>();
                    if (!Member || It->Out()) continue;
                    if (Member->Profile==PryorsCity::Thief)
                    {
                        if (Arg==TEXT("wanted")) It->GetPlayerState<APryorsPlayerState>()->AddCivilianKill(false);
                        if (Arg.StartsWith(TEXT("card"))) It->StartLife({-1300,410,300},FRotator::ZeroRotator);
                        if (Arg.StartsWith(TEXT("safe"))) It->StartLife({880,0,300},FRotator::ZeroRotator);
                        if (Arg.StartsWith(TEXT("quay"))) Put(**It,Quay,{14600,0,100});
                        if (Arg.StartsWith(TEXT("deck"))) It->StartLife(GS->Pier,FRotator::ZeroRotator);
                        if (Arg.StartsWith(TEXT("market"))) Put(**It,Shop,PryorsCity::Market-FVector(145,0,-12));
                        if (Arg.StartsWith(TEXT("silk"))) It->StartLife(PryorsCity::Raids[0]-FVector(145,0,-12),FRotator::ZeroRotator);
                        if (Arg.StartsWith(TEXT("watch"))) It->StartLife(PryorsCity::Raids[1]-FVector(145,0,-12),FRotator::ZeroRotator);
                        if (Arg.StartsWith(TEXT("exchange"))) Put(**It,Quay,PryorsCity::Exchange);
                        if (Arg.StartsWith(TEXT("platekit ")) && FParse::Param(FCommandLine::Get(),TEXT("PryorsPlateWatch")))
                        {
                            using namespace PryorsTrade;
                            auto* User=Cast<APryorsPlayerController>(It->GetController());
                            int32 VestId=0,Stock=0;
                            if (!User || !User->FieldReady() || User->Applying ||
                                !FParse::Value(*Arg,TEXT("vest="),VestId) || !PryorsRules::VestPlates(VestId) ||
                                !FParse::Value(*Arg,TEXT("stock="),Stock) || Stock<1 || Stock>Stack(Plate)) continue;
                            User->Wallet.Owned|=(1<<Duffel4)|(1<<VestId);
                            User->Wallet.Pack=Duffel4;
                            User->Wallet.Carry=Unit(Plate)*Stock;
                            User->UpdateMarketVest(**It,uint8(VestId),true);
                            int32 InitialArmor=0;
                            if (FParse::Param(FCommandLine::Get(),TEXT("PryorsPlateDeadline")) &&
                                FParse::Value(*Arg,TEXT("initial="),InitialArmor) && InitialArmor>0 && InitialArmor<100)
                            {
                                PryorsPlateDeadline::Arm(**It,InitialArmor,Arg.Contains(TEXT("hitfirst")));
                                if (Arg.Contains(TEXT("burst")))
                                    if (auto* SourcePawn=Cast<APryorsCharacter>(GetPawn()))
                                        PryorsPlateDeadline::ArmBurst(**It,*SourcePawn,
                                            Arg.Contains(TEXT("middle")) ? 1. : Arg.Contains(TEXT("crossing")) ? .105 : 0.);
                            }
                            User->SyncFieldPack(**It);
                            for (auto& Entry:User->FieldPack)
                            {
                                if (Entry.Kind!=Plate || !Entry.bPersonal) continue;
                                User->FieldShortcuts[2]=Entry.Id;
                                Entry.Cell=PryorsFieldGrid::HotbarCell;
                                break;
                            }
                            User->ForceNetUpdate();
                        }
                        if (Arg==TEXT("platehit") && FParse::Param(FCommandLine::Get(),TEXT("TradeTest")))
                        {
                            It->Armor=FMath::Max(0,It->Armor-20);
                            It->ForceNetUpdate();
                        }
                        // Real server damage: "hurt25" goes through protection, health and elimination.
                        if (Arg.StartsWith(TEXT("hurt")) && FParse::Param(FCommandLine::Get(),TEXT("TradeTest")))
                            It->UtilityDamage(FCString::Atoi(*Arg.Mid(4)),nullptr,It->GetActorLocation()+FVector(100,0,0));
                        if (Arg.StartsWith(TEXT("fall"))) World->GetAuthGameMode<APryorsGameMode>()->Eliminate(*It);
                    }
                    if (Member->Profile==PryorsCity::Police && Arg.StartsWith(TEXT("arrest")))
                        It->StartLife({-1300,255,300},FRotator(0,90,0));
                    if (Member->Profile==PryorsCity::Civil)
                    {
                        if (Arg.StartsWith(TEXT("observer")) && FParse::Param(FCommandLine::Get(),TEXT("TradeTest")))
                        {
                            Put(**It,Shop,PryorsCity::Market-FVector(340,45,-8));
                            if (auto* Observer=It->GetController()) Observer->SetControlRotation(FRotator(-10,Shop.Rotator().Yaw+12,0));
                        }
                        if (Arg.StartsWith(TEXT("quay")) && FParse::Param(FCommandLine::Get(),TEXT("TradeTest")))
                        {
                            // Face the thief placed by the same command, to see the plate reach the vest.
                            It->StartLife(Quay.TransformPosition({14790,110,100}),FRotator(0,Quay.Rotator().Yaw+210,0));
                            if (auto* Observer=It->GetController()) Observer->ClientSetRotation(FRotator(-8,Quay.Rotator().Yaw+210,0));
                        }
                        if (Arg.StartsWith(TEXT("front")) && FParse::Param(FCommandLine::Get(),TEXT("TradeTest")))
                        {
                            // Stand where the thief's body is facing, whatever the camera does.
                            for (TActorIterator<APryorsCharacter> Other(World);Other;++Other)
                            {
                                const auto* Suspect=Other->GetPlayerState<APryorsPlayerState>();
                                if (!Suspect || Other->IsBot() || Suspect->Profile!=PryorsCity::Thief) continue;
                                const FVector Front=Other->GetMesh()->GetRightVector().GetSafeNormal2D();
                                const FRotator Facing(0,(-Front).Rotation().Yaw,0);
                                It->StartLife(Other->GetActorLocation()+Front*150.+FRotationMatrix(Facing).GetUnitAxis(EAxis::Y)*-45.,Facing);
                                if (auto* Observer=It->GetController()) Observer->ClientSetRotation(FRotator(-6,Facing.Yaw+8,0));
                            }
                        }
                        if (Arg.StartsWith(TEXT("job"))) It->StartLife({-1020,-430,300},FRotator::ZeroRotator);
                        if (Arg.StartsWith(TEXT("depot"))) It->StartLife({14980,-600,100},FRotator::ZeroRotator);
                    }
                }
            }
            if (Verb==TEXT("fleetview"))
            {
                for (TActorIterator<APryorsCar> It(World);It;++It)
                    if (It->GetOwner()==this)
                    {
                        const FVector Aim=It->GetActorLocation()+FVector(0,0,10);
                        SetControlRotation((Aim-GetPawn()->GetPawnViewLocation()).Rotation());
                        UE_LOG(LogTemp,Display,TEXT("PRYORS_FLEET_VIEW car=%s"),It->FleetName());
                    }
            }
            if (Verb==TEXT("fleetclick"))
            {
                const auto* ClickRunner=CastChecked<APryorsCharacter>(GetPawn());
                UE_LOG(LogTemp,Display,TEXT("PRYORS_FLEET_CLICK %s ammo=%d view=%s elapsed=%d"),
                    *Arg,ClickRunner->Ammo(),*GetControlRotation().ToString(),GS->Elapsed());
                FHitResult Contact;
                uint8 Kind=0;
                uint64 Anchor=0;
                const auto Eye=ClickRunner->GetPawnViewLocation();
                PryorsContact::Resolve(World,Eye,Eye+GetControlRotation().Vector()*4500.,
                    FCollisionQueryParams(SCENE_QUERY_STAT(FleetView),false,ClickRunner),Contact,Kind,Anchor);
                UE_LOG(LogTemp,Display,TEXT("PRYORS_FLEET_RAY eye=%s hit=%s"),*Eye.ToString(),*GetNameSafe(Contact.GetActor()));
                Key(EKeys::LeftMouseButton,Arg==TEXT("on"));
            }
            if (Verb==TEXT("fleetmarks"))
            {
                for (TActorIterator<APryorsCar> It(World);It;++It)
                {
                    if (It->Pits.IsEmpty()) continue;
                    FVector Point,Normal;
                    bool Glass=false;
                    if (It->ReadPit(It->Pits[0],Point,Normal,Glass))
                        UE_LOG(LogTemp,Display,TEXT("PRYORS_FLEET_MARK car=%s anchor=%llu"),
                            It->FleetName(),static_cast<unsigned long long>(It->Pits[0]));
                }
            }
            if (Verb==TEXT("fleet"))
            {
                const auto* Runner=CastChecked<APryorsCharacter>(GetPawn());
                const auto* Car=Runner->Ride.Get();
                const bool Own=Car && Car->GetOwner()==this;
                const auto Location=Car ? Car->GetActorLocation() : FVector::ZeroVector;
                UE_LOG(LogTemp,Display,TEXT("PRYORS_FLEET_RIDE mark=%s own=%d driver=%d speed=%.0f x=%.0f y=%.0f car=%s"),
                    *Arg,int32(Own),int32(Car && Car->Driver==Runner),Car ? Car->Speed : 0.f,
                    Location.X,Location.Y,Car ? Car->FleetName() : TEXT("none"));
            }
            // The respawn camera follows the randomly selected Bay entry.
            if (Verb==TEXT("face") && Arg==TEXT("quay"))
                SetControlRotation((GS->Pier-GetPawn()->GetActorLocation()).Rotation());
            if (Verb==TEXT("walk")) Key(EKeys::W,Arg==TEXT("on"));
        }
        if (Verb==TEXT("use")) Key(EKeys::E,Arg==TEXT("on"));
        if (Verb==TEXT("car")) Key(PryorsKeys::Get(EPryorsAction::Car),Arg==TEXT("on"));
        if (Verb==TEXT("tab")) Key(EKeys::Tab,Arg==TEXT("on"));
        if (Verb==TEXT("map") && MapOpen()!=(Arg==TEXT("on"))) { Key(EKeys::M,true); Key(EKeys::M,false); }
        if (Verb==TEXT("haze") && FParse::Param(FCommandLine::Get(),TEXT("PryorsHUDProbe")))
        {
            const auto Tap=[&](FKey K){ Key(K,true); Key(K,false); };
            // Outline 01 reference, oldest first, local to the HUD capture probe.
            if (Arg==TEXT("killfeed"))
            {
                const double Now=World->GetTimeSeconds();
                GS->Kills={
                    {TEXT("Pardal"),TEXT("Lince"),{},TEXT("RAI"),TEXT("FAR"),{},0x586,0x212,-1,0,1,0,false,false,false,false,5,Now-.6},
                    {TEXT("Sal"),TEXT("Bruma"),TEXT("Duarte"),TEXT("FOZ"),TEXT("ANC"),TEXT("LOT"),0x465,0x104,0x371,2,0,1,false,false,true,true,3,Now-.4},
                    {TEXT("Vilar"),TEXT("Jota"),{},TEXT("GVT"),TEXT("RAI"),{},0x123,0x586,-1,1,0,0,true,true,false,false,2,Now-.2},
                    {TEXT("Mar\u00e9Alta"),TEXT("Castro"),TEXT("Norte"),TEXT("FAR"),TEXT("LOT"),TEXT("ANC"),0x212,0x371,0x104,0,1,2,true,false,false,false,0,Now}};
            }
            if (Arg==TEXT("testzone") && AdminMode() && GS->Block && GS->Block->Shop.bLab)
            {
                auto* Runner=CastChecked<APryorsCharacter>(GetPawn());
                EquipTestZoneItem(*Runner,1);
                EquipTestZoneItem(*Runner,0);
            }
            // The hotbar effects zone: a cocaine boost part spent, the respawn shield and the wanted mark.
            if (Arg==TEXT("most") && HasAuthority())
                for (int I=0;I<3;++I) PS->AddCivilianKill(true);
            if (Arg==TEXT("effects"))
            {
                auto* Runner=CastChecked<APryorsCharacter>(GetPawn());
                const double Now=GS->GetServerWorldTimeSeconds();
                CocaineUntil=Now+6.4;
                CocaineReady=Now+26;
                Runner->ShieldUntil=Runner->Clock()+60;
                if (auto* State=GetPlayerState<APryorsPlayerState>()) State->AddCivilianKill(false);
            }
            if (Arg==TEXT("fire")) Tap(PryorsKeys::Get(EPryorsAction::Fire));
            if (Arg==TEXT("reload")) Tap(PryorsKeys::Get(EPryorsAction::Reload));
            if (Arg.StartsWith(TEXT("aim"))) Tap(EKeys::MiddleMouseButton);
            if (Arg==TEXT("look left")) SetControlRotation(FRotator(-25,-60,0));
            if (Arg==TEXT("look right")) SetControlRotation(FRotator(-15,120,0));
            if (Arg.StartsWith(TEXT("side"))) Tap(EKeys::ThumbMouseButton);
            if (Arg.StartsWith(TEXT("key"))) Tap(EKeys::Y);
            if (Arg.StartsWith(TEXT("swap"))) Tap(EKeys::Q);
            if (Arg.StartsWith(TEXT("design"))) Tap(EKeys::Three);
            if (Arg.StartsWith(TEXT("gear"))) Tap(EKeys::U);
            if (Arg.StartsWith(TEXT("clear"))) Tap(EKeys::Escape);
            if (Arg.StartsWith(TEXT("point")) && MapOpen())
            {
                if (auto* View=World->GetGameViewport()->GetGameViewport())
                {
                    const FIntPoint Size=View->GetSizeXY();
                    const FPryorsChart Chart(Size.X,Size.Y,GS->Block.IsValid(),GS->bCity,GS->Block && GS->Block->Shop.bLab,GetWorld());
                    const FGeometry Geo=View->GetCachedGeometry();
                    const FVector2D Local=Chart.Bay && PryorsMaps::IsTwin(World) ?
                        PryorsPaperMap::Probe(Size.X,Size.Y,Arg.Contains(TEXT("west"))?.3:.56,.4) :
                        FVector2D(Chart.L+Chart.W*(Arg.Contains(TEXT("west"))?.3:.56),
                        Chart.T+Chart.H*.40)*Chart.Scale;
                    const FVector2D Pos=Geo.LocalToAbsolute(Local*Geo.GetLocalSize()/FVector2D(Size));
                    const TSet<FKey> Buttons;
                    View->OnMouseMove(Geo,FPointerEvent(0,Pos,Pos,Buttons,EKeys::Invalid,0,FModifierKeysState()));
                    Tap(Arg.Contains(TEXT("mouse")) ? PryorsKeys::Get(EPryorsAction::Ping) : EKeys::LeftMouseButton);
                }
            }
        }
        // Local crosshair for captures: "crosshair 3" is a preset, "crosshair PRY..." a shared code.
        if (Verb==TEXT("crosshair"))
        {
            PryorsCrosshair::FStyle Style;
            const bool bCode=PryorsCrosshair::FStyle::Decode(Arg,Style);
            const int32 Index=FCString::Atoi(*Arg);
            if (!bCode && Arg.IsNumeric() && PryorsCrosshair::Presets().IsValidIndex(Index)) Style=PryorsCrosshair::Presets()[Index].Style;
            PryorsCrosshair::Set(Style,false);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_CROSSHAIR code=%s"),*PryorsCrosshair::Current().Encode());
        }
        if (World->GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("PryorsHUDProbe")))
        {
            if (Verb==TEXT("corner") && GetPawn())
            {
                GetPawn()->SetActorLocation(FVector(-4310,Arg==TEXT("blocked") ? 35486 : 35555,103),
                    false,nullptr,ETeleportType::TeleportPhysics);
                SetControlRotation(FRotator::ZeroRotator);
            }
            if (Verb==TEXT("burst")) Key(EKeys::LeftMouseButton,Arg==TEXT("on"));
            if (Verb==TEXT("step"))
            {
                Key(EKeys::A,Arg==TEXT("left"));
                Key(EKeys::D,Arg==TEXT("right"));
            }
        }
        if (Verb==TEXT("sight")) Key(EKeys::RightMouseButton,Arg==TEXT("on"));
        if (Verb==TEXT("run")) Key(EKeys::W,Arg==TEXT("on"));
        if (Verb==TEXT("settings")) { Key(EKeys::Escape,true); Key(EKeys::Escape,false); }
        if (Verb==TEXT("hudclick") && SettingsOpen() && FParse::Param(FCommandLine::Get(),TEXT("PryorsHUDProbe")))
        {
            // Drive the real hit regions in the offscreen viewport without moving the system cursor.
            if (auto* View=World->GetGameViewport()->GetGameViewport())
            {
                using namespace PryorsSettingsPanel;
                const FIntPoint Size=View->GetSizeXY();
                const bool bDrag=Arg==TEXT("drag"),bVolume=bDrag || Arg==TEXT("volume");
                if (bVolume) SettingsPanel.Select(EPage::Audio);
                const auto Track=[this](float Fraction){ return PryorsSettingsPlane::ToMatch(FVector2D(PryorsSettingsPlane::TrackLeft+PryorsSettingsPlane::TrackWide*Fraction,SettingsPanel.RowY(0))); };
                const int32 Ping=int32(EPryorsAction::Ping);
                const FVector2D Menu=bVolume ? Track(bDrag ? .7f : .95f) :
                    Arg==TEXT("ping") ? PryorsSettingsPlane::ToMatch(SettingsPanel.KeyArea(Ping,false).GetCenter()) :
                    PryorsSettingsPlane::ToMatch(SectionArea(Arg==TEXT("controls") ? EPage::Keys : Arg==TEXT("crosshair") ? EPage::Crosshair : EPage::General).GetCenter());
                const double Scale=FMath::Min(Size.X/1280.,Size.Y/720.);
                const FGeometry Geo=View->GetCachedGeometry();
                const auto Move=[&](FVector2D Target)
                {
                    const FVector2D Local=(Target-FVector2D(640,360))*Scale+FVector2D(Size)*.5;
                    const FVector2D Pos=Geo.LocalToAbsolute(Local*Geo.GetLocalSize()/FVector2D(Size));
                    const TSet<FKey> Buttons;
                    View->OnMouseMove(Geo,FPointerEvent(0,Pos,Pos,Buttons,EKeys::Invalid,0,FModifierKeysState()));
                };
                Move(Menu);
                Key(EKeys::LeftMouseButton,true);
                if (bDrag)
                {
                    Move(Track(.3f));
                    FVector2D Mouse;
                    if (SettingsMouse(Mouse)) SettingsPoint(Mouse,false);
                }
                Key(EKeys::LeftMouseButton,false);
                UE_LOG(LogTemp,Display,TEXT("PRYORS_CLICK action=%s controls=%d volume=%d"),*Arg,
                    int32(ControlsOpen()),CastChecked<APryorsCharacter>(GetPawn())->MasterVolume);
            }
        }
        // Any key by name, and the pointer in the 1280 by 720 units of the menus.
        if (Verb==TEXT("press")) { const FKey K(FName(*Arg.Left(Arg.Find(TEXT(" "))==INDEX_NONE ? Arg.Len() : Arg.Find(TEXT(" "))))); Key(K,true); Key(K,false); }
        if (Verb==TEXT("hover") || Verb==TEXT("press2d"))
            if (auto* View=World->GetGameViewport()->GetGameViewport())
            {
                FString AtX,AtY;
                Arg.Split(TEXT(" "),&AtX,&AtY);
                const FIntPoint Size=View->GetSizeXY();
                const FGeometry Geo=View->GetCachedGeometry();
                const FVector2D Pt=FVector2D(Size)*.5+FVector2D(FCString::Atof(*AtX)-640,FCString::Atof(*AtY)-360)*FMath::Min(Size.X/1280.,Size.Y/720.);
                const auto Pos=Geo.LocalToAbsolute(Pt*Geo.GetLocalSize()/FVector2D(Size));
                const TSet<FKey> Buttons;
                View->OnMouseMove(Geo,FPointerEvent(0,Pos,Pos,Buttons,EKeys::Invalid,0,FModifierKeysState()));
                if (Verb==TEXT("press2d")) { Key(EKeys::LeftMouseButton,true); Key(EKeys::LeftMouseButton,false); }
            }
        if (Verb==TEXT("practice")) Key(EKeys::P,Arg==TEXT("on"));
        if (Verb==TEXT("shot")) FScreenshotRequest::RequestScreenshot(ProbePath+TEXT(".png"),false,false);
        // With the Slate panels, which "shot" leaves out.
        if (Verb==TEXT("shotui")) FScreenshotRequest::RequestScreenshot(ProbePath+TEXT(".png"),true,false);
        if (Verb==TEXT("photos") && Admin)
            for (const auto& Item:Admin->Items)
                UE_LOG(LogTemp,Display,TEXT("PRYORS_PHOTO item %d %s %s"),int32(Item.Category),*FPryorsAdminMenu::PhotoKey(Item),*Item.Name);
        if (Verb==TEXT("quit")) ConsoleCommand(TEXT("quit"));
        if (Verb==TEXT("arcpass") && HasAuthority() && GS->Block && GS->Block->Shop.bLab &&
            FParse::Param(FCommandLine::Get(),TEXT("PryorsArcProbe")) && (Arg==TEXT("7") || Arg==TEXT("8")))
        {
            const FVector Lane=FPryorsBlock::Origin+FVector(0,8175,0);
            auto* Driver=CastChecked<APryorsCharacter>(GetPawn());
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                if (*It!=Driver && !It->IsBot() && It->GetPlayerState())
                    It->StartLife(Lane+FVector(0,420,105),FRotator(0,180,0));
            const FVector At=Lane+FVector(-5800,155,73);
            if (auto* Vehicle=World->SpawnActor<APryorsCar>(At,FRotator::ZeroRotator))
            {
                if (!Vehicle->SelectFleetCar(FCString::Atoi(*Arg))) return;
                Driver->StartLife(At+FVector(0,Vehicle->IsMotorcycle() ? -95 : -155,32),FRotator::ZeroRotator);
                SetControlRotation(FRotator::ZeroRotator);
                Driver->UseCar();
            }
        }
        if (Verb==TEXT("join") && Arg.IsNumeric())
            ClientTravel(TEXT("127.0.0.1:")+Arg,TRAVEL_Absolute);
        if (auto* Mode=World->GetAuthGameMode<APryorsGameMode>(); Mode && GS->Block && Arg.IsNumeric())
            for (APlayerState* Member : GS->PlayerArray)
            {
                if (!Member || Member->IsABot() || Member->GetPlayerId()!=FCString::Atoi(*Arg)) continue;
                auto* Runner=Cast<APryorsCharacter>(Member->GetPawn());
                if (!Runner) continue;
                if (Verb==TEXT("out")) Mode->Eliminate(Runner);
                if (Verb==TEXT("pickup") && !GS->Courier)
                {
                    GS->bLocked=false;
                    GS->Bag=Runner->GetActorLocation();
                    Mode->Interact(Runner,GS->Revision,false,GS);
                }
                const bool bArcBike=Verb==TEXT("arcbike") && FParse::Param(FCommandLine::Get(),TEXT("PryorsArcProbe"));
                if (Verb==TEXT("drive") || bArcBike)
                {
                    const FVector At=FPryorsBlock::Origin+FVector(-3500,-1800,73);
                    if (auto* Car=World->SpawnActor<APryorsCar>(At,FRotator::ZeroRotator))
                    {
                        if (bArcBike && !Car->SelectFleetCar(8)) return;
                        Runner->StartLife(At+FVector(0,bArcBike ? 95 : 155,27),FRotator::ZeroRotator);
                        Runner->UseCar();
                    }
                }
            }
    }

    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsHUDProbe")))
    {
        const auto* Runner=CastChecked<APryorsCharacter>(GetPawn());
        const auto Marks=PryorsPings::Active(*Runner);
        const FVector At=Marks.Num() ? Marks[0].Point : FVector::ZeroVector;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_HUD map=%d tab=%d settings=%d count=%d own=%d xy=%.0f,%.0f ammo=%d design=%d bind=%d city=%d yaw=%.0f"),
            int32(MapOpen()),int32(IsInputKeyDown(EKeys::Tab)),int32(SettingsOpen()),Marks.Num(),
            int32(Marks.Num() && Marks[0].bOwn),At.X,At.Y,Runner->Ammo(),Runner->DesignIndex(),int32(PryorsKeys::Get(EPryorsAction::Ping)==EKeys::ThumbMouseButton),int32(GS->bCity),FRotator::NormalizeAxis(GetControlRotation().Yaw));
    }
    if (GS->bCity)
    {
        const auto* P=CastChecked<APryorsCharacter>(GetPawn());
        if (FParse::Param(FCommandLine::Get(),TEXT("CalderaTest")))
        {
            int32 Mask=0,InAir=0,Cut=0,Blast=0;
            double MistAge=-1;
            FVector Point=FVector::ZeroVector;
            const double Now=P->Clock();
            for(TActorIterator<APryorsCloud> It(World);It;++It)
            {
                if (It->ActiveAt<0) {++InAir;continue;}
                Point=It->Origin;
                Mask|=1<<It->Kind;
                if (It->Kind==Caldera::Mist) MistAge=It->Clock()-It->ActiveAt;
                if (It->ShotAt>0)Cut++;
                if (It->BlastAt>0)Blast++;
            }
            const FVector Eye=P->GetPawnViewLocation();
            FString Detail=FString::Printf(TEXT(" mist=%.2f remaining=%.2f"),MistAge,FMath::Max(0.,P->BlindUntil-Now));
            if (const auto* D=GS->Block.Get())
                for (int32 I=1;I<=3;++I)
                    if (const auto* Bot=D->Agents[I].Pawn.Get())
                        Detail+=FString::Printf(TEXT(" n%d=%d/%d/%d/%d/%d"),I,Bot->HP,int(Bot->Out()),int(Bot->BlindUntil>Now),
                            int(Bot->LuredUntil>Now),int(Caldera::CanSee(*Bot,P->GetActorLocation())));
            UE_LOG(LogTemp,Display,TEXT("KIT slot=%d hp=%d out=%d blind=%d gas=%d fire=%d cloud=%d air=%d cut=%d blast=%d fog=%d x=%.0f y=%.0f z=%.0f yaw=%.0f pitch=%.0f%s"),
                int(P->Utility),P->HP,int(P->Out()),int(P->BlindUntil>Now),int(P->GasUntil>Now),int(P->BurnUntil>Now),Mask,InAir,Cut,Blast,
                int(Caldera::Obscured(World,Eye,Eye)),Point.X,Point.Y,Point.Z,GetControlRotation().Yaw,GetControlRotation().Pitch,*Detail);
        }
        if (const auto* D=GS->Block.Get())
        {
            if (FParse::Param(FCommandLine::Get(),TEXT("DockShopTest")))
            {
                const auto& S=D->Shop;
                const FVector Local=P->GetActorLocation()-D->Origin;
                FString Order;
                for (int32 Id:S.Slots) Order+=FString::FromInt(Id);
                UE_LOG(LogTemp,Display,TEXT("PRYORS_SHOP view=%d near=%d slots=%d order=[%s] selected=%d design=%d empty=%d ammo=%d cursor=%d pos=%.0f,%.0f"),
                    int32(S.View),int32(S.Near(*P)),S.Slots.Num(),*Order,S.Selected,P->DesignIndex(),
                    int32(S.EmptyHands(*P)),P->Ammo(),int32(bShowMouseCursor),Local.X,Local.Y);
            }
            FString Positions;
            int32 Vests=0;
            for (const auto& Agent:D->Agents)
                if (auto* Bot=Agent.Pawn.Get())
                {
                    Vests+=int32(Bot->Plates()>0 && Bot->Armor==PryorsRules::PlateCapacity(Bot->PlateVest));
                    const auto Delta=Bot->GetActorLocation()-D->Origin;
                    Positions+=FString::Printf(TEXT(" [%.0f,%.0f,%.0f:%d]"),Delta.X,Delta.Y,Delta.Z,int32(Bot->Out()));
                }
            UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK_STATE job=%d ride=%d paused=%d crashes=%d falls=%d reports=%d arrests=%d deliveries=%d hauls=%d tab=%d vests=%d bots=%s"),
                int32(PS->Profile),int32(!!P->Ride),int32(D->bPaused),D->Crashes,D->Falls,D->Reports,
                D->Arrests,D->Deliveries,D->Hauls,int32(IsInputKeyDown(EKeys::Tab)),Vests,*Positions);
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("TradeTest")))
        {
            int32 Boxes=0,Seen=0;
            if (FParse::Param(FCommandLine::Get(),TEXT("PryorsPlateWatch")))
                UE_LOG(LogTemp,Display,TEXT("PLATE_STATE vest=%d armor=%d segments=%d stock=%d applying=%d down=%d"),
                    int32(P->PlateVest),int32(P->Armor),P->Plates(),PryorsFieldGrid::Units(FieldPack,PryorsTrade::Plate),
                    int32(P->Consuming),int32(P->Downed()));
            for (TActorIterator<APryorsConsignment> It(World);It;++It) ++Boxes;
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                if (auto* Member=It->GetPlayerState<APryorsPlayerState>(); Member && Member->Profile==PryorsCity::Thief)
                    Seen=Member->MarketPack;
            const int32 MeshCount=P->GetComponentsByTag(UStaticMeshComponent::StaticClass(),TEXT("PryorsWearPack")).Num();
            UE_LOG(LogTemp,Display,TEXT("TRADE_STATE ready=%d shop=%d bag=%d credits=%d pack=%d vest=%d used=%d cap=%d goods=%d boxes=%d seen=%d meshes=%d out=%d tab=%d row=%d applying=%d armor=%d plates=%d/%d"),
                int32(bHasBase),int32(bShop),int32(bBagMenu || FieldOpen()),Wallet.Credits,Wallet.Pack,Wallet.Vest,Wallet.Used()+Goods().Load(),
                Wallet.Capacity(),Goods().Value(),Boxes,Seen,MeshCount,int32(P->Out()),ShopTab,ShopRow,Applying,
                P->Armor,P->Plates(),PryorsRules::VestPlates(P->PlateVest));
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsWantedTest")))
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_CUSTODY_PEER until=%.6f down=%d"),P->CustodyUntil,int32(P->Downed()));
            if (FParse::Param(FCommandLine::Get(),TEXT("PryorsCustodyTest")))
            {
                int32 Units=0;
                for (TActorIterator<APryorsCharacter> It(World);It;++It)
                {
                    const auto* Identity=It->GetPlayerState<APryorsPlayerState>();
                    if (Identity && It->IsBot() && Identity->Profile==PryorsCity::Police)
                    {
                        ++Units;
                    }
                }
                UE_LOG(LogTemp,Display,TEXT("POLICE_PEER ready=%d can=%d surrendered=%d down=%d custody=%d wanted=%d ammo=%d units=%d"),
                    int32(bHasBase || FieldReady()),int32(P->CanSurrender()),int32(P->Surrendered()),int32(P->Downed()),
                    int32(P->InCustody()),int32(PS->IsWanted()),P->Ammo(),Units);
            }
            const PryorsHUDCanvas::FTeamOverlay Overlay(*P,*GS);
            for (const APlayerState* Entry:GS->PlayerArray)
                if (const auto* Suspect=Cast<APryorsPlayerState>(Entry); Suspect && Suspect->Profile==PryorsCity::Thief)
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_PURSUIT points=%d public=%d markers=%d"),
                        int32(Suspect->WantedPoints),int32(!Suspect->WantedLocation.IsZero()),Overlay.MostWanted.Num());
        }
        // Reported in the authored frame of the nearest piece, the same in every city.
        const FVector Spot=FPryorsAuthoring::Near(World,P->GetActorLocation()).In(P->GetActorLocation());
        UE_LOG(LogTemp,Display,TEXT("BAY_STATE job=%d players=%d card=%d wanted=%d parcel=%d report=%d seal=%d code=%d solved=%d bag=%d locked=%d out=%d x=%.0f y=%.0f z=%.0f ms=%d"),
            int32(PS->Profile),GS->PlayerArray.Num(),int32(bCard),int32(PS->IsWanted()),int32(bParcel),
            int32(ReportUntil>0),int32(GS->bSealBroken),Cipher,Decoded,
            int32(P->HasCase()),int32(GS->bLocked),int32(P->Out()),Spot.X,Spot.Y,Spot.Z,GS->Elapsed());
    }
    if (!GS->Block || (!GS->Block->Shop.bLab &&
        !(FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) && GetNetMode()==NM_Standalone && GetWorld()->GetMapName()==TEXT("TestZone")))) return;
    TArray<int32> Ids;
    int32 Driver=-1, Cars=0, Out=-1;
    for (const APlayerState* Member : GS->PlayerArray)
    {
        if (!IsValid(Member) || Member->IsABot()) continue;
        Ids.Add(Member->GetPlayerId());
        if (const auto* Runner=Cast<APryorsCharacter>(Member->GetPawn()); Runner && Runner->Out())
            Out=Member->GetPlayerId();
    }
    Ids.Sort();
    FString People;
    for (int32 Id : Ids)
    {
        if (!People.IsEmpty()) People+=TEXT(",");
        People+=FString::FromInt(Id);
    }
    for (TActorIterator<APryorsCar> It(World);It;++It)
    {
        ++Cars;
        if (It->Driver && It->Driver->GetPlayerState()) Driver=It->Driver->GetPlayerState()->GetPlayerId();
    }
    const FVector At=GetPawn()->GetActorLocation()-FPryorsBlock::Origin;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE_STATE map=%s city=%d mode=%d me=%d profile=%d ids=%s humans=%d bots=%d cars=%d driver=%d out=%d rev=%d owner=%d bag=%.0f,%.0f,%.0f ms=%d ping=%.1f startxy=%.0f,%.0f name=%s"),
        *World->GetMapName(),int32(GS->bCity),int32(GetNetMode()),PS->GetPlayerId(),int32(PS->Profile),
        *People,Ids.Num(),GS->BotCount,Cars,Driver,Out,GS->Revision,GS->Carrier,GS->Bag.X,GS->Bag.Y,GS->Bag.Z,GS->Elapsed(),PS->GetPingInMilliseconds(),At.X,At.Y,*PS->GetPlayerName());
}
#endif
