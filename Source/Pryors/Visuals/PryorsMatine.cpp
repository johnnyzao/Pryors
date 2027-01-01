#include "PryorsMatine.h"
#include "PryorsSceneryMesh.h"
#include "PipasTreeReview.h"
#include "Containers/Ticker.h"
#include "GameFramework/PlayerController.h"
#include "PryorsSceneryDetail.h"
#include "PryorsFilm.h"
#include "PryorsMatinePlan.h"
#include "PryorsBodyMesh.h"
#include "PryorsStreet.h"
#include "PryorsText.h"

#include "Animation/AnimSequence.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"

bool PryorsMatine::HillBaseline()
{
#if !UE_BUILD_SHIPPING
    static const bool Before=FParse::Param(FCommandLine::Get(),TEXT("HillViews")) &&
        FParse::Param(FCommandLine::Get(),TEXT("PipasHillBaseline"));
    return Before;
#else
    return false;
#endif
}

namespace MatineYard
{
    using namespace PryorsMatinePlan;

    // A surface of the town with the colour of the approved picture. Size is the width of its grain in centimetres.
    struct FFinish { const TCHAR* Surface; uint32 Tint; float Size=0; };
    constexpr const TCHAR *Plaster=TEXT("Wall_oat"), *Rough=TEXT("Stone_garage");
    constexpr FFinish Gravel{Rough,0xb09c82,500}, Lime{Plaster,0xe4ddcf}, Inside{Plaster,0xc9bda4},
        Cream{Plaster,0xe9e4d8}, Red{Plaster,0xa63a2b}, Cloth{Plaster,0xb5483a}, Concrete{Rough,0x9c968b}, Plank{Plaster,0x7a5c40}, Steel{Plaster,0x6d7880},
        Rust{Plaster,0x80604a}, Tin{Plaster,0xa9adab}, Grey{Plaster,0x858c8d}, Dark{Plaster,0x24282b}, Blue{Plaster,0x35618c}, White{Plaster,0xe8e6df},
        PanelA{Plaster,0xe0dacb}, PanelB{Plaster,0xd6cfbd}, PanelC{Plaster,0xc4bba7};
    constexpr FFinish PipasEarth{TEXT("Pipas_Earth"),0xffffff}, PipasGrass{TEXT("Pipas_Grass"),0xffffff};

    enum EUse : uint8 { Paint=0, Solid=1, Shade=2, CollisionOnly=5, Wall=Solid|Shade };
    const TCHAR* const Cube=TEXT("/Engine/BasicShapes/Cube.Cube");
    const TCHAR* const Tube=TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
    const TCHAR* const Ball=TEXT("/Engine/BasicShapes/Sphere.Sphere");

    struct FYard
    {
        AActor& Owner;
        FTransform Frame;
        TMap<FString,UInstancedStaticMeshComponent*> Batches;
        TMap<FString,UMaterialInterface*> Looks;
        int32 Pieces=0;

        void Ground() { Frame=FTransform::Identity; }
        // Turn is counter-clockwise on the plan, in radians. The world sees the plan from the other side.
        void Go(double X,double Y,double High,double Turn) { Frame=FTransform(FRotator(0,-FMath::RadiansToDegrees(Turn),0),PryorsMatine::Point(X,Y,High)); }

        UMaterialInterface* Material(const FFinish& Finish)
        {
            const FString Key=FString::Printf(TEXT("Surface %s %08x %.3f"),Finish.Surface,Finish.Tint,Finish.Size);
            auto*& Look=Looks.FindOrAdd(Key);
            if (Look) return Look;
            const bool bPipas=FString(Finish.Surface).StartsWith(TEXT("Pipas_"));
            const FString Path=bPipas ? FString(TEXT("/Game/Pryors/Environments/Pipas/MI_"))+Finish.Surface :
                FString(TEXT("/Game/Pryors/Art/Town/MI_Town_"))+Finish.Surface;
            Look=LoadObject<UMaterialInterface>(nullptr,*Path);
            if (!Look) return nullptr;
            if (bPipas) return Look;
            auto* Painted=UMaterialInstanceDynamic::Create(Look,&Owner);
            Painted->SetVectorParameterValue(TEXT("Tint"),FLinearColor::FromSRGBColor(FColor(Finish.Tint>>16,(Finish.Tint>>8)&255,Finish.Tint&255)));
            if (Finish.Size>0) Painted->SetScalarParameterValue(TEXT("Size"),Finish.Size);
            return Look=Painted;
        }
        // Repeated pieces share one batch. Reach, in metres, hides small things from afar.
        void Put(const TCHAR* Mesh,UMaterialInterface* Look,const FTransform& Local,uint8 Use,double Reach)
        {
            const FString Key=FString::Printf(TEXT("%s %d %d %d"),Mesh,Look ? Look->GetUniqueID() : 0,Use,int32(Reach));
            auto*& Parts=Batches.FindOrAdd(Key);
            if (!Parts)
            {
                Parts=NewObject<UInstancedStaticMeshComponent>(&Owner);
                Parts->SetMobility(EComponentMobility::Static);
                Parts->SetupAttachment(Owner.GetRootComponent());
                Parts->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
                if (Look) Parts->SetMaterial(0,Look);
                if (Look && Local.GetScale3D().X>50) Parts->bForceMipStreaming=true;
                Parts->SetCollisionProfileName(Use&Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
                if (Use==CollisionOnly) Parts->SetVisibility(false);
                Parts->SetCastShadow((Use&Shade)!=0);
                Parts->SetGenerateOverlapEvents(false);
                Parts->SetCanEverAffectNavigation(false);
                if (Reach>0) Parts->SetCullDistances(int32(Reach*85),int32(Reach*100));
                Parts->RegisterComponent();
            }
            Parts->AddInstance(Local*Frame);
            ++Pieces;
        }
        // Middle on the plan and base height, then width, depth and height. Tilt leans the piece away from the viewer, in degrees.
        void Box(const FFinish& Finish,double X,double Y,double Z,double W,double D,double H,uint8 Use=Wall,double Reach=0,double Tilt=0)
        {
            Put(Cube,Material(Finish),FTransform(FRotator(-Tilt,0,0),PryorsMatine::Point(X,Y,Z+H/2),FVector(D,W,H)),Use,Reach);
        }
        void Pole(const FFinish& Finish,double X,double Y,double Z,double Radius,double H,uint8 Use=Wall,double Reach=0)
        {
            Put(Tube,Material(Finish),FTransform(FQuat::Identity,PryorsMatine::Point(X,Y,Z+H/2),FVector(Radius*2,Radius*2,H)),Use,Reach);
        }
        // Round face towards the viewer.
        void Disc(const FFinish& Finish,double X,double Y,double Z,double Radius,double Deep,uint8 Use=Paint,double Reach=0)
        {
            Put(Tube,Material(Finish),FTransform(FQuat(FVector::YAxisVector,PI/2),PryorsMatine::Point(X,Y,Z),FVector(Radius*2,Radius*2,Deep)),Use,Reach);
        }
        // A bar between two points, thin and round.
        void Bar(const FFinish& Finish,const FVector& From,const FVector& To,double Radius,uint8 Use,double Reach=0)
        {
            const FVector Way=To-From;
            Put(Tube,Material(Finish),FTransform(FRotationMatrix::MakeFromZ(Way).ToQuat(),(From+To)/2,FVector(Radius*2,Radius*2,Way.Size()/100)),Use,Reach);
        }
        UMaterialInterface* Glow(const FLinearColor& Tone)
        {
            const FString Key=FString::Printf(TEXT("Glow %08x"),Tone.ToFColor(false).DWColor());
            auto*& Look=Looks.FindOrAdd(Key);
            if (Look) return Look;
            auto* Plain=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Caldera/M_Gloss.M_Gloss"));
            if (!Plain) return nullptr;
            auto* Painted=UMaterialInstanceDynamic::Create(Plain,&Owner);
            Painted->SetVectorParameterValue(TEXT("Tint"),Tone);
            return Look=Painted;
        }
        void Bulb(const FVector& Where,double Radius,const FLinearColor& Tone,double Reach)
        {
            Put(Ball,Glow(Tone),FTransform(FQuat::Identity,Where,FVector(Radius*2)),Paint,Reach);
        }
        // Letters towards the viewer, centred. Names stay as they are in every language.
        UTextRenderComponent* Say(const TCHAR* Words,double X,double Y,double Z,double High,const FColor& Tone,bool bTranslate=false,double Reach=0)
        {
            auto* Text=NewObject<UTextRenderComponent>(&Owner);
            Text->SetMobility(EComponentMobility::Static);
            Text->SetupAttachment(Owner.GetRootComponent());
            Text->SetRelativeTransform(FTransform(FRotator(0,180,0),PryorsMatine::Point(X,Y,Z))*Frame);
            Text->SetHorizontalAlignment(EHTA_Center);
            Text->SetVerticalAlignment(EVRTA_TextCenter);
            Text->SetTextRenderColor(Tone);
            Text->SetWorldSize(High*100);
            Text->SetCastShadow(false);
            if (Reach>0) Text->SetCullDistance(Reach*100);
            if (!bTranslate) Text->ComponentTags.Add(PryorsText::Written);
            Text->RegisterComponent();
            if (bTranslate) PryorsText::Sign(*Text,Words); else Text->SetText(FText::FromString(Words));
            return Text;
        }
        // An approved model with its own materials, its front towards the viewer. Nothing while it is not on this PC.
        bool Model(const TCHAR* Path,double X,double Y,double Z,double Turn=0,const FVector& Size=FVector::OneVector,uint8 Use=Wall,double Reach=0)
        {
            if (!FPackageName::DoesPackageExist(Path)) return false;
            Put(Path,nullptr,FTransform(FRotator(0,180-Turn,0),PryorsMatine::Point(X,Y,Z),Size),Use,Reach);
            return true;
        }
        // A finished piece of the Matiné.
        bool Piece(const TCHAR* Name,double X,double Y,double Z,uint8 Use=Wall,double Reach=0)
        {
            return Model(*(FString(TEXT("/Game/Pryors/Environments/Matine/SM_"))+Name),X,Y,Z,0,FVector::OneVector,Use,Reach);
        }
        bool ImportedMesh(const TCHAR* Name,const TCHAR* MaterialPath,uint8 Use,UMaterialInterface* Surface=nullptr,double Lift=0)
        {
            const FString MeshPath=FString(PryorsMatine::HillBaseline() ?
                TEXT("/Game/Pryors/Environments/Pipas/Valley/") : TEXT("/Game/Pryors/Environments/Pipas/Hill/"))+Name;
            if (!FPackageName::DoesPackageExist(MeshPath)) return false;
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*MeshPath);
            if (!Mesh) return false;
            auto* Part=NewObject<UPryorsSceneryMesh>(&Owner);
            Part->SetupAttachment(Owner.GetRootComponent());
            Part->SetMobility(EComponentMobility::Static);
            Part->SetStaticMesh(Mesh);
            Part->SetRelativeLocation(FVector(0,0,Lift));
            if (Surface) Part->SetMaterial(0,Surface);
            else if (auto* Look=LoadObject<UMaterialInterface>(nullptr,MaterialPath)) Part->SetMaterial(0,Look);
            Part->SetCollisionProfileName(Use&Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
            if (!(Use&Solid)) Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->RegisterComponent();
            ++Pieces;
            return true;
        }
        void Light(double X,double Y,double Z,float Reach,float Candelas)
        {
            auto* Lamp=NewObject<UPointLightComponent>(&Owner);
            Lamp->SetMobility(EComponentMobility::Movable);
            Lamp->SetupAttachment(Owner.GetRootComponent());
            Lamp->SetRelativeLocation(Frame.TransformPosition(PryorsMatine::Point(X,Y,Z)));
            Lamp->SetCastShadows(false);
            Lamp->SetIntensityUnits(ELightUnits::Candelas);
            Lamp->SetIntensity(Candelas);
            Lamp->SetLightColor(FLinearColor(1.f,.8f,.55f));
            Lamp->SetAttenuationRadius(Reach*100);
            Lamp->SetSourceRadius(12.f);
            Lamp->SetSpecularScale(.25f);
            Lamp->MaxDrawDistance=3500.f;
            Lamp->MaxDistanceFadeRange=800.f;
            Lamp->RegisterComponent();
        }
        // A wire with its bulbs, hanging between two points of the world.
        void Wire(const FVector& From,const FVector& To,double Sag,int32 Parts,bool bBulbs)
        {
            FVector Last=From;
            for (int32 I=1;I<=Parts;++I)
            {
                const double T=double(I)/Parts;
                const FVector Next=FMath::Lerp(From,To,T)-FVector(0,0,Sag*400*T*(1-T));
                Bar(Dark,Last,Next,.012,Paint,60);
                if (bBulbs && I<Parts) Bulb(Next-FVector(0,0,8),.045,FLinearColor(2.2f,1.8f,1.2f),70);
                Last=Next;
            }
        }
    };

    bool HasValley()
    {
        if (!PryorsMatine::HillBaseline())
            return FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Environments/Pipas/Hill/SM_Pipas_Miradouro_Land")) &&
                FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Environments/Pipas/Hill/SM_Pipas_Miradouro_Cards"));
        return FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Environments/Pipas/Valley/SM_Pipas_Miradouro_Land")) &&
            FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Environments/Pipas/Valley/SM_Pipas_Miradouro_Cards")) &&
            FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Environments/Pipas/Valley/SM_Pipas_Miradouro_Road"));
    }

    UMaterialInterface* GroundSurface()
    {
        return LoadObject<UMaterialInterface>(nullptr,PryorsMatine::HillBaseline() ?
            TEXT("/Game/Pryors/Environments/Pipas/M_Pipas_Apron") : TEXT("/Game/Pryors/Environments/Pipas/Hill/M_Pipas_Hill"));
    }

    void PlantGrove(FYard& Yard,bool bValley,int32 Version)
    {
        // Keep the original root positions, including both relocated valley trees.
        constexpr const TCHAR* Species[]={
            TEXT("SM_Cork"),
            TEXT("SM_Pine"),
            TEXT("SM_Olive"),
            TEXT("SM_Oak"),
            TEXT("SM_Birch")};
        struct FPlanting { int32 SpeciesIndex; double Scale; };
        constexpr FPlanting Grove[]={{2,1.14},{1,1.06},{0,1.18},{3,1.04},{0,1.15},
            {1,.96},{2,1.22},{4,.97},{1,1.12},{4,1.05}};
        static_assert(UE_ARRAY_COUNT(Grove)==UE_ARRAY_COUNT(Plants));
        const bool bPilot=Version!=0;
        const FString Folder=Version==2 ? TEXT("/Game/Pryors/Environments/Pipas/TreesV2/") : TEXT("/Game/Pryors/Environments/Pipas/Trees/");
        for (int32 Index=0;Index<UE_ARRAY_COUNT(Plants);++Index)
        {
            auto Plant=Plants[Index];
            double Base=-.05;
            // Keep the side approaches clear and frame the two valley views.
            if (bValley && Plant.X==46 && Plant.Y==29) {Plant.X=68;Plant.Y=72;Base=-4.95;}
            if (bValley && Plant.X==-21 && Plant.Y==28) {Plant.X=21;Plant.Y=87;Base=-1.79;}
            const double Turn=FMath::Fmod(FMath::Abs(Plant.X*37+Plant.Y*61),360.);
            const auto& Choice=Grove[Index];
            if (!bPilot || !Yard.Model(*(Folder+Species[Choice.SpeciesIndex]),Plant.X,Plant.Y,Base,Turn,FVector(Choice.Scale)))
                Yard.Model(Plant.bTall ? TEXT("/Game/Pryors/Environments/Plants/SM_Cypress") : TEXT("/Game/Pryors/Environments/Plants/SM_Tree"),
                    Plant.X,Plant.Y,Base,Turn,FVector(Plant.Size));
        }
        if (bPilot)
        {
            // Low, non-blocking groups on the outer side of the trunks.
            constexpr FSpot Beds[]={{-18,34.4},{-10,44},{-12.6,49.1},{44.8,40.5},{45,13.7},{-26.8,20.2},{46,58.4}};
            for (const auto& Bed : Beds)
            {
                Yard.Model(*(Folder+TEXT("SM_Rosemary")),Bed.X,Bed.Y,-.03,Bed.Y*33,FVector(1.),Shade,75);
                Yard.Model(Version==2 ? TEXT("/Game/Pryors/Environments/Pipas/TreesV2/SM_Shrub") : TEXT("/Game/Pryors/Environments/Plants/SM_LotShrub"),Bed.X+.57,Bed.Y+.73,-.03,Bed.X*51,FVector(.57),Paint,75);
            }
        }
    }

    void Land(FYard& Yard)
    {
        const bool bValley=HasValley();
        // Use the neighbourhood's world-scale turf, with the original grass as a fallback.
        constexpr double X=(Left+Right)/2,Y=(Near+Far)/2;
        auto* Turf=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Ground/M_Ground_Pad"));
        constexpr double HalfW=(Right-Left-6)/2,HalfD=(Far-Near-6)/2;
        // A single world-space mask crosses the level yard and the sloped valley.
        auto* YardSurface=GroundSurface();
        if (YardSurface) Turf=YardSurface;
        // Land supplies the only walking surface, including the apron.
        const bool Shaped=bValley && !PryorsMatine::HillBaseline();
        if (!Shaped)
        {
            // Never stack two floors. The four verges meet the apron at ground level.
            for (double Side : {-1.,1.})
            {
                const double Border=bValley ? 16. : 660.;
                Yard.Put(Cube,Turf ? Turf : Yard.Material(PipasGrass),
                    FTransform(FQuat::Identity,PryorsMatine::Point(X+Side*(HalfW+Border/2),Y,-.1),
                        FVector(2*(HalfD+Border),Border,.2)),bValley ? CollisionOnly : Solid,0);
                Yard.Put(Cube,Turf ? Turf : Yard.Material(PipasGrass),
                    FTransform(FQuat::Identity,PryorsMatine::Point(X,Y+Side*(HalfD+Border/2),-.1),
                        FVector(Border,2*HalfW,.2)),bValley ? CollisionOnly : Solid,0);
            }

            const FTransform Floor(FQuat::Identity,PryorsMatine::Point(X,Y,-.1),FVector(2*HalfD,2*HalfW,.2));
            if (YardSurface)
                Yard.Put(Cube,YardSurface,Floor,Solid,0);
            else
            {
                // Preserve the separate road pieces only for installations missing the combined material.
                auto EarthSurface=[&](const TCHAR* Master) -> UMaterialInterface*
                {
                    auto* Base=LoadObject<UMaterialInterface>(nullptr,Master);
                    if (!Base) return Yard.Material(PipasEarth);
                    auto* Ground=UMaterialInstanceDynamic::Create(Base,&Yard.Owner);
                    const TCHAR* Inputs[]={TEXT("Colour"),TEXT("Normals"),TEXT("ORM")};
                    const TCHAR* Channels[]={TEXT("BaseColor"),TEXT("Normal"),TEXT("ORM")};
                    for (int32 I=0;I<3;++I)
                    {
                        const FString Path=FString(TEXT("/Game/Pryors/Environments/Ground/T_GroundEarth_"))+Channels[I];
                        if (auto* Map=LoadObject<UTexture2D>(nullptr,*Path)) Ground->SetTextureParameterValue(Inputs[I],Map);
                    }
                    return Ground;
                };
                auto* Apron=EarthSurface(TEXT("/Game/Pryors/Environments/Ground/M_Ground_Road"));
                Yard.Put(Cube,Apron,Floor,Solid,0);
                auto* GravelLook=EarthSurface(TEXT("/Game/Pryors/Environments/Ground/M_Ground_Lane"));
                auto* GroundParts=NewObject<UInstancedStaticMeshComponent>(&Yard.Owner);
                GroundParts->SetupAttachment(Yard.Owner.GetRootComponent());
                GroundParts->SetMobility(EComponentMobility::Static);
                GroundParts->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Cube));
                GroundParts->SetMaterial(0,GravelLook);
                GroundParts->SetNumCustomDataFloats(9);
                GroundParts->SetCollisionProfileName(TEXT("NoCollision"));
                GroundParts->SetCanEverAffectNavigation(false);
                GroundParts->SetGenerateOverlapEvents(false);
                GroundParts->SetCastShadow(false);
                GroundParts->RegisterComponent();
                auto Patch=[&](double PX,double PY,double Z,double W,double D,double Edge,double End,double Angle,double Offset)
                {
                    const FTransform Where(FRotator(0,90+Angle,0),PryorsMatine::Point(PX,PY,Z),FVector(W,D,.004));
                    const float Data[]={float(Offset),float(-PY),float(W),float(D),float(Edge),float(End),float(Edge),float(End),0};
                    GroundParts->SetCustomData(GroundParts->AddInstance(Where),MakeArrayView(Data));
                    ++Yard.Pieces;
                };
                GroundParts->bForceMipStreaming=true;
                // Keep the apron exposed under every bay. Only the access roads need ruts.
                const FSpot Way[]={{31.5,56},{32,66},{35,76},{41,92},{52,118},{60,150}};
                const int32 Segments=UE_ARRAY_COUNT(Way)-1;
                for (int32 I=0;I<Segments;++I)
                {
                    const FSpot A=Way[I],B=Way[I+1];
                    const FVector Along(B.Y-A.Y,B.X-A.X,0);
                    Patch((A.X+B.X)/2,(A.Y+B.Y)/2,.006-I*.001,7,Along.Size()+1.2,.65,0,Along.Rotation().Yaw,0);
                }
                Patch(1.5,-32.,.006,7,58.,.65,0,0,0);
            }

        }
        // Leave the two exits, parking and playable centre clear. Group plants by mesh.
        static constexpr struct FTreeAnchor { int16 X,Y,Z; } Anchors[]={
#include "PryorsMiradouroTrees.inl"
        };
        static constexpr struct FRootMove { int32 Draw; double X,Y,Z; } Moves[]={
#include "PryorsHillPlants.inl"
        };
        int32 NextMove=0;
        int32 Tree=0;
        FRandomStream Dice(27161);
        for (int32 I=0;I<3600;++I)
        {
            double PX=X+Dice.FRandRange(-68.f,68.f),PY=Y+Dice.FRandRange(-72.f,72.f);
            const double Outside=FMath::Max(FMath::Abs(PX-X)-30,FMath::Abs(PY-Y)-34);
            if (Outside< -3.2 || (PY<0 && FMath::Abs(PX-1.5)<4.5)) continue;
            if (PY>54 && FMath::Abs(PX-32-FMath::Max(0.,PY-66)*.36)<5) continue;
            const bool Distant=Outside>12;
            const TCHAR* Mesh=nullptr;
            if (Distant && I%27==0)
                Mesh=I%2 ? TEXT("SM_LandPine") : TEXT("SM_LandCork");
            else if (Outside>1 && I%6==0)
                Mesh=I%12 ? TEXT("SM_LotShrub") : TEXT("SM_LandBroom");
            else if (Outside<15)
                Mesh=I%11==0 ? TEXT("SM_TuftFlowers") : I%3 ? TEXT("SM_TuftDry") : TEXT("SM_TuftGreen");
            if (!Mesh) continue;
            const double Size=Dice.FRandRange(.65f,1.15f);
            const double Turn=Dice.FRandRange(0.f,360.f);
            double Height=0;
            if (bValley)
            {
                // Redistribute existing instances without adding a mesh or a draw batch.
                const double Angle=FMath::Atan2(PX-X,PY-Y);
                const double Azimuth=FMath::RadiansToDegrees(Angle);
                if (Distant && I%27==0)
                {
                    if (I%54 || FMath::Abs(Azimuth-55)<17 || FMath::Abs(Azimuth+40)<15 || FMath::Abs(Azimuth-95)<13) continue;
                    Mesh=I%4 ? TEXT("SM_LandPine") : TEXT("SM_LandCork");
                }
                if (Distant && I%27==0 && Tree<UE_ARRAY_COUNT(Anchors))
                {
                    const auto& Root=Anchors[Tree++];
                    PX=Root.X*.01;
                    PY=Root.Y*.01;
                    Height=Root.Z*.01-.16;
                }
                else
                {
                    const double D=FVector2D(FMath::Max(0.,FMath::Abs(PX-X)-30.),FMath::Max(0.,FMath::Abs(PY-Y)-34.)).Size();
                    const double U=FMath::Max(0.,D-13.);
                    Height=-(41.+21.*FMath::Cos(Angle-FMath::DegreesToRadians(35.)))*(1.-FMath::Exp(-U/115.))*U/(U+14.)
                        +(1.7*FMath::Sin(3.*Angle+.5)+1.1*FMath::Sin(7.*Angle+2.))*FMath::SmoothStep(18.,95.,D);
                }
            }
            // Consume the same random draws and anchors before replacing roots.
            if (Shaped && NextMove<UE_ARRAY_COUNT(Moves) && Moves[NextMove].Draw==I)
            {
                const auto& Move=Moves[NextMove++];
                PX=Move.X;
                PY=Move.Y;
                Height=Move.Z+.01;
            }
            // Nothing grows in the raked sand of the ring or under its drums.
            const auto Centre=Shaped ? Ring : FHouse{32.5,9,0};
            if (FMath::Square(PX-Centre.X)+FMath::Square(PY-Centre.Y)<FMath::Square(RingDrums+.5)) continue;
            // Leave the bare earth on both shoulders of the first flight clear.
            if (Shaped && PX>=26 && PX<=35 && PY>=-7.5 && PY<=0) continue;
            Yard.Put(*(FString(TEXT("/Game/Pryors/Environments/Plants/"))+Mesh),nullptr,
                FTransform(FRotator(0,Turn,0),PryorsMatine::Point(PX,PY,Height-.01),FVector(Size)),
                Distant ? Shade : Paint,Distant ? 180 : 75);
        }
        int32 Version=2;
#if WITH_EDITOR
        if (FParse::Param(FCommandLine::Get(),TEXT("PipasTreeReview")))
        {
            for (int32 V=0;V<3;++V)
            {
                FYard Sample{Yard.Owner};
                Sample.Ground();
                PlantGrove(Sample,bValley,V);
                for (auto& Pair : Sample.Batches)
                {
                    auto* Part=Pair.Value;
                    Part->ComponentTags.Add(TEXT("PipasTreeReview"));
                    Part->ComponentTags.Add(PipasTreeReview::Group(V));
                    if (Part->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
                        Part->ComponentTags.Add(TEXT("PipasTrunk"));
                }
            }
            PipasTreeReview::Show(Yard.Owner,2);
            if (!FParse::Param(FCommandLine::Get(),TEXT("PipasTreeBench")))
            {
                FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
                    [Owner=TWeakObjectPtr<AActor>(&Yard.Owner),Previous=2](float) mutable
                    {
                        if (!Owner.IsValid() || !Owner->GetWorld()) return false;
                        auto* PC=Owner->GetWorld()->GetFirstPlayerController();
                        if (!PC) return true;
                        const int32 Next=PC->IsInputKeyDown(EKeys::F6) ? 0 : PC->IsInputKeyDown(EKeys::F7) ? 1 :
                            PC->IsInputKeyDown(EKeys::F8) ? 2 : Previous;
                        if (Next!=Previous) PipasTreeReview::Show(*Owner.Get(),Next);
                        Previous=Next;
                        return true;
                    }));
            }
            return;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("PipasOriginalTrees"))) Version=0;
        else if (FParse::Param(FCommandLine::Get(),TEXT("PipasV1Trees"))) Version=1;
#endif
        PlantGrove(Yard,bValley,Version);
    }

    void Horizon(FYard& Yard)
    {
        if (HasValley())
        {
            // Restore the distance separation of the Miradouro study without a volumetric grid.
            UExponentialHeightFogComponent* Air=nullptr;
            for (TActorIterator<AActor> It(Yard.Owner.GetWorld());It;++It)
                if ((Air=It->FindComponentByClass<UExponentialHeightFogComponent>())) break;
            if (!Air) Air=NewObject<UExponentialHeightFogComponent>(&Yard.Owner);
            Air->SetVolumetricFog(false);
            Air->SetStartDistance(6500.f);
            Air->SetFogHeightFalloff(.06f);
            Air->SetFogDensity(.016f);
            Air->SetFogMaxOpacity(.68f);
            Air->SetFogInscatteringColor(FLinearColor(.32f,.42f,.52f));
            if (!Air->IsRegistered()) Air->RegisterComponent();
            Air->SetVisibility(true);
            Yard.ImportedMesh(TEXT("SM_Pipas_Miradouro_Land"),
                TEXT("/Game/Pryors/Environments/Ground/M_Ground_Pad"),PryorsMatine::HillBaseline() ? Paint : Solid,GroundSurface());
            const TCHAR* HillCards=TEXT("/Game/Pryors/Environments/Pipas/Hill/M_Pipas_HillCards");
            Yard.ImportedMesh(TEXT("SM_Pipas_Miradouro_Cards"),
                !PryorsMatine::HillBaseline() && FPackageName::DoesPackageExist(HillCards) ? HillCards :
                TEXT("/Game/Pryors/Environments/Pipas/M_Pipas_Miradouro_Cards"),Paint);
            return;
        }
        // Open panorama bands have no end caps. Per-instance UV offsets join their 64 panels into one 360° image.
        struct FLayer { const TCHAR* Name; double Radius; };
        constexpr FLayer Layers[]={{TEXT("Near"),400},{TEXT("City"),520},{TEXT("Far"),660}};
        constexpr int32 Segments=64;
        constexpr double Tau=2*PI;
        const FVector Centre=PryorsMatine::Point(8,28,0);
        for (const FLayer& Layer : Layers)
        {
            const FString Path=FString(TEXT("/Game/Pryors/Environments/Pipas/MI_Pipas_Backdrop_"))+Layer.Name;
            auto* Look=LoadObject<UMaterialInterface>(nullptr,*Path);
            auto* Parts=NewObject<UInstancedStaticMeshComponent>(&Yard.Owner);
            Parts->SetMobility(EComponentMobility::Static);
            Parts->SetupAttachment(Yard.Owner.GetRootComponent());
            Parts->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
            if (Look) Parts->SetMaterial(0,Look);
            Parts->SetCollisionProfileName(TEXT("NoCollision"));
            Parts->SetCastShadow(false);
            Parts->SetGenerateOverlapEvents(false);
            Parts->SetCanEverAffectNavigation(false);
            Parts->SetNumCustomDataFloats(1);
            Parts->RegisterComponent();
            const double Height=Layer.Radius*Tau*546.0/8192.0;
            const double CentreHeight=Height*.361;
            const double Width=2*Layer.Radius*FMath::Tan(PI/Segments);
            for (int32 I=0;I<Segments;++I)
            {
                const double Angle=Tau*(I+.5)/Segments;
                const FVector Radial(FMath::Cos(Angle),FMath::Sin(Angle),0);
                const FVector Along(-FMath::Sin(Angle),FMath::Cos(Angle),0);
                // The plane's V increases along local Y. Keep U continuous and point V down towards the ground.
                const FQuat Facing=FRotationMatrix::MakeFromXY(Along,-FVector::UpVector).ToQuat();
                const FVector Location=Centre+Radial*(Layer.Radius*100)+FVector(0,0,CentreHeight*100);
                const int32 At=Parts->AddInstance(FTransform(Facing,Location,FVector(Width,Height,1)));
                Parts->SetCustomDataValue(At,0,float(I)/Segments,false);
            }
            Parts->MarkRenderStateDirty();
            Yard.Pieces+=Segments;
        }
    }

#include "PryorsPipasProps.inl"

    void Picture(FYard& Yard)
    {
        Yard.Go(Screen.X,Screen.Y,0,0);
        if (!Yard.Piece(TEXT("MovieScreen"),0,0,0))
        {
            constexpr int32 Across=12,Up=6;
            const FFinish Tones[]={PanelA,PanelB,PanelA,PanelC};
            for (int32 I=0;I<Across;++I) for (int32 K=0;K<Up;++K)
            {
                // The panels the wind took.
                if ((I==11 && K==5) || (I==10 && K==5) || (I==0 && K==1)) continue;
                const double W=ScreenWide/Across,H=ScreenHigh/Up;
                Yard.Box(Tones[(I*7+K*5+I*K)%4],(I-(Across-1)/2.)*W,0,ScreenLow+K*H,W-.035,.07,H-.035,Wall);
            }
            for (int32 I=0;I<7;++I)
            {
                const double X=(I-3)*ScreenWide/6.2;
                Yard.Box(Steel,X,.45,0,.32,.32,ScreenLow+ScreenHigh-.2,Wall);
                Yard.Box(Concrete,X,.35,0,1.1,1.6,.5,Wall);
                Yard.Bar(Steel,PryorsMatine::Point(X,4.8,0),PryorsMatine::Point(X,.5,ScreenLow+ScreenHigh*.62),.1,Shade);
                if (I<6) for (const double Side : {0.,1.})
                    Yard.Bar(Rust,PryorsMatine::Point(X+Side*ScreenWide/6.2,.45,.4),PryorsMatine::Point(X+(1-Side)*ScreenWide/6.2,.45,ScreenLow-.2),.045,Shade,120);
            }
            for (int32 K=0;K<5;++K) Yard.Box(Steel,0,.25,ScreenLow+.3+K*ScreenHigh/4.4,ScreenWide,.14,.16,Paint);
            Yard.Box(Rust,0,-.1,ScreenLow-.22,ScreenWide+.3,.3,.2,Paint);
        }
        Yard.Say(TEXT("BACK SOON"),0,-.06,ScreenLow+ScreenHigh*.53,5.4,FColor(48,58,78),true);
        const FQuat Projection=FRotationMatrix::MakeFromXY(FVector::RightVector,-FVector::UpVector).ToQuat();
        PryorsFilm::Project(Yard.Owner,FTransform(Projection,PryorsMatine::Point(0,-.12,ScreenLow+ScreenHigh*.5),
            FVector(ScreenWide,ScreenHigh,1))*Yard.Frame);
        Yard.Ground();
    }

    void Gun(FYard& Yard,const TCHAR* Name,double X,double Y,double Z)
    {
        const FString Path=FString(TEXT("/Game/Pryors/Equipment/Weapons/Shared/SM_"))+Name;
        auto* Mesh=FPackageName::DoesPackageExist(Path) ? LoadObject<UStaticMesh>(nullptr,*Path) : nullptr;
        if (!Mesh) return;
        // Every weapon hangs along the board, whichever way its model lies, and none is longer than the board.
        const FBox Size=Mesh->GetBoundingBox();
        const FVector Extent=Size.GetSize();
        const double Long=FMath::Max(Extent.X,Extent.Y);
        if (Long<=0) return;
        const FRotator Turn(0,Extent.X>=Extent.Y ? 90 : 0,0);
        const double Scale=FMath::Min(1.,120/Long);
        Yard.Put(*Path,nullptr,FTransform(Turn,PryorsMatine::Point(X,Y,Z)-Turn.RotateVector(Size.GetCenter()*Scale),FVector(Scale)),Paint,28);
    }

    void SnackBar(FYard& Yard,const FString& Owner)
    {
        constexpr double L=BarWide,D=BarDeep,H=BarHigh,F=-D/2;
        Yard.Go(Bar.X,Bar.Y,.12,Bar.Turn);
        // The finished model stands on the ground and its floor is a little higher than that of the plain shapes.
        const bool bReal=Yard.Piece(TEXT("SnackBar"),0,0,-.12);
        const double Lift=bReal ? .07 : 0;
        if (!bReal)
        {
            Yard.Box(Concrete,0,0,-.35,L+1.6,D+2.6,.42);
            // Walls around two openings: the counter and the film cans.
            Yard.Box(Lime,0,D/2-.1,0,L,.2,H);
            for (const double Side : {-1.,1.}) Yard.Box(Lime,Side*(L/2-.1),0,0,.2,D,H);
            Yard.Box(Inside,1.25,0,0,.18,D,H);
            Yard.Box(Lime,-6,F+.1,0,1.2,.2,H);
            Yard.Box(Lime,1.25,F+.1,0,1.7,.2,H);
            Yard.Box(Lime,6.15,F+.1,0,.9,.2,H);
            Yard.Box(Lime,0,F+.1,2.55,L,.2,H-2.55);
            Yard.Box(Red,-2.5,F+.1,0,5.8,.2,.98);
            Yard.Box(Cream,0,0,H,L+.7,D+.9,.24);
            Yard.Box(Red,0,F-.45,H+.02,L+.72,.05,.2,Paint);
            Yard.Box(Plank,0,0,.02,L-.3,D-.3,.05,Solid);
            Yard.Box(Inside,-2.5,D/2-.24,0,7.2,.08,H,Paint);
            Yard.Box(Inside,3.9,D/2-1.9,0,5,.08,H,Wall);
            Yard.Box(Plank,-2.5,F-.02,.98,6,.62,.07);
        }
        // On the counter: popcorn, the till and the speaker that talks.
        constexpr double Corn=-4.5;
        if (!Yard.Piece(TEXT("Popcorn"),Corn,F+.02,1.05+Lift,Shade,60))
        {
            Yard.Box(Red,Corn,F+.02,1.05,.62,.46,.2,Shade,45);
            Yard.Box(Red,Corn,F+.02,1.86,.66,.5,.16,Shade,45);
            for (const double A : {-.29,.29}) for (const double B : {-.21,.21}) Yard.Box(Tin,Corn+A,F+.02+B,1.25,.03,.03,.62,Paint,30);
            Yard.Box(Cream,Corn,F+.02,1.25,.52,.36,.24,Paint,45);
        }
        for (int32 I=0;I<5;++I) Yard.Box(I%2 ? Red : Cream,-3.72+I*.15,F-.05,1.05+Lift,.12,.12,.19,Paint,25);
        Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_CashRegister"),-.35,F+.05,1.05+Lift,180,FVector::OneVector,Paint,40);
        if (!bReal)
        {
            Yard.Box(Grey,-1.45,F+.02,1.05,.3,.2,.34,Paint,40);
            Yard.Box(Dark,-1.45,F-.085,1.12,.22,.012,.2,Paint,25);
            Yard.Bulb(PryorsMatine::Point(-1.45,F-.09,1.35),.013,FLinearColor(4,.4f,.1f),25);
        }
        // Shelves of a cinema, and the board with what it really sells.
        const TCHAR* const Goods[]={TEXT("Bag"),TEXT("Can"),TEXT("Carton"),TEXT("Flask"),TEXT("Tin"),TEXT("Can"),TEXT("Carton")};
        for (int32 Level=0;Level<3;++Level)
        {
            const double Z=1.45+Lift+Level*.5;
            if (!bReal) Yard.Box(Plank,-3.9,D/2-.42,Z,3.1,.32,.035,Paint,45);
            for (int32 I=0;I<11;++I)
                Yard.Model(*(FString(TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_"))+Goods[(I*3+Level*2)%UE_ARRAY_COUNT(Goods)]),
                    -5.28+I*.275,D/2-.42,Z+.035,0,FVector::OneVector,Paint,30);
        }
        if (!bReal) Yard.Box(Rust,-.75,D/2-.31,1.2,3.1,.05,1.65,Paint,45);
        const TCHAR* const LongGuns[]={TEXT("AWX"),TEXT("MK4A"),TEXT("KA47")};
        const TCHAR* const ShortGuns[]={TEXT("PX9S"),TEXT("GR12"),TEXT("MX7")};
        for (int32 I=0;I<3;++I)
        {
            Gun(Yard,LongGuns[I],-1.42,D/2-.4,1.54+Lift+I*.44);
            Gun(Yard,ShortGuns[I],-.02,D/2-.4,1.54+Lift+I*.44);
        }
        // Film cans with a name on each: the things of whoever plays here.
        const TCHAR* const Names[]={TEXT("RAVEN"),TEXT("HUSH"),TEXT("ADA"),TEXT("NICO"),TEXT("TITO"),TEXT("LENA"),TEXT("ZECA"),TEXT("RUI"),TEXT("BIA"),TEXT("MARA"),
            TEXT("GIL"),TEXT("DINO"),TEXT("VERA"),TEXT("IVO"),TEXT("SARA"),TEXT("LUCAS"),TEXT("NUNO"),TEXT("EVA"),TEXT("JONAS"),TEXT("TECA"),TEXT("RITA"),TEXT("OTTO"),TEXT("IRIS"),TEXT("PAU")};
        const FFinish Cans[]={Tin,Grey,Tin,Rust,Steel};
        for (int32 Level=0;Level<4;++Level)
        {
            const double Z=.12+Lift+Level*.6;
            if (!bReal) Yard.Box(Plank,3.9,-1.75,Z-.05,3.5,.42,.045,Wall,60);
            for (int32 I=0;I<6;++I)
            {
                const double X=2.52+I*.55+(I>2 ? .02 : 0),At=Z+.262;
                // The label of the finished can is a little lower, so the holes of the lid look like a face.
                const int32 Kind=(Level*7+I*3)%UE_ARRAY_COUNT(Cans);
                const bool bCan=Yard.Piece(Kind==3 ? TEXT("FilmCanRust") : TEXT("FilmCan"),X,-1.95,At,Paint,80);
                if (!bCan)
                {
                    Yard.Disc(Cans[Kind],X,-1.86,At,.255,.16,Paint,60);
                    Yard.Disc(Cans[Kind],X,-1.95,At,.22,.02,Paint,30);
                    Yard.Box(Cream,X,-1.965,At-.04,.32,.01,.08,Paint,30);
                }
                const bool bOwn=Level==2 && I==2 && !Owner.IsEmpty();
                Yard.Say(bOwn ? *Owner.Left(10).ToUpper() : Names[Level*6+I],X,bCan ? -1.956 : -1.975,bCan ? At-.05 : At,bCan ? .06 : .075,FColor(40,36,32),false,12);
            }
        }
        if (!bReal)
        {
            for (const double X : {2.2,3.9,5.6}) Yard.Box(Plank,X,-1.75,0,.06,.44,2.5,Wall,60);
            // The red cloth over the counter.
            Yard.Box(Cloth,-2.5,F-1.28,2.62,7,2.55,.025,Shade,0,-9);
            Yard.Box(Cloth,-2.5,F-2.54,2.24,7,.02,.22,Shade);
            for (const double X : {-5.95,.95}) Yard.Pole(Steel,X,F-2.5,-.12,.03,2.54);
            // Signs, the projection booth and the name of the place on the roof.
            Yard.Box(Dark,-2.5,F-.5,H+.24,3.6,.05,.74,Shade);
        }
        if (!bReal) Yard.Say(TEXT("SNACK-BAR"),-2.5,F-.54,H+.61,.66,FColor(255,120,84));
        if (!bReal) Yard.Box(Cream,3.9,F-.02,2.62,3,.06,.42,Paint);
        Yard.Say(TEXT("FILM CANS"),3.9,F-.07,2.83+Lift,bReal ? .3 : .36,FColor(40,36,32),true);
        if (!bReal) Yard.Box(Dark,1.25,F-.05,1.15,1.15,.05,1.15,Paint,60);
        const TCHAR* const Board[]={TEXT("TODAY"),TEXT("POPCORN"),TEXT("VESTS"),TEXT("NO CHANGE GIVEN")};
        for (int32 I=0;I<UE_ARRAY_COUNT(Board);++I) Yard.Say(Board[I],1.25,F-.09,2.12+Lift-I*.24,I ? .135 : .2,FColor(205,202,186),true,25);
        if (!bReal)
        {
            Yard.Box(Lime,-3.6,.7,H+.24,3.9,3.2,2.15);
            Yard.Box(Cream,-3.6,.7,H+2.39,4.3,3.6,.16);
            for (const double X : {-4.4,-3.1}) { Yard.Box(Cream,X,-.92,H+1.19,.62,.06,.5,Paint); Yard.Box(Dark,X,-.96,H+1.24,.5,.03,.4,Paint); }
            for (const double X : {-1.,1.1,3.2,5.3}) Yard.Box(Steel,X,.55,H+.2,.07,.07,2.5,Shade);
            for (const double Z : {.75,2.35}) Yard.Box(Steel,2.15,.5,H+Z,6.7,.06,.07,Paint);
            // Two layers, so the letters keep a dark edge.
            Yard.Box(White,6.62,.8,1.9,.35,.9,.62,Wall,80);
        }
        // The name is live text so this sign stays correct for the current lobby identity.
        Yard.Say(PryorsMatine::Name(),2.24,.42,H+1.58,2.5,FColor(88,24,17));
        Yard.Say(PryorsMatine::Name(),2.2,.34,H+1.62,2.5,FColor(196,58,42));
        for (const double X : {-4.3,-1.2}) Yard.Put(Cube,Yard.Glow(FLinearColor(2.6f,2.1f,1.4f)),FTransform(FQuat::Identity,PryorsMatine::Point(X,.4,H-.12),FVector(.14,1.4,.05)),Paint,60);
        Yard.Light(-2.6,.2,H-.45,6,20);
        Yard.Light(3.9,F-.1,2.4,3.5,8);
        Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_Fridge"),-6.05,-3.25,.07);
        Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_WoodCrate"),-7.4,-2.6,.07,11);
        Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_LitterBin"),7.2,-3.3,.07);

        // Two wires of bulbs from the roof to the pole, and one on to the next pole.
        const FVector A=Yard.Frame.TransformPosition(PryorsMatine::Point(1,-3,3.4)),B=Yard.Frame.TransformPosition(PryorsMatine::Point(-6.4,-3,3.4));
        Yard.Ground();
        const FVector First=PryorsMatine::Point(4.2,22.5,4.8),Second=PryorsMatine::Point(3.4,34,4.8);
        for (const FSpot P : {FSpot{4.2,22.5},FSpot{3.4,34}}) Yard.Pole(Plank,P.X,P.Y,0,.075,4.95);
        Yard.Wire(A,First,.55,14,true);
        Yard.Wire(B,First,.9,18,true);
        Yard.Wire(First,Second,.5,8,false);
    }

    void Seats(FYard& Yard)
    {
        struct FSeat { double X,Y,Turn; bool bRed; };
        for (const FSeat& S : {FSeat{-3.4,10,20,false},FSeat{-2.3,10.8,190,false},FSeat{-4.1,11.2,-70,false},FSeat{-7.6,10.4,150,true},FSeat{-8.9,9.7,-40,true}})
        {
            const FFinish& Look=S.bRed ? Red : White;
            Yard.Go(S.X,S.Y,0,FMath::DegreesToRadians(S.Turn));
            if (Yard.Piece(S.bRed ? TEXT("PlasticChairRed") : TEXT("PlasticChair"),0,0,0,Wall,90)) continue;
            Yard.Box(Look,0,0,.42,.44,.42,.03,Wall,60);
            Yard.Box(Look,0,.215,.45,.42,.03,.4,Shade,60,10);
            for (const double A : {-.2,.2}) for (const double B : {-.19,.19}) Yard.Box(Look,A,B,0,.04,.04,.43,Paint,40);
        }
        Yard.Ground();
        for (const FSeat& T : {FSeat{-3.3,10.8,0,false},FSeat{-8.4,10.4,0,true}})
        {
            if (Yard.Piece(TEXT("PlasticTable"),T.X,T.Y,0,Wall,90)) continue;
            const FFinish& Look=T.bRed ? Red : White;
            Yard.Pole(Look,T.X,T.Y,.7,.46,.035,Wall,60);
            Yard.Pole(Look,T.X,T.Y,0,.035,.7,Wall,60);
            Yard.Pole(Look,T.X,T.Y,0,.25,.03,Paint,60);
        }
    }

    void TicketBooth(FYard& Yard)
    {
        Yard.Go(Booth.X,Booth.Y,0,Booth.Turn);
        const bool bReal=Yard.Piece(TEXT("TicketBooth"),0,0,0);
        if (!bReal)
        {
            Yard.Box(Concrete,0,0,0,2.5,2.3,.14);
            Yard.Box(Lime,0,.1,.14,2.2,2,2.35);
            Yard.Box(Cream,0,.1,2.49,2.8,2.6,.16);
            Yard.Box(Red,0,-.93,.14,2.22,.06,.95,Paint);
            Yard.Box(Dark,0,-.9,1.14,1.35,.06,.95,Paint);
            Yard.Box(Plank,0,-1.02,1.09,1.6,.34,.06);
            for (const double X : {-.63,-.315,0.,.315,.63}) Yard.Box(Tin,X,-.955,1.15,.025,.025,.92,Paint,40);
            Yard.Box(Blue,0,-1.18,2.42,2.5,.06,.42,Shade);
        }
        Yard.Say(TEXT("TICKETS"),0,bReal ? -1.285 : -1.23,2.65,bReal ? .32 : .38,FColor(238,232,216),true);
        if (!bReal) Yard.Box(Cream,0,-.96,1.9,.9,.02,.18,Paint,60);
        Yard.Say(TEXT("POLICE"),0,-.98,bReal ? 2.29 : 1.99,bReal ? .14 : .17,FColor(40,36,32),true,50);
        Yard.Ground();
    }

    void Marquee(FYard& Yard)
    {
        Yard.Go(39.5,51,0,-10*Pi/180);
        if (!Yard.Piece(TEXT("MarqueeSign"),0,0,0))
        {
            for (const double X : {-2.3,2.3}) Yard.Box(Steel,X,0,0,.16,.16,2.3);
            Yard.Box(Red,0,0,2.1,5.4,.35,2);
            Yard.Box(White,0,-.18,2.2,5,.03,1.8,Paint);
        }
        for (int32 I=0;I<14;++I) for (const double Z : {2.15,4.05}) Yard.Bulb(PryorsMatine::Point(-2.6+I*.4,-.235,Z),.04,FLinearColor(2.2f,1.8f,1.2f),90);
        Yard.Say(TEXT("TODAY: PORTO / GAIA"),0,-.22,3.7,.5,FColor(150,38,26),true)->ComponentTags.Add(TEXT("Marquee0"));
        Yard.Say(TEXT("SILENT FILM"),0,-.22,3.12,.5,FColor(40,36,32),true)->ComponentTags.Add(TEXT("Marquee1"));
        Yard.Say(TEXT("BRING YOUR OWN VOICE"),0,-.22,2.54,.5,FColor(40,36,32),true)->ComponentTags.Add(TEXT("Marquee2"));
        Yard.Ground();
    }

    // Mei uses the shared female body and the counter contact rig.
    void Seller(AActor& Owner,const FTransform& Where)
    {
        if (!PryorsStreet::RavenAvailable()) return;
        auto* Shape=LoadObject<USkeletalMesh>(nullptr,PryorsStreet::Driver);
        if (!Shape) return;
        auto* Body=NewObject<UPryorsBodyMesh>(&Owner);
        Body->SetMobility(EComponentMobility::Movable);
        Body->SetupAttachment(Owner.GetRootComponent());
        Body->SetWorldTransform(Where);
        Body->SetSkeletalMesh(Shape);
        Body->SetCollisionProfileName(TEXT("NoCollision"));
        Body->SetGenerateOverlapEvents(false);
        Body->SetCanEverAffectNavigation(false);
        Body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
        Body->ComponentTags.Add(TEXT("PipasMei"));
        Body->RegisterComponent();
        PryorsStreet::Hide(*Body);
        if (auto* Idle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"))) Body->PlayAnimation(Idle,true);
        PryorsStreet::FLook Look=PryorsStreet::Hero(1);
        Look[PryorsStreet::Face]=5;
        Look[PryorsStreet::Cut]=0;
        Look[PryorsStreet::Hair]=1;
        Look[PryorsStreet::Outfit]=1;
        Look[PryorsStreet::HideHeart]=Look[PryorsStreet::HideScar]=Look[PryorsStreet::HideArm]=1;
        PryorsStreet::Check(Look);
        PryorsStreet::Wear(*Body,Look);
        // Mei uses the same rig and hair mount as Raven, with a private outfit and cut.
        auto* Outfit=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Pryors/People/Street/SK_Mei.SK_Mei"),nullptr,LOAD_NoWarn|LOAD_Quiet);
        auto* Hair=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/People/Street/Hair/SM_Mei.SM_Mei"),nullptr,LOAD_NoWarn|LOAD_Quiet);
        if (Outfit && Hair)
        {
            for (USceneComponent* Child : Body->GetAttachChildren())
            {
                if (Child->ComponentHasTag(TEXT("PryorsStreet")))
                {
                    if (auto* Visible=Cast<USkeletalMeshComponent>(Child))
                    {
                        const int32 SkinSlot=Visible->GetMaterialIndex(TEXT("Raven_Skin"));
                        auto* Skin=SkinSlot!=INDEX_NONE ? Visible->GetMaterial(SkinSlot) : nullptr;
                        Visible->EmptyOverrideMaterials();
                        Visible->SetSkeletalMesh(Outfit);
                        if (Skin && SkinSlot==Visible->GetMaterialIndex(TEXT("Raven_Skin")))
                            Visible->SetMaterial(SkinSlot,Skin);
                        Visible->SetMorphTarget(TEXT("RavenFace05"),1.f);
                    }
                }
                else if (Child->ComponentHasTag(TEXT("RavenHair")))
                {
                    if (auto* Locks=Cast<UStaticMeshComponent>(Child))
                    {
                        Locks->SetStaticMesh(Hair);
                        if (auto* Dye=Locks->CreateDynamicMaterialInstance(0,Hair->GetMaterial(0)))
                            Dye->SetVectorParameterValue(TEXT("Color"),FLinearColor(.0042f,.0040f,.0044f));
                    }
                }
            }
        }
        Body->NpcPose.bActive=true;
        Body->NpcPose.CounterHeight=102.f;
        Body->NpcPose.CounterNearY=39.f;
        Body->NpcPose.PropRest=FVector(-18.f,47.f,102.f);
        if (auto* Flask=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Can")))
        {
            auto* Prop=NewObject<UPryorsSceneryMesh>(&Owner);
            Prop->SetMobility(EComponentMobility::Movable);
            Prop->SetupAttachment(Body);
            Prop->SetRelativeLocation(Body->NpcPose.PropRest);
            Prop->SetStaticMesh(Flask);
            Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Prop->SetGenerateOverlapEvents(false);
            Prop->SetCanEverAffectNavigation(false);
            Prop->ComponentTags.Add(TEXT("PipasMeiProp"));
            Prop->RegisterComponent();
            Body->NpcPose.Prop=Prop;
        }
    }
}

FVector PryorsMatine::Point(double X,double Y,double High) { return FVector(Y,X,High)*100; }

FTransform PryorsMatine::Start()
{
    return FTransform(FRotator::ZeroRotator,Point(PryorsMatinePlan::Arrival.X,PryorsMatinePlan::Arrival.Y));
}

FTransform PryorsMatine::Bay(int32 Index)
{
    const auto Middle=PryorsMatinePlan::Bay(FMath::Clamp(Index,0,PryorsMatinePlan::Bays-1));
    return FTransform(FRotator::ZeroRotator,Point(Middle.X,Middle.Y));
}

void PryorsMatine::Build(UWorld& World,const FString& Owner)
{
    using namespace MatineYard;
    auto* Actor=World.SpawnActor<AActor>();
    if (!Actor) return;
    Actor->Tags.Add(TEXT("Matine"));
    auto* Root=NewObject<USceneComponent>(Actor);
    Actor->SetRootComponent(Root);
    Root->SetMobility(EComponentMobility::Static);
    Root->RegisterComponent();
    FYard Yard{*Actor};
    Land(Yard);
    Horizon(Yard);
    GarageTerminal(Yard);
    Activities(Yard);
    Yard.Go(9,9.6,0,-8*Pi/180);
    Yard.Say(TEXT("YARD LAP"),0,-.071,1.22,.105,FColor(239,233,215),true,30);
    for (int32 I=0;I<2;++I)
        Yard.Say(TEXT("--"),0,-.071,.99-I*.21,.086,FColor(239,233,215),false,30)->ComponentTags.Add(FName(*FString::Printf(TEXT("LapScore%d"),I)));
    Yard.Ground();
    Picture(Yard);
    SnackBar(Yard,Owner);
    Seats(Yard);
    TicketBooth(Yard);
    Marquee(Yard);
    PryorsSceneryDetail::Register(*Actor);
    // The mesh of a body looks along its Y, so it turns a quarter less than what she faces.
    const FSpot Place=PryorsMatinePlan::At(Bar,-2.55,-2.02);
    Seller(*Actor,FTransform(FRotator(0,180-FMath::RadiansToDegrees(Bar.Turn)-90,0),Point(Place.X,Place.Y,BarFloor)));
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOBBY built pieces=%d batches=%d"),Yard.Pieces,Yard.Batches.Num());
}
