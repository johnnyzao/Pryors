#include "PryorsYardGames.h"
#include "PryorsBodyMesh.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFilm.h"
#include "PryorsLobbyMedia.h"
#include "PryorsMatine.h"
#include "PryorsPrompt.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/ConfigCacheIni.h"

namespace PipasGames
{
    using namespace PryorsMatinePlan;
    constexpr FSpot Hiding[]={{-10.4,4.2},{41.4,52.6},{25.4,59.2},{1.2,57},{-11.6,24.8},{27.4,46.2},{-16.4,32.4}};
    struct FGate { double X,Y,Radius; };
    constexpr FGate Route[]={{16,11.3,3.2},{30,13.5,3.4},{30,50,3.4},{2,50,3.4},{1.9,14,3}};
    constexpr int32 Count=UE_ARRAY_COUNT(Route);
    const TCHAR* const Signs[][3]={
        {TEXT("TODAY: PORTO / GAIA"),TEXT("SILENT FILM"),TEXT("BRING YOUR OWN VOICE")},
        {TEXT("TODAY: NOTHING"),TEXT("TOMORROW: THE SAME"),TEXT("POPCORN: YES")},
        {TEXT("POLICE GET IN FREE"),TEXT("BUT STILL PAY"),TEXT("FOR POPCORN")},
        {TEXT("WANTED"),TEXT("A CALM DRIVER"),TEXT("ASK AT THE COUNTER")},
        {TEXT("TWELVE SECOND FILM"),TEXT("NO SOUND"),TEXT("WORTH IT")},
        {TEXT("IT WASN'T ME"),TEXT("NOW SHOWING"),TEXT("FOR THIRTEEN YEARS")}};
    const TCHAR* const Keys[]={TEXT("FootSeconds"),TEXT("CarSeconds")};
    FString Clock(double Seconds)
    {
        FString Value=FString::Printf(TEXT("%.2f s"),Seconds);
        if (PryorsText::Portuguese()) Value.ReplaceInline(TEXT("."),TEXT(","));
        return Value;
    }
    UInstancedStaticMeshComponent* Batch(AActor& Owner,const TCHAR* Mesh,FLinearColor Tint)
    {
        auto* Part=NewObject<UInstancedStaticMeshComponent>(&Owner);
        Part->SetMobility(EComponentMobility::Movable);
        Part->SetupAttachment(Owner.GetRootComponent());
        Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(false);
        if (auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Caldera/M_Gloss.M_Gloss")))
        {
            auto* Look=UMaterialInstanceDynamic::Create(Base,&Owner);
            Look->SetVectorParameterValue(TEXT("Tint"),Tint);
            Part->SetMaterial(0,Look);
        }
        Part->RegisterComponent();
        return Part;
    }
}

using namespace PryorsMatinePlan;

void FPryorsYardGames::Start(UWorld& World)
{
    Hide=FMath::RandHelper(UE_ARRAY_COUNT(PipasGames::Hiding));
    for (int32 I=0;I<2;++I) GConfig->GetFloat(TEXT("Pipas"),PipasGames::Keys[I],Best[I],GGameUserSettingsIni);
    for (TActorIterator<AActor> It(&World);It;++It)
    {
        if (!It->ActorHasTag(TEXT("Matine"))) continue;
        It->ForEachComponent<UTextRenderComponent>(false,[&](UTextRenderComponent* T)
        {
            for (int32 I=0;I<3;++I)
                if (T->ComponentHasTag(FName(*FString::Printf(TEXT("Marquee%d"),I)))) Lines[I]=T;
            for (int32 I=0;I<2;++I)
                if (T->ComponentHasTag(FName(*FString::Printf(TEXT("LapScore%d"),I)))) Scores[I]=T;
        });
        It->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M)
        {
            for (const FName Tag:M->ComponentTags)
                if (Tag.ToString().StartsWith(TEXT("Pipas"))) { Parts.Add(FPart{M,M->GetRelativeTransform()}); break; }
        });
        It->ForEachComponent<UPryorsBodyMesh>(false,[&](UPryorsBodyMesh* B)
        {
            if (B->ComponentHasTag(TEXT("PipasAda"))) Ada=B;
        });
        if (FApp::CanEverRender())
        {
            Corn=PipasGames::Batch(**It,TEXT("/Engine/BasicShapes/Sphere.Sphere"),FLinearColor(1,.82f,.46f));
            Chalk=PipasGames::Batch(**It,TEXT("/Engine/BasicShapes/Cube.Cube"),FLinearColor(1,.94f,.78f));
        }
        break;
    }
    UpdateScores();
    UpdateShoes();
}

FUse FPryorsYardGames::Place(int32 Id) const
{
    if (Id==Shoes && Hide>=0) return {PipasGames::Hiding[Hide],.3,2.1};
    return PryorsMatinePlan::Use(Id);
}

void FPryorsYardGames::UpdateShoes()
{
    const FSpot At=Returned>0 ? PryorsMatinePlan::At(Bar,-3.05,-2.75) : Place(Shoes).At;
    for (const auto& Part:Parts)
        if (auto* M=Part.Mesh.Get(); M && M->ComponentHasTag(TEXT("PipasShoes")))
        {
            M->SetRelativeLocation(Part.Base.GetLocation()+PryorsMatine::Point(At.X,At.Y,Returned>0 ? 1.21 : .01));
            M->SetVisibility(!Carry);
        }
}

void FPryorsYardGames::UpdateScores()
{
    for (int32 I=0;I<2;++I)
        if (auto* Text=Scores[I].Get())
            Text->SetText(FText::FromString(PryorsText::Show(I ? TEXT("By car") : TEXT("On foot"))+TEXT("   ")+
                (Best[I]>0 ? PipasGames::Clock(Best[I]) : TEXT("--"))));
}

void FPryorsYardGames::Mark()
{
    if (!Chalk.IsValid()) return;
    Chalk->ClearInstances();
    if (Gate<0) return;
    for (int32 J=0;J<PipasGames::Count;++J)
    {
        const auto& G=PipasGames::Route[J];
        const bool Next=J==Gate%PipasGames::Count;
        const int32 Steps=Next ? 48 : 16;
        for (int32 I=0;I<Steps;++I)
        {
            const double A=2.*PI*I/Steps;
            const FVector At=PryorsMatine::Point(G.X+G.Radius*FMath::Sin(A),G.Y+G.Radius*FMath::Cos(A),.025);
            Chalk->AddInstance(FTransform(FRotator(0,FMath::RadiansToDegrees(A),0),At,FVector(Next?.16:.06,.43,.01)));
        }
    }
}

FString FPryorsYardGames::Caption(int32 Id) const
{
    switch (Id)
    {
    case Shop: return Carry ? TEXT("Give Ada her shoes") : TEXT("Talk to Ada");
    case Popcorn: return Loads>2 ? TEXT("Add even more kernels") : Loads ? TEXT("Add kernels") : TEXT("Make popcorn");
    case Billboard: return TEXT("Change the sign");
    case Crank: return TEXT("Hold to turn the reel");
    case Lap: return Gate<0 ? TEXT("Start a lap") : TEXT("Abandon lap");
    case Portrait: return TEXT("Take a photo in 5 seconds");
    case Tape: return PryorsLobbyMedia::TapePrompt();
    case Shoes: return TEXT("Pick up the shoes");
    default: return FString();
    }
}

void FPryorsYardGames::Play(APryorsPlayerController& PC,int32 Id)
{
    switch (Id)
    {
    case Shop:
        if (!Carry)
        {
            PC.CityNotice(TEXT("Ada / The counter is still closed."));
            if (auto* A=Ada.Get()) A->NpcPose.Trigger(EPryorsNpcReaction::Dismiss,2.2f);
            break;
        }
        Carry=false; Returned=9; UpdateShoes();
        PC.CityNotice(TEXT("Ada / Evie, those are mine!"));
        if (auto* A=Ada.Get())
        {
            const FSpot AtShoes=PryorsMatinePlan::At(Bar,-3.05,-2.75);
            const FVector ShoesPos=PryorsMatine::Point(AtShoes.X,AtShoes.Y,1.21);
            const FTransform Xf=A->GetComponentTransform();
            A->NpcPose.Trigger(EPryorsNpcReaction::Receive,3.0f,&ShoesPos,&Xf);
        }
        break;
    case Shoes:
        Carry=true; UpdateShoes(); PC.CityNotice(TEXT("Ada's shoes / Take them to the counter")); break;
    case Popcorn:
        Loads=FMath::Min(6,Loads+1);
        Heat=FMath::Clamp(Heat+2.,8.,16.);
        if (Loads==4)
        {
            PC.CityNotice(TEXT("Ada / Enough. Enough!"));
            if (auto* A=Ada.Get())
            {
                const FSpot CornSpot=PryorsMatinePlan::At(Bar,-4.5,-2.7);
                const FVector CornPos=PryorsMatine::Point(CornSpot.X,CornSpot.Y,1.55);
                const FTransform Xf=A->GetComponentTransform();
                A->NpcPose.Trigger(EPryorsNpcReaction::Warn,2.6f,&CornPos,&Xf);
            }
        }
        break;
    case Billboard:
        Sign=(Sign+1)%UE_ARRAY_COUNT(PipasGames::Signs);
        for (int32 I=0;I<3;++I) if (auto* T=Lines[I].Get()) PryorsText::Sign(*T,PipasGames::Signs[Sign][I]);
        break;
    case Lap:
        Gate=Gate<0 ? 0 : INDEX_NONE;
        Elapsed=0; ByCar=false; Mark();
        if (Gate==0) PC.CityNotice(TEXT("Time starts at the chalk line"));
        break;
    case Crank: Cranking=true; break;
    case Portrait: PryorsLobbyMedia::Photograph(PC); break;
    case Tape: PryorsLobbyMedia::Tape(PC); break;
    }
}

void FPryorsYardGames::Pop(float Dt)
{
    if (!Corn.IsValid() || (Heat<=0 && Kernels.IsEmpty())) return;
    if (Heat>0)
    {
        Spawn+=Dt*(6+Loads*Loads*7);
        const auto Mouth=At(Bar,-4.5,-2.7);
        while (Spawn>=1)
        {
            Spawn-=1;
            const double Power=Loads>2 ? 1.+Loads*.34 : .55;
            const double A=FMath::FRand()*2.*PI;
            const FVector Speed=FVector(FMath::Cos(A)*FMath::FRand()-.4,FMath::Sin(A)*FMath::FRand()+.4,0)*Power*100;
            if (Kernels.Num()>=900) Kernels.RemoveAtSwap(0,1,EAllowShrinking::No);
            Kernels.Add(FKernel{PryorsMatine::Point(Mouth.X,Mouth.Y,1.76),
                Speed+FVector(0,0,FMath::FRandRange(160.f,330.f)+Loads*16),0,FMath::FRandRange(.032f,.066f)});
        }
        Heat-=Dt;
        if (Heat<=0) Loads=0;
    }
    TArray<FTransform> Transforms;
    Transforms.Reserve(Kernels.Num());
    for (int32 I=Kernels.Num()-1;I>=0;--I)
    {
        auto& K=Kernels[I];
        K.Age+=Dt;
        if (K.Age>22) { Kernels.RemoveAtSwap(I,1,EAllowShrinking::No); continue; }
        K.Speed.Z-=981.*Dt;
        K.Pos+=K.Speed*Dt;
        const double X=K.Pos.Y/100.-Bar.X,Y=K.Pos.X/100.-Bar.Y;
        const double LocalX=X*std::cos(Bar.Turn)+Y*std::sin(Bar.Turn);
        const double LocalY=Y*std::cos(Bar.Turn)-X*std::sin(Bar.Turn);
        const double Ground=FMath::Abs(LocalX)<6.6 && LocalY>-4. ? 19 : 0;
        const double Floor=LocalX>-5.4 && LocalX<.5 && LocalY>-3.01 ? 121 : Ground;
        if (K.Pos.Z<Floor+2)
        {
            K.Pos.Z=Floor+2;
            K.Speed*=.36;
            K.Speed.Z=FMath::Abs(K.Speed.Z);
        }
        Transforms.Emplace(FQuat::Identity,K.Pos,FVector(K.Size*FMath::Min(1.f,22-K.Age)));
    }
    if (Transforms.Num()!=Corn->GetInstanceCount())
    {
        Corn->ClearInstances();
        if (!Transforms.IsEmpty()) Corn->AddInstances(Transforms,false,true,false);
    }
    else if (!Transforms.IsEmpty()) Corn->BatchUpdateInstancesTransforms(0,Transforms,true,true,true);
}

void FPryorsYardGames::Tick(APryorsPlayerController& PC,float Dt,bool Modal)
{
    auto* P=Cast<APryorsCharacter>(PC.GetPawn());
    if (!P) return;
    PryorsLobbyMedia::Tick(PC,Dt);
    Pop(FMath::Min(Dt,.06f));
    if (auto* A=Ada.Get())
    {
        const FVector Eye=P->GetActorLocation()+FVector(0.,0.,62.);
        A->NpcPose.Update(Dt,Eye,A->GetComponentTransform(),!Modal);
    }
    if (Returned>0 && (Returned-=Dt)<=0)
    {
        Hide=(Hide+FMath::RandRange(1,int32(UE_ARRAY_COUNT(PipasGames::Hiding))-1))%UE_ARRAY_COUNT(PipasGames::Hiding);
        UpdateShoes();
    }
    if (Cranking)
    {
        const auto A=Place(Crank).At;
        if (Modal || P->Ride || FVector::Dist2D(P->GetActorLocation(),PryorsMatine::Point(A.X,A.Y))>240) Cranking=false;
    }
    if (Cranking || Spin>0)
    {
        Spin=Cranking ? FMath::Min(2.4,Spin+Dt*1.7) : FMath::Max(0.,Spin-Dt*2.4);
        PryorsFilm::SetSpeed(PC.GetWorld(),1.+Spin);
    }
    const bool Recording=PryorsLobbyMedia::RecordingSeconds()>0;
    for (const auto& Part:Parts)
    {
        auto* M=Part.Mesh.Get();
        if (!M) continue;
        if (M->ComponentHasTag(TEXT("PipasCrank")) && Spin>0) M->AddLocalRotation(FRotator(0,0,Dt*Spin*360));
        if (M->ComponentHasTag(TEXT("PipasRecord"))) M->SetVisibility(Recording);
        if ((Recording || PryorsLobbyMedia::Playing()) && (M->ComponentHasTag(TEXT("PipasReel0")) || M->ComponentHasTag(TEXT("PipasReel1"))))
            M->AddLocalRotation(FRotator(0,0,Dt*130));
    }
    if (Gate<0) return;
    if (Modal) { Gate=INDEX_NONE; Mark(); return; }
    const auto& Target=PipasGames::Route[Gate%PipasGames::Count];
    const FVector Here=P->Ride ? P->Ride->GetActorLocation() : P->GetActorLocation();
    if (Gate>0) { Elapsed+=Dt; ByCar|=P->Ride!=nullptr; }
    if (FVector::Dist2D(Here,PryorsMatine::Point(Target.X,Target.Y))>Target.Radius*100) return;
    if (Gate==0) ByCar=P->Ride!=nullptr;
    if (++Gate>PipasGames::Count)
    {
        const int32 I=ByCar ? 1 : 0;
        const bool Record=Best[I]<=0 || Elapsed<Best[I];
        if (Record)
        {
            Best[I]=Elapsed;
            GConfig->SetFloat(TEXT("Pipas"),PipasGames::Keys[I],Best[I],GGameUserSettingsIni);
            GConfig->Flush(false,GGameUserSettingsIni);
            UpdateScores();
        }
        PC.CityNotice(PryorsText::Show(Record ? TEXT("New best") : TEXT("Lap time"))+TEXT(" / ")+PipasGames::Clock(Elapsed));
        Gate=INDEX_NONE;
    }
    Mark();
}

void FPryorsYardGames::Draw(const PryorsHUDCanvas::FHUDText& Board) const
{
    const auto Pen=PryorsPrompt::Pen(Board);
    const float X=Pen.Canvas.SizeX/Pen.Scale*.5f;
    const float Seconds=FMath::Max(PryorsLobbyMedia::PhotoSeconds(),PryorsLobbyMedia::RecordingSeconds());
    FString Info;
    if (Seconds>0) Info=FString::Printf(TEXT("%d s"),FMath::CeilToInt(Seconds));
    else if (Gate==0) Info=PryorsText::Show(TEXT("Go to the chalk line"));
    else if (Gate>0) Info=PipasGames::Clock(Elapsed)+FString::Printf(TEXT("    %d / %d"),Gate,PipasGames::Count);
    if (!Info.IsEmpty()) PryorsPrompt::Ink(Pen,Info,X,165,27,PryorsInk::Bone,450,1);
    if (auto* Photo=PryorsLobbyMedia::RecentPhoto())
        Board.DrawAtlasTile(Photo,Board.Canvas.SizeX/Board.Scale-312,180,280,210,0,0,1,1,0);
}

void FPryorsYardGames::Quit()
{
    PryorsLobbyMedia::Stop();
}
