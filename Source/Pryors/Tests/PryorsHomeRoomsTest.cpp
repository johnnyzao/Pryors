#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RenderingThread.h"
#include "PryorsHomeRooms.h"
#include "PryorsNeighbourhoodSpots.h"
#include "PryorsRaidLoot.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

#if WITH_DEV_AUTOMATION_TESTS
namespace
{
    // Pictures from the views of the approved pages, to compare by eye: add -HomeShot and leave -nullrhi out.
    void Shoot(UWorld& World,AActor& Owner,int32 Kind)
    {
        auto* Target=NewObject<UTextureRenderTarget2D>(&Owner);
        Target->RenderTargetFormat=RTF_RGBA8;
        Target->InitAutoFormat(1280,720);
        auto* Camera=World.SpawnActor<ASceneCapture2D>();
        auto* Eye=Camera->GetCaptureComponent2D();
        Eye->TextureTarget=Target;
        Eye->CaptureSource=SCS_FinalColorLDR;
        Eye->bCaptureEveryFrame=false;
        Eye->FOVAngle=93.7f;
#if WITH_EDITOR
        if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
        struct FView { const TCHAR* Name; int32 Room; double X,Y,Z,Yaw,Pitch; };
        const FView Views[]={{TEXT("kitchen_entry"),0,1290,860,165,-146.7,-4.6},{TEXT("kitchen_worktop"),0,800,285,162,-92,-7.5},
            {TEXT("living_entry"),1,1215,800,165,-157.6,-5.7},{TEXT("living_television"),1,560,640,165,-134,-9.2}};
        const FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output/home-rooms"));
        for (const bool bLit : {true,false})
        {
            for (const FView& V : Views)
            {
                if (!bLit && V.Room==1) continue;
                const auto& R=PryorsHomeRooms::Rect[V.Room];
                Camera->SetActorLocationAndRotation(FVector(R.X*100+V.X,R.Y*100+V.Y,V.Z),FRotator(V.Pitch,V.Yaw,0));
                World.SendAllEndOfFrameUpdates();
                // Shaders are asked for on the first draw: draw, wait for them, draw again.
                for (int32 I=0;I<4;++I)
                {
                    Eye->CaptureScene();
                    FlushRenderingCommands();
#if WITH_EDITOR
                    if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
                }
                UKismetRenderingLibrary::ExportRenderTarget(&World,Target,Folder,FString::Printf(TEXT("%s_%d%s.png"),V.Name,Kind+1,bLit ? TEXT("") : TEXT("_dark")));
            }
            PryorsHomeRooms::SetLamps(World,TEXT("HomeTest"),false);
        }
        Camera->Destroy();
    }
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeRoomsTest,"Pryors.Home.Rooms",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)

bool FPryorsHomeRoomsTest::RunTest(const FString&)
{
    using namespace PryorsNeighbourhoodPlan;
    namespace Rooms=PryorsHomeRooms;
    TestTrue(TEXT("The owner's rooms are not drawn"),Rooms::Layout(Owner).IsEmpty());
    for (int32 Kind=Phase1;Kind<=Phase3;++Kind)
    {
        // This suite checks the original modular rooms, retained by Pryors.NewHomes 0.
        const FHome& H=Original[Kind];
        const auto List=Rooms::Layout(Kind);
        const auto Say=[Kind](const TCHAR* What,const TCHAR* Name) { return FString::Printf(TEXT("Phase %d %s: %s"),Kind+1,Name,What); };

        // Both rooms are rooms of the house.
        for (const auto& R : Rooms::Rect)
        {
            bool bFound=false;
            for (const auto& Each : H.Rooms) bFound|=FMath::IsNearlyEqual(Each.X0,R.X,.01) && FMath::IsNearlyEqual(Each.Y0,R.Y,.01) && FMath::IsNearlyEqual(Each.X1,R.X+R.Wide,.01) && FMath::IsNearlyEqual(Each.Y1,R.Y+R.Deep,.01);
            TestTrue(TEXT("The room is in the plan"),bFound);
        }

        // The passages: openings of the walls on a face of a room, 60 cm into it.
        TArray<FBox> Passages;
        int32 Windows=0;
        for (const FWall& W : H.Walls)
        {
            const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
            for (int32 I=0;I<W.Count;++I)
            {
                const auto& O=W.Holes[I];
                Windows+=Rooms::Covers(Kind,W,O);
                if (O.bShutter) continue;
                for (const auto& R : Rooms::Rect) for (const bool bFar : {false,true})
                {
                    const double Face=bAlongX ? (bFar ? W.Y0 : W.Y1) : (bFar ? W.X0 : W.X1);
                    const double Edge=bAlongX ? (bFar ? R.Y+R.Deep : R.Y) : (bFar ? R.X+R.Wide : R.X);
                    const double From=bAlongX ? R.X : R.Y, To=From+(bAlongX ? R.Wide : R.Deep);
                    if (!FMath::IsNearlyEqual(Face,Edge,.01) || O.At<From || O.At>To) continue;
                    const double A=(O.At-O.Wide/2)*100+5, B=(O.At+O.Wide/2)*100-5, C=Edge*100, D=C+(bFar ? -60 : 60);
                    Passages.Add(bAlongX ? FBox(FVector(A,FMath::Min(C,D),10),FVector(B,FMath::Max(C,D),200))
                                         : FBox(FVector(FMath::Min(C,D),A,10),FVector(FMath::Max(C,D),B,200)));
                }
            }
        }
        TestEqual(Say(TEXT("passages of both rooms"),TEXT("house")),Passages.Num(),7);
        TestEqual(Say(TEXT("windows drawn by the rooms"),TEXT("house")),Windows,2);

        for (const auto& Piece : List)
        {
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/Pryors/Environments/Homes/SM_"))+Piece.Name));
            if (!TestNotNull(Say(TEXT("imported"),Piece.Name),Mesh)) return false;
            const FBox At=Mesh->GetBoundingBox().TransformBy(Piece.Local);
            const auto& R=Rooms::Rect[Piece.Room];
            const FBox Room(FVector(R.X*100,R.Y*100,-5),FVector((R.X+R.Wide)*100,(R.Y+R.Deep)*100,361));
            if (Piece.bInWall)
                TestTrue(Say(TEXT("in a wall of its room"),Piece.Name),Room.ExpandBy(25).IsInside(At.GetCenter()) && !Room.ExpandBy(-20).IsInsideXY(At.GetCenter()));
            else
            {
                TestTrue(Say(TEXT("inside its room"),Piece.Name),Room.ExpandBy(.6).IsInsideOrOn(At.Min) && Room.ExpandBy(.6).IsInsideOrOn(At.Max));
                // The shells are the walls themselves, with their holes.
                const FString Name=Piece.Name;
                if (Name!=TEXT("KitchenRoom") && Name!=TEXT("LivingWalls") && Name!=TEXT("LivingFloor"))
                    for (const FBox& Passage : Passages) TestFalse(Say(TEXT("clear of the passages"),Piece.Name),At.Intersect(Passage));
            }
        }

        // What the house stops drawing.
        int32 Set=0,Things=0,Floors=0;
        for (const auto& Part : H.Set) for (const auto& F : Part) Set+=Rooms::Covers(Kind,F);
        for (const auto& Part : H.Pieces) for (const auto& Each : Part) Things+=Rooms::Covers(Kind,Each);
        for (const auto& Each : H.Rooms) Floors+=Rooms::Covers(Kind,Each);
        TestEqual(Say(TEXT("furniture replaced"),TEXT("house")),Set,19);
        TestEqual(Say(TEXT("built pieces replaced"),TEXT("house")),Things,1);
        TestEqual(Say(TEXT("floors and lamps replaced"),TEXT("house")),Floors,2);
        TestTrue(TEXT("The old television is replaced"),Rooms::Covers(Kind,-26.2,-15.6));
        TestFalse(TEXT("No room replaces anything when none is drawn"),Rooms::Covers(INDEX_NONE,-26.2,-15.6));
        PryorsRaidLoot::FHaul Haul;
        Haul.Begin(Kind,&H);
        for (const auto& Place : Haul.Places) if (!Place.bBelow) TestFalse(TEXT("No loot place is in these rooms"),Rooms::Covers(Kind,Place.At.X,Place.At.Y));

        auto* World=UWorld::CreateWorld(EWorldType::Editor,false);
        auto* Actor=World->SpawnActor<AActor>();
        Actor->Tags.Add(TEXT("HomeTest"));
        auto* Root=NewObject<USceneComponent>(Actor);
        Actor->SetRootComponent(Root);
        Root->SetMobility(EComponentMobility::Static);
        Root->RegisterComponent();
        TestTrue(Say(TEXT("furnished"),TEXT("house")),Rooms::Furnish(*Actor,FTransform::Identity,Kind));
        int32 Instances=0,Blockers=0,Batches=0,Triangles=0,Lamps=0;
        Actor->ForEachComponent<UInstancedStaticMeshComponent>(false,[&](UInstancedStaticMeshComponent* Parts)
        {
            ++Batches;
            Instances+=Parts->GetInstanceCount();
            Triangles+=Parts->GetInstanceCount()*Parts->GetStaticMesh()->GetNumTriangles(0);
            if (Parts->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) Blockers+=Parts->GetInstanceCount();
        });
        Actor->ForEachComponent<UPointLightComponent>(false,[&](UPointLightComponent*) { ++Lamps; });
        TestEqual(Say(TEXT("every piece placed"),TEXT("house")),Instances,List.Num());
        TestEqual(Say(TEXT("pieces that block"),TEXT("house")),Blockers,7);
        TestEqual(Say(TEXT("one lamp a room"),TEXT("house")),Lamps,2);
        AddInfo(FString::Printf(TEXT("PRYORS_HOME_ROOMS phase=%d pieces=%d batches=%d triangles=%d"),Kind+1,Instances,Batches,Triangles));
        if (FParse::Param(FCommandLine::Get(),TEXT("HomeShot"))) Shoot(*World,*Actor,Kind);
        Rooms::SetLamps(*World,TEXT("HomeTest"),false);
        Actor->ForEachComponent<UInstancedStaticMeshComponent>(false,[&](UInstancedStaticMeshComponent* Parts)
        {
            float Level=1;
            auto* Look=Cast<UMaterialInstanceDynamic>(Parts->GetMaterial(0));
            TestTrue(TEXT("The lamps go out"),Look && Look->GetScalarParameterValue(TEXT("Lamps"),Level) && Level==0);
        });
        World->DestroyWorld(false);
    }
    return true;
}
#endif
