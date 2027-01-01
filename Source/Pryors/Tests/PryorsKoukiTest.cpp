#if WITH_EDITOR
#include "PryorsCarWorkshop.h"
#include "PryorsConnection.h"
#include "Misc/FileHelper.h"
#include "PryorsCar.h"
#include "PryorsTyres.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/HUD.h"
#include "Components/PointLightComponent.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Materials/Material.h"
#include "HAL/IConsoleManager.h"
#include "PryorsGameState.h"
#include "Engine/GameViewportClient.h"
#include "Components/StaticMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "Framework/Application/SlateApplication.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"

static void CaptureWorkshopFleet(APryorsPlayerController& PC,APryorsCar& Car,const FString& Folder)
{
    FString Fixture;
    if (FParse::Value(FCommandLine::Get(),TEXT("WorkshopFixture="),Fixture))
    {
        TArray<uint8> Data;
        auto* Legacy=FFileHelper::LoadFileToArray(Data,*Fixture) ?
            Cast<UKoukiWorkshopSave>(UGameplayStatics::LoadGameFromMemory(Data)) : nullptr;
        if (!Legacy || Legacy->Version!=1 || !Legacy->Build.ValidFor(14) || !Car.SelectFleetCar(14) || !Car.InstallWorkshop(Legacy->Build))
        {
            UE_LOG(LogTemp,Error,TEXT("WORKSHOP legacy load failed"));
            FPlatformMisc::RequestExit(false);
            return;
        }
        UE_LOG(LogTemp,Display,TEXT("WORKSHOP legacy PASS bytes=%d paint=%d"),Data.Num(),Legacy->Build.Paint);
    }
    auto* Camera=PC.GetWorld()->SpawnActor<ACameraActor>();
    if (!Camera) return;
    if (APawn* Subject=PC.GetPawn()) PC.HiddenActors.AddUnique(Subject);
    Camera->GetCameraComponent()->SetFieldOfView(94.f);
    Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
    if (auto* HUD=PC.GetHUD()) HUD->bShowHUD=false;
    if (FParse::Param(FCommandLine::Get(),TEXT("WorkshopPhotos")))
    {
        for (TObjectIterator<UStaticMeshComponent> It;It;++It)
            if (It->GetWorld()==PC.GetWorld() && It->GetStaticMesh() && It->GetStaticMesh()->GetName().EndsWith(TEXT("CarLift")))
                PC.HiddenPrimitiveComponents.Add(TWeakObjectPtr<UPrimitiveComponent>(*It));
        auto* Light=NewObject<UPointLightComponent>(Camera);
        Light->SetMobility(EComponentMobility::Movable);
        Light->SetupAttachment(Camera->GetRootComponent());
        Light->SetRelativeLocation(FVector(230,0,180));
        Light->SetCastShadows(false);
        Light->SetAttenuationRadius(780);
        Light->SetIntensity(4200);
        Light->RegisterComponent();
    }
    PC.SetViewTarget(Camera);
    auto Step=MakeShared<int32>(0);
    FTimerHandle Timer;
    PC.GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(&Car,[&PC,&Car,Camera,Folder,Step]()
    {
        static constexpr int32 Models[]={7,10,11,12,13,14,15,16,17,18,19,20,21};
        const int32 Frame=(*Step)++;
        int32 Only=0;
        FParse::Value(FCommandLine::Get(),TEXT("WorkshopModel="),Only);
        if (FParse::Param(FCommandLine::Get(),TEXT("WorkshopPhotos")))
        {
            const int32 PhotoIndex=Frame/12;
            const bool Matrix=FParse::Param(FCommandLine::Get(),TEXT("WorkshopFinishes"));
            if (PhotoIndex>=(Matrix ? 5 : 10))
            {
                UE_LOG(LogTemp,Display,TEXT("WORKSHOP photographs complete"));
                FPlatformMisc::RequestExit(false);
                return;
            }
            const int32 Id=Matrix ? 11 : Models[PhotoIndex],Recipe=(Frame/2)%6;
            if (Frame%2)
            {
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%d-%d.png"),Matrix ? PhotoIndex : Id,Recipe),false,false);
                return;
            }
            if (!Recipe)
            {
                if (!Car.SelectFleetCar(Id)) { FPlatformMisc::RequestExit(false); return; }
                Car.SetGarageHome(Car.GetActorLocation());
                Car.Park();
            }
            FKoukiBuild Coat;
            Coat.Preset(Recipe);
            if (Matrix) { Coat.Paint=6; Coat.Finish=PhotoIndex; }
            if (!Car.InstallWorkshop(Coat)) { FPlatformMisc::RequestExit(false); return; }
            const auto Centre=Car.GetActorLocation()+FVector(0,0,(APryorsCar::WorkshopExtent(Id).Z-145.)*.45);
            const auto Eye=Centre+FRotator(12,52,0).Vector()*Car.CollisionExtent().X*1.72;
            Camera->SetActorLocationAndRotation(Eye,(Centre-Eye).Rotation());
            PC.SetViewTarget(Camera);
            return;
        }
        const int32 Index=Frame/16;
        if (Index>=(Only ? 1 : int32(UE_ARRAY_COUNT(Models))))
        {
            UE_LOG(LogTemp,Display,TEXT("WORKSHOP fleet captures complete"));
            FPlatformMisc::RequestExit(false);
            return;
        }
        const int32 Model=Only ? Only : Models[Index],Tick=Frame%16,View=Tick/2;
        const bool Menu=Model==11 || Model==16 || Model==18 || Model==19 || Model==21;
        auto PoliceCheck=[&](bool Tuned)
        {
            if (Model<19) return;
            bool Drawing=false,Bar=false,Lit=false,Coat=false;
            TInlineComponentArray<UStaticMeshComponent*> Pieces(&Car);
            for (auto* C:Pieces)
            {
                if (GetNameSafe(C->GetStaticMesh())==TEXT("SM_PoliceLightBar"))
                {
                    Bar=true;
                    const auto& Data=C->GetCustomPrimitiveData().Data;
                    Lit=Data.Num()>0 && Data[0]>0.f;
                }
                for (int32 I=0;I<C->GetNumMaterials();++I)
                    if (auto* Mat=C->GetMaterial(I))
                    {
                        Drawing|=Mat->GetName().StartsWith(TEXT("MI_Skin_"));
                        Coat|=GetNameSafe(Mat->GetBaseMaterial())==TEXT("M_FleetWorkshop");
                    }
            }
            UE_LOG(LogTemp,Display,TEXT("WORKSHOP police model=%d tuned=%d skin=%d bar=%d lit=%d siren=%d coat=%d"),
                Model,int32(Tuned),int32(Drawing),int32(Bar),int32(Lit),int32(Car.SirenOn()),int32(Coat));
            if (!Drawing || Coat || !Bar || (Tuned && (!Lit || !Car.SirenOn())))
                UE_LOG(LogTemp,Error,TEXT("WORKSHOP police check failed for %d"),Model);
        };
        if (Tick==15)
        {
            if (Menu) FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(EKeys::Escape,FModifierKeysState(),0,false,0,0));
            return;
        }
        if (Tick==13)
        {
            if (Menu && Model>=19) FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(EKeys::Three,FModifierKeysState(),0,false,0,0));
            return;
        }
        if (Tick==12)
        {
            if (!Car.InstallWorkshop({})) UE_LOG(LogTemp,Error,TEXT("WORKSHOP reset failed"));
            PoliceCheck(false);
            if (Menu) PryorsCarWorkshop::Open(PC,Car);
            return;
        }
        if (Tick==14)
        {
            if (Menu) FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%02d-menu.png"),Model),true,false);
            return;
        }
        if (Tick%2)
        {
            if (Model>=19 && Tick==11)
            {
                PoliceCheck(true);
                if (Car.Driver) { Car.ToggleSiren(*Car.Driver); Car.Driver->Ride=nullptr; Car.Driver=nullptr; }
            }
            static const TCHAR* Views[]={TEXT("stock-front"),TEXT("stock-rear"),TEXT("full-front"),TEXT("full-rear"),TEXT("side"),TEXT("limits")};
            FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%02d-%s.png"),Model,Views[View]),false,false);
            return;
        }
        if (!Tick)
        {
            if (!Car.SelectFleetCar(Model)) { FPlatformMisc::RequestExit(false); return; }
            Car.SetGarageHome(Car.GetActorLocation());
            Car.Park();
            if (Model>=19)
            {
                FKoukiBuild Invalid;
                Invalid.Preset(4);
                if (Car.InstallWorkshop(Invalid) || Car.PreviewWorkshop(Invalid))
                    UE_LOG(LogTemp,Error,TEXT("WORKSHOP police paint accepted"));
                PoliceCheck(false);
            }
        }
        FKoukiBuild Setup;
        if (View>=2)
        {
            if (Model<19) Setup.Preset(Model==11 ? 4 : Model==16 ? 5 : 1+Model%5);
            Setup.Rim=1+Model%2;
            Setup.Tire=1;
            Setup.bSpoiler=FKoukiBuild::HasWing(Model);
            Setup.bSkirts=Setup.bLip=true;
            for (bool Front:{true,false})
            {
                auto& A=Front ? Setup.Front : Setup.Rear;
                A.Diameter=FKoukiBuild::MaxDiameter(Model,Front);
                if (View==5)
                {
                    A.Camber=-FKoukiBuild::MaxCamber(Model,Front);
                    A.Width=FKoukiBuild::MaxWidth(Model,Front);
                    A.Height=FKoukiBuild::MinHeight(Model,Front,A.Camber);
                }
            }
        }
        if (!Car.InstallWorkshop(Setup)) { UE_LOG(LogTemp,Error,TEXT("WORKSHOP install failed %d"),Model); FPlatformMisc::RequestExit(false); return; }
        if (FParse::Param(FCommandLine::Get(),TEXT("WorkshopBare")))
        {
            for (int32 Wheel=0;Wheel<4;++Wheel)
                for (int32 Shot=0;Shot<PryorsTyres::ArmouredHits;++Shot)
                    Car.TyreHits=PryorsTyres::Hit(Car.TyreHits,Wheel,Car.bArmouredTyres);
            UE_LOG(LogTemp,Display,TEXT("WORKSHOP bare model=%d view=%d hits=%u rim=%d"),Model,View,Car.TyreHits,Setup.Rim);
        }
        if (Tick==10 && Model!=14)
        {
            const bool Clear=Car.ProbeWorkshopTravel();
            UE_LOG(LogTemp,Display,TEXT("WORKSHOP travel model=%d clear=%d"),Model,int32(Clear));
        }
        if (Model>=19 && Tick==10)
            if (auto* P=Cast<APryorsCharacter>(PC.GetPawn()))
            {
                Car.Driver=P;
                P->Ride=&Car;
                Car.ToggleSiren(*P);
            }
        const FVector Centre=Car.GetActorLocation();
        const double Yaw=View==4 ? 90 : View==1 || View==3 ? 129 : -51;
        const FVector Eye=Centre+FRotator(12,Yaw,0).Vector()*Car.CollisionExtent().X*(View==4 ? 1.37 : 1.59);
        Camera->SetActorLocationAndRotation(Eye,(Centre-Eye).Rotation());
        PC.SetViewTarget(Camera);
    }),1.25f,true);
}

static TAutoConsoleVariable<int32> KoukiDemo(TEXT("Pryors.KoukiWorkshop"),0,TEXT("Open the owned Kouki in a local TestZone."));
void StartKoukiWorkshopTest(APryorsPlayerController& PC)
{
    if (FParse::Param(FCommandLine::Get(),TEXT("FleetWorkshopNet")) &&
        PC.GetWorld()->GetMapName().EndsWith(TEXT("TestZone")))
    {
        auto Timer=MakeShared<FTimerHandle>();
        PC.GetWorldTimerManager().SetTimer(*Timer,FTimerDelegate::CreateWeakLambda(&PC,[&PC,Timer]()
        {
            UWorld* World=PC.GetWorld();
            if (PC.HasAuthority())
            {
                if (World->GetNumPlayerControllers()<2) return;
                PC.GetWorldTimerManager().ClearTimer(*Timer);
                FActorSpawnParameters Params;
                Params.Owner=&PC;
                Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                for (int32 Model:{10,19})
                {
                    const FVector At=FPryorsBlock::Origin+FVector(-1700,Model==10 ? 8175 : 8675,73);
                    auto* Car=World->SpawnActor<APryorsCar>(At,FRotator::ZeroRotator,Params);
                    if (!Car || !Car->SelectFleetCar(Model)) return;
                    Car->SetGarageHome(At);
                    Car->Park();
                    FKoukiBuild Setup;
                    if (Model==10) Setup.Preset(2);
                    Setup.Rim=2;
                    Setup.Front.Height=Model;
                    if (!Car->InstallWorkshop(Setup)) return;
                }
                UE_LOG(LogTemp,Display,TEXT("WORKSHOP network installed"));
                return;
            }
            int32 Seen=0;
            for (TActorIterator<APryorsCar> It(World);It;++It)
            {
                const int32 Model=It->FleetIndex();
                if (Model!=10 && Model!=19) continue;
                const auto& Setup=It->Workshop;
                if (Setup.Rim==2 && Setup.Paint==(Model==10 ? 2 : 0) && Setup.Front.Height==Model &&
                    FKoukiBuild::StaticStruct()->CompareScriptStruct(&Setup,&It->InstalledWorkshop,0))
                    Seen|=Model==10 ? 1 : 2;
            }
            if (Seen==3)
            {
                UE_LOG(LogTemp,Display,TEXT("WORKSHOP network received both"));
                PC.GetWorldTimerManager().ClearTimer(*Timer);
            }
        }),1.f,true);
        return;
    }
    if (PC.GetNetMode()!=NM_Standalone) return;
    if (FParse::Param(FCommandLine::Get(),TEXT("WorkshopPhotos")))
    {
        FString PhotoFolder;
        if (!FParse::Value(FCommandLine::Get(),TEXT("KoukiCapture="),PhotoFolder)) return;
        FTimerHandle WaitForRoom;
        PC.GetWorldTimerManager().SetTimer(WaitForRoom,FTimerDelegate::CreateWeakLambda(&PC,[&PC,PhotoFolder]()
        {
            FActorSpawnParameters Params;
            Params.Owner=&PC;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            auto* Car=PC.GetWorld()->SpawnActor<APryorsCar>(FVector(-1440,369,73),FRotator::ZeroRotator,Params);
            if (Car) CaptureWorkshopFleet(PC,*Car,PhotoFolder);
        }),6.f,false);
        return;
    }
    if (!PC.GetWorld()->GetMapName().EndsWith(TEXT("TestZone"))) return;
    KoukiDemo.AsVariable()->SetOnChangedCallback(FConsoleVariableDelegate::CreateWeakLambda(&PC,[&PC](IConsoleVariable* Var)
    {
        if (!Var->GetInt() || !PC.AdminMode() || PC.bShowMouseCursor) return;
        if (auto* Vehicle=PryorsCarWorkshop::Find(PC)) { PryorsCarWorkshop::Open(PC,*Vehicle); return; }
        auto* State=PC.GetWorld()->GetGameState<APryorsGameState>();
        if (!State || !State->Block) return;
        State->Block->Shop.DeliverCar(PC,APryorsCar::KoukiVariant,0);
        FTimerHandle Wait;
        PC.GetWorldTimerManager().SetTimer(Wait,FTimerDelegate::CreateWeakLambda(&PC,[&PC](){
            if (auto* Vehicle=PryorsCarWorkshop::Find(PC)) PryorsCarWorkshop::Open(PC,*Vehicle);
        }),2.f,false);
    }));
    if (!FParse::Param(FCommandLine::Get(),TEXT("KoukiWorkshopTest"))) return;
    FString Folder;
    if (!FParse::Value(FCommandLine::Get(),TEXT("KoukiCapture="),Folder)) return;
    FTimerHandle Start;
    PC.GetWorldTimerManager().SetTimer(Start,FTimerDelegate::CreateWeakLambda(&PC,[&PC,Folder]()
    {
        const FVector At=FPryorsBlock::Origin+FVector(-1700,8175,73);
        FActorSpawnParameters Params;
        Params.Owner=&PC;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Car=PC.GetWorld()->SpawnActor<APryorsCar>(At,FRotator::ZeroRotator,Params);
        if (Car && FParse::Param(FCommandLine::Get(),TEXT("FleetWorkshopShots")))
            return CaptureWorkshopFleet(PC,*Car,Folder);
        FKoukiBuild B;
        B.Preset(4); B.Rim=2; B.Tire=1; B.bSpoiler=B.bLip=B.bSkirts=true;
        B.Front.Height=-17; B.Front.Camber=-50; B.Front.Diameter=20; B.Front.Width=30;
        B.Rear.Height=15; B.Rear.Camber=-10; B.Rear.Diameter=10; B.Rear.Width=15;
        if (!Car || Car->InstallWorkshop(B) || !Car->SelectFleetCar(APryorsCar::KoukiVariant)) return;
        Car->SetGarageHome(At); Car->Park();
        auto Bad=B; Bad.Front.Height=-20;
        if (Car->InstallWorkshop(Bad) || PryorsCarWorkshop::Find(PC)!=Car) return;
        auto* Save=NewObject<UKoukiWorkshopSave>(); Save->Build=B;
        TArray<uint8> Bytes;
        if (!UGameplayStatics::SaveGameToMemory(Save,Bytes)) return;
        auto* Copy=Cast<UKoukiWorkshopSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
        if (!Copy || !FKoukiBuild::StaticStruct()->CompareScriptStruct(&B,&Copy->Build,0)) return;
        for (int32 I=0;I<=5;++I) { B.Preset(I); if (!Car->InstallWorkshop(B)) return; }
        B.Preset(4);
        if (!Car->InstallWorkshop({}) || !Car->InstallWorkshop(B)) return;
        TInlineComponentArray<UStaticMeshComponent*> Pieces(Car);
        int32 Wheels=0,Painted=0;
        for (auto* C:Pieces)
        {
            for (auto Tag:C->ComponentTags) if (Tag.ToString().StartsWith(TEXT("Roda_"))) ++Wheels;
            for (int32 I=0;I<C->GetNumMaterials();++I)
                if (auto* M=C->GetMaterial(I); M && GetNameSafe(M->GetBaseMaterial()).Contains(TEXT("Kouki"))) ++Painted;
        }
        UE_LOG(LogTemp,Display,TEXT("KOUKI geometry wheels=%d materials=%d"),Wheels,Painted);
        PryorsCarWorkshop::Open(PC,*Car,false);
        if (Car->WorkshopOperator.IsValid()) { UE_LOG(LogTemp,Error,TEXT("KOUKI bench allowed outside home")); return; }
        PryorsCarWorkshop::Open(PC,*Car);
        const FTransform Anchor=Car->GetActorTransform();
        Car->AddActorWorldOffset(FVector(15,0,0));
        FTimerHandle Shot,Done;
        PC.GetWorldTimerManager().SetTimer(Shot,FTimerDelegate::CreateWeakLambda(Car,[Folder](){
            FScreenshotRequest::RequestScreenshot(Folder/TEXT("workshop.png"),true,false);
        }),4.f,false);
        PC.GetWorldTimerManager().SetTimer(Done,FTimerDelegate::CreateWeakLambda(Car,[Car,&PC,Wheels,Painted,Anchor](){
            auto* P=Cast<APryorsCharacter>(PC.GetPawn());
            if (!P || P->Ride || Wheels!=4 || !Painted || !PC.bShowMouseCursor)
            {
                UE_LOG(LogTemp,Error,TEXT("KOUKI probe FAIL invalid vehicle or viewport"));
                FPlatformMisc::RequestExit(false);
                return;
            }
            const bool Fixed=Car->WorkshopOperator.Get()==&PC && Anchor.Equals(Car->GetActorTransform());
            FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(EKeys::Escape,FModifierKeysState(),0,false,0,0));
            const bool Released=!Car->WorkshopOperator.IsValid() && !PC.bShowMouseCursor;
            UE_LOG(LogTemp,Display,TEXT("KOUKI stand fixed=%d released=%d"),int32(Fixed),int32(Released));
            Car->Driver=P; P->Ride=Car;
            const bool Locked=!Car->InstallWorkshop({});
            for (int32 I=0;I<120;++I)
            {
                Car->InputTime=Car->GetWorld()->GetTimeSeconds(); Car->Gas=1.f;Car->Brake=false;Car->Turn=I>80?.25f:0.f;
                Car->Tick(1.f/60.f);
            }
            UE_LOG(LogTemp,Display,TEXT("KOUKI probe %s speed=%.1f materials=%d"),Fixed && Released && Locked && Car->Speed>200 && Car->Workshop.Rim==2 ? TEXT("PASS"):TEXT("FAIL"),Car->Speed,Painted);
            FPlatformMisc::RequestExit(false);
        }),7.f,false);
    }),5.f,false);
}
#endif
