#include "PryorsHomeKitchen.h"
#include "PryorsCharacter.h"
#include "PryorsInteraction.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodPlan.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#if WITH_EDITOR
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "UnrealClient.h"
#endif

namespace PryorsHomeKitchen
{
    // Private plot coordinates in centimetres. The body origin is the centre of its back edge.
    struct FLayout
    {
        FVector Stove;
        double Facing;
        FVector Counter;
        double CounterFacing;
        const TCHAR* Group;
        const TCHAR* Bay;
        FVector GroupOrigin;
    };
    static const FLayout Layouts[]={
        {{-429,-331,2.5},-90,{-489,-350,92.5},-90,TEXT("SM_FirstRooms_Room_Worn"),TEXT("FirstBay"),{-970,-330,2.5}},
        {{-1534,-1099,2.5},90,{-1815,-1082,92.5},90,TEXT("SM_SecondInterior_SecondProps"),TEXT("SecondBay"),{0,0,2.5}},
        {{-1937.5,-69,2.5},-90,{-1864,-88,92.5},-90,TEXT("SM_ThirdAccess_BanditParts"),TEXT("ThirdBay"),{0,152,2.5}},
        {{-1610,-1670,2.5},90,{-1158,-1644,92},90,nullptr,nullptr,{}},
        {{-1399,-488,2.5},0,{-1240,-412,92.5},-90,TEXT("SM_FourthHouse_FourthParts"),TEXT("FourthBay"),{0,2128,2.5}},
        {{472,-1870,0},90,{536,-1851,90},90,TEXT("SM_Brick_Props"),TEXT("BrickSplit"),{0,0,0}}
    };
    struct FChange
    {
        TWeakObjectPtr<UInstancedStaticMeshComponent> Batch;
        int32 Index;
        FTransform Before;
    };
    struct FUnit
    {
        TWeakObjectPtr<UStaticMeshComponent> Body,Door;
        float Phase=0;
        bool On=false;
    };
    struct FKitchen
    {
        TWeakObjectPtr<AActor> Owner;
        TWeakObjectPtr<UPointLightComponent> Light;
        TArray<FChange> Changes;
        FUnit Units[3];
        int32 Choice=0;
    };
    static FKitchen Kitchen;
    static UStaticMeshComponent* Part(const TCHAR* Name,const FTransform& Pose,bool Solid=true)
    {
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/Pryors/Environments/Homes/Kitchen/SM_"))+Name));
        if (!Mesh) return nullptr;
        auto* Piece=NewObject<UStaticMeshComponent>(Kitchen.Owner.Get());
        Piece->SetupAttachment(Kitchen.Owner->GetRootComponent());
        Piece->SetMobility(EComponentMobility::Movable);
        Piece->SetStaticMesh(Mesh);
        Piece->SetRelativeTransform(Pose);
        Piece->SetCollisionProfileName(Solid ? TEXT("BlockAllDynamic") : TEXT("NoCollision"));
        Piece->SetGenerateOverlapEvents(false);
        Piece->SetCanEverAffectNavigation(false);
        Piece->RegisterComponent();
        return Piece;
    }

    // Only the active instance loses its baked hob. Other plots keep the original group.
    static bool FitBay(UWorld& World,const FLayout& Plan)
    {
        int32 Needed=Kitchen.Choice==1 ? 9 : Kitchen.Choice==2 ? 6 : Plan.Group ? 1 : 0;
        int32 WallParts=0;
        for (TActorIterator<AActor> It(&World);It;++It)
        {
            if (!It->ActorHasTag(TEXT("Neighbourhood"))) continue;
            TInlineComponentArray<UInstancedStaticMeshComponent*> Groups(*It);
            for (auto* Group : Groups)
            {
                if (!Group->GetStaticMesh()) continue;
                const FName Key=Group->GetStaticMesh()->GetFName();
                const TCHAR* Replacement=Plan.Group && Key==FName(Plan.Group) ? Plan.Bay : nullptr;
                if (Kitchen.Choice==1)
                {
                    if (Key==TEXT("SM_SecondInterior_OldLitter")) Replacement=TEXT("SecondPaper");
                    if (Key==TEXT("SM_SecondJoinery_RanchParts")) Replacement=TEXT("SecondTrim");
                    if (Key==TEXT("SM_SecondJoinery_SecondGlass")) Replacement=TEXT("SecondPane");
                    if (Key==TEXT("SM_SecondJoinery_SecondProps")) Replacement=TEXT("SecondShutters");
                    if (Key==TEXT("SM_SecondHouse_RanchWall")) Replacement=TEXT("SecondInside");
                    if (Key==TEXT("SM_SecondHouse_SecondSiding")) Replacement=TEXT("SecondOutside");
                    if (Key==TEXT("SM_SecondInterior_SteelProps")) Replacement=TEXT("SecondFridge");
                }
                if (Kitchen.Choice==2)
                {
                    if (Key==TEXT("SM_Third_SteelProps")) Replacement=TEXT("ThirdFridge");
                    if (Key==TEXT("SM_ThirdWear_OldMarks")) Replacement=TEXT("ThirdPatina");
                    if (Key==TEXT("SM_ThirdDetail_OldLitter")) Replacement=TEXT("ThirdNote");
                }
                const bool Room=Replacement!=nullptr;
                if (!Room && Key!=TEXT("Cube")) continue;
                for (int32 I=0;I<Group->GetInstanceCount();++I)
                {
                    FTransform At;
                    if (!Group->GetInstanceTransform(I,At,true)) continue;
                    const FVector P=At.GetLocation();
                    FTransform Next=At;
                    if (Room && P.Equals(Plan.GroupOrigin,.15))
                    {
                        if (!Part(Replacement,At,false)) return false;
                        --Needed;
                        Next.SetScale3D(FVector::ZeroVector);
                    }
                    else if (!Room && Kitchen.Choice==1 && P.Equals(FVector(-1580,-1069,48.5),.15))
                    {
                        Next.SetLocation(FVector(-1730,-1069,46.25));
                        Next.SetScale3D(FVector(3.32,.62,.925));
                        // Separate return on the far side of the range. Leave the oven sweep free.
                        auto* ReturnBox=NewObject<UBoxComponent>(Kitchen.Owner.Get());
                        ReturnBox->SetupAttachment(Kitchen.Owner->GetRootComponent());
                        ReturnBox->SetRelativeLocation(FVector(-1461.5,-1069,46.25));
                        ReturnBox->SetBoxExtent(FVector(42.5,31,46.25));
                        ReturnBox->SetCollisionProfileName(TEXT("BlockAllDynamic"));
                        ReturnBox->SetCanEverAffectNavigation(false);
                        ReturnBox->SetGenerateOverlapEvents(false);
                        ReturnBox->RegisterComponent();
                        --Needed;
                    }
                    else if (!Room && Kitchen.Choice==1 && FMath::IsNearlyEqual(P.Y,-1110.,.15) &&
                        FMath::IsNearlyEqual(P.X,-1580.,.15) && FMath::IsNearlyEqual(At.GetScale3D().X,1.8,.001))
                    {
                        // Sill, pane and lintel share the same opening, including the thin glass blocker.
                        Next.SetLocation(FVector(-1626,P.Y,P.Z));
                        Next.SetScale3D(FVector(.88,At.GetScale3D().Y,At.GetScale3D().Z));
                        ++WallParts;
                    }
                    else if (!Room && Kitchen.Choice==1 && P.Equals(FVector(-1365,-1110,150),.15))
                    {
                        Next.SetLocation(FVector(-1411,-1110,150));
                        Next.SetScale3D(FVector(3.42,.2,3));
                        ++WallParts;
                    }
                    else if (!Room && Kitchen.Choice==3 && P.Equals(FVector(-1480,-1633.5,92.75),.1))
                        Next.SetScale3D(FVector::ZeroVector);
                    else if (!Room && Kitchen.Choice==0 && P.Equals(FVector(-524,-362.9,58.6),.15))
                    {
                        Next.SetLocation(FVector(-557.5,-362.9,46.25));
                        Next.SetScale3D(FVector(1.95,.658,.925));
                    }
                    else if (!Room && Kitchen.Choice==2 && P.Equals(FVector(-1985,-183,87.5),.1))
                    {
                        Next.SetLocation(FVector(-1985,-502,95));
                        Next.SetScale3D(FVector(.70,.70,1.85));
                        --Needed;
                    }
                    else if (!Room && Kitchen.Choice==2 && P.Equals(FVector(-1937.5,-100.5,45),.1))
                    {
                        Next.SetScale3D(FVector::ZeroVector);
                        --Needed;
                    }
                    else if (!Room && Kitchen.Choice==4 && P.Equals(FVector(-1368,-488,44),.1))
                        Next.SetScale3D(FVector::ZeroVector);
                    else continue;
                    if (!Group->UpdateInstanceTransform(I,Next,true,true,true)) return false;
                    Kitchen.Changes.Add(FChange{Group,I,At});
                }
            }
        }
        if (Kitchen.Choice==1)
            UE_LOG(LogTemp,Display,TEXT("KITCHEN_WINDOW pieces=%d remaining=%d"),WallParts,Needed);
        return Needed==0;
    }

    void End()
    {
        for (const FChange& Change : Kitchen.Changes)
            if (Change.Batch.IsValid()) Change.Batch->UpdateInstanceTransform(Change.Index,Change.Before,true,true,true);
        if (Kitchen.Owner.IsValid()) Kitchen.Owner->Destroy();
        Kitchen=FKitchen{};
    }

    static void Pose(int32 Index)
    {
        auto& Unit=Kitchen.Units[Index];
        const double T=FMath::SmoothStep(0.,1.,double(Unit.Phase));
        const auto& Body=Unit.Body->GetComponentTransform();
        if (Index==2)
        {
            Kitchen.Light->SetIntensity(float(420*T));
            Kitchen.Light->SetVisibility(T>0);
            return;
        }
        const FRotator Rotation=Index==0 ? FRotator(-88*T,0,0) : FRotator(0,-96*T,0);
        const FVector Hinge=Index==0 ? FVector(59,0,19) : FVector(34,-23.5,15);
        Unit.Door->SetWorldTransform(FTransform(Rotation,Hinge)*Body);
        Unit.Door->SetCollisionEnabled(T==0 ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::QueryOnly);
        Unit.Door->SetCollisionResponseToChannel(ECC_Pawn,T==0 ? ECR_Block : ECR_Ignore);
        Unit.Door->SetCollisionResponseToChannel(ECC_Camera,T==0 ? ECR_Block : ECR_Ignore);
    }

    void Begin(UWorld* World)
    {
        End();
        if (!World || World->GetNetMode()!=NM_Standalone) return;
        Kitchen.Choice=PryorsNeighbourhood::ResidenceChoice();
        if (!PryorsNeighbourhoodPlan::Home[PryorsNeighbourhood::Chosen()].Data ||
            !FMath::IsWithin(Kitchen.Choice,0,int32(UE_ARRAY_COUNT(Layouts)))) return;
        const auto& Plan=Layouts[Kitchen.Choice];
        auto* Actor=World->SpawnActor<AActor>();
        if (!Actor) return;
        Kitchen.Owner=Actor;
        auto* Root=NewObject<USceneComponent>(Actor);
        Actor->SetRootComponent(Root);
        Root->RegisterComponent();
        const FTransform Stove(FRotator(0,Plan.Facing,0),Plan.Stove);
        const FTransform Counter(FRotator(0,Plan.CounterFacing,0),Plan.Counter);
        const FTransform Hood(FRotator(0,Plan.Facing,0),Plan.Stove+FVector(0,0,171.5));
        auto& Units=Kitchen.Units;
        Units[0].Body=Part(TEXT("HomeCooker_Body"),Stove);
        Units[0].Door=Part(TEXT("HomeCooker_Door"),Stove);
        Units[1].Body=Part(TEXT("HomeMicrowave_Body"),Counter);
        Units[1].Door=Part(TEXT("HomeMicrowave_Door"),Counter);
        Units[2].Body=Part(TEXT("HomeExtractor"),Hood);
        if (!Units[0].Body.IsValid() || !Units[0].Door.IsValid() || !Units[1].Body.IsValid() ||
            !Units[1].Door.IsValid() || !Units[2].Body.IsValid() || !FitBay(*World,Plan))
        {
            UE_LOG(LogTemp,Warning,TEXT("HOME_KITCHEN incomplete layout=%d"),Kitchen.Choice);
            End();
            return;
        }
        if (Kitchen.Choice==1)
        {
            // The newspaper now lies beside the microwave. Small dressing never steals a focus ray.
            const FTransform Table(FVector(-1630,-837.5,78.5));
            const FTransform Floor(FVector(-1630,-837.5,2.52));
            const FTransform Meter(FVector(-1320,-584.05,153));
            const FTransform Pot=FTransform(FVector(43,14,90))*Stove;
            const bool Dressed=Part(TEXT("HomeSupper_Meter"),Meter,false) &&
                Part(TEXT("HomeSupper_Table"),Table,false) && Part(TEXT("HomeSupper_Glasses"),Table,false) &&
                Part(TEXT("HomeSupper_Shards"),Floor,false) && Part(TEXT("HomeSupper_Pan"),Pot,false);
            UE_LOG(LogTemp,Display,TEXT("KITCHEN_DRESSING loaded=%d"),Dressed);
        }
        auto* Light=NewObject<UPointLightComponent>(Actor);
        Light->SetupAttachment(Root);
        Light->SetRelativeLocation(Hood.TransformPosition(FVector(40,0,-6)));
        Light->SetLightColor(FLinearColor(1,.79f,.54f));
        Light->SetAttenuationRadius(138);
        Light->SetCastShadows(false);
        Light->SetVisibility(false);
        Light->RegisterComponent();
        Kitchen.Light=Light;
        for (int32 I=0;I<3;++I) Pose(I);
        UE_LOG(LogTemp,Display,TEXT("HOME_KITCHEN layout=%d changes=%d"),Kitchen.Choice,Kitchen.Changes.Num());
    }

    bool Use()
    {
        if (!Kitchen.Owner.IsValid()) return false;
        UWorld* World=Kitchen.Owner->GetWorld();
        auto* PC=World->GetFirstPlayerController();
        const auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Player || !Player->OnFootNow()) return false;
        const FPryorsInteractionRay Ray(*Player);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(HomeKitchen),false,Player);
        FHitResult Hit;
        if (!World->LineTraceSingleByChannel(Hit,Ray.Origin,Ray.Origin+Ray.Direction*Ray.Depth,ECC_Visibility,Query)) return false;
        for (auto& Unit : Kitchen.Units)
        {
            if (Hit.GetComponent()!=Unit.Body.Get() && (!Unit.Door.IsValid() || Hit.GetComponent()!=Unit.Door.Get())) continue;
            const FVector Offset=Player->GetActorLocation()-Unit.Body->GetComponentLocation();
            if (FVector::DotProduct(Offset,Unit.Body->GetForwardVector())<=0 ||
                FVector::DistSquared(Hit.ImpactPoint,Player->GetActorLocation())>FMath::Square(185.)) return false;
            Query.AddIgnoredComponent(Unit.Body.Get());
            if (Unit.Door.IsValid()) Query.AddIgnoredComponent(Unit.Door.Get());
            const FVector Eye=Player->GetPawnViewLocation();
            if (World->LineTraceTestByChannel(Eye,Hit.ImpactPoint,ECC_Visibility,Query) ||
                World->LineTraceTestByChannel(Eye,Hit.ImpactPoint,ECC_Pawn,Query)) return false;
            Unit.On=!Unit.On;
            return true;
        }
        return false;
    }

#if WITH_EDITOR
#include "PryorsHomeKitchenTest.inl"
#endif
    void Tick(float DeltaSeconds)
    {
        if (!Kitchen.Owner.IsValid()) return;
        constexpr float Seconds[]={.55f,.39f,.13f};
        for (int32 I=0;I<3;++I)
        {
            auto& Unit=Kitchen.Units[I];
            const float Next=FMath::FInterpConstantTo(Unit.Phase,Unit.On ? 1.f : 0.f,DeltaSeconds,1.f/Seconds[I]);
            if (Next!=Unit.Phase) { Unit.Phase=Next; Pose(I); }
        }
#if WITH_EDITOR
        Probe(DeltaSeconds);
#endif
    }
}

