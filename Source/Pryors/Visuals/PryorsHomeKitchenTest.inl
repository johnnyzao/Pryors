// Editor-only, opt-in and restricted to a disposable profile. Exercise the same ray and Use path as play.
static void Probe(float Dt)
{
    static FString TestProfile;
    static const bool Enabled=FParse::Param(FCommandLine::Get(),TEXT("KitchenTest")) &&
        FParse::Param(FCommandLine::Get(),TEXT("unattended")) && FParse::Value(FCommandLine::Get(),TEXT("UserDir="),TestProfile);
    if (!Enabled) return;
    auto* World=Kitchen.Owner->GetWorld();
    auto* PC=World->GetFirstPlayerController();
    auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!Player) return;
    static int32 Step=0;
    static float Wait=4.f;
    static bool Pass=true;
    static TWeakObjectPtr<ACameraActor> Camera;
    Wait-=Dt;
    if (Wait>0 || FScreenshotRequest::IsScreenshotRequested()) return;
    const int32 Index=Step/7;
    if (Step>0 && Step<=21 && Step%7==0) Pass&=Kitchen.Units[Index-1].Phase==0.f;
    if (Kitchen.Choice==1 && Step>=21 && Step<41)
    {
        const int32 Shot=(Step-21)/2;
        const FVector Eyes[]={{-1585,-654,171},{-1585,-654,171},{-1490,-819,158},{-1770,-1020,162},{-1587,-789,146},{-1626,-1350,159},{-1587,-736,197},{-1411,-743,159},{-1483,-840,114},{-1556,-917,144}};
        const FVector Aims[]={{-1594,-1060,116},{-1594,-1060,116},{-1550,-1075,115},{-1310,-730,116},{-1587,-1073,123},{-1626,-1110,155},{-1630,-837,76},{-1320,-580,150},{-1553,-892,8},{-1568,-1063,100}};
        const TCHAR* Names[]={TEXT("closed"),TEXT("open"),TEXT("worktop"),TEXT("table"),TEXT("front"),TEXT("exterior"),TEXT("dinner"),TEXT("meter"),TEXT("floor"),TEXT("pot")};
        if ((Step-21)%2==0)
        {
            for (auto& Appliance : Kitchen.Units) Appliance.On=Shot==1;
            if (Shot==4)
            {
                const auto& Cooker=Kitchen.Units[0].Body;
                const auto& Hood=Kitchen.Units[2].Body;
                const FVector At=Cooker->GetComponentLocation();
                const bool Aligned=FVector::Dist2D(At,Hood->GetComponentLocation())<.1 &&
                    FMath::Abs(At.X-30.-(-1565.)-1.)<.1;
                UE_LOG(LogTemp,Display,TEXT("KITCHEN_JOINT aligned=%d gap=%.1f"),Aligned,At.X-30.+1565.);
                Pass&=Aligned;
                FCollisionQueryParams RayCheck(SCENE_QUERY_STAT(HomeKitchenOpening),false,Player);
                auto Face=[&](double X,double From,double To,double Expected)
                {
                    FHitResult Contact;
                    return World->LineTraceSingleByChannel(Contact,FVector(X,From,155),FVector(X,To,155),ECC_Visibility,RayCheck)
                        && FMath::Abs(Contact.ImpactPoint.Y-Expected)<.5;
                };
                const bool Pane=Face(-1626,-1070,-1140,-1105) && Face(-1626,-1140,-1070,-1115);
                const bool Plaster=Face(-1540,-1070,-1140,-1100) && Face(-1540,-1140,-1070,-1120);
                UE_LOG(LogTemp,Display,TEXT("KITCHEN_REVEAL glass=%d wall=%d"),Pane,Plaster);
                Pass&=Pane && Plaster;
            }
            Camera->GetCameraComponent()->SetFieldOfView(Shot<2 ? 86 : Shot==4 ? 61 : Shot==7 ? 49 : Shot==8 ? 48 : Shot==9 ? 55 : 78);
            Camera->SetActorLocationAndRotation(Eyes[Shot],(Aims[Shot]-Eyes[Shot]).Rotation());
            PC->SetViewTarget(Camera.Get());
            Wait=1.25f;
        }
        else
        {
            const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output/home-equipment/rooms")/
                FString::Printf(TEXT("Second-%s.png"),Names[Shot]));
            FScreenshotRequest::RequestScreenshot(Path,false,false);
            Wait=.4f;
        }
        ++Step;
        return;
    }
    if ((Kitchen.Choice==2 || Kitchen.Choice==5) && Step>=21 && Step<25)
    {
        const bool Third=Kitchen.Choice==2;
        const bool Detail=Step>=23;
        if ((Step-21)%2==0)
        {
            const FVector Eye=Third ? (Detail ? FVector(-1774,-549,128) : FVector(-1580,-511,165))
                : (Detail ? FVector(462,-1608,139) : FVector(594,-1440,160));
            const FVector Aim=Third ? (Detail ? FVector(-1980,-502,103) : FVector(-1900,-231,109))
                : (Detail ? FVector(407,-1835,102) : FVector(552,-1835,112));
            Camera->GetCameraComponent()->SetFieldOfView(Detail ? 82 : 88);
            Camera->SetActorLocationAndRotation(Eye,(Aim-Eye).Rotation());
            PC->SetViewTarget(Camera.Get());
            Wait=1.2f;
        }
        else
        {
            const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output/home-equipment/rooms")/
                FString::Printf(TEXT("%s-%s.png"),Third ? TEXT("Third") : TEXT("Brick"),Detail ? TEXT("fridge") : TEXT("room")));
            FScreenshotRequest::RequestScreenshot(Path,false,false);
            Wait=.4f;
        }
        ++Step;
        return;
    }
    if (Index>=3)
    {
        UE_LOG(LogTemp,Display,TEXT("KITCHEN_TEST RESULT %s layout=%d"),Pass ? TEXT("PASS") : TEXT("FAIL"),Kitchen.Choice);
        FPlatformMisc::RequestExit(false);
        return;
    }
    const int32 Phase=Step%7;
    auto& Unit=Kitchen.Units[Index];
    const FTransform Base=Unit.Body->GetComponentTransform();
    const auto Local=[&](double X,double Y,double Z){return Base.TransformPosition(FVector(X,Y,Z));};
    const FVector Target=Index==0 ? Local(57,0,57) : Index==1 ? Local(34,0,14) : Local(44,0,5);
    const FVector Front=Base.GetRotation().GetForwardVector();
    const FVector Side=Base.GetRotation().GetRightVector();
    const FVector Standing=Target+Front*100;
    const FVector AimEye=Target+Front*104+FVector(0,0,Index==0 ? 59 : Index==1 ? 24 : -35);
    const bool ShowSink=Index==1 && Kitchen.Choice==4;
    const FVector FrameEye=ShowSink ? Target+Front*174+Side*38+FVector(0,0,49) : Index==1 ? Target+Front*96+Side*24+FVector(0,0,24) :
        Target+Front*175+Side*(Kitchen.Choice==2 ? 72 : Kitchen.Choice==3 ? -76 : 26)+FVector(0,0,Index==0 ? 76 : -47);
    const FVector Look=ShowSink ? Target+Side*51 : Index==0 ? Target-FVector(0,0,11) : Index==2 ? Target-FVector(0,0,45) : Target;
    auto View=[&](FVector Eye,FVector Point)
    {
        Camera->SetActorLocationAndRotation(Eye,(Point-Eye).Rotation());
        PC->SetViewTarget(Camera.Get());
    };
    if (!Camera.IsValid())
    {
        Camera=World->SpawnActor<ACameraActor>();
        Camera->GetCameraComponent()->SetFieldOfView(67);
        Camera->GetCameraComponent()->bConstrainAspectRatio=false;
        PC->bAutoManageActiveCameraTarget=false;
        Player->SetActorHiddenInGame(true);
        Pass&=!Use();
    }
    if (Phase==0)
    {
        Player->SetActorLocation(FVector(Standing.X,Standing.Y,100),false,nullptr,ETeleportType::TeleportPhysics);
        View(FrameEye,Look);
    }
    else if (Phase==1 || Phase==4)
    {
        const bool Open=Phase==4;
        Pass&=Unit.On==Open && Unit.Phase==(Open ? 1.f : 0.f);
        if (Index==2) Pass&=Kitchen.Light->IsVisible()==Open;
        const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output/home-equipment/unreal")/
            FString::Printf(TEXT("house%d-%d-%s.png"),Kitchen.Choice,Index,Open ? TEXT("open") : TEXT("closed")));
        FScreenshotRequest::RequestScreenshot(Path,false,false);
    }
    else if (Phase==2 || Phase==5) View(AimEye,Target);
    else if (Phase==3)
    {
        const bool Used=Use();
        Pass&=Used && Unit.On;
        UE_LOG(LogTemp,Display,TEXT("KITCHEN_TEST unit=%d use=%d pawn=%s"),Index,Used,*Player->GetActorLocation().ToString());
        View(FrameEye,Look);
    }
    else
    {
        const bool Closed=Use() && !Unit.On;
        UE_LOG(LogTemp,Display,TEXT("KITCHEN_TEST unit=%d closed=%d"),Index,Closed);
        Pass&=Closed;
    }
    ++Step;
    Wait=Phase==3 || Phase==6 ? .85f : .45f;
}

