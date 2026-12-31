#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Plantation/PryorsPlantationStations.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeDoors.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodSpots.h"

// Run on a disposable, owned Ranch profile with every door initially shut.
static FAutoConsoleCommandWithWorld RanchPassages(TEXT("Pryors.TestRanch"),TEXT("Check Ranch door cycles and swept player movement."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("RanchTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Scene=TWeakObjectPtr<UWorld>(World)](float)
        {
            using namespace PryorsNeighbourhoodPlan;
            auto* W=Scene.Get();
            auto* PC=W ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P || PryorsNeighbourhood::ResidenceChoice()!=3 || !P->GetCapsuleComponent()->IsQueryCollisionEnabled())
            {
                UE_LOG(LogTemp,Error,TEXT("RANCH wrong profile or player"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            auto* Capsule=P->GetCapsuleComponent();
            FPryorsHomeDoors Doors;
            Doors.Begin();
            UE_LOG(LogTemp,Display,TEXT("RANCH radius=%.1f half=%.1f mask=%u"),Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight(),Doors.Open());
            int32 Id=0,Errors=Doors.Open()!=0;
            int32 Layers=0;
            for (const auto& Mesh : RanchMeshes)
                if (Mesh.Name[0]=='_')
                {
                    ++Layers;
                    Errors+=FMath::Abs(Mesh.Y-2.30-RanchData.Front.Y)>.001;
                }
            UE_LOG(LogTemp,Display,TEXT("RANCH shell=%d errors=%d"),Layers,Errors);
            Errors+=Layers!=9;
            // Plot 02 is a furnished neighbour. Probe the partition, its gap and the shut garage.
            const FTransform Neighbour=PryorsNeighbourhood::PlotFrame(1);
            const auto Check=[&](FVector Centre,FVector Offset,bool Expected)
            {
                FHitResult Hit;
                const bool Blocked=W->SweepSingleByChannel(Hit,Neighbour.TransformPosition(Centre-Offset),
                    Neighbour.TransformPosition(Centre+Offset),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(12));
                const bool Good=Blocked==Expected && !Hit.bStartPenetrating;
                Errors+=!Good;
                UE_LOG(LogTemp,Display,TEXT("RANCH neighbour %s blocked=%d %s"),*Centre.ToString(),Blocked,Good ? TEXT("PASS") : TEXT("FAIL"));
            };
            Check(FVector(-1250,-522,150),FVector(40,0,0),true);
            Check(FVector(-1250,-410,150),FVector(40,0,0),false);
            Check(FVector(0,-221,150),FVector(0,40,0),true);
            Check(FVector(-650,-610,230),FVector(0,40,0),true);
            Check(FVector(-1250,15,140),FVector(55,0,0),true);
            Check(FVector(-2160,340,95),FVector(60,0,0),true);
            Check(FVector(-800,-1400,95),FVector(140,0,0),true);
            Check(FVector(-2200,1400,95),FVector(60,0,0),true);
            Check(FVector(-1380,-1060,130),FVector(90,0,0),true);
            // Stop above the floor so it cannot make a missing prop pass.
            const auto Prop=[&](int32 Plot,double X,double Y,double Top)
            {
                const FTransform Frame=PryorsNeighbourhood::PlotFrame(Plot);
                FHitResult Hit;
                const bool Good=W->LineTraceSingleByChannel(Hit,Frame.TransformPosition(FVector(X,Y,Top+30)),
                    Frame.TransformPosition(FVector(X,Y,20)),ECC_Pawn) && !Hit.bStartPenetrating;
                Errors+=!Good;
                UE_LOG(LogTemp,Display,TEXT("RANCH prop plot=%d x=%.0f y=%.0f %s"),Plot+1,X,Y,Good ? TEXT("PASS") : TEXT("FAIL"));
            };
            Prop(1,-800,-162,112);
            Prop(1,-525,-158,94);
            Prop(1,-455,-162,94);
            Prop(1,-372,-155,54);
            Prop(1,-960,-780,42);
            Prop(1,-1680,-925,89);
            Prop(1,-1835,-435,89);
            Prop(3,-1200,-988,90);
            Prop(3,-1800,-372,88);
            Prop(3,3194,1137,145);
            Prop(3,3192,1362,94);
            Prop(3,3085,552,180);
            // Cross the collision faces. A probe fully inside a hollow mesh misses its surface.
            // Keep each furniture sweep near the top so the floor cannot stand in for the prop.
            const auto Audit=[&](int32 Plot,const auto& Walls,const auto& Yard,const auto& Solids)
            {
                const FTransform Frame=PryorsNeighbourhood::PlotFrame(Plot);
                int32 Samples=0,Missing=0;
                const auto Cross=[&](FVector Point,FVector Offset,const TCHAR* Kind)
                {
                    ++Samples;
                    FHitResult Hit;
                    if (!W->SweepSingleByChannel(Hit,Frame.TransformPosition(Point*100+Offset),
                        Frame.TransformPosition(Point*100-Offset),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(2)))
                    {
                        ++Missing;
                        UE_LOG(LogTemp,Warning,TEXT("RANCH missing plot=%d %s %s"),Plot+1,Kind,*Point.ToString());
                    }
                };
                for (const auto& Panel : Walls)
                {
                    const bool AlongX=Panel.X1-Panel.X0>Panel.Y1-Panel.Y0;
                    const double End=AlongX ? Panel.X1 : Panel.Y1;
                    for (double At=(AlongX ? Panel.X0 : Panel.Y0)+.10;At<End;At+=.20)
                    {
                        bool Opening=false;
                        for (int32 I=0;I<Panel.Count;++I)
                            Opening|=FMath::Abs(At-Panel.Holes[I].At)<=Panel.Holes[I].Wide*.5+.03;
                        if (!Opening) Cross(FVector(AlongX ? At : (Panel.X0+Panel.X1)*.5,
                            AlongX ? (Panel.Y0+Panel.Y1)*.5 : At,1.35),
                            AlongX ? FVector(0,22,0) : FVector(22,0,0),TEXT("wall"));
                    }
                }
                for (const auto& Tree : Yard)
                    if (Tree.Kind==EThing::Tree)
                        Cross(FVector((Tree.X0+Tree.X1)*.5,(Tree.Y0+Tree.Y1)*.5,1.),FVector(55,0,0),TEXT("trunk"));
                for (const auto& Item : Solids)
                    Cross(FVector((Item.At.X0+Item.At.X1)*.5,(Item.At.Y0+Item.At.Y1)*.5,
                        Item.Z+Item.High),FVector(0,0,6),TEXT("furniture"));
                Errors+=Missing;
                UE_LOG(LogTemp,Display,TEXT("RANCH plot=%d samples=%d missing=%d"),Plot+1,Samples,Missing);
            };
            Audit(1,SecondWalls,SecondYard,SecondSolids);
            Audit(3,ThirdWalls,ThirdYard,ThirdSolids);
            for (const auto& Wall : WallsRanch)
            {
                const bool X=Wall.X1-Wall.X0>Wall.Y1-Wall.Y0;
                for (int I=0;I<Wall.Count;++I)
                {
                    const auto& Hole=Wall.Holes[I];
                    if (Hole.bShutter) continue;
                    const FVector Mid(100*(X ? Hole.At : (Wall.X0+Wall.X1)/2),100*(X ? (Wall.Y0+Wall.Y1)/2 : Hole.At),Capsule->GetScaledCapsuleHalfHeight()+6);
                    const FVector Step=X ? FVector(0,80,0) : FVector(80,0,0);
                    const auto Across=[&](int Sign,bool Block)
                    {
                        const FVector Start=Mid-Step*Sign;
                        if (!P->TeleportTo(Start,FRotator::ZeroRotator) || FVector::Dist(Start,P->GetActorLocation())>1) return false;
                        FHitResult Hit;
                        P->SetActorLocation(Mid+Step*Sign,true,&Hit);
                        return Block ? Hit.bBlockingHit && !Hit.bStartPenetrating && Hit.Time<.5f :
                            !Hit.bBlockingHit && FVector::Dist(P->GetActorLocation(),Mid+Step*Sign)<1;
                    };
                    const auto Toggle=[&](bool Open)
                    {
                        using namespace PryorsPlantation;
                        FStations Stations;
                        Stations.Doors=Doors.Open();
                        const FVector Aim=FPryorsHomeDoors::Aim(PryorsNeighbourhood::Chosen(),Id,!Open).At;
                        // Check both sides, then operate from outside the inward swing.
                        for (int Side : {-Wall.Out, +Wall.Out})
                        {
                            if (!P->TeleportTo(Mid+Step*Side,FRotator::ZeroRotator)) return false;
                            FPryorsInteractionRay Ray(*P);
                            Ray.Origin=P->GetActorLocation()+FVector(0,0,60);
                            Ray.Direction=(Aim-Ray.Origin).GetSafeNormal();
                            const auto Focus=Stations.Find(State{},P->GetActorLocation(),Ray.Direction,false,&Ray);
                            if (Focus.Station!=EStation::Door || Focus.Index!=Id)
                            {
                                UE_LOG(LogTemp,Warning,TEXT("RANCH door=%d side=%d station=%d index=%d"),Id,Side,int(Focus.Station),Focus.Index);
                                return false;
                            }
                        }
                        if (!Doors.Use(*PC,Id)) return false;
                        for (int Frame=0;Frame<100;++Frame) Doors.Tick(*W,.016f);
                        return !Doors.Moving(Id) && bool(Doors.Open()&(1u<<Id))==Open;
                    };
                    const bool Opened=!Wall.Out || Toggle(true);
                    const bool A=Across(1,false),B=Across(-1,false);
                    const bool Closed=!Wall.Out || Toggle(false);
                    const bool C=!Wall.Out || Across(1,true),D=!Wall.Out || Across(-1,true);
                    const bool Good=Opened && A && B && Closed && C && D;
                    Errors+=!Good;
                    UE_LOG(LogTemp,Display,TEXT("RANCH %d %.0f %.0f leaf=%d gate=%d forward=%d reverse=%d %s %s"),
                        Id,Mid.X,Mid.Y,int(Wall.Out!=0),int(Hole.bGate),A,B,
                        Wall.Out ? *FString::Printf(TEXT("focus_open=%d focus_close=%d blocked=%d/%d"),Opened,Closed,C,D) : TEXT("passage"),
                        Good ? TEXT("PASS") : TEXT("FAIL"));
                    ++Id;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("RANCH total=%d errors=%d"),Id,Errors);
            FPlatformMisc::RequestExit(false);
            return false;
        }),4.f);
    }));
#endif
