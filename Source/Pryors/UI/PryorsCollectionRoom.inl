#include "Materials/MaterialInstanceDynamic.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Kismet/KismetMathLibrary.h"

namespace CollectionRoom
{
    // The Workbench's authored coordinates use metres and Three.js (X right, Y up, Z depth).
    // The room actor keeps the matching local basis: UE X=-Z, Y=X, Z=Y, all in centimetres.
    static FVector WorkbenchPoint(double X,double Y,double Z)
    {
        return FVector(-Z*100.,X*100.,Y*100.);
    }

    static UStaticMeshComponent* WorkbenchMesh(AActor& Room,const TCHAR* Asset,
        double X,double Y,double Z,double Yaw=0.,const FVector& Scale=FVector::OneVector)
    {
        const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Cave/SM_%s"),Asset);
        UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
        if (!Mesh) return nullptr;
        auto* Part=NewObject<UStaticMeshComponent>(&Room);
        Part->SetMobility(EComponentMobility::Movable);
        Part->SetupAttachment(Room.GetRootComponent());
        Part->SetStaticMesh(Mesh);
        Part->SetRelativeLocation(WorkbenchPoint(X,Y,Z));
        Part->SetRelativeRotation(FRotator(0,Yaw,0));
        Part->SetRelativeScale3D(Scale);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCastShadow(false);
        Part->RegisterComponent();
        return Part;
    }

    static UStaticMeshComponent* WorkbenchBox(AActor& Room,const FVector& Center,const FVector& Size,
        const TCHAR* MaterialPath=nullptr)
    {
        auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
        if (!Cube) return nullptr;
        auto* Part=NewObject<UStaticMeshComponent>(&Room);
        Part->SetMobility(EComponentMobility::Movable);
        Part->SetupAttachment(Room.GetRootComponent());
        Part->SetStaticMesh(Cube);
        Part->SetRelativeLocation(Center);
        Part->SetRelativeScale3D(Size/100.);
        if (MaterialPath)
            if (auto* Material=LoadObject<UMaterialInterface>(nullptr,MaterialPath)) Part->SetMaterial(0,Material);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCastShadow(false);
        Part->RegisterComponent();
        return Part;
    }

    static void WorkbenchSpot(AActor& Room,const FVector& From,const FVector& To,float Candelas,
        float Cone,const FLinearColor& Color,bool bShadows=false)
    {
        auto* Light=NewObject<USpotLightComponent>(&Room);
        Light->SetMobility(EComponentMobility::Movable);
        Light->SetupAttachment(Room.GetRootComponent());
        Light->SetRelativeLocation(From);
        Light->SetRelativeRotation(UKismetMathLibrary::FindLookAtRotation(From,To));
        Light->SetIntensityUnits(ELightUnits::Candelas);
        Light->SetIntensity(Candelas);
        Light->SetLightColor(Color);
        Light->SetOuterConeAngle(Cone*180.f/3.14159265f);
        Light->SetInnerConeAngle(Cone*180.f/3.14159265f*.68f);
        Light->SetAttenuationRadius(1800.f);
        Light->SetCastShadows(bShadows);
        Light->RegisterComponent();
    }

    static void BuildCollectionRoom(AActor& Room)
    {
        const TCHAR* Stone=TEXT("/Game/Pryors/Environments/Cave/M_CaveRoom");
        auto* Clay=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Palette/M_Clay"));
        const auto Strip=[&](FVector Point,FVector Size,uint32 Tint)
        {
            auto* Block=WorkbenchBox(Room,Point,Size);
            if (Block && Clay)
            {
                auto* Paint=UMaterialInstanceDynamic::Create(Clay,Block);
                Paint->SetVectorParameterValue(TEXT("Tint"),PryorsPaper::RGB(Tint));
                Block->SetMaterial(0,Paint);
            }
            return Block;
        };
        // Shell dimensions and locations follow the approved Workbench scene.
        WorkbenchBox(Room,WorkbenchPoint(2,-.08,0),FVector(1700,2100,16),Stone);
        WorkbenchBox(Room,WorkbenchPoint(2,2,-3.6),FVector(24,2100,500),Stone);
        WorkbenchBox(Room,WorkbenchPoint(2,4.1,0),FVector(1600,2100,20),Stone);
        WorkbenchBox(Room,WorkbenchPoint(0,1.7,-.63),FVector(13,340,340),Stone);

        // Back wall gate and its posts, seam rails and three warm work lamps.
        Strip(WorkbenchPoint(5.3,1.53,-3.42),FVector(10,460,306),0x36413E);
        for (double X : {1.32,8.79})
        {
            WorkbenchBox(Room,WorkbenchPoint(X,2,-2.78),FVector(54,44,400),Stone);
            WorkbenchBox(Room,WorkbenchPoint(X,.7,-2.78),FVector(56,46,140),TEXT("/Game/Pryors/Environments/Cave/M_CaveWork"));
        }
        WorkbenchBox(Room,WorkbenchPoint(2.91,1.84,-3.28),FVector(22,20,368),Stone);
        WorkbenchBox(Room,WorkbenchPoint(7.69,1.84,-3.28),FVector(22,20,368),Stone);
        for (int32 I=0;I<18;++I)
            Strip(WorkbenchPoint(5.3,.12+I*.168,-3.35),FVector(4,460,2),0x222722);
        for (double X : {3.2,5.3,7.4})
            WorkbenchBox(Room,WorkbenchPoint(X,3.34,-2.14),FVector(29,154,12),TEXT("/Game/Pryors/Environments/Cave/M_CaveHome"));
        for (double X : {2.45,8.15})
            Strip(WorkbenchPoint(X,.005,0),FVector(645,6,1),0xB9B3A7);
        for (double X : {2.91,7.69})
        {
            Strip(WorkbenchPoint(X,.56,-3.15),FVector(6,16,112),0xE9A731);
            for (int32 I=0;I<5;++I)
                if (auto* Bar=Strip(WorkbenchPoint(X,.12+I*.205,-3.11),FVector(1,17,7),0x171917))
                    Bar->SetRelativeRotation(FRotator(0,0,24));
        }

        // Existing approved Workbench furniture, with its positions in the source scene.
        WorkbenchMesh(Room,TEXT("CaveLockers"),1.98,0,-3.13,90);
        WorkbenchMesh(Room,TEXT("CaveShelf"),9.24,0,-3.05,90);
        WorkbenchMesh(Room,TEXT("CaveTrolley"),2.03,0,-1.1,1.98*180/3.14159265);
        WorkbenchMesh(Room,TEXT("CaveCrate"),8.55,0,-1.88,.15*180/3.14159265);
        WorkbenchMesh(Room,TEXT("CavePallets"),8.96,0,-.7);
        WorkbenchMesh(Room,TEXT("CaveReel"),7.53,0,-2.65,.4*180/3.14159265);
        WorkbenchMesh(Room,TEXT("CaveTools"),-.09,1.35,-.544,180,FVector(1.2));
        WorkbenchMesh(Room,TEXT("CaveVice"),-.877,.78,-.19,90,FVector(.83));
        WorkbenchMesh(Room,TEXT("CavePencils"),.86,.78,-.26,-1.1*180/3.14159265,FVector(.86));
        WorkbenchMesh(Room,TEXT("CaveStool"),-.95,0,.98,0,FVector(.8));
        WorkbenchMesh(Room,TEXT("CavePendant"),-.3,2.38,-.1);
        WorkbenchMesh(Room,TEXT("CaveTrolley"),-1.42,0,-.02,1.82*180/3.14159265);

        // The cash table has a floor pivot and is 78 cm high; rotated to match the Three.js plan.
        const FString TablePath(TEXT("/Game/Pryors/Equipment/Cash/SM_CashTable"));
        if (auto* Table=LoadObject<UStaticMesh>(nullptr,*TablePath))
        {
            auto* Part=NewObject<UStaticMeshComponent>(&Room);
            Part->SetMobility(EComponentMobility::Movable);
            Part->SetupAttachment(Room.GetRootComponent());
            Part->SetStaticMesh(Table);
            Part->SetRelativeLocation(WorkbenchPoint(0,0,0));
            Part->SetRelativeRotation(FRotator(0,90,0));
            Part->SetRelativeScale3D(FVector(1.34,1.83,1));
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetCastShadow(false);
            Part->RegisterComponent();
        }

        if (auto* Brick=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick")))
        {
            const FBox Bounds=Brick->GetBoundingBox();
            const auto Place=[&](double X,double Y,double Base,double Angle)
            {
                auto* Bundle=NewObject<UStaticMeshComponent>(&Room);
                Bundle->SetupAttachment(Room.GetRootComponent());
                Bundle->SetStaticMesh(Brick);
                Bundle->SetMobility(EComponentMobility::Movable);
                const FRotator Turn(0,Angle,0);
                Bundle->SetRelativeLocationAndRotation(FVector(X,Y,Base)-Turn.RotateVector(FVector(Bounds.GetCenter().X,Bounds.GetCenter().Y,Bounds.Min.Z)),Turn);
                Bundle->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Bundle->RegisterComponent();
            };
            Place(-19,82,78,72);
            Place(-31,87,78,83);
            Place(-24,85,78+Bounds.GetSize().Z,75);
        }
        WorkbenchSpot(Room,WorkbenchPoint(6.7,2.4,4.4),WorkbenchPoint(5.3,.7,0),49,1.14f,FLinearColor(.85f,.91f,1.f));
        // Soft workbench pools and the original room's three light directions.
        WorkbenchSpot(Room,WorkbenchPoint(4.05,3.85,1.64),WorkbenchPoint(5.3,0,0),83,1.06f,FLinearColor(1.f,.89f,.72f),true);
        WorkbenchSpot(Room,WorkbenchPoint(6.6,3.55,-2.75),WorkbenchPoint(5.3,.78,0),52,1.12f,FLinearColor(.75f,.88f,1.f));
        WorkbenchSpot(Room,WorkbenchPoint(5.2,3.47,-2.46),WorkbenchPoint(5.25,.04,-3.35),24,1.29f,FLinearColor(1.f,.81f,.53f));
        WorkbenchSpot(Room,WorkbenchPoint(-.37,2.5,-.05),WorkbenchPoint(0,.78,0),13.4f,.86f,FLinearColor(1.f,.89f,.70f),true);
        WorkbenchSpot(Room,WorkbenchPoint(.72,1.69,.55),WorkbenchPoint(0,.82,0),3.6f,1.08f,FLinearColor(.78f,.87f,1.f));
    }
}
