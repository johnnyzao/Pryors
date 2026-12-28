#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "PryorsHackGesture.h"
#include "PryorsStreet.h"

#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "AssetCompilingManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SkyLightComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/WorldSettings.h"
#include "ImageUtils.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHackGestureTest,"Pryors.Animation.HackGesture",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

// Both bodies at a gate device, in a world of their own that ticks at 60 frames a second. Needs a renderer for the Terminal
// itself. -HackShots=<folder> also writes pictures.
bool FPryorsHackGestureTest::RunTest(const FString&)
{
    using namespace PryorsHackGesture;
    using EStep=FPryorsHackGesture::EStep;
    FString Folder;
    FParse::Value(FCommandLine::Get(),TEXT("HackShots="),Folder);
    auto* World=UWorld::CreateWorld(EWorldType::Game,false);
    FWorldContext& Context=GEngine->CreateNewWorldContext(EWorldType::Game);
    Context.SetCurrentWorld(World);
    World->InitializeActorsForPlay(FURL());
    World->BeginPlay();
    // No game mode here to start the actors.
    World->GetWorldSettings()->NotifyBeginPlay();
    World->GetWorldSettings()->NotifyMatchStarted();
    // The pillar and its device, 115 cm above the ground.
    const FTransform Device(FRotator(0.,30.,0.),FVector(300.,200.,115.));
    const auto Piece=[World](const TCHAR* Mesh,const FTransform& At)
    {
        auto* Made=World->SpawnActor<AStaticMeshActor>();
        Made->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
        Made->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
        Made->SetActorTransform(At);
    };
    const TCHAR* const Cube=TEXT("/Engine/BasicShapes/Cube.Cube");
    Piece(Cube,FTransform(FQuat::Identity,FVector(0.,0.,-50.),FVector(40.,40.,1.)));
    Piece(Cube,FTransform(FQuat::Identity,FVector(-30.,0.,50.),FVector(.6,.6,3.3))*Device);
    Piece(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_PlotGateBox_Body.SM_PlotGateBox_Body"),Device);
    auto* Sun=World->SpawnActor<ADirectionalLight>(FVector::ZeroVector,FRotator(-42.,Device.Rotator().Yaw+215.,0.));
    Sun->GetComponent()->SetMobility(EComponentMobility::Movable);
    Sun->GetComponent()->SetIntensity(6.f);
    auto* Fill=World->SpawnActor<ADirectionalLight>(FVector::ZeroVector,FRotator(-30.,Device.Rotator().Yaw+90.,0.));
    Fill->GetComponent()->SetMobility(EComponentMobility::Movable);
    Fill->GetComponent()->SetIntensity(3.f);
    Fill->GetComponent()->SetCastShadows(false);
    auto* Facing=World->SpawnActor<ADirectionalLight>(FVector::ZeroVector,FRotator(-20.,Device.Rotator().Yaw+165.,0.));
    Facing->GetComponent()->SetMobility(EComponentMobility::Movable);
    Facing->GetComponent()->SetIntensity(2.f);
    Facing->GetComponent()->SetCastShadows(false);

    UTextureRenderTarget2D* Seen=nullptr;
    USceneCaptureComponent2D* Eye=nullptr;
    if (!Folder.IsEmpty())
    {
        Seen=NewObject<UTextureRenderTarget2D>();
        Seen->AddToRoot();
        Seen->InitCustomFormat(720,720,PF_B8G8R8A8,false);
        Seen->UpdateResourceImmediate(true);
        Eye=World->SpawnActor<ASceneCapture2D>()->GetCaptureComponent2D();
        Eye->TextureTarget=Seen;
        Eye->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;
        Eye->bCaptureEveryFrame=Eye->bCaptureOnMovement=false;
        Eye->ShowFlags.SetMotionBlur(false);
        Eye->ShowFlags.SetTemporalAA(false);
        Eye->PostProcessSettings.bOverride_AutoExposureMethod=true;
        Eye->PostProcessSettings.AutoExposureMethod=AEM_Manual;
        Eye->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure=true;
        Eye->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure=false;
        Eye->PostProcessSettings.bOverride_AutoExposureBias=true;
        Eye->PostProcessSettings.AutoExposureBias=0.f;
    }
    // From and To in the axes of the device.
    const auto Shot=[&](const FString& Name,const FVector& From,const FVector& To,float Angle)
    {
        const FVector A=Device.TransformPosition(From),B=Device.TransformPosition(To);
        Eye->SetWorldLocationAndRotation(A,(B-A).Rotation());
        Eye->FOVAngle=Angle;
        World->SendAllEndOfFrameUpdates();
        FAssetCompilingManager::Get().FinishAllCompilation();
        for (int32 I=0;I<2;++I) { Eye->CaptureScene(); FlushRenderingCommands(); }
        TArray<FColor> Pixels;
        Seen->GameThread_GetRenderTargetResource()->ReadPixels(Pixels);
        for (FColor& Pixel : Pixels) Pixel.A=255;
        TArray64<uint8> File;
        FImageUtils::PNGCompressImageArray(720,720,Pixels,File);
        FFileHelper::SaveArrayToFile(File,*(Folder/Name+TEXT(".png")));
    };
    const auto Views=[&](const FString& Name)
    {
        if (!Eye) return;
        Shot(Name+TEXT("-side"),FVector(65.,-230.,20.),FVector(45.,10.,-5.),45.f);
        Shot(Name+TEXT("-shoulder"),FVector(270.,-55.,75.),FVector(0.,20.,0.),50.f);
        Shot(Name+TEXT("-front"),FVector(-40.,210.,45.),FVector(60.,15.,-5.),50.f);
        Shot(Name+TEXT("-hands"),FVector(62.,-62.,50.),FVector(28.,11.,2.),45.f);
    };

    constexpr float Dt=1/60.f;
    for (int32 Who=0;Who<2;++Who)
    {
        const FString Name=Who ? TEXT("hush") : TEXT("raven");
        const FVector Place=Device.TransformPosition(FVector(Stand+FVector2D(14.,-9.),0.));
        FActorSpawnParameters Always;
        Always.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Runner=World->SpawnActor<APryorsCharacter>(FVector(Place.X,Place.Y,95.),FRotator(0.,Device.Rotator().Yaw+165.,0.),Always);
        if (!TestNotNull(TEXT("Player"),Runner)) break;
        Runner->GetCharacterMovement()->bRunPhysicsWithNoController=true;
        Runner->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        auto* Body=CastChecked<UPryorsBodyMesh>(Runner->GetMesh());
        auto& Hack=Runner->HackGesture;
        const auto Frame=[&]
        {
            World->Tick(LEVELTICK_All,Dt);
            ++GFrameCounter;
        };
        const auto Wait=[&](double Seconds) { for (int32 I=0;I<FMath::RoundToInt(Seconds*60);++I) Frame(); };
        // A body without a look puts on the default one after three seconds.
        Wait(3.3);
        if (FApp::CanEverRender() && Body->GetSkeletalMeshAsset()) PryorsStreet::Wear(*Body,PryorsStreet::Hero(Who ? 0 : 1));
        Body->Throw.bHush=Who==1;
        Body->bRavenHands=!Who;
        Wait(.3);
        FAssetCompilingManager::Get().FinishAllCompilation();
        if (!TestNotNull(TEXT("Driver mesh"),Body->GetSkeletalMeshAsset())) break;
        const FString Path=WeaponDesigns::Designs[Runner->DesignIndex()].MeshPath();
        UStaticMeshComponent* Gun=nullptr;
        TInlineComponentArray<UStaticMeshComponent*> Parts(Runner);
        for (auto* Part : Parts) if (Part->GetStaticMesh() && Path.StartsWith(Part->GetStaticMesh()->GetPackage()->GetName())) Gun=Part;
        if (!TestNotNull(TEXT("Weapon"),Gun)) break;
        const auto Armed=[&] { return Body->HandGesture.Model!=INDEX_NONE && Body->HandGesture.Visible() && Gun->IsVisible(); };
        const auto Shown=[&] { return Hack.Tools[0].IsValid() && !Hack.Tools[0]->bHiddenInGame && !Hack.Tools[1]->bHiddenInGame && !Hack.Cable->bHiddenInGame; };
        const auto Say=[&](const TCHAR* Text) { return Name+TEXT(": ")+Text; };
        TestTrue(Say(TEXT("starts with the weapon in the hand")),Armed());
        if (Eye) Views(Name+TEXT("-0-before"));

        // The whole gesture, with a hack of three seconds and three presses.
        if (!TestTrue(Say(TEXT("begins")),Begin(*Runner,Device))) continue;
        TestTrue(Say(TEXT("the dial waits")),Arriving(*Runner) && Busy(*Runner) && !Ready(*Runner));
        TestFalse(Say(TEXT("only once")),Begin(*Runner,Device));
        const double Start=Runner->Clock();
        double Taken=-1,OnKeys=-1,OutAt=-1,Drawn=-1,Done=-1,Worst=0,Miss=0,Step=0,Finger[2]={1e9,-1e9};
        bool bHidden=true,bCable=true;
        FVector Was=FVector::ZeroVector;
        const TPair<EStep,double> Moments[]={{EStep::In,.2},{EStep::In,.6},{EStep::In,.9},{EStep::In,1.15},{EStep::In,1.42},{EStep::In,1.65},{EStep::Hold,.5},{EStep::Hold,1.1},
            {EStep::Out,.33},{EStep::Out,.45},{EStep::Out,.62},{EStep::Back,.2},{EStep::Back,.5}};
        int32 Photo=0;
        for (int32 I=0;I<60*9 && Busy(*Runner);++I)
        {
            if (OnKeys>=0 && OutAt<0 && (I%60)==0) Tap(*Runner);
            if (OnKeys>=0 && OutAt<0 && Runner->Clock()-OnKeys>=3.) { Finish(*Runner); OutAt=Runner->Clock(); }
            Frame();
            const double Now=Runner->Clock();
            if (Taken<0 && Shown()) Taken=Now-Start;
            if (OnKeys<0 && Ready(*Runner)) OnKeys=Now;
            if (OutAt>=0 && Drawn<0 && Hack.Step==EStep::Back) Drawn=Now-OutAt;
            const bool bSeated=(Hack.Step==EStep::In && Hack.Age>=Plug) || Hack.Step==EStep::Hold || (Hack.Step==EStep::Out && Hack.Age<OutTake);
            if (bSeated && Hack.Tools[1].IsValid())
            {
                const FVector Tip=Device.InverseTransformPosition(Hack.Tools[1]->GetComponentTransform().TransformPosition(FVector(0.,0.,4.2)));
                Worst=FMath::Max(Worst,FVector::Dist(Tip,Socket-FVector(Depth,0.,0.)));
                bCable&=Shown() && FVector::Dist(Hack.Cable->GetEndPosition(),Hack.Tools[1]->GetRelativeTransform().TransformPosition(FVector(0.,0.,9.6)))<.01;
            }
            if ((Hack.Step==EStep::In && Hack.Age>=Before && Hack.Age<=Let) || (Hack.Step==EStep::Out && Hack.Age>=OutTake-.06 && Hack.Age<=OutPull)) Miss=FMath::Max(Miss,double(Hack.Miss));
            if (Hack.bHands) bHidden&=!Gun->IsVisible();
            const FVector Hand=Body->GetBoneLocation(TEXT("hand_r"));
            if (Hack.Step==EStep::In && Hack.Age>Grab) Step=FMath::Max(Step,FVector::Dist(Hand,Was));
            Was=Hand;
            if (Hack.Step==EStep::Hold && Hack.Tools[0].IsValid())
            {
                const double High=Hack.Tools[0]->GetComponentTransform().InverseTransformPosition(Hand).Y;
                Finger[0]=FMath::Min(Finger[0],High);
                Finger[1]=FMath::Max(Finger[1],High);
            }
            if (Eye && Photo<UE_ARRAY_COUNT(Moments) && Hack.Step==Moments[Photo].Key)
                if ((Hack.Step==EStep::Hold ? Hack.Loop : Hack.Step==EStep::Back ? Hack.Since : Hack.Age)>=Moments[Photo].Value)
                {
                    Views(FString::Printf(TEXT("%s-%d"),*Name,Photo+1));
                    ++Photo;
                }
        }
        Done=OutAt>=0 ? Runner->Clock()-OutAt : -1;
        const bool bRender=FApp::CanEverRender();
        AddInfo(FString::Printf(TEXT("%s: Terminal %.2f s, keys %.2f s, draw %.2f s, over %.2f s, plug off %.2f cm, right hand off %.2f cm, finger %.1f cm, fastest %.0f cm/s"),
            *Name,Taken,OnKeys-Start,Drawn,Done,Worst,Miss,Finger[1]-Finger[0],Step*60));
        TestTrue(Say(TEXT("Terminal taken at .42 s")),!bRender || FMath::Abs(Taken-Grab)<.04);
        TestTrue(Say(TEXT("hand on the keys at 1.86 s")),FMath::Abs(OnKeys-Start-Keys)<.04);
        TestTrue(Say(TEXT("weapon drawn .70 s after the hack")),FMath::Abs(Drawn-OutDraw)<.04);
        TestTrue(Say(TEXT("the plug stays in the socket")),Worst<1.);
        TestTrue(Say(TEXT("the cable ends at the plug")),!bRender || bCable);
        TestTrue(Say(TEXT("the right hand reaches the plug")),Miss<1.);
        TestTrue(Say(TEXT("the finger presses")),!bRender || FMath::Abs(Finger[1]-Finger[0]-2.6)<.8);
        TestTrue(Say(TEXT("no weapon while the hands work")),bHidden);
        Wait(.3);
        TestTrue(Say(TEXT("weapon back after the end")),Armed() && !Busy(*Runner) && !Shown() && !Runner->HandsTaken());

        // Cut at every stage: the Terminal goes at once and the weapon comes back.
        for (const double At : {.1,.35,.9,1.35,1.6,2.4})
        {
            TestTrue(Say(TEXT("begins again")),Begin(*Runner,Device));
            Wait(At);
            Cancel(*Runner);
            TestTrue(Say(TEXT("hands free at once")),!Shown() && !Runner->HandsTaken() && !Arriving(*Runner) && !Ready(*Runner));
            Wait(1.);
            TestTrue(FString::Printf(TEXT("%s: weapon back after a cut at %.2f s"),*Name,At),Armed() && !Busy(*Runner));
        }
        // Left with the plug in: it still comes out. Before that, nothing to unplug.
        Begin(*Runner,Device);
        Wait(1.5);
        Finish(*Runner);
        TestTrue(Say(TEXT("still busy")),Arriving(*Runner));
        Wait(.6);
        TestTrue(Say(TEXT("unplugs")),Hack.Step==EStep::Out);
        Wait(1.6);
        TestTrue(Say(TEXT("weapon back")),Armed() && !Busy(*Runner));
        // A shot has the weapon in the hand in the next frame.
        Begin(*Runner,Device);
        Wait(2.2);
        Runner->RemoteAt=Runner->Clock();
        Frame();
        Frame();
        TestTrue(Say(TEXT("a shot brings the weapon at once")),Armed() && !Shown());
        Wait(1.);
        // Too far for the last steps.
        Runner->SetActorLocation(Device.TransformPosition(FVector(500.,0.,-20.)));
        TestFalse(Say(TEXT("not from afar")),Begin(*Runner,Device) || Busy(*Runner));
        // From a metre away it walks there and the plug still meets the socket.
        const FVector Away=Device.TransformPosition(FVector(Stand+FVector2D(95.,45.),0.));
        Runner->SetActorLocation(FVector(Away.X,Away.Y,Runner->GetActorLocation().Z));
        Wait(.5);
        Begin(*Runner,Device);
        double Late=0;
        while (Arriving(*Runner) && Late<4.)
        {
            Frame();
            Late+=Dt;
        }
        TestTrue(Say(TEXT("walks to the device")),Ready(*Runner) && Hack.Miss<1.f);
        AddInfo(FString::Printf(TEXT("%s: from a metre away, keys at %.2f s"),*Name,Late));
        if (Eye) Views(Name+TEXT("-walked"));
        Cancel(*Runner);
        Runner->Destroy();
        Frame();
    }
    if (Seen) Seen->RemoveFromRoot();
    GEngine->DestroyWorldContext(World);
    World->DestroyWorld(false);
    return true;
}
#endif
