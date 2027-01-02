#include "PryorsPortoJ1.h"
#include "PryorsShopGlass.h"
#include "PryorsFieldCache.h"
#include "PryorsGameMode.h"
#include "PryorsJewellerStock.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsText.h"
#include "PryorsTownLoot.h"
#include "Heists/PryorsJewellerDisplay.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "TimerManager.h"

namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); }

namespace PortoJ1Test { void Start(UWorld& World); void ObserveGuest(UWorld& World); }

namespace PortoJ1
{
    static const FVector Cabinets[]={
        {-400,-494,90},{400,-494,90},{-1580,-494,90},{1580,-494,90},{390,-576,270},
        {-559,-880,0},{559,-880,180},{-641,-880,180},{641,-880,0},{-1746,-880,0},{1746,-880,180}};

    static int32 Loose(UWorld& World,const FTransform& Shop)
    {
        using namespace PryorsJewellerStock;
        int32 Count=0;
        const auto Put=[&](ENames Index,FVector Base,double Facing)
        {
            const FGood& Good=Goods[Index];
            const FRotator Rotation(0,Facing+Good.Yaw,0);
            const FVector At=Shop.TransformPosition(Base+Rotation.RotateVector(Good.Offset));
            if (APryorsJewellerDisplay::Spawn(World,At,float(Shop.Rotator().Yaw+Rotation.Yaw),
                float(Good.Scale),uint8(Good.Kind),Good.Path)) ++Count;
        };
        constexpr ENames Lower[]={Coins,Watch,GoldBar,Ring,Necklace,Diamonds,ShelfWatch};
        constexpr ENames Upper[]={WindowBust,Statuette,ShelfNecklace,Perfume,WindowBust};
        for (int32 I=0;I<UE_ARRAY_COUNT(Cabinets);++I)
            for (int32 J=0;J<3;++J)
            {
                const FVector& Row=Cabinets[I];
                const FRotator Turn(0,Row.Z,0);
                const FVector Middle(Row.X,Row.Y,0);
                Put(Lower[(I*3+J)%7],Middle+Turn.RotateVector(FVector(11,90.*(J-1),80)),Row.Z);
                Put(Upper[(I*3+J)%5],Middle+Turn.RotateVector(FVector(6,90.*(J-1),156)),Row.Z);
            }
        // Open backs to the windows. The exterior pane blocks the player and the use ray.
        for (double S:{-1.,1.})
        {
            for (int32 I=0;I<4;++I)
            {
                const double X=S*(300.+400.*I);
                // The raised centre faces the street. Turn the lower pieces into the room.
                Put(WindowBust,{X,1190,119},90);
                Put(I%2 ? Statuette : ShelfNecklace,{X-83,1190,99},-65);
                Put(I%2 ? ShelfNecklace : WindowBust,{X+83,1190,99},-115);
            }
            constexpr ENames Low[]={Watch,Necklace,Diamonds,Coins,ShelfWatch,Ring};
            constexpr ENames High[]={Statuette,WindowBust,ShelfNecklace,WindowBust,Perfume,ShelfNecklace};
            for (int32 I=0;I<4;++I)
                for (int32 J=0;J<3;++J)
                {
                    const double Y=-285.+385.*I+90.*(J-1);
                    const int32 Index=(I*3+J+(S<0 ? 0 : 2))%6;
                    Put(Low[Index],{S*1735,Y,80},S<0 ? 0 : 180);
                    Put(High[Index],{S*1740,Y,156},S<0 ? 0 : 180);
                }
            // The centre decks sit above the counters. Both ends of every island hold loose pieces.
            for (double X:{S*420,S*1170})
                for (double Y:{-100.,720.})
                {
                    const double Yaw=S<0 ? 0 : 180;
                    Put(Y>0 ? Statuette : GoldBar,{X,Y-49,105},Yaw);
                    Put(Y>0 ? WindowBust : ShelfNecklace,{X,Y,105},Yaw);
                    Put(Y>0 ? ShelfNecklace : ShelfWatch,{X,Y+49,105},Yaw);
                    Put(Watch,{X,Y+96,82},90);
                    Put(Y>0 ? Diamonds : Coins,{X,Y-96,82},-90);
                }
            const double Bench=S*1200;
            Put(S<0 ? WindowBust : ShelfNecklace,{Bench-84,-1207,152},90);
            Put(S<0 ? Perfume : Statuette,{Bench,-1207,152},90);
            Put(S<0 ? Statuette : WindowBust,{Bench+84,-1207,152},90);
            Put(S<0 ? CashBrick : CashStack,{Bench-84,-1153,105},90);
            Put(S<0 ? GoldBar : Diamonds,{Bench,-1153,105},90);
            Put(S<0 ? Coins : Ring,{Bench+84,-1153,105},90);
        }
        return Count;
    }

    static void Dress(AActor& Hall)
    {
        const auto Lamp=[&](double X,double Y,double Z,float Radius,float Power,float Specular)
        {
            auto* Light=NewObject<UPointLightComponent>(&Hall);
            Light->SetupAttachment(Hall.GetRootComponent());
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetRelativeLocation(FVector(X,Y,Z));
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetIntensity(Power);
            Light->SetLightColor(FLinearColor(1.f,.84f,.56f));
            Light->SetAttenuationRadius(Radius);
            Light->SetSourceRadius(12);
            Light->SetSpecularScale(Specular);
            Light->MaxDrawDistance=3500;
            Light->RegisterComponent();
        };
        auto* Sign=NewObject<UTextRenderComponent>(&Hall);
        Sign->SetupAttachment(Hall.GetRootComponent());
        Sign->SetRelativeLocation(FVector(0,1270,414));
        Sign->SetRelativeRotation(FRotator(0,90,0));
        Sign->SetHorizontalAlignment(EHTA_Center);
        Sign->SetVerticalAlignment(EVRTA_TextCenter);
        Sign->SetTextRenderColor(FColor(221,192,132));
        Sign->SetWorldSize(51);
        Sign->SetCullDistance(7800);
        Sign->RegisterComponent();
        PryorsText::Sign(*Sign,TEXT("JEWELRY"));
        for (double Y:{-870.,-80.,710.})
            for (double X:{-1200.,0.,1200.})
                Lamp(X,Y,312,695,8,.20f);
        // Warm light above each display reaches the brass edges without flooding the aisle.
        for (double X:{-1170.,-420.,420.,1170.})
            for (double Y:{-100.,720.})
                Lamp(X,Y,135,222,2.4f,.42f);
        for (double S:{-1.,1.})
            for (double X:{300.,700.,1100.,1500.})
                Lamp(S*X,1120,215,238,2.4f,.25f);
        // One lamp in front of each wall cabinet, and one between each pair on the long walls.
        for (const FVector& Row : Cabinets)
        {
            const FVector At=FVector(Row.X,Row.Y,0)+FRotator(0,Row.Z,0).RotateVector(FVector(95,0,0));
            Lamp(At.X,At.Y,205,250,3.f,.35f);
        }
        for (double S:{-1.,1.})
            for (double Y:{-92.,677.})
                Lamp(S*1640,Y,205,340,4.5f,.35f);
    }

    // The first four displays and the first large safe keep their mission indices.
    static constexpr int32 MissionRows[]={9,6,1,13,22};

    bool Build(UWorld& World,TArray<FVector>& Points)
    {
        const FTransform Shop=Pose(&World);
        auto* Model=LoadObject<UStaticMesh>(nullptr,
            TEXT("/Game/Pryors/Environments/LegendaryJeweller/SM_PortoJ1.SM_PortoJ1"));
        if (!Model) return false;
        FActorSpawnParameters Params;
        Params.Name=TEXT("PortoJ1Hall");
        Params.bDeferConstruction=true;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Shop,Params);
        if (!Hall) return false;
        Hall->SetNetAddressable();
        auto* Mesh=Hall->GetStaticMeshComponent();
        Mesh->SetNetAddressable();
        Mesh->SetMobility(EComponentMobility::Movable);
        Mesh->SetStaticMesh(Model);
        Mesh->SetCollisionProfileName(TEXT("BlockAll"));
        Hall->Tags.Add(TEXT("PortoJ1"));
        Hall->FinishSpawning(Shop);
        // Each peer builds its own hall. Never replicate movement relative to this local floor.
        Mesh->SetMobility(EComponentMobility::Static);
        if (World.GetNetMode()!=NM_DedicatedServer) Dress(*Hall);
        auto* GM=World.GetAuthGameMode<APryorsGameMode>();
        if (!GM)
        {
            UE_LOG(LogTemp,Display,TEXT("PORTO_J1 client hall=%s"),*Shop.GetLocation().ToString());
#if !UE_BUILD_SHIPPING
            if (FParse::Param(FCommandLine::Get(),TEXT("PryorsJ1Guest"))) PortoJ1Test::ObserveGuest(World);
#endif
            return true;
        }
        APryorsShopGlass::Install(World,EPryorsShopGlassPreset::LegendaryJeweller,Shop,32);
        const auto Pieces=PryorsTestTown::Pieces();
        int32 Row=0,Extra=0;
        Points.SetNumZeroed(6);
        for (int32 I=0;I<Pieces.Num();++I)
        {
            const auto& Piece=Pieces[I];
            if (Piece.Stock!=PryorsTestTown::EStock::LegendaryJeweller) continue;
            const FVector Local=Piece.At-PryorsLegendaryJeweller::Centre;
            const int32 Current=Row++;
            int32 Slot=INDEX_NONE;
            for (int32 J=0;J<5;++J) if (MissionRows[J]==Current) Slot=J;
            if (Slot!=INDEX_NONE)
            {
                // The mission safe faces +X on the west wall, clear of the bench.
                const FVector Base=Slot==4 ? FVector(-1715,-635,4) : Local;
                Points[Slot]=Shop.TransformPosition(Base+FVector(0,0,50));
                continue;
            }
            const FRotator Rotation=Shop.Rotator()+FRotator(0,Piece.Yaw,0);
            auto* Box=APryorsFieldCache::Create(World,APryorsFieldCache::Crate,Shop.TransformPosition(Local),
                PryorsHeistAdmin::PieceName(Piece.Model),PryorsTownLoot::Fill(*GM,I,Piece.Model),Rotation);
            if (!Box) continue;
            Box->HeistSite=-2-Piece.Model;
            Box->SetBare(false);
            Box->SetFurnitureState(0);
            Box->Dress();
            ++Extra;
        }
        Points[5]=Shop.TransformPosition(FVector(-1762,-1100,54));
        APryorsLegendaryEntrance::Create(World,Shop.TransformPosition(FVector(2,1238,4)),
            Shop.TransformPosition(FVector(-2,-1238,4)),Shop.TransformPosition(FVector(-159,1292,98)),
            float(Shop.Rotator().Yaw+90),196,288,true,PryorsFieldGrid::LegendaryHouseKey);
        const int32 GoodsCount=Loose(World,Shop);
        UE_LOG(LogTemp,Display,TEXT("PORTO_J1 hall=%s fixtures=%d extra=%d loose=%d"),
            *Shop.GetLocation().ToString(),Row,Extra,GoodsCount);
#if !UE_BUILD_SHIPPING
        if (World.GetNetMode()==NM_ListenServer && FParse::Param(FCommandLine::Get(),TEXT("PryorsJ1Pair"))) PortoJ1Test::Start(World);
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsJ1Check")))
        {
            FTimerHandle Timer;
            World.GetTimerManager().SetTimer(Timer,[Shop,&World,Row,Extra,GoodsCount]()
            {
                int32 Failures=0,Leaves=0;
                FCollisionQueryParams Path(SCENE_QUERY_STAT(PortoJ1Path),false);
                for (TActorIterator<APryorsLegendaryEntrance> It(&World);It;++It)
                {
                    if (!Near(&World,It->GetActorLocation())) continue;
                    Path.AddIgnoredActor(*It);
                    ++Leaves;
                }
                for (double Side:{-1.,1.})
                {
                    const FVector A=Shop.TransformPosition(FVector(0,Side*1100,100));
                    const FVector B=Shop.TransformPosition(FVector(0,Side*1420,100));
                    if (!World.LineTraceTestByChannel(A,B,ECC_Pawn)) ++Failures;
                    for (double Y:{1200.,1238.,1260.,1400.})
                    {
                        FHitResult Hit;
                        const FVector P=Shop.TransformPosition(FVector(0,Side*Y,4));
                        if (!World.LineTraceSingleByChannel(Hit,P+FVector(0,0,45),P-FVector(0,0,45),ECC_Pawn,Path)
                            || FMath::Abs(Hit.ImpactPoint.Z-P.Z)>2.) ++Failures;
                    }
                    const FVector From=Shop.TransformPosition(FVector(Side*48,-1500,100));
                    const FVector To=Shop.TransformPosition(FVector(Side*48,1500,100));
                    if (World.SweepTestByChannel(From,To,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(45,92),Path)) ++Failures;
                }
                if (Leaves!=3 || Row!=30 || Extra!=25 || GoodsCount!=190) ++Failures;
                UE_LOG(LogTemp,Display,TEXT("PORTO_J1_PROBE entrancesAndKey=%d failures=%d"),Leaves,Failures);
            },3.f,false);
        }
#endif
        return true;
    }
}
