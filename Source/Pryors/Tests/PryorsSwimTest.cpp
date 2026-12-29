#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "PryorsStreet.h"

#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "AssetCompilingManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/WorldSettings.h"
#include "ImageUtils.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsSwimTest,"Pryors.Animation.SurfaceSwim",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsSwimTest::RunTest(const FString&)
{
    if (!FParse::Param(FCommandLine::Get(),TEXT("PryorsSwimTest")))
    {
        AddWarning(TEXT("Surface swim requires -PryorsSwimTest -SwimSurface=180"));
        return true;
    }
    FString Folder;
    FParse::Value(FCommandLine::Get(),TEXT("SwimShots="),Folder);
    FTransform Device=FTransform::Identity;
    auto* World=UWorld::CreateWorld(EWorldType::Game,false);
    FWorldContext& Context=GEngine->CreateNewWorldContext(EWorldType::Game);
    Context.SetCurrentWorld(World);
    World->InitializeActorsForPlay(FURL());
    World->BeginPlay();
    // No game mode here to start the actors.
    World->GetWorldSettings()->NotifyBeginPlay();
    World->GetWorldSettings()->NotifyMatchStarted();
    const auto Piece=[World](const TCHAR* Mesh,const FTransform& At)
    {
        auto* Made=World->SpawnActor<AStaticMeshActor>();
        Made->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
        Made->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
        Made->SetActorTransform(At);
    };
    const TCHAR* const Cube=TEXT("/Engine/BasicShapes/Cube.Cube");
    Piece(Cube,FTransform(FQuat::Identity,FVector(0.,0.,-50.),FVector(40.,40.,1.)));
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
    constexpr float Dt=1/60.f;
    for (int32 Who=0;Who<2;++Who)
    {
        const FString Name=Who ? TEXT("hush") : TEXT("raven");
        const FVector Place(-250.,0.,0.);
        FActorSpawnParameters Always;
        Always.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Runner=World->SpawnActor<APryorsCharacter>(FVector(Place.X,Place.Y,95.),FRotator(0.,0.,0.),Always);
        if (!TestNotNull(TEXT("Player"),Runner)) break;
        Runner->GetCharacterMovement()->bRunPhysicsWithNoController=true;
        Runner->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        auto* Body=CastChecked<UPryorsBodyMesh>(Runner->GetMesh());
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
        TestTrue(Name+TEXT(" starts armed"),Armed());
        double FirstHidden=-1.,Lowest=1000.,MinSpan=1000.,MaxSpan=0.;
        bool Wet=true,Empty=true;
        Runner->SetActorLocation(FVector(220.,0.,125.),false,nullptr,ETeleportType::TeleportPhysics);
        for (int32 I=0;I<480;++I)
        {
            if (I>=240 && I<420) Runner->AddMovementInput(FVector::ForwardVector,1.f,true);
            Frame();
            if (FirstHidden<0. && !Gun->IsVisible()) FirstHidden=I*Dt;
            if (I<45) continue;
            const FVector Here=Runner->GetActorLocation();
            Wet&=Runner->Swimming() && FMath::Abs(Here.Z-125.)<2.;
            Empty&=!Gun->IsVisible();
            Lowest=FMath::Min(Lowest,Body->GetSocketLocation(TEXT("head")).Z-180.);
            if (I>270 && I<420)
            {
                const double Span=FVector::Dist(Body->GetSocketLocation(TEXT("hand_l")),Body->GetSocketLocation(TEXT("hand_r")));
                MinSpan=FMath::Min(MinSpan,Span);
                MaxSpan=FMath::Max(MaxSpan,Span);
            }
            if (Eye && I%20==0)
            {
                Device.SetTranslation(Here+FVector(0,0,40));
                const FString Step=FString::Printf(TEXT("%s-%03d"),*Name,I);
                Shot(Step+TEXT("-side"),FVector(0,-320,15),FVector::ZeroVector,48.f);
                Shot(Step+TEXT("-back"),FVector(-255,I%40 ? 52 : -52,115),FVector::ZeroVector,56.f);
            }
        }
        AddInfo(FString::Printf(TEXT("%s stow %.3f head %.2f span %.2f-%.2f"),*Name,FirstHidden,Lowest,MinSpan,MaxSpan));
        TestTrue(Name+TEXT(" floats"),Wet);
        TestTrue(Name+TEXT(" stows at belt"),Empty && FirstHidden>.19 && FirstHidden<.37);
        TestTrue(Name+TEXT(" keeps head at surface"),Lowest>=-10.);
        TestTrue(Name+TEXT(" stroke opens and closes"),MaxSpan-MinSpan>25.);
        TestTrue(Name+TEXT(" travels forward"),Runner->GetActorLocation().X>550.);
        Runner->SetActorLocation(FVector(-250.,0.,125.),false,nullptr,ETeleportType::TeleportPhysics);
        Wait(1.3);
        TestTrue(Name+TEXT(" walks and draws"),Runner->GetCharacterMovement()->IsMovingOnGround() && Armed());
        Runner->Destroy();
        Frame();
    }
    if (Seen) Seen->RemoveFromRoot();
    GEngine->DestroyWorldContext(World);
    World->DestroyWorld(false);
    return true;
}
#endif
