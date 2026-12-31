            if (Verb==TEXT("locker") && GS->Block && GS->Block->Shop.bLab && FParse::Param(FCommandLine::Get(),TEXT("LockerTest")))
            {
                if (Arg==TEXT("place") && HasAuthority() && IsLocalController() && World->GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("unattended")) && FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),Arg) && Arg==TEXT("127.0.0.1"))
                {
                    for (TActorIterator<APryorsCharacter> It(World);It;++It)
                    {
                        if (!Cast<APlayerController>(It->GetController())) continue;
                        const FVector Spot=FPryorsBlock::Origin+FVector(2215,It->IsLocallyControlled() ? 1155 : 1065,98);
                        It->SetActorLocation(Spot,false,nullptr,ETeleportType::TeleportPhysics);
                        It->GetController()->SetControlRotation(FRotator::ZeroRotator);
                        It->ForceNetUpdate();
                    }
                }
                if (Arg.StartsWith(TEXT("use")) || Arg.StartsWith(TEXT("check")))
                    Key(PryorsKeys::Get(Arg.StartsWith(TEXT("use")) ? EPryorsAction::Use : EPryorsAction::Reload),Arg.EndsWith(TEXT("down")));
                if (Arg.StartsWith(TEXT("fire ")))
                    Key(PryorsKeys::Get(EPryorsAction::Fire),Arg.EndsWith(TEXT("down")));
                if (Arg==TEXT("sidearm") || Arg==TEXT("primary"))
                {
                    const FKey Binding=PryorsKeys::Get(Arg==TEXT("sidearm") ? EPryorsAction::Slot2 : EPryorsAction::Slot1);
                    Key(Binding,true);
                    Key(Binding,false);
                }
                if (Arg==TEXT("orbit"))
                {
                    for (const FKey& Axis : {EKeys::MouseX,EKeys::MouseY})
                        InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                            Axis,Axis==EKeys::MouseX ? 510.f : -105.f,World->GetDeltaSeconds(),1,FPlatformTime::Cycles64()));
                }
                if (Arg.StartsWith(TEXT("state")))
                {
                    int32 Inside=0,Hidden=0;
                    for (TActorIterator<APryorsCharacter> It(World);It;++It)
                    {
                        if (!It->bInLocker) continue;
                        ++Inside;
                        if (It->IsHidden() && !It->GetActorEnableCollision() && !It->OnFootNow()) ++Hidden;
                    }
                    if (const auto* LocalView=Cast<APryorsCharacter>(GetPawn()); LocalView && LocalView->bInLocker)
                        UE_LOG(LogTemp,Display,TEXT("LOCKER_VIEW %s yaw=%.1f pitch=%.1f"),*Arg,LocalView->LockerView.Yaw,LocalView->LockerView.Pitch);
                    if (auto* LocalLockerPawn=Cast<APryorsCharacter>(GetPawn()))
                        UE_LOG(LogTemp,Display,TEXT("LOCKER_TEST %s inside=%d hidden=%d self=%d near=%d action=%d x=%.0f y=%.0f sidearm=%d stowed=%d"),*Arg,
                            Inside,Hidden,int32(LocalLockerPawn->bInLocker),int32(LocalLockerPawn->NearLocker()),int32(LocalLockerPawn->LockerAction),
                            LocalLockerPawn->GetActorLocation().X,LocalLockerPawn->GetActorLocation().Y-FPryorsBlock::Origin.Y,
                            int32(LocalLockerPawn->bCompact),int32(LocalLockerPawn->bHolstered));
                }
            }
